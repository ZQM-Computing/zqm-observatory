from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_florida_authority_registry import (  # noqa: E402
    coverage_summary,
    load_registry,
    validate_registry,
)


class FloridaAuthorityRegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = load_registry()

    def test_checked_in_registry_is_structurally_valid(self):
        self.assertEqual(validate_registry(self.registry), [])

    def test_registry_does_not_claim_statewide_completeness(self):
        self.assertEqual(self.registry["scope"]["completeness_claim"], "none")
        self.assertFalse(coverage_summary(self.registry)["statewide_completeness_claimed"])

    def test_all_source_operations_remain_unknown(self):
        for source in self.registry["source_systems"]:
            self.assertEqual(source["rights_state"], "unknown")
            self.assertTrue(all(value == "unknown" for value in source["operation_rights"].values()))

    def test_missing_source_id_is_rejected(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"][0].pop("id")
        self.assertTrue(any("source at index 0: id is required" in error for error in validate_registry(data)))

    def test_blank_source_id_is_rejected(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"][0]["id"] = "  "
        self.assertTrue(any("source at index 0: id is required" in error for error in validate_registry(data)))

    def test_malformed_source_entry_returns_validation_errors_not_traceback(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"].append("not-an-object")
        errors = validate_registry(data)
        summary = coverage_summary(data)
        self.assertTrue(any("each source_system must be an object" in error for error in errors))
        self.assertEqual(summary["source_system_count"], len(data["source_systems"]))
        self.assertEqual(sum(summary["integration_states"].values()), len(self.registry["source_systems"]))

    def test_malformed_source_object_with_missing_states_is_summarized_safely(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"].append({"id": "incomplete-source"})
        summary = coverage_summary(data)
        self.assertEqual(summary["source_system_count"], len(data["source_systems"]))
        self.assertEqual(summary["integration_states"]["<missing>"], 1)

    def test_fdep_arcgis_source_records_scope_exclusions_and_unknown_rights(self):
        source = next(item for item in self.registry["source_systems"] if item["id"] == "fdep-erp-arcgis-feature-layer")
        self.assertEqual(source["integration"], "not_started")
        self.assertEqual(source["coverage"], "unknown")
        self.assertEqual(source["freshness"], "not_measured")
        self.assertTrue(any("DE, EE, ME, and FD-07" in item for item in source["limitations"]))
        self.assertTrue(all(value == "unknown" for value in source["operation_rights"].values()))

    def test_sjrwmd_native_sources_keep_coverage_and_rights_unverified(self):
        sources = {item["id"]: item for item in self.registry["source_systems"]}
        search = sources["sjrwmd-public-permit-search"]
        feature = sources["sjrwmd-erp-arcgis-feature-service"]
        self.assertTrue(any("may not be suitable for other purposes" in item for item in search["limitations"]))
        self.assertTrue(any("only where they have also been processed through SJRWMD E-Reg" in item for item in feature["limitations"]))
        for source in (search, feature):
            self.assertEqual(source["coverage"], "unknown")
            self.assertEqual(source["parity"], "not_measured")
            self.assertTrue(all(value == "unknown" for value in source["operation_rights"].values()))

    def test_ostds_marion_assignment_is_reconciled_to_dep(self):
        authorities = {item["id"]: item for item in self.registry["authorities"]}
        sources = {item["id"]: item for item in self.registry["source_systems"]}
        self.assertIn("Marion", authorities["fdep"]["notes"])
        self.assertIn("17", sources["fdep-ostds-phase1"]["limitations"][0])
        self.assertIn("Marion", sources["fdoH-ostds-county-health-departments"]["limitations"][1])
        self.assertIn("marion.floridahealth.gov", sources["fdep-ostds-phase1"]["evidence_urls"][-1])

    def test_fdep_pending_layer_is_distinct_from_currently_permitted(self):
        sources = {item["id"]: item for item in self.registry["source_systems"]}
        pending = sources["fdep-erp-arcgis-pending-layer"]
        current = sources["fdep-erp-arcgis-feature-layer"]
        self.assertIn("/MapServer/1", pending["url"])
        self.assertIn("/MapServer/2", current["url"])
        self.assertEqual(pending["coverage"], "unknown")
        self.assertEqual(pending["parity"], "not_measured")
        self.assertTrue(all(value == "unknown" for value in pending["operation_rights"].values()))

    def test_sjrwmd_cup_station_layer_is_not_counted_as_permit_denominator(self):
        source = next(item for item in self.registry["source_systems"] if item["id"] == "sjrwmd-cup-stations-feature-service")
        self.assertTrue(any("Do not count station features as permits" in item for item in source["limitations"]))
        self.assertEqual(source["coverage"], "unknown")
        self.assertTrue(all(value == "unknown" for value in source["operation_rights"].values()))

    def test_srwmd_erp_schema_overlap_is_not_treated_as_shared_identity(self):
        source = next(item for item in self.registry["source_systems"] if item["id"] == "srwmd-erp-arcgis-feature-service")
        self.assertTrue(any("Similar field names do not establish shared identifier semantics" in item for item in source["limitations"]))
        self.assertEqual(source["coverage"], "unknown")
        self.assertEqual(source["parity"], "not_measured")
        self.assertTrue(all(value == "unknown" for value in source["operation_rights"].values()))

    def test_fdep_open_data_erp_layers_keep_distinct_program_and_lifecycle_scope(self):
        sources = {item["id"]: item for item in self.registry["source_systems"]}
        spgp = sources["fdep-open-data-erp-spgp-layer"]
        issued = sources["fdep-open-data-erp-issued-2007-layer"]
        pa = sources["fdep-open-data-erp-pa-layer"]
        self.assertTrue(spgp["url"].endswith("/MapServer/0"))
        self.assertTrue(issued["url"].endswith("/MapServer/1"))
        self.assertTrue(pa["url"].endswith("/MapServer/3"))
        self.assertTrue(any("joint-authority" in item for item in spgp["limitations"]))
        self.assertTrue(any("DE, EE, ME, and FD-07" in item for item in issued["limitations"]))
        self.assertTrue(any("APP_NO" in item for item in pa["limitations"]))
        for source in (spgp, issued, pa):
            self.assertEqual(source["coverage"], "unknown")
            self.assertEqual(source["parity"], "not_measured")
            self.assertTrue(all(value == "unknown" for value in source["operation_rights"].values()))

    def test_environmental_context_datasets_preserve_regulatory_and_vintage_caveats(self):
        contexts = {item["id"]: item for item in self.registry["context_sources"]}
        nwi = contexts["usfws-national-wetlands-inventory"]
        impaired = contexts["fdep-impaired-waters-tmdl"]
        hydro = contexts["usgs-3d-hydrography-program"]
        self.assertTrue(any("must not be interpreted as presence, absence, or extent" in item for item in [nwi["notes"]]))
        self.assertTrue(any("not a list of all waters failing standards" in item for item in [impaired["notes"]]))
        self.assertTrue(any("NHD was retired" in item for item in [hydro["notes"]]))
        self.assertTrue(all(item["rights"] == "unknown" for item in contexts.values()))

    def test_duplicate_source_id_is_rejected(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"].append(copy.deepcopy(data["source_systems"][0]))
        self.assertTrue(any("source-system ids must be unique" in error for error in validate_registry(data)))

    def test_unknown_authority_reference_is_rejected(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"][0]["authority_id"] = "not-registered"
        self.assertTrue(any("does not reference" in error for error in validate_registry(data)))

    def test_rights_cannot_be_implicitly_approved(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"][0]["operation_rights"]["raw_redistribution"] = "approved"
        self.assertTrue(any("must remain unknown" in error for error in validate_registry(data)))

    def test_source_freshness_is_not_assumed(self):
        for source in self.registry["source_systems"]:
            self.assertEqual(source["freshness"], "not_measured")

    def test_coverage_summary_is_not_a_permit_count(self):
        summary = coverage_summary(self.registry)
        self.assertEqual(summary["authority_count"], len(self.registry["authorities"]))
        self.assertEqual(summary["source_system_count"], len(self.registry["source_systems"]))
        self.assertIn("not permit counts", summary["note"])


    def test_non_object_registry_root_is_reported_and_summarized_safely(self):
        data = []
        self.assertEqual(validate_registry(data), ["registry root must be an object"])
        summary = coverage_summary(data)
        self.assertEqual(summary["authority_count"], 0)
        self.assertEqual(summary["source_system_count"], 0)
        self.assertEqual(summary["integration_states"], {})

    def test_unhashable_authority_and_source_ids_are_reported_not_raised(self):
        data = copy.deepcopy(self.registry)
        data["authorities"][0]["id"] = {"bad": "id"}
        data["source_systems"][0]["id"] = ["bad", "id"]
        errors = validate_registry(data)
        self.assertTrue(any("authority at index 0: id is required" in error for error in errors))
        self.assertTrue(any("source at index 0: id is required" in error for error in errors))
        self.assertTrue(any("authority_id does not reference" in error for error in errors))

    def test_non_string_authority_reference_is_rejected_safely(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"][0]["authority_id"] = ["fdep"]
        errors = validate_registry(data)
        self.assertTrue(any("authority_id does not reference" in error for error in errors))


    def test_additional_dep_erp_layers_keep_entity_and_coverage_boundaries(self):
        sources = {item["id"]: item for item in self.registry["source_systems"]}
        expected = {
            "fdep-open-data-erp-compliance-enforcement-layer": "/MapServer/4",
            "fdep-open-data-erp-conservation-easements-points-layer": "/MapServer/5",
            "fdep-open-data-erp-site-inspection-status-layer": "/MapServer/6",
            "fdep-open-data-erp-delegation-areas-layer": "/MapServer/7",
        }
        for source_id, suffix in expected.items():
            source = sources[source_id]
            self.assertTrue(source["url"].endswith(suffix))
            self.assertEqual(source["integration"], "not_started")
            self.assertEqual(source["coverage"], "unknown")
            self.assertEqual(source["parity"], "not_measured")
            self.assertEqual(source["freshness"], "not_measured")
            self.assertTrue(all(value == "unknown" for value in source["operation_rights"].values()))
        self.assertTrue(any("not the complete COMET system" in item for item in sources["fdep-open-data-erp-compliance-enforcement-layer"]["limitations"]))
        self.assertTrue(any("Point features are not easement polygons" in item for item in sources["fdep-open-data-erp-conservation-easements-points-layer"]["limitations"]))
        self.assertTrue(any("not a complete inspection-event history" in item for item in sources["fdep-open-data-erp-site-inspection-status-layer"]["limitations"]))
        self.assertTrue(any("published in 2016" in item for item in sources["fdep-open-data-erp-delegation-areas-layer"]["limitations"]))


    def test_unhashable_state_values_are_rejected_and_summary_remains_safe(self):
        data = copy.deepcopy(self.registry)
        data["source_systems"][0]["integration"] = ["not", "a", "state"]
        errors = validate_registry(data)
        self.assertTrue(any("invalid integration state" in error for error in errors))
        summary = coverage_summary(data)
        self.assertEqual(summary["integration_states"]["<invalid>"], 1)


    def test_mapdirect_pa_easement_and_managed_entity_sources_keep_scope_and_privacy_controls(self):
        sources = {item["id"]: item for item in self.registry["source_systems"]}
        pa = sources["fdep-mapdirect-pa-statewide-layer"]
        easements = sources["fdep-mapdirect-erp-conservation-easement-areas-layer"]
        managed = sources["fdep-mapdirect-managed-entities-layer"]
        self.assertTrue(pa["url"].endswith("/MapServer/19"))
        self.assertTrue(easements["url"].endswith("/MapServer/16"))
        self.assertTrue(managed["url"].endswith("/MapServer/18"))
        self.assertTrue(any("broader source candidate" in item for item in pa["limitations"]))
        self.assertTrue(any("Names, company/job-title" in item for item in pa["limitations"]))
        self.assertTrue(any("separate MapDirect Program Support service" in item for item in easements["limitations"]))
        self.assertTrue(any("not a permit or application register" in item for item in managed["limitations"]))
        for source in (pa, easements, managed):
            self.assertEqual(source["integration"], "not_started")
            self.assertEqual(source["coverage"], "unknown")
            self.assertEqual(source["parity"], "not_measured")
            self.assertEqual(source["freshness"], "not_measured")
            self.assertTrue(all(value == "unknown" for value in source["operation_rights"].values()))


    def test_nwfwmd_evidence_uses_official_domain_not_legacy_nwfwm(self):
        authority = next(item for item in self.registry["authorities"]
                         if item["id"] == "nwfwmd")
        source = next(item for item in self.registry["source_systems"]
                      if item["id"] == "nwfwmd-prmtdocs")
        for item in (authority, source):
            urls = item.get("evidence_urls", [])
            self.assertTrue(any("nwfwater.com" in url for url in urls))
            self.assertFalse(any("nwfwm.com" in url for url in urls))


if __name__ == "__main__":
    unittest.main()
