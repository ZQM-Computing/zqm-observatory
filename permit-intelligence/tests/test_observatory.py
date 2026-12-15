import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from permit_intel import db as dbmod
from permit_intel.observatory import (export_geojson_layers, stac_catalog,
                                      intel_digest, write_observatory_products)

class TestObservatory(unittest.TestCase):
    def setUp(self):
        self.conn = dbmod.connect(":memory:")
        dbmod.init_db(self.conn)
        dbmod.upsert_permit(self.conn, id="SJRWMD-1-1", agency="SJRWMD",
            permit_no="1", sequence="1", title="Demo", status="pending",
            county="Volusia", lat=29.0, lon=-81.0, is_demo=1)
        dbmod.add_document(self.conn, permit_id="SJRWMD-1-1",
            title="RAI letter", text="1. Please provide stormwater calcs.",
            classification="rai_letter", is_demo=1)
        dbmod.record_monitor_run(self.conn, source="probe", status="failed",
                                 error="simulated", docs_seen=0)
        self.conn.commit()

    def test_layers(self):
        layers = export_geojson_layers(self.conn)
        self.assertEqual(layers["permits"]["type"], "FeatureCollection")
        f = layers["permits"]["features"][0]
        self.assertEqual(f["geometry"]["coordinates"], [-81.0, 29.0])
        self.assertTrue(f["properties"]["is_demo"])
        self.assertIn("method", f["properties"])

    def test_stac(self):
        cat = stac_catalog(self.conn)
        self.assertEqual(cat["stac_version"], "1.0.0")
        item = cat["items"][0]
        self.assertIn("UNDECIDED", cat["license"])
        self.assertTrue(any(a["observatory:sha256"]
                            for a in item["assets"].values()))

    def test_digest_aggregates_and_failure_visible(self):
        d = intel_digest(self.conn, "2026-12-14")
        self.assertIn("2026-12-14", d)
        self.assertIn("FAILED", d)
        self.assertIn("demo", d.lower())

    def test_write_products(self):
        with tempfile.TemporaryDirectory() as td:
            written = write_observatory_products(self.conn, td)
            self.assertTrue(all(os.path.exists(p) for p in written))
            with open(os.path.join(td, "stac-catalog.json")) as fh:
                json.load(fh)

if __name__ == "__main__":
    unittest.main()
