"""Tests for the Permit Intelligence source-access manifest validator."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_permit_intelligence_source_access import validate_manifest


class SourceAccessManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "config" / "permit-intelligence-source-access.json"
        cls.manifest = json.loads(path.read_text(encoding="utf-8"))

    def test_current_manifest_is_structurally_valid(self):
        self.assertEqual(validate_manifest(self.manifest), [])

    def test_rejects_duplicate_source_ids(self):
        data = copy.deepcopy(self.manifest)
        data["sources"].append(copy.deepcopy(data["sources"][0]))
        errors = validate_manifest(data)
        self.assertTrue(any("duplicates" in error for error in errors))

    def test_rejects_missing_rights_operation(self):
        data = copy.deepcopy(self.manifest)
        del data["sources"][0]["rights"]["raw_redistribution"]
        errors = validate_manifest(data)
        self.assertTrue(any("raw_redistribution" in error for error in errors))

    def test_rejects_non_https_reference(self):
        data = copy.deepcopy(self.manifest)
        data["sources"][0]["references"][0] = "http://example.gov/permit"
        errors = validate_manifest(data)
        self.assertTrue(any("absolute HTTPS URL" in error for error in errors))

    def test_rejects_non_boolean_policy_flag(self):
        data = copy.deepcopy(self.manifest)
        data["policy"]["unknown_status_must_not_be_rendered_as_no_activity"] = "yes"
        errors = validate_manifest(data)
        self.assertTrue(any("must be a boolean" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
