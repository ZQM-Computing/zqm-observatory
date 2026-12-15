"""WS-C Phase 2 tests: watchlist, sequence timeline, status signals,
graph enrichment from local fixtures, HTML fragment rendering.

Seeds the way test_core.py does (in-memory DB + seed_demo).
Run: PYTHONPATH=src python3 -m unittest discover -s tests -v
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from permit_intel import permit_analytics as pa
from permit_intel.db import add_document, connect, init_db, upsert_permit
from permit_intel.ingest import seed_demo

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class AnalyticsTestCase(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        init_db(self.conn)

    def tearDown(self):
        self.conn.close()


class TestWatchlist(AnalyticsTestCase):
    def _write(self, payload) -> Path:
        tmp = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8")
        if isinstance(payload, str):
            tmp.write(payload)
        else:
            json.dump(payload, tmp)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink, missing_ok=True)
        return Path(tmp.name)

    def test_default_watchlist_loads_named_sequences(self):
        entries = pa.load_watchlist()
        # All five WMDs are watchlisted (2026-12-13); SJRWMD entry
        # is first with its explicitly named sequences, SWFWMD is
        # present but disabled (robots/egress unverified).
        self.assertEqual({e["agency"] for e in entries},
                         {"SJRWMD", "SRWMD", "NWFWMD", "SFWMD",
                          "SWFWMD"})
        sjrwmd = entries[0]
        self.assertEqual(sjrwmd["agency"], "SJRWMD")
        self.assertEqual(sjrwmd["permit_no"], "15570")
        self.assertEqual(sjrwmd["sequences"], ["92", "97", "104"])
        self.assertTrue(sjrwmd["enabled"])
        swfwmd = [e for e in entries if e["agency"] == "SWFWMD"][0]
        self.assertFalse(swfwmd["enabled"])
        # The shipped file explains why sequences are named explicitly.
        raw = json.loads(
            (PROJECT_ROOT / "config" / "watchlist.json").read_text())
        self.assertIn("regProjSrch", raw["comment"])
        self.assertIn("named explicitly", raw["comment"])

    def test_explicit_path_and_int_coercion(self):
        path = self._write({"watchlist": [{
            "agency": "SJRWMD", "permit_no": 15570,
            "sequences": [92, "92", "97"], "label": "demo"}]})
        entries = pa.load_watchlist(path)
        self.assertEqual(entries[0]["permit_no"], "15570")
        self.assertEqual(entries[0]["sequences"], ["92", "97"])

    def test_missing_file_raises_value_error(self):
        with self.assertRaises(ValueError) as ctx:
            pa.load_watchlist("/nonexistent/watchlist.json")
        self.assertIn("not found", str(ctx.exception))

    def test_malformed_json_raises_value_error(self):
        with self.assertRaises(ValueError) as ctx:
            pa.load_watchlist(self._write("{not json"))
        self.assertIn("not valid JSON", str(ctx.exception))

    def test_malformed_entries_raise_value_error(self):
        bad_payloads = [
            [],                                            # not an object
            {"watchlist": "15570"},                        # not a list
            {"watchlist": ["15570"]},                      # entry not object
            {"watchlist": [{"permit_no": "1", "sequences": ["1"],
                            "label": "x"}]},               # no agency
            {"watchlist": [{"agency": "A", "sequences": ["1"],
                            "label": "x"}]},               # no permit_no
            {"watchlist": [{"agency": "A", "permit_no": "1",
                            "sequences": ["1"]}]},         # no label
            {"watchlist": [{"agency": "A", "permit_no": "1",
                            "sequences": "92", "label": "x"}]},  # not list
            {"watchlist": [{"agency": "A", "permit_no": "1",
                            "sequences": [], "label": "x"}]},    # empty
            {"watchlist": [{"agency": "A", "permit_no": "1",
                            "sequences": [""], "label": "x"}]},  # blank seq
            {"watchlist": [                                # duplicate
                {"agency": "A", "permit_no": "1", "sequences": ["1"],
                 "label": "x"},
                {"agency": "A", "permit_no": "1", "sequences": ["2"],
                 "label": "y"}]},
        ]
        for payload in bad_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    pa.load_watchlist(self._write(payload))


class TestSequenceTimeline(AnalyticsTestCase):
    def test_timeline_on_seeded_demo(self):
        seed_demo(self.conn)
        timeline = pa.sequence_timeline(self.conn, "15570")
        self.assertEqual([e["sequence"] for e in timeline],
                         ["92", "97", "104"])
        seq92 = timeline[0]
        self.assertEqual(seq92["permit_id"], "SJRWMD-15570-92")
        self.assertTrue(seq92["is_demo"])
        self.assertEqual(seq92["document_count"], 10)
        self.assertEqual(seq92["first_document_date"], "2024-11-11")
        self.assertEqual(seq92["last_document_date"], "2026-04-13")
        self.assertEqual(seq92["undated_document_count"], 3)
        self.assertEqual(seq92["documents_by_classification"], {
            "administrative": 4, "fee_receipt": 1, "other": 3,
            "rai_letter": 2})
        self.assertEqual(len(seq92["rai_letters"]), 2)
        self.assertEqual(len(seq92["fee_receipts"]), 1)
        self.assertEqual(seq92["responses"], [])
        self.assertFalse(seq92["permit_issued"]["present_in_indexed_corpus"])
        self.assertFalse(seq92["tsr"]["present_in_indexed_corpus"])
        # TSR absence is corpus absence, never proof of nonexistence.
        self.assertIn("indexed corpus", seq92["tsr"]["caveat"])
        self.assertIn("not proof", seq92["tsr"]["caveat"])
        self.assertIn("caveat", seq92)
        self.assertEqual(seq92["change_event_count"], 10)
        self.assertEqual(seq92["change_events_by_kind"],
                         {"new_document": 10})
        # Sequences with no excerpts: present, empty, caveated -- not
        # fabricated documents.
        for entry in timeline[1:]:
            self.assertEqual(entry["document_count"], 0)
            self.assertIsNone(entry["first_document_date"])
            self.assertFalse(entry["tsr"]["present_in_indexed_corpus"])

    def test_unknown_permit_no_is_empty_list(self):
        seed_demo(self.conn)
        self.assertEqual(pa.sequence_timeline(self.conn, "99999"), [])


class TestStatusSignals(AnalyticsTestCase):
    def _permit_with_docs(self, docs, status=None):
        pid = upsert_permit(
            self.conn, agency="SJRWMD", permit_no="4242", sequence="1",
            title="Synthetic (demo)", status=status, is_demo=1)
        ids = {}
        for key, classification, published in docs:
            ids[key] = add_document(
                self.conn, permit_id=pid, title=f"{key} (demo)",
                classification=classification,
                classification_confidence=0.95, published_at=published,
                text=key, is_demo=1)
        return pid, ids

    def test_seeded_demo_signals_stated_vs_inferred(self):
        seed_demo(self.conn)
        signals = pa.status_signals(self.conn, "SJRWMD-15570-92")
        for signal in signals:
            self.assertEqual(
                set(signal) >= {"signal", "kind", "confidence",
                                "evidence_document_ids", "rationale",
                                "as_of"}, True)
            self.assertIn(signal["kind"], ("stated", "inferred"))
            self.assertTrue(0.0 <= signal["confidence"] <= 1.0)
        stated = [s for s in signals if s["kind"] == "stated"]
        self.assertEqual(len(stated), 1)
        self.assertIn("issued - petition not final", stated[0]["signal"])
        self.assertIn("permits.status", stated[0]["source"])
        self.assertIn("demo", stated[0]["rationale"])
        awaiting = [s for s in signals
                    if s["signal"] == "awaiting substantive RAI response"]
        self.assertEqual(len(awaiting), 1)
        self.assertEqual(awaiting[0]["kind"], "inferred")
        self.assertTrue(awaiting[0]["evidence_document_ids"])
        tsr = [s for s in signals if "TSR" in s["signal"]]
        self.assertEqual(tsr[0]["kind"], "inferred")
        self.assertIn("not proof", tsr[0]["rationale"])

    def test_fee_receipt_is_not_a_response(self):
        pid, ids = self._permit_with_docs([
            ("rai", "rai_letter", "2026-01-01"),
            ("fee", "fee_receipt", "2026-02-01"),
        ])
        signals = pa.status_signals(self.conn, pid)
        by_signal = {s["signal"]: s for s in signals}
        # The fee receipt does not clear the awaiting inference...
        self.assertIn("awaiting substantive RAI response", by_signal)
        # ...and is explicitly called out as not a response.
        fee_signal = by_signal[
            "fee receipt after RAI letter is not a substantive response"]
        self.assertIn(ids["fee"], fee_signal["evidence_document_ids"])
        self.assertIn(ids["rai"], fee_signal["evidence_document_ids"])
        self.assertIn("never counts", fee_signal["rationale"])
        self.assertNotIn(
            "substantive response present after latest RAI letter "
            "in indexed corpus", by_signal)

    def test_substantive_response_after_rai(self):
        pid, ids = self._permit_with_docs([
            ("rai", "rai_letter", "2026-01-01"),
            ("fee", "fee_receipt", "2026-01-15"),
            ("resp", "substantive_response", "2026-02-01"),
        ])
        signals = {s["signal"]: s
                   for s in pa.status_signals(self.conn, pid)}
        self.assertNotIn("awaiting substantive RAI response", signals)
        present = signals[
            "substantive response present after latest RAI letter "
            "in indexed corpus"]
        self.assertEqual(present["kind"], "inferred")
        self.assertIn(ids["resp"], present["evidence_document_ids"])

    def test_no_status_invented_when_index_states_none(self):
        pid, _ = self._permit_with_docs([("doc", "other", "2026-01-01")])
        signals = pa.status_signals(self.conn, pid)
        self.assertTrue(all(s["kind"] == "inferred" for s in signals))
        self.assertFalse(any("status stated" in s["signal"]
                             for s in signals))

    def test_unknown_permit_raises(self):
        with self.assertRaises(ValueError):
            pa.status_signals(self.conn, "SJRWMD-00000-1")


class TestGraphEnrichment(AnalyticsTestCase):
    def test_enrichment_on_seeded_demo(self):
        seed_demo(self.conn)
        result = pa.enrich_graph_from_fixtures(
            self.conn, "SJRWMD-15570-92")
        self.assertTrue(result["is_demo"])
        self.assertGreater(result["added"], 0)
        self.assertEqual(result["skipped"], 0)
        by_role = {}
        for rel in result["relationships"]:
            by_role.setdefault(rel["role"], set()).add(rel["entity_name"])
        # Entities literally named in the fixture excerpts.
        self.assertIn("University of Florida", by_role["applicant"])
        self.assertIn("JBPro", by_role["agent"])
        self.assertIn("Kyle Willems", by_role["fee_payer"])
        # Environmental Consultant section is blank in the application
        # form excerpt: skipped and counted unnamed, never invented.
        self.assertNotIn("environmental_consultant", by_role)
        self.assertEqual(result["unnamed_roles"],
                         ["environmental_consultant"])
        self.assertEqual(result["unnamed"], 1)
        # Uncertain flags: weak/inferred patterns flagged, explicit
        # labelled fields not; persisted flags agree with confidence.
        self.assertTrue(any(r["uncertain"]
                            for r in result["relationships"]))
        rows = self.conn.execute(
            "SELECT confidence, uncertain FROM relationships").fetchall()
        self.assertEqual(len(rows), result["added"])
        for confidence, uncertain in rows:
            self.assertEqual(uncertain, 1 if confidence < 0.7 else 0)
        for rel in result["relationships"]:
            self.assertEqual(rel["uncertain"], rel["confidence"] < 0.7)
            self.assertIn("demo data", rel["note"])

    def test_enrichment_idempotent(self):
        seed_demo(self.conn)
        first = pa.enrich_graph_from_fixtures(self.conn, "SJRWMD-15570-92")
        count_after_first = self.conn.execute(
            "SELECT COUNT(*) FROM relationships").fetchone()[0]
        second = pa.enrich_graph_from_fixtures(self.conn, "SJRWMD-15570-92")
        self.assertEqual(second["added"], 0)
        self.assertEqual(second["skipped"], first["added"])
        self.assertEqual(
            self.conn.execute(
                "SELECT COUNT(*) FROM relationships").fetchone()[0],
            count_after_first)

    def test_enrichment_no_documents_all_roles_unnamed(self):
        seed_demo(self.conn)
        result = pa.enrich_graph_from_fixtures(
            self.conn, "SJRWMD-15570-97")
        self.assertEqual(result["added"], 0)
        self.assertEqual(result["unnamed"], 5)
        self.assertEqual(
            set(result["unnamed_roles"]),
            {"applicant", "engineer", "agent", "fee_payer",
             "environmental_consultant"})

    def test_enrichment_synthetic_weak_pattern_uncertain(self):
        pid = upsert_permit(
            self.conn, agency="SJRWMD", permit_no="4242", sequence="1",
            title="Synthetic (demo)", is_demo=1)
        add_document(
            self.conn, permit_id=pid, title="Cover memo (demo)",
            classification="other", published_at="2026-01-01",
            text=("Applicant: Demo Holdings LLC\n"
                  "Environmental Consultant: Wetland Works Group\n"
                  "This package was prepared by Mystery Preparers LLC.\n"),
            is_demo=1)
        result = pa.enrich_graph_from_fixtures(self.conn, pid)
        by_name = {r["entity_name"]: r for r in result["relationships"]}
        self.assertFalse(by_name["Demo Holdings LLC"]["uncertain"])
        self.assertEqual(
            by_name["Wetland Works Group"]["role"],
            "environmental_consultant")
        self.assertTrue(by_name["Mystery Preparers LLC"]["uncertain"])
        self.assertLess(by_name["Mystery Preparers LLC"]["confidence"], 0.7)
        self.assertIn("fee_payer", result["unnamed_roles"])

    def test_enrichment_unknown_permit_raises(self):
        with self.assertRaises(ValueError):
            pa.enrich_graph_from_fixtures(self.conn, "SJRWMD-00000-1")


class TestRenderSequenceTimeline(AnalyticsTestCase):
    def test_render_seeded_demo_escaped_with_caveat(self):
        seed_demo(self.conn)
        fragment = pa.render_sequence_timeline(self.conn, "15570")
        self.assertIn("Sequence timeline: permit 15570", fragment)
        self.assertIn("SJRWMD-15570-92", fragment)
        self.assertIn("demo data", fragment)
        self.assertIn("not present in indexed corpus", fragment)
        self.assertIn("not proof", fragment)
        self.assertIn("never a response", fragment)
        self.assertIn('style="', fragment)  # inline styles

    def test_render_escapes_html(self):
        upsert_permit(
            self.conn, agency="SJRWMD", permit_no="4242", sequence="1",
            title="Demo <script>alert(1)</script> Project",
            status="pending <b>now</b>", is_demo=1)
        fragment = pa.render_sequence_timeline(self.conn, "4242")
        self.assertNotIn("<script>alert(1)</script>", fragment)
        self.assertIn("&lt;script&gt;", fragment)
        self.assertNotIn("<b>now</b>", fragment)

    def test_render_unknown_permit_no(self):
        fragment = pa.render_sequence_timeline(self.conn, "99999")
        self.assertIn("No sequences", fragment)
        self.assertIn("indexed corpus", fragment)


if __name__ == "__main__":
    unittest.main()
