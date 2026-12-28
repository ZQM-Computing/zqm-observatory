import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from permit_intel.db import connect, init_db, permit_history
from permit_intel.history import connect_history, backfill_source
from permit_intel.inventory_events import (
    InventoryProjectionError, project_inventory_run,
    verify_inventory_deletion,
)


SOURCE = {
    "source_key": "test-erp-events",
    "district": "SJRWMD",
    "kind": "arcgis_layer",
    "layer_url": "https://example.test/arcgis/rest/services/ERP/MapServer/1",
    "description": "event projection test",
    "notes": "",
    "field_map": {
        "record_id": ["OBJECTID"],
        "permit_no": ["PERMIT_NO"],
        "sequence": ["SEQ_NO"],
        "title": ["TITLE"],
        "applicant": ["APPLICANT"],
        "status": ["STATUS"],
        "county": ["COUNTY"],
        "order_field": "OBJECTID",
    },
}


def feature(i, applicant="Applicant", status="ERP", geometry_shift=0):
    x = -81.0 + geometry_shift
    return {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [x, 29.0], [x, 29.1], [x + 0.1, 29.1],
                [x + 0.1, 29.0], [x, 29.0],
            ]],
        },
        "properties": {
            "OBJECTID": i,
            "PERMIT_NO": str(1000 + i),
            "SEQ_NO": "1",
            "TITLE": f"Project {i}",
            "APPLICANT": applicant,
            "STATUS": status,
            "COUNTY": "Volusia",
        },
    }


class FakeClient:
    def __init__(self, features, fail_after=None):
        self.features = list(features)
        self.fail_after = fail_after

    def count(self, layer_url, where="1=1"):
        return len(self.features) + (1 if self.fail_after is not None else 0)

    def page(self, layer_url, offset, page_size,
             order_field="OBJECTID", where="1=1"):
        if self.fail_after is not None and offset >= self.fail_after:
            raise RuntimeError("simulated page failure")
        return {
            "type": "FeatureCollection",
            "features": self.features[offset:offset + page_size],
        }


