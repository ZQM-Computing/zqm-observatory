"""Regression tests for 2026-12-13 audit defects (core lane).

Covers: demo/live provenance labeling, monotonic is_demo, evidence
claims population, rai_items.document_id NOT NULL + migration, report
unknown-permit error, LIKE wildcard escaping, quickstart analyze step.
"""
import io
import sqlite3
import unittest
from contextlib import redirect_stderr, redirect_stdout

from permit_intel import cli, dashboard
from permit_intel.db import (add_document, connect, init_db, provenance,
                             upsert_permit)
from permit_intel.evidence import claims_for_permit, populate_claims
from permit_intel.ingest import seed_demo
from permit_intel.reports import export_report, report_data


def fresh():
    conn = connect(":memory:")
    init_db(conn)
    return conn


class ProvenanceTest(unittest.TestCase):
    def test_mixed_labeling_and_monotonic_is_demo(self):
        conn = fresh()
        pid = upsert_permit(conn, id="SJRWMD-1-1", agency="SJRWMD",
                            permit_no="1", sequence="1",
                            title="Demo permit (demo)", is_demo=1)
        add_document(conn, permit_id=pid, title="RAI letter",
                     text="request for additional information",
                     classification="rai_letter", is_demo=1)
        # Live monitoring upsert must not relabel as purely live.
        upsert_permit(conn, id=pid, is_demo=0, status="pending")
        row = conn.execute("SELECT is_demo FROM permits WHERE id=?",
                           (pid,)).fetchone()
        self.assertEqual(row[0], 1)
        add_document(conn, permit_id=pid, title="Live index row",
                     text="", classification="other", is_demo=0)
        prov = provenance(conn, pid)
        self.assertEqual(prov["label"], "mixed")
        self.assertEqual(prov["documents_demo"], 1)
        self.assertEqual(prov["documents_live"], 1)
        data = report_data(conn, pid)
        self.assertTrue(data["is_demo"])
        self.assertIn("MIXED", data["demo_banner"])
        md = export_report(conn, pid, "md")
        self.assertIn("mixed demo + live-monitored", md)
        self.assertNotIn("Demo data:** no", md)

    def test_live_only_label(self):
        conn = fresh()
        pid = upsert_permit(conn, id="SJRWMD-2-1", is_demo=0)
        add_document(conn, permit_id=pid, title="Live doc", text="x",
                     classification="other", is_demo=0)
        self.assertEqual(provenance(conn, pid)["label"], "live")
        self.assertIsNone(report_data(conn, pid)["demo_banner"])


class EvidenceClaimsTest(unittest.TestCase):
    def test_populate_claims_idempotent(self):
        conn = fresh()
        seed_demo(conn)
        # analyze-equivalent RAI extraction for seq 92
        from permit_intel.rai import extract_rai_items, reconcile, \
            store_rai_items
        for row in conn.execute(
                "SELECT id, permit_id, text FROM documents "
                "WHERE classification='rai_letter'").fetchall():
            store_rai_items(conn, extract_rai_items(
                row[0], row[1], row[2] or ""))
        for (pid,) in conn.execute("SELECT id FROM permits").fetchall():
            reconcile(conn, pid)
        created = populate_claims(conn, "SJRWMD-15570-92")
        self.assertGreater(created, 0)
        claims = claims_for_permit(conn, "SJRWMD-15570-92")
        self.assertTrue(all(c["source_document_id"] for c in claims))
        self.assertTrue(any("fee_only" in c["claim"] for c in claims))
        self.assertEqual(populate_claims(conn, "SJRWMD-15570-92"), 0)
        md = export_report(conn, "SJRWMD-15570-92", "md")
        self.assertIn("RAI item(s) extracted", md)


class SchemaTest(unittest.TestCase):
    def test_document_id_not_null_fresh(self):
        conn = fresh()
        cols = {r[1]: r for r in conn.execute("PRAGMA table_info(rai_items)")}
        self.assertEqual(cols["document_id"][3], 1)
        self.assertIn("is_demo", cols)
        pid = upsert_permit(conn, id="X-1")
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO rai_items (permit_id, document_id) "
                "VALUES (?, NULL)", (pid,))

    def test_migration_from_nullable_schema(self):
        conn = connect(":memory:")
        conn.executescript("""
            CREATE TABLE permits (id TEXT PRIMARY KEY, agency TEXT,
                permit_no TEXT, sequence TEXT, title TEXT,
                applicant_name TEXT, status TEXT, county TEXT, lat REAL,
                lon REAL, source_url TEXT, first_seen TEXT, last_seen TEXT,
                is_demo INTEGER);
            CREATE TABLE documents (id INTEGER PRIMARY KEY, permit_id TEXT,
                title TEXT, is_demo INTEGER);
            CREATE TABLE rai_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT, permit_id TEXT,
                document_id INTEGER, item_no TEXT, text TEXT,
                discipline TEXT, deliverable TEXT, deadline TEXT,
                status TEXT, confidence REAL);
            INSERT INTO permits (id, is_demo) VALUES ('X-1', 1);
            INSERT INTO documents VALUES (1, 'X-1', 'doc', 1);
            INSERT INTO rai_items (permit_id, document_id, item_no)
            VALUES ('X-1', 1, '1');
        """)
        init_db(conn)
        cols = {r[1]: r for r in conn.execute("PRAGMA table_info(rai_items)")}
        self.assertEqual(cols["document_id"][3], 1)
        row = conn.execute(
            "SELECT document_id, is_demo FROM rai_items").fetchone()
        self.assertEqual(tuple(row), (1, 1))


class CliAndSearchTest(unittest.TestCase):
    def test_report_unknown_permit_clean_error(self):
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            rc = cli.main(["--db", ":memory:", "report", "NOPE-404"])
        self.assertEqual(rc, 2)
        self.assertIn("not found", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())

    def test_like_wildcards_escaped(self):
        conn = fresh()
        upsert_permit(conn, id="A-1", title="100% coverage")
        upsert_permit(conn, id="A-2", title="1000 coverage")
        upsert_permit(conn, id="A-3", title="under_score")
        upsert_permit(conn, id="A-4", title="underXscore")
        tables = dashboard._tables(conn)
        hits = dashboard.load_permits(conn, tables, "100%")
        self.assertEqual([h["id"] for h in hits], ["A-1"])
        hits = dashboard.load_permits(conn, tables, "under_score")
        self.assertEqual([h["id"] for h in hits], ["A-3"])


if __name__ == "__main__":
    unittest.main()
