"""WS1 core tests: persistent IDs/history, status traceability,
document fingerprint change detection, monitor failure visibility,
seed idempotency, and collector politeness (offline/injected opener).
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from permit_intel.changes import detect_changes
from permit_intel.collector import CollectorError, SJRWMDCollector
from permit_intel.db import (add_document, connect, fingerprint, init_db,
                             permit_history, record_monitor_run,
                             upsert_permit)
from permit_intel.ingest import default_fixture_dir, seed_demo


class CoreTestCase(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        init_db(self.conn)

    def tearDown(self):
        self.conn.close()

    def make_permit(self, status="pending"):
        return upsert_permit(
            self.conn, agency="SJRWMD", permit_no="15570", sequence="92",
            title="UF Surge Area Flooding (demo)",
            applicant_name="University of Florida", status=status,
            county="Alachua",
            source_url="https://www.sjrwmd.com/permitting/", is_demo=1)


class TestPersistentIdsAndHistory(CoreTestCase):
    def test_persistent_id_and_source_history(self):
        pid = self.make_permit()
        self.assertEqual(pid, "SJRWMD-15570-92")
        # Re-ingestion with the same identity updates, never duplicates.
        pid2 = upsert_permit(self.conn, id=pid, status="pending",
                             title="UF Surge Area Flooding (demo)")
        self.assertEqual(pid2, pid)
        count = self.conn.execute(
            "SELECT COUNT(*) AS n FROM permits").fetchone()["n"]
        self.assertEqual(count, 1)

        doc_id = add_document(
            self.conn, permit_id=pid, title="RAI letter (demo)",
            doc_type="rai_letter", classification="rai_letter",
            classification_confidence=0.95,
            source_url="https://www.sjrwmd.com/permitting/",
            published_at="2025-09-17", text="1. Please provide ...",
            is_demo=1)
        history = permit_history(self.conn, pid)
        self.assertEqual(history["permit"]["id"], pid)
        self.assertEqual(history["permit"]["is_demo"], 1)
        self.assertIsNotNone(history["permit"]["first_seen"])
        self.assertEqual(len(history["documents"]), 1)
        doc = history["documents"][0]
        self.assertEqual(doc["id"], doc_id)
        self.assertEqual(doc["sha256"], fingerprint("1. Please provide ..."))
        self.assertEqual(doc["source_url"],
                         "https://www.sjrwmd.com/permitting/")
        self.assertIsNotNone(doc["retrieved_at"])  # provenance
        self.assertEqual(history["change_events"][0]["kind"],
                         "new_document")

    def test_unknown_permit_history_is_empty_not_error(self):
        history = permit_history(self.conn, "SJRWMD-00000-1")
        self.assertIsNone(history["permit"])
        self.assertEqual(history["documents"], [])


class TestStatusTraceability(CoreTestCase):
    def test_status_change_recorded_with_source(self):
        pid = self.make_permit(status="pending")
        doc_id = add_document(
            self.conn, permit_id=pid, title="Permit issued (demo)",
            classification="permit_issued", text="issued", is_demo=1)
        upsert_permit(self.conn, id=pid,
                      status="issued - petition not final",
                      source_document_id=doc_id,
                      note="demo status change")
        # Same status again: no duplicate event.
        upsert_permit(self.conn, id=pid,
                      status="issued - petition not final")
        events = permit_history(self.conn, pid)["status_events"]
        self.assertEqual(len(events), 2)
        self.assertIsNone(events[0]["old_status"])
        self.assertEqual(events[0]["new_status"], "pending")
        self.assertEqual(events[1]["old_status"], "pending")
        self.assertEqual(events[1]["new_status"],
                         "issued - petition not final")
        self.assertEqual(events[1]["source_document_id"], doc_id)
        self.assertEqual(events[1]["note"], "demo status change")
        self.assertIsNotNone(events[1]["observed_at"])


class TestDocumentFingerprintChanges(CoreTestCase):
    def test_new_vs_revised_vs_unchanged(self):
        pid = self.make_permit()
        first = add_document(self.conn, permit_id=pid, title="Plans (demo)",
                             classification="plans", text="v1", is_demo=1)
        # Identical re-add: same id, no new row, no new change event.
        again = add_document(self.conn, permit_id=pid, title="Plans (demo)",
                             classification="plans", text="v1", is_demo=1)
        self.assertEqual(again, first)
        # Revised content under the same title: new row + revised event,
        # old version retained for history.
        revised = add_document(self.conn, permit_id=pid,
                               title="Plans (demo)",
                               classification="plans", text="v2", is_demo=1)
        self.assertNotEqual(revised, first)
        history = permit_history(self.conn, pid)
        self.assertEqual(len(history["documents"]), 2)
        kinds = [e["kind"] for e in history["change_events"]]
        self.assertEqual(kinds, ["new_document", "revised_document"])
        rev = history["change_events"][1]
        self.assertEqual(rev["old_sha256"], fingerprint("v1"))
        self.assertEqual(rev["new_sha256"], fingerprint("v2"))
        self.assertEqual(rev["document_id"], revised)

    def test_detect_changes_pure_comparison(self):
        pid = self.make_permit()
        add_document(self.conn, permit_id=pid, title="Plans (demo)",
                     text="v1", is_demo=1)
        changes = detect_changes(self.conn, pid, [
            {"title": "Plans (demo)", "text": "v1"},          # unchanged
            {"title": "RAI letter (demo)", "text": "new"},    # new
        ])
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["kind"], "new_document")

        changes = detect_changes(self.conn, pid, [
            {"title": "Plans (demo)", "text": "v2"}])
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0]["kind"], "revised_document")
        self.assertEqual(changes[0]["old_sha256"], fingerprint("v1"))
        # Detection alone writes nothing.
        self.assertEqual(
            len(permit_history(self.conn, pid)["documents"]), 1)


class TestMonitorFailureVisibility(CoreTestCase):
    def test_failed_run_is_recorded_not_silent(self):
        run_id = record_monitor_run(
            self.conn, source="sjrwmd:live", status="failed",
            error="robots.txt fetch failed: boom")
        row = self.conn.execute(
            "SELECT * FROM monitor_runs WHERE id = ?", (run_id,)).fetchone()
        self.assertEqual(row["status"], "failed")
        self.assertIn("boom", row["error"])

    def test_collector_failure_raises_and_records(self):
        collector = SJRWMDCollector(
            conn=self.conn, fixture_dir="/nonexistent-fixture-dir")
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index("15570")
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1").fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["status"], "failed")
        self.assertTrue(row["error"])

    def test_collector_unknown_permit_is_failure_not_empty(self):
        collector = SJRWMDCollector(
            conn=self.conn, fixture_dir=default_fixture_dir())
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index("99999")

    def test_robots_disallow_blocks_fetch(self):
        def opener(url, headers, timeout):
            self.assertIn("ZQM-Permit-Intelligence",
                          headers["User-Agent"])
            if url.endswith("/robots.txt"):
                return b"User-agent: *\nDisallow: /permitting/\n"
            raise AssertionError("disallowed URL must not be fetched")

        collector = SJRWMDCollector(opener=opener, min_interval=0)
        with self.assertRaises(CollectorError):
            collector.fetch_url(
                "https://www.sjrwmd.com/permitting/search")

    def test_live_index_requires_sequences_fails_visibly(self):
        # Endpoint verified 2026-12-13, but per-sequence; no polite
        # enumeration path verified: live without explicit sequences
        # must fail visibly, never guess.
        def opener(url, headers, timeout):
            raise AssertionError("no fetch without explicit sequences")

        collector = SJRWMDCollector(conn=self.conn, opener=opener,
                                    min_interval=0)
        with self.assertRaises(CollectorError) as ctx:
            collector.fetch_permit_index("15570")
        self.assertIn("explicit sequences", str(ctx.exception))
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1").fetchone()
        self.assertEqual(row["status"], "failed")


class TestSeedDemo(CoreTestCase):
    def test_seed_idempotent_and_labeled_demo(self):
        stats1 = seed_demo(self.conn)
        self.assertEqual(stats1["permits"], 3)
        self.assertGreater(stats1["documents"], 0)
        self.assertEqual(stats1["documents_new"], stats1["documents"])

        stats2 = seed_demo(self.conn)
        self.assertEqual(stats2["documents_new"], 0)
        self.assertEqual(stats2["documents_unchanged"],
                         stats2["documents"])

        permits = self.conn.execute(
            "SELECT id, is_demo FROM permits ORDER BY id").fetchall()
        self.assertEqual([p["id"] for p in permits],
                         ["SJRWMD-15570-104", "SJRWMD-15570-92",
                          "SJRWMD-15570-97"])
        self.assertTrue(all(p["is_demo"] == 1 for p in permits))
        docs = self.conn.execute(
            "SELECT COUNT(*) AS n FROM documents WHERE is_demo != 1"
        ).fetchone()["n"]
        self.assertEqual(docs, 0)

    def test_fee_receipt_never_substantive(self):
        seed_demo(self.conn)
        rows = self.conn.execute(
            "SELECT title, classification FROM documents"
            " WHERE lower(title) LIKE '%fee receipt%'").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["classification"], "fee_receipt")

    def test_collector_fixture_mode_records_ok_run(self):
        collector = SJRWMDCollector(
            conn=self.conn, fixture_dir=default_fixture_dir())
        records = collector.fetch_permit_index("15570")
        self.assertEqual(len(records), 3)
        self.assertTrue(all(r["is_demo"] == 1 for r in records))
        self.assertTrue(all(r["retrieved_at"] for r in records))
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1").fetchone()
        self.assertEqual(row["status"], "ok")
        self.assertGreater(row["docs_seen"], 0)


class TestClassifyHugeText(unittest.TestCase):
    def test_huge_body_classifies_fast_and_same(self):
        # Node-3 corpus finding 2026-12-14: extracted texts to 45 MB.
        from permit_intel.classify import classify_document
        letter = ("Request for Additional Information. Please provide "
                  "the stormwater calculations and wetland delineation. ")
        huge = letter + ("filler text about the project. " * 200_000)
        self.assertGreater(len(huge), 5_000_000)
        cls_small, _, _ = classify_document("", letter * 3)
        cls_huge, _, _ = classify_document("", huge)
        self.assertEqual(cls_huge, cls_small)


if __name__ == "__main__":
    unittest.main()
