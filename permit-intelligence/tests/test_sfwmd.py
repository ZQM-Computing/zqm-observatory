"""SFWMD GIS metadata collector tests (recorded real responses).

Fixtures in data/fixtures_live/sfwmd_*.json were recorded
2026-12-14 from POST https://geoweb.sfwmd.gov/agsext1/rest/services/
Regulation_ApplicationPermits/
EnvironmentalResourceApplications_RegPermitting/MapServer/16/query
(fields trimmed; public-record metadata). Ground truth from public
notices: permit 49-116453-P / application 260326-62786, Cross
Prairie Parkway Extension, Osceola County Board of County
Commissioners, 43.32 acres, issued 2026-12-04; permit 48-110135-P /
application 240102-41833, Hamlin NWC Lot 1 Outback, Hamlin Retail
Partners North, LLC, 2.50 acres commercial, issued 2024-05-07.
geoweb.sfwmd.gov/robots.txt returned HTTP 404 (no restrictions).
"""
import io
import json
import unittest
import urllib.error
import urllib.parse
from pathlib import Path

from permit_intel.collector import CollectorError
from permit_intel.collector_sfwmd import (SFWMDCollector,
                                          parse_sfwmd_query)
from permit_intel.db import (DOCUMENT_FIELDS, PERMIT_FIELDS, add_document,
                             connect, init_db, upsert_permit)

LIVE_DIR = (Path(__file__).resolve().parents[1]
            / "data" / "fixtures_live")
QUERY_URL = ("https://geoweb.sfwmd.gov/agsext1/rest/services/"
             "Regulation_ApplicationPermits/"
             "EnvironmentalResourceApplications_RegPermitting/"
             "MapServer/16/query")


def recorded_payload(permit_no):
    payload = json.loads(
        (LIVE_DIR / f"sfwmd_{permit_no}.json").read_text())
    return payload["payload"]


