"""WS-A publish pipeline tests. All offline: live-mode tests inject a
fake collector via the collector_factory seam or use entries that are
rejected before any network access (unsupported agency / missing
sequences). No test makes a network request."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from permit_intel import db as dbmod
from permit_intel.classify import classify_document
from permit_intel.collector import CollectorError
from permit_intel.ingest import seed_demo
from permit_intel.publish import run_publish
from permit_intel.rai import extract_rai_items, reconcile, store_rai_items

WATCHLIST = [{"agency": "SJRWMD", "permit_no": "15570",
              "sequences": ["92", "97", "104"], "label": "Surge (demo)"}]


def analyze(conn):
    """Replicate cli.cmd_analyze's classify/extract/reconcile core."""
    for row in conn.execute(
            "SELECT id, title, text FROM documents WHERE classification "
            "IS NULL OR classification='unknown'").fetchall():
        cls, conf, _ = classify_document(row["title"] or "",
                                         row["text"] or "")
        conn.execute("UPDATE documents SET classification=?, "
                     "classification_confidence=? WHERE id=?",
                     (cls, conf, row["id"]))
    for row in conn.execute(
            "SELECT id, permit_id, text FROM documents WHERE "
            "classification='rai_letter'").fetchall():
        store_rai_items(conn, extract_rai_items(
            row["id"], row["permit_id"], row["text"] or ""))
    for (pid,) in conn.execute("SELECT id FROM permits"):
        reconcile(conn, pid)
    conn.commit()


class PublishTestCase(unittest.TestCase):
    def setUp(self):
        self.conn = dbmod.connect(":memory:")
        dbmod.init_db(self.conn)
        seed_demo(self.conn)
        analyze(self.conn)
        # Pin seed provenance timestamps before the fixed publish day so
        # the generated_at clamp does not move the snapshot date to the
        # real current date (time-bomb fix, 2026-12-15).
        self.conn.execute(
            "UPDATE documents SET retrieved_at='2026-12-13T12:00:00+00:00'")
        self.conn.execute(
            "UPDATE permits SET first_seen='2026-12-13T12:00:00+00:00',"
            " last_seen='2026-12-13T12:00:00+00:00'")
        self.conn.commit()
        self._tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self._tmp.name, "observatory")

    def tearDown(self):
        self._tmp.cleanup()
        self.conn.close()

    def publish(self, day="2026-12-14T12:00:00+00:00", **kw):
        return run_publish(self.conn, WATCHLIST, self.out, now=day, **kw)

    def read_json(self, *parts):
        with open(os.path.join(self.out, *parts), encoding="utf-8") as fh:
            return json.load(fh)

    def read_text(self, *parts):
        with open(os.path.join(self.out, *parts), encoding="utf-8") as fh:
            return fh.read()


