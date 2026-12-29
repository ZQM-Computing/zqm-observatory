import hashlib, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from permit_intel import history
from permit_intel.history import (
    ArcGISInventoryClient, HistoryError, backfill_source,
    connect_history, coverage_report, count_vertices, record_versions)

SOURCE = {
    "source_key": "test-erp", "district": "SJRWMD",
    "kind": "arcgis_layer",
    "layer_url": "https://example.test/arcgis/rest/services/ERP/MapServer/1",
    "description": "test layer", "notes": "",
    "field_map": {
        "record_id": ["OBJECTID"], "permit_no": ["OFFCL_PRMT_ID"],
        "sequence": ["SEQ_NO"], "title": ["SITE_NM"],
        "applicant": ["APPLICANT"], "status": ["SEQ_TYPE"],
        "issue_date": ["PRMT_DECISION_DT"],
        "expiry_date": ["PRMT_EXPIR_DT"],
        "order_field": "OBJECTID",
    },
}


def feature(i, applicant="Applicant"):
    return {"type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [[
                [-81.0, 29.0], [-81.0, 29.1], [-80.9, 29.1],
                [-80.9, 29.0], [-81.0, 29.0]]]},
            "properties": {"OBJECTID": i, "OFFCL_PRMT_ID": 1000 + i,
                           "SEQ_NO": 1, "SITE_NM": f"Site {i}",
                           "APPLICANT": applicant, "SEQ_TYPE": "ERP",
                           "PRMT_DECISION_DT": 1704067200000,
                           "PRMT_EXPIR_DT": None}}


class FakeClient(ArcGISInventoryClient):
    def __init__(self, total=5, fail_at_offset=None):
        self.total = total
        self.fail_at_offset = fail_at_offset
        self.pages_requested = []

    def count(self, layer_url, where="1=1"):
        return self.total

    def page(self, layer_url, offset, page_size,
             order_field="OBJECTID", where="1=1"):
        self.pages_requested.append(offset)
        if self.fail_at_offset is not None and offset >= self.fail_at_offset:
            raise HistoryError("simulated page failure")
        feats = [feature(i) for i in
                 range(offset, min(offset + page_size, self.total))]
        return {"type": "FeatureCollection", "features": feats}


