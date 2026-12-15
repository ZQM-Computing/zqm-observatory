"""District registry / unification tests (all offline)."""
import json
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from permit_intel import districts
from permit_intel.collector import CollectorError
from permit_intel.db import init_db
from permit_intel.permit_analytics import load_watchlist
from permit_intel.publish import run_publish


class TestRegistry(unittest.TestCase):
    def test_all_five_districts_registered_with_status(self):
        self.assertEqual(
            set(districts.supported_agencies()),
            {"SJRWMD", "SRWMD", "NWFWMD", "SFWMD", "SWFWMD"})
        for agency in districts.supported_agencies():
            status = districts.district_status(agency)
            self.assertIn(status["status"],
                          ("integrated-verified", "partial",
                           "partial-blocked"))
            self.assertTrue(status["note"])

    def test_swfwmd_not_claimed_verified(self):
        self.assertEqual(districts.district_status("SWFWMD")["status"],
                         "partial-blocked")
        self.assertEqual(districts.district_status("SFWMD")["status"],
                         "partial")

    def test_unknown_agency_rejected(self):
        with self.assertRaises(CollectorError):
            districts.make_collector("DEP")
        self.assertIsNone(districts.district_status("DEP"))


class TestValidateEntry(unittest.TestCase):
    def test_sequence_districts_require_sequences(self):
        for agency in ("SJRWMD", "NWFWMD"):
            err = districts.validate_entry(
                {"agency": agency, "permit_no": "123",
                 "sequences": []})
            self.assertIn("sequences", err)

    def test_srwmd_full_reference_embeds_sequence(self):
        self.assertIsNone(districts.validate_entry(
            {"agency": "SRWMD", "permit_no": "ERP-075-255794-1",
             "sequences": []}))
        self.assertIsNotNone(districts.validate_entry(
            {"agency": "SRWMD", "permit_no": "255794",
             "sequences": []}))

    def test_sfwmd_swfwmd_need_no_sequences(self):
        self.assertIsNone(districts.validate_entry(
            {"agency": "SFWMD", "permit_no": "49-116453-P",
             "sequences": []}))
        self.assertIsNone(districts.validate_entry(
            {"agency": "SWFWMD", "permit_no": "900116",
             "sequences": []}))

    def test_unsupported_agency_error_lists_supported(self):
        err = districts.validate_entry(
            {"agency": "DEP", "permit_no": "1", "sequences": ["1"]})
        self.assertIn("unsupported agency", err)
        self.assertIn("SWFWMD", err)


class TestWatchlistMultiDistrict(unittest.TestCase):
    def test_default_watchlist_covers_all_districts(self):
        entries = load_watchlist()
        self.assertEqual({e["agency"] for e in entries},
                         {"SJRWMD", "SRWMD", "NWFWMD", "SFWMD",
                          "SWFWMD"})
        swfwmd = [e for e in entries if e["agency"] == "SWFWMD"][0]
        self.assertFalse(swfwmd["enabled"])
        sjrwmd = [e for e in entries if e["agency"] == "SJRWMD"][0]
        self.assertEqual(sjrwmd["sequences"], ["92", "97", "104"])
        self.assertTrue(sjrwmd["enabled"])


class TestPublishMultiDistrict(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        init_db(self.conn)
        self.tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.tmp.name, "observatory")

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_disabled_entry_skipped_loudly_not_failed(self):
        watchlist = [
            {"agency": "SWFWMD", "permit_no": "900116",
             "sequences": [], "enabled": False,
             "label": "disabled dark"},
            {"agency": "SJRWMD", "permit_no": "999",
             "sequences": ["1"], "label": "fake ok"},
        ]

        class Fake:
            def __init__(self, conn=None):
                self.conn = conn

            def fetch_permit_index(self, permit_no, sequences=None):
                return [{"permit": {"id": "SJRWMD-999-1",
                                    "agency": "SJRWMD",
                                    "permit_no": "999",
                                    "sequence": "1", "is_demo": 1},
                         "documents": [], "is_demo": 1}]

        summary = run_publish(
            self.conn, watchlist, self.out, live=True,
            now="2026-12-14T12:00:00+00:00",
            collector_factory=lambda conn: Fake(conn))
        self.assertEqual(summary["status"], "ok")
        by_agency = {e["agency"]: e for e in summary["collection"]}
        self.assertEqual(by_agency["SWFWMD"]["status"],
                         "skipped_disabled")
        self.assertIn("disabled", by_agency["SWFWMD"]["error"])
        self.assertEqual(summary["failures"], [])
        self.assertIn("skipped-disabled", summary["collection_note"])


if __name__ == "__main__":
    unittest.main()
