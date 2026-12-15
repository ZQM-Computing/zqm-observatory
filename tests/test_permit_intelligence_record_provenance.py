"""Offline tests for Permit Intelligence record/document provenance."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_permit_intelligence_record_provenance import validate_manifest


class RecordProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example = json.loads(
            (ROOT / "config" / "permit-intelligence-record-provenance.example.json").read_text(encoding="utf-8")
        )

    def test_example_is_structurally_valid_but_not_publishable(self):
        self.assertEqual(validate_manifest(self.example), [])
        self.assertEqual(self.example["record"]["publication"]["eligibility"], "blocked")

    def test_requires_stable_agency_record_identifier(self):
        data = copy.deepcopy(self.example)
        data["record"]["agency_record_id"] = ""
        self.assertTrue(any("agency_record_id" in e for e in validate_manifest(data)))

    def test_rejects_missing_document_identity(self):
        data = copy.deepcopy(self.example)
        data["record"]["documents"][0]["document_id"] = ""
        self.assertTrue(any("document_id" in e for e in validate_manifest(data)))

    def test_metadata_only_cannot_publish_document_bytes_or_text(self):
        data = copy.deepcopy(self.example)
        data["record"]["exemption_review"] = {
            "status": "cleared", "reviewed_at": "2026-12-15", "evidence": ["review-ticket-1"]
        }
        data["record"]["rights"]["automated_capture"] = {
            "status": "permitted",
            "evidence": [{"reference": "review-ticket-0", "reviewed_at": "2026-12-15", "scope": "metadata"}]
        }
        data["record"]["rights"]["public_display"] = {
            "status": "permitted",
            "evidence": [{"reference": "review-ticket-2", "reviewed_at": "2026-12-15", "scope": "metadata"}]
        }
        data["record"]["documents"][0]["extracted_text_ref"] = "text/permit.txt"
        data["record"]["publication"]["eligibility"] = "metadata_only"
        data["record"]["documents"][0]["extracted_text_ref"] = None
        data["record"]["documents"][0]["publication"]["eligibility"] = "metadata_only"
        data["record"]["documents"][0]["exemption_review"] = {
            "status": "cleared", "reviewed_at": "2026-12-15", "evidence": ["review-ticket-3"]
        }
        data["record"]["documents"][0]["rights"]["automated_capture"] = {
            "status": "permitted", "evidence": [{"reference": "review-ticket-4", "reviewed_at": "2026-12-15", "scope": "document metadata"}]
        }
        data["record"]["documents"][0]["rights"]["public_display"] = {
            "status": "permitted", "evidence": [{"reference": "review-ticket-5", "reviewed_at": "2026-12-15", "scope": "document metadata"}]
        }
        data["record"]["documents"][0]["extracted_text_ref"] = "text/permit.txt"
        self.assertTrue(any("cannot expose bytes or extracted text" in e for e in validate_manifest(data)))

    def test_rights_approval_requires_evidence(self):
        data = copy.deepcopy(self.example)
        data["record"]["rights"]["raw_redistribution"] = {"status": "permitted", "evidence": []}
        self.assertTrue(any("requires evidence" in e for e in validate_manifest(data)))

    def test_complete_publication_requires_all_record_and_document_gates(self):
        data = copy.deepcopy(self.example)
        evidence = [{"reference": "review-ticket", "reviewed_at": "2026-12-15", "scope": "exact item and operation"}]
        permitted = {
            key: {"status": "permitted", "evidence": evidence}
            for key in ("automated_capture", "transformation", "public_display", "raw_redistribution", "derived_redistribution")
        }
        data["record"]["completeness"] = "complete"
        data["record"]["retrieval"]["status"] = "success"
        data["record"]["rights"] = copy.deepcopy(permitted)
        data["record"]["exemption_review"] = {
            "status": "cleared", "reviewed_at": "2026-12-15", "evidence": ["review-ticket"]
        }
        data["record"]["publication"]["eligibility"] = "eligible"
        doc = data["record"]["documents"][0]
        doc["retrieval_status"] = "retrieved"
        doc["retrieved_at"] = "2026-12-15T12:00:00Z"
        doc["bytes_stored"] = True
        doc["sha256"] = "a" * 64
        doc["rights"] = copy.deepcopy(permitted)
        doc["exemption_review"] = {
            "status": "cleared", "reviewed_at": "2026-12-15", "evidence": ["document-review-ticket"]
        }
        doc["publication"]["eligibility"] = "eligible"
        self.assertEqual(validate_manifest(data), [])

    def test_document_rights_approval_requires_its_own_evidence(self):
        data = copy.deepcopy(self.example)
        data["record"]["documents"][0]["rights"]["public_display"] = {
            "status": "permitted", "evidence": []
        }
        errors = validate_manifest(data)
        self.assertTrue(any("record.documents[0].rights.public_display requires evidence" in e for e in errors))

    def test_inaccessible_is_not_publishable(self):
        data = copy.deepcopy(self.example)
        data["record"]["completeness"] = "inaccessible"
        data["record"]["retrieval"]["status"] = "inaccessible"
        data["record"]["publication"]["eligibility"] = "metadata_only"
        self.assertTrue(any("metadata_only completeness" in e for e in validate_manifest(data)))

    def test_mixed_live_demo_claim_must_be_explicit_and_reviewed(self):
        data = copy.deepcopy(self.example)
        data["record"]["provenance_class"] = "live_agency_record"
        data["derived_claims"] = [{
            "claim_id": "claim-1",
            "text": "Illustrative relationship",
            "provenance_class": "derived",
            "evidence": [
                {"record_id": "demo:sjrwmd:example:001", "document_id": None, "provenance_class": "live_agency_record", "field_path": "raw_fields.permit_number"},
                {"record_id": "demo:sjrwmd:example:001", "document_id": "demo:sjrwmd:example:001:document-1", "provenance_class": "demo_fixture", "field_path": "fixture.application"}
            ],
            "mixed_provenance": False,
            "method": "manual illustrative join",
            "confidence": 0.5,
            "review_status": "unreviewed"
        }]
        errors = validate_manifest(data)
        self.assertTrue(any("mixed_provenance must explicitly match" in e for e in errors))
        self.assertTrue(any("mixing live and demo" in e for e in errors))

    def test_mixed_provenance_can_never_be_auto_approved(self):
        data = copy.deepcopy(self.example)
        data["record"]["provenance_class"] = "live_agency_record"
        data["derived_claims"] = [{
            "claim_id": "claim-2",
            "text": "Illustrative relationship",
            "provenance_class": "derived",
            "evidence": [
                {"record_id": "demo:sjrwmd:example:001", "document_id": None, "provenance_class": "live_agency_record", "field_path": "raw_fields.permit_number"},
                {"record_id": "demo:sjrwmd:example:001", "document_id": "demo:sjrwmd:example:001:document-1", "provenance_class": "demo_fixture", "field_path": "fixture.application"}
            ],
            "mixed_provenance": True,
            "method": "manual illustrative join",
            "confidence": 0.5,
            "review_status": "needs_review"
        }]
        self.assertEqual(validate_manifest(data), [])

    def test_source_values_are_not_replaced_by_derived_claims(self):
        data = copy.deepcopy(self.example)
        data["record"]["provenance_class"] = "live_agency_record"
        data["record"]["raw_fields"]["permit_number"] = "15570"
        data["derived_claims"] = [{
            "claim_id": "claim-3",
            "text": "Permit number normalized to 15570",
            "provenance_class": "derived",
            "evidence": [{
                "record_id": "demo:sjrwmd:example:001", "document_id": None,
                "provenance_class": "live_agency_record", "field_path": "raw_fields.permit_number"
            }],
            "mixed_provenance": False,
            "method": "string normalization",
            "confidence": 1.0,
            "review_status": "unreviewed"
        }]
        self.assertEqual(validate_manifest(data), [])


if __name__ == "__main__":
    unittest.main()
