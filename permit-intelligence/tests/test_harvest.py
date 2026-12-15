"""Harvest ingest behaviour: idempotent counts and failure isolation."""
from __future__ import annotations

import gc
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from permit_intel.harvest import run_harvest

FIXTURES = Path(__file__).resolve().parents[1] / "data" / "fixtures"


def _watchlist(tmp: Path) -> Path:
    path = tmp / "watchlist.json"
    path.write_text(json.dumps({
        "comment": "harvest test",
        "watchlist": [
            {
                "agency": "SJRWMD",
                "permit_no": "15570",
                "sequences": ["92", "97", "104"],
                "enabled": True,
                "label": "harvest test",
            },
            {
                "agency": "SFWMD",
                "permit_no": "333789",
                "enabled": True,
                "label": "offline unsupported",
            },
        ],
    }), encoding="utf-8")
    return path


class HarvestTestCase(unittest.TestCase):
    def _db(self, tmp: Path) -> Path:
        return tmp / "harvest.db"

    def test_first_run_collects_and_second_run_does_not_count_unchanged(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            tmp = Path(td)
            db = self._db(tmp)
            wl = _watchlist(tmp)
            # Offline collection supports SJRWMD only; keep the unsupported
            # SFWMD entry so the run can also prove failure isolation below.
            first = run_harvest(db, wl, fixtures=FIXTURES)
            first_ok = [e for e in first["entries"]
                        if e["status"] == "ok"]
            self.assertEqual(len(first_ok), 1)
            self.assertEqual(first_ok[0]["agency"], "SJRWMD")
            self.assertEqual(first["totals"]["docs_new"], 10)
            self.assertEqual(first["totals"]["docs_unchanged"], 0)
            self.assertEqual(first["totals"]["entries_failed"], 1)
            self.assertEqual(first["totals"]["entries_ok"], 1)

            conn = sqlite3.connect(db)
            conn.row_factory = sqlite3.Row
            docs = int(conn.execute(
                "SELECT COUNT(*) AS n FROM documents").fetchone()[0])
            permits = int(conn.execute(
                "SELECT COUNT(*) AS n FROM permits").fetchone()["n"])
            runs = [
                {"source": r["source"], "status": r["status"],
                 "docs_seen": r["docs_seen"], "docs_new": r["docs_new"]}
                for r in conn.execute(
                    "SELECT source,status,docs_seen,docs_new FROM monitor_runs "
                    "ORDER BY id")
            ]
            conn.close()
            self.assertEqual(docs, 10)
            self.assertGreaterEqual(permits, 1)
            self.assertEqual(len(runs), 2)
            failed = [r for r in runs if r["status"] == "failed"]
            ok = [r for r in runs if r["status"] == "ok"]
            self.assertEqual(len(failed), 1)
            self.assertEqual(failed[0]["source"], "harvest:SFWMD")
            self.assertEqual(len(ok), 1)
            self.assertEqual(ok[0]["docs_seen"], 10)
            self.assertEqual(ok[0]["docs_new"], 10)

            second = run_harvest(db, wl, fixtures=FIXTURES)
            self.assertEqual(second["totals"]["docs_new"], 0)
            self.assertEqual(second["totals"]["docs_unchanged"], 10)
            self.assertEqual(second["totals"]["entries_ok"], 1)
            self.assertEqual(second["totals"]["entries_failed"], 1)
            conn = sqlite3.connect(db)
            docs = int(conn.execute(
                "SELECT COUNT(*) AS n FROM documents").fetchone()[0])
            conn.close()
            self.assertEqual(docs, 10)
            gc.collect()


if __name__ == "__main__":
    unittest.main()