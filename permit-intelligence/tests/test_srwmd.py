"""SRWMD prmtDocs parser/collector tests (recorded real responses).

Fixtures in data/fixtures_live/ were recorded 2026-12-13 ET
(2026-12-14 UTC) from
GET https://permitting.sjrwmd.com/restapi-sr/api/custom/search/
prmtDocs/0/{offclId}/{seq}/0/0 (fields trimmed; public-record
metadata). Ground truth: ERP-007-247081-1 (Cypress Run Boat Ramp,
Bradford Co.) = 76 document rows including RAI cover letter
regDocId 399839 dated 2023-10-27 and the RAI-response extension
granted regDocId 406950 dated 2024-01-16, matching the district's
public Jan 16, 2024 RAI-extension letter; ERP-075-255794-1 (Levy
Co.) = 11 rows, application 2026-09-24, RAI regDocId 530150 dated
2026-10-13, matching the district public notice (received Sep 24,
published Oct 9, 2026). Document downloads live under /srapps,
which permitting.sjrwmd.com/robots.txt disallows -- metadata only.
"""
import json
import unittest
from pathlib import Path

from permit_intel.classify import classify_document
from permit_intel.collector import CollectorError
from permit_intel.collector_srwmd import (SRWMDCollector,
                                          parse_permit_ref,
                                          parse_srwmd_prmtdocs_index)
from permit_intel.db import connect, init_db

LIVE_DIR = (Path(__file__).resolve().parents[1]
            / "data" / "fixtures_live")
ROBOTS = (LIVE_DIR / "robots_permits.txt").read_bytes()


def recorded_rows(offcl_id, seq):
    payload = json.loads(
        (LIVE_DIR / f"srwmd_prmtdocs_{offcl_id}_{seq}.json")
        .read_text())
    return payload["rows"]


class TestParsePermitRef(unittest.TestCase):
    def test_reference_forms(self):
        self.assertEqual(parse_permit_ref("ERP-007-247081-1"),
                         ("ERP-007", "247081", "1"))
        self.assertEqual(parse_permit_ref("ERP-007-247081"),
                         ("ERP-007", "247081", None))
        self.assertEqual(parse_permit_ref("2-007-220177-3"),
                         ("2-007", "220177", "3"))
        self.assertEqual(parse_permit_ref("247081-1"),
                         (None, "247081", "1"))
        self.assertEqual(parse_permit_ref("247081"),
                         (None, "247081", None))

    def test_bad_reference_raises(self):
        for ref in ("", "ERP-247081", "cypress-run", "ERP-007-"):
            with self.assertRaises(CollectorError):
                parse_permit_ref(ref)


