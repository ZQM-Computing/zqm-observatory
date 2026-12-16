import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_florida_environmental_evidence_matrix import validate_matrix

MATRIX = json.loads((ROOT / "config/florida-environmental-evidence-matrix.json").read_text(encoding="utf-8"))
AUTHORITIES = json.loads((ROOT / "config/florida-authority-source-registry.json").read_text(encoding="utf-8"))
CATALOG = json.loads((ROOT / "config/authority-source-catalog.json").read_text(encoding="utf-8"))
RIGHTS = json.loads((ROOT / "config/source-rights.json").read_text(encoding="utf-8"))


class FloridaEnvironmentalEvidenceMatrixTests(unittest.TestCase):
    def test_matrix_resolves_to_authority_catalog_and_rights_registers(self):
        self.assertEqual(validate_matrix(MATRIX, AUTHORITIES, CATALOG, RIGHTS), [])

    def test_all_catalog_sources_resolve_to_registered_authorities(self):
        authority_ids = {item["id"] for item in AUTHORITIES["authorities"]}
        for source in CATALOG["sources"]:
            self.assertIn(source["authority_id"], authority_ids, source["id"])

    def test_matrix_is_discovery_only_and_fails_closed(self):
        self.assertFalse(MATRIX["policy"]["collection_authorized"])
        self.assertFalse(MATRIX["policy"]["publication_authorized"])
        self.assertTrue(MATRIX["policy"]["unknown_or_unregistered_rights_block_operations"])

    def test_every_source_has_explicit_exclusions_and_next_validation(self):
        for source in MATRIX["sources"]:
            self.assertTrue(source["known_exclusions"], source["id"])
            self.assertTrue(source["next_validation"], source["id"])

    def test_schema_field_types_are_consistent(self):
        for source in MATRIX["sources"]:
            self.assertIsInstance(source["privacy_flags"], list, source["id"])
            self.assertTrue(source["privacy_flags"], source["id"])
            self.assertIsInstance(source["qa_status"], str, source["id"])
            self.assertTrue(source["qa_status"].strip(), source["id"])
            self.assertIsInstance(source["next_validation"], list, source["id"])
            self.assertTrue(source["next_validation"], source["id"])

    def test_duplicate_source_ids_are_rejected(self):
        matrix = copy.deepcopy(MATRIX)
        matrix["sources"].append(copy.deepcopy(matrix["sources"][0]))
        self.assertTrue(any("unique" in error for error in validate_matrix(matrix, AUTHORITIES, CATALOG, RIGHTS)))

    def test_catalog_authority_mismatch_is_rejected(self):
        matrix = copy.deepcopy(MATRIX)
        source = matrix["sources"][0]
        source["authority_id"] = "sjrwmd"
        self.assertTrue(any("does not match its source-catalog authority" in error for error in validate_matrix(matrix, AUTHORITIES, CATALOG, RIGHTS)))

    def test_unknown_rights_reference_is_rejected(self):
        matrix = copy.deepcopy(MATRIX)
        matrix["sources"][0]["rights_register_source_id"] = "not-a-real-rights-record"
        self.assertTrue(any("does not resolve" in error for error in validate_matrix(matrix, AUTHORITIES, CATALOG, RIGHTS)))

    def test_unregistered_source_remains_blocked(self):
        matrix = copy.deepcopy(MATRIX)
        source = matrix["sources"][0]
        source["rights_register_source_id"] = None
        source["rights_status"] = "blocked_pending_review"
        self.assertTrue(any("not_registered_blocked" in error for error in validate_matrix(matrix, AUTHORITIES, CATALOG, RIGHTS)))



    def test_broward_enviros_is_limited_discovery_and_swfwmd_cutover_is_recorded(self):
        broward = next(item for item in MATRIX["sources"] if item["id"] == "broward-enviros-public-search")
        self.assertIn("limited", " ".join(broward["known_exclusions"]).lower())
        self.assertIn("2019-03-31", " ".join(broward["interface_constraints"]))
        self.assertEqual(broward["interface_status"], "public_portal")
        self.assertEqual(broward["rights_status"], "blocked_pending_review")
        swfwmd = next(item for item in MATRIX["sources"] if item["id"] == "swfwmd-regulatory")
        self.assertIn("2026-07-07", " ".join(swfwmd["interface_constraints"]))



    def test_usgs_modern_water_data_api_and_legacy_migration_are_registered(self):
        source = next(item for item in MATRIX["sources"] if item["id"] == "usgs-water-data-apis")
        self.assertIn("2027-02-22", " ".join(source["interface_constraints"]))
        self.assertIn("latest-continuous", " ".join(source["interface_constraints"]))
        self.assertIn("Water Quality Portal", " ".join(source["record_classes"]))
        self.assertEqual(source["rights_status"], "blocked_pending_review")
        rights = next(item for item in RIGHTS["sources"] if item["id"] == "usgs-water-data-apis")
        self.assertEqual(rights["decision"], "BLOCKED_PENDING_REVIEW")

if __name__ == "__main__":
    unittest.main()
