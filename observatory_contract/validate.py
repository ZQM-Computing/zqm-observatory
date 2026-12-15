"""Fail-closed export validation for the Observatory provenance contract."""

from .models import ExportOperation, RecordProvenance, SourceRights


class ContractError(ValueError):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("; ".join(errors))


def _required_uses(operation: ExportOperation, commercial_use: bool) -> set[str]:
    required = {"ingest_internal"}
    if operation in {"metadata_only", "full_packet"}:
        required.add("publish_metadata")
    if operation in {"geometry_only", "full_packet"}:
        required.add("publish_geometry")
    if operation in {"full_packet", "attachment_mirror"}:
        required.add("mirror_attachments")
    if commercial_use:
        required.add("commercial_use")
    return required


def validate_export(
    source: SourceRights,
    provenance: RecordProvenance,
    operation: ExportOperation,
) -> list[str]:
    """Return a list of blocking errors. An empty list means the export passes.

    This is a release gate, not a legal opinion. It checks the recorded rights
    and provenance, not whether the source's terms were correctly interpreted.
    """

    errors: list[str] = []

    if source.approval_status != "approved":
        errors.append("SOURCE_NOT_APPROVED")

    if provenance.source_id != source.source_id or provenance.authority_id != source.authority_id:
        errors.append("PROVENANCE_SOURCE_MISMATCH")

    if provenance.upstream_license.strip().upper() != source.upstream_license.strip().upper():
        errors.append("LICENSE_MISMATCH")

    if not provenance.evidence_ref.strip():
        errors.append("EVIDENCE_REF_MISSING")

    if provenance.redaction_status not in {"applied", "not_required"}:
        errors.append("REDACTION_NOT_VERIFIED")

    required = _required_uses(operation, provenance.commercial_use)
    for use in sorted(required):
        decision = source.permitted_uses.get(use)
        if decision != "allowed":
            errors.append(f"USE_NOT_ALLOWED:{use}:{decision}")

    if operation in {"full_packet", "attachment_mirror"}:
        if source.third_party_copyright is True and source.third_party_copyright_cleared is not True:
            errors.append("THIRD_PARTY_COPYRIGHT_UNRESOLVED")
        if not source.critical_infra_exclusion:
            errors.append("CRITICAL_INFRASTRUCTURE_NOT_EXCLUDED")
        if not source.archaeological_exclusion:
            errors.append("ARCHAEOLOGICAL_SITE_NOT_EXCLUDED")

    if not source.terms_evidence:
        errors.append("TERMS_EVIDENCE_MISSING")
    if not source.reviewer.strip():
        errors.append("REVIEWER_MISSING")

    # Stable ordering makes test failures and logs easy to compare.
    return sorted(set(errors))


def validate_export_or_raise(
    source: SourceRights,
    provenance: RecordProvenance,
    operation: ExportOperation,
) -> dict:
    errors = validate_export(source, provenance, operation)
    if errors:
        raise ContractError(errors)
    return {
        "ok": True,
        "source_id": source.source_id,
        "operation": operation,
        "errors": [],
    }