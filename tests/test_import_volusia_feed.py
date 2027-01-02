"""Tests for scripts/import_volusia_feed.py (synthetic fixture only)."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "import_volusia_feed", ROOT / "scripts" / "import_volusia_feed.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
FIXTURE = ROOT / "tests" / "fixtures" / "volusia-feed-synthetic.json"


def load():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class ImportVolusiaFeedTest(unittest.TestCase):
    def test_synthetic_fixture_imports_with_provenance(self):
        result = mod.import_feed(load())
        self.assertEqual(result["indicator_count"], 2)
        self.assertEqual(result["categories"], ["Climate", "Demographics"])
        for record in result["indicators"]:
            self.assertTrue(record["source"])
            self.assertTrue(record["vintage"])
            self.assertTrue(record["fetched_at"])

    def test_missing_provenance_rejected(self):
        feed = load()
        feed["indicators"][0]["source"] = ""
        with self.assertRaises(ValueError):
            mod.import_feed(feed)

    def test_count_mismatch_rejected(self):
        feed = load()
        feed["indicator_count"] = 7
        with self.assertRaises(ValueError):
            mod.import_feed(feed)

    def test_wrong_version_rejected(self):
        feed = copy.deepcopy(load())
        feed["version"] = 2
        with self.assertRaises(ValueError):
            mod.import_feed(feed)


if __name__ == "__main__":
    unittest.main()
