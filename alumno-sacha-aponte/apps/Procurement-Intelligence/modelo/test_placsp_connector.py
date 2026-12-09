import copy
import tempfile
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile


sys.path.insert(0, str(Path(__file__).resolve().parent))
import placsp_connector as placsp


ATOM_FIXTURE = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:cbc="urn:dgpe:names:draft:codice:schema:xsd:CommonBasicComponents-2"
      xmlns:cac="urn:dgpe:names:draft:codice:schema:xsd:CommonAggregateComponents-2"
      xmlns:place="urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonAggregateComponents-2"
      xmlns:placecbc="urn:dgpe:names:draft:codice-place-ext:schema:xsd:CommonBasicComponents-2"
      xmlns:at="http://purl.org/atompub/tombstones/1.0">
  <updated>2025-01-31T12:00:00+01:00</updated>
  <link rel="next" href="https://contrataciondelestado.es/page-2.atom"/>
  <entry>
    <id>https://contrataciondelestado.es/sindicacion/123</id>
    <link href="https://contrataciondelestado.es/contract/123"/>
    <title>Campaña de marketing</title>
    <updated>2025-01-31T11:00:00+01:00</updated>
    <place:ContractFolderStatus>
      <cbc:ContractFolderID>FOLDER-123</cbc:ContractFolderID>
      <placecbc:ContractFolderStatusCode>ADJ</placecbc:ContractFolderStatusCode>
      <place:LocatedContractingParty>
        <cac:Party><cac:PartyName><cbc:Name>Entidad compradora</cbc:Name></cac:PartyName></cac:Party>
      </place:LocatedContractingParty>
      <cac:ProcurementProject>
        <cbc:TypeCode>2</cbc:TypeCode>
        <cac:RealizedLocation>
          <cac:Address><cac:Country><cbc:IdentificationCode>ES</cbc:IdentificationCode></cac:Country></cac:Address>
        </cac:RealizedLocation>
        <cac:RequiredCommodityClassification>
          <cbc:ItemClassificationCode>79342000</cbc:ItemClassificationCode>
        </cac:RequiredCommodityClassification>
        <cac:PlannedPeriod><cbc:DurationMeasure unitCode="MON">10</cbc:DurationMeasure></cac:PlannedPeriod>
      </cac:ProcurementProject>
      <cac:TenderResult>
        <cbc:ResultCode listURI="http://contrataciondelestado.es/codice/cl/2.09/TenderResultCode-2.09.gc">8</cbc:ResultCode>
        <cbc:AwardDate>2025-01-30</cbc:AwardDate>
        <cac:Contract><cbc:ID>LOT-1</cbc:ID></cac:Contract>
        <cac:WinningParty><cac:PartyName><cbc:Name>Proveedor adjudicatario</cbc:Name></cac:PartyName></cac:WinningParty>
        <cac:AwardedTenderedProject><cac:LegalMonetaryTotal>
          <cbc:TaxExclusiveAmount currencyID="EUR">12500.50</cbc:TaxExclusiveAmount>
          <cbc:PayableAmount currencyID="EUR">15125.61</cbc:PayableAmount>
        </cac:LegalMonetaryTotal><cbc:ProcurementProjectLotID>LOT-1</cbc:ProcurementProjectLotID></cac:AwardedTenderedProject>
      </cac:TenderResult>
    </place:ContractFolderStatus>
  </entry>
  <at:deleted-entry ref="https://contrataciondelestado.es/sindicacion/old" when="2025-01-31T12:00:00Z"/>