class TestHistoryBackfill(unittest.TestCase):
    def setUp(self):
        self.conn = connect_history(":memory:")

    def test_pagination_and_reconcile(self):
        summary = backfill_source(self.conn, SOURCE, FakeClient(5),
                                  page_size=2)
        self.assertEqual(summary["status"], "complete")
        self.assertTrue(summary["reconciled"])
        self.assertEqual(summary["ingested_total"], 5)
        self.assertEqual(summary["pages"], 3)
        row = self.conn.execute(
            "SELECT * FROM inventory_records WHERE source_record_id='0'"
        ).fetchone()
        self.assertEqual(row["permit_no"], "1000")
        self.assertEqual(row["issue_date"], "2024-01-01")
        self.assertEqual(row["vertex_count"], 5)
        self.assertIsNotNone(row["geometry_json"])

    def test_backfill_versions_link_to_their_capture_run(self):
        summary = backfill_source(
            self.conn, SOURCE, FakeClient(3), page_size=2)
        self.assertEqual(summary["status"], "complete")
        rows = self.conn.execute(
            "SELECT DISTINCT capture_run_id FROM inventory_record_versions "
            "ORDER BY capture_run_id").fetchall()
        self.assertEqual([row["capture_run_id"] for row in rows], [summary["id"]])
        versions = record_versions(self.conn, "SJRWMD", "test-erp", "1")
        self.assertEqual(versions[0]["capture_run_id"], summary["id"])
        run = self.conn.execute(
            "SELECT status, source_key FROM backfill_runs WHERE id=?",
            (versions[0]["capture_run_id"],)).fetchone()
        self.assertEqual(run["status"], "complete")
        self.assertEqual(run["source_key"], "test-erp")
        record_id = self.conn.execute(
            "SELECT id FROM inventory_records WHERE source_record_id='1'"
        ).fetchone()["id"]
        with self.assertRaisesRegex(Exception, "FOREIGN KEY"):
            self.conn.execute(
                "INSERT INTO inventory_record_versions "
                "(inventory_record_id, version_no, captured_at, capture_run_id, "
                "attr_hash, snapshot_json) VALUES (?,99,?,?,?,?)",
                (record_id, "2026-12-28T12:00:00+00:00", 999999,
                 "0" * 64, "{}"))
        with self.assertRaisesRegex(Exception, "FOREIGN KEY"):
            self.conn.execute(
                "DELETE FROM backfill_runs WHERE id=?", (summary["id"],))
        retained = self.conn.execute(
            "SELECT id FROM backfill_runs WHERE id=?", (summary["id"],)
        ).fetchone()
        self.assertIsNotNone(retained)

    def test_inventory_record_versions_preserve_each_distinct_state(self):
        first = feature(1, applicant="Applicant A")
        self.assertEqual(history.upsert_record(
            self.conn, SOURCE, first, "2026-12-28T10:00:00+00:00"), "new")
        versions = record_versions(self.conn, "SJRWMD", "test-erp", "1")
        self.assertEqual(len(versions), 1)
        self.assertIsNone(versions[0]["capture_run_id"])
        self.assertEqual(versions[0]["version_no"], 1)
        first_snapshot = json.loads(versions[0]["snapshot_json"])
        self.assertEqual(first_snapshot["applicant"], "Applicant A")

        # Same source attributes do not create a redundant version.
        self.assertEqual(history.upsert_record(
            self.conn, SOURCE, first, "2026-12-28T10:01:00+00:00"), "seen")
        self.assertEqual(len(record_versions(
            self.conn, "SJRWMD", "test-erp", "1")), 1)

        revised = feature(1, applicant="Applicant B")
        self.assertEqual(history.upsert_record(
            self.conn, SOURCE, revised, "2026-12-28T10:02:00+00:00"), "changed")
        versions = record_versions(self.conn, "SJRWMD", "test-erp", "1")
        self.assertEqual([v["version_no"] for v in versions], [1, 2])
        self.assertEqual(
            json.loads(versions[0]["snapshot_json"])["applicant"], "Applicant A")
        self.assertEqual(
            json.loads(versions[1]["snapshot_json"])["applicant"], "Applicant B")
        current = self.conn.execute(
            "SELECT applicant FROM inventory_records WHERE source_record_id='1'"
        ).fetchone()
        self.assertEqual(current["applicant"], "Applicant B")

    def test_inventory_versions_reject_mutation(self):
        history.upsert_record(
            self.conn, SOURCE, feature(10), "2026-12-28T12:00:00+00:00")
        version = self.conn.execute(
            "SELECT id FROM inventory_record_versions "
            "WHERE inventory_record_id=(SELECT id FROM inventory_records "
            "WHERE source_record_id='10')").fetchone()
        with self.assertRaisesRegex(Exception, "immutable"):
            self.conn.execute(
                "UPDATE inventory_record_versions SET snapshot_json='{}' "
                "WHERE id=?", (version["id"],))
        with self.assertRaisesRegex(Exception, "immutable"):
            self.conn.execute(
                "DELETE FROM inventory_record_versions WHERE id=?",
                (version["id"],))

    def test_geometry_only_change_creates_a_new_version(self):
        original = feature(9)
        history.upsert_record(
            self.conn, SOURCE, original, "2026-12-28T11:00:00+00:00")
        revised = feature(9)
        revised["geometry"]["coordinates"][0][1][0] = -81.05
        self.assertEqual(history.upsert_record(
            self.conn, SOURCE, revised, "2026-12-28T11:01:00+00:00"), "changed")
        versions = record_versions(self.conn, "SJRWMD", "test-erp", "9")
        self.assertEqual([v["version_no"] for v in versions], [1, 2])
        old_geometry = json.loads(versions[0]["snapshot_json"])["geometry_json"]
        new_geometry = json.loads(versions[1]["snapshot_json"])["geometry_json"]
        self.assertNotEqual(old_geometry, new_geometry)

    def test_connect_history_migrates_persisted_legacy_version_table(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "legacy-history.sqlite3")
            conn = connect_history(db_path)
            history.upsert_record(
                conn, SOURCE, feature(13), "2026-12-01T00:00:00Z")
            conn.execute("DROP TABLE inventory_record_versions")
            conn.execute(
                "CREATE TABLE inventory_record_versions ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "inventory_record_id INTEGER NOT NULL REFERENCES inventory_records(id) "
                "ON DELETE RESTRICT, version_no INTEGER NOT NULL, "
                "captured_at TEXT NOT NULL, attr_hash TEXT NOT NULL, "
                "snapshot_json TEXT NOT NULL, "
                "UNIQUE(inventory_record_id, version_no))")
            record_id = conn.execute(
                "SELECT id FROM inventory_records WHERE source_record_id='13'"
            ).fetchone()["id"]
            conn.execute(
                "INSERT INTO inventory_record_versions "
                "(inventory_record_id, version_no, captured_at, attr_hash, snapshot_json) "
                "VALUES (?,1,?,?,?)",
                (record_id, "2026-12-01T00:00:00Z", "b" * 64, "{}"))
            conn.commit()
            conn.close()

            migrated = connect_history(db_path)
            try:
                columns = {row["name"] for row in migrated.execute(
                    "PRAGMA table_info(inventory_record_versions)")}
                self.assertIn("capture_run_id", columns)
                version = migrated.execute(
                    "SELECT capture_run_id FROM inventory_record_versions "
                    "WHERE inventory_record_id=?", (record_id,)).fetchone()
                self.assertIsNone(version["capture_run_id"])
                foreign_keys = migrated.execute(
                    "PRAGMA foreign_key_list(inventory_record_versions)").fetchall()
                self.assertTrue(any(
                    row["table"] == "backfill_runs"
                    and row["from"] == "capture_run_id"
                    and row["to"] == "id"
                    for row in foreign_keys))
                self.assertEqual(
                    migrated.execute("PRAGMA foreign_key_check").fetchall(), [])
            finally:
                migrated.close()

    def test_legacy_version_table_gets_nullable_capture_run_foreign_key(self):
        history.upsert_record(
            self.conn, SOURCE, feature(12),
            "2026-12-01T00:00:00Z")
        self.conn.execute("DROP TABLE inventory_record_versions")
        self.conn.execute(
            "CREATE TABLE inventory_record_versions ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "inventory_record_id INTEGER NOT NULL REFERENCES inventory_records(id) "
            "ON DELETE RESTRICT, version_no INTEGER NOT NULL, "
            "captured_at TEXT NOT NULL, attr_hash TEXT NOT NULL, "
            "snapshot_json TEXT NOT NULL, "
            "UNIQUE(inventory_record_id, version_no))")
        record_id = self.conn.execute(
            "SELECT id FROM inventory_records WHERE source_record_id='12'"
        ).fetchone()["id"]
        self.conn.execute(
            "INSERT INTO inventory_record_versions "
            "(inventory_record_id, version_no, captured_at, attr_hash, snapshot_json) "
            "VALUES (?,1,?,?,?)",
            (record_id, "2026-12-01T00:00:00Z", "a" * 64, "{}"))
        history.ensure_version_lineage_schema(self.conn)
        columns = {row["name"] for row in self.conn.execute(
            "PRAGMA table_info(inventory_record_versions)")}
        self.assertIn("capture_run_id", columns)
        version = self.conn.execute(
            "SELECT capture_run_id FROM inventory_record_versions "
            "WHERE inventory_record_id=?", (record_id,)).fetchone()
        self.assertIsNone(version["capture_run_id"])
        foreign_keys = self.conn.execute(
            "PRAGMA foreign_key_list(inventory_record_versions)").fetchall()
        self.assertTrue(any(
            row["table"] == "backfill_runs"
            and row["from"] == "capture_run_id"
            and row["to"] == "id"
            for row in foreign_keys))

    def test_existing_inventory_rows_get_one_baseline_version(self):
        # Simulate a pre-migration row whose fingerprint covered attributes only.
        source_feature = feature(11, applicant="Legacy Applicant")
        history.upsert_record(
            self.conn, SOURCE, source_feature, "2026-12-01T00:00:00Z")
        self.conn.execute("DROP TABLE inventory_record_versions")
        legacy_hash = hashlib.sha256(json.dumps(
            source_feature["properties"], sort_keys=True, default=str
        ).encode()).hexdigest()
        self.conn.execute(
            "UPDATE inventory_records SET attr_hash=? "
            "WHERE source_record_id='11'", (legacy_hash,))
        # Re-run schema initialization and migration helper.
        self.conn.executescript(history.SCHEMA)
        history._backfill_initial_versions(self.conn)
        versions = record_versions(self.conn, "SJRWMD", "test-erp", "11")
        self.assertEqual(len(versions), 1)
        self.assertEqual(versions[0]["version_no"], 1)
        self.assertEqual(versions[0]["captured_at"], "2026-12-01T00:00:00Z")
        current_hash = self.conn.execute(
            "SELECT attr_hash FROM inventory_records WHERE source_record_id='11'"
        ).fetchone()["attr_hash"]
        self.assertEqual(current_hash, versions[0]["attr_hash"])
        self.assertEqual(history.upsert_record(
            self.conn, SOURCE, source_feature, "2026-12-02T00:00:00Z"), "seen")
        self.assertEqual(len(record_versions(
            self.conn, "SJRWMD", "test-erp", "11")), 1)

    def test_dedupe_and_change_detection(self):
        backfill_source(self.conn, SOURCE, FakeClient(3), page_size=10)
        # A completed scan is retained because immutable versions now
        # reference its run ID. A subsequent scan creates a new run row.
        summary = backfill_source(self.conn, SOURCE, FakeClient(3),
                                  page_size=10)
        self.assertEqual(summary["ingested_total"], 3)
        self.assertEqual(summary["records_new"], 0)

    def test_failure_recorded_and_resume(self):
        client = FakeClient(5, fail_at_offset=2)
        with self.assertRaises(HistoryError):
            backfill_source(self.conn, SOURCE, client, page_size=2)
        run = self.conn.execute(
            "SELECT * FROM backfill_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(run["status"], "failed")
        self.assertIn("simulated page failure", run["error"])
        self.assertEqual(run["next_offset"], 2)
        # Resume with a healthy client: starts at checkpoint, completes.
        healthy = FakeClient(5)
        summary = backfill_source(self.conn, SOURCE, healthy, page_size=2)
        self.assertEqual(healthy.pages_requested[0], 2)
        self.assertEqual(summary["status"], "complete")
        self.assertTrue(summary["reconciled"])

    def test_max_pages_partial(self):
        summary = backfill_source(self.conn, SOURCE, FakeClient(9),
                                  page_size=2, max_pages=2)
        self.assertEqual(summary["status"], "partial")
        self.assertEqual(summary["next_offset"], 4)
        self.assertFalse(summary["reconciled"])

    def test_coverage_report(self):
        backfill_source(self.conn, SOURCE, FakeClient(4), page_size=10)
        report = coverage_report(self.conn)
        self.assertEqual(len(report), 1)
        self.assertEqual(report[0]["n"], 4)
        self.assertEqual(report[0]["with_geom"], 4)
        self.assertEqual(report[0]["source_total"], 4)

    def test_missing_record_id_raises(self):
        bad = {"type": "Feature", "geometry": None, "properties": {}}
        with self.assertRaises(HistoryError):
            history.upsert_record(self.conn, SOURCE, bad,
                                  history.now_iso())

    def test_vertex_count(self):
        self.assertEqual(count_vertices(feature(1)["geometry"]), 5)
        self.assertEqual(count_vertices(None), 0)


class TestArcGISClientQueries(unittest.TestCase):
    def test_page_query_has_no_simplification_params(self):
        captured = {}

        class FakeFetcher:
            def post_form(self, url, params):
                captured["url"] = url
                captured["params"] = params
                return json.dumps(
                    {"type": "FeatureCollection", "features": []}).encode()

        client = ArcGISInventoryClient(fetcher=FakeFetcher())
        client.page("https://example.test/L/MapServer/1", 0, 100)
        self.assertNotIn("maxAllowableOffset", captured["params"])
        self.assertNotIn("geometryPrecision", captured["params"])
        self.assertEqual(captured["params"]["resultOffset"], 0)
        self.assertIn("OBJECTID", captured["params"]["orderByFields"])

    def test_arcgis_error_raises(self):
        class FakeFetcher:
            def post_form(self, url, params):
                return json.dumps(
                    {"error": {"code": 400, "message": "bad"}}).encode()

        client = ArcGISInventoryClient(fetcher=FakeFetcher())
        with self.assertRaises(HistoryError):
            client.count("https://example.test/L/MapServer/1")


if __name__ == "__main__":
    unittest.main()


class TestDocIndexQueue(unittest.TestCase):
    def setUp(self):
        self.conn = connect_history(":memory:")
        backfill_source(self.conn, SOURCE, FakeClient(3), page_size=10)

    def test_seed_and_batch(self):
        queued = history.seed_doc_queue(self.conn, "SJRWMD")
        self.assertEqual(queued, 3)
        self.assertEqual(history.seed_doc_queue(self.conn, "SJRWMD"), 0)

        def fetch(permit_no, sequence):
            return ("https://example.test/index", [
                {"doc_id": "1", "title": "RAI", "doc_date": "2025-01-01",
                 "attributes": {}},
                {"doc_id": "2", "title": "Fee", "doc_date": "2025-01-02",
                 "attributes": {}}])

        result = history.run_doc_index_batch(self.conn, "SJRWMD", fetch,
                                             batch_size=2)
        self.assertEqual(result["done"], 2)
        self.assertEqual(result["docs_indexed"], 4)
        status = {(r["district"], r["status"]): r["n"]
                  for r in history.doc_queue_status(self.conn)}
        self.assertEqual(status[("SJRWMD", "done")], 2)
        self.assertEqual(status[("SJRWMD", "pending")], 1)

    def test_batch_failure_recorded_not_silent(self):
        history.seed_doc_queue(self.conn, "SJRWMD")

        def fetch(permit_no, sequence):
            raise HistoryError("boom")

        result = history.run_doc_index_batch(self.conn, "SJRWMD", fetch,
                                             batch_size=1)
        self.assertEqual(result["failed"], 1)
        row = self.conn.execute(
            "SELECT status, last_error FROM doc_index_queue "
            "WHERE status='failed'").fetchone()
        self.assertIn("boom", row["last_error"])

    def test_partial_document_page_rolls_back_before_marking_sequence_failed(self):
        history.seed_doc_queue(self.conn, "SJRWMD")

        def fetch(permit_no, sequence):
            return ("https://example.test/index", [
                {"doc_id": "first", "title": "RAI", "attributes": {}},
                {"title": "malformed row without document ID", "attributes": {}},
            ])

        result = history.run_doc_index_batch(
            self.conn, "SJRWMD", fetch, batch_size=1)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM document_index"
        ).fetchone()[0], 0)
        row = self.conn.execute(
            "SELECT status, attempts, last_error FROM doc_index_queue "
            "WHERE status='failed'").fetchone()
        self.assertEqual(row["status"], "failed")
        self.assertEqual(row["attempts"], 1)
        self.assertIn("doc_id", row["last_error"])


