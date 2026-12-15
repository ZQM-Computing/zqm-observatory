"""Audit regression tests: snapshot versioning / generated_at clamp
(defect 6) and honest non-empty permits GeoJSON layer (defect 2 part).

All offline, scratch in-memory DBs and temp output dirs only; the
seeded DB and existing snapshots under data/ are never touched.
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from permit_intel import db as dbmod
from permit_intel.geo import permits_geojson_layer
from permit_intel.observatory import export_geojson_layers
from permit_intel.publish import run_publish


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class AuditFixTestCase(unittest.TestCase):
    def setUp(self):
        self.conn = dbmod.connect(":memory:")
        dbmod.init_db(self.conn)
        self._tmp = tempfile.TemporaryDirectory()
        self.out = os.path.join(self._tmp.name, "observatory")

    def tearDown(self):
        self._tmp.cleanup()
        self.conn.close()

    def add_permit(self, permit_id="SJRWMD-15570-92", **kw):
        fields = {"id": permit_id, "agency": "SJRWMD",
                  "permit_no": "15570", "sequence": "92",
                  "status": "pending", "county": "Alachua"}
        fields.update(kw)
        dbmod.upsert_permit(self.conn, **fields)
        return permit_id

    def add_doc(self, permit_id, title, is_demo,
                retrieved_at="2026-12-14T09:00:00+00:00"):
        dbmod.add_document(
            self.conn, permit_id=permit_id, title=title,
            text=f"body of {title}", classification="other",
            is_demo=is_demo, retrieved_at=retrieved_at)
        return self.conn.execute(
            "SELECT id FROM documents WHERE permit_id=? AND title=? "
            "ORDER BY id DESC LIMIT 1", (permit_id, title)).fetchone()[0]

    def publish(self, now="2026-12-14T12:00:00+00:00", **kw):
        return run_publish(self.conn, [], self.out, now=now, **kw)

    def read_json(self, *parts):
        with open(os.path.join(self.out, *parts), encoding="utf-8") as fh:
            return json.load(fh)

    def read_bytes(self, *parts):
        with open(os.path.join(self.out, *parts), "rb") as fh:
            return fh.read()


class TestSameDayDoublePublish(AuditFixTestCase):
    def test_same_day_republish_preserves_both_snapshots_and_manifest(self):
        pid = self.add_permit(is_demo=1)
        self.add_doc(pid, "Demo index document", is_demo=1)

        first = self.publish()
        self.assertEqual(first["snapshot_id"], "2026-12-14")
        self.assertEqual(first["snapshot_revision"], 1)
        self.assertTrue(first["is_baseline"])
        self.assertFalse(first["generated_at_clamped"])
        self.assertGreaterEqual(parse_ts(first["generated_at"]),
                                parse_ts("2026-12-14T09:00:00+00:00"))
        first_snapshot = self.read_bytes(
            "snapshots", "2026-12-14", "snapshot.json")
        first_feed = self.read_bytes(
            "snapshots", "2026-12-14", "change-feed.json")
        marker = os.path.join(self.out, "snapshots", "2026-12-14",
                              "marker.txt")
        with open(marker, "w", encoding="utf-8") as fh:
            fh.write("prior snapshot must survive")

        # New live record arrives later the same day; republish offline.
        self.add_doc(pid, "Live index document", is_demo=0,
                     retrieved_at="2026-12-14T13:00:00+00:00")
        second = self.publish(now="2026-12-14T14:00:00+00:00")
        self.assertEqual(second["snapshot_id"], "2026-12-14-2")
        self.assertEqual(second["snapshot_revision"], 2)
        self.assertEqual(second["snapshot_date"], "2026-12-14")
        # Diff is against the true previous (same-day) snapshot.
        self.assertFalse(second["is_baseline"])
        self.assertEqual(second["previous_snapshot"], "2026-12-14")
        self.assertEqual(second["changes"]["new_documents"], 1)

        # Prior snapshot preserved byte-for-byte, marker intact.
        self.assertEqual(self.read_bytes(
            "snapshots", "2026-12-14", "snapshot.json"), first_snapshot)
        self.assertEqual(self.read_bytes(
            "snapshots", "2026-12-14", "change-feed.json"), first_feed)
        self.assertTrue(os.path.isfile(marker))
        self.assertTrue(os.path.isfile(os.path.join(
            self.out, "snapshots", "2026-12-14-2", "snapshot.json")))

        manifest = self.read_json("snapshots", "manifest.json")
        self.assertEqual(
            [s["snapshot_id"] for s in manifest["snapshots"]],
            ["2026-12-14", "2026-12-14-2"])
        self.assertEqual(
            [s["path"] for s in manifest["snapshots"]],
            ["snapshots/2026-12-14", "snapshots/2026-12-14-2"])
        self.assertEqual(manifest["latest_snapshot"], "2026-12-14-2")
        self.assertEqual(manifest["snapshots"][1]["previous_snapshot"],
                         "2026-12-14")

        # Root copy mirrors the latest publish; offline labeling honest
        # on every product of both snapshots.
        root = self.read_json("snapshot.json")
        self.assertEqual(root["snapshot_id"], "2026-12-14-2")
        for snap in ("2026-12-14", "2026-12-14-2"):
            feed = self.read_json("snapshots", snap, "change-feed.json")
            self.assertEqual(feed["collection_status"],
                             "skipped_offline")
            self.assertFalse(feed["live"])
            self.assertIn("offline", feed["collection_note"])
            layer = self.read_json(
                "snapshots", snap, "layers", "permits.geojson")
            self.assertEqual(layer["collection_status"],
                             "skipped_offline")
            self.assertFalse(layer["live"])
            catalog = self.read_json("snapshots", snap,
                                     "stac-catalog.json")
            self.assertEqual(catalog["observatory:collection_status"],
                             "skipped_offline")
            self.assertFalse(catalog["observatory:live"])

    def test_third_same_day_publish_gets_revision_3(self):
        pid = self.add_permit(is_demo=1)
        self.add_doc(pid, "Demo index document", is_demo=1)
        self.publish()
        self.publish(now="2026-12-14T13:00:00+00:00")
        third = self.publish(now="2026-12-14T15:00:00+00:00")
        self.assertEqual(third["snapshot_id"], "2026-12-14-3")
        self.assertEqual(third["previous_snapshot"], "2026-12-14-2")
        self.assertEqual(third["changes"]["new_documents"], 0)
        manifest = self.read_json("snapshots", "manifest.json")
        self.assertEqual(len(manifest["snapshots"]), 3)
        self.assertEqual(manifest["latest_snapshot"], "2026-12-14-3")


class TestLegacySnapshotHistory(AuditFixTestCase):
    def _plant_legacy_snapshot(self):
        snap = os.path.join(self.out, "snapshots", "2026-12-14")
        os.makedirs(snap)
        with open(os.path.join(snap, "snapshot.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"generated_at": "2026-12-14T12:00:00+00:00",
                       "documents": [], "rai_items": [],
                       "counts": {}, "retrieval_dates": []}, fh)
        return snap

    def test_legacy_date_only_entry_gets_revision_2_not_overwrite(self):
        pid = self.add_permit(is_demo=1)
        self.add_doc(pid, "Demo index document", is_demo=1)
        snap = self._plant_legacy_snapshot()
        with open(os.path.join(self.out, "snapshots", "manifest.json"),
                  "w", encoding="utf-8") as fh:
            json.dump({"snapshots": [{
                "date": "2026-12-14",
                "path": "snapshots/2026-12-14",
                "generated_at": "2026-12-14T12:00:00+00:00"}]}, fh)
        summary = self.publish(now="2026-12-14T16:00:00+00:00")
        self.assertEqual(summary["snapshot_id"], "2026-12-14-2")
        self.assertEqual(summary["previous_snapshot"], "2026-12-14")
        self.assertTrue(os.path.isfile(
            os.path.join(snap, "snapshot.json")))
        manifest = self.read_json("snapshots", "manifest.json")
        self.assertEqual(
            [s["snapshot_id"] for s in manifest["snapshots"]],
            ["2026-12-14", "2026-12-14-2"])

    def test_corrupt_manifest_rebuilt_from_snapshot_dirs(self):
        pid = self.add_permit(is_demo=1)
        self.add_doc(pid, "Demo index document", is_demo=1)
        self._plant_legacy_snapshot()
        with open(os.path.join(self.out, "snapshots", "manifest.json"),
                  "w", encoding="utf-8") as fh:
            fh.write("{not json")
        summary = self.publish(now="2026-12-15T12:00:00+00:00")
        self.assertEqual(summary["snapshot_id"], "2026-12-15")
        self.assertEqual(summary["previous_snapshot"], "2026-12-14")
        self.assertTrue(any("manifest.json was unreadable" in w
                            for w in summary["warnings"]))
        manifest = self.read_json("snapshots", "manifest.json")
        self.assertEqual(
            [s["snapshot_id"] for s in manifest["snapshots"]],
            ["2026-12-14", "2026-12-15"])
        self.assertTrue(manifest["snapshots"][0].get(
            "recovered_from_snapshot_dir"))


class TestGeneratedAtClamp(AuditFixTestCase):
    def test_generated_at_never_precedes_latest_retrieval(self):
        pid = self.add_permit(is_demo=0)
        self.add_doc(pid, "Fresher live document", is_demo=0,
                     retrieved_at="2026-12-20T08:30:00+00:00")
        summary = self.publish(now="2026-12-14T12:00:00+00:00")
        self.assertTrue(summary["generated_at_clamped"])
        self.assertGreaterEqual(
            parse_ts(summary["generated_at"]),
            parse_ts("2026-12-20T08:30:00+00:00"))
        self.assertEqual(summary["snapshot_date"], "2026-12-20")
        self.assertEqual(summary["snapshot_id"], "2026-12-20")
        self.assertIn("clamped", summary["generated_at_note"])
        self.assertTrue(any("clamped" in w
                            for w in summary["warnings"]))

        snap = os.path.join("snapshots", "2026-12-20")
        snapshot = self.read_json(snap, "snapshot.json")
        self.assertEqual(snapshot["generated_at"],
                         summary["generated_at"])
        self.assertTrue(snapshot["generated_at_clamped"])
        self.assertIn("clamped", snapshot["generated_at_note"])
        feed = self.read_json(snap, "change-feed.json")
        self.assertGreaterEqual(
            parse_ts(feed["generated_at"]),
            parse_ts(feed["retrieved_at_range"]["latest"]))
        layer = self.read_json(snap, "layers", "permits.geojson")
        self.assertTrue(layer["generated_at_clamped"])
        catalog = self.read_json(snap, "stac-catalog.json")
        self.assertGreaterEqual(parse_ts(catalog["generated_at"]),
                                parse_ts("2026-12-20T08:30:00+00:00"))
        manifest = self.read_json("snapshots", "manifest.json")
        entry = manifest["snapshots"][0]
        self.assertTrue(entry["generated_at_clamped"])
        self.assertGreaterEqual(parse_ts(entry["generated_at"]),
                                parse_ts("2026-12-20T08:30:00+00:00"))


class TestPermitsLayerNullGeometry(AuditFixTestCase):
    def setUp(self):
        super().setUp()
        # P1: no coords; permit flag says demo (stale) but documents
        # are mixed demo+live -- label must derive from the counts.
        self.p1 = self.add_permit(is_demo=1)
        demo_doc = self.add_doc(self.p1, "Demo RAI letter", is_demo=1,
                                retrieved_at="2026-12-10T09:00:00+00:00")
        live_doc = self.add_doc(self.p1, "Live RAI letter", is_demo=0,
                                retrieved_at="2026-12-10T10:00:00+00:00")
        self.add_doc(self.p1, "Live response", is_demo=0,
                     retrieved_at="2026-12-10T11:00:00+00:00")
        for item_no, doc_id, status in (
                ("1", demo_doc, "unresolved_gap"),
                ("2", live_doc, "open"),
                ("3", live_doc, "responded")):
            self.conn.execute(
                "INSERT INTO rai_items (permit_id, document_id, "
                "item_no, status, discipline) VALUES (?, ?, ?, ?, ?)",
                (self.p1, doc_id, item_no, status, "stormwater"))
        # P2: coords present; flag says live but only a demo document.
        self.p2 = self.add_permit(
            "SJRWMD-999-1", permit_no="999", sequence="1",
            status="issued", lat=29.0, lon=-81.0, is_demo=0)
        self.add_doc(self.p2, "Demo-only document", is_demo=1,
                     retrieved_at="2026-12-10T09:00:00+00:00")
        # P3: no coords, no documents; flag alone must not label it.
        self.p3 = self.add_permit(
            "SJRWMD-888-1", permit_no="888", sequence="1",
            status="pending", is_demo=1)
        self.conn.commit()

    def check_layer(self, layer):
        self.assertEqual(layer["type"], "FeatureCollection")
        features = {f["properties"]["id"]: f for f in layer["features"]}
        self.assertEqual(len(features), 3)
        self.assertEqual(layer["permits_total"], 3)
        self.assertEqual(layer["permits_with_coordinates"], 1)
        self.assertEqual(layer["permits_without_coordinates"], 2)
        self.assertIn("2 of 3", layer["note"])
        self.assertIn("null geometry", layer["note"])
        self.assertIn("no verified public", layer["note"])
        self.assertIn("have been invented", layer["note"])
        self.assertEqual(layer["permits_by_provenance_status"], {
            "demo_only": 1, "mixed_demo_and_live": 1,
            "no_documents": 1})

        p1 = features[self.p1]
        self.assertIsNone(p1["geometry"])  # valid GeoJSON, not dropped
        props = p1["properties"]
        self.assertEqual(props["agency"], "SJRWMD")
        self.assertEqual(props["permit_no"], "15570")
        self.assertEqual(props["sequence"], "92")
        self.assertEqual(props["status"], "pending")
        self.assertFalse(props["has_coordinates"])
        self.assertIn("no verified public", props["coordinate_note"])
        self.assertEqual(props["document_count"], 3)
        self.assertEqual(props["demo_document_count"], 1)
        self.assertEqual(props["live_document_count"], 2)
        self.assertEqual(props["rai_item_count"], 3)
        self.assertEqual(props["demo_rai_item_count"], 1)
        self.assertEqual(props["live_rai_item_count"], 2)
        self.assertEqual(props["unknown_provenance_rai_item_count"], 0)
        self.assertEqual(props["provenance_status"],
                         "mixed_demo_and_live")
        self.assertFalse(props["is_demo"])
        self.assertTrue(props["has_demo_documents"])
        self.assertTrue(props["has_live_documents"])
        self.assertTrue(props["permit_is_demo_flag"])  # stale, unused

        p2 = features[self.p2]
        self.assertEqual(p2["geometry"],
                         {"type": "Point", "coordinates": [-81.0, 29.0]})
        self.assertTrue(p2["properties"]["has_coordinates"])
        self.assertEqual(p2["properties"]["provenance_status"],
                         "demo_only")
        self.assertTrue(p2["properties"]["is_demo"])
        self.assertFalse(p2["properties"]["permit_is_demo_flag"])

        p3 = features[self.p3]
        self.assertIsNone(p3["geometry"])
        self.assertEqual(p3["properties"]["provenance_status"],
                         "no_documents")
        self.assertFalse(p3["properties"]["is_demo"])
        self.assertEqual(p3["properties"]["document_count"], 0)
        self.assertEqual(p3["properties"]["rai_item_count"], 0)

    def test_layer_from_geo_and_observatory(self):
        self.check_layer(permits_geojson_layer(self.conn))
        self.check_layer(export_geojson_layers(self.conn)["permits"])

    def test_published_layer_keeps_note_counts_and_offline_label(self):
        summary = self.publish()
        self.assertEqual(summary["counts"]["documents_demo"], 2)
        self.assertEqual(summary["counts"]["documents_live"], 2)
        self.assertEqual(summary["counts"]["permits_demo"], 1)
        self.assertEqual(summary["counts"]["permits_mixed_demo_live"], 1)
        self.assertEqual(summary["counts"]["permits_without_documents"],
                         1)
        layer = self.read_json("snapshots", "2026-12-14", "layers",
                               "permits.geojson")
        self.check_layer(layer)
        self.assertEqual(layer["collection_status"], "skipped_offline")
        self.assertFalse(layer["live"])
        self.assertIn("offline", layer["collection_note"])


if __name__ == "__main__":
    unittest.main()
