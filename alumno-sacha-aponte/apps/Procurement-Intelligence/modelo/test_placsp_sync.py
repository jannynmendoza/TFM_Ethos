import base64
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parent))
import placsp_connector as placsp
import placsp_sync


def _jwt_with_role(role):
    claims = base64.urlsafe_b64encode(
        json.dumps({"role": role}).encode("utf-8")
    ).decode("ascii").rstrip("=")
    return f"header.{claims}.signature"


class TestPlacspSync(unittest.TestCase):
    def test_requires_existing_cursor_before_incremental_sync(self):
        with (
            patch.object(
                placsp_sync,
                "_configuration",
                return_value=("https://example.supabase.co", ""),
            ),
            patch.object(placsp_sync, "_read_cursor", return_value=None),
            patch.object(placsp_sync, "fetch_incremental") as fetch,
        ):
            with self.assertRaisesRegex(RuntimeError, "No existe cursor"):
                placsp_sync.sync_dataset("perfiles")

        fetch.assert_not_called()

    def test_persists_rows_and_sync_state_after_incremental_fetch(self):
        valid_record = {
            "contract_key": "perfiles::folder::award",
            "contract_type_code": "2",
            "cpv_codes": ["79342000"],
            "result_code": "8",
            "location_country_code": "ES",
            "award_date": "2025-01-30",
            "award_contract_id": "award",
            "awardee_name": "Proveedor de prueba",
            "award_currency_net": "EUR",
            "award_amount_net": "12500.50",
        }
        fetched = {
            "pages": 2,
            "records": [
                valid_record,
                {"contract_key": "perfiles::folder::missing-id"},
            ],
            "tombstones": [{"source_entry_id": "deleted", "deleted_at": "2025-01-01T00:00:00Z"}],
            "next_cursor": "https://feed.example/next.atom",
            "feed_updated_at": "2025-01-02T00:00:00Z",
        }
        with (
            patch.object(
                placsp_sync,
                "_configuration",
                return_value=("https://example.supabase.co", ""),
            ),
            patch.object(
                placsp_sync,
                "_read_cursor",
                return_value="https://feed.example/old.atom",
            ),
            patch.object(placsp_sync, "fetch_incremental", return_value=fetched),
            patch.object(placsp_sync, "upsert_supabase", return_value=1) as upsert,
            patch.object(placsp_sync, "_apply_tombstones", return_value=1),
            patch.object(placsp_sync, "_request") as request,
        ):
            result = placsp_sync.sync_dataset("perfiles")

        self.assertEqual(result["records_upserted"], 1)
        upsert.assert_called_once()
        self.assertEqual(
            upsert.call_args.args[0],
            [valid_record],
        )
        self.assertEqual(
            upsert.call_args.kwargs["table"],
            "contratos_publicos_es",
        )
        request.assert_called_once()
        self.assertEqual(request.call_args.kwargs["body"]["next_cursor"], fetched["next_cursor"])

    def test_tombstones_are_applied_once_per_source_entry(self):
        tombstones = [
            {"source_entry_id": "entry-1", "deleted_at": "2025-01-01T00:00:00Z"},
            {"source_entry_id": "entry-1", "deleted_at": "2025-01-02T00:00:00Z"},
        ]
        with patch.object(placsp_sync, "_request") as request:
            count = placsp_sync._apply_tombstones(
                "https://example.supabase.co",
                "",
                tombstones,
                timeout=1,
            )

        self.assertEqual(count, 1)
        request.assert_called_once()
        self.assertEqual(
            request.call_args.kwargs["body"]["deleted_at"],
            "2025-01-02T00:00:00Z",
        )

    def test_rejects_tombstones_without_required_fields(self):
        with self.assertRaisesRegex(ValueError, "sin ref o fecha"):
            placsp_sync._apply_tombstones(
                "https://example.supabase.co",
                "",
                [{"source_entry_id": "entry-1"}],
                timeout=1,
            )

    def test_only_service_role_or_secret_keys_are_accepted_for_upsert(self):
        self.assertTrue(placsp._is_service_role_key(_jwt_with_role("service_role")))
        self.assertFalse(placsp._is_service_role_key(_jwt_with_role("anon")))
        self.assertFalse(placsp._is_service_role_key(""))


if __name__ == "__main__":
    unittest.main()
