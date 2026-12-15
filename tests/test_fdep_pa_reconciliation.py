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

    def test_invalid_config_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "schema_version 1"):
            validate_config_object({"schema_version": 2})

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

    def test_category_distributions_are_separate_by_source(self):
        report = reconcile(self.left, self.right)
        self.assertEqual(report["sources"][STATEWIDE_SOURCE]["category_distribution"]["PROGRAM_ABBREV"]["ERP"], 3)
        self.assertEqual(report["sources"][ERP_SOURCE]["category_distribution"]["PROGRAM_ABBREV"]["ERP"], 4)

    def test_unmatched_key_counts_are_reported_without_values(self):
        report = reconcile(self.left, self.right)
        app = report["candidate_reconciliation"]["application_permit_number"]
        self.assertEqual(app["left_unmatched_distinct_keys"], 0)
        self.assertEqual(app["right_unmatched_distinct_keys"], 1)
        self.assertEqual(app["left_unmatched_records"], 0)
        self.assertEqual(app["right_unmatched_records"], 1)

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
