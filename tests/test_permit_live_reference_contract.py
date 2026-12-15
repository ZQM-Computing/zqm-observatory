from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PermitLiveReferenceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((ROOT / "config/fdep-document-reference-sources.json").read_text(encoding="utf-8"))
        cls.schema = json.loads((ROOT / "schemas/permit-record-v1.schema.json").read_text(encoding="utf-8"))

    def test_catalog_has_unique_source_ids_and_known_source_types(self):
        sources = self.catalog["sources"]
        ids = [source["id"] for source in sources]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(sources), 6)
        self.assertTrue(all(source["authority_id"] for source in sources))
        self.assertTrue(all(source["service_url"].startswith("https://") or source["portal_url"].startswith("https://") for source in sources))

    def test_collection_and_redistribution_remain_disabled_by_default(self):
        policy = self.catalog["default_policy"]
        self.assertFalse(policy["acquisition_enabled"])
        self.assertFalse(policy["bulk_download_enabled"])
        self.assertFalse(policy["continuous_monitoring_enabled"])
        for operation in ("automated_capture", "transformation", "public_display", "raw_redistribution", "derived_redistribution"):
            self.assertEqual(policy[operation], "unknown")
        self.assertTrue(all(source["rights_state"] == "unknown" for source in self.catalog["sources"]))

    def test_dep_opendata_layers_remain_distinct_record_classes(self):
        source = next(item for item in self.catalog["sources"] if item["id"] == "fdep-opendata-erp")
        layers = source["layers"]
        self.assertEqual([item["id"] for item in layers], list(range(8)))
        classes = [item["record_class"] for item in layers]
        self.assertEqual(len(classes), len(set(classes)))
        self.assertIn("compliance_enforcement_facility", classes)
        self.assertIn("inspection_status", classes)

    def test_edms_is_portal_only_and_does_not_authorize_document_copy(self):
        source = next(item for item in self.catalog["sources"] if item["id"] == "fdep-edms")
        self.assertEqual(source["service_type"], "official_web_portal")
        self.assertIn("portal_url", source)
        self.assertIn("does not establish a supported bulk API or automated download permission.", " ".join(source["limitations"]))

    def test_schema_preserves_native_ids_provenance_rights_and_lifecycle(self):
        self.assertEqual(self.schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        required = set(self.schema["required"])
        self.assertTrue({"source_observation", "native_identifiers", "access", "rights", "observed_at"} <= required)
        properties = self.schema["properties"]
        self.assertIn("lifecycle_events", properties)
        self.assertIn("relationships", properties)
        self.assertIn("document_reference", properties)
        event_types = properties["lifecycle_events"]["items"]["properties"]["event_type"]["enum"]
        self.assertIn("amended", event_types)
        self.assertIn("inspected", event_types)
        self.assertIn("enforcement_opened", event_types)

    def test_automatic_relationships_cannot_be_marked_without_explicit_status(self):
        relationship = self.schema["properties"]["relationships"]["items"]["properties"]
        self.assertEqual(relationship["link_status"]["enum"], ["verified", "candidate", "rejected"])


if __name__ == "__main__":
    unittest.main()