class TestParseRecordedQuery(unittest.TestCase):
    def parse(self, permit_no):
        return parse_sfwmd_query(recorded_payload(permit_no),
                                 QUERY_URL, "2026-12-14T04:45:35+00:00")

    def test_cross_prairie_reconciles_with_notice(self):
        parsed = self.parse("49-116453-P")
        self.assertEqual(parsed["rejects"], [])
        self.assertFalse(parsed["exceeded_transfer_limit"])
        (record,) = parsed["records"]
        permit = record["permit"]
        self.assertEqual(permit["id"],
                         "SFWMD-49-116453-P-260326-62786")
        self.assertEqual(permit["agency"], "SFWMD")
        self.assertEqual(permit["permit_no"], "49-116453-P")
        self.assertEqual(permit["sequence"], "260326-62786")
        self.assertEqual(
            permit["title"],
            "Cross Prairie Parkway Extension from the C-31 Canal "
            "to Nolte")
        self.assertEqual(
            permit["applicant_name"],
            "Osceola County Board of County Commissioners")
        self.assertEqual(permit["status"],
                         "Resolved-Completed / Approved")
        self.assertEqual(permit["project_acres"], 43.32)
        self.assertEqual(permit["land_use"], "Transportation")
        self.assertEqual(permit["app_received_date"], "2026-03-31")
        self.assertEqual(permit["issue_date"], "2026-12-04")
        self.assertEqual(permit["permit_expiration_date"],
                         "2031-12-04")
        self.assertEqual(record["is_demo"], 0)

    def test_hamlin_reconciles_with_notice(self):
        (record,) = self.parse("48-110135-P")["records"]
        permit = record["permit"]
        self.assertEqual(permit["id"],
                         "SFWMD-48-110135-P-240102-41833")
        self.assertEqual(permit["applicant_name"],
                         "Hamlin Retail Partners North, LLC")
        self.assertEqual(permit["project_acres"], 2.5)
        self.assertEqual(permit["land_use"], "Commercial")
        self.assertEqual(permit["issue_date"], "2024-05-07")
        self.assertEqual(permit["city"], "Winter Garden")

    def test_snapshot_document_is_labeled_not_a_district_document(self):
        (record,) = self.parse("49-116453-P")["records"]
        (doc,) = record["documents"]
        self.assertEqual(doc["doc_type"], "metadata_snapshot")
        self.assertEqual(doc["classification"], "other")
        self.assertIn("not a permit document", doc["title"])
        self.assertEqual(doc["source_document_id"],
                         "260326-62786_49-116453-P")
        self.assertEqual(doc["published_at"], "2026-03-31")
        self.assertEqual(len(doc["sha256"]), 64)
        # Layer publishes no county; geometry not fetched. Omitted,
        # never invented.
        for field in ("county", "lat", "lon"):
            self.assertNotIn(field, record["permit"])

    def test_pending_application_without_permit_number(self):
        payload = {"features": [{"attributes": {
            "APP_NO": "261201-68001", "PERMIT_NO": None,
            "PROJECT_NAME": "Example Pending Project",
            "ApplicantName": "Example LLC",
            "AppStatus": "Pending", "PermitStatus": None,
            "AppReceivedDate": 1796360400000,
        }}]}
        (record,) = parse_sfwmd_query(
            payload, QUERY_URL, "t")["records"]
        self.assertEqual(record["permit"]["id"],
                         "SFWMD-APP-261201-68001")
        self.assertEqual(record["permit"]["permit_no"],
                         "261201-68001")
        self.assertIsNone(record["permit"]["district_permit_no"])
        self.assertEqual(record["permit"]["status"], "Pending")

    def test_reject_isolation_and_bad_shapes(self):
        good = recorded_payload("49-116453-P")["features"][0]
        payload = {"features": [
            {"attributes": {"PERMIT_NO": "49-1-P"}},  # no APP_NO
            good,
            "not-a-feature",
        ]}
        parsed = parse_sfwmd_query(payload, QUERY_URL, "t")
        self.assertEqual(len(parsed["records"]), 1)
        self.assertEqual(len(parsed["rejects"]), 2)
        self.assertEqual(
            len(parsed["records"]) + len(parsed["rejects"]), 3)
        with self.assertRaises(CollectorError):
            parse_sfwmd_query({"features": []}, QUERY_URL, "t")
        with self.assertRaises(CollectorError):
            parse_sfwmd_query(
                {"error": {"code": 400, "message": "bad where"}},
                QUERY_URL, "t")
        with self.assertRaises(CollectorError):
            parse_sfwmd_query({"nope": 1}, QUERY_URL, "t")
        with self.assertRaises(CollectorError):
            parse_sfwmd_query(
                {"features": [{"attributes": {}}]}, QUERY_URL, "t")


