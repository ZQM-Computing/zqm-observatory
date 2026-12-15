"""WS4 dashboard tests.

Creates a temp DB with the contract DDL + minimal seed rows, starts the
server on an ephemeral port, and checks routes with urllib (curl-equivalent).
Run from project root:  python3 -m unittest tests.test_dashboard -v
(or discover -s tests).
"""

import json
import sqlite3
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from permit_intel.dashboard import _fallback_report, make_server  # noqa: E402

DDL = """
CREATE TABLE permits(id TEXT PRIMARY KEY, agency TEXT, permit_no TEXT,
  sequence TEXT, title TEXT, applicant_name TEXT, status TEXT, county TEXT,
  lat REAL, lon REAL, source_url TEXT, first_seen TEXT, last_seen TEXT,
  is_demo INT);
CREATE TABLE status_events(id INTEGER PRIMARY KEY, permit_id TEXT,
  old_status TEXT, new_status TEXT, observed_at TEXT,
  source_document_id INTEGER, note TEXT);
CREATE TABLE documents(id INTEGER PRIMARY KEY, permit_id TEXT, title TEXT,
  doc_type TEXT, source_url TEXT, local_path TEXT, sha256 TEXT,
  retrieved_at TEXT, published_at TEXT, text TEXT, classification TEXT,
  classification_confidence REAL, is_demo INT);
CREATE TABLE change_events(id INTEGER PRIMARY KEY, permit_id TEXT,
  document_id INTEGER, kind TEXT, detail TEXT, detected_at TEXT,
  old_sha256 TEXT, new_sha256 TEXT);
CREATE TABLE rai_items(id INTEGER PRIMARY KEY, permit_id TEXT,
  document_id INTEGER, item_no TEXT, text TEXT, discipline TEXT,
  deliverable TEXT, deadline TEXT, status TEXT, confidence REAL);
CREATE TABLE reconciliations(id INTEGER PRIMARY KEY, rai_item_id INTEGER,
  document_id INTEGER, verdict TEXT, rationale TEXT, confidence REAL,
  verified_by TEXT, verified_at TEXT);
CREATE TABLE entities(id INTEGER PRIMARY KEY, name TEXT, kind TEXT,
  normalized_name TEXT UNIQUE);
CREATE TABLE relationships(id INTEGER PRIMARY KEY, permit_id TEXT,
  entity_id INTEGER, role TEXT, confidence REAL, uncertain INT,
  evidence_document_id INTEGER, note TEXT);
CREATE TABLE evidence_claims(id INTEGER PRIMARY KEY, permit_id TEXT,
  claim TEXT, source_document_id INTEGER, retrieved_at TEXT,
  confidence REAL, status TEXT, correction_note TEXT, verified_by TEXT,
  verified_at TEXT);
CREATE TABLE monitor_runs(id INTEGER PRIMARY KEY, source TEXT,
  started_at TEXT, finished_at TEXT, status TEXT, error TEXT,
  docs_seen INT, docs_new INT, docs_changed INT);
CREATE TABLE geo_features(id INTEGER PRIMARY KEY, permit_id TEXT,
  layer TEXT, name TEXT, attributes_json TEXT, geometry_json TEXT,
  source TEXT);
CREATE TABLE opportunities(id INTEGER PRIMARY KEY, title TEXT, source TEXT,
  source_url TEXT, posted_at TEXT, due_at TEXT, description TEXT,
  related_permit_id TEXT, score REAL, score_rationale TEXT, is_demo INT);
"""

PERMIT_ID = "SJRWMD-15570-92"
EVIL_TITLE = 'Surge <script>alert(1)</script> demo permit'


