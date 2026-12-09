"""Read and normalize public PLACSP Atom feeds."""

from __future__ import annotations

import argparse
import base64
from datetime import date
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


FEEDS = {
    "perfiles": {
        "feed_url": (
            "https://contrataciondelsectorpublico.gob.es/sindicacion/"
            "sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom"
        ),
        "archive_stem": "licitacionesPerfilesContratanteCompleto3",
        "path": "sindicacion_643",
    },
    "agregadas": {
        "feed_url": (
            "https://contrataciondelsectorpublico.gob.es/sindicacion/"
            "sindicacion_1044/PlataformasAgregadasSinMenores.atom"
        ),
        "archive_stem": "PlataformasAgregadasSinMenores",
        "path": "sindicacion_1044",
    },
    "menores": {
        "feed_url": (
            "https://contrataciondelsectorpublico.gob.es/sindicacion/"
            "sindicacion_1143/contratosMenoresPerfilesContratantes.atom"
        ),
        "archive_stem": "contratosMenoresPerfilesContratantes",
        "path": "sindicacion_1143",
    },
}
FEED_URL = FEEDS["perfiles"]["feed_url"]
SUPABASE_HOST = "ikedmkwmkqwkgsnthvre.supabase.co"
CONTRACTS_TABLE = "contratos_publicos_es"
ALLOWED_HOSTS = {
    "contrataciondelsectorpublico.gob.es",
    "contrataciondelestado.es",
}

TARGET_CPV_PREFIX = "7934"
# CODICE TenderResultCode: awarded or formalized.
TRAINING_RESULT_CODES = {"8", "9"}
MAX_PAGE_BYTES = 30 * 1024 * 1024

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "cbc": (
        "urn:dgpe:names:draft:codice:schema:xsd:"
        "CommonBasicComponents-2"
    ),
    "cac": (
        "urn:dgpe:names:draft:codice:schema:xsd:"
        "CommonAggregateComponents-2"
    ),
    "place": (
        "urn:dgpe:names:draft:codice-place-ext:schema:xsd:"
        "CommonAggregateComponents-2"
    ),
    "place_cbc": (
        "urn:dgpe:names:draft:codice-place-ext:schema:xsd:"
        "CommonBasicComponents-2"
    ),
    "atom_tombstone": "http://purl.org/atompub/tombstones/1.0",
}


def _text(node: ET.Element | None, path: str) -> str:
    if node is None:
        return ""
    value = node.findtext(path, default="", namespaces=NS)
    return value.strip()


def _amount(
    result: ET.Element | None,
    tag: str,
) -> tuple[str | None, str | None]:
    if result is None:
        return None, None
    element = result.find(
        f"cac:AwardedTenderedProject/cac:LegalMonetaryTotal/{tag}",
        NS,
    )
    if element is None or not element.text:
        return None, None
    try:
        value = Decimal(element.text.strip())
    except InvalidOperation:
        return None, element.attrib.get("currencyID")
    return str(value), element.attrib.get("currencyID")


def normalize_entry(
    entry: ET.Element,
    dataset: str = "perfiles",
) -> list[dict[str, Any]]:
    folder = entry.find("place:ContractFolderStatus", NS)
    if folder is None:
        return []

    folder_id = _text(folder, "cbc:ContractFolderID")
    if not folder_id:
        return []

    cpv_codes = sorted({
        (element.text or "").strip()
        for element in folder.findall(
            "cac:ProcurementProject/"
            "cac:RequiredCommodityClassification/"
            "cbc:ItemClassificationCode",
            NS,
        )
        if element.text and element.text.strip()
    })
    results = folder.findall("cac:TenderResult", NS) or [None]
    source_link = entry.find("atom:link", NS)
    source_entry_id = _text(entry, "atom:id")
    updated_at = _text(entry, "atom:updated")
    records = []

    for result_index, result in enumerate(results):
        award_contract_id = _text(result, "cac:Contract/cbc:ID")
        award_lot_id = _text(
            result,
            "cac:AwardedTenderedProject/cbc:ProcurementProjectLotID",
        )
        contract_key = (
            f"{dataset}::{folder_id}::{award_contract_id}"
            if award_contract_id
            else (
                f"{dataset}::{folder_id}::entry::{source_entry_id}"
                f"::result::{result_index}"
            )
        )
        amount_net, currency_net = _amount(result, "cbc:TaxExclusiveAmount")
        amount_gross, currency_gross = _amount(result, "cbc:PayableAmount")
        duration = folder.find(
            "cac:ProcurementProject/cac:PlannedPeriod/cbc:DurationMeasure",
            NS,
        )
        records.append({
            "source_dataset": dataset,
            "contract_key": contract_key,
            "contract_folder_id": folder_id,
            "award_contract_id": award_contract_id or None,
            "award_lot_id": award_lot_id or None,
            "source_entry_id": source_entry_id or None,
            "title": _text(entry, "atom:title") or None,
            "buyer_name": _text(
                folder,
                "place:LocatedContractingParty/"
                "cac:Party/cac:PartyName/cbc:Name",
            ) or None,
            "cpv_codes": cpv_codes,
            "contract_type_code": _text(
                folder,
                "cac:ProcurementProject/cbc:TypeCode",
            ) or None,
            "status_code": _text(
                folder,
                "place_cbc:ContractFolderStatusCode",
            ) or None,
            "result_code": _text(result, "cbc:ResultCode") or None,
            "location_country_code": _text(
                folder,
                "cac:ProcurementProject/"
                "cac:RealizedLocation/cac:Address/"
                "cac:Country/cbc:IdentificationCode",
            ) or None,
            "award_date": _text(result, "cbc:AwardDate") or None,
            "awardee_name": _text(
                result,
                "cac:WinningParty/cac:PartyName/cbc:Name",
            ) or None,
            "award_amount_net": amount_net,
            "award_currency_net": currency_net,
            "award_amount_gross": amount_gross,
            "award_currency_gross": currency_gross,
            "duration_value": (
                duration.text.strip()
                if duration is not None and duration.text
                else None
            ),
            "duration_unit": (
                duration.attrib.get("unitCode")
                if duration is not None
                else None
            ),
            "source_url": (
                source_link.attrib.get("href")
                if source_link is not None
                else None
            ),
            "source_updated_at": updated_at or None,
        })
    return records


