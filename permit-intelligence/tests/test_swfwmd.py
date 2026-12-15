"""SWFWMD Regulatory_HU parser/collector tests.

IMPORTANT provenance: data/fixtures_live/swfwmd_regulatory_hu_900116.json
is a SCHEMA-DERIVED fixture, not a recorded live response.  Live
recording was impossible 2026-12-13 (VM egress proxy refused CONNECT
tunnels to *.swfwmd.state.fl.us; www.watermatters.org returned 403 to
the identifying UA; robots posture unverified).  Field names come from
the layer's published schema; identity values (App 900116 / permit
48707.000 / Betz Farm Street / Bravo Land Group, LLC / Approved) come
from a public WMIS-record screenshot summary; geometry is synthetic.
See docs/SWFWMD_INTEGRATION.md.  Replace the fixture with a recorded
response on the first permitted live run and tighten these tests to
the recorded values.
"""
import json
import unittest
import urllib.error
from pathlib import Path

from permit_intel.collector import CollectorError
from permit_intel.collector_swfwmd import (SWFWMDCollector,
                                           parse_regulatory_hu_query)
from permit_intel.db import connect, init_db

LIVE_DIR = (Path(__file__).resolve().parents[1]
            / "data" / "fixtures_live")
FIXTURE = json.loads(
    (LIVE_DIR / "swfwmd_regulatory_hu_900116.json").read_text())
SOURCE_URL = FIXTURE["_provenance"]["endpoint"]
RETRIEVED = "2026-12-13T23:59:00+00:00"


def parse(payload):
    return parse_regulatory_hu_query(payload, SOURCE_URL, RETRIEVED)


class TestParseRegulatoryHu(unittest.TestCase):
    def test_fixture_is_honestly_labeled_not_recorded(self):
        self.assertIn("NOT A RECORDED LIVE RESPONSE",
                      FIXTURE["_provenance"]["status"])

    def test_identity_crosswalk_and_grouping(self):
        records = parse(FIXTURE)
        # Two polygons, one application -> one record.
        self.assertEqual(len(records), 1)
        record = records[0]
        permit = record["permit"]
        self.assertEqual(permit["id"], "SWFWMD-APP-900116")
        self.assertEqual(permit["agency"], "SWFWMD")
        self.assertEqual(permit["permit_no"], "48707")
        self.assertEqual(permit["sequence"], "0")
        self.assertEqual(permit["title"], "Betz Farm Street")
        self.assertEqual(permit["applicant_name"],
                         "Bravo Land Group, LLC")
        self.assertEqual(permit["status"], "Approved")
        self.assertEqual(record["attributes"]["permit_display"],
                         "48707.000")
        self.assertEqual(len(record["geo_features"]), 2)
        self.assertEqual(record["rejects"], [])
        self.assertEqual(record["is_demo"], 0)
        for feature in record["geo_features"]:
            self.assertEqual(len(feature["sha256"]), 64)
            self.assertEqual(feature["retrieved_at"], RETRIEVED)

    def test_no_documents_invented(self):
        # The GIS layer states no documents / no RAI correspondence.
        self.assertEqual(parse(FIXTURE)[0]["documents"], [])

    def test_application_without_permit_number_yet(self):
        payload = {"features": [{"attributes": {
            "OBJECTID": 7, "ERP_APPLICATION_ID": 1002324,
            "ERP_PERMIT_NBR": None, "ERP_REVISION_NBR": None,
            "PROJECT_NAME": "Cecil Webb Shooting Complex",
            "ERP_STATUS_DESC": None}, "geometry": None}]}
        record = parse(payload)[0]
        self.assertEqual(record["permit"]["id"], "SWFWMD-APP-1002324")
        self.assertIsNone(record["permit"]["permit_no"])
        self.assertIsNone(record["attributes"]["permit_display"])

    def test_per_feature_reject_isolation(self):
        payload = {"features": [
            {"attributes": {"ERP_APPLICATION_ID": 900116},
             "geometry": None},
            {"attributes": {"ERP_APPLICATION_ID": "not-an-id"}},
            "garbage",
        ]}
        record = parse(payload)[0]
        self.assertEqual(len(record["geo_features"]), 1)
        self.assertEqual(len(record["rejects"]), 2)

    def test_bad_shapes_raise(self):
        with self.assertRaises(CollectorError):
            parse({"error": {"code": 400, "message": "bad where"}})
        with self.assertRaises(CollectorError):
            parse({"no_features": True})
        with self.assertRaises(CollectorError):
            parse(["not", "a", "dict"])
        with self.assertRaises(CollectorError):
            parse({"features": [{"attributes": {}}]})


