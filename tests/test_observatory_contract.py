import sqlite3
import unittest
from datetime import date, datetime, timezone

from pydantic import ValidationError

from observatory_contract import (
    ContractError,
    RecordProvenance,
    SourceRights,
    validate_export,
    validate_export_or_raise,
)
from observatory_contract.canonical import SCHEMA_PATH


def all_allowed() -> dict[str, str]:
    return {
        "ingest_internal": "allowed",
        "extract_facts_ephemeral": "allowed",
        "publish_metadata": "allowed",
        "publish_geometry": "allowed",
        "mirror_attachments": "allowed",
        "commercial_use": "allowed",
    }


def make_source(**overrides) -> SourceRights:
    data = {
        "source_id": "sjrwmd-er-pending",
        "authority_id": "sjrwmd",
        "approval_status": "approved",
        "upstream_license": "public_domain_fla_ch119",
        "permitted_uses": all_allowed(),
        "required_attribution": "SJRWMD / Florida DEP",
        "terms_url": "https://www.sjrwmd.com/publicrecordsrequest/",
        "terms_evidence": [
            "Fla. Stat. ch. 119",
            "SJRWMD Public Records Request page",
        ],
        "reviewed_at": date(2026, 12, 15),
        "reviewer": "ZQM Observatory legal review",
        "redaction_profile": "fl_ch119_strict",
        "fee_schedule": {"custom_request_free_under_minutes": 30},
        "availability_window": "06:00-22:00 America/New_York",
        "robots_policy": "respect robots.txt and published request terms",
        "terms_version": "2026-12-15",
        "third_party_copyright": False,
        "third_party_copyright_cleared": True,
        "critical_infra_exclusion": True,
        "archaeological_exclusion": True,
        "unresolved_questions": [],
    }
    data.update(overrides)
    return SourceRights(**data)


def make_provenance(**overrides) -> RecordProvenance:
    digest = "a" * 64
    data = {
        "source_id": "sjrwmd-er-pending",
        "authority_id": "sjrwmd",
        "retrieved_at": datetime(2026, 12, 15, 12, 0, tzinfo=timezone.utc),
        "upstream_license": "public_domain_fla_ch119",
        "sha256": digest,
        "redaction_status": "applied",
        "evidence_ref": "snapshot:sjrwmd-er-pending:2026-12-15T12:00:00Z",
        "notes": None,
    }
    data.update(overrides)
    return RecordProvenance(**data)


class ObservatoryContractTests(unittest.TestCase):
    def test_valid_metadata_export_passes(self):
        source = make_source()
        provenance = make_provenance()
        self.assertEqual(validate_export(source, provenance, "metadata_only"), [])
        result = validate_export_or_raise(source, provenance, "metadata_only")
        self.assertTrue(result["ok"])

    def test_unapproved_source_fails(self):
        source = make_source(approval_status="unapproved")
        errors = validate_export(source, make_provenance(), "metadata_only")
        self.assertIn("SOURCE_NOT_APPROVED", errors)

    def test_undecided_license_is_rejected_by_model(self):
        with self.assertRaises(ValidationError):
            make_source(upstream_license="UNDECIDED")

    def test_license_mismatch_fails(self):
        source = make_source()
        provenance = make_provenance(upstream_license="other_license")
        errors = validate_export(source, provenance, "metadata_only")
        self.assertIn("LICENSE_MISMATCH", errors)

    def test_missing_publish_metadata_right_fails(self):
        uses = all_allowed()
        uses["publish_metadata"] = "pending_review"
        source = make_source(permitted_uses=uses)
        errors = validate_export(source, make_provenance(), "metadata_only")
        self.assertIn("USE_NOT_ALLOWED:publish_metadata:pending_review", errors)

    def test_geometry_requires_geometry_right(self):
        uses = all_allowed()
        uses["publish_geometry"] = "prohibited"
        source = make_source(permitted_uses=uses)
        errors = validate_export(source, make_provenance(), "geometry_only")
        self.assertIn("USE_NOT_ALLOWED:publish_geometry:prohibited", errors)
        self.assertEqual(validate_export(source, make_provenance(), "metadata_only"), [])

    def test_attachment_mirror_requires_mirror_right(self):
        uses = all_allowed()
        uses["mirror_attachments"] = "prohibited"
        source = make_source(permitted_uses=uses)
        errors = validate_export(source, make_provenance(), "full_packet")
        self.assertIn("USE_NOT_ALLOWED:mirror_attachments:prohibited", errors)

    def test_attachment_mirror_operation_requires_mirror_right(self):
        uses = all_allowed()
        uses["mirror_attachments"] = "pending_review"
        source = make_source(permitted_uses=uses)
        errors = validate_export(source, make_provenance(), "attachment_mirror")
        self.assertIn("USE_NOT_ALLOWED:mirror_attachments:pending_review", errors)

    def test_full_packet_requires_metadata_and_geometry(self):
        uses = all_allowed()
        uses["publish_metadata"] = "prohibited"
        source = make_source(permitted_uses=uses)
        errors = validate_export(source, make_provenance(), "full_packet")
        self.assertIn("USE_NOT_ALLOWED:publish_metadata:prohibited", errors)

    def test_redaction_pending_fails(self):
        provenance = make_provenance(redaction_status="pending")
        errors = validate_export(make_source(), provenance, "metadata_only")
        self.assertIn("REDACTION_NOT_VERIFIED", errors)

    def test_third_party_copyright_blocks_full_packet(self):
        source = make_source(
            third_party_copyright=True,
            third_party_copyright_cleared=False,
        )
        errors = validate_export(source, make_provenance(), "full_packet")
        self.assertIn("THIRD_PARTY_COPYRIGHT_UNRESOLVED", errors)

    def test_commercial_use_requires_right(self):
        uses = all_allowed()
        uses["commercial_use"] = "pending_review"
        source = make_source(permitted_uses=uses)
        provenance = make_provenance(commercial_use=True)
        errors = validate_export(source, provenance, "metadata_only")
        self.assertIn("USE_NOT_ALLOWED:commercial_use:pending_review", errors)

    def test_critical_infrastructure_not_excluded_fails(self):
        source = make_source(critical_infra_exclusion=False)
        errors = validate_export(source, make_provenance(), "full_packet")
        self.assertIn("CRITICAL_INFRASTRUCTURE_NOT_EXCLUDED", errors)

    def test_archaeological_site_not_excluded_fails(self):
        source = make_source(archaeological_exclusion=False)
        errors = validate_export(source, make_provenance(), "full_packet")
        self.assertIn("ARCHAEOLOGICAL_SITE_NOT_EXCLUDED", errors)

    def test_missing_terms_evidence_fails(self):
        source = make_source(terms_evidence=[])
        errors = validate_export(source, make_provenance(), "metadata_only")
        self.assertIn("TERMS_EVIDENCE_MISSING", errors)

    def test_missing_reviewer_fails(self):
        source = make_source(reviewer="   ")
        errors = validate_export(source, make_provenance(), "metadata_only")
        self.assertIn("REVIEWER_MISSING", errors)

    def test_sha256_must_be_hex_digest(self):
        with self.assertRaises(ValidationError):
            make_provenance(sha256="not-a-digest")

    def test_sql_ddl_creates_five_objects_and_relationship(self):
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        conn = sqlite3.connect(":memory:")
        try:
            conn.executescript(schema)
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            expected = {
                "authorities",
                "sources",
                "cases",
                "records",
                "events",
                "record_relationships",
            }
            self.assertTrue(expected.issubset(tables), tables)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()