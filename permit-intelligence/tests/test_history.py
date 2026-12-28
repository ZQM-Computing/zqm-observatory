import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from permit_intel import history
from permit_intel.history import (
    ArcGISInventoryClient, HistoryError, backfill_source,
    connect_history, coverage_report, count_vertices)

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

    def test_dedupe_and_change_detection(self):
        backfill_source(self.conn, SOURCE, FakeClient(3), page_size=10)
        # Second full run (fresh run row): no duplicates.
        self.conn.execute("DELETE FROM backfill_runs")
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

    def test_resume_restarts_when_source_count_changes(self):
        with self.assertRaises(HistoryError):
            backfill_source(
                self.conn, SOURCE, FakeClient(5, fail_at_offset=2),
                page_size=2)
        old = self.conn.execute(
            "SELECT * FROM backfill_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(old["status"], "failed")

        restarted = FakeClient(6)
        summary = backfill_source(self.conn, SOURCE, restarted,
                                  page_size=2)
        self.assertEqual(restarted.pages_requested[0], 0)
        self.assertNotEqual(summary["id"], old["id"])
        self.assertEqual(summary["source_total"], 6)
        self.assertTrue(summary["snapshot_reconciliation"]["snapshot_eligible"])

    def test_snapshot_reconciliation_compares_ids_and_hashes(self):
        class FeatureClient(FakeClient):
            def __init__(self, features):
                super().__init__(total=len(features))
                self.features = features

            def page(self, layer_url, offset, page_size,
                     order_field="OBJECTID", where="1=1"):
                return {"type": "FeatureCollection",
                        "features": self.features[offset:offset + page_size]}

        first = [feature(1), feature(2), feature(3)]
        initial = backfill_source(self.conn, SOURCE, FeatureClient(first),
                                  page_size=10)
        self.assertEqual(
            initial["snapshot_reconciliation"]["comparison_state"],
            "baseline_unavailable")

        second = [feature(1), feature(2, applicant="Changed Applicant"),
                  feature(4)]
        updated = backfill_source(self.conn, SOURCE, FeatureClient(second),
                                  page_size=10, resume=False)
        report = updated["snapshot_reconciliation"]
        self.assertEqual(report["comparison_state"], "compared")
        self.assertEqual(report["new_since_baseline"], 1)
        self.assertEqual(report["unobserved_since_baseline"], 1)
        self.assertEqual(report["changed_since_baseline"], 1)
        self.assertEqual(report["new_ids_sample"], ["4"])
        self.assertEqual(report["unobserved_ids_sample"], ["3"])
        self.assertEqual(report["changed_ids_sample"], ["2"])
        self.assertEqual(report["deletion_inference"], "NOT_MADE")

    def test_partial_capture_never_claims_snapshot_completeness(self):
        partial = backfill_source(self.conn, SOURCE, FakeClient(9),
                                  page_size=2, max_pages=1)
        report = partial["snapshot_reconciliation"]
        self.assertFalse(report["snapshot_eligible"])
        self.assertEqual(report["comparison_state"], "incomplete_capture")
        self.assertEqual(report["deletion_inference"], "NOT_MADE")

    def test_legacy_complete_run_without_membership_is_not_baseline(self):
        backfill_source(self.conn, SOURCE, FakeClient(3), page_size=10)
        self.conn.execute("DELETE FROM backfill_run_records")
        self.conn.commit()
        report = history.snapshot_reconciliation(self.conn, "test-erp")
        self.assertFalse(report["snapshot_eligible"])
        self.assertEqual(report["comparison_state"], "incomplete_capture")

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