class InventoryEventProjectionTests(unittest.TestCase):
    def setUp(self):
        self.history = connect_history(":memory:")
        self.permits = connect(":memory:")
        init_db(self.permits)

    def tearDown(self):
        self.history.close()
        self.permits.close()

    def capture(self, features):
        return backfill_source(
            self.history, SOURCE, FakeClient(features), page_size=20,
            resume=False)

    def test_projects_agency_observations_and_inferred_changes(self):
        first = self.capture([feature(1), feature(2), feature(3)])
        first_projection = project_inventory_run(
            self.history, self.permits, SOURCE["source_key"], first["id"])
        self.assertEqual(first_projection["agency_observations"], 3)
        self.assertEqual(first_projection["inferred_changes"], 0)
        self.assertEqual(first_projection["permits_upserted"], 3)

        second = self.capture([
            feature(1),
            feature(2, applicant="Changed Applicant", status="Issued"),
            feature(4),
        ])
        projected = project_inventory_run(
            self.history, self.permits, SOURCE["source_key"], second["id"])
        self.assertEqual(projected["agency_observations"], 3)
        self.assertEqual(projected["inferred_changes"], 2)
        self.assertEqual(projected["records_deleted"], 0)

        status_events = permit_history(
            self.permits, "SJRWMD-1002-1")["status_events"]
        self.assertEqual(len(status_events), 2)
        self.assertIn("source observation event", status_events[-1]["note"])

        events = permit_history(
            self.permits, "SJRWMD-1002-1")["source_events"]
        self.assertEqual(
            {event["event_class"] for event in events},
            {"agency_observation", "inferred_change"},
        )
        inferred = [event for event in events
                    if event["event_class"] == "inferred_change"]
        self.assertEqual(inferred[0]["event_kind"], "status_changed")
        self.assertIn("normalized.status",
                      inferred[0]["changed_fields_json"])

        missing = self.permits.execute(
            "SELECT * FROM permit_source_events WHERE source_key=? "
            "AND source_record_id='3' AND event_kind="
            "'not_observed_in_complete_capture'",
            (SOURCE["source_key"],),
        ).fetchone()
        self.assertIsNotNone(missing)
        self.assertEqual(missing["verification_state"], "unverified")
        self.assertIsNone(self.permits.execute(
            "SELECT 1 FROM permit_source_events WHERE source_record_id='3' "
            "AND event_class='verified_deletion'").fetchone())

        before_events = self.permits.execute(
            "SELECT COUNT(*) FROM permit_source_events").fetchone()[0]
        before_status = self.permits.execute(
            "SELECT COUNT(*) FROM status_events").fetchone()[0]
        repeated = project_inventory_run(
            self.history, self.permits, SOURCE["source_key"], second["id"])
        self.assertEqual(repeated["agency_observations"], 3)
        self.assertEqual(self.permits.execute(
            "SELECT COUNT(*) FROM permit_source_events").fetchone()[0],
            before_events)
        self.assertEqual(self.permits.execute(
            "SELECT COUNT(*) FROM status_events").fetchone()[0],
            before_status)

    def test_geometry_only_change_is_inferred(self):
        self.capture([feature(1)])
        second = self.capture([feature(1, geometry_shift=0.01)])
        result = project_inventory_run(
            self.history, self.permits, SOURCE["source_key"], second["id"])
        self.assertEqual(result["inferred_changes"], 1)
        event = self.permits.execute(
            "SELECT * FROM permit_source_events WHERE event_class="
            "'inferred_change'").fetchone()
        self.assertEqual(event["event_kind"], "record_changed")
        self.assertIn("geometry", event["changed_fields_json"])

    def test_partial_capture_cannot_be_projected(self):
        partial = backfill_source(
            self.history, SOURCE, FakeClient([feature(1), feature(2)]),
            page_size=1, resume=False, max_pages=1)
        with self.assertRaises(InventoryProjectionError):
            project_inventory_run(
                self.history, self.permits, SOURCE["source_key"], partial["id"])
        self.assertEqual(self.permits.execute(
            "SELECT COUNT(*) FROM permits").fetchone()[0], 0)

    def test_projection_refuses_out_of_order_runs(self):
        first = self.capture([feature(1)])
        second = self.capture([feature(1, status="Issued")])
        project_inventory_run(
            self.history, self.permits, SOURCE["source_key"], second["id"])
        with self.assertRaises(InventoryProjectionError):
            project_inventory_run(
                self.history, self.permits, SOURCE["source_key"], first["id"])

    def test_verified_deletion_requires_human_evidence_and_no_reappearance(self):
        self.capture([feature(1), feature(2)])
        second = self.capture([feature(1)])
        project_inventory_run(
            self.history, self.permits, SOURCE["source_key"], second["id"])
        event_id = verify_inventory_deletion(
            self.permits, source_key=SOURCE["source_key"],
            source_record_id="2", verified_by="reviewer",
            evidence_ref="agency-closure-notice-2027-01",
            rationale="Agency closure notice explicitly confirms termination.")
        event = self.permits.execute(
            "SELECT * FROM permit_source_events WHERE id=?", (event_id,)
        ).fetchone()
        self.assertEqual(event["event_class"], "verified_deletion")
        self.assertEqual(event["verification_state"], "verified")
        self.assertEqual(self.permits.execute(
            "SELECT COUNT(*) FROM permits WHERE id='SJRWMD-1002-1'"
        ).fetchone()[0], 1)

        third = self.capture([feature(1), feature(2)])
        project_inventory_run(
            self.history, self.permits, SOURCE["source_key"], third["id"])
        with self.assertRaises(InventoryProjectionError):
            verify_inventory_deletion(
                self.permits, source_key=SOURCE["source_key"],
                source_record_id="2", verified_by="reviewer",
                evidence_ref="another-ref", rationale="should be rejected")

    def test_projection_rejects_conflicting_existing_event_payload(self):
        first = self.capture([feature(1)])
        project_inventory_run(
            self.history, self.permits, SOURCE["source_key"], first["id"])
        self.permits.execute(
            "UPDATE permit_source_events SET changed_fields_json='[\"tampered\"]' "
            "WHERE source_key=? AND source_run_id=? AND event_class='agency_observation'",
            (SOURCE["source_key"], first["id"]),
        )
        self.permits.commit()
        with self.assertRaisesRegex(
                InventoryProjectionError, "idempotency conflict"):
            project_inventory_run(
                self.history, self.permits, SOURCE["source_key"], first["id"])