class TestOfflineBaseline(PublishTestCase):
    def test_snapshot_manifest_change_feed_and_root_products(self):
        summary = self.publish()
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["collection_status"], "skipped_offline")
        self.assertIn("offline", summary["collection_note"])
        self.assertTrue(summary["is_baseline"])
        self.assertIsNone(summary["previous_snapshot"])
        self.assertEqual(summary["license"], "UNDECIDED")

        snap = os.path.join("snapshots", "2026-12-14")
        for rel in [os.path.join(snap, "layers", "permits.geojson"),
                    os.path.join(snap, "stac-catalog.json"),
                    os.path.join(snap, "intel-digest.md"),
                    os.path.join(snap, "change-feed.json"),
                    os.path.join(snap, "change-feed.md"),
                    os.path.join(snap, "snapshot.json"),
                    os.path.join("layers", "permits.geojson"),
                    "stac-catalog.json", "intel-digest.md",
                    "change-feed.json", "change-feed.md", "snapshot.json",
                    os.path.join("snapshots", "manifest.json")]:
            self.assertTrue(os.path.isfile(os.path.join(self.out, rel)), rel)

        manifest = self.read_json("snapshots", "manifest.json")
        self.assertEqual(manifest["license"], "UNDECIDED")
        self.assertEqual(len(manifest["snapshots"]), 1)
        entry = manifest["snapshots"][0]
        self.assertEqual(entry["date"], "2026-12-14")
        self.assertEqual(entry["license"], "UNDECIDED")
        self.assertTrue(entry["source"])
        self.assertTrue(entry["retrieval_dates"])
        self.assertTrue(entry["method"])
        self.assertEqual(entry["counts"]["documents"], 10)
        self.assertEqual(entry["counts"]["rai_items"], 20)

        snapshot = self.read_json(snap, "snapshot.json")
        self.assertEqual(len(snapshot["documents"]), 10)
        self.assertTrue(all(d["sha256"] and d["permit_id"] and d["title"]
                            for d in snapshot["documents"]))
        self.assertEqual(len(snapshot["rai_items"]), 20)

        feed = self.read_json(snap, "change-feed.json")
        self.assertTrue(feed["is_baseline"])
        self.assertEqual(feed["new_documents"], [])
        self.assertIn("baseline", feed["note"])
        self.assertIn("Baseline snapshot",
                      self.read_text(snap, "change-feed.md"))
        self.assertIn("skipped_offline",
                      self.read_text(snap, "change-feed.md"))

    def test_every_product_carries_license_source_method_retrieval(self):
        self.publish()
        snap = os.path.join("snapshots", "2026-12-14")
        for rel in [os.path.join(snap, "layers", "permits.geojson"),
                    os.path.join(snap, "stac-catalog.json"),
                    os.path.join(snap, "intel-digest.md"),
                    os.path.join(snap, "change-feed.json"),
                    os.path.join(snap, "change-feed.md"),
                    os.path.join(snap, "snapshot.json"),
                    os.path.join("snapshots", "manifest.json"),
                    "stac-catalog.json", "intel-digest.md",
                    "change-feed.md"]:
            text = self.read_text(rel)
            self.assertIn("UNDECIDED", text, rel)
        layer = self.read_json(snap, "layers", "permits.geojson")
        self.assertEqual(layer["license"], "UNDECIDED")
        self.assertTrue(layer["source"] and layer["method"]
                        and layer["retrieval_dates"])
        catalog = self.read_json(snap, "stac-catalog.json")
        self.assertEqual(catalog["license"], "UNDECIDED")
        self.assertTrue(catalog["observatory:source"])
        self.assertTrue(catalog["observatory:retrieval_dates"])
        self.assertTrue(catalog["observatory:method"])

    def test_surge_truth_intact(self):
        # What seeding + analysis actually produces (verified): the
        # demo RAI letters extract 20 items, all unresolved_gap, and
        # every reconciliation verdict is fee_only.
        summary = self.publish()
        self.assertEqual(summary["counts"]["rai_items"], 20)
        self.assertEqual(summary["counts"]["rai_by_status"],
                         {"unresolved_gap": 20})
        verdicts = [r[0] for r in self.conn.execute(
            "SELECT verdict FROM reconciliations")]
        self.assertEqual(verdicts, ["fee_only"] * 20)
        snapshot = self.read_json("snapshots", "2026-12-14", "snapshot.json")
        self.assertTrue(all(i["status"] == "unresolved_gap"
                            for i in snapshot["rai_items"]))
        self.assertIn("demo", self.read_text(
            "snapshots", "2026-12-14", "intel-digest.md").lower())

    def test_offline_publish_records_no_monitor_run(self):
        before = self.conn.execute(
            "SELECT COUNT(*) FROM monitor_runs").fetchone()[0]
        self.publish()
        after = self.conn.execute(
            "SELECT COUNT(*) FROM monitor_runs").fetchone()[0]
        self.assertEqual(before, after)


