from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = json.loads((ROOT / "config" / "authority-source-catalog.json").read_text(encoding="utf-8"))
RIGHTS = json.loads((ROOT / "config" / "source-rights.json").read_text(encoding="utf-8"))
MATRIX = json.loads((ROOT / "config" / "florida-environmental-evidence-matrix.json").read_text(encoding="utf-8"))
AUTHORITIES = json.loads((ROOT / "config" / "florida-authority-source-registry.json").read_text(encoding="utf-8"))


class ExternalResourceSourceContractTests(unittest.TestCase):
    def test_noaa_coops_data_and_metadata_apis_are_separate(self):
        catalog = {item["id"]: item for item in CATALOG["sources"]}
        rights = {item["id"]: item for item in RIGHTS["sources"]}
        matrix = {item["id"]: item for item in MATRIX["sources"]}
        authority_ids = {item["id"] for item in AUTHORITIES["authorities"]}

        data_id = "noaa-coops-data-api"
        metadata_id = "noaa-coops-metadata-api"
        self.assertIn(data_id, catalog)
        self.assertIn(metadata_id, catalog)
        self.assertNotEqual(catalog[data_id]["source_url"], catalog[metadata_id]["source_url"])
        self.assertEqual(catalog[data_id]["authority_id"], "noaa-nos-coops")
        self.assertEqual(catalog[metadata_id]["authority_id"], "noaa-nos-coops")
        self.assertIn("noaa-nos-coops", authority_ids)
        self.assertIn("noaa-coops-data-api", rights)
        self.assertIn("noaa-coops-metadata-api", rights)
        self.assertEqual(rights[data_id]["decision"], "BLOCKED_PENDING_REVIEW")
        self.assertEqual(rights[metadata_id]["decision"], "BLOCKED_PENDING_REVIEW")
        self.assertEqual(matrix[data_id]["rights_status"], "blocked_pending_review")
        self.assertEqual(matrix[metadata_id]["rights_status"], "blocked_pending_review")

    def test_noaa_data_api_preserves_observation_semantics(self):
        item = next(x for x in MATRIX["sources"] if x["id"] == "noaa-coops-data-api")
        constraints = " ".join(item["interface_constraints"]).lower()
        exclusions = " ".join(item["known_exclusions"]).lower()
        self.assertIn("datum", constraints)
        self.assertIn("preliminary", constraints)
        self.assertIn("prediction", exclusions)
        self.assertIn("10-second", constraints)

    def test_noaa_metadata_api_owns_station_and_datum_metadata(self):
        item = next(x for x in MATRIX["sources"] if x["id"] == "noaa-coops-metadata-api")
        classes = " ".join(item["record_classes"]).lower()
        constraints = " ".join(item["interface_constraints"]).lower()
        self.assertIn("datums", classes)
        self.assertIn("sensors", classes)
        self.assertIn("benchmarks", classes)
        self.assertIn("metadata api", constraints)

    def test_usgs_legacy_migration_is_explicit(self):
        item = next(x for x in MATRIX["sources"] if x["id"] == "usgs-water-data-apis")
        constraints = " ".join(item["interface_constraints"])
        self.assertIn("2027-02-22", constraints)
        self.assertIn("latest-continuous", constraints)
        self.assertEqual(item["rights_status"], "blocked_pending_review")

    def test_noaa_coops_derived_product_api_is_separate_and_blocked(self):
        source_id = "noaa-coops-derived-product-api"
        catalog = {item["id"]: item for item in CATALOG["sources"]}
        rights = {item["id"]: item for item in RIGHTS["sources"]}
        matrix = {item["id"]: item for item in MATRIX["sources"]}
        self.assertIn(source_id, catalog)
        self.assertIn(source_id, rights)
        self.assertIn(source_id, matrix)
        self.assertEqual(catalog[source_id]["authority_id"], "noaa-nos-coops")
        self.assertEqual(rights[source_id]["decision"], "BLOCKED_PENDING_REVIEW")
        self.assertEqual(matrix[source_id]["rights_status"], "blocked_pending_review")
        self.assertNotEqual(catalog[source_id]["source_url"], catalog["noaa-coops-data-api"]["source_url"])
        self.assertNotEqual(catalog[source_id]["source_url"], catalog["noaa-coops-metadata-api"]["source_url"])

    def test_noaa_derived_products_preserve_projection_and_trend_semantics(self):
        item = next(x for x in MATRIX["sources"] if x["id"] == "noaa-coops-derived-product-api")
        classes = " ".join(item["record_classes"]).lower()
        constraints = " ".join(item["interface_constraints"]).lower()
        exclusions = " ".join(item["known_exclusions"]).lower()
        self.assertIn("sea-level trend", classes)
        self.assertIn("projection", classes)
        self.assertIn("not raw", constraints)
        self.assertIn("scenario", constraints)
        self.assertIn("deterministic parcel-level", exclusions)


if __name__ == "__main__":
    unittest.main()
