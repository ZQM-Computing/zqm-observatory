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


    def test_duplicate_authority_ids_are_rejected(self):
        authorities = copy.deepcopy(AUTHORITIES)
        authorities["authorities"].append(copy.deepcopy(authorities["authorities"][0]))
        self.assertTrue(any("authorities[" in error and "duplicates" in error for error in validate_matrix(MATRIX, authorities, CATALOG, RIGHTS)))

    def test_duplicate_catalog_ids_are_rejected(self):
        catalog = copy.deepcopy(CATALOG)
        catalog["sources"].append(copy.deepcopy(catalog["sources"][0]))
        self.assertTrue(any("catalog.sources[" in error and "duplicates" in error for error in validate_matrix(MATRIX, AUTHORITIES, catalog, RIGHTS)))

    def test_grouped_rights_ids_require_blocked_status(self):
        matrix = copy.deepcopy(MATRIX)
        grouped = next(
            source for source in matrix["sources"]
            if source.get("rights_register_source_ids")
        )
        grouped["rights_status"] = "not_registered_blocked"
        self.assertTrue(any(
            "must remain blocked_pending_review" in error
            for error in validate_matrix(matrix, AUTHORITIES, CATALOG, RIGHTS)
        ))

    def test_primary_rights_id_must_be_in_grouped_rights_ids(self):
        matrix = copy.deepcopy(MATRIX)
        grouped = next(
            source for source in matrix["sources"]
            if source.get("rights_register_source_ids")
        )
        grouped["rights_register_source_id"] = "volusia-park-locations-layer-4"
        self.assertTrue(any(
            "must be included in rights_register_source_ids" in error
            for error in validate_matrix(matrix, AUTHORITIES, CATALOG, RIGHTS)
        ))

    def test_duplicate_rights_ids_are_rejected(self):
        rights = copy.deepcopy(RIGHTS)
        rights["sources"].append(copy.deepcopy(rights["sources"][0]))
        self.assertTrue(any("rights.sources[" in error and "duplicates" in error for error in validate_matrix(MATRIX, AUTHORITIES, CATALOG, rights)))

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



    def test_pinellas_sources_are_separate_and_blocked(self):
        access = next(item for item in MATRIX["sources"] if item["id"] == "pinellas-county-access-portal")
        gis = next(item for item in MATRIX["sources"] if item["id"] == "pinellas-county-enterprise-gis-open-data")
        self.assertEqual(access["authority_id"], "pinellas-county")
        self.assertEqual(gis["authority_id"], "pinellas-county")
        self.assertEqual(access["rights_status"], "blocked_pending_review")
        self.assertEqual(gis["rights_status"], "blocked_pending_review")
        self.assertIn("past two years", " ".join(access["interface_constraints"]))
        self.assertIn("near-real-time", " ".join(gis["interface_constraints"]))
        self.assertIn("not a permit or case register", " ".join(gis["known_exclusions"]).lower())


    def test_fdep_district_assignment_is_not_erp_or_wmd_authority(self):
        district = next(item for item in MATRIX["sources"] if item["id"] == "fdep-district-office-jurisdictions")
        self.assertIn("2026-11-01", " ".join(district["interface_constraints"]))
        self.assertIn("Pinellas County", district["geography"])
        self.assertIn("not a wmd", " ".join(district["known_exclusions"]).lower())
        self.assertEqual(district["rights_status"], "blocked_pending_review")


    def test_swfwmd_appian_and_wmis_are_separate_program_sources(self):
        appian = next(item for item in MATRIX["sources"] if item["id"] == "swfwmd-appian-erp-epermitting")
        wmis = next(item for item in MATRIX["sources"] if item["id"] == "swfwmd-wmis-legacy-permit-search")
        self.assertIn("2026-07-07", " ".join(appian["interface_constraints"]))
        self.assertIn("WUP and WCP remain in", " ".join(appian["interface_constraints"]))
        self.assertIn("WMIS", " ".join(appian["interface_constraints"]))
        self.assertIn("Legacy ERP", " ".join(wmis["record_classes"]))
        self.assertEqual(appian["rights_status"], "blocked_pending_review")
        self.assertEqual(wmis["rights_status"], "blocked_pending_review")

    def test_dep_shared_portal_has_explicit_coverage_gaps(self):
        portal = next(item for item in MATRIX["sources"] if item["id"] == "fdep-water-permitting-portal")
        self.assertIn("2007", " ".join(portal["interface_constraints"]))
        self.assertIn("exempt", " ".join(portal["interface_constraints"]).lower())
        self.assertEqual(portal["rights_status"], "blocked_pending_review")

    def test_pinellas_water_atlas_retirement_and_successor_are_documented(self):
        atlas = next(item for item in MATRIX["sources"] if item["id"] == "tampa-bay-water-atlas")
        self.assertIn("2025-10-01", " ".join(atlas["interface_constraints"]))
        self.assertIn("120 organizations", " ".join(atlas["interface_constraints"]))
        self.assertEqual(atlas["rights_status"], "blocked_pending_review")

    def test_pinellas_water_quality_dashboard_is_not_assumed_to_be_continuous(self):
        dashboard = next(item for item in MATRIX["sources"] if item["id"] == "pinellas-water-quality-dashboard")
        self.assertIn("1991", dashboard["date_coverage"])
        self.assertIn("not continuous telemetry", " ".join(dashboard["known_exclusions"]).lower())
        self.assertEqual(dashboard["rights_status"], "blocked_pending_review")

if __name__ == "__main__":
    unittest.main()
