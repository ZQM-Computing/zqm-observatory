from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.assess_source_data_quality import _ensure_distinct_output, assess, validate_profile


class SourceDataQualityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = {
            "schema_version": 1,
            "profile_id": "fixture-permit-layer",
            "source_id": "fixture-source",
            "record_class": "issued_permit",
            "required_properties": ["permit_id", "status", "effective_date"],
            "expected_properties": ["permit_id", "status", "effective_date"],
            "identifier_fields": ["permit_id"],
            "allowed_geometry_types": ["Point"],
            "geographic_extent": [-82.0, 28.0, -80.0, 30.0],
            "temporal": {"field": "effective_date", "minimum": "2020-01-01", "maximum": "2026-12-31", "max_gap_days": 365},
            "allowed_values": {"status": ["issued", "closed"]},
            "allow_unexpected_properties": False,
        }
        self.good = {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "geometry": {"type": "Point", "coordinates": [-81.0, 29.0]}, "properties": {"permit_id": "P-1", "status": "issued", "effective_date": "2024-01-01"}},
                {"type": "Feature", "geometry": {"type": "Point", "coordinates": [-81.1, 29.1]}, "properties": {"permit_id": "P-2", "status": "closed", "effective_date": "2025-01-01"}},
            ],
        }

    def run_assessment(self, snapshot=None, profile=None):
        raw = json.dumps(snapshot or self.good).encode("utf-8")
        return assess(snapshot or self.good, profile or self.profile, raw)

    def test_valid_fixture_passes_with_limitations(self):
        report = self.run_assessment()
        self.assertEqual(report["status"], "passed_with_limitations")
        self.assertEqual(report["counts"]["missing_identifiers"], 0)
        self.assertEqual(report["counts"]["duplicate_identifiers"], 0)
        self.assertTrue(report["checks"]["geometry_structure"])

    def test_empty_feature_collection_does_not_pass_assessment(self):
        report = self.run_assessment({"type": "FeatureCollection", "features": []})
        self.assertEqual(report["status"], "failed")
        self.assertFalse(report["checks"]["nonempty_snapshot"])

    def test_unconfigured_checks_are_marked_not_assessed(self):
        profile = dict(self.profile)
        profile["required_properties"] = []
        profile["expected_properties"] = []
        profile["identifier_fields"] = []
        profile["allowed_values"] = {}
        profile["temporal"] = None
        profile["allow_unexpected_properties"] = True
        report = self.run_assessment(profile=profile)
        for check in (
            "required_properties", "expected_schema", "identifier_presence",
            "identifier_uniqueness", "coded_value_domains", "temporal_values",
        ):
            self.assertIsNone(report["checks"][check], check)

    def test_missing_or_null_configured_temporal_values_fail(self):
        broken = json.loads(json.dumps(self.good))
        del broken["features"][0]["properties"]["effective_date"]
        broken["features"][1]["properties"]["effective_date"] = None
        report = self.run_assessment(broken)
        self.assertEqual(report["counts"]["missing_temporal_values"], 2)
        self.assertEqual(report["counts"]["invalid_temporal_values"], 0)
        self.assertFalse(report["checks"]["temporal_values"])

    def test_duplicate_and_missing_identifiers_fail(self):
        broken = json.loads(json.dumps(self.good))
        broken["features"][1]["properties"]["permit_id"] = "P-1"
        missing = json.loads(json.dumps(broken["features"][0]))
        missing["properties"]["permit_id"] = ""
        broken["features"].append(missing)
        report = self.run_assessment(broken)
        self.assertEqual(report["counts"]["missing_identifiers"], 1)
        self.assertEqual(report["counts"]["duplicate_identifiers"], 1)
        self.assertFalse(report["checks"]["identifier_presence"])
        self.assertFalse(report["checks"]["identifier_uniqueness"])

    def test_schema_drift_and_required_fields_fail(self):
        broken = json.loads(json.dumps(self.good))
        props = broken["features"][0]["properties"]
        del props["status"]
        props["unregistered_field"] = "unexpected"
        report = self.run_assessment(broken)
        self.assertEqual(report["counts"]["missing_required_property_values"], 1)
        self.assertIn("unregistered_field", report["counts"]["unexpected_property_names"])
        self.assertFalse(report["checks"]["expected_schema"])

    def test_invalid_geometry_and_out_of_extent_fail(self):
        broken = json.loads(json.dumps(self.good))
        broken["features"][0]["geometry"]["coordinates"] = [-90.0, 29.0]
        broken["features"][1]["geometry"]["coordinates"] = [float("nan"), 29.0]
        report = self.run_assessment(broken)
        self.assertEqual(report["counts"]["features_outside_declared_extent"], 1)
        self.assertFalse(report["checks"]["geometry_structure"])

    def test_deeply_nested_geometry_collection_fails_without_recursion_error(self):
        broken = json.loads(json.dumps(self.good))
        geometry = {"type": "Point", "coordinates": [-81.0, 29.0]}
        for _ in range(40):
            geometry = {"type": "GeometryCollection", "geometries": [geometry]}
        broken["features"][0]["geometry"] = geometry
        report = self.run_assessment(broken)
        self.assertFalse(report["checks"]["geometry_structure"])
        self.assertTrue(any("geometry nesting exceeds the safety limit" in item for item in report["errors"]))

    def test_unhashable_geometry_type_values_are_reported_not_raised(self):
        broken = json.loads(json.dumps(self.good))
        broken["features"][0]["geometry"]["type"] = []
        broken["features"][1]["geometry"]["type"] = {"unexpected": "object"}
        report = self.run_assessment(broken)
        self.assertEqual(report["counts"]["invalid_geometries"], 2)
        self.assertIn("[]", report["counts"]["unexpected_geometry_types"])
        self.assertIn("{'unexpected': 'object'}", report["counts"]["unexpected_geometry_types"])
        self.assertFalse(report["checks"]["geometry_structure"])

    def test_null_required_values_and_nonfinite_extra_ordinate_fail(self):
        broken = json.loads(json.dumps(self.good))
        broken["features"][0]["properties"]["status"] = None
        broken["features"][1]["geometry"]["coordinates"] = [-81.1, 29.1, float("nan")]
        report = self.run_assessment(broken)
        self.assertEqual(report["counts"]["missing_required_property_values"], 1)
        self.assertFalse(report["checks"]["required_properties"])
        self.assertFalse(report["checks"]["geometry_structure"])

    def test_domain_and_temporal_errors_fail(self):
        broken = json.loads(json.dumps(self.good))
        broken["features"][0]["properties"]["status"] = "unknown"
        broken["features"][1]["properties"]["effective_date"] = "not-a-date"
        report = self.run_assessment(broken)
        self.assertEqual(report["counts"]["coded_value_domain_violations"], {"status": 1})
        self.assertEqual(report["counts"]["invalid_temporal_values"], 1)
        self.assertFalse(report["checks"]["coded_value_domains"])
        self.assertFalse(report["checks"]["temporal_values"])

    def test_temporal_gap_is_reported_not_promoted_to_missing_record_claim(self):
        profile = dict(self.profile)
        profile["temporal"] = {"field": "effective_date", "max_gap_days": 30}
        report = self.run_assessment(profile=profile)
        self.assertEqual(report["counts"]["temporal_gaps_exceeding_max_days"], 1)
        self.assertIn("do not prove missing source records", " ".join(report["limitations"]))

    def test_arcgis_epoch_millisecond_temporal_values_are_supported(self):
        broken = json.loads(json.dumps(self.good))
        broken["features"][0]["properties"]["effective_date"] = 1704067200000
        report = self.run_assessment(broken)
        self.assertEqual(report["counts"]["invalid_temporal_values"], 0)

    def test_boolean_schema_version_is_rejected(self):
        profile = dict(self.profile)
        profile["schema_version"] = True
        self.assertTrue(validate_profile(profile))

    def test_invalid_profile_rejected(self):
        profile = dict(self.profile)
        profile["identifier_fields"] = ["permit_id", "other_id"]
        self.assertTrue(validate_profile(profile))

    def test_report_output_cannot_overwrite_snapshot_or_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = root / "snapshot.geojson"
            profile = root / "profile.json"
            snapshot.write_text("snapshot", encoding="utf-8")
            profile.write_text("profile", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "differ from protected input"):
                _ensure_distinct_output(snapshot, [snapshot, profile])
            with self.assertRaisesRegex(ValueError, "differ from protected input"):
                _ensure_distinct_output(profile, [snapshot, profile])

    def test_report_output_cannot_alias_snapshot_through_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = root / "snapshot.geojson"
            alias = root / "report.json"
            snapshot.write_text("snapshot", encoding="utf-8")
            try:
                alias.symlink_to(snapshot)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are unavailable in this environment")
            with self.assertRaisesRegex(ValueError, "differ from protected input"):
                _ensure_distinct_output(alias, [snapshot])

    def test_report_output_cannot_alias_snapshot_through_hardlink(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            snapshot = root / "snapshot.geojson"
            alias = root / "report.json"
            snapshot.write_text("snapshot", encoding="utf-8")
            try:
                alias.hardlink_to(snapshot)
            except (OSError, NotImplementedError):
                self.skipTest("hard links are unavailable in this environment")
            with self.assertRaisesRegex(ValueError, "differ from protected input"):
                _ensure_distinct_output(alias, [snapshot])

    def test_snapshot_hash_is_exact_input_bytes(self):
        raw = json.dumps(self.good, separators=(",", ":")).encode()
        report = assess(self.good, self.profile, raw)
        import hashlib
        self.assertEqual(report["snapshot"]["sha256"], hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    unittest.main()
