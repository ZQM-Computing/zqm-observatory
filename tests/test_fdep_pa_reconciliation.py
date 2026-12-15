from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from reconcile_fdep_pa import (  # noqa: E402
    ERP_SOURCE,
    STATEWIDE_SOURCE,
    load_config,
    load_records,
    reconcile,
    validate_config_object,
    validate_extract_manifest,
    compare_candidate,
    _parse_date,
)


class FdepPaReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.left = load_records(ROOT / "tests/fixtures/fdep-pa-statewide-synthetic.json")
        cls.right = load_records(ROOT / "tests/fixtures/fdep-pa-erp-synthetic.json")

    def test_versioned_config_drives_candidate_rules_and_field_profiles(self):
        config = load_config(ROOT / "config/fdep-pa-reconciliation.json")
        report = reconcile(self.left, self.right, config)
        self.assertEqual(report["config_id"], "fdep-pa-candidate-reconciliation")
        self.assertEqual(set(report["candidate_reconciliation"]), {rule["id"] for rule in config["candidate_rules"]})
        self.assertIn("PK_PROJECT", report["sources"][STATEWIDE_SOURCE]["field_profile"])
        self.assertNotIn("PP_PROJECT_ID", report["candidate_reconciliation"])

    def test_config_records_source_pagination_and_identifier_field_type_differences(self):
        config = load_config(ROOT / "config/fdep-pa-reconciliation.json")
        statewide = config["sources"]["statewide_pa"]["metadata"]
        erp = config["sources"]["erp_pa"]["metadata"]
        self.assertEqual(statewide["max_record_count"], 4000)
        self.assertEqual(erp["max_record_count"], 1000)
        self.assertTrue(statewide["supports_pagination"])
        self.assertTrue(erp["supports_pagination"])
        self.assertFalse(statewide["has_attachments"])
        self.assertFalse(erp["has_attachments"])
        self.assertIn("length=8", statewide["candidate_key_field_types"]["AK_SITE"])
        self.assertIn("length=30", erp["candidate_key_field_types"]["SITE_ID"])

    def test_invalid_config_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "schema_version 1"):
            validate_config_object({"schema_version": 2})

    def test_candidate_rule_cannot_reference_unmapped_source_fields(self):
        config = load_config(ROOT / "config/fdep-pa-reconciliation.json")
        config["candidate_rules"][0]["left"] = ["UNREGISTERED_ID"]
        with self.assertRaisesRegex(ValueError, "unmapped statewide PA field"):
            validate_config_object(config)

    def test_synthetic_fixtures_are_loaded_as_arcgis_attributes(self):
        self.assertEqual(len(self.left), 4)
        self.assertEqual(len(self.right), 5)
        self.assertEqual(self.left[0]["APP_PER_NO"], "ERP-100")

    def test_reports_source_counts_and_offline_controls(self):
        report = reconcile(self.left, self.right)
        self.assertEqual(report["sources"][STATEWIDE_SOURCE]["record_count"], 4)
        self.assertEqual(report["sources"][ERP_SOURCE]["record_count"], 5)
        self.assertEqual(report["controls"]["network_requests_made"], 0)
        self.assertEqual(report["controls"]["records_merged"], 0)
        self.assertFalse(report["controls"]["publication_authorized"])

    def test_application_number_overlap_is_candidate_only(self):
        report = reconcile(self.left, self.right)
        match = report["candidate_reconciliation"]["application_permit_number"]
        self.assertEqual(match["unique_on_both_sides_candidate_keys"], 2)
        self.assertEqual(match["ambiguous_overlapping_keys"], 1)
        self.assertEqual(match["decision"], "candidate_only_not_merged")

    def test_duplicate_keys_are_reported_as_ambiguous_not_deduplicated(self):
        report = reconcile(self.left, self.right)
        match = report["candidate_reconciliation"]["application_permit_number"]
        self.assertEqual(match["left_duplicate_excess"], 1)
        self.assertEqual(match["right_duplicate_excess"], 1)
        self.assertEqual(report["controls"]["records_merged"], 0)

    def test_site_and_project_candidate_rules_are_separate(self):
        report = reconcile(self.left, self.right)
        self.assertEqual(report["candidate_reconciliation"]["site_identifier"]["unique_on_both_sides_candidate_keys"], 2)
        self.assertEqual(report["candidate_reconciliation"]["project_number"]["unique_on_both_sides_candidate_keys"], 4)
        self.assertEqual(report["candidate_reconciliation"]["site_plus_project"]["unique_on_both_sides_candidate_keys"], 3)

    def test_null_rates_and_duplicate_excess_are_measured(self):
        report = reconcile(self.left, self.right)
        profile = report["sources"][ERP_SOURCE]["field_profile"]["SITE_ID"]
        self.assertEqual(profile["null_or_blank"], 1)
        self.assertEqual(profile["present"], 4)
        self.assertEqual(profile["duplicate_excess"], 1)

    def test_dates_are_summarized_without_emitting_raw_rows(self):
        report = reconcile(self.left, self.right)
        dates = report["sources"][STATEWIDE_SOURCE]["date_profile"]["AP_RCVD_DT"]
        self.assertEqual(dates["present"], 2)
        self.assertEqual(dates["unparseable_nonblank"], 0)
        self.assertTrue(dates["min_utc"].startswith("2025-12-01"))
        self.assertNotIn("Synthetic", json.dumps(report))
        self.assertNotIn("Example LLC", json.dumps(report))

    def test_category_profiles_emit_aggregate_counts_not_source_values(self):
        report = reconcile(self.left, self.right)
        statewide = report["sources"][STATEWIDE_SOURCE]["category_profile"]["PROGRAM_ABBREV"]
        erp = report["sources"][ERP_SOURCE]["category_profile"]["PROGRAM_ABBREV"]
        self.assertEqual(statewide["present"], 4)
        self.assertEqual(erp["present"], 5)
        self.assertGreaterEqual(statewide["distinct_nonblank"], 1)
        self.assertNotIn("ERP", json.dumps(statewide))
        self.assertNotIn("ERP", json.dumps(erp))

    def test_unmatched_key_counts_are_reported_without_values(self):
        report = reconcile(self.left, self.right)
        app = report["candidate_reconciliation"]["application_permit_number"]
        self.assertEqual(app["left_unmatched_distinct_keys"], 0)
        self.assertEqual(app["right_unmatched_distinct_keys"], 1)
        self.assertEqual(app["left_unmatched_records"], 0)
        self.assertEqual(app["right_unmatched_records"], 1)

    def test_candidate_report_counts_missing_key_rows_separately(self):
        result = compare_candidate([{"ID": None}, {"ID": "A"}], [{"ID": "B"}], ["ID"], ["ID"])
        self.assertEqual(result["left_missing_key_records"], 1)
        self.assertEqual(result["right_missing_key_records"], 0)
        self.assertTrue(result["unmatched_record_totals_exclude_missing_key_records"])

    def test_candidate_rules_reject_mismatched_key_widths(self):
        config = load_config(ROOT / "config/fdep-pa-reconciliation.json")
        config["candidate_rules"][0]["right"] = ["APP_NO", "SITE_ID"]
        with self.assertRaisesRegex(ValueError, "equal-width"):
            validate_config_object(config)

    def test_arcgis_epoch_milliseconds_are_not_misread_as_seconds_for_older_dates(self):
        parsed = _parse_date(100_000_000)
        self.assertEqual(parsed.year, 1970)
        self.assertEqual(parsed.month, 1)

    def test_missing_extract_manifest_is_explicitly_unverified(self):
        report = reconcile(self.left, self.right)
        self.assertEqual(report["extract_manifest"]["status"], "not_provided")

    def test_complete_extract_manifest_records_hashes_and_counts_without_query_values(self):
        manifest = {
            "schema_version": 1,
            "sources": {
                STATEWIDE_SOURCE: {
                    "retrieved_at_utc": "2026-12-15T00:00:00Z",
                    "service_metadata_url": "https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19",
                    "service_metadata_retrieved_at_utc": "2026-12-14T00:00:00Z",
                    "service_metadata_sha256": "a" * 64,
                    "query_parameters": {"where": "PROGRAM = 'ERP'", "outFields": "*"},
                    "returned_record_count": 4,
                    "pagination_complete": True,
                    "errors": [],
                },
                ERP_SOURCE: {
                    "retrieved_at_utc": "2026-12-15T00:00:00Z",
                    "service_metadata_url": "https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3",
                    "service_metadata_retrieved_at_utc": "2026-12-14T00:00:00Z",
                    "service_metadata_sha256": "b" * 64,
                    "query_parameters": {"where": "1=1", "outFields": "*"},
                    "returned_record_count": 5,
                    "pagination_complete": True,
                    "errors": [],
                },
            },
        }
        report = reconcile(self.left, self.right, extract_manifest=manifest)
        self.assertEqual(report["extract_manifest"]["status"], "manifest_consistent")
        self.assertTrue(report["extract_manifest"]["sources"][STATEWIDE_SOURCE]["record_count_matches"])
        self.assertNotIn("PROGRAM = 'ERP'", json.dumps(report))
        self.assertEqual(report["extract_manifest"]["sources"][STATEWIDE_SOURCE]["query_parameters_sha256"], __import__("hashlib").sha256(json.dumps(manifest["sources"][STATEWIDE_SOURCE]["query_parameters"], sort_keys=True, separators=(",", ":")).encode()).hexdigest())

    def test_incomplete_or_count_mismatched_extract_manifest_is_not_complete(self):
        manifest = {
            "schema_version": 1,
            "sources": {},
        }
        for source_id, count in ((STATEWIDE_SOURCE, 4), (ERP_SOURCE, 5)):
            manifest["sources"][source_id] = {
                "retrieved_at_utc": "2026-12-15T00:00:00Z",
                "service_metadata_url": "https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19",
                "service_metadata_retrieved_at_utc": "2026-12-14T00:00:00Z",
                "service_metadata_sha256": "c" * 64,
                "query_parameters": {},
                "returned_record_count": count + (1 if source_id == ERP_SOURCE else 0),
                "pagination_complete": source_id == STATEWIDE_SOURCE,
                "errors": ["page timeout"] if source_id == ERP_SOURCE else [],
            }
        result = validate_extract_manifest(manifest, 4, 5)
        self.assertEqual(result["status"], "partial_or_inconsistent")
        self.assertEqual(result["sources"][ERP_SOURCE]["error_count"], 1)
        self.assertFalse(result["sources"][ERP_SOURCE]["record_count_matches"])

    def test_extract_manifest_rejects_unconfigured_metadata_endpoint(self):
        item = {
            "retrieved_at_utc": "2026-12-15T00:00:00Z",
            "service_metadata_url": "https://wrong.example/layers",
            "service_metadata_retrieved_at_utc": "2026-12-14T00:00:00Z",
            "service_metadata_sha256": "a" * 64,
            "query_parameters": {},
            "returned_record_count": 0,
            "pagination_complete": True,
            "errors": [],
        }
        with self.assertRaisesRegex(ValueError, "does not match the configured"):
            validate_extract_manifest(
                {"schema_version": 1, "sources": {STATEWIDE_SOURCE: item}},
                0,
                0,
                {STATEWIDE_SOURCE: "https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19"},
            )

    def test_extract_manifest_requires_metadata_fingerprint(self):
        item = {
            "retrieved_at_utc": "2026-12-15T00:00:00Z",
            "service_metadata_url": "https://example.invalid/layers",
            "service_metadata_retrieved_at_utc": "2026-12-14T00:00:00Z",
            "query_parameters": {},
            "returned_record_count": 0,
            "pagination_complete": True,
            "errors": [],
        }
        with self.assertRaisesRegex(ValueError, "service_metadata_sha256"):
            validate_extract_manifest({"schema_version": 1, "sources": {STATEWIDE_SOURCE: item}}, 0, 0)

    def test_punctuation_is_not_removed_during_identifier_normalization(self):
        from reconcile_fdep_pa import compare_candidate
        left = [{"ID": "A-100"}]
        right = [{"ID": "A100"}]
        result = compare_candidate(left, right, ["ID"], ["ID"])
        self.assertEqual(result["overlapping_distinct_keys"], 0)

    def test_geojson_and_csv_inputs_are_supported(self):
        with tempfile.TemporaryDirectory() as temp:
            geo = Path(temp) / "input.geojson"
            geo.write_text(json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"APP_NO": "A"}, "geometry": None}]}), encoding="utf-8")
            self.assertEqual(load_records(geo), [{"APP_NO": "A"}])
            csv_path = Path(temp) / "input.csv"
            csv_path.write_text("APP_NO,SITE_ID\nA,S1\n", encoding="utf-8")
            self.assertEqual(load_records(csv_path), [{"APP_NO": "A", "SITE_ID": "S1"}])


if __name__ == "__main__":
    unittest.main()