def seed(db_path):
    conn = sqlite3.connect(db_path)
    conn.executescript(DDL)
    conn.execute(
        "INSERT INTO permits VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (PERMIT_ID, "SJRWMD", "15570", "92", EVIL_TITLE, "Demo Applicant LLC",
         "rai_open", "Alachua", 29.65, -82.32,
         "https://example.invalid/permit", "2026-12-01", "2026-12-13", 1),
    )
    conn.execute(
        "INSERT INTO status_events VALUES (1,?,?,?,?,?,?)",
        (PERMIT_ID, None, "under_review", "2026-12-01", None, "first seen"),
    )
    conn.execute(
        "INSERT INTO status_events VALUES (2,?,?,?,?,?,?)",
        (PERMIT_ID, "under_review", "rai_open", "2026-12-05", 1, "RAI issued"),
    )
    conn.execute(
        "INSERT INTO documents VALUES (1,?,?,?,?,?,?,?,?,?,?,?,?)",
        (PERMIT_ID, "RAI Letter 2026-12-05", "letter", None, None, "aaa",
         "2026-12-06", "2026-12-05", "1. Provide wetland delineation.",
         "rai_letter", 0.92, 1),
    )
    conn.execute(
        "INSERT INTO documents VALUES (2,?,?,?,?,?,?,?,?,?,?,?,?)",
        (PERMIT_ID, "Response to RAI (fee)", "receipt", None, None, "bbb",
         "2026-12-07", "2026-12-07", "Payment received $500.",
         "fee_receipt", 0.97, 1),
    )
    conn.execute(
        "INSERT INTO rai_items VALUES (1,?,?,?,?,?,?,?,?,?)",
        (PERMIT_ID, 1, "1", "Provide updated wetland delineation.",
         "wetlands", "delineation report", "2027-01-15", "open", 0.88),
    )
    conn.execute(
        "INSERT INTO reconciliations VALUES (1,1,2,'fee_only',"
        "'Fee receipt only; no technical content.',0.95,NULL,NULL)"
    )
    conn.execute(
        "INSERT INTO entities VALUES (1,'Demo Engineering Inc','firm',"
        "'demo engineering inc')"
    )
    conn.execute(
        "INSERT INTO entities VALUES (2,'Maybe Consultant','firm',"
        "'maybe consultant')"
    )
    conn.execute(
        "INSERT INTO relationships VALUES (1,?,1,'engineer',0.9,0,1,'named on plans')",
        (PERMIT_ID,),
    )
    conn.execute(
        "INSERT INTO relationships VALUES (2,?,2,'environmental_consultant',"
        "0.45,1,NULL,'inferred from letterhead')",
        (PERMIT_ID,),
    )
    conn.execute(
        "INSERT INTO evidence_claims VALUES (1,?,?,?,?,?,?,?,?,?)",
        (PERMIT_ID, "RAI item 1 requests a wetland delineation.", 1,
         "2026-12-06", 0.88, "extracted", None, None, None),
    )
    polygon = json.dumps({
        "type": "Polygon",
        "coordinates": [[[-82.33, 29.64], [-82.31, 29.64],
                         [-82.31, 29.66], [-82.33, 29.66], [-82.33, 29.64]]],
    })
    conn.execute(
        "INSERT INTO geo_features VALUES (1,?,?,?,?,?,?)",
        (PERMIT_ID, "parcel", "Demo parcel", '{"acres": 12.5}', polygon,
         "demo seed"),
    )
    conn.execute(
        "INSERT INTO monitor_runs VALUES (1,'sjrwmd','2026-12-12T00:00:00',"
        "'2026-12-12T00:01:00','ok',NULL,10,2,0)"
    )
    conn.execute(
        "INSERT INTO monitor_runs VALUES (2,'sjrwmd','2026-12-13T00:00:00',"
        "'2026-12-13T00:01:00','failed','connection reset by peer',0,0,0)"
    )
    conn.commit()
    conn.close()


