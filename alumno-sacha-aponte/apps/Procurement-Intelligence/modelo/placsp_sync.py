"""Persist PLACSP feed updates using a server-side Supabase key."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
import urllib.parse
import urllib.request
from typing import Any

from placsp_connector import (
    CONTRACTS_TABLE,
    FEEDS,
    SUPABASE_HOST,
    _is_service_role_key,
    fetch_incremental,
    is_training_record,
    upsert_supabase,
)


def _request(
    project_url: str,
    api_key: str,
    table: str,
    query: dict[str, str],
    method: str = "GET",
    body: Any = None,
    timeout: int = 30,
) -> Any:
    endpoint = (
        f"{project_url.rstrip('/')}/rest/v1/{table}"
        f"?{urllib.parse.urlencode(query)}"
    )
    payload = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "apikey": api_key,
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=representation",
        },
        method=method,
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        content = response.read()
    return json.loads(content) if content else None


def _configuration() -> tuple[str, str]:
    project_url = os.getenv("SUPABASE_URL", "")
    api_key = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_SECRET_KEY")
        or ""
    )
    parsed_url = urllib.parse.urlparse(project_url)
    if parsed_url.scheme != "https" or parsed_url.hostname != SUPABASE_HOST:
        raise RuntimeError(
            f"Configura SUPABASE_URL para el proyecto {SUPABASE_HOST}."
        )
    if not _is_service_role_key(api_key):
        raise RuntimeError(
            "Configura SUPABASE_SERVICE_ROLE_KEY o SUPABASE_SECRET_KEY "
            "en el entorno; no se admite una clave publicable para importar."
        )
    return project_url, api_key


def _read_cursor(
    project_url: str,
    api_key: str,
    dataset: str,
) -> str | None:
    rows = _request(
        project_url,
        api_key,
        "placsp_sync_state",
        {
            "select": "next_cursor",
            "dataset_key": f"eq.{dataset}",
            "limit": "1",
        },
    )
    if not rows:
        return None
    return rows[0].get("next_cursor")


def _apply_tombstones(
    project_url: str,
    api_key: str,
    tombstones: list[dict[str, Any]],
    timeout: int,
) -> int:
    latest: dict[str, str] = {}
    for tombstone in tombstones:
        source_entry_id = tombstone.get("source_entry_id")
        deleted_at = tombstone.get("deleted_at")
        if not source_entry_id or not deleted_at:
            raise ValueError("Tombstone PLACSP sin ref o fecha de borrado.")
        latest[source_entry_id] = deleted_at

    for source_entry_id, deleted_at in latest.items():
        _request(
            project_url,
            api_key,
            CONTRACTS_TABLE,
            {"source_entry_id": f"eq.{source_entry_id}"},
            method="PATCH",
            body={"deleted_at": deleted_at},
            timeout=timeout,
        )
    return len(latest)


def sync_dataset(dataset: str, max_pages: int = 100, timeout: int = 30) -> dict[str, Any]:
    if dataset not in FEEDS:
        raise ValueError(f"Dataset PLACSP no reconocido: {dataset}")
    project_url, api_key = _configuration()
    cursor = _read_cursor(project_url, api_key, dataset)
    if not cursor:
        raise RuntimeError(
            "No existe cursor incremental para este dataset. Importa primero "
            "el histórico autorizado y prepara el estado inicial en "
            "placsp_sync_state; no se iniciará una carga parcial."
        )

    result = fetch_incremental(
        stop_before_url=cursor,
        max_pages=max_pages,
        dataset=dataset,
    )
    validated_records = [
        record for record in result["records"]
        if is_training_record(record)
    ]
    rows_upserted = upsert_supabase(
        validated_records,
        project_url,
        api_key,
        table=CONTRACTS_TABLE,
        timeout=timeout,
    )
    tombstones_applied = _apply_tombstones(
        project_url,
        api_key,
        result["tombstones"],
        timeout,
    )
    _request(
        project_url,
        api_key,
        "placsp_sync_state",
        {"on_conflict": "dataset_key"},
        method="POST",
        body={
            "dataset_key": dataset,
            "next_cursor": result["next_cursor"],
            "feed_updated_at": result["feed_updated_at"],
            "last_synced_at": datetime.now(timezone.utc).isoformat(),
        },
        timeout=timeout,
    )
    return {
        "dataset": dataset,
        "pages_read": result["pages"],
        "records_upserted": rows_upserted,
        "tombstones_applied": tombstones_applied,
        "next_cursor_saved": result["next_cursor"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=sorted(FEEDS), default="perfiles")
    parser.add_argument("--max-pages", type=int, default=100)
    args = parser.parse_args()
    if args.max_pages < 1:
        parser.error("--max-pages debe ser al menos 1")
    print(json.dumps(
        sync_dataset(args.dataset, max_pages=args.max_pages),
        ensure_ascii=False,
        indent=2,
    ))


if __name__ == "__main__":
    main()
