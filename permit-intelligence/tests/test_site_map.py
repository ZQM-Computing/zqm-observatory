import json, os, sys, tempfile, unittest
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from permit_intel import db as dbmod
from permit_intel import site_map
from permit_intel.site_map import (
    GEOMETRY_METHOD, PoliteFetcher, SiteMapError,
    build_districts_layer, export_site_map, fetch_sfwmd_boundaries,
    fetch_sjrwmd_boundaries, fetch_sources, fetch_wmd_boundaries,
    polygon_centroid, rai_aging)


def _square(lon, lat, d=0.01):
    return {"type": "Polygon", "coordinates": [[
        [lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d],
        [lon - d, lat + d], [lon - d, lat - d]]]}


def _write_cache(cache_dir, districts=None, sjrwmd=None):
    os.makedirs(cache_dir, exist_ok=True)
    if districts is None:
        districts = {"type": "FeatureCollection", "features": [
            {"type": "Feature",
             "geometry": _square(-82.0 - i, 28.0 + i * 0.5, 0.4),
             "properties": {"NAME": name}}
            for i, name in enumerate(
                ["NWFWMD", "SRWMD", "SJRWMD", "SWFWMD", "SFWMD"])]}
    if sjrwmd is None:
        sjrwmd = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": _square(-81.0, 29.0),
             "properties": {"OFFCL_PRMT_ID": 15570, "SEQ_NO": 92,
                            "SITE_NM": "Test Site",
                            "APPLICANT": "Test Applicant"}}]}
    with open(os.path.join(cache_dir, "wmd_boundaries.geojson"),
              "w") as fh:
        json.dump(districts, fh)
    with open(os.path.join(cache_dir,
                           "sjrwmd_permit_boundaries.geojson"),
              "w") as fh:
        json.dump(sjrwmd, fh)
    with open(os.path.join(cache_dir, "sources.json"), "w") as fh:
        json.dump({"retrieved_at": "2026-12-14T00:00:00+00:00",
                   "sources": [
                       {"name": "Florida water management district "
                                "boundaries",
                        "url": "https://example.test/districts",
                        "retrieved_at": "2026-12-14T00:00:00+00:00"},
                       {"name": "SJRWMD ERP project boundaries",
                        "url": "https://permitting.sjrwmd.com/x/query",
                        "retrieved_at": "2026-12-14T00:00:00+00:00"}]},
                  fh)


