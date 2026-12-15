"""Live SJRWMD prmtDocs parser tests (recorded real responses).

Fixtures in data/fixtures_live/ were recorded 2026-12-13 from
GET https://permitting.sjrwmd.com/restapi/api/custom/search/
prmtDocs/0/15570/{seq}/0/0 (fields trimmed; public-record metadata).
Ground truth: seq 92/97/104 = 80/23/97 document rows, matching the
Dec 2026 corpus index; RAI letter regDocId 8629801 dated 2025-09-17;
fee receipt regDocId 8817752; no Technical Staff Report row for any
of the three sequences in the recorded index.
"""
import json
import unittest
from pathlib import Path

from permit_intel.classify import classify_document
from permit_intel.collector import (CollectorError, SJRWMDCollector,
                                   parse_prmtdocs_index)
from permit_intel.db import connect, init_db

LIVE_DIR = (Path(__file__).resolve().parents[1]
            / "data" / "fixtures_live")
ROBOTS = (LIVE_DIR / "robots_permits.txt").read_bytes()


def recorded_rows(seq):
    payload = json.loads(
        (LIVE_DIR / f"prmtdocs_15570_{seq}.json").read_text())
    return payload["rows"]


class TestParseRecordedIndex(unittest.TestCase):
    def parse(self, seq):
        return parse_prmtdocs_index(
            recorded_rows(seq), "15570", seq,
            f"https://permitting.sjrwmd.com/restapi/api/custom/search/"
            f"prmtDocs/0/15570/{seq}/0/0",
            "2026-12-13T23:30:00+00:00")

    def test_counts_match_corpus_ground_truth(self):
        for seq, expected in ((92, 80), (97, 23), (104, 97)):
            record = self.parse(seq)
            self.assertEqual(len(record["documents"]), expected)
            self.assertEqual(record["permit"]["id"],
                             f"SJRWMD-15570-{seq}")
            self.assertEqual(record["is_demo"], 0)

    def test_rai_letter_and_fee_receipt_seq92(self):
        docs = {d["source_document_id"]: d
                for d in self.parse(92)["documents"]}
        rai = docs["8629801"]
        self.assertEqual(rai["published_at"], "2025-09-17")
        self.assertIn("RAI", rai["title"])
        self.assertEqual(
            classify_document(rai["title"], "")[0], "rai_letter")
        fee = docs["8817752"]
        self.assertIn("Fee Receipt", fee["title"])
        # Fee gate: never a substantive response, even title-only.
        self.assertEqual(
            classify_document(fee["title"], "")[0], "fee_receipt")

    def test_no_tsr_row_for_92_97_104(self):
        for seq in (92, 97, 104):
            types = [d["doc_type"] for d in self.parse(seq)["documents"]]
            self.assertFalse(
                any("Technical Staff" in (t or "") for t in types),
                f"seq {seq} unexpectedly has a TSR row")

    def test_provenance_and_fingerprints(self):
        record = self.parse(92)
        for doc in record["documents"]:
            self.assertTrue(doc["source_url"].startswith(
                "https://permitting.sjrwmd.com/apps/idcplg"))
            self.assertEqual(doc["retrieved_at"],
                             "2026-12-13T23:30:00+00:00")
            self.assertEqual(len(doc["sha256"]), 64)
        # Index does not state title/applicant/status: omitted, not
        # invented.
        for field in ("title", "applicant_name", "status"):
            self.assertNotIn(field, record["permit"])

    def test_bad_shapes_raise(self):
        with self.assertRaises(CollectorError):
            parse_prmtdocs_index({"not": "a list"}, "15570", 92,
                                 "https://example.invalid", "t")
        with self.assertRaises(CollectorError):
            parse_prmtdocs_index([{"docType": "Permit"}], "15570", 92,
                                 "https://example.invalid", "t")


class TestLiveCollectorInjected(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        init_db(self.conn)
        self.fetched = []

    def opener(self, url, headers, timeout):
        self.fetched.append(url)
        self.assertIn("ZQM-Permit-Intelligence",
                      headers["User-Agent"])
        if url.endswith("/robots.txt"):
            return ROBOTS
        seq = url.rstrip("/").split("/")[-3]
        return json.dumps(recorded_rows(int(seq))).encode()

    def test_live_fetch_uses_verified_endpoint_and_records_ok(self):
        collector = SJRWMDCollector(conn=self.conn, opener=self.opener,
                                    min_interval=0)
        records = collector.fetch_permit_index(
            "15570", sequences=[92, 97])
        self.assertEqual([len(r["documents"]) for r in records],
                         [80, 23])
        self.assertTrue(any("/restapi/api/custom/search/prmtDocs/0/"
                            "15570/92/0/0" in u for u in self.fetched))
        # Document downloads are robots-disallowed: never fetched.
        self.assertFalse(any("/apps/" in u for u in self.fetched))
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "ok")
        self.assertEqual(row["docs_seen"], 103)

    def test_apps_path_blocked_by_recorded_robots(self):
        collector = SJRWMDCollector(opener=self.opener, min_interval=0)
        with self.assertRaises(CollectorError) as ctx:
            collector.fetch_url(
                "https://permitting.sjrwmd.com/apps/idcplg"
                "?IdcService=GET_FILE&dDocName=EREG_8629801")
        self.assertIn("robots.txt", str(ctx.exception))

    def test_empty_index_is_failure_not_no_activity(self):
        def opener(url, headers, timeout):
            if url.endswith("/robots.txt"):
                return ROBOTS
            return b"[]"

        collector = SJRWMDCollector(conn=self.conn, opener=opener,
                                    min_interval=0)
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index("15570", sequences=[999])
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "failed")


if __name__ == "__main__":
    unittest.main()