def is_target_service(record: dict[str, Any]) -> bool:
    return (
        record.get("contract_type_code") == "2"
        and any(
            str(cpv).startswith(TARGET_CPV_PREFIX)
            for cpv in record.get("cpv_codes", [])
        )
    )


def is_training_record(record: dict[str, Any]) -> bool:
    if not is_target_service(record):
        return False
    if record.get("result_code") not in TRAINING_RESULT_CODES:
        return False
    if record.get("location_country_code") != "ES":
        return False
    try:
        date.fromisoformat(record["award_date"])
    except (KeyError, TypeError, ValueError):
        return False
    if not record.get("award_contract_id") or not record.get("awardee_name"):
        return False
    if record.get("award_currency_net") != "EUR":
        return False
    raw_amount = record.get("award_amount_net")
    if raw_amount is None:
        return False
    try:
        amount = Decimal(raw_amount)
    except InvalidOperation:
        return False
    return amount > 0


def deduplicate_records(
    records: Iterable[dict[str, Any]],
) -> list[dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for record in records:
        key = record["contract_key"]
        current = latest.get(key)
        if current is None or (
            record.get("source_updated_at") or "",
            record.get("source_entry_id") or "",
        ) >= (
            current.get("source_updated_at") or "",
            current.get("source_entry_id") or "",
        ):
            latest[key] = record
    return list(latest.values())


def parse_atom(
    xml_bytes: bytes,
    dataset: str = "perfiles",
) -> dict[str, Any]:
    root = ET.fromstring(xml_bytes)
    records = []
    for entry in root.findall("atom:entry", NS):
        records.extend(normalize_entry(entry, dataset))
    tombstones = [
        {
            "source_entry_id": element.attrib.get("ref"),
            "deleted_at": element.attrib.get("when"),
        }
        for element in root.findall("atom_tombstone:deleted-entry", NS)
    ]
    next_url = next(
        (
            element.attrib.get("href")
            for element in root.findall("atom:link", NS)
            if element.attrib.get("rel") == "next"
        ),
        None,
    )
    return {
        "feed_updated_at": _text(root, "atom:updated") or None,
        "records": records,
        "tombstones": tombstones,
        "next_url": next_url,
    }


def _validate_feed_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("Solo se admiten URLs HTTPS oficiales de PLACSP.")


def fetch_page(
    url: str,
    timeout: int = 45,
    dataset: str = "perfiles",
) -> dict[str, Any]:
    _validate_feed_url(url)
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/atom+xml, application/xml",
            "User-Agent": "ProcurementIntelligenceAI/0.1",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        content = response.read(MAX_PAGE_BYTES + 1)
    if len(content) > MAX_PAGE_BYTES:
        raise ValueError("El feed excede el límite de tamaño permitido.")
    parsed = parse_atom(content, dataset)
    parsed["page_url"] = url
    return parsed


def fetch_incremental(
    feed_url: str | None = None,
    stop_before_url: str | None = None,
    max_pages: int = 20,
    dataset: str = "perfiles",
) -> dict[str, Any]:
    if max_pages < 1:
        raise ValueError("max_pages debe ser al menos 1.")
    if dataset not in FEEDS:
        raise ValueError(f"Dataset PLACSP no reconocido: {dataset}")

    current_url: str | None = feed_url or FEEDS[dataset]["feed_url"]
    visited: set[str] = set()
    records = []
    tombstones = []
    pages = 0
    latest_feed_update = None

    while current_url:
        if current_url == stop_before_url:
            break
        if current_url in visited:
            raise ValueError("El feed contiene un ciclo en sus enlaces next.")
        visited.add(current_url)
        page = fetch_page(current_url, dataset=dataset)
        pages += 1
        records.extend(page["records"])
        tombstones.extend(page["tombstones"])
        latest_feed_update = page["feed_updated_at"] or latest_feed_update
        next_url = page["next_url"]

        if not next_url or next_url == stop_before_url:
            current_url = next_url
            break
        _validate_feed_url(next_url)
        if pages >= max_pages:
            raise RuntimeError(
                "Se alcanzó max_pages antes de terminar el intervalo; "
                "aumenta el límite y vuelve a ejecutar."
            )
        current_url = next_url

    return {
        "pages": pages,
        "feed_updated_at": latest_feed_update,
        "records": deduplicate_records(records),
        "tombstones": tombstones,
        "next_cursor": current_url,
    }


def read_atom_archive(
    path: str | Path,
    dataset: str = "perfiles",
) -> list[dict[str, Any]]:
    if dataset not in FEEDS:
        raise ValueError(f"Dataset PLACSP no reconocido: {dataset}")
    records = []
    deleted_entry_ids = set()
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(".atom"):
                continue
            with archive.open(name) as stream:
                root = ET.parse(stream).getroot()
            for entry in root.findall("atom:entry", NS):
                records.extend(normalize_entry(entry, dataset))
            deleted_entry_ids.update(
                element.attrib.get("ref")
                for element in root.findall(
                    "atom_tombstone:deleted-entry",
                    NS,
                )
                if element.attrib.get("ref")
            )
    active_records = (
        record
        for record in records
        if record.get("source_entry_id") not in deleted_entry_ids
    )
    return deduplicate_records(active_records)


def archive_url(
    dataset: str,
    year: int,
    month: int | None = None,
) -> str:
    if dataset not in FEEDS:
        raise ValueError(f"Dataset PLACSP no reconocido: {dataset}")
    if year < 2012 or year > 9999:
        raise ValueError("Año de archivo fuera del rango admitido.")
    if month is not None and not 1 <= month <= 12:
        raise ValueError("El mes debe estar entre 1 y 12.")
    config = FEEDS[dataset]
    suffix = f"_{year}{month:02d}" if month is not None else f"_{year}"
    return (
        "https://contrataciondelsectorpublico.gob.es/sindicacion/"
        f"{config['path']}/{config['archive_stem']}{suffix}.zip"
    )


def upsert_supabase(
    records: list[dict[str, Any]],
    project_url: str,
    api_key: str,
    table: str = CONTRACTS_TABLE,
    timeout: int = 30,
) -> int:
    if not re.fullmatch(r"[a-z][a-z0-9_]*", table):
        raise ValueError("Nombre de tabla no válido.")
    project = urllib.parse.urlparse(project_url)
    if project.scheme != "https" or project.hostname != SUPABASE_HOST:
        raise ValueError(
            f"La sincronización solo admite el proyecto Supabase {SUPABASE_HOST}."
        )
    if not _is_service_role_key(api_key):
        raise ValueError(
            "La sincronización requiere una clave administrativa de Supabase "
            "guardada solo en SUPABASE_SERVICE_ROLE_KEY o SUPABASE_SECRET_KEY."
        )

    inserted = 0
    endpoint = (
        f"{project_url.rstrip('/')}/rest/v1/{table}"
        "?on_conflict=contract_key"
    )
    for offset in range(0, len(records), 200):
        batch = records[offset:offset + 200]
        request = urllib.request.Request(
            endpoint,
            data=json.dumps(batch).encode("utf-8"),
            headers={
                "apikey": api_key,
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Prefer": "resolution=merge-duplicates,return=minimal",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            if response.status not in (200, 201, 204):
                raise RuntimeError(
                    f"Supabase rechazó el upsert: HTTP {response.status}"
                )
        inserted += len(batch)
    return inserted


def _is_service_role_key(api_key: str) -> bool:
    if api_key.startswith("sb_secret_"):
        return True
    parts = api_key.split(".")
    if len(parts) != 3:
        return False
    try:
        payload = parts[1] + "=" * (-len(parts[1]) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except (ValueError, json.JSONDecodeError):
        return False
    return isinstance(claims, dict) and claims.get("role") == "service_role"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", help="Archivo ZIP oficial con feeds Atom.")
    parser.add_argument("--dataset", choices=sorted(FEEDS), default="perfiles")
    parser.add_argument("--feed-url")
    parser.add_argument("--max-pages", type=int, default=20)
    args = parser.parse_args()

    if args.archive:
        records = read_atom_archive(args.archive, args.dataset)
        pages = None
        feed_updated_at = None
        tombstones = []
        next_cursor = None
    else:
        result = fetch_incremental(
            feed_url=args.feed_url,
            max_pages=args.max_pages,
            dataset=args.dataset,
        )
        records = result["records"]
        pages = result["pages"]
        feed_updated_at = result["feed_updated_at"]
        tombstones = result["tombstones"]
        next_cursor = result["next_cursor"]

    report = {
        "source": f"Ministerio de Hacienda / PLACSP ({args.dataset})",
        "feed_updated_at": feed_updated_at,
        "pages_read": pages,
        "records_after_deduplication": len(records),
        "candidate_target_services": sum(
            is_target_service(record) for record in records
        ),
        "valid_training_records": sum(
            is_training_record(record) for record in records
        ),
        "tombstones": len(tombstones),
        "next_cursor": next_cursor,
        "database_write_performed": False,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