class TestSWFWMDCollectorInjected(unittest.TestCase):
    def setUp(self):
        self.conn = connect(":memory:")
        init_db(self.conn)
        self.fetched = []

    def make_opener(self, robots=b"User-agent: *\nAllow: /\n",
                    payload=None):
        def opener(url, headers, timeout):
            self.fetched.append(url)
            self.assertIn("ZQM-Permit-Intelligence",
                          headers["User-Agent"])
            if url.endswith("/robots.txt"):
                if isinstance(robots, Exception):
                    raise robots
                return robots
            return json.dumps(
                payload if payload is not None else FIXTURE).encode()
        return opener

    def last_run(self):
        return self.conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()

    def test_live_fetch_query_shape_and_records_ok(self):
        collector = SWFWMDCollector(
            conn=self.conn, opener=self.make_opener(), min_interval=0)
        records = collector.fetch_permit_index([900116])
        self.assertEqual(records[0]["permit"]["id"],
                         "SWFWMD-APP-900116")
        query = [u for u in self.fetched if "/query?" in u]
        self.assertEqual(len(query), 1)
        self.assertIn("OpenData/Regulatory_HU/FeatureServer/0/query",
                      query[0])
        self.assertIn("ERP_APPLICATION_ID+IN+%28900116%29", query[0])
        run = self.last_run()
        self.assertEqual(run["status"], "ok")
        self.assertEqual(run["source"], "swfwmd:live")
        self.assertEqual(run["docs_seen"], 2)  # geo features seen

    def test_robots_disallow_blocks_before_query(self):
        collector = SWFWMDCollector(
            conn=self.conn, min_interval=0,
            opener=self.make_opener(
                robots=b"User-agent: *\nDisallow: /arcgis12/\n"))
        with self.assertRaises(CollectorError) as ctx:
            collector.fetch_permit_index([900116])
        self.assertIn("robots.txt", str(ctx.exception))
        self.assertFalse(any("/query?" in u for u in self.fetched))
        self.assertEqual(self.last_run()["status"], "failed")

    def test_robots_403_means_disallow_all(self):
        err = urllib.error.HTTPError(
            "https://www25.swfwmd.state.fl.us/robots.txt", 403,
            "Forbidden", hdrs=None, fp=None)
        collector = SWFWMDCollector(
            conn=self.conn, min_interval=0,
            opener=self.make_opener(robots=err))
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index([900116])
        self.assertFalse(any("/query?" in u for u in self.fetched))

    def test_empty_features_is_failure_not_no_activity(self):
        collector = SWFWMDCollector(
            conn=self.conn, min_interval=0,
            opener=self.make_opener(payload={"features": []}))
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index([1002324])
        self.assertEqual(self.last_run()["status"], "failed")

    def test_backend_unavailable_payload_is_visible_failure(self):
        # Observed live from Node-3 egress 2026-12-14 ~00:02 ET
        # (outside the 06:00-22:00 service window).
        collector = SWFWMDCollector(
            conn=self.conn, min_interval=0,
            opener=self.make_opener(payload={
                "status": "error",
                "messages": ["Could not access any server machines. "
                             "Please contact your system "
                             "administrator."]}))
        with self.assertRaises(CollectorError) as ctx:
            collector.fetch_permit_index([900116])
        self.assertIn("backend unavailable", str(ctx.exception))
        self.assertEqual(self.last_run()["status"], "failed")

    def test_non_integer_id_refused_before_any_fetch(self):
        collector = SWFWMDCollector(
            conn=self.conn, min_interval=0,
            opener=self.make_opener())
        with self.assertRaises(CollectorError):
            collector.fetch_permit_index(["900116 OR 1=1"])
        self.assertEqual(self.fetched, [])


if __name__ == "__main__":
    unittest.main()