class TestCollectorInjected(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        init_db(self.conn)
        self.calls = []

    def opener(self, url, headers, timeout, data=None):
        self.calls.append((url, headers, data))
        self.assertIn("ZQM-Permit-Intelligence",
                      headers["User-Agent"])
        if url.endswith("/robots.txt"):
            # Recorded live posture: HTTP 404, no restrictions.
            raise urllib.error.HTTPError(
                url, 404, "Not Found", {}, io.BytesIO(b""))
        form = urllib.parse.parse_qs(data.decode())
        self.assertEqual(form["where"], ["PERMIT_NO='49-116453-P'"])
        self.assertEqual(form["returnGeometry"], ["false"])
        return json.dumps(
            recorded_payload("49-116453-P")).encode()

    def test_fetch_permit_posts_targeted_query_and_records_ok(self):
        collector = SFWMDCollector(conn=self.conn, opener=self.opener,
                                   min_interval=0)
        records = collector.fetch_permit(permit_no="49-116453-P")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["permit"]["id"],
                         "SFWMD-49-116453-P-260326-62786")
        query_calls = [c for c in self.calls
                       if c[0].endswith("/MapServer/16/query")]
        self.assertEqual(len(query_calls), 1)
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["source"], "sfwmd:live")
        self.assertEqual(row["status"], "ok")
        self.assertEqual(row["docs_seen"], 1)

    def test_records_ingest_into_schema(self):
        collector = SFWMDCollector(conn=self.conn, opener=self.opener,
                                   min_interval=0)
        (record,) = collector.fetch_permit(permit_no="49-116453-P")
        permit_fields = {k: record["permit"][k]
                         for k in PERMIT_FIELDS
                         if k in record["permit"]}
        permit_id = upsert_permit(self.conn, **permit_fields)
        for doc in record["documents"]:
            doc_fields = {k: doc[k] for k in DOCUMENT_FIELDS
                          if k in doc}
            doc_fields["permit_id"] = permit_id
            add_document(self.conn, **doc_fields)
        row = self.conn.execute(
            "SELECT * FROM permits WHERE id = ?", (permit_id,)
        ).fetchone()
        self.assertEqual(row["status"],
                         "Resolved-Completed / Approved")
        events = self.conn.execute(
            "SELECT * FROM status_events WHERE permit_id = ?",
            (permit_id,)).fetchall()
        self.assertEqual(len(events), 1)
        docs = self.conn.execute(
            "SELECT * FROM documents WHERE permit_id = ?",
            (permit_id,)).fetchall()
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]["classification"], "other")

    def test_robots_disallow_blocks_query(self):
        def opener(url, headers, timeout, data=None):
            self.calls.append((url, headers, data))
            if url.endswith("/robots.txt"):
                return b"User-agent: *\nDisallow: /agsext1/\n"
            raise AssertionError("query must not be fetched")

        collector = SFWMDCollector(conn=self.conn, opener=opener,
                                   min_interval=0)
        with self.assertRaises(CollectorError) as ctx:
            collector.fetch_permit(permit_no="49-116453-P")
        self.assertIn("robots.txt", str(ctx.exception))
        self.assertEqual(len(self.calls), 1)  # robots only
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "failed")

    def test_http_error_not_retried_and_recorded_failed(self):
        attempts = []

        def opener(url, headers, timeout, data=None):
            if url.endswith("/robots.txt"):
                raise urllib.error.HTTPError(
                    url, 404, "Not Found", {}, io.BytesIO(b""))
            attempts.append(url)
            raise urllib.error.HTTPError(
                url, 403, "Forbidden", {}, io.BytesIO(b""))

        collector = SFWMDCollector(conn=self.conn, opener=opener,
                                   min_interval=0)
        with self.assertRaises(CollectorError):
            collector.fetch_permit(application_no="260326-62786")
        self.assertEqual(len(attempts), 1)
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "failed")
        self.assertIn("403", row["error"])

    def test_identifier_validation_before_any_fetch(self):
        collector = SFWMDCollector(conn=self.conn, opener=self.opener,
                                   min_interval=0)
        for kwargs in ({}, {"permit_no": "49-116453-P",
                            "application_no": "260326-62786"},
                       {"permit_no": "49' OR '1'='1"},
                       {"application_no": "260326 62786"}):
            with self.assertRaises(CollectorError):
                collector.fetch_permit(**kwargs)
        self.assertEqual(self.calls, [])

    def test_empty_result_is_failure_not_no_activity(self):
        def opener(url, headers, timeout, data=None):
            if url.endswith("/robots.txt"):
                raise urllib.error.HTTPError(
                    url, 404, "Not Found", {}, io.BytesIO(b""))
            return b'{"features": []}'

        collector = SFWMDCollector(conn=self.conn, opener=opener,
                                   min_interval=0)
        with self.assertRaises(CollectorError):
            collector.fetch_permit(permit_no="49-999999-P")
        row = self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "failed")


if __name__ == "__main__":
    unittest.main()
