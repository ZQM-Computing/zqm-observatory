import json
import unittest
from pathlib import Path
from scripts.live_source_reference import build_report, capture_source, parse_count, summarize_metadata, validate_source

ROOT = Path(__file__).resolve().parents[1]

class LiveSourceReferenceTests(unittest.TestCase):
    def test_registry_contains_real_official_arcgis_sources(self):
        config = json.loads((ROOT / "config/live-florida-source-reference.json").read_text(encoding="utf-8"))
        self.assertEqual(len(config["sources"]), 4)
        for source in config["sources"]:
            url, reason = validate_source(source)
            self.assertIsNone(reason)
            self.assertTrue(url.startswith("https://"))
            self.assertEqual(source["rights_state"], "unknown")

    def test_rejects_bad_urls_and_layer_mismatch(self):
        for source in [
            {"metadata_url":"http://example.com/arcgis/rest/services/X/FeatureServer/0","layer_id":0},
            {"metadata_url":"https://example.com/arcgis/rest/services/X/FeatureServer/1","layer_id":0},
            {"metadata_url":"https://example.com/arcgis/rest/services/X/FeatureServer/0?token=x","layer_id":0},
            {"metadata_url":"https://example.com/arcgis/rest/services/X/FeatureServer/0","layer_id":0},
        ]:
            self.assertIsNotNone(validate_source(source)[1])


    def test_count_queries_remain_blocked_without_source_specific_permission(self):
        config = json.loads((ROOT / "config/live-florida-source-reference.json").read_text(encoding="utf-8"))
        self.assertTrue(all(item["aggregate_count_query_allowed"] is False for item in config["sources"]))

    def test_summarizes_metadata_and_arcgis_millisecond_timestamp(self):
        payload = {"id":19,"name":"PA","description":"Statewide PA layer","type":"Feature Layer",
            "geometryType":"esriGeometryPoint","extent":{"spatialReference":{"wkid":102967,"latestWkid":6439}},
            "maxRecordCount":4000,"hasAttachments":False,
            "advancedQueryCapabilities":{"supportsPagination":True,"supportsStatistics":True},
            "editingInfo":{"lastEditDate":1796935063520},
            "fields":[{"name":"APP_PER_NO","type":"esriFieldTypeString","alias":"Application"},{"name":"APPLICANT_NAME","type":"esriFieldTypeString","alias":"Applicant"},{"name":"STREET_ADDRESS","type":"esriFieldTypeString","alias":"Street"},{"name":"CONTACT_PHONE","type":"esriFieldTypeString","alias":"Phone"}]}
        result = summarize_metadata(payload, 19)
        self.assertEqual(result["spatial_reference_wkid"], 6439)
        self.assertEqual(result["max_record_count"], 4000)
        self.assertEqual(result["field_count"], 4)
        self.assertIn("2026-12-10", result["last_edit_utc"])
        self.assertIn("APPLICANT_NAME", result["party_or_personal_data_review_fields"])
        self.assertIn("STREET_ADDRESS", result["location_precision_review_fields"])
        self.assertIn("CONTACT_PHONE", result["party_or_personal_data_review_fields"])

    def test_count_parser_rejects_feature_payloads(self):
        self.assertEqual(parse_count({"count":123}), 123)
        with self.assertRaises(ValueError):
            parse_count({"features":[{"attributes":{"APP_NO":"not allowed"}}]})
        with self.assertRaises(ValueError):
            parse_count({"count":True})



    def test_count_request_is_not_sent_without_source_specific_approval(self):
        config = json.loads((ROOT / "config/live-florida-source-reference.json").read_text(encoding="utf-8"))
        source = config["sources"][0]
        payload = json.dumps({"id":19,"name":"PA","fields":[]}).encode("utf-8")
        class Response:
            status = 200
            headers = {"Content-Type":"text/plain"}
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size): return payload
        class Opener:
            calls = 0
            def open(self, *args, **kwargs):
                self.calls += 1
                if self.calls == 1: return Response()
                raise AssertionError("count-only request must be blocked")
        opener = Opener()
        result = capture_source(source, include_counts=True, opener=opener)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["count_status"], "BLOCKED_BY_SOURCE_REVIEW")
        self.assertEqual(opener.calls, 1)

    def test_arcgis_text_plain_json_and_count_failure_are_reported_separately(self):
        config = json.loads((ROOT / "config/live-florida-source-reference.json").read_text(encoding="utf-8"))
        source = config["sources"][0]
        payload = json.dumps({"id":19,"name":"PA","fields":[]}).encode("utf-8")
        class Response:
            status = 200
            headers = {"Content-Type":"text/plain"}
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, size): return payload
        class Opener:
            calls = 0
            def open(self, *args, **kwargs):
                self.calls += 1
                if self.calls == 1: return Response()
                raise OSError("count endpoint unavailable")
        source["aggregate_count_query_allowed"] = True
        result = capture_source(source, include_counts=True, opener=Opener())
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["count_status"], "ERROR")
        self.assertNotIn("record_count_reference", result)

    def test_empty_report_never_claims_collection_or_publication(self):
        class NoNetwork:
            def open(self, *args, **kwargs):
                raise AssertionError("network must not be used in this test")
        report = build_report({"schema_version":1,"sources":[]}, include_counts=False, opener=NoNetwork())
        self.assertFalse(report["scope"]["feature_records_requested"])
        self.assertFalse(report["scope"]["record_collection_authorized"])
        self.assertFalse(report["scope"]["publication_authorized"])

if __name__ == "__main__":
    unittest.main()