class TestChangeFeedDiff(PublishTestCase):
    def test_second_publish_shows_new_revised_and_rai_change(self):
        self.publish("2026-12-14T12:00:00+00:00")
        dbmod.add_document(
            self.conn, permit_id="SJRWMD-15570-92",
            title="New response letter (demo test)",
            text="Substantive response body for diff testing.",
            classification="substantive_response", is_demo=1,
            retrieved_at="2026-12-15T09:00:00+00:00")
        existing = self.conn.execute(
            "SELECT title FROM documents WHERE permit_id='SJRWMD-15570-92' "
            "ORDER BY id LIMIT 1").fetchone()[0]
        dbmod.add_document(
            self.conn, permit_id="SJRWMD-15570-92", title=existing,
            text="Revised body: fingerprint differs from the baseline.",
            classification="administrative", is_demo=1,
            retrieved_at="2026-12-15T09:05:00+00:00")
        # Diff-mechanics only: flip one item's stored status directly
        # to prove status changes surface (not a claim about Surge).
        item_id = self.conn.execute(
            "SELECT id FROM rai_items ORDER BY id LIMIT 1").fetchone()[0]
        self.conn.execute(
            "UPDATE rai_items SET status='responded' WHERE id=?",
            (item_id,))
        self.conn.commit()

        summary = self.publish("2026-12-15T12:00:00+00:00")
        self.assertFalse(summary["is_baseline"])
        self.assertEqual(summary["previous_snapshot"], "2026-12-14")
        self.assertEqual(summary["changes"]["new_documents"], 1)
        self.assertEqual(summary["changes"]["revised_documents"], 1)
        self.assertEqual(summary["changes"]["rai_status_changes"], 1)

        feed = self.read_json("snapshots", "2026-12-15", "change-feed.json")
        self.assertEqual(feed["new_documents"][0]["title"],
                         "New response letter (demo test)")
        self.assertEqual(feed["revised_documents"][0]["title"], existing)
        self.assertTrue(feed["revised_documents"][0]["previous_sha256"])
        change = feed["rai_status_changes"][0]
        self.assertEqual(change["rai_item_id"], item_id)
        self.assertEqual(change["old_status"], "unresolved_gap")
        self.assertEqual(change["new_status"], "responded")
        md = self.read_text("snapshots", "2026-12-15", "change-feed.md")
        self.assertIn("New response letter (demo test)", md)
        self.assertIn("unresolved_gap -> responded", md)

        manifest = self.read_json("snapshots", "manifest.json")
        self.assertEqual([s["date"] for s in manifest["snapshots"]],
                         ["2026-12-14", "2026-12-15"])

    def test_same_day_rerun_versions_without_destroying_history(self):
        # Audit fix: same-day republish must version (-2), never
        # overwrite the earlier snapshot in place.
        self.publish()
        snap_layers = os.path.join(
            self.out, "snapshots", "2026-12-14", "layers")
        marker = os.path.join(snap_layers, "marker.geojson")
        with open(marker, "w", encoding="utf-8") as fh:
            fh.write("{}")
        summary = self.publish()  # same day, same now
        self.assertFalse(summary["is_baseline"])
        self.assertTrue(os.path.exists(marker))
        self.assertTrue(os.path.isdir(
            os.path.join(self.out, "snapshots", "2026-12-14-2")))
        manifest = self.read_json("snapshots", "manifest.json")
        self.assertEqual(len(manifest["snapshots"]), 2)


class FakeCollector:
    """Offline stand-in: fails for permit 15570, succeeds otherwise.

    Deliberately does NOT record a monitor_run on failure, to prove
    publish records the failure itself when the collector did not.
    """

    def __init__(self, conn=None):
        self.conn = conn

    def fetch_permit_index(self, permit_no, sequences=None):
        if str(permit_no) == "15570":
            raise CollectorError("simulated collection failure (test)")
        return [{
            "permit": {"id": f"SJRWMD-{permit_no}-1", "agency": "SJRWMD",
                       "permit_no": str(permit_no), "sequence": "1",
                       "source_url": "https://example.invalid/index",
                       "is_demo": 1},
            "documents": [{"title": "[1] Fake index document (demo test)",
                           "text": "fake metadata body",
                           "classification": "other", "is_demo": 1,
                           "retrieved_at": "2026-12-14T11:00:00+00:00"}],
            "source": "fake", "retrieved_at": "2026-12-14T11:00:00+00:00",
            "is_demo": 1,
        }]


