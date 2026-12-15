import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "schemas" / "regulatory-model.schema.json").read_text(encoding="utf-8"))


class RegulatoryModelSchemaTests(unittest.TestCase):
    def test_authority_and_source_are_first_class_objects(self):
        self.assertIn({"$ref": "#/$defs/authority"}, SCHEMA["oneOf"])
        self.assertIn({"$ref": "#/$defs/source"}, SCHEMA["oneOf"])
        self.assertIn("authority_id", SCHEMA["$defs"]["authority"]["required"])
        self.assertIn("approval_status", SCHEMA["$defs"]["source"]["required"])

    def test_source_rights_are_operation_specific_and_nullable(self):
        operations = SCHEMA["$defs"]["source"]["properties"]["rights_assessment"]["properties"]["operations"]
        self.assertEqual(set(operations["required"]), {"automated_capture", "raw_storage", "transformation", "fact_extraction", "public_display", "raw_redistribution", "derived_redistribution", "commercial_use", "spatial_join"})
        self.assertEqual(operations["properties"]["automated_capture"]["type"], ["boolean", "null"])

    def test_cross_agency_linkage_has_assertion_and_numeric_confidence(self):
        relationship = SCHEMA["$defs"]["relationship"]
        self.assertIn("assertion_method", relationship["required"])
        self.assertIn("confidence_score", relationship["required"])
        self.assertEqual(relationship["properties"]["confidence_score"]["maximum"], 1)
        self.assertIn("spatial_intersection_only", relationship["properties"]["assertion_method"]["enum"])


if __name__ == "__main__":
    unittest.main()
