"""WS-B tests: RAI aging / deadlines / timeline / extraction quality.

Run: PYTHONPATH=src python3 -m unittest discover -s tests -v
  or PYTHONPATH=src python3 -m unittest tests.test_rai_analytics -v

The Surge demo test seeds + analyzes exactly the way cli.cmd_analyze
does (seed_demo, classify unclassified, extract from rai_letter docs,
reconcile) and asserts the demo truth does not regress:
20 items, all unresolved_gap, fee_only x20.
"""

import os
import sqlite3
import sys
import unittest
from datetime import date

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "src"))

from permit_intel.rai_analytics import (  # noqa: E402
    NO_DEADLINE_LABEL, deadline_report, extraction_quality_markdown,
    extraction_quality_report, llm_extract_rai_items_stub, rai_aging,
    render_extraction_quality_markdown, render_rai_timeline)

DDL = """
CREATE TABLE permits (
  id TEXT PRIMARY KEY, agency TEXT, permit_no TEXT, sequence TEXT,
  title TEXT, applicant_name TEXT, status TEXT, county TEXT,
  lat REAL, lon REAL, source_url TEXT, first_seen TEXT, last_seen TEXT,
  is_demo INT);
CREATE TABLE documents (
  id TEXT PRIMARY KEY, permit_id TEXT, title TEXT, doc_type TEXT,
  source_url TEXT, local_path TEXT, sha256 TEXT, retrieved_at TEXT,
  published_at TEXT, text TEXT, classification TEXT,
  classification_confidence REAL, is_demo INT);
CREATE TABLE rai_items (
  id TEXT PRIMARY KEY, permit_id TEXT, document_id TEXT, item_no TEXT,
  text TEXT, discipline TEXT, deliverable TEXT, deadline TEXT,
  status TEXT, confidence REAL);
CREATE TABLE reconciliations (
  id TEXT PRIMARY KEY, rai_item_id TEXT, document_id TEXT, verdict TEXT,
  rationale TEXT, confidence REAL, verified_by TEXT, verified_at TEXT);
"""

AS_OF = date(2026, 4, 15)


def make_conn():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(DDL)
    conn.execute(
        "INSERT INTO permits (id, title, status, is_demo) VALUES "
        "('TEST-1', 'Test <Permit> & Co', 'under review', 1)")
    conn.execute(
        "INSERT INTO permits (id, title, status, is_demo) VALUES "
        "('TEST-2', 'Other permit', 'under review', 0)")
    # RAI letter published 2026-01-05; retrieved much later.  Aging must
    # use published_at (basis reported), not retrieved_at.
    conn.execute(
        "INSERT INTO documents (id, permit_id, title, published_at, "
        "retrieved_at, classification, is_demo) VALUES "
        "('doc-rai', 'TEST-1', 'RAI <letter>', '2026-01-05', "
        "'2026-04-01T00:00:00+00:00', 'rai_letter', 1)")
    # Second letter: no published_at -> retrieved_at fallback.
    conn.execute(
        "INSERT INTO documents (id, permit_id, title, published_at, "
        "retrieved_at, classification, is_demo) VALUES "
        "('doc-rai2', 'TEST-1', 'RAI follow-up', NULL, "
        "'2026-03-16T10:00:00+00:00', 'rai_letter', 1)")
    conn.execute(
        "INSERT INTO documents (id, permit_id, title, published_at, "
        "retrieved_at, classification, is_demo) VALUES "
        "('doc-fee', 'TEST-1', 'Fee Receipt', '2026-02-01', "
        "'2026-02-02', 'fee_receipt', 1)")
    items = [
        # id, doc, no, discipline, deliverable, deadline, status, conf
        ("i1", "doc-rai", "1", "stormwater", "stormwater calculations",
         "2026-04-05", "unresolved_gap", 0.91),      # overdue 10d
        ("i2", "doc-rai", "2", "stormwater", "",
         "2026-04-20", "open", 0.70),                # due in 5d
        ("i3", "doc-rai", "3", "wetlands/environmental", "umam assessment",
         None, "unresolved_gap", 0.55),              # no deadline
        ("i4", "doc-rai", "4", "species/wildlife", "species survey",
         "within 90 days", "open", 0.80),            # unanchored
        ("i5", "doc-rai2", "1", "stormwater", "plan sheets",
         "2026-03-01", "responded", 0.88),           # passed, responded
        ("i6", "doc-rai2", "2", "floodplain", None,
         "2026-04-15", "partially_responded", 0.62),  # due today
    ]
    for iid, doc, no, disc, deliverable, deadline, status, conf in items:
        conn.execute(
            "INSERT INTO rai_items (id, permit_id, document_id, item_no, "
            "text, discipline, deliverable, deadline, status, confidence) "
            "VALUES (?, 'TEST-1', ?, ?, ?, ?, ?, ?, ?, ?)",
            (iid, doc, no,
             "Please provide <script>alert(1)</script> item %s" % no,
             disc, deliverable, deadline, status, conf))
    conn.execute(
        "INSERT INTO reconciliations (id, rai_item_id, document_id, "
        "verdict, rationale, confidence, verified_by) VALUES "
        "('r1', 'i1', 'doc-fee', 'fee_only', 'receipt only', 0.9, "
        "'heuristic:test')")
    conn.execute(
        "INSERT INTO reconciliations (id, rai_item_id, document_id, "
        "verdict, rationale, confidence, verified_by) VALUES "
        "('r2', 'i3', 'doc-fee', 'fee_only', 'receipt only', 0.9, "
        "'heuristic:test')")
    conn.commit()
    return conn


