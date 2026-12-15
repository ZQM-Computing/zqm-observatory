import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_authority_registry import validate_document

REGISTRY = json.loads((ROOT / "config" / "authority-registry.json").read_text(encoding="utf-8"))
AUTHORITY_SCHEMA = json.loads((ROOT / "schemas" / "authority-registry.schema.json").read_text(encoding="utf-8"))
MODEL_SCHEMA = json.loads((ROOT / "schemas" / "regulatory-model.schema.json").read_text(encoding="utf-8"))


class AuthorityRegistryTests(unittest.TestCase):
    def test_registry_is_structurally_valid_and_not_exhaustive(self):
        self.assertEqual(validate_document(REGISTRY), [])
        self.assertEqual(REGISTRY["registry_status"], "seeded_not_exhaustive")
        self.assertFalse(REGISTRY["policy"]["source_collection_authorized"])
        self.assertFalse(REGISTRY["policy"]["publication_authorized"])

    def test_five_water_management_districts_are_present(self):
        wmds = {a["id"] for a in REGISTRY["authorities"] if a["tier"] == "regional_wmd"}
        self.assertEqual(wmds, {"nwfwmd", "srwmd", "sjrwmd", "swfwmd", "sfwmd"})

    def test_authority_relationships_reference_registered_authorities(self):
        ids = {a["id"] for a in REGISTRY["authorities"]}
        for delegation in REGISTRY["authority_relationships"]:
            self.assertIn(delegation["from_authority"], ids)
            self.assertIn(delegation["to_authority"], ids)

    def test_ostds_relationship_is_shared_administration_not_delegation(self):
        item = next(d for d in REGISTRY["authority_relationships"] if d["id"] == "fdep-ostds-county-health-departments")
        self.assertEqual(item["relationship_type"], "shared_program_administration")

    def test_miami_dade_submerged_lands_is_not_mislabeled_erp(self):
        item = next(d for d in REGISTRY["authority_relationships"] if d["id"] == "fdep-miami-dade-ssl")
        self.assertEqual(item["program"], "Sovereignty submerged lands")
        self.assertEqual(item["relationship_type"], "delegation")
        self.assertNotEqual(item["program"], "ERP")

    def test_volusia_not_assumed_to_have_local_erp_delegation(self):
        self.assertFalse(any(
            d["to_authority"] == "volusia-county" and d["program"] == "ERP"
            for d in REGISTRY["authority_relationships"]
        ))

    def test_program_routing_does_not_use_county_only_rule(self):
        erp = next(r for r in REGISTRY["program_routing"] if r["program"] == "Environmental Resource Permitting")
        self.assertIn("current DEP/WMD operating agreement", erp["decision_inputs"])
        self.assertIn("regulated activity and resource type", erp["decision_inputs"])

    def test_duplicate_authority_ids_fail(self):
        document = copy.deepcopy(REGISTRY)
        document["authorities"].append(copy.deepcopy(document["authorities"][0]))
        document["authority_count"] += 1
        self.assertTrue(any("duplicates" in error for error in validate_document(document)))

    def test_unknown_authority_reference_fails(self):
        document = copy.deepcopy(REGISTRY)
        document["authority_relationships"][0]["to_authority"] = "imaginary-agency"
        self.assertTrue(any("registered authorities" in error for error in validate_document(document)))

    def test_authority_and_regulatory_schemas_have_separate_objects(self):
        self.assertEqual(AUTHORITY_SCHEMA["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertIn("program_routing", AUTHORITY_SCHEMA["properties"])
        self.assertEqual(set(MODEL_SCHEMA["$defs"]) >= {"case", "record", "event", "relationship"}, True)
        self.assertEqual(MODEL_SCHEMA["$defs"]["spatial_feature"]["properties"]["legal_boundary_assertion"]["const"], False)
        self.assertIn("spatial_overlap_only", MODEL_SCHEMA["$defs"]["relationship"]["properties"]["match_basis"]["enum"])


if __name__ == "__main__":
    unittest.main()