class TestSafeTombstoneReconciliation(unittest.TestCase):
    def setUp(self):
        self.conn = connect_history(":memory:")

    def test_failed_page_rollback_restores_counters_for_resume(self):
        class MidPageFailureClient(FakeClient):
            def page(self, layer_url, offset, page_size,
                     order_field="OBJECTID", where="1=1"):
                self.pages_requested.append(offset)
                return {"features": [feature(1), None]}

        with self.assertRaisesRegex(HistoryError, "page feature must be a JSON object"):
            backfill_source(
                self.conn, SOURCE, MidPageFailureClient(2), page_size=2)

        failed = self.conn.execute(
            "SELECT * FROM backfill_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(failed["status"], "failed")
        self.assertEqual(failed["next_offset"], 0)
        self.assertEqual(failed["pages"], 0)
        self.assertEqual(failed["records_seen"], 0)
        self.assertEqual(failed["records_new"], 0)
        self.assertEqual(failed["records_changed"], 0)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM backfill_run_records WHERE run_id=?",
            (failed["id"],)
        ).fetchone()[0], 0)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM inventory_records"
        ).fetchone()[0], 0)

        resumed = backfill_source(
            self.conn, SOURCE, FakeClient(2), page_size=2)
        self.assertEqual(resumed["status"], "complete")
        self.assertTrue(resumed["complete_scan"])
        self.assertEqual(resumed["records_seen"], 2)
        self.assertEqual(resumed["records_new"], 2)

    def test_non_object_feature_properties_fail_closed(self):
        class MalformedPropertiesClient(FakeClient):
            def page(self, layer_url, offset, page_size,
                     order_field="OBJECTID", where="1=1"):
                self.pages_requested.append(offset)
                malformed = feature(2)
                malformed["properties"] = []
                return {"features": [feature(1), malformed]}

        with self.assertRaisesRegex(
                HistoryError, "feature properties must be a JSON object"):
            backfill_source(
                self.conn, SOURCE, MalformedPropertiesClient(2), page_size=2)
        run = self.conn.execute(
            "SELECT * FROM backfill_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(run["status"], "failed")
        self.assertEqual(run["records_seen"], 0)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM inventory_records"
        ).fetchone()[0], 0)

    def test_short_page_fails_closed_and_does_not_create_tombstones(self):
        class ShortPageClient(FakeClient):
            def page(self, layer_url, offset, page_size,
                     order_field="OBJECTID", where="1=1"):
                self.pages_requested.append(offset)
                return {"features": [feature(offset)]}

        with self.assertRaisesRegex(HistoryError, "incomplete page"):
            backfill_source(self.conn, SOURCE, ShortPageClient(5), page_size=2)
        run = self.conn.execute(
            "SELECT * FROM backfill_runs ORDER BY id DESC LIMIT 1").fetchone()
        self.assertEqual(run["status"], "failed")
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM backfill_run_records WHERE run_id=?",
            (run["id"],)).fetchone()[0], 0)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM inventory_record_lifecycle_events").fetchone()[0], 0)

    def test_duplicate_ids_fail_closed(self):
        class DuplicateClient(FakeClient):
            def page(self, layer_url, offset, page_size,
                     order_field="OBJECTID", where="1=1"):
                self.pages_requested.append(offset)
                return {"features": [feature(1), feature(1)]}

        with self.assertRaisesRegex(HistoryError, "duplicate source record ID"):
            backfill_source(self.conn, SOURCE, DuplicateClient(2), page_size=2)
        run = self.conn.execute(
            "SELECT * FROM backfill_runs ORDER BY id DESC LIMIT 1").fetchone()
        self.assertEqual(run["status"], "failed")
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM backfill_run_records WHERE run_id=?",
            (run["id"],)).fetchone()[0], 0)

    def test_changed_end_count_marks_scan_incomplete(self):
        class ChangingCountClient(FakeClient):
            def __init__(self):
                super().__init__(3)
                self.count_calls = 0

            def count(self, layer_url, where="1=1"):
                self.count_calls += 1
                return 3 if self.count_calls == 1 else 4

        summary = backfill_source(
            self.conn, SOURCE, ChangingCountClient(), page_size=3)
        self.assertEqual(summary["status"], "incomplete")
        self.assertFalse(summary["complete_scan"])
        self.assertEqual(summary["error"] is None, False)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM inventory_record_lifecycle_events").fetchone()[0], 0)

    def test_two_complete_absences_tombstone_then_reappearance_restores(self):
        initial = backfill_source(
            self.conn, SOURCE, FakeClient(3), page_size=3)
        self.assertTrue(initial["complete_scan"])
        self.assertEqual(initial["reconciliation"]["tombstoned"], 0)

        first_absence = backfill_source(
            self.conn, SOURCE, FakeClient(2), page_size=2)
        self.assertTrue(first_absence["complete_scan"])
        self.assertEqual(first_absence["reconciliation"]["tombstoned"], 0)
        self.assertEqual(self.conn.execute(
            "SELECT miss_count FROM inventory_record_missing_observations "
            "WHERE source_key=? AND source_record_id='2'",
            (SOURCE["source_key"],)).fetchone()["miss_count"], 1)

        second_absence = backfill_source(
            self.conn, SOURCE, FakeClient(2), page_size=2)
        self.assertEqual(second_absence["reconciliation"]["tombstoned"], 1)
        lifecycle = history.record_lifecycle(self.conn, SOURCE["source_key"], "2")
        self.assertEqual([item["event_type"] for item in lifecycle], ["tombstoned"])
        self.assertEqual(len(history.active_inventory_records(
            self.conn, SOURCE["source_key"])), 2)

        restored = backfill_source(
            self.conn, SOURCE, FakeClient(3), page_size=3)
        self.assertTrue(restored["complete_scan"])
        lifecycle = history.record_lifecycle(self.conn, SOURCE["source_key"], "2")
        self.assertEqual(
            [item["event_type"] for item in lifecycle],
            ["tombstoned", "restored"])
        self.assertEqual(len(history.active_inventory_records(
            self.conn, SOURCE["source_key"])), 3)

    def test_reconciliation_rejects_partial_or_unknown_runs(self):
        partial = backfill_source(
            self.conn, SOURCE, FakeClient(4), page_size=2, max_pages=1)
        run_id = partial["id"]
        with self.assertRaisesRegex(HistoryError, "completed source scan"):
            history.reconcile_missing_records(
                self.conn, SOURCE["source_key"], run_id)
        with self.assertRaises(HistoryError):
            history.reconcile_missing_records(
                self.conn, SOURCE["source_key"], 999999)


    def test_source_scope_change_resets_absence_streak(self):
        backfill_source(self.conn, SOURCE, FakeClient(3), page_size=3)
        scope_a = {**SOURCE, "layer_url": SOURCE["layer_url"] + "/scope-a"}
        first = backfill_source(
            self.conn, scope_a, FakeClient(2), page_size=2)
        self.assertEqual(first["reconciliation"]["tombstoned"], 0)
        scope_b = {**SOURCE, "layer_url": SOURCE["layer_url"] + "/scope-b"}
        second = backfill_source(
            self.conn, scope_b, FakeClient(2), page_size=2)
        self.assertEqual(second["reconciliation"]["tombstoned"], 0)
        row = self.conn.execute(
            "SELECT miss_count, scope_hash FROM "
            "inventory_record_missing_observations WHERE source_key=? "
            "AND source_record_id='2'", (SOURCE["source_key"],)).fetchone()
        self.assertEqual(row["miss_count"], 1)
        self.assertTrue(row["scope_hash"])


    def test_out_of_order_completed_run_cannot_change_lifecycle(self):
        first = backfill_source(
            self.conn, SOURCE, FakeClient(3), page_size=3)
        second = backfill_source(
            self.conn, SOURCE, FakeClient(3), page_size=3)
        with self.assertRaisesRegex(HistoryError, "most recent source scan"):
            history.reconcile_missing_records(
                self.conn, SOURCE["source_key"], first["id"])
        self.assertEqual(second["status"], "complete")
