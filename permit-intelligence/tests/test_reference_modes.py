"""Reference-mode tests: live direct, local copy, unknown, and legacy migration.

``live_direct`` means a live reference to the source, with no specific local
copy stored.  It requires a source URL or source document id and no text or
local path.  ``local_copy`` means content or a local path is stored, even if
a source URL is also recorded.  ``unknown`` is never treated as live.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from permit_intel import dashboard  # noqa: E402
from permit_intel.db import (add_document, connect, document_columns,  # noqa: E402
                            init_db, permit_history, provenance,
                            reference_health, upsert_permit)
from permit_intel.geo import permit_provenance  # noqa: E402
from permit_intel.publish import _inventory  # noqa: E402
from permit_intel.reports import export_report  # noqa: E402


class ReferenceModeTestCase(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        init_db(self.conn)

    def tearDown(self):
        self.conn.close()

    def permit(self, permit_id="REF-1"):
        return upsert_permit(
            self.conn, id=permit_id, title="Reference test permit",
            agency="TEST AGENCY", status="pending", is_demo=0)

    def test_live_direct_metadata_fingerprint_and_provenance(self):
        pid = self.permit()
        live = add_document(
            self.conn, permit_id=pid, title="Live metadata record",
            doc_type="other", source_url="https://example.test/doc",
            source_document_id="DOC-123")
        self.assertIsInstance(live, int)
        history = permit_history(self.conn, pid)
        doc = history["documents"][0]
        self.assertEqual(doc["reference_mode"], "live_direct")
        self.assertEqual(doc["source_document_id"], "DOC-123")
        self.assertEqual(doc["text_chars"], 0)
        self.assertTrue(doc["sha256"])
        # Two metadata-only live references must not share the empty hash.
        add_document(
            self.conn, permit_id=pid, title="Other live metadata record",
            doc_type="other", source_url="https://example.test/other",
            source_document_id="DOC-456")
        history = permit_history(self.conn, pid)
        docs = {d["title"]: d for d in history["documents"]}
        self.assertNotEqual(docs["Live metadata record"]["sha256"],
                           docs["Other live metadata record"]["sha256"])
        counts = provenance(self.conn, pid)
        self.assertEqual(counts["document_count"], 2)
        self.assertEqual(counts["live_direct_document_count"], 2)
        self.assertEqual(counts["local_copy_document_count"], 0)
        self.assertEqual(counts["unknown_reference_document_count"], 0)
        self.assertEqual(reference_health(self.conn)["ok"], True)

    def test_local_copy_wins_when_content_and_source_present(self):
        pid = self.permit()
        add_document(
            self.conn, permit_id=pid, title="Downloaded copy",
            doc_type="other", source_url="https://example.test/old",
            text="body")
        history = permit_history(self.conn, pid)
        self.assertEqual(history["documents"][0]["reference_mode"],
                         "local_copy")
        counts = provenance(self.conn, pid)
        self.assertEqual(counts["live_direct_document_count"], 0)
        self.assertEqual(counts["local_copy_document_count"], 1)

    def test_unknown_is_not_guessed_as_live(self):
        pid = self.permit()
        add_document(self.conn, permit_id=pid, title="Unresolved record",
                     doc_type="other")
        doc = permit_history(self.conn, pid)["documents"][0]
        self.assertEqual(doc["reference_mode"], "unknown")
        self.assertEqual(doc["text_chars"], 0)
        self.assertTrue(doc["sha256"])  # metadata fingerprint, not empty
        counts = provenance(self.conn, pid)
        self.assertEqual(counts["unknown_reference_document_count"], 1)
        self.assertEqual(counts["live_direct_document_count"], 0)
        health = reference_health(self.conn)
        self.assertTrue(health["ok"])
        self.assertEqual(health["counts"]["unknown"], 1)

    def test_inconsistent_explicit_mode_is_rejected(self):
        pid = self.permit()
        with self.assertRaises(ValueError):
            add_document(self.conn, permit_id=pid, title="Bad live claim",
                         doc_type="other", reference_mode="live_direct")
        with self.assertRaises(ValueError):
            add_document(self.conn, permit_id=pid, title="Bad local claim",
                         doc_type="other", reference_mode="local_copy")
        self.assertEqual(provenance(self.conn, pid)["document_count"], 0)

    def test_reports_and_dashboard_expose_reference_modes(self):
        pid = self.permit()
        add_document(self.conn, permit_id=pid, title="Live source record",
                     doc_type="other", source_url="https://example.test/live",
                     source_document_id="SRC-9")
        add_document(self.conn, permit_id=pid, title="Stored copy",
                     doc_type="other", text="body")
        add_document(self.conn, permit_id=pid, title="Unknown reference",
                     doc_type="other")
        md = export_report(self.conn, pid, "md")
        self.assertIn("live (source record SRC-9)", md)
        self.assertIn("local copy (content or local path)", md)
        self.assertIn("reference not classified", md)
        tables = dashboard._tables(self.conn)
        rows = dashboard.load_permits(self.conn, tables)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documents_live_direct"], 1)
        self.assertEqual(rows[0]["documents_local_copy"], 1)
        self.assertEqual(rows[0]["documents_reference_unknown"], 1)
        detail = dashboard.load_permit_detail(self.conn, tables, pid)
        self.assertEqual(detail["permit"]["documents_live_direct"], 1)
        self.assertEqual(detail["permit"]["documents_local_copy"], 1)
        self.assertEqual(detail["permit"]["documents_reference_unknown"], 1)
        page = dashboard.render_permit(detail)
        self.assertIn("live (source record SRC-9)", page)
        self.assertIn("local copy (content or local path)", page)

    def test_document_columns_are_introspected(self):
        self.assertIn("reference_mode", document_columns(self.conn))
        self.assertIn("source_document_id", document_columns(self.conn))


class LegacyMigrationTest(unittest.TestCase):
    def test_minimal_legacy_schema_backfills_reference_modes(self):
        conn = connect(":memory:")
        conn.executescript("""
            CREATE TABLE permits (id TEXT PRIMARY KEY, agency TEXT,
                permit_no TEXT, sequence TEXT, title TEXT,
                applicant_name TEXT, status TEXT, county TEXT, lat REAL,
                lon REAL, source_url TEXT, first_seen TEXT, last_seen TEXT,
                is_demo INTEGER);
            CREATE TABLE documents (id INTEGER PRIMARY KEY, permit_id TEXT,
                title TEXT, source_url TEXT, text TEXT, is_demo INTEGER);
            CREATE TABLE rai_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT, permit_id TEXT,
                document_id INTEGER, item_no TEXT, text TEXT,
                discipline TEXT, deliverable TEXT, deadline TEXT,
                status TEXT, confidence REAL);
        """)
        conn.execute(
            "INSERT INTO permits (id, is_demo) VALUES ('LEGACY-1', 0)")
        conn.execute(
            "INSERT INTO documents (id, permit_id, title, is_demo) "
            "VALUES (1, 'LEGACY-1', 'Live legacy doc', 0)")
        conn.execute(
            "INSERT INTO documents (id, permit_id, title, is_demo) "
            "VALUES (2, 'LEGACY-1', 'Local legacy doc', 0)")
        conn.execute(
            "UPDATE documents SET source_url = 'https://example.test/legacy' "
            "WHERE id = 1")
        conn.execute(
            "UPDATE documents SET text = 'legacy body' WHERE id = 2")
        conn.commit()

        init_db(conn)

        rows = {r["title"]: r for r in conn.execute(
            "SELECT title, reference_mode, source_document_id, local_path "
            "FROM documents")}
        self.assertEqual(rows["Live legacy doc"]["reference_mode"],
                         "live_direct")
        self.assertEqual(rows["Local legacy doc"]["reference_mode"],
                         "local_copy")
        self.assertEqual(document_columns(conn), {
            "id", "permit_id", "title", "doc_type", "source_url",
            "source_document_id", "local_path", "reference_mode", "sha256",
            "retrieved_at", "published_at", "text", "classification",
            "classification_confidence", "is_demo",
        })
        inv = _inventory(conn)
        self.assertEqual(inv["counts"]["documents"], 2)
        self.assertEqual(inv["counts"]["documents_live_direct"], 1)
        self.assertEqual(inv["counts"]["documents_local_copy"], 1)
        self.assertEqual(inv["counts"]["documents_reference_unknown"], 0)
        self.assertEqual(
            {d["title"]: d["reference_mode"] for d in inv["documents"]},
            {"Live legacy doc": "live_direct",
             "Local legacy doc": "local_copy"},
        )
        geo_prov = permit_provenance(conn)["LEGACY-1"]
        self.assertEqual(geo_prov["live_direct_document_count"], 1)
        self.assertEqual(geo_prov["local_copy_document_count"], 1)
        conn.close()


if __name__ == "__main__":
    unittest.main()