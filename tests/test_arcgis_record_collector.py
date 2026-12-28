import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

from scripts.collect_arcgis_records import (
    ALLOWED_ENDPOINTS, RequestPacer, build_where_clause, collect, metadata_facts, retry_after_seconds, stable_batches, request_json, validate_authorization, validate_private_root, validate_source, verify_page_checkpoints, verify_resume,
)


class ArcgisRecordCollectorTests(unittest.TestCase):
    def test_real_source_registry_is_disabled_by_default(self):
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root / "config/arcgis-record-collection.json").read_text(encoding="utf-8"))
        self.assertEqual(len(config["sources"]), 4)
        for source in config["sources"]:
            self.assertIn(source["metadata_url"], ALLOWED_ENDPOINTS)
            ok, reason = validate_authorization(source)
            self.assertFalse(ok)
            self.assertIn("not authorized", reason)

    def test_blocked_source_stops_before_network_or_storage(self):
        import json
        root = Path(__file__).resolve().parents[1]
        config = json.loads((root / "config/arcgis-record-collection.json").read_text(encoding="utf-8"))
        source = config["sources"][0]
        class NoNetwork:
            def open(self, *args, **kwargs):
                raise AssertionError("blocked source must not make a request")
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "private-captures"
            with self.assertRaises(PermissionError):
                collect(source, target, "blocked-run", opener=NoNetwork())
            self.assertFalse(target.exists())

    def test_authorization_requires_query_storage_evidence_and_expiry(self):
        now = datetime(2026, 12, 15, tzinfo=timezone.utc)
        source = {
            "feature_query_authorized": True, "raw_storage_authorized": True, "personal_data_handling_authorized": True, "storage_encryption_verified": True,
            "authorization_reference": "review-record-123", "approved_by": "reviewer",
            "authorization_expires_utc": (now + timedelta(days=30)).isoformat(),
        }
        self.assertEqual(validate_authorization(source, now), (True, "authorized"))
        source["raw_storage_authorized"] = False
        self.assertFalse(validate_authorization(source, now)[0])
        source["raw_storage_authorized"] = True
        source["personal_data_handling_authorized"] = False
        self.assertFalse(validate_authorization(source, now)[0])
        source["personal_data_handling_authorized"] = True
        source["storage_encryption_verified"] = False
        self.assertFalse(validate_authorization(source, now)[0])

    def test_expired_or_timezone_naive_authorization_is_rejected(self):
        now = datetime(2026, 12, 15, tzinfo=timezone.utc)
        source = {
            "feature_query_authorized": True, "raw_storage_authorized": True,
            "authorization_reference": "review-record", "approved_by": "reviewer",
            "authorization_expires_utc": "2026-12-14T00:00:00",
        }
        self.assertFalse(validate_authorization(source, now)[0])
        source["authorization_expires_utc"] = "2026-12-14T00:00:00Z"
        self.assertFalse(validate_authorization(source, now)[0])

    def test_authorization_is_rechecked_before_each_http_attempt(self):
        source = {
            "feature_query_authorized": True, "raw_storage_authorized": True,
            "personal_data_handling_authorized": True, "storage_encryption_verified": True,
            "authorization_reference": "review-record", "approved_by": "reviewer",
            "authorization_expires_utc": "2099-01-01T00:00:00Z",
        }

        class RateLimitedOnce:
            calls = 0
            def open(self, request, timeout=None):
                self.calls += 1
                raise HTTPError(request.full_url, 429, "Too Many Requests", {"Retry-After": "0"}, None)

        opener = RateLimitedOnce()
        checks = [(True, "authorized"), (False, "authorization has expired")]
        with patch("scripts.collect_arcgis_records.validate_authorization", side_effect=checks):
            with patch("scripts.collect_arcgis_records.time.sleep"):
                with self.assertRaisesRegex(PermissionError, "authorization has expired"):
                    request_json("https://example.invalid/records", opener, params={"f": "json"}, source=source)
        self.assertEqual(opener.calls, 1)

    def test_mapserver_oid_field_is_discovered_from_real_arcgis_field_type(self):
        payload = {
            "id": 19, "name": "PA", "fields": [
                {"name": "APP_PER_NO", "type": "esriFieldTypeString"},
                {"name": "OBJECTID", "type": "esriFieldTypeOID"},
            ],
            "maxRecordCount": 4000, "capabilities": "Map,Query,Data",
            "advancedQueryCapabilities": {"supportsPagination": True},
        }
        facts = metadata_facts(payload, 19)
        self.assertEqual(facts["object_id_field"], "OBJECTID")
        self.assertEqual(facts["max_record_count"], 4000)

    def test_sjrwmd_delta_query_uses_verified_field_and_overlap(self):
        source = {"delta_field": "LAST_EDITED_DATE", "delta_overlap_seconds": 86400}
        where, effective, overlap, field = build_where_clause(source, 1765756800000)
        self.assertEqual(field, "LAST_EDITED_DATE")
        self.assertEqual(overlap, 86400)
        self.assertEqual(effective, 1765670400000)
        self.assertIn("LAST_EDITED_DATE >= TIMESTAMP", where)

    def test_delta_query_rejects_unverified_fields_and_invalid_overlap(self):
        with self.assertRaisesRegex(ValueError, "no verified delta field"):
            build_where_clause({}, 1765756800000)
        with self.assertRaisesRegex(ValueError, "overlap"):
            build_where_clause({"delta_field": "LAST_EDITED_DATE"}, 1765756800000, 604801)

    def test_request_pacer_enforces_minimum_interval(self):
        now = [0.0]
        sleeps = []
        def clock():
            return now[0]
        def sleep(seconds):
            sleeps.append(seconds)
            now[0] += seconds
        pacer = RequestPacer(0.5, clock=clock, sleep=sleep)
        pacer.wait()
        pacer.wait()
        self.assertEqual(sleeps, [0.5])
        with self.assertRaisesRegex(ValueError, "500 ms safety floor"):
            RequestPacer(0.2, clock=clock, sleep=sleep)
        with self.assertRaisesRegex(ValueError, "finite"):
            RequestPacer(float("nan"), clock=clock, sleep=sleep)
        with self.assertRaisesRegex(ValueError, "finite"):
            RequestPacer(True, clock=clock, sleep=sleep)

    def test_request_pacer_adapts_then_stops_on_sustained_latency(self):
        pacer = RequestPacer(0.5)
        pacer.observe(5.1)
        self.assertEqual(pacer.interval_seconds, 1.0)
        pacer.observe(5.2)
        self.assertEqual(pacer.interval_seconds, 2.0)
        with self.assertRaisesRegex(RuntimeError, "stopping collection"):
            pacer.observe(5.3)

    def test_retry_after_supports_seconds_and_http_date_without_shortening(self):
        self.assertEqual(retry_after_seconds("12"), 12)
        self.assertEqual(retry_after_seconds("120"), 120)
        self.assertIsNotNone(retry_after_seconds("Wed, 21 Oct 2037 07:28:00 GMT"))
        self.assertIsNone(retry_after_seconds("not-a-date"))

    def test_batches_are_bounded_and_lossless(self):
        values = list(range(1, 1004))
        batches = stable_batches(values, 500)
        self.assertEqual([len(batch) for batch in batches], [500, 500, 3])
        self.assertEqual([value for batch in batches for value in batch], values)

    def test_resume_rejects_source_or_run_identity_mismatch(self):
        from scripts.collect_arcgis_records import sha256
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            ids_raw = b'{"object_ids":[1,2]}\\n'
            (run_dir / "object-ids.json").write_bytes(ids_raw)
            manifest = {
                "source_id": "source-a", "run_id": "run-a",
                "metadata_sha256": "metadata-hash",
                "object_ids_sha256": sha256(ids_raw), "object_id_count": 2,
                "pages": [],
            }
            (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "source or run identity"):
                verify_resume(run_dir, "metadata-hash", source_id="source-b", run_id="run-a")

    def test_resume_rejects_malformed_or_duplicate_object_ids(self):
        from scripts.collect_arcgis_records import sha256
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            ids_raw = b'{"object_ids":[1,1]}\\n'
            (run_dir / "object-ids.json").write_bytes(ids_raw)
            manifest = {
                "source_id": "source-a", "run_id": "run-a",
                "metadata_sha256": "metadata-hash",
                "object_ids_sha256": sha256(ids_raw), "object_id_count": 2,
                "pages": [],
            }
            (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "malformed or does not match"):
                verify_resume(run_dir, "metadata-hash", source_id="source-a", run_id="run-a")

    def test_checkpoint_verification_reconciles_page_ids_and_counts(self):
        from scripts.collect_arcgis_records import sha256, write_json
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            (run_dir / "pages").mkdir()
            object_ids = [1, 2, 3]
            payload = {"features": [
                {"attributes": {"OBJECTID": 1}},
                {"attributes": {"OBJECTID": 2}},
            ]}
            raw = json.dumps(payload).encode()
            page_path = run_dir / "pages" / "page-000001.json"
            page_path.write_bytes(raw)
            manifest = {
                "metadata_facts": {"object_id_field": "OBJECTID"},
                "records_captured": 2,
                "pages": [{
                    "page_number": 1, "path": "pages/page-000001.json",
                    "requested_ids": 2, "returned_records": 2,
                    "sha256": sha256(raw),
                }],
            }
            verified = verify_page_checkpoints(run_dir, manifest, object_ids, 2)
            self.assertEqual(set(verified), {1})

    def test_checkpoint_rejects_manifest_count_tampering(self):
        from scripts.collect_arcgis_records import sha256
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            (run_dir / "pages").mkdir()
            raw = json.dumps({"features": [
                {"attributes": {"OBJECTID": 1}},
                {"attributes": {"OBJECTID": 2}},
            ]}).encode()
            (run_dir / "pages" / "page-000001.json").write_bytes(raw)
            manifest = {
                "metadata_facts": {"object_id_field": "OBJECTID"},
                "records_captured": 99,
                "pages": [{
                    "page_number": 1, "path": "pages/page-000001.json",
                    "requested_ids": 2, "returned_records": 2,
                    "sha256": sha256(raw),
                }],
            }
            with self.assertRaisesRegex(ValueError, "does not reconcile"):
                verify_page_checkpoints(run_dir, manifest, [1, 2], 2)

    def test_checkpoint_rejects_page_with_wrong_object_ids_even_with_valid_hash(self):
        from scripts.collect_arcgis_records import sha256
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            (run_dir / "pages").mkdir()
            raw = json.dumps({"features": [
                {"attributes": {"OBJECTID": 1}},
                {"attributes": {"OBJECTID": 999}},
            ]}).encode()
            (run_dir / "pages" / "page-000001.json").write_bytes(raw)
            manifest = {
                "metadata_facts": {"object_id_field": "OBJECTID"},
                "records_captured": 2,
                "pages": [{
                    "page_number": 1, "path": "pages/page-000001.json",
                    "requested_ids": 2, "returned_records": 2,
                    "sha256": sha256(raw),
                }],
            }
            with self.assertRaisesRegex(ValueError, "do not exactly match"):
                verify_page_checkpoints(run_dir, manifest, [1, 2], 2)

    def test_checkpoint_rejects_duplicate_and_orphan_pages(self):
        from scripts.collect_arcgis_records import sha256
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp)
            (run_dir / "pages").mkdir()
            raw = json.dumps({"features": [
                {"attributes": {"OBJECTID": 1}},
            ]}).encode()
            (run_dir / "pages" / "page-000001.json").write_bytes(raw)
            entry = {
                "page_number": 1, "path": "pages/page-000001.json",
                "requested_ids": 1, "returned_records": 1, "sha256": sha256(raw),
            }
            manifest = {
                "metadata_facts": {"object_id_field": "OBJECTID"},
                "records_captured": 2, "pages": [entry, dict(entry)],
            }
            with self.assertRaisesRegex(ValueError, "duplicate checkpoint"):
                verify_page_checkpoints(run_dir, manifest, [1], 1)
            manifest["pages"] = [entry]
            manifest["records_captured"] = 1
            (run_dir / "pages" / "orphan.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "orphan or untracked"):
                verify_page_checkpoints(run_dir, manifest, [1], 1)

    def test_private_storage_cannot_be_inside_repository(self):
        root = Path(__file__).resolve().parents[1]
        with self.assertRaisesRegex(ValueError, "outside the Git repository"):
            validate_private_root(root / "private")
        with self.assertRaisesRegex(ValueError, "filesystem root"):
            validate_private_root(Path("/"))

    def test_only_four_fixed_official_endpoints_are_allowed(self):
        for url in ALLOWED_ENDPOINTS:
            valid, reason = validate_source({"metadata_url": url, "layer_id": int(url.rsplit("/", 1)[-1])})
            self.assertIsNone(reason)
            self.assertEqual(valid, url)
        valid, reason = validate_source({"metadata_url": "https://example.com/FeatureServer/0", "layer_id": 0})
        self.assertIsNone(valid)
        self.assertIsNotNone(reason)


if __name__ == "__main__":
    unittest.main()