</feed>
""".encode("utf-8")


class TestPlacspConnector(unittest.TestCase):
    def test_normalizes_award_and_filters_trainable_record(self):
        parsed = placsp.parse_atom(ATOM_FIXTURE)
        record = parsed["records"][0]

        self.assertEqual(
            record["contract_key"],
            "perfiles::FOLDER-123::LOT-1",
        )
        self.assertEqual(record["cpv_codes"], ["79342000"])
        self.assertEqual(record["award_date"], "2025-01-30")
        self.assertEqual(record["result_code"], "8")
        self.assertEqual(record["award_amount_net"], "12500.50")
        self.assertEqual(record["award_amount_gross"], "15125.61")
        self.assertEqual(record["award_lot_id"], "LOT-1")
        self.assertEqual(record["awardee_name"], "Proveedor adjudicatario")
        self.assertEqual(record["duration_unit"], "MON")
        self.assertTrue(placsp.is_training_record(record))

    def test_target_cpv_scope_includes_7934_subcodes_but_not_public_relations(self):
        parsed = placsp.parse_atom(ATOM_FIXTURE)
        record = parsed["records"][0]

        self.assertTrue(placsp.is_target_service({
            **record,
            "cpv_codes": ["79342300"],
        }))
        self.assertFalse(placsp.is_target_service({
            **record,
            "cpv_codes": ["79416000"],
        }))

    def test_excludes_non_eur_missing_amount_and_non_service_rows(self):
        parsed = placsp.parse_atom(ATOM_FIXTURE)
        record = parsed["records"][0]

        self.assertFalse(placsp.is_training_record({
            **record,
            "award_currency_net": "USD",
        }))
        self.assertFalse(placsp.is_training_record({
            **record,
            "award_amount_net": None,
        }))
        self.assertFalse(placsp.is_training_record({
            **record,
            "contract_type_code": "1",
        }))
        self.assertFalse(placsp.is_training_record({
            **record,
            "award_date": "not-a-date",
        }))
        self.assertFalse(placsp.is_training_record({
            **record,
            "location_country_code": "UY",
        }))
        self.assertFalse(placsp.is_training_record({
            **record,
            "location_country_code": None,
        }))
        self.assertFalse(placsp.is_training_record({
            **record,
            "award_contract_id": None,
        }))
        self.assertFalse(placsp.is_training_record({
            **record,
            "awardee_name": None,
        }))
        self.assertFalse(placsp.is_training_record({
            **record,
            "result_code": "3",
        }))

    def test_collects_pagination_and_tombstones(self):
        parsed = placsp.parse_atom(ATOM_FIXTURE)

        self.assertEqual(
            parsed["next_url"],
            "https://contrataciondelestado.es/page-2.atom",
        )
        self.assertEqual(
            parsed["tombstones"][0]["source_entry_id"],
            "https://contrataciondelestado.es/sindicacion/old",
        )

    def test_deduplicates_contract_revisions_by_latest_update(self):
        parsed = placsp.parse_atom(ATOM_FIXTURE)
        first = parsed["records"][0]
        older = {**first, "source_updated_at": "2025-01-01T00:00:00Z"}

        records = placsp.deduplicate_records([first, older])

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["source_updated_at"], first["source_updated_at"])

    def test_keeps_multiple_results_without_contract_ids_separate(self):
        root = placsp.ET.fromstring(ATOM_FIXTURE)
        entry = root.find("atom:entry", placsp.NS)
        folder = entry.find("place:ContractFolderStatus", placsp.NS)
        result = folder.find("cac:TenderResult", placsp.NS)
        result.find("cac:Contract/cbc:ID", placsp.NS).text = ""
        folder.append(copy.deepcopy(result))

        records = placsp.normalize_entry(entry)

        self.assertEqual(len(records), 2)
        self.assertNotEqual(records[0]["contract_key"], records[1]["contract_key"])

    def test_rejects_non_official_feed_hosts(self):
        with self.assertRaises(ValueError):
            placsp.fetch_page("https://example.com/feed.atom")

    def test_incremental_stop_cursor_does_not_fetch_old_page(self):
        first_page = placsp.parse_atom(ATOM_FIXTURE)
        first_page["page_url"] = placsp.FEED_URL
        with patch.object(placsp, "fetch_page", return_value=first_page) as fetch:
            result = placsp.fetch_incremental(
                stop_before_url=first_page["next_url"],
            )

        fetch.assert_called_once_with(
            placsp.FEED_URL,
            dataset="perfiles",
        )
        self.assertEqual(result["pages"], 1)
        self.assertEqual(result["next_cursor"], first_page["next_url"])

    def test_builds_only_official_archive_urls(self):
        self.assertEqual(
            placsp.archive_url("perfiles", 2025, 1),
            "https://contrataciondelsectorpublico.gob.es/sindicacion/"
            "sindicacion_643/"
            "licitacionesPerfilesContratanteCompleto3_202501.zip",
        )
        with self.assertRaises(ValueError):
            placsp.archive_url("perfiles", 2025, 13)

    def test_reads_atom_members_from_local_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "feed.zip"
            with ZipFile(archive_path, "w") as archive:
                archive.writestr("feed.atom", ATOM_FIXTURE)

            records = placsp.read_atom_archive(archive_path)

        self.assertEqual(len(records), 1)
        self.assertTrue(placsp.is_training_record(records[0]))

    def test_archive_tombstone_removes_deleted_entry(self):
        atom_with_deleted_entry = ATOM_FIXTURE.replace(
            b"https://contrataciondelestado.es/sindicacion/old",
            b"https://contrataciondelestado.es/sindicacion/123",
        )
        with tempfile.TemporaryDirectory() as directory:
            archive_path = Path(directory) / "feed.zip"
            with ZipFile(archive_path, "w") as archive:
                archive.writestr("feed.atom", atom_with_deleted_entry)

            records = placsp.read_atom_archive(archive_path)

        self.assertEqual(records, [])


if __name__ == "__main__":
    unittest.main()
