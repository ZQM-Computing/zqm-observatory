from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from scripts.build_source_coverage_profiles import build_profiles, open_history_readonly


class SourceCoverageLedgerIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "history.db"
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript("""
            CREATE TABLE inventory_sources (
                source_key TEXT PRIMARY KEY, district TEXT NOT NULL, kind TEXT,
                layer_url TEXT NOT NULL, description TEXT, source_total INTEGER,
                total_checked_at TEXT, notes TEXT
            );
            CREATE TABLE inventory_records (
                id INTEGER PRIMARY KEY, district TEXT NOT NULL,
                source_key TEXT NOT NULL, source_record_id TEXT NOT NULL
            );
            CREATE TABLE backfill_runs (
                id INTEGER PRIMARY KEY, source_key TEXT NOT NULL,
                district TEXT NOT NULL, started_at TEXT NOT NULL,
                finished_at TEXT, status TEXT NOT NULL, source_total INTEGER,
                next_offset INTEGER NOT NULL, records_seen INTEGER NOT NULL,
                records_new INTEGER NOT NULL, records_changed INTEGER NOT NULL,
                pages INTEGER NOT NULL, error TEXT, scope_hash TEXT
            );
            CREATE TABLE backfill_run_records (
                run_id INTEGER NOT NULL, source_record_id TEXT NOT NULL,
                PRIMARY KEY(run_id, source_record_id)
            );
            INSERT INTO inventory_sources VALUES (
                'district-a-erp', 'District A', 'arcgis_layer',
                'https://example.invalid/FeatureServer/0', 'ERP inventory',
                2, '2026-12-28T12:00:00+00:00', ''
            );
        """)
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.temp.cleanup()

    def add_run(
        self,
        status: str = "complete",
        total: int = 2,
        seen: int = 2,
        members: tuple[str, ...] = ("A", "B"),
        scope_hash: str | None = "a" * 64,
        finished_at: str | None = "2026-12-28T12:05:00+00:00",
    ) -> None:
        self.conn.execute(
            "INSERT INTO backfill_runs VALUES (1,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                "district-a-erp", "District A", "2026-12-28T12:00:00+00:00",
                finished_at, status, total, seen, seen, 0, 0, 1, None, scope_hash,
            ),
        )
        self.conn.executemany(
            "INSERT INTO backfill_run_records VALUES (1,?)",
            [(item,) for item in members],
        )
        self.conn.executemany(
            "INSERT INTO inventory_records (district,source_key,source_record_id) VALUES ('District A','district-a-erp',?)",
            [(item,) for item in members],
        )
        self.conn.commit()

    def test_complete_run_emits_reconciled_percentage(self) -> None:
        self.add_run()
        profiles = build_profiles(
            self.conn, as_of=datetime(2026, 12, 28, tzinfo=timezone.utc)
        )
        profile = profiles[0]
        self.assertEqual(profile["observation"]["capture_status"], "complete")
        self.assertEqual(profile["coverage"]["status"], "complete")
        self.assertEqual(profile["coverage"]["percentage"], 100.0)
        self.assertEqual(profile["quality"]["duplicate_count"], 0)

    def test_partial_run_has_no_percentage(self) -> None:
        self.add_run(status="partial", total=4, seen=2, members=("A", "B"), finished_at=None)
        profile = build_profiles(self.conn)[0]
        self.assertEqual(profile["observation"]["capture_status"], "incomplete")
        self.assertEqual(profile["coverage"]["status"], "incomplete")
        self.assertIsNone(profile["coverage"]["percentage"])
        self.assertIsNone(profile["quality"]["duplicate_count"])

    def test_failed_run_is_unknown_not_empty(self) -> None:
        self.add_run(status="failed", total=2, seen=1, members=("A",), finished_at=None)
        profile = build_profiles(self.conn)[0]
        self.assertEqual(profile["observation"]["capture_status"], "failed")
        self.assertEqual(profile["coverage"]["status"], "unknown")
        self.assertIsNone(profile["coverage"]["percentage"])

    def test_complete_flag_with_bad_membership_fails_closed(self) -> None:
        self.add_run(total=2, seen=2, members=("A",))
        profile = build_profiles(self.conn)[0]
        self.assertEqual(profile["observation"]["capture_status"], "incomplete")
        self.assertEqual(profile["coverage"]["status"], "incomplete")
        self.assertIsNone(profile["coverage"]["percentage"])

    def test_missing_current_projection_row_downgrades_complete_run(self) -> None:
        self.add_run()
        self.conn.execute("DELETE FROM inventory_records WHERE source_record_id='B'")
        self.conn.commit()
        profile = build_profiles(self.conn)[0]
        self.assertEqual(profile["observation"]["capture_status"], "incomplete")
        self.assertIsNone(profile["coverage"]["percentage"])

    def test_zero_record_universe_is_not_divided_by_zero(self) -> None:
        self.add_run(total=0, seen=0, members=())
        profile = build_profiles(self.conn)[0]
        self.assertEqual(profile["coverage"]["status"], "not_applicable")
        self.assertIsNone(profile["coverage"]["percentage"])

    def test_source_health_is_separate_from_record_coverage(self) -> None:
        self.add_run()
        health = {
            "report_type": "source-health-and-reconciliation",
            "generated_at_utc": "2026-12-28T12:10:00+00:00",
            "reconciliation": {"status": "ISSUES", "issues": ["example counter mismatch"]},
            "sources": [{
                "source_id": "fdep-issued",
                "freshness_state": "STALE",
                "retrieved_at_utc": "2026-12-20T12:00:00+00:00",
            }],
        }
        digest = hashlib.sha256(json.dumps(health).encode()).hexdigest()
        profile = build_profiles(
            self.conn, health, digest, {"district-a-erp": "fdep-issued"}
        )[0]
        self.assertEqual(profile["coverage"]["status"], "complete")
        self.assertEqual(profile["operational_health"]["freshness_state"], "STALE")
        self.assertEqual(profile["operational_health"]["report_reconciliation_status"], "ISSUES")
        self.assertEqual(profile["operational_health"]["report_reconciliation_issue_count"], 1)

    def test_health_mapping_must_resolve_exact_source_id(self) -> None:
        health = {
            "report_type": "source-health-and-reconciliation",
            "generated_at_utc": "2026-12-28T12:10:00+00:00",
            "reconciliation": {"status": "CONSISTENT", "issues": []},
            "sources": [],
        }
        with self.assertRaisesRegex(ValueError, "was not found"):
            build_profiles(
                self.conn, health, "a" * 64, {"district-a-erp": "missing-id"}
            )

    def test_no_capture_means_unknown_not_zero(self) -> None:
        profile = build_profiles(self.conn)[0]
        self.assertEqual(profile["observation"]["capture_status"], "not_attempted")
        self.assertEqual(profile["coverage"]["status"], "unknown")
        self.assertIsNone(profile["coverage"]["percentage"])
        self.assertEqual(profile["universe"]["denominator_status"], "unknown")

    def test_readonly_connection_rejects_writes(self) -> None:
        readonly = open_history_readonly(self.db_path)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                readonly.execute(
                    "INSERT INTO inventory_sources (source_key,district,kind,layer_url) VALUES ('x','x','x','x')"
                )
        finally:
            readonly.close()


if __name__ == "__main__":
    unittest.main()
