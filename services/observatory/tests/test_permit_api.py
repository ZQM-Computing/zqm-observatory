import sqlite3
from contextlib import closing
import tempfile
from pathlib import Path
import unittest

from permit_api import PermitReadStore, PermitStoreUnavailable


class PermitReadStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "permit-intel.sqlite"
        with sqlite3.connect(self.path) as db:
            db.execute("""
                CREATE TABLE permits (
                    id TEXT PRIMARY KEY, agency TEXT, permit_no TEXT, sequence TEXT,
                    title TEXT, applicant_name TEXT, status TEXT, county TEXT,
                    lat REAL, lon REAL, source_url TEXT, first_seen TEXT,
                    last_seen TEXT, is_demo INTEGER NOT NULL DEFAULT 0
                )
            """)
            db.execute("CREATE TABLE documents (id INTEGER PRIMARY KEY, permit_id TEXT NOT NULL, is_demo INTEGER NOT NULL)")
            db.executemany(
                "INSERT INTO permits VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                [
                    ("demo-1", "SJRWMD", "15570", "92", "Demo wetland review",
                     "Private Person", "Under Review", "Volusia", 29.0, -81.0,
                     "https://agency.example/15570", "2026-01-01", "2026-01-03", 0),
                    ("source-1", "FDEP", "ERP-22", "1", "Source record",
                     "Another Private Person", "Issued", "Volusia", 28.9, -81.2,
                     "https://agency.example/ERP-22", "2026-01-02", "2026-01-04", 1),
                    ("source-2", "FDEP", "ERP-23", "1", "Second source record",
                     "Third Private Person", "Pending", "Lake", None, None,
                     "https://agency.example/ERP-23", "2026-01-02", "2026-01-02", 0),
                ],
            )
            db.executemany(
                "INSERT INTO documents VALUES (?,?,?)",
                [(1, "demo-1", 1), (2, "source-1", 0),
                 (3, "mixed-1", 1), (4, "mixed-1", 0)],
            )
            db.execute(
                "INSERT INTO permits VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                ("mixed-1", "SWFWMD", "MIX-1", "1", "Mixed provenance",
                 "Fourth Private Person", "Review", "Pinellas", None, None,
                 "https://agency.example/MIX-1", "2026-01-01", "2026-01-01", 0),
            )
        self.store = PermitReadStore(self.path, enabled=True)

    def tearDown(self):
        self.temp.cleanup()

    def test_disabled_by_default_and_missing_database_fail_closed(self):
        with self.assertRaises(PermissionError):
            PermitReadStore(self.path).summary()
        with self.assertRaises(PermitStoreUnavailable):
            PermitReadStore(Path(self.temp.name) / "missing.sqlite", enabled=True).summary()

    def test_summary_is_aggregate_and_explicitly_not_publishable(self):
        result = self.store.summary()
        self.assertEqual(result["total_records"], 4)
        self.assertEqual(result["demo_only_records"], 1)
        self.assertEqual(result["live_monitored_only_records"], 1)
        self.assertEqual(result["mixed_demo_and_live_records"], 1)
        self.assertEqual(result["provenance_unknown_records"], 1)
        self.assertEqual(result["agency_count"], 3)
        self.assertEqual(result["county_count"], 3)
        self.assertFalse(result["publication_authorized"])

    def test_projection_excludes_personal_names_and_unreviewed_coordinates(self):
        result = self.store.list_permits(limit=10)
        self.assertEqual(result["total"], 4)
        self.assertEqual(result["items"][0]["id"], "source-1")
        first = result["items"][0]
        self.assertNotIn("applicant_name", first)
        self.assertNotIn("lat", first)
        self.assertNotIn("lon", first)
        self.assertTrue(first["has_coordinates"])
        self.assertEqual(first["location_review_status"], "not_reviewed")
        self.assertEqual(first["data_status"], "live_monitored")
        self.assertFalse(first["publication_authorized"])
        self.assertEqual(result["items"][1]["data_status"], "demo")
        self.assertEqual(result["items"][2]["data_status"], "provenance_unknown")
        self.assertEqual(result["items"][3]["data_status"], "mixed_demo_and_live")

    def test_filters_are_parameterized_and_bounded(self):
        result = self.store.list_permits(q="ERP", agency="FDEP", county="Volusia", status="Issued")
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["id"], "source-1")
        self.assertEqual(self.store.list_permits(q="' OR 1=1 --")["total"], 0)
        self.assertEqual(self.store.list_permits(limit=999)["limit"], 25)
        self.assertEqual(self.store.list_permits(offset=-1)["offset"], 0)
        with self.assertRaises(ValueError):
            self.store.list_permits(q="x" * 121)

    def test_source_links_reject_active_and_local_url_schemes(self):
        from permit_api import safe_source_url
        self.assertEqual(safe_source_url("https://agency.example/record"), "https://agency.example/record")
        self.assertIsNone(safe_source_url("javascript:alert(1)"))
        self.assertIsNone(safe_source_url("http://agency.example/record"))
        self.assertIsNone(safe_source_url("https://user:pass@agency.example/record"))
        self.assertIsNone(safe_source_url("https://localhost/record"))

    def test_database_is_read_only(self):
        with self.assertRaises(sqlite3.OperationalError):
            with closing(self.store._connect()) as db:
                db.execute("DELETE FROM permits")
        self.assertEqual(self.store.summary()["total_records"], 4)


if __name__ == "__main__":
    unittest.main()
