import json
import sqlite3
import sys
from contextlib import closing
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).parents[1]))
from permit_api import PermitReadStore
from server import Store, make_server

TOKEN = "private-api-test-" + "x" * 40


class PermitApiHttpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.project_db = Store(self.root / "projects.sqlite")
        self.permit_db = self.root / "permits.sqlite"
        with closing(sqlite3.connect(self.permit_db)) as db, db:
            db.execute("""
                CREATE TABLE permits (
                    id TEXT PRIMARY KEY, agency TEXT, permit_no TEXT, sequence TEXT,
                    title TEXT, applicant_name TEXT, status TEXT, county TEXT,
                    lat REAL, lon REAL, source_url TEXT, first_seen TEXT,
                    last_seen TEXT, is_demo INTEGER NOT NULL DEFAULT 0
                )
            """)
            db.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, permit_id TEXT NOT NULL, is_demo INTEGER NOT NULL)")
            db.execute("INSERT INTO documents VALUES (1, 'fixture-1', 1)")
            db.execute(
                "INSERT INTO permits VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ("fixture-1", "SJRWMD", "15570", "92", "Synthetic fixture",
                 "Do Not Expose", "Review", "Volusia", 29.0, -81.0,
                 "https://agency.example/15570", "2026-01-01", "2026-01-02", 1),
            )
        static = self.root / "dist"
        static.mkdir()
        (static / "index.html").write_text("test shell")
        self.server = make_server(
            ("127.0.0.1", 0), TOKEN, self.project_db, static,
            permit_store=PermitReadStore(self.permit_db, enabled=True),
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def call(self, path, method="GET", token=TOKEN):
        req = Request(
            self.url + path, method=method,
            headers={"Authorization": "Bearer " + token},
        )
        try:
            with urlopen(req, timeout=5) as response:
                return response.status, json.loads(response.read()), response.headers
        except HTTPError as exc:
            return exc.code, json.loads(exc.read()), exc.headers

    def test_private_summary_and_permit_projection(self):
        status, summary, headers = self.call("/api/permit-intelligence/summary")
        self.assertEqual(status, 200)
        self.assertEqual(summary["demo_only_records"], 1)
        self.assertFalse(summary["publication_authorized"])
        self.assertEqual(headers["Cache-Control"], "no-store")

        query = urlencode({"agency": "SJRWMD", "county": "Volusia", "q": "15570"})
        status, result, _ = self.call("/api/permit-intelligence/permits?" + query)
        self.assertEqual(status, 200)
        self.assertEqual(result["total"], 1)
        item = result["items"][0]
        self.assertEqual(item["data_status"], "demo")
        self.assertNotIn("applicant_name", item)
        self.assertNotIn("lat", item)
        self.assertNotIn("lon", item)
        self.assertIsNone(item["title"])
        self.assertIsNone(item["source_url"])
        self.assertTrue(item["has_coordinates"])
        self.assertFalse(item["publication_authorized"])

    def test_authentication_method_and_duplicate_query_controls(self):
        self.assertEqual(self.call("/api/permit-intelligence/summary", token="")[0], 401)
        self.assertEqual(self.call("/api/permit-intelligence/summary", method="POST")[0], 405)
        self.assertEqual(self.call("/api/permit-intelligence/permits?limit=1&limit=2")[0], 400)

    def test_enabled_permit_api_rejects_non_loopback_bind(self):
        with self.assertRaisesRegex(ValueError, "requires a loopback IP bind"):
            make_server(
                ("0.0.0.0", 0), TOKEN, self.project_db, self.root / "dist",
                permit_store=PermitReadStore(self.permit_db, enabled=True),
            )

    def test_endpoint_is_not_discoverable_when_disabled(self):
        disabled = make_server(("127.0.0.1", 0), TOKEN, self.project_db, self.root / "dist")
        thread = threading.Thread(target=disabled.serve_forever, daemon=True)
        thread.start()
        try:
            req = Request(
                f"http://127.0.0.1:{disabled.server_port}/api/permit-intelligence/summary",
                headers={"Authorization": "Bearer " + TOKEN},
            )
            with self.assertRaises(HTTPError) as error:
                urlopen(req, timeout=5)
            self.assertEqual(error.exception.code, 404)
        finally:
            disabled.shutdown()
            disabled.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