class TestParseRecordedIndex(unittest.TestCase):
    def parse(self, offcl_id, seq, prefix=None):
        return parse_srwmd_prmtdocs_index(
            recorded_rows(offcl_id, seq), str(offcl_id), seq,
            f"https://permitting.sjrwmd.com/restapi-sr/api/custom/"
            f"search/prmtDocs/0/{offcl_id}/{seq}/0/0",
            "2026-12-14T04:46:00+00:00", expected_prefix=prefix)

    def test_counts_and_identity(self):
        record = self.parse(247081, 1, prefix="ERP-007")
        self.assertEqual(len(record["documents"]), 76)
        self.assertEqual(record["rejects"], [])
        self.assertEqual(record["permit"]["id"],
                         "SRWMD-ERP-007-247081-1")
        self.assertEqual(record["permit"]["agency"], "SRWMD")
        self.assertEqual(record["permit"]["permit_no"],
                         "ERP-007-247081")
        self.assertEqual(record["permit"]["sequence"], "1")
        self.assertEqual(record["is_demo"], 0)

        record = self.parse(255794, 1, prefix="ERP-075")
        self.assertEqual(len(record["documents"]), 11)
        self.assertEqual(record["permit"]["id"],
                         "SRWMD-ERP-075-255794-1")

    def test_rai_fee_and_extension_rows(self):
        docs = {d["source_document_id"]: d
                for d in self.parse(247081, 1)["documents"]}
        rai = docs["399839"]
        self.assertEqual(rai["published_at"], "2023-10-27")
        self.assertIn("RAI", rai["title"])
        self.assertEqual(
            classify_document(rai["title"], "")[0], "rai_letter")
        fee = docs["398474"]
        self.assertIn("Fee Receipt", fee["title"])
        # Fee gate: never a substantive response, even title-only.
        self.assertEqual(
            classify_document(fee["title"], "")[0], "fee_receipt")
        extension = docs["406950"]
        self.assertEqual(extension["published_at"], "2024-01-16")
        self.assertEqual(
            classify_document(extension["title"], "")[0],
            "extension_request")

    def test_provenance_and_no_invented_fields(self):
        record = self.parse(255794, 1)
        for doc in record["documents"]:
            # Downloads are under robots-disallowed /srapps: the
            # URL is recorded as provenance, never fetched.
            self.assertTrue(doc["source_url"].startswith(
                "https://permitting.sjrwmd.com/srapps/idcplg"))
            self.assertEqual(doc["retrieved_at"],
                             "2026-12-14T04:46:00+00:00")
            self.assertEqual(len(doc["sha256"]), 64)
        for field in ("title", "applicant_name", "status"):
            self.assertNotIn(field, record["permit"])

    def test_wrong_namespace_rows_rejected(self):
        # SJRWMD-namespace rows for the same numeric id carry
        # fullAppNo "247081-1" (no type/county prefix) and belong
        # to a different district's application: rejected, counted.
        rows = recorded_rows(247081, 1)[:2] + [{
            "offclId": 247081, "seqNo": 1, "fullAppNo": "247081-1",
            "regDocId": 8753911, "docType": "Application",
            "webCmmnts": "Application"}]
        record = parse_srwmd_prmtdocs_index(
            rows, "247081", 1, "https://example.invalid", "t")
        self.assertEqual(len(record["documents"]), 2)
        self.assertEqual(len(record["rejects"]), 1)
        self.assertEqual(record["rejects"][0]["row_index"], 2)
        self.assertIn("fullAppNo", record["rejects"][0]["reason"])

    def test_all_wrong_namespace_raises(self):
        rows = [{"fullAppNo": "247081-1", "regDocId": 8753911,
                 "docType": "Application"}]
        with self.assertRaises(CollectorError):
            parse_srwmd_prmtdocs_index(
                rows, "247081", 1, "https://example.invalid", "t")

    def test_prefix_mismatch_rejected(self):
        with self.assertRaises(CollectorError):
            self.parse(247081, 1, prefix="ERP-075")

    def test_bad_shapes_raise(self):
        with self.assertRaises(CollectorError):
            parse_srwmd_prmtdocs_index(
                {"not": "a list"}, "247081", 1,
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
        offcl_id = url.rstrip("/").split("/")[-4]
        seq = url.rstrip("/").split("/")[-3]
        return json.dumps(recorded_rows(int(offcl_id),
                                        int(seq))).encode()

    def test_live_fetch_uses_sr_namespace_and_records_ok(self):
        collector = SRWMDCollector(conn=self.conn, opener=self.opener,
                                   min_interval=0)
        records = collector.fetch_permit_index("ERP-007-247081-1")
        self.assertEqual([len(r["documents"]) for r in records], [76])
        self.assertEqual(records[0]["permit"]["id"],
                         "SRWMD-ERP-007-247081-1")
        self.assertTrue(any(
            "/restapi-sr/api/custom/search/prmtDocs/0/247081/1/0/0"
            in u for u in self.fetched))
        # Never the SJRWMD namespace (numeric-id collisions there
        # return a different district's file), never downloads.
        self.assertFalse(any("/restapi/api/" in u
                             for u in self.fetched))
        self.assertFalse(any("/srapps/" in u for u in self.fetched))
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["source"], "srwmd:live")
        self.assertEqual(row["status"], "ok")
        self.assertEqual(row["docs_seen"], 76)

    def test_explicit_sequences_form(self):
        collector = SRWMDCollector(opener=self.opener,
                                   min_interval=0)
        records = collector.fetch_permit_index(
            "255794", sequences=[1])
        self.assertEqual(records[0]["permit"]["id"],
                         "SRWMD-ERP-075-255794-1")
        self.assertEqual(len(records[0]["documents"]), 11)

    def test_no_sequence_is_visible_failure(self):
        collector = SRWMDCollector(conn=self.conn, opener=self.opener,
                                   min_interval=0)
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index("ERP-007-247081")
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "failed")

    def test_srapps_download_blocked_by_recorded_robots(self):
        collector = SRWMDCollector(opener=self.opener,
                                   min_interval=0)
        with self.assertRaises(CollectorError) as ctx:
            collector.fetch_url(
                "https://permitting.sjrwmd.com/srapps/idcplg"
                "?IdcService=GET_FILE&dDocName=EREG_399839")
        self.assertIn("robots.txt", str(ctx.exception))

    def test_empty_index_is_failure_not_no_activity(self):
        def opener(url, headers, timeout):
            if url.endswith("/robots.txt"):
                return ROBOTS
            return b"[]"

        collector = SRWMDCollector(conn=self.conn, opener=opener,
                                   min_interval=0)
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index("ERP-007-999999-1")
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "failed")


if __name__ == "__main__":
    unittest.main()
