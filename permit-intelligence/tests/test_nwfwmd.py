"""NWFWMD collector tests (recorded real responses).

Fixtures in data/fixtures_live/nwfwmd_*.json were recorded
2026-12-13 (evening ET) from the public NWFWMD ePermit API base
https://permitting.sjrwmd.com/restapi-nw/ (fields trimmed;
public-record metadata). Ground truth: project 333789-1
(IND-113-333789-1, "Mayburn Bridge Road Subdivision", applicant
Walther Land Group, LLC, status Pending, received 2026-11-18) has
11 document rows including fee-receipt correspondence regDocId
1591772 dated 2026-12-04; project 333293-1 (IND-113-333293-1,
received 2026-10-20) has 11 rows including an application-
withdrawal correspondence regDocId 1581914 dated 2026-10-26.
Receipt-notices fixture is the first 15 of 216 recorded rows.
"""
import json
import unittest
from pathlib import Path

from permit_intel.classify import classify_document
from permit_intel.collector import CollectorError
from permit_intel.collector_nwfwmd import (
    NWFWMDCollector, parse_nwfwmd_prmtdocs,
    parse_nwfwmd_projectdtls, parse_nwfwmd_receipt_notices)
from permit_intel.db import connect, init_db

LIVE_DIR = (Path(__file__).resolve().parents[1]
            / "data" / "fixtures_live")
ROBOTS = (LIVE_DIR / "nwfwmd_robots_permitting.txt").read_bytes()
RETRIEVED = "2026-12-14T04:45:43+00:00"


def recorded(name):
    return json.loads((LIVE_DIR / name).read_text())


def prmtdocs_rows(pid):
    return recorded(f"nwfwmd_prmtdocs_{pid}_1.json")["rows"]


class TestParseRecordedIndex(unittest.TestCase):
    def parse(self, pid):
        return parse_nwfwmd_prmtdocs(
            prmtdocs_rows(pid), str(pid), 1,
            "https://permitting.sjrwmd.com/restapi-nw/api/custom/"
            f"search/prmtDocs/0/{pid}/1/0/0", RETRIEVED)

    def test_counts_and_identity(self):
        for pid in (333789, 333293):
            record = self.parse(pid)
            self.assertEqual(len(record["documents"]), 11)
            self.assertEqual(record["rejects"], [])
            self.assertEqual(record["permit"]["id"],
                             f"NWFWMD-{pid}-1")
            self.assertEqual(record["permit"]["agency"], "NWFWMD")
            self.assertEqual(record["is_demo"], 0)
            self.assertEqual(record["nwfwmd"]["full_app_no"],
                             f"IND-113-{pid}-1")
            self.assertEqual(record["nwfwmd"]["cur_id"], pid)

    def test_fee_receipt_333789_never_substantive(self):
        docs = {d["source_document_id"]: d
                for d in self.parse(333789)["documents"]}
        fee = docs["1591772"]
        self.assertEqual(fee["published_at"], "2026-12-04")
        self.assertIn("Fee Receipt", fee["title"])
        self.assertEqual(
            classify_document(fee["title"], "")[0], "fee_receipt")
        app = docs["1588077"]
        self.assertEqual(app["published_at"], "2026-11-18")

    def test_withdrawal_correspondence_333293(self):
        docs = {d["source_document_id"]: d
                for d in self.parse(333293)["documents"]}
        withdrawal = docs["1581914"]
        self.assertEqual(withdrawal["published_at"], "2026-10-26")
        self.assertIn("Withdrawal", withdrawal["title"])

    def test_provenance_and_metadata_only(self):
        record = self.parse(333789)
        for doc in record["documents"]:
            # Downloads live under robots-disallowed /nwapps: the
            # URL is carried as provenance, never fetched.
            self.assertTrue(doc["source_url"].startswith(
                "https://permitting.sjrwmd.com/nwapps/idcplg"))
            self.assertEqual(doc["retrieved_at"], RETRIEVED)
            self.assertEqual(len(doc["sha256"]), 64)
        # Index alone does not state title/applicant/status.
        for field in ("title", "applicant_name", "status"):
            self.assertNotIn(field, record["permit"])

    def test_per_row_reject_isolation(self):
        rows = prmtdocs_rows(333789) + [
            {"docType": "Permit"}, "not-a-dict",
            {"regDocId": 42, "webCmmnts": ["bad", "shape"],
             "docName": "42.pdf", "docType": "Application"}]
        record = parse_nwfwmd_prmtdocs(
            rows, "333789", 1, "https://example.invalid", RETRIEVED)
        self.assertEqual(len(record["documents"]) +
                         len(record["rejects"]), len(rows))
        self.assertEqual(len(record["rejects"]), 2)
        # Non-string comment ignored safely, label falls back.
        self.assertIn("[42] 42.pdf",
                      [d["title"] for d in record["documents"]])

    def test_bad_shapes_raise(self):
        with self.assertRaises(CollectorError):
            parse_nwfwmd_prmtdocs({"not": "a list"}, "333789", 1,
                                  "https://example.invalid", "t")
        with self.assertRaises(CollectorError):
            parse_nwfwmd_prmtdocs([{"docType": "Permit"}], "333789",
                                  1, "https://example.invalid", "t")


