"""WS3 tests: graph, evidence, reports, geo, opportunities.

Tables are created directly via sqlite3 DDL transcribed from CONTRACT.md
(WS1's db.py is built in parallel and is not imported here).
Run: PYTHONPATH=src python3 -m unittest tests.test_graph_reports -v
  or python3 -m unittest discover -s tests -v   (from project root)
"""

import json
import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from permit_intel import evidence, geo, graph, opportunities, reports  # noqa: E402

DDL = """
CREATE TABLE permits (
    id TEXT PRIMARY KEY, agency TEXT, permit_no TEXT, sequence TEXT,
    title TEXT, applicant_name TEXT, status TEXT, county TEXT,
    lat REAL, lon REAL, source_url TEXT, first_seen TEXT, last_seen TEXT,
    is_demo INT
);
CREATE TABLE status_events (
    id INTEGER PRIMARY KEY, permit_id TEXT REFERENCES permits(id),
    old_status TEXT, new_status TEXT, observed_at TEXT,
    source_document_id INTEGER, note TEXT
);
CREATE TABLE documents (
    id INTEGER PRIMARY KEY, permit_id TEXT REFERENCES permits(id),
    title TEXT, doc_type TEXT, source_url TEXT, local_path TEXT,
    sha256 TEXT, retrieved_at TEXT, published_at TEXT, text TEXT,
    classification TEXT, classification_confidence REAL, is_demo INT
);
CREATE TABLE change_events (
    id INTEGER PRIMARY KEY, permit_id TEXT REFERENCES permits(id),
    document_id INTEGER, kind TEXT, detail TEXT, detected_at TEXT,
    old_sha256 TEXT, new_sha256 TEXT
);
CREATE TABLE rai_items (
    id INTEGER PRIMARY KEY, permit_id TEXT REFERENCES permits(id),
    document_id INTEGER, item_no TEXT, text TEXT, discipline TEXT,
    deliverable TEXT, deadline TEXT, status TEXT, confidence REAL
);
CREATE TABLE reconciliations (
    id INTEGER PRIMARY KEY, rai_item_id INTEGER REFERENCES rai_items(id),
    document_id INTEGER, verdict TEXT, rationale TEXT, confidence REAL,
    verified_by TEXT, verified_at TEXT
);
CREATE TABLE entities (
    id INTEGER PRIMARY KEY, name TEXT, kind TEXT,
    normalized_name TEXT UNIQUE
);
CREATE TABLE relationships (
    id INTEGER PRIMARY KEY, permit_id TEXT REFERENCES permits(id),
    entity_id INTEGER REFERENCES entities(id), role TEXT,
    confidence REAL, uncertain INT, evidence_document_id INTEGER, note TEXT
);
CREATE TABLE evidence_claims (
    id INTEGER PRIMARY KEY, permit_id TEXT REFERENCES permits(id),
    claim TEXT, source_document_id INTEGER, retrieved_at TEXT,
    confidence REAL, status TEXT, correction_note TEXT,
    verified_by TEXT, verified_at TEXT
);
CREATE TABLE monitor_runs (
    id INTEGER PRIMARY KEY, source TEXT, started_at TEXT, finished_at TEXT,
    status TEXT, error TEXT, docs_seen INT, docs_new INT, docs_changed INT
);
CREATE TABLE geo_features (
    id INTEGER PRIMARY KEY, permit_id TEXT REFERENCES permits(id),
    layer TEXT, name TEXT, attributes_json TEXT, geometry_json TEXT,
    source TEXT
);
CREATE TABLE opportunities (
    id INTEGER PRIMARY KEY, title TEXT, source TEXT, source_url TEXT,
    posted_at TEXT, due_at TEXT, description TEXT,
    related_permit_id TEXT, score REAL, score_rationale TEXT, is_demo INT
);
"""

PERMIT_ID = "DEMO-15570-92"
RAI_TEXT = """Request for Additional Information
Applicant: Surge Demo Holdings LLC
Engineer of Record: Acme Engineering, Inc.
Environmental Consultant: Wetland Works Consulting Group
Authorized Agent: Jane Doe
Fee paid by: Surge Demo Holdings LLC
This response package was prepared by Mystery Preparers LLC.
Submitted on behalf of Hidden Beneficiary LLC.
Questions: contact John Smith, P.E.
"""