class TestAgingMath(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()
        self.aging = rai_aging(self.conn, "TEST-1", as_of=AS_OF)
        self.by_id = {i["id"]: i for i in self.aging["items"]}

    def test_days_open_from_published_at(self):
        # 2026-01-05 -> 2026-04-15 = 100 days; basis stated honestly.
        self.assertEqual(self.by_id["i1"]["days_open"], 100)
        self.assertEqual(self.by_id["i1"]["source_date"], "2026-01-05")
        self.assertEqual(self.by_id["i1"]["source_date_basis"],
                         "published_at")
        self.assertEqual(self.by_id["i1"]["aging_bucket"], "90+")

    def test_days_open_falls_back_to_retrieved_at(self):
        # 2026-03-16 -> 2026-04-15 = 30 days.
        self.assertEqual(self.by_id["i5"]["days_open"], 30)
        self.assertEqual(self.by_id["i5"]["source_date_basis"],
                         "retrieved_at")
        self.assertEqual(self.by_id["i5"]["aging_bucket"], "0-30")

    def test_bucket_boundaries(self):
        # Same letter, different as_of: 30/31/60/61/90/91 day edges.
        cases = [(date(2026, 2, 4), 30, "0-30"),
                 (date(2026, 2, 5), 31, "31-60"),
                 (date(2026, 3, 6), 60, "31-60"),
                 (date(2026, 3, 7), 61, "61-90"),
                 (date(2026, 4, 5), 90, "61-90"),
                 (date(2026, 4, 6), 91, "90+")]
        for as_of, days, bucket in cases:
            item = {i["id"]: i for i in rai_aging(
                self.conn, "TEST-1", as_of=as_of)["items"]}["i1"]
            self.assertEqual(item["days_open"], days, as_of)
            self.assertEqual(item["aging_bucket"], bucket, as_of)

    def test_grouped_by_discipline_and_status(self):
        self.assertEqual(self.aging["item_count"], 6)
        self.assertEqual(
            self.aging["by_discipline"]["stormwater"]["total"], 3)
        self.assertEqual(
            self.aging["by_discipline"]["stormwater"]["overdue"], 1)
        self.assertEqual(
            self.aging["by_status"]["unresolved_gap"]["total"], 2)
        self.assertEqual(self.aging["summary"]["overdue"], 1)
        self.assertEqual(self.aging["summary"]["unresolved"], 5)
        self.assertEqual(
            self.aging["summary"]["source_date_basis_counts"],
            {"published_at": 4, "retrieved_at": 2})
        self.assertTrue(self.aging["caveats"])

    def test_all_permits_when_permit_id_none(self):
        aging = rai_aging(self.conn, as_of=AS_OF)
        self.assertEqual(aging["item_count"], 6)
        self.assertIsNone(aging["permit_id"])

    def test_as_of_accepts_string(self):
        aging = rai_aging(self.conn, "TEST-1", as_of="2026-04-15")
        self.assertEqual(aging["as_of"], "2026-04-15")

    def test_unknown_and_future_dated(self):
        self.conn.execute(
            "INSERT INTO rai_items (id, permit_id, document_id, item_no, "
            "text, discipline, status, confidence) VALUES "
            "('i-orphan', 'TEST-1', 'doc-missing', '9', 'orphan item', "
            "'general', 'open', 0.5)")
        self.conn.execute(
            "INSERT INTO documents (id, permit_id, title, published_at, "
            "classification) VALUES ('doc-future', 'TEST-1', 'Future', "
            "'2027-01-01', 'rai_letter')")
        self.conn.execute(
            "INSERT INTO rai_items (id, permit_id, document_id, item_no, "
            "text, discipline, status, confidence) VALUES "
            "('i-future', 'TEST-1', 'doc-future', '10', 'future item', "
            "'general', 'open', 0.5)")
        self.conn.commit()
        by_id = {i["id"]: i for i in rai_aging(
            self.conn, "TEST-1", as_of=AS_OF)["items"]}
        self.assertIsNone(by_id["i-orphan"]["days_open"])
        self.assertEqual(by_id["i-orphan"]["aging_bucket"], "unknown")
        self.assertEqual(by_id["i-orphan"]["source_date_basis"], "unknown")
        self.assertLess(by_id["i-future"]["days_open"], 0)
        self.assertEqual(by_id["i-future"]["aging_bucket"], "future_dated")


class TestDeadlines(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()
        self.report = deadline_report(self.conn, "TEST-1", as_of=AS_OF)
        self.by_id = {i["id"]: i for i in self.report}

    def test_overdue_flagging(self):
        i1 = self.by_id["i1"]
        self.assertTrue(i1["overdue"])
        self.assertEqual(i1["deadline_state"], "overdue")
        self.assertEqual(i1["days_past_deadline"], 10)
        self.assertEqual(i1["days_to_deadline"], -10)

    def test_upcoming_and_due_today(self):
        self.assertEqual(self.by_id["i2"]["deadline_state"], "upcoming")
        self.assertEqual(self.by_id["i2"]["days_to_deadline"], 5)
        self.assertFalse(self.by_id["i2"]["overdue"])
        self.assertEqual(self.by_id["i6"]["deadline_state"], "due_today")
        self.assertEqual(self.by_id["i6"]["days_to_deadline"], 0)
        self.assertFalse(self.by_id["i6"]["overdue"])

    def test_no_deadline_is_absence_of_extraction(self):
        i3 = self.by_id["i3"]
        self.assertEqual(i3["deadline_state"], "no_deadline_extracted")
        self.assertEqual(i3["deadline_label"], NO_DEADLINE_LABEL)
        self.assertIn("absence of extraction", i3["deadline_label"])
        self.assertIsNone(i3["days_to_deadline"])
        self.assertFalse(i3["overdue"])

    def test_unanchored_phrase_not_computable(self):
        i4 = self.by_id["i4"]
        self.assertEqual(i4["deadline_state"], "unanchored_phrase")
        self.assertEqual(i4["deadline_raw"], "within 90 days")
        self.assertIsNone(i4["deadline_date"])
        self.assertFalse(i4["overdue"])

    def test_responded_past_deadline_not_called_overdue(self):
        i5 = self.by_id["i5"]
        self.assertEqual(i5["deadline_state"],
                         "deadline_passed_status_responded")
        self.assertFalse(i5["overdue"])
        self.assertIn("cannot be verified", i5["deadline_label"])

    def test_urgency_order(self):
        # overdue, due today, upcoming, unanchored, no-deadline,
        # responded last.
        self.assertEqual([i["id"] for i in self.report],
                         ["i1", "i6", "i2", "i4", "i3", "i5"])
        self.assertEqual([i["urgency_rank"] for i in self.report],
                         [1, 2, 3, 4, 5, 6])


class TestTimeline(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()
        self.html = render_rai_timeline(self.conn, "TEST-1", as_of=AS_OF)

    def test_fragment_contains_truth(self):
        self.assertIn("fee_only", self.html)
        self.assertIn("unresolved_gap", self.html)
        self.assertIn("OVERDUE", self.html)
        self.assertIn("2026-01-05", self.html)          # letter date
        self.assertIn("published_at", self.html)        # basis stated
        self.assertIn("100 days open", self.html)
        self.assertIn("demo data", self.html)
        self.assertIn("stormwater", self.html)
        self.assertIn("no deadline extracted", self.html)
        self.assertIn("heuristic", self.html)

    def test_self_contained_and_escaped(self):
        self.assertNotIn("<script>alert(1)</script>", self.html)
        self.assertIn("&lt;script&gt;", self.html)
        self.assertNotIn("http://", self.html)
        self.assertNotIn("https://", self.html)
        self.assertNotIn("<link", self.html)
        self.assertIn('style="', self.html)  # inline styles only

    def test_empty_permit_is_honest_absence(self):
        html = render_rai_timeline(self.conn, "TEST-2", as_of=AS_OF)
        self.assertIn("No RAI items extracted", html)
        self.assertIn("absence of extraction", html)


class TestQualityReport(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()
        self.report = extraction_quality_report(self.conn, "TEST-1")

    def test_numbers(self):
        r = self.report
        self.assertEqual(r["item_count"], 6)
        self.assertTrue(r["is_demo"])
        self.assertEqual(r["discipline_distribution"]["stormwater"], 3)
        self.assertEqual(r["status_distribution"]["unresolved_gap"], 2)
        # deadline dates: i1, i2, i5, i6; phrase: i4; none: i3.
        self.assertEqual(r["deadline_coverage"]["with_deadline_date"], 4)
        self.assertEqual(
            r["deadline_coverage"]["with_unanchored_phrase"], 1)
        self.assertEqual(
            r["deadline_coverage"]["no_deadline_extracted"], 1)
        self.assertEqual(
            r["deadline_coverage"]["deadline_date_coverage_pct"], 66.7)
        # deliverables on i1, i3, i4, i5 (i2 empty, i6 null).
        self.assertEqual(r["deliverable_coverage"]["with_deliverable"], 4)
        self.assertEqual(r["source_linkage"]["orphans"], 0)
        self.assertEqual(r["source_linkage"]["linked"], 6)
        self.assertEqual(r["reconciliation"]["verdict_counts"],
                         {"fee_only": 2})
        self.assertEqual(r["reconciliation"]["fee_only_count"], 2)
        self.assertEqual(r["reconciliation"]["items_without_verdict"], 4)

    def test_confidence_bands_labeled_heuristic(self):
        bands = self.report["confidence"]["bands"]
        self.assertEqual(bands["low (<0.60)"], 1)                    # 0.55
        self.assertEqual(bands["moderate (0.60-<0.75)"], 2)          # .70 .62
        self.assertEqual(bands["higher (0.75-<0.90)"], 2)            # .80 .88
        self.assertEqual(bands["highest heuristic band (>=0.90)"], 1)
        self.assertIn("not a probability",
                      self.report["confidence"]["band_meaning"])
        self.assertEqual(self.report["confidence"]["min"], 0.55)
        self.assertEqual(self.report["confidence"]["max"], 0.91)

    def test_orphan_detected(self):
        self.conn.execute(
            "INSERT INTO rai_items (id, permit_id, document_id, item_no, "
            "text, discipline, status) VALUES ('i-orphan', 'TEST-1', "
            "'doc-missing', '9', 'orphan', 'general', 'open')")
        self.conn.commit()
        report = extraction_quality_report(self.conn, "TEST-1")
        self.assertEqual(report["source_linkage"]["orphans"], 1)
        self.assertEqual(report["source_linkage"]["orphan_item_ids"],
                         ["i-orphan"])

    def test_markdown_rendering(self):
        md = render_extraction_quality_markdown(self.report)
        self.assertIn("fee_only", md)
        self.assertIn("unresolved_gap", md)
        self.assertIn("demo data", md)
        self.assertIn("not probabilities", md)
        self.assertIn("absence of extraction", md)
        self.assertEqual(md, extraction_quality_markdown(
            self.conn, "TEST-1"))

    def test_llm_stub_is_stub(self):
        with self.assertRaises(NotImplementedError):
            llm_extract_rai_items_stub("d", "p", "text")


class TestSurgeDemoTruth(unittest.TestCase):
    """Seed + analyze the way cli.cmd_analyze does; truth must hold."""

    def test_surge_demo_20_unresolved_fee_only(self):
        from permit_intel.classify import classify_document
        from permit_intel.db import connect, init_db
        from permit_intel.ingest import seed_demo
        from permit_intel.rai import (extract_rai_items, reconcile,
                                      store_rai_items)

        conn = connect(":memory:")
        init_db(conn)
        seed_demo(conn)
        for row in conn.execute(
                "SELECT id, title, text FROM documents WHERE "
                "classification IS NULL OR classification='unknown'"
        ).fetchall():
            cls, conf, _ = classify_document(row["title"] or "",
                                             row["text"] or "")
            conn.execute(
                "UPDATE documents SET classification=?, "
                "classification_confidence=? WHERE id=?",
                (cls, conf, row["id"]))
        for row in conn.execute(
                "SELECT id, permit_id, text FROM documents WHERE "
                "classification='rai_letter'").fetchall():
            store_rai_items(conn, extract_rai_items(
                row["id"], row["permit_id"], row["text"] or ""))
        for (pid,) in conn.execute("SELECT id FROM permits").fetchall():
            reconcile(conn, pid)
        conn.commit()

        report = extraction_quality_report(conn, "SJRWMD-15570-92")
        self.assertTrue(report["is_demo"])
        self.assertEqual(report["item_count"], 20)
        self.assertEqual(report["status_distribution"],
                         {"unresolved_gap": 20})
        self.assertEqual(report["reconciliation"]["verdict_counts"],
                         {"fee_only": 20})
        self.assertEqual(report["reconciliation"]["fee_only_count"], 20)
        self.assertEqual(report["source_linkage"]["orphans"], 0)
        # No deadline was extracted from the demo letters; the report
        # must say so as absence of extraction, not invent dates.
        self.assertEqual(
            report["deadline_coverage"]["with_deadline_date"], 0)
        self.assertEqual(
            report["deadline_coverage"]["no_deadline_extracted"], 20)

        aging = rai_aging(conn, "SJRWMD-15570-92", as_of=date(2026, 12, 13))
        self.assertEqual(aging["item_count"], 20)
        self.assertEqual(aging["summary"]["unresolved"], 20)
        self.assertEqual(aging["summary"]["overdue"], 0)
        # 19 items from the 2025-09-17 letter, 1 from the 2026-01-08
        # partial-response determination (both demo excerpts).
        self.assertEqual(
            aging["summary"]["source_date_basis_counts"],
            {"published_at": 20})

        timeline = render_rai_timeline(
            conn, "SJRWMD-15570-92", as_of=date(2026, 12, 13))
        self.assertIn("fee_only", timeline)
        self.assertIn("unresolved_gap", timeline)
        self.assertIn("demo data", timeline)
        self.assertIn("2025-09-17", timeline)
        conn.close()


if __name__ == "__main__":
    unittest.main()