class TestLiveFailureVisibility(PublishTestCase):
    def test_partial_failure_recorded_and_on_products(self):
        watchlist = WATCHLIST + [
            {"agency": "SJRWMD", "permit_no": "999", "sequences": ["1"],
             "label": "fake ok entry"}]
        summary = run_publish(
            self.conn, watchlist, self.out, live=True,
            now="2026-12-14T12:00:00+00:00",
            collector_factory=lambda conn: FakeCollector(conn))
        self.assertEqual(summary["status"], "partial")
        self.assertEqual(summary["collection_status"], "partial")
        self.assertEqual(len(summary["failures"]), 1)
        self.assertIn("simulated collection failure",
                      summary["failures"][0]["error"])
        ok = [e for e in summary["collection"] if e["status"] == "ok"]
        self.assertEqual(len(ok), 1)
        self.assertEqual(ok[0]["docs_new"], 1)

        runs = [dict(r) for r in self.conn.execute(
            "SELECT * FROM monitor_runs WHERE status='failed'")]
        self.assertTrue(any("simulated collection failure" in (r["error"] or "")
                            for r in runs), runs)

        snap = os.path.join("snapshots", "2026-12-14")
        feed_md = self.read_text(snap, "change-feed.md")
        self.assertIn("FAILED", feed_md)
        self.assertIn("simulated collection failure", feed_md)
        digest = self.read_text(snap, "intel-digest.md")
        self.assertIn("FAILED", digest)
        snapshot = self.read_json(snap, "snapshot.json")
        self.assertEqual(len(snapshot["collection_failures"]), 1)
        manifest = self.read_json("snapshots", "manifest.json")
        self.assertEqual(manifest["snapshots"][0]["status"], "partial")
        self.assertEqual(
            manifest["snapshots"][0]["collection_failures"], 1)

    def test_all_live_entries_failed_still_publishes_with_failure(self):
        summary = run_publish(
            self.conn, WATCHLIST, self.out, live=True,
            now="2026-12-14T12:00:00+00:00",
            collector_factory=lambda conn: FakeCollector(conn))
        self.assertEqual(summary["status"], "failed")
        self.assertTrue(os.path.isfile(os.path.join(
            self.out, "snapshots", "2026-12-14", "change-feed.json")))
        self.assertIn("simulated collection failure", self.read_text(
            "snapshots", "2026-12-14", "change-feed.md"))

    def test_unsupported_agency_and_missing_sequences_no_network(self):
        # Both entries are rejected before any collector is built, so
        # the real SJRWMDCollector is never invoked and no network
        # request can occur.
        watchlist = [
            {"agency": "DEP", "permit_no": "123", "sequences": ["1"],
             "label": "unsupported agency"},
            {"agency": "SJRWMD", "permit_no": "15570", "sequences": [],
             "label": "missing sequences"},
        ]
        summary = run_publish(self.conn, watchlist, self.out, live=True,
                              now="2026-12-14T12:00:00+00:00")
        self.assertEqual(summary["status"], "failed")
        self.assertEqual(len(summary["failures"]), 2)
        errors = " ".join(f["error"] for f in summary["failures"])
        self.assertIn("unsupported agency", errors)
        self.assertIn("missing permit_no and/or sequences", errors)
        failed = self.conn.execute(
            "SELECT COUNT(*) FROM monitor_runs WHERE status='failed'"
        ).fetchone()[0]
        self.assertEqual(failed, 2)

    def test_live_empty_watchlist_is_flagged_not_silent(self):
        summary = run_publish(self.conn, [], self.out, live=True,
                              now="2026-12-14T12:00:00+00:00")
        self.assertEqual(summary["collection_status"],
                         "no_watchlist_entries")
        self.assertEqual(summary["status"], "partial")
        self.assertIn("empty", summary["collection_note"])


if __name__ == "__main__":
    unittest.main()