class TestProjectDtls(unittest.TestCase):
    def test_recorded_enrichment(self):
        payload = recorded("nwfwmd_projectdtls_333789.json")["project"]
        enrichment = parse_nwfwmd_projectdtls(payload, "333789", 1)
        self.assertEqual(enrichment, {
            "title": "Mayburn Bridge Road Subdivision",
            "applicant_name": "Walther Land Group, LLC",
            "status": "Pending",
        })

    def test_identity_mismatch_raises(self):
        payload = recorded("nwfwmd_projectdtls_333789.json")["project"]
        with self.assertRaises(CollectorError):
            parse_nwfwmd_projectdtls(payload, "333293", 1)
        with self.assertRaises(CollectorError):
            parse_nwfwmd_projectdtls(["not-a-dict"], "333789", 1)


class TestReceiptNotices(unittest.TestCase):
    def parse(self):
        return parse_nwfwmd_receipt_notices(
            recorded("nwfwmd_rcpt_notices.json")["rows"],
            "https://permitting.sjrwmd.com/restapi-nw/api/custom/"
            "search/NWRcptNoticesList/", RETRIEVED)

    def test_recorded_notices(self):
        result = self.parse()
        self.assertEqual(len(result["notices"]), 15)
        self.assertEqual(result["rejects"], [])
        first = result["notices"][0]
        self.assertEqual(first["permit"]["id"], "NWFWMD-294884-6")
        self.assertEqual(first["permit"]["title"],
                         "Latitude Margaritaville WaterSound")
        self.assertEqual(first["permit"]["county"], "Bay")
        self.assertEqual(first["nwfwmd"]["full_app_no"],
                         "2E-005-294884-6")
        self.assertEqual(first["nwfwmd"]["cur_id"], 334122)
        self.assertEqual(first["documents"], [])
        # curId != offclId in general: identity keys on offclId-seq.
        self.assertNotEqual(first["nwfwmd"]["cur_id"],
                            int(first["permit"]["permit_no"]))

    def test_bad_rows_rejected_not_guessed(self):
        rows = recorded("nwfwmd_rcpt_notices.json")["rows"][:2] + [
            {"fullAppNo": "NO-TAIL", "projNm": "X"}, 17]
        result = parse_nwfwmd_receipt_notices(
            rows, "https://example.invalid", RETRIEVED)
        self.assertEqual(len(result["notices"]), 2)
        self.assertEqual(len(result["rejects"]), 2)
        with self.assertRaises(CollectorError):
            parse_nwfwmd_receipt_notices(
                [{"fullAppNo": "NO-TAIL"}],
                "https://example.invalid", RETRIEVED)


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
        if "/projectDtls/" in url:
            return json.dumps(recorded(
                "nwfwmd_projectdtls_333789.json")["project"]).encode()
        if url.endswith("NWRcptNoticesList/"):
            return json.dumps(recorded(
                "nwfwmd_rcpt_notices.json")["rows"]).encode()
        pid = url.rstrip("/").split("/")[-4]
        return json.dumps(prmtdocs_rows(int(pid))).encode()

    def test_live_fetch_enriches_and_records_ok(self):
        collector = NWFWMDCollector(conn=self.conn, opener=self.opener,
                                    min_interval=0)
        records = collector.fetch_permit_index("333789",
                                               sequences=[1])
        self.assertEqual(len(records[0]["documents"]), 11)
        self.assertEqual(records[0]["permit"]["title"],
                         "Mayburn Bridge Road Subdivision")
        self.assertEqual(records[0]["permit"]["status"], "Pending")
        self.assertTrue(any("/restapi-nw/api/custom/search/"
                            "prmtDocs/0/333789/1/0/0" in u
                            for u in self.fetched))
        # Document downloads are robots-disallowed: never fetched.
        self.assertFalse(any("/nwapps/" in u for u in self.fetched))
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["source"], "nwfwmd:live")
        self.assertEqual(row["status"], "ok")
        self.assertEqual(row["docs_seen"], 11)

    def test_nwapps_path_blocked_by_recorded_robots(self):
        collector = NWFWMDCollector(opener=self.opener,
                                    min_interval=0)
        with self.assertRaises(CollectorError) as ctx:
            collector.fetch_url(
                "https://permitting.sjrwmd.com/nwapps/idcplg"
                "?IdcService=GET_FILE&dDocName=EREG_1588077")
        self.assertIn("robots.txt", str(ctx.exception))

    def test_empty_index_is_failure_not_no_activity(self):
        def opener(url, headers, timeout):
            if url.endswith("/robots.txt"):
                return ROBOTS
            return b"[]"

        collector = NWFWMDCollector(conn=self.conn, opener=opener,
                                    min_interval=0)
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index("333789", sequences=[999])
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "failed")

    def test_sequences_required_and_fixture_mode_refused(self):
        collector = NWFWMDCollector(opener=self.opener,
                                    min_interval=0)
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index("333789")
        fixture_collector = NWFWMDCollector(
            fixture_dir=LIVE_DIR, opener=self.opener, min_interval=0)
        with self.assertRaises(CollectorError):
            fixture_collector.fetch_permit_index("333789",
                                                 sequences=[1])

    def test_receipt_notices_fetch_records_ok(self):
        collector = NWFWMDCollector(conn=self.conn, opener=self.opener,
                                    min_interval=0)
        result = collector.fetch_receipt_notices()
        self.assertEqual(len(result["notices"]), 15)
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "ok")
        self.assertEqual(row["docs_seen"], 15)


if __name__ == "__main__":
    unittest.main()
