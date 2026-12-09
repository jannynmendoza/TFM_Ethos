"""Prepare or upsert official Madrid CSV records into Supabase."""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

import madrid_contracts as madrid


MODEL_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = Path(tempfile.gettempdir()) / (
    "procurement-intelligence-madrid"
)
DEFAULT_REFERENCE_REPORT = MODEL_DIR / "evaluacion_madrid_03-12-2026.json"
DEFAULT_BATCH_SIZE = 200


def load_rows(
    data_dir: Path,
    reference_report_path: Path = DEFAULT_REFERENCE_REPORT,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    reference_report = json.loads(
        reference_report_path.read_text(encoding="utf-8")
    )
    expected_sources = reference_report["profile"]["official_source_files"]
    if not all(
        (data_dir / f"contratos_menores_{year}.csv").is_file()
        for year in madrid.RESOURCE_IDS
    ):
        source_files = madrid.download_distributions(data_dir)
    else:
        source_files = {
            year: data_dir / f"contratos_menores_{year}.csv"
            for year in madrid.RESOURCE_IDS
        }

    raw_records: list[dict[str, Any]] = []
    source_hashes: dict[int, str] = {}
    source_urls: dict[int, str] = {}
    for year, path in source_files.items():
        content = path.read_bytes()
        source_hash = hashlib.sha256(content).hexdigest()
        if source_hash != expected_sources[str(year)]["sha256"]:
            raise RuntimeError(
                f"El CSV {year} no coincide con la extracción auditada; "
                "se cancela la sincronización."
            )
        parsed, _ = madrid.parse_csv(content, year)
        source_hashes[year] = source_hash
        source_urls[year] = expected_sources[str(year)]["url"]
        for record in parsed:
            record["source_sha256"] = source_hash
            record["source_url"] = source_urls[year]
        raw_records.extend(parsed)

    records, _ = madrid.deduplicate_records(raw_records)
    extracted_at = reference_report["profile"]["extracted_at_utc"]
    rows = [
        _to_supabase_row(
            record,
            extracted_at,
            madrid.CATALOG_URL,
        )
        for record in records
    ]
    if len({row["registration_id"] for row in rows}) != len(rows):
        raise RuntimeError("Hay identificadores duplicados en el payload.")
    manifest = {
        "extracted_at": extracted_at,
        "rows": len(rows),
        "source_sha256": {
            str(year): source_hashes[year]
            for year in sorted(source_hashes)
        },
        "eligible_service_rows": sum(
            row["is_training_eligible"] for row in rows
        ),
    }
    return rows, manifest


def _to_supabase_row(
    record: dict[str, Any],
    extracted_at: str,
    source_dataset: str,
) -> dict[str, Any]:
    award_amount = record["award_amount_gross_eur"]
    award_date = record["award_date"]
    registration_date = record.get("registration_date")
    amount = (
        str(award_amount)
        if isinstance(award_amount, Decimal)
        else str(Decimal(str(award_amount)))
    )
    tender_amount = record.get("tender_amount_gross_eur")
    is_eligible = bool(
        record.get("registration_id")
        and (record.get("contract_type") or "").casefold() == "servicios"
        and award_date
        and award_amount is not None
        and award_amount > 0
        and record.get("object_description")
    )
    return {
        "registration_id": record["registration_id"],
        "expediente_raw": record.get("expediente_raw"),
        "source_file_year": record["source_year"],
        "contract_type": record["contract_type"],
        "center_section": record.get("center_section"),
        "contracting_body": record.get("contracting_body"),
        "object_description": record["object_description"],
        "description_normalised": record["description_normalised"],
        "tender_amount_gross_eur": (
            str(tender_amount) if tender_amount is not None else None
        ),
        "award_amount_gross_eur": amount,
        "award_currency": record.get("award_currency") or "EUR",
        "award_date": award_date.isoformat(),
        "duration_raw": record.get("duration"),
        "registration_date": (
            registration_date.isoformat() if registration_date else None
        ),
        "is_training_eligible": is_eligible,
        "source_dataset": source_dataset,
        "source_url": record["source_url"],
        "source_sha256": record["source_sha256"],
        "extracted_at": extracted_at,
    }


def _credentials() -> tuple[str, str]:
    supabase_url = os.getenv("SUPABASE_URL", "").strip()
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not supabase_url or not service_key:
        raise RuntimeError(
            "La sincronización requiere SUPABASE_URL y "
            "SUPABASE_SERVICE_ROLE_KEY configuradas en el entorno; "
            "no se solicitan ni se escriben en archivos."
        )
    if service_key.startswith("sb_secret_"):
        return supabase_url.rstrip("/"), service_key
    if not service_key.startswith("eyJ") or service_key.count(".") != 2:
        raise RuntimeError(
            "SUPABASE_SERVICE_ROLE_KEY no parece una clave de servicio; "
            "no se intentará escribir con una clave publicable."
        )
    try:
        payload = service_key.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        claims = json.loads(
            base64.urlsafe_b64decode(payload.encode("ascii"))
        )
    except (ValueError, UnicodeEncodeError, binascii.Error) as exc:
        raise RuntimeError(
            "No se pudo validar el rol de SUPABASE_SERVICE_ROLE_KEY."
        ) from exc
    if claims.get("role") != "service_role":
        raise RuntimeError(
            "SUPABASE_SERVICE_ROLE_KEY no tiene rol service_role; "
            "no se intentará escribir con una clave publicable."
        )
    return supabase_url.rstrip("/"), service_key


def _verify_remote_count(
    client: httpx.Client,
    table_url: str,
    headers: dict[str, str],
    expected_count: int,
) -> int:
    response = client.head(
        table_url,
        params={"select": "registration_id", "limit": "1"},
        headers={**headers, "Prefer": "count=exact"},
    )
    response.raise_for_status()
    content_range = response.headers.get("content-range", "")
    try:
        actual_count = int(content_range.rsplit("/", 1)[1])
    except (IndexError, ValueError) as exc:
        raise RuntimeError(
            "Supabase no devolvió Content-Range para verificar el conteo."
        ) from exc
    if actual_count < expected_count:
        raise RuntimeError(
            f"Supabase contiene {actual_count} filas; se esperaban al menos "
            f"{expected_count}."
        )
    return actual_count


def sync_rows(
    rows: list[dict[str, Any]],
    *,
    limit: int | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> dict[str, Any]:
    supabase_url, service_key = _credentials()
    selected_rows = rows[:limit] if limit is not None else rows
    table_url = f"{supabase_url}/rest/v1/contratos_madrid"
    headers = {
        "apikey": service_key,
        "Authorization": f"Bearer {service_key}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=minimal",
    }
    batches = 0
    with httpx.Client(timeout=60) as client:
        for start in range(0, len(selected_rows), batch_size):
            batch = selected_rows[start:start + batch_size]
            response = client.post(
                table_url,
                params={"on_conflict": "registration_id"},
                headers=headers,
                json=batch,
            )
            response.raise_for_status()
            batches += 1

        sample_ids = [
            row["registration_id"]
            for row in (
                selected_rows[:3] + selected_rows[-3:]
                if len(selected_rows) > 3
                else selected_rows
            )
        ]
        verified_ids: set[str] = set()
        if sample_ids:
            response = client.get(
                table_url,
                params={
                    "select": "registration_id",
                    "registration_id": (
                        "in.(" + ",".join(quote(value, safe="") for value in sample_ids) + ")"
                    ),
                    "limit": str(len(sample_ids)),
                },
                headers={
                    **headers,
                    "Prefer": "return=representation",
                },
            )
            response.raise_for_status()
            verified_ids = {
                row["registration_id"] for row in response.json()
            }
        missing_ids = set(sample_ids) - verified_ids
        if missing_ids:
            raise RuntimeError(
                f"Supabase no devolvió {len(missing_ids)} identificadores "
                "de la muestra de verificación."
            )
        remote_count = _verify_remote_count(
            client,
            table_url,
            headers,
            len(selected_rows),
        )
    return {
        "upserted_rows": len(selected_rows),
        "batches": batches,
        "verified_sample_ids": len(sample_ids),
        "remote_table_count": remote_count,
        "partial_import": limit is not None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--reference-report",
        type=Path,
        default=DEFAULT_REFERENCE_REPORT,
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Valida el payload localmente sin contactar con Supabase.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Límite seguro para una importación de prueba explícita.",
    )
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit debe ser mayor que cero.")
    rows, manifest = load_rows(args.data_dir, args.reference_report)
    selected = rows[:args.limit] if args.limit is not None else rows
    result: dict[str, Any] = {
        "manifest": manifest,
        "selected_rows": len(selected),
        "dry_run": args.dry_run,
    }
    if not args.dry_run:
        result["sync"] = sync_rows(rows, limit=args.limit)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