class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db_path = str(Path(cls.tmp.name) / "permit_intel.db")
        seed(cls.db_path)
        cls.server = make_server(cls.db_path, "127.0.0.1", 0)  # ephemeral port
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        cls.tmp.cleanup()

    def get(self, path):
        url = f"http://127.0.0.1:{self.port}{path}"
        with urllib.request.urlopen(url, timeout=5) as resp:
            return resp.status, resp.headers, resp.read().decode("utf-8")

    def test_home_lists_permit_and_flags_failed_monitor(self):
        status, headers, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers.get_content_type())
        self.assertIn(PERMIT_ID, body)
        # Failed monitor run must be visibly flagged, never "no activity".
        self.assertIn("Monitor failure", body)
        self.assertIn("connection reset by peer", body)
        self.assertIn("demo data", body)

    def test_home_escapes_user_data(self):
        _, _, body = self.get("/")
        self.assertNotIn("<script>alert(1)</script>", body)
        self.assertIn("&lt;script&gt;", body)

    def test_permit_detail_sections(self):
        status, _, body = self.get(f"/permit/{PERMIT_ID}")
        self.assertEqual(status, 200)
        self.assertIn("Status timeline", body)
        self.assertIn("rai_open", body)
        # Fee receipt visually distinct + explicitly not substantive.
        self.assertIn("badge-fee", body)
        self.assertIn("not a substantive response", body)
        # RAI item + fee_only verdict.
        self.assertIn("wetland delineation", body)
        self.assertIn("fee only", body)
        # Graph with uncertain flag.
        self.assertIn("Demo Engineering Inc", body)
        self.assertIn("uncertain", body)
        # Geo overlay + inline SVG, no external tiles/CDN.
        self.assertIn("<svg", body)
        self.assertIn("<polygon", body)
        self.assertNotIn("http://cdn", body)
        self.assertNotIn("tile", body.lower().replace("tiles)", ""))
        # Evidence claims with confidence.
        self.assertIn("Evidence claims", body)
        self.assertIn("88%", body)

    def test_api_permits_search(self):
        status, headers, body = self.get("/api/permits?q=Surge")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get_content_type(), "application/json")
        data = json.loads(body)
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["permits"][0]["id"], PERMIT_ID)
        self.assertEqual(data["monitor_health"], "failed")
        _, _, body = self.get("/api/permits?q=no-such-thing")
        self.assertEqual(json.loads(body)["count"], 0)

    def test_api_permit_detail(self):
        status, _, body = self.get(f"/api/permit/{PERMIT_ID}")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["permit"]["id"], PERMIT_ID)
        self.assertEqual(len(data["documents"]), 2)
        self.assertEqual(data["reconciliations"][0]["verdict"], "fee_only")

    def test_api_monitor_shows_failed_run(self):
        status, _, body = self.get("/api/monitor")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["health"], "failed")
        self.assertEqual(data["failed_count"], 1)
        statuses = [r["status"] for r in data["runs"]]
        self.assertIn("failed", statuses)

    def test_report_route(self):
        # Works whether permit_intel.reports (WS3) is present yet or the
        # dashboard fallback summary is served.
        for fmt in ("md", "html", "json"):
            status, headers, body = self.get(
                f"/permit/{PERMIT_ID}/report?fmt={fmt}"
            )
            self.assertEqual(status, 200, fmt)
            self.assertIn("attachment", headers.get("Content-Disposition", ""))
            self.assertIn(PERMIT_ID, body)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get(f"/permit/{PERMIT_ID}/report?fmt=pdf")
        self.assertEqual(ctx.exception.code, 400)

    def test_report_fallback_message(self):
        detail = {
            "permit": {"id": PERMIT_ID, "title": "Demo", "is_demo": 1},
            "documents": [], "rai_items": [], "reconciliations": [],
            "relationships": [], "evidence_claims": [],
            "monitor": {"health": "failed"},
        }
        md = _fallback_report(detail, "md", "ModuleNotFoundError: reports")
        self.assertIn("not available", md)
        self.assertIn(PERMIT_ID, md)
        payload = json.loads(_fallback_report(detail, "json", "absent"))
        self.assertTrue(payload["fallback"])

    def test_unknown_permit_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/permit/NOPE-1")
        self.assertEqual(ctx.exception.code, 404)


class EmptyDbTest(unittest.TestCase):
    def _serve(self, db_path):
        server = make_server(db_path, "127.0.0.1", 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        return server, thread, server.server_address[1]

    def test_missing_db_graceful_seed_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            server, thread, port = self._serve(str(Path(tmp) / "missing.db"))
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/", timeout=5
                ) as resp:
                    body = resp.read().decode("utf-8")
                self.assertEqual(resp.status, 200)
                self.assertIn("seed", body.lower())
                self.assertIn("Monitoring status unknown", body)
                # Viewing must not create the DB file as a side effect.
                self.assertFalse((Path(tmp) / "missing.db").exists())
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)

    def test_empty_db_graceful(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "empty.db")
            sqlite3.connect(db_path).close()
            server, thread, port = self._serve(db_path)
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/api/monitor", timeout=5
                ) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["health"], "unknown")
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