def make_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(DDL)
    conn.execute(
        "INSERT INTO permits (id, agency, permit_no, sequence, title, "
        "applicant_name, status, county, lat, lon, source_url, first_seen, "
        "last_seen, is_demo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            PERMIT_ID, "SJRWMD (demo)", "15570", "92",
            "Demo <script>alert(1)</script> Project",
            "Surge Demo Holdings LLC", "under_review", "Alachua",
            29.6516, -82.3248, "https://example.invalid/demo",
            "2026-12-01T00:00:00+00:00", "2026-12-13T00:00:00+00:00", 1,
        ),
    )
    conn.execute(
        "INSERT INTO status_events (permit_id, old_status, new_status, "
        "observed_at, source_document_id, note) VALUES (?, ?, ?, ?, ?, ?)",
        (PERMIT_ID, None, "received", "2026-12-01T00:00:00+00:00", None,
         "demo seed"),
    )
    conn.execute(
        "INSERT INTO status_events (permit_id, old_status, new_status, "
        "observed_at, source_document_id, note) VALUES (?, ?, ?, ?, ?, ?)",
        (PERMIT_ID, "received", "under_review", "2026-12-05T00:00:00+00:00",
         1, "RAI issued (demo)"),
    )
    conn.execute(
        "INSERT INTO documents (id, permit_id, title, doc_type, source_url, "
        "retrieved_at, published_at, text, classification, "
        "classification_confidence, is_demo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, "
        "?, ?, ?)",
        (1, PERMIT_ID, "RAI Letter #1 (demo)", "letter",
         "https://example.invalid/rai1", "2026-12-05T00:00:00+00:00",
         "2026-12-05", RAI_TEXT, "rai_letter", 0.95, 1),
    )
    conn.execute(
        "INSERT INTO documents (id, permit_id, title, doc_type, source_url, "
        "retrieved_at, published_at, text, classification, "
        "classification_confidence, is_demo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, "
        "?, ?, ?)",
        (2, PERMIT_ID, "Response Package (demo)", "response",
         "https://example.invalid/resp", "2026-12-10T00:00:00+00:00",
         "2026-12-10", "Response text.", "partial_response", 0.8, 1),
    )
    conn.execute(
        "INSERT INTO rai_items (id, permit_id, document_id, item_no, text, "
        "discipline, deliverable, deadline, status, confidence) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (1, PERMIT_ID, 1, "1", "Provide wetland delineation survey.",
         "environmental", "delineation report", "2027-01-15",
         "partially_responded", 0.9),
    )
    conn.execute(
        "INSERT INTO reconciliations (rai_item_id, document_id, verdict, "
        "rationale, confidence, verified_by, verified_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (1, 2, "partially_addresses",
         "Response covers the north wetland only.", 0.75, "reviewer",
         "2026-12-11T00:00:00+00:00"),
    )
    conn.execute(
        "INSERT INTO monitor_runs (source, started_at, finished_at, status, "
        "error, docs_seen, docs_new, docs_changed) VALUES (?, ?, ?, ?, ?, "
        "?, ?, ?)",
        ("demo-source", "2026-12-13T00:00:00+00:00",
         "2026-12-13T00:01:00+00:00", "failed", "demo failure: timeout",
         0, 0, 0),
    )
    conn.execute(
        "INSERT INTO monitor_runs (source, started_at, finished_at, status, "
        "error, docs_seen, docs_new, docs_changed) VALUES (?, ?, ?, ?, ?, "
        "?, ?, ?)",
        ("demo-source", "2026-12-12T00:00:00+00:00",
         "2026-12-12T00:01:00+00:00", "ok", None, 10, 2, 1),
    )
    conn.commit()
    return conn


