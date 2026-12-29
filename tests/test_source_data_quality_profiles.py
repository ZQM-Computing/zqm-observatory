from __future__ import annotations

import json
import unittest
from pathlib import Path

from scripts.assess_source_data_quality import validate_profile
from scripts.validate_florida_environmental_evidence_matrix import validate_matrix

ROOT = Path(__file__).resolve().parents[1]
PROFILE_DIR = ROOT / "config" / "source-data-quality"


class SourceDataQualityProfileInventoryTests(unittest.TestCase):
    def test_all_nine_erp_metadata_profiles_are_present_and_conservative(self):
        expected = {
            "fdep-erp-spgp-eligible-layer-v1": "Point",
            "fdep-erp-2007-present-published-layer-v1": "Point",
            "fdep-erp-historic-layer-v1": "MultiPoint",
            "fdep-erp-pa-applications-layer-v1": "Point",
            "fdep-erp-compliance-enforcement-layer-v1": "Point",
            "fdep-erp-easement-event-points-layer-v1": "Point",
            "fdep-erp-inspection-status-layer-v1": "Point",
            "fdep-erp-broward-delegation-areas-layer-v1": "Polygon",
            "fdep-mapdirect-erp-easement-areas-layer-v1": "Polygon",
        }
        found = {}
        for path in sorted(PROFILE_DIR.glob("*.metadata-profile.json")):
            profile = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(validate_profile(profile), [], path.name)
            found[profile["profile_id"]] = profile
        self.assertEqual(set(found), set(expected))
        for profile_id, geometry in expected.items():
            profile = found[profile_id]
            self.assertEqual(profile["allowed_geometry_types"], [geometry])
            self.assertEqual(profile["required_properties"], [])
            self.assertEqual(profile["identifier_fields"], [])
            self.assertTrue(profile["allow_unexpected_properties"])

    def test_matrix_validator_reports_unhashable_register_ids_without_crashing(self):
        matrix = {
            "policy": {
                "collection_authorized": False,
                "publication_authorized": False,
                "authenticated_automation_allowed": False,
                "access_control_bypass_allowed": False,
                "unlinked_identifier_enumeration_allowed": False,
                "rights_register_is_authoritative": True,
                "unknown_or_unregistered_rights_block_operations": True,
            },
            "sources": [{
                "id": "test-source",
                "authority_id": [],
                "source_url": "https://example.com",
                "rights_status": "not_registered_blocked",
                "known_exclusions": ["unknown"],
                "next_validation": "review",
            }],
        }
        authorities = {"authorities": [{"id": []}]}
        catalog = {"sources": [{"id": {}, "authority_id": []}]}
        rights = {"sources": [{"id": []}]}
        errors = validate_matrix(matrix, authorities, catalog, rights)
        self.assertTrue(any("authorities[0].id" in item for item in errors))
        self.assertTrue(any("catalog.sources[0].id" in item for item in errors))
        self.assertTrue(any("rights.sources[0].id" in item for item in errors))
        self.assertTrue(any("authority_id does not resolve" in item for item in errors))

    def test_easement_areas_profile_is_separate_from_open_data_points(self):
        areas_path = (
            PROFILE_DIR / "fdep-mapdirect-erp-conservation-easement-areas.metadata-profile.json"
        )
        points_path = PROFILE_DIR / "fdep-erp-layer-5-easement-events.metadata-profile.json"
        areas = json.loads(areas_path.read_text(encoding="utf-8"))
        points = json.loads(points_path.read_text(encoding="utf-8"))
        self.assertNotEqual(areas["source_id"], points["source_id"])
        self.assertEqual(areas["allowed_geometry_types"], ["Polygon"])
        self.assertEqual(points["allowed_geometry_types"], ["Point"])
        self.assertIsNone(areas["temporal"])
        self.assertIsNone(points["temporal"])

    def test_rights_register_and_matrix_keep_every_erp_layer_blocked(self):
        matrix_path = ROOT / "config" / "florida-environmental-evidence-matrix.json"
        rights_path = ROOT / "config" / "source-rights.json"
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
        rights = json.loads(rights_path.read_text(encoding="utf-8"))
        source = next(
            item for item in matrix["sources"]
            if item["id"] == "fdep-erp-opendata-mapserver"
        )
        linked = set(source["rights_register_source_ids"])
        companion = next(
            item for item in matrix["sources"]
            if item["id"] == "fdep-mapdirect-program-support-mapserver"
        )
        linked.update(companion["rights_register_source_ids"])
        rights_by_id = {item["id"]: item for item in rights["sources"]}
        self.assertEqual(len(source["rights_register_source_ids"]), 8)
        self.assertEqual(
            companion["rights_register_source_ids"],
            ["fdep-mapdirect-erp-conservation-easement-areas-layer"],
        )
        self.assertEqual(len(linked), 9)
        for source_id in linked:
            self.assertIn(source_id, rights_by_id)
            self.assertEqual(rights_by_id[source_id]["decision"], "BLOCKED_PENDING_REVIEW")
            self.assertTrue(all(
                value is None
                for value in rights_by_id[source_id]["permitted_uses"].values()
            ))


if __name__ == "__main__":
    unittest.main()