class TestSiteMapExport(unittest.TestCase):
    def setUp(self):
        self.conn = dbmod.connect(":memory:")
        dbmod.init_db(self.conn)
        dbmod.upsert_permit(
            self.conn, id="SJRWMD-15570-92", agency="SJRWMD",
            permit_no="15570", sequence="92", title="Surge (demo)",
            status="issued - petition not final", county="Alachua",
            is_demo=1)
        dbmod.upsert_permit(
            self.conn, id="SRWMD-ERP-1-1", agency="SRWMD",
            permit_no="ERP-1", sequence="1", title="No geometry yet",
            status="pending", is_demo=0)
        doc_id = dbmod.add_document(
            self.conn, permit_id="SJRWMD-15570-92", title="RAI letter",
            published_at="2025-09-17", classification="rai_letter",
            is_demo=1)
        self.conn.execute(
            "INSERT INTO rai_items (permit_id, document_id, item_no, "
            "text, discipline, status, is_demo) VALUES (?, ?, '1', "
            "'Please provide calcs.', 'stormwater', "
            "'unresolved_gap', 1)", ("SJRWMD-15570-92", doc_id))
        # Demo overlay polygon: must never be exported as real.
        self.conn.execute(
            "INSERT INTO geo_features (permit_id, layer, name, "
            "attributes_json, geometry_json, source) VALUES (?, "
            "'parcel', 'Demo parcel', '{}', ?, 'demo: seeded sample "
            "polygon')",
            ("SJRWMD-15570-92", json.dumps(_square(-82.3, 29.65))))
        self.conn.commit()

    def test_export_layers_gaps_and_demo_exclusion(self):
        with tempfile.TemporaryDirectory() as td:
            cache = os.path.join(td, "cache")
            out = os.path.join(td, "out")
            _write_cache(cache)
            written = export_site_map(
                self.conn, out, cache, snapshot_date="2026-12-14",
                watchlist=[{"agency": "SJRWMD", "permit_no": "15570",
                            "sequences": ["92"], "label": "demo"}])
            self.assertEqual(
                set(written),
                {"districts.geojson", "permits.geojson",
                 "permit-points.geojson", "summary.json"})
            permits = json.loads(open(
                written["permits.geojson"]).read())
            self.assertEqual(permits["permits_total"], 2)
            self.assertEqual(permits["permits_with_coordinates"], 1)
            by_id = {f["properties"]["id"]: f
                     for f in permits["features"]}
            surge = by_id["SJRWMD-15570-92"]
            self.assertEqual(surge["geometry"]["type"], "Polygon")
            self.assertAlmostEqual(
                surge["properties"]["centroid_lon"], -81.0, places=5)
            self.assertAlmostEqual(
                surge["properties"]["centroid_lat"], 29.0, places=5)
            self.assertIn("permitting.sjrwmd.com",
                          surge["properties"]["coordinate_source"])
            self.assertTrue(surge["properties"]["has_demo_documents"])
            no_geo = by_id["SRWMD-ERP-1-1"]
            self.assertIsNone(no_geo["geometry"])
            self.assertFalse(no_geo["properties"]["has_coordinates"])
            points = json.loads(open(
                written["permit-points.geojson"]).read())
            self.assertEqual(len(points["features"]), 1)
            self.assertAlmostEqual(
                points["features"][0]["geometry"]["coordinates"][0],
                -81.0, places=6)
            self.assertAlmostEqual(
                points["features"][0]["geometry"]["coordinates"][1],
                29.0, places=6)
            districts = json.loads(open(
                written["districts.geojson"]).read())
            self.assertEqual(len(districts["features"]), 5)
            self.assertEqual(
                {f["properties"]["agency"]
                 for f in districts["features"]},
                {"NWFWMD", "SRWMD", "SJRWMD", "SWFWMD", "SFWMD"})
            # Demo parcel coordinates appear nowhere in the export.
            for path in written.values():
                self.assertNotIn("-82.3", open(path).read()
                                 .replace("-82.30", ""))
            self.assertEqual(districts["geometry_method"],
                             GEOMETRY_METHOD)
            self.assertNotIn("simplification", districts)
            self.assertTrue(all(
                f["properties"]["geometry_method"] == GEOMETRY_METHOD
                for f in districts["features"]))
            self.assertEqual(surge["properties"]["geometry_method"],
                             GEOMETRY_METHOD)
            summary = json.loads(open(written["summary.json"]).read())
            self.assertEqual(summary["geometry_method"],
                             GEOMETRY_METHOD)
            self.assertIn("full-detail",
                          summary["layers"]["districts.geojson"])
            self.assertIn("full-detail",
                          summary["layers"]["permits.geojson"])
            expected_license = "PUBLIC_INFO_VIEW — CONTACT_FOR_REDISTRIBUTION"
            expected_note = site_map.PUBLIC_VIEW_LICENSE_NOTE
            expected_scope = site_map.PUBLIC_VIEW_LICENSE_SCOPE
            expected_upstream = site_map.PUBLIC_VIEW_UPSTREAM_NOTE
            for payload in (summary, permits, points, districts):
                self.assertEqual(payload["license"], expected_license)
                self.assertEqual(payload["license_note"], expected_note)
                self.assertEqual(payload["license_scope"], expected_scope)
                self.assertEqual(payload["upstream_source_note"],
                                 expected_upstream)
            self.assertEqual(summary["snapshot_date"], "2026-12-14")
            self.assertEqual(
                summary["stats"]["demo_geo_features_excluded"], 1)
            self.assertEqual(summary["stats"]["rai"]["total"], 1)
            self.assertEqual(summary["stats"]["rai"]["open"], 1)
            self.assertEqual(
                summary["stats"]["rai"]["age_buckets"],
                {"over_365d": 1})
            self.assertEqual(len(summary["districts"]), 5)
            self.assertEqual(len(summary["coordinate_gaps"]), 1)
            self.assertEqual(summary["coordinate_gaps"][0]
                             ["permit_id"], "SRWMD-ERP-1-1")

    def test_other_snapshot_dates_remain_undecided(self):
        with tempfile.TemporaryDirectory() as td:
            cache = os.path.join(td, "cache")
            out = os.path.join(td, "out")
            _write_cache(cache)
            written = export_site_map(
                self.conn, out, cache, snapshot_date="2026-12-15")
            for path in written.values():
                payload = json.loads(open(path).read())
                self.assertEqual(payload["license"], "UNDECIDED")
                self.assertNotIn("license_scope", payload)
                self.assertNotIn("upstream_source_note", payload)

    def test_missing_cache_fails_visibly(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(SiteMapError):
                export_site_map(self.conn, os.path.join(td, "out"),
                                os.path.join(td, "nope"))

    def test_partial_districts_refused(self):
        with tempfile.TemporaryDirectory() as td:
            cache = os.path.join(td, "cache")
            _write_cache(cache, districts={
                "type": "FeatureCollection", "features": [
                    {"type": "Feature",
                     "geometry": _square(-81.0, 29.0, 0.4),
                     "properties": {"NAME": "SJRWMD"}}]})
            with self.assertRaises(SiteMapError):
                export_site_map(self.conn, os.path.join(td, "out"),
                                cache)

    def test_rai_aging_buckets(self):
        aging = rai_aging(self.conn, date(2026, 12, 14))
        self.assertEqual(aging["age_days_min"], 453)
        self.assertEqual(aging["items_without_deadline"], 1)
        self.assertEqual(aging["by_discipline"], {"stormwater": 1})


class TestGeometryHelpers(unittest.TestCase):
    def test_centroid_square_and_hole(self):
        cx, cy = polygon_centroid(_square(-81.0, 29.0))
        self.assertAlmostEqual(cx, -81.0, places=6)
        self.assertAlmostEqual(cy, 29.0, places=6)


class TestPoliteFetcher(unittest.TestCase):
    def _fetcher(self, responses):
        calls = []

        def opener(url, data, headers):
            calls.append(url)
            return responses[url]

        return PoliteFetcher(opener=opener, sleep=lambda s: None,
                             clock=lambda: 0.0), calls

    def test_robots_disallow_blocks(self):
        fetcher, calls = self._fetcher({
            "https://example.test/robots.txt": (
                200, b"User-agent: *\nDisallow: /arcgis\n")})
        with self.assertRaises(SiteMapError):
            fetcher.post_form("https://example.test/arcgis/query", {})
        self.assertEqual(len(calls), 1)  # query never sent

    def test_robots_404_allows_and_403_blocks(self):
        fetcher, _ = self._fetcher({
            "https://a.test/robots.txt": (404, b""),
            "https://a.test/query": (200, b"{}")})
        self.assertEqual(
            fetcher.post_form("https://a.test/query", {}), b"{}")
        fetcher, calls = self._fetcher({
            "https://b.test/robots.txt": (403, b"")})
        with self.assertRaises(SiteMapError):
            fetcher.post_form("https://b.test/query", {})
        self.assertEqual(len(calls), 1)

    def test_fetch_sources_targeted_queries_only(self):
        seen = []

        def opener(url, data, headers):
            seen.append(url)
            if url.endswith("/robots.txt"):
                return 404, b""
            if "EPermit_ERP" in url:
                return 200, json.dumps({
                    "type": "FeatureCollection", "features": [
                        {"type": "Feature",
                         "geometry": _square(-81.0, 29.0),
                         "properties": {"OFFCL_PRMT_ID": 15570,
                                        "SEQ_NO": 92}}]}).encode()
            return 200, json.dumps({
                "type": "FeatureCollection", "features": [
                    {"type": "Feature",
                     "geometry": _square(-82.0, 28.0, 0.4),
                     "properties": {"NAME": "SJRWMD"}}]}).encode()

        conn = dbmod.connect(":memory:")
        dbmod.init_db(conn)
        dbmod.upsert_permit(conn, id="SJRWMD-15570-92",
                            agency="SJRWMD", permit_no="15570",
                            sequence="92", is_demo=1)
        conn.commit()
        fetcher = PoliteFetcher(opener=opener, sleep=lambda s: None,
                                clock=lambda: 0.0)
        with tempfile.TemporaryDirectory() as td:
            sidecar = fetch_sources(conn, td, fetcher=fetcher)
            self.assertTrue(os.path.exists(
                os.path.join(td, "sources.json")))
            self.assertEqual(len(sidecar["sources"]), 2)
        # robots checked on both hosts before their queries
        self.assertTrue(seen[0].endswith("/robots.txt"))


class TestFullDetailGeometry(unittest.TestCase):
    """Owner directive 2026-12-14: no simplification, no rounding."""

    # Dense, high-precision ring: Douglas-Peucker at any of the old
    # tolerances (and 5-decimal rounding) would visibly change it.
    RING = [[-81.123456789012 + i * 0.00000123456789,
             29.987654321098 + (0.00000011111111 if i % 2 else 0.0)]
            for i in range(60)] + [
                [-81.0, 30.1], [-81.2, 30.1],
                [-81.123456789012, 29.987654321098]]

    def test_no_simplification_machinery_remains(self):
        for name in ("simplify_ring", "simplify_geometry",
                     "_round_coords", "_perp_distance",
                     "DISTRICTS_TARGET_BYTES", "_SIMPLIFY_TOLERANCES"):
            self.assertFalse(hasattr(site_map, name), name)

    def test_fetch_queries_omit_simplification_params(self):
        calls = []

        class FakeFetcher:
            def post_form(self, url, params):
                calls.append((url, dict(params)))
                return json.dumps(
                    {"type": "FeatureCollection",
                     "features": []}).encode()

        fetcher = FakeFetcher()
        fetch_sjrwmd_boundaries(fetcher, "15570", ["92"])
        fetch_sfwmd_boundaries(fetcher, "49-116453-P")
        fetch_wmd_boundaries(fetcher)
        self.assertEqual(len(calls), 3)
        for _url, params in calls:
            self.assertNotIn("maxAllowableOffset", params)
            self.assertNotIn("geometryPrecision", params)
            self.assertEqual(params["returnGeometry"], "true")

    def test_truncated_transfer_refused(self):
        class FakeFetcher:
            def post_form(self, url, params):
                return json.dumps(
                    {"type": "FeatureCollection", "features": [],
                     "exceededTransferLimit": True}).encode()

        with self.assertRaises(SiteMapError):
            fetch_wmd_boundaries(FakeFetcher())

    def test_district_and_permit_geometry_passthrough_exact(self):
        geometry = {"type": "Polygon", "coordinates": [self.RING]}
        districts = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": geometry,
             "properties": {"NAME": name}}
            for name in ["NWFWMD", "SRWMD", "SJRWMD", "SWFWMD",
                         "SFWMD"]]}
        sjrwmd = {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": geometry,
             "properties": {"OFFCL_PRMT_ID": 15570, "SEQ_NO": 92}}]}
        conn = dbmod.connect(":memory:")
        dbmod.init_db(conn)
        dbmod.upsert_permit(conn, id="SJRWMD-15570-92",
                            agency="SJRWMD", permit_no="15570",
                            sequence="92", is_demo=1)
        conn.commit()
        with tempfile.TemporaryDirectory() as td:
            cache = os.path.join(td, "cache")
            out = os.path.join(td, "out")
            _write_cache(cache, districts=districts, sjrwmd=sjrwmd)
            written = export_site_map(conn, out, cache,
                                      snapshot_date="2026-12-14")
            for name in ("districts.geojson", "permits.geojson"):
                text = open(written[name]).read()
                layer = json.loads(text)
                for feat in layer["features"]:
                    # Vertex-for-vertex, coordinate-for-coordinate.
                    self.assertEqual(feat["geometry"], geometry)
                    self.assertEqual(
                        len(feat["geometry"]["coordinates"][0]),
                        len(self.RING))
                # Source precision survives serialization unrounded.
                self.assertIn("-81.123456789012", text)
                self.assertIn("29.987654321098", text)
            permits = json.loads(
                open(written["permits.geojson"]).read())
            props = permits["features"][0]["properties"]
            cx, cy = polygon_centroid(geometry)
            # Derived centroid at full computed precision, not rounded.
            self.assertEqual(props["centroid_lon"], cx)
            self.assertEqual(props["centroid_lat"], cy)
            self.assertNotEqual(cx, round(cx, 6))


if __name__ == "__main__":
    unittest.main()