class GraphTests(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()

    def tearDown(self):
        self.conn.close()

    def test_uncertain_flag_enforced_below_threshold(self):
        rel_id = graph.add_relationship(
            self.conn, PERMIT_ID, "Weak Guess LLC", "firm", "agent", 0.69,
            evidence_document_id=1,
        )
        row = self.conn.execute(
            "SELECT uncertain FROM relationships WHERE id = ?", (rel_id,)
        ).fetchone()
        self.assertEqual(row[0], 1)

    def test_confident_relationship_not_uncertain(self):
        for confidence, expected in ((0.7, 0), (0.95, 0), (0.0, 1)):
            rel_id = graph.add_relationship(
                self.conn, PERMIT_ID, f"Party {confidence} LLC", "firm",
                "applicant", confidence, evidence_document_id=1,
            )
            row = self.conn.execute(
                "SELECT uncertain FROM relationships WHERE id = ?", (rel_id,)
            ).fetchone()
            self.assertEqual(row[0], expected, confidence)

    def test_invalid_role_kind_confidence_rejected(self):
        with self.assertRaises(ValueError):
            graph.add_relationship(
                self.conn, PERMIT_ID, "X LLC", "firm", "owner", 0.9)
        with self.assertRaises(ValueError):
            graph.upsert_entity(self.conn, "X LLC", "robot")
        with self.assertRaises(ValueError):
            graph.add_relationship(
                self.conn, PERMIT_ID, "X LLC", "firm", "agent", 1.5)

    def test_entity_upsert_dedupes_by_normalized_name(self):
        first = graph.upsert_entity(self.conn, "Acme Engineering, Inc.", "firm")
        second = graph.upsert_entity(self.conn, "ACME  ENGINEERING INC", "firm")
        self.assertEqual(first, second)

    def test_extract_relationships_strong_and_weak(self):
        extracted = graph.extract_relationships(self.conn, PERMIT_ID)
        by_role_name = {(e["role"], e["entity_name"]): e for e in extracted}
        # Explicit labelled fields: confident, not uncertain.
        applicant = by_role_name[("applicant", "Surge Demo Holdings LLC")]
        self.assertFalse(applicant["uncertain"])
        self.assertGreaterEqual(applicant["confidence"], 0.7)
        self.assertIn(("engineer", "Acme Engineering, Inc."), by_role_name)
        self.assertIn(
            ("environmental_consultant", "Wetland Works Consulting Group"),
            by_role_name,
        )
        self.assertIn(("agent", "Jane Doe"), by_role_name)
        self.assertIn(("fee_payer", "Surge Demo Holdings LLC"), by_role_name)
        # Weak prose patterns: present but flagged uncertain, never asserted.
        weak = [e for e in extracted if e["uncertain"]]
        self.assertTrue(weak)
        self.assertTrue(all(e["confidence"] < 0.7 for e in weak))
        weak_names = {e["entity_name"] for e in weak}
        self.assertIn("Mystery Preparers LLC", weak_names)
        # Uncertain flags persisted in the DB.
        rows = self.conn.execute(
            "SELECT confidence, uncertain FROM relationships"
        ).fetchall()
        for confidence, uncertain in rows:
            self.assertEqual(uncertain, 1 if confidence < 0.7 else 0)

    def test_extract_is_idempotent(self):
        first = graph.extract_relationships(self.conn, PERMIT_ID)
        second = graph.extract_relationships(self.conn, PERMIT_ID)
        self.assertEqual(len(first), len(second))
        count = self.conn.execute(
            "SELECT COUNT(*) FROM relationships").fetchone()[0]
        self.assertEqual(count, len(first))

    def test_project_graph_json_ready_with_uncertain_flags(self):
        graph.extract_relationships(self.conn, PERMIT_ID)
        projected = graph.project_graph(self.conn, PERMIT_ID)
        json.dumps(projected)  # must be JSON-serializable
        self.assertEqual(projected["permit_id"], PERMIT_ID)
        self.assertEqual(projected["nodes"][0]["type"], "permit")
        self.assertTrue(projected["edges"])
        self.assertTrue(any(e["uncertain"] for e in projected["edges"]))
        self.assertTrue(any(not e["uncertain"] for e in projected["edges"]))
        for edge in projected["edges"]:
            self.assertIn("evidence_document_id", edge)
            self.assertTrue(edge["source"].startswith("permit:"))
            self.assertTrue(edge["target"].startswith("entity:"))


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()

    def tearDown(self):
        self.conn.close()

    def test_claim_lifecycle_and_correction_history(self):
        claim_id = evidence.add_claim(
            self.conn, PERMIT_ID, "Wetland impact is 0.5 acres.",
            source_document_id=1, confidence=0.6,
        )
        claim = evidence.get_claim(self.conn, claim_id)
        self.assertEqual(claim["status"], "extracted")
        self.assertTrue(claim["retrieved_at"])

        verified = evidence.verify_claim(self.conn, claim_id, by="reviewer")
        self.assertEqual(verified["status"], "verified")
        self.assertEqual(verified["verified_by"], "reviewer")
        self.assertTrue(verified["verified_at"])

        corrected = evidence.correct_claim(
            self.conn, claim_id, "Wetland impact is 0.8 acres.",
            correction_note="re-read delineation table", by="reviewer",
            confidence=0.85,
        )
        self.assertEqual(corrected["status"], "corrected")
        self.assertEqual(corrected["claim"], "Wetland impact is 0.8 acres.")
        self.assertEqual(corrected["confidence"], 0.85)
        # Prior text preserved in history, never silently overwritten.
        self.assertIn("0.5 acres", corrected["correction_note"])
        self.assertIn("re-read delineation table", corrected["correction_note"])

        retired = evidence.retire_claim(
            self.conn, claim_id, reason="superseded by new survey",
            by="reviewer",
        )
        self.assertEqual(retired["status"], "retired")
        # Retired claims stay visible by default, never deleted.
        claims = evidence.claims_for_permit(self.conn, PERMIT_ID)
        self.assertEqual([c["id"] for c in claims], [claim_id])
        self.assertEqual(claims[0]["status"], "retired")
        self.assertIn("superseded by new survey",
                      claims[0]["correction_note"])
        self.assertEqual(
            evidence.claims_for_permit(self.conn, PERMIT_ID,
                                       include_retired=False),
            [],
        )

    def test_retired_claim_cannot_be_verified_or_corrected(self):
        claim_id = evidence.add_claim(
            self.conn, PERMIT_ID, "Old claim.", confidence=0.5)
        evidence.retire_claim(self.conn, claim_id, reason="wrong")
        with self.assertRaises(ValueError):
            evidence.verify_claim(self.conn, claim_id, by="reviewer")
        with self.assertRaises(ValueError):
            evidence.correct_claim(self.conn, claim_id, "New text.")
        # Retiring again is idempotent and keeps the original note.
        again = evidence.retire_claim(self.conn, claim_id, reason="again")
        self.assertEqual(again["status"], "retired")
        self.assertNotIn("again", again["correction_note"])

    def test_claim_validation(self):
        with self.assertRaises(ValueError):
            evidence.add_claim(self.conn, PERMIT_ID, "  ")
        with self.assertRaises(ValueError):
            evidence.add_claim(self.conn, PERMIT_ID, "X", confidence=2)
        with self.assertRaises(ValueError):
            evidence.add_claim(self.conn, PERMIT_ID, "X", status="verified")
        with self.assertRaises(ValueError):
            evidence.verify_claim(self.conn, 9999, by="reviewer")


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()
        graph.extract_relationships(self.conn, PERMIT_ID)
        claim_id = evidence.add_claim(
            self.conn, PERMIT_ID, "Wetland impact is 0.8 acres.",
            source_document_id=1, confidence=0.85,
        )
        evidence.verify_claim(self.conn, claim_id, by="reviewer")
        retired_id = evidence.add_claim(
            self.conn, PERMIT_ID, "Outdated acreage figure.",
            source_document_id=1, confidence=0.4,
        )
        evidence.retire_claim(self.conn, retired_id, reason="superseded")
        geo.seed_demo_geo(self.conn, PERMIT_ID)

    def tearDown(self):
        self.conn.close()

    def _assert_common_content(self, text):
        # Demo banner.
        self.assertIn("DEMO DATA", text)
        # RAI item cites source document id + title, with verdict.
        self.assertIn("RAI Letter #1 (demo)", text)
        self.assertIn("partially_addresses", text)
        self.assertIn("Response Package (demo)", text)
        # Uncertain graph flags explicit.
        self.assertIn("UNCERTAIN", text)
        # Claims with status, retired visible.
        self.assertIn("RETIRED", text)
        self.assertIn("Outdated acreage figure.", text)
        # Monitor failures visible.
        self.assertIn("failed", text)
        self.assertIn("demo failure: timeout", text)
        # Status history + classifications.
        self.assertIn("under_review", text)
        self.assertIn("rai_letter", text)

    def test_markdown_report(self):
        text = reports.export_report(self.conn, PERMIT_ID, fmt="md")
        self._assert_common_content(text)
        self.assertIn("Source document:** #1", text)

    def test_html_report_escapes(self):
        text = reports.export_report(self.conn, PERMIT_ID, fmt="html")
        self._assert_common_content(text)
        self.assertTrue(text.startswith("<!DOCTYPE html>"))
        # Permit title contains a script tag; it must be escaped, not live.
        self.assertNotIn("<script>alert(1)</script>", text)
        self.assertIn("&lt;script&gt;", text)

    def test_json_report(self):
        text = reports.export_report(self.conn, PERMIT_ID, fmt="json")
        data = json.loads(text)
        self.assertTrue(data["is_demo"])
        self.assertIn("DEMO DATA", data["demo_banner"])
        item = data["rai_items"][0]
        self.assertEqual(item["source_document"]["id"], 1)
        self.assertEqual(item["source_document"]["title"],
                         "RAI Letter #1 (demo)")
        self.assertEqual(item["reconciliations"][0]["verdict"],
                         "partially_addresses")
        self.assertEqual(
            item["reconciliations"][0]["response_document"]["id"], 2)
        self.assertTrue(any(e["uncertain"] for e in data["graph"]["edges"]))
        statuses = {c["status"] for c in data["claims"]}
        self.assertIn("retired", statuses)
        self.assertIn("verified", statuses)
        self.assertEqual(data["monitor_health"]["summary"]["failed"], 1)
        self.assertTrue(data["geo"]["is_demo_data"])

    def test_report_rejects_bad_format_and_missing_permit(self):
        with self.assertRaises(ValueError):
            reports.export_report(self.conn, PERMIT_ID, fmt="pdf")
        with self.assertRaises(ValueError):
            reports.export_report(self.conn, "NOPE-1", fmt="md")

    def test_non_demo_permit_has_no_demo_banner(self):
        # Audit fix: flipping permits.is_demo alone must NOT remove the
        # banner while demo documents remain (provenance is derived).
        self.conn.execute(
            "UPDATE permits SET is_demo = 0 WHERE id = ?", (PERMIT_ID,))
        self.conn.commit()
        text = reports.export_report(self.conn, PERMIT_ID, fmt="md")
        self.assertIn("DEMO DATA -- this permit record", text)
        # A genuinely live record (documents live too) has no banner.
        self.conn.execute(
            "UPDATE documents SET is_demo = 0 WHERE permit_id = ?",
            (PERMIT_ID,))
        self.conn.commit()
        text = reports.export_report(self.conn, PERMIT_ID, fmt="md")
        self.assertNotIn("DEMO DATA -- this permit record", text)
        self.assertIn("live-monitored data", text)


class GeoTests(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()

    def tearDown(self):
        self.conn.close()

    def test_seed_and_overlay_summary(self):
        ids = geo.seed_demo_geo(self.conn, PERMIT_ID)
        self.assertEqual(len(ids), 5)
        summary = geo.overlay_summary(self.conn, PERMIT_ID)
        self.assertTrue(summary["is_demo_data"])
        self.assertIn("DEMO DATA", summary["demo_note"])
        for layer in ("parcel", "wetland", "flood_zone", "watershed"):
            self.assertIn(layer, summary["layers_present"])
            feature = summary["features_by_layer"][layer][0]
            self.assertIn("demo", feature["source"])
            geometry = feature["geometry"]
            self.assertEqual(geometry["type"], "Polygon")
            ring = geometry["coordinates"][0]
            self.assertEqual(ring[0], ring[-1])  # closed ring
            # Plausible Alachua County coordinates.
            for lon, lat in ring:
                self.assertTrue(29.0 < lat < 30.0)
                self.assertTrue(-83.0 < lon < -82.0)
        flags = {f["flag"]: f for f in summary["risk_flags"]}
        self.assertEqual(flags["wetland_overlap"]["severity"], "high")
        self.assertEqual(flags["flood_zone_sfha"]["severity"], "high")
        self.assertIn("watershed_context", flags)

    def test_seed_geo_idempotent(self):
        geo.seed_demo_geo(self.conn, PERMIT_ID)
        geo.seed_demo_geo(self.conn, PERMIT_ID)
        count = self.conn.execute(
            "SELECT COUNT(*) FROM geo_features WHERE permit_id = ?",
            (PERMIT_ID,),
        ).fetchone()[0]
        self.assertEqual(count, 5)

    def test_empty_overlay_is_unknown_not_no_risk(self):
        summary = geo.overlay_summary(self.conn, PERMIT_ID)
        self.assertEqual(summary["feature_count"], 0)
        self.assertFalse(summary["is_demo_data"])
        self.assertEqual(summary["risk_flags"][0]["flag"], "no_geo_data")
        self.assertEqual(summary["risk_flags"][0]["severity"], "unknown")

    def test_real_geo_interface_not_live(self):
        with self.assertRaises(NotImplementedError):
            geo.fetch_real_geo_features(PERMIT_ID, 29.65, -82.32)


class OpportunityTests(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()

    def tearDown(self):
        self.conn.close()

    def test_seed_list_and_demo_labels(self):
        ids = opportunities.seed_demo_opportunities(self.conn)
        self.assertEqual(len(ids), 4)
        listed = opportunities.list_opportunities(self.conn)
        self.assertEqual(len(listed), 4)
        for opp in listed:
            self.assertTrue(opp["is_demo"])
            self.assertIn("DEMO", opp["title"])
            self.assertIn("demo", opp["source"])
            self.assertIsNotNone(opp["score"])
            self.assertTrue(opp["score_rationale"])
        # Sorted by score descending; relevant demo beats office supplies.
        scores = [o["score"] for o in listed]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertIn("Environmental permitting", listed[0]["title"])
        self.assertIn("Office supplies", listed[-1]["title"])
        self.assertEqual(
            opportunities.list_opportunities(self.conn, include_demo=False),
            [],
        )

    def test_seed_opportunities_idempotent(self):
        opportunities.seed_demo_opportunities(self.conn)
        opportunities.seed_demo_opportunities(self.conn)
        self.assertEqual(len(opportunities.list_opportunities(self.conn)), 4)

    def test_scoring_relevant_beats_irrelevant_with_rationale(self):
        relevant, rationale = opportunities.score_opportunity({
            "title": "Environmental resource permit RAI support",
            "description": (
                "Wetland, stormwater, floodplain and GIS support for "
                "permit applications and RAI responses, including "
                "mitigation monitoring and geospatial data management "
                "for a Florida agency program over multiple years."
            ),
            "due_at": "2099-01-01",  # distant but not past due
            "related_permit_id": PERMIT_ID,
        })
        irrelevant, _ = opportunities.score_opportunity({
            "title": "Office supplies",
            "description": "Paper and pens.",
            "due_at": "2020-01-01",  # past due
        })
        self.assertGreater(relevant, irrelevant)
        self.assertTrue(0 <= irrelevant <= 100)
        self.assertTrue(0 <= relevant <= 100)
        self.assertIn("keywords", rationale)
        self.assertIn("related permit", rationale)

    def test_past_due_and_demo_rationale(self):
        score, rationale = opportunities.score_opportunity(
            title="[DEMO] GIS permit work",
            description="GIS permit monitoring.",
            due_at="2020-01-01",
            is_demo=1,
        )
        self.assertIn("past due", rationale)
        self.assertIn("DEMO", rationale)

    def test_rescore_and_procurement_stub(self):
        ids = opportunities.seed_demo_opportunities(self.conn)
        rescored = opportunities.rescore_opportunity(self.conn, ids[0])
        self.assertIsNotNone(rescored["score"])
        self.assertTrue(rescored["score_rationale"])
        with self.assertRaises(NotImplementedError):
            opportunities.fetch_procurement_opportunities("demo-source")


if __name__ == "__main__":
    unittest.main()
