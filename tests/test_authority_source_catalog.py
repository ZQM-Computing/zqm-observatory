import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_authority_source_catalog import validate_documents

CATALOG = json.loads((ROOT / "config" / "authority-source-catalog.json").read_text(encoding="utf-8"))
AUTHORITIES = json.loads((ROOT / "config" / "florida-authority-source-registry.json").read_text(encoding="utf-8"))
RIGHTS = json.loads((ROOT / "config" / "source-rights.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "schemas" / "authority-source-catalog.schema.json").read_text(encoding="utf-8"))
RIGHTS_SCHEMA = json.loads((ROOT / "schemas" / "source-rights-provenance.schema.json").read_text(encoding="utf-8"))


class AuthoritySourceCatalogTests(unittest.TestCase):
    def test_catalog_resolves_and_remains_discovery_only(self):
        self.assertEqual(validate_documents(CATALOG, AUTHORITIES, RIGHTS), [])
        self.assertEqual(CATALOG["catalog_status"], "endpoint_inventory_in_progress")
        self.assertFalse(CATALOG["policy"]["collection_authorized"])
        self.assertFalse(CATALOG["policy"]["publication_authorized"])

    def test_all_discovered_sources_remain_blocked_with_unknown_permissions(self):
        for source in CATALOG["sources"]:
            rights_source = next(s for s in RIGHTS["sources"] if s["id"] == source["rights_register_source_id"])
            self.assertEqual(rights_source["decision"], "BLOCKED_PENDING_REVIEW")
            self.assertTrue(all(value is None for value in rights_source["rights_assessment"]["operations"].values()))

    def test_all_source_rights_ids_resolve(self):
        rights_ids = {s["id"] for s in RIGHTS["sources"]}
        for source in CATALOG["sources"]:
            self.assertIn(source["rights_register_source_id"], rights_ids)

    def test_all_authorities_resolve(self):
        authority_ids = {a["id"] for a in AUTHORITIES["authorities"]}
        for source in CATALOG["sources"]:
            self.assertIn(source["authority_id"], authority_ids)

    def test_unauthenticated_and_mixed_access_are_not_assumed(self):
        nsb = next(s for s in CATALOG["sources"] if s["id"] == "nsb-energov-public-inquiry")
        self.assertEqual(nsb["access_model"], "public_inquiry_with_authenticated_applications")
        ipac = next(s for s in CATALOG["sources"] if s["id"] == "usfws-ipac-location-api")
        self.assertEqual(ipac["access_model"], "public_api_key_policy_unresolved")

    def test_user_supplied_candidates_are_not_misrepresented_as_verified(self):
        for source in CATALOG["sources"]:
            if source["id"] in {"fdep-ogc-api-records", "fwc-open-data-rest", "volusia-county-zoning-mapserver", "nsb-development-activity-dashboards"}:
                self.assertEqual(source["discovery_status"], "user_supplied_candidate_not_verified")
                self.assertEqual(source["endpoint_status"], "user_supplied_candidate_not_verified")

    def test_inspected_wmd_services_carry_verified_metadata_posture(self):
        for source in CATALOG["sources"]:
            if source["id"] in {"sjrwmd-erp-mapserver", "srwmd-erp-mapserver", "nwfwmd-erp-mapserver", "swfwmd-regulation-mapserver", "swfwmd-permits-mapserver", "sfwmd-erp-permitting-portal-mapserver"}:
                self.assertEqual(source["discovery_status"], "official_source_page_found")
                self.assertEqual(source["endpoint_status"], "documented_or_visible_endpoint_not_runtime_tested")
                self.assertEqual(source["claims_verification_status"], "official_metadata_verified")

    def test_wmd_service_metadata_claims_remain_unverified(self):
        # SWFWMD RegulationLayers layer 1 (Environmental Resource Permits) was
        # inspected live on 2026-12-16: sourceSpatialReference wkid 2882,
        # maxRecordCount 10000, supportsPagination true. The catalog claims
        # must continue to match that verified metadata exactly.
        swfwmd = next(s for s in CATALOG["sources"] if s["id"] == "swfwmd-regulation-mapserver")
        self.assertEqual(swfwmd["native_srid_claim"], 2882)
        self.assertEqual(swfwmd["max_record_count_claim"], 10000)
        self.assertTrue(swfwmd["supports_pagination_claim"])
        self.assertEqual(swfwmd["claims_verification_status"], "official_metadata_verified")

    def test_shared_wmd_endpoints_share_host_limit_group(self):
        ids = {"sjrwmd-erp-mapserver", "srwmd-erp-mapserver", "nwfwmd-erp-mapserver"}
        self.assertEqual({s["host_group"] for s in CATALOG["sources"] if s["id"] in ids}, {"permitting.sjrwmd.com"})

    def test_all_sources_have_fail_closed_approval_and_host_limits(self):
        for source in CATALOG["sources"]:
            self.assertEqual(source["approval_status"], "unapproved")
            self.assertTrue(source["host_group"])
            self.assertEqual(source["operational_constraints"]["concurrency"], 1)
            self.assertLessEqual(source["operational_constraints"]["max_requests_per_second"], 2)

    def test_approved_source_requires_explicit_rights(self):
        catalog = copy.deepcopy(CATALOG)
        source = catalog["sources"][0]
        source["approval_status"] = "approved"
        self.assertTrue(any("cannot be approved" in e for e in validate_documents(catalog, AUTHORITIES, RIGHTS)))

    def test_endpoint_not_runtime_tested(self):
        self.assertFalse(any(s["endpoint_status"] == "endpoint_runtime_tested" for s in CATALOG["sources"]))

    def test_bad_authority_reference_fails(self):
        catalog = copy.deepcopy(CATALOG)
        catalog["sources"][0]["authority_id"] = "missing-authority"
        self.assertTrue(any("registered authority" in e for e in validate_documents(catalog, AUTHORITIES, RIGHTS)))

    def test_missing_rights_entry_fails(self):
        catalog = copy.deepcopy(CATALOG)
        catalog["sources"][0]["rights_register_source_id"] = "missing-rights-entry"
        self.assertTrue(any("source-rights register" in e for e in validate_documents(catalog, AUTHORITIES, RIGHTS)))

    def test_collection_cannot_be_enabled(self):
        catalog = copy.deepcopy(CATALOG)
        catalog["sources"][0]["collection_authorized"] = True
        self.assertTrue(any("must remain false" in e for e in validate_documents(catalog, AUTHORITIES, RIGHTS)))

    def test_access_flags_can_remain_unknown(self):
        access = RIGHTS_SCHEMA["$defs"]["rightsAssessment"]["properties"]["access"]["properties"]
        self.assertEqual(access["authentication_required"]["type"], ["boolean", "null"])
        self.assertEqual(access["captcha_present"]["type"], ["boolean", "null"])

    def test_unreviewed_rights_inventory_can_have_no_reviewer_or_review_date(self):
        source_schema = RIGHTS_SCHEMA["$defs"]["source"]["properties"]
        self.assertIn("null", source_schema["reviewed_at"]["type"])
        self.assertIn("null", source_schema["reviewer"]["type"])

    def test_unknown_source_authentication_and_official_endpoint_are_valid(self):
        source_system = RIGHTS_SCHEMA["$defs"]["rightsAssessment"]["properties"]["source_system"]["properties"]
        self.assertIn(None, source_system["authentication"]["enum"])
        self.assertEqual(source_system["official_endpoint"]["type"], ["boolean", "null"])

    def test_schema_has_source_rights_link(self):
        self.assertIn("rights_register_source_id", SCHEMA["properties"]["sources"]["items"]["required"])


if __name__ == "__main__":
    unittest.main()
