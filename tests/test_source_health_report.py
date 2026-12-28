from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from source_health_report import build_report, load_report, validate_policy


class SourceHealthReportTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)
        self.policy = {
            "schema_version": 1,
            "default_max_age_hours": 24,
            "expected_sources": [{"id": "expected-source", "max_age_hours": 12}],
        }

    def report(self, report_type, sources):
        return {
            "schema_version": 1,
            "report_type": report_type,
            "counts": {
                "total": len(sources),
                "ok": sum(x["status"] == "OK" for x in sources),
                "errors": sum(x["status"] == "ERROR" for x in sources),
                "skipped": sum(x["status"] == "SKIPPED" for x in sources),
            },
            "sources": sources,
        }

    def test_current_observation_is_current_and_rights_are_not_reassessed(self):
        doc = self.report("arcgis-layer-metadata-preflight", [{
            "source_id": "source-a", "status": "OK",
            "retrieved_at_utc": "2026-12-28T10:00:00Z",
            "collection_gate": "BLOCKED_BY_REGISTER_DECISION",
        }])
        result = build_report([(Path("metadata.json"), doc, "a" * 64)], self.policy, self.now)
        source = result["sources"][0]
        self.assertEqual(source["freshness_state"], "CURRENT")
        self.assertEqual(source["rights_state"], "UNCHANGED_NOT_REASSESSED")
        self.assertEqual(source["collection_gate"], "BLOCKED_BY_REGISTER_DECISION")
        self.assertFalse(result["safety_scope"]["network_requests_made"])

    def test_stale_source_is_reported(self):
        doc = self.report("live-agency-source-reference", [{
            "source_id": "source-a", "status": "OK",
            "retrieved_at_utc": "2026-12-26T10:00:00Z",
        }])
        result = build_report([(Path("live.json"), doc, "b" * 64)], self.policy, self.now)
        self.assertEqual(result["sources"][0]["freshness_state"], "STALE")

    def test_latest_failed_observation_supersedes_older_success(self):
        old = self.report("arcgis-layer-metadata-preflight", [{
            "source_id": "source-a", "status": "OK",
            "retrieved_at_utc": "2026-12-28T09:00:00Z",
        }])
        new = self.report("live-agency-source-reference", [{
            "source_id": "source-a", "status": "ERROR",
            "retrieved_at_utc": "2026-12-28T11:00:00Z",
            "reason": "timeout",
        }])
        result = build_report([
            (Path("old.json"), old, "c" * 64),
            (Path("new.json"), new, "d" * 64),
        ], self.policy, self.now)
        self.assertEqual(result["sources"][0]["freshness_state"], "SOURCE_ERROR")

    def test_expected_but_unobserved_source_is_missing(self):
        doc = self.report("live-agency-source-reference", [])
        result = build_report([(Path("empty.json"), doc, "e" * 64)], self.policy, self.now)
        missing = next(x for x in result["sources"] if x["source_id"] == "expected-source")
        self.assertEqual(missing["freshness_state"], "MISSING")

    def test_invalid_and_future_timestamps_fail_closed(self):
        for timestamp, expected in (
            ("not-a-date", "INVALID_TIMESTAMP"),
            ("2026-12-28T13:00:00Z", "FUTURE_TIMESTAMP"),
        ):
            with self.subTest(timestamp=timestamp):
                doc = self.report("live-agency-source-reference", [{
                    "source_id": "source-a", "status": "OK",
                    "retrieved_at_utc": timestamp,
                }])
                result = build_report([(Path("sample.json"), doc, "f" * 64)], self.policy, self.now)
                self.assertEqual(result["sources"][0]["freshness_state"], expected)

    def test_report_count_mismatch_is_detected(self):
        doc = self.report("arcgis-layer-metadata-preflight", [{
            "source_id": "source-a", "status": "OK",
            "retrieved_at_utc": "2026-12-28T10:00:00Z",
        }])
        doc["counts"]["ok"] = 7
        result = build_report([(Path("bad.json"), doc, "0" * 64)], self.policy, self.now)
        self.assertEqual(result["reconciliation"]["status"], "ISSUES")
        self.assertIn("recomputed 1", result["reconciliation"]["issues"][0])

    def test_policy_rejects_boolean_age_and_duplicate_ids(self):
        for policy in (
            {"schema_version": 1, "default_max_age_hours": True, "expected_sources": []},
            {"schema_version": 1, "default_max_age_hours": 24, "expected_sources": [
                {"id": "same"}, {"id": "same"}
            ]},
        ):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                validate_policy(policy)

    def test_report_loader_hashes_exact_input_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "report.json"
            raw = json.dumps(self.report("live-agency-source-reference", [])).encode()
            path.write_bytes(raw)
            document, digest = load_report(path)
            self.assertEqual(digest, __import__("hashlib").sha256(raw).hexdigest())
            self.assertEqual(document["report_type"], "live-agency-source-reference")


if __name__ == "__main__":
    unittest.main()
