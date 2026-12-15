#!/usr/bin/env python3
"""Offline structural validator for Permit Intelligence record provenance.

This validator checks contract consistency only. It cannot verify source truth,
legal rights, exemptions, URL accessibility, or publication authorization.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PATH = ROOT / "config" / "permit-intelligence-record-provenance.example.json"
RIGHTS_OPERATIONS = (
    "automated_capture", "transformation", "public_display",
    "raw_redistribution", "derived_redistribution",
)
RIGHTS_STATUSES = {"permitted", "prohibited", "conditional", "undetermined", "not_applicable"}
COMPLETENESS = {"complete", "metadata_only", "partial", "inaccessible", "stale", "not_checked", "failed"}
NON_PUBLISHABLE_COMPLETENESS = COMPLETENESS - {"complete", "metadata_only"}


def _is_nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_https(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def _is_date(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _is_utc_datetime(value: object, nullable: bool = False) -> bool:
    if value is None:
        return nullable
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.tzinfo is not None and parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0
    except ValueError:
        return False


def _validate_rights(rights: object, prefix: str, errors: list[str]) -> None:
    if not isinstance(rights, dict):
        errors.append(f"{prefix} must be an object")
        return
    for operation in RIGHTS_OPERATIONS:
        item = rights.get(operation)
        if not isinstance(item, dict):
            errors.append(f"{prefix}.{operation} must be an object")
            continue
        status = item.get("status")
        if status not in RIGHTS_STATUSES:
            errors.append(f"{prefix}.{operation}.status is invalid")
            continue
        evidence = item.get("evidence")
        if not isinstance(evidence, list):
            errors.append(f"{prefix}.{operation}.evidence must be an array")
            continue
        if status in {"permitted", "prohibited", "conditional"} and not evidence:
            errors.append(f"{prefix}.{operation} requires evidence for status {status}")
        for index, entry in enumerate(evidence):
            ep = f"{prefix}.{operation}.evidence[{index}]"
            if not isinstance(entry, dict):
                errors.append(f"{ep} must be an object")
                continue
            if not (_is_https(entry.get("url")) or _is_nonempty(entry.get("reference"))):
                errors.append(f"{ep} requires an HTTPS url or non-empty reference")
            if not _is_date(entry.get("reviewed_at")):
                errors.append(f"{ep}.reviewed_at must be an ISO date")
            if not _is_nonempty(entry.get("scope")):
                errors.append(f"{ep}.scope must be a non-empty string")


def validate_manifest(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest root must be an object"]
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")

    record = data.get("record")
    if not isinstance(record, dict):
        return errors + ["record must be an object"]
    for key in ("record_id", "agency_record_id", "source_id", "source_system", "publisher"):
        if not _is_nonempty(record.get(key)):
            errors.append(f"record.{key} must be a non-empty stable identifier/value")
    if not _is_https(record.get("canonical_url")):
        errors.append("record.canonical_url must be an absolute HTTPS URL")
    for key in ("retrieved_at",):
        if not _is_utc_datetime(record.get(key)):
            errors.append(f"record.{key} must be an ISO-8601 UTC timestamp")
    for key in ("last_successful_check", "source_modified_at"):
        if not _is_utc_datetime(record.get(key), nullable=True):
            errors.append(f"record.{key} must be null or an ISO-8601 UTC timestamp")
    if record.get("provenance_class") not in {"live_agency_record", "demo_fixture"}:
        errors.append("record.provenance_class must be live_agency_record or demo_fixture")
    if not isinstance(record.get("raw_fields"), dict):
        errors.append("record.raw_fields must be an object preserving agency values")
    record_status = record.get("record_status")
    if record_status is not None and (
        not isinstance(record_status, dict)
        or not _is_nonempty(record_status.get("field_name"))
        or "value" not in record_status
    ):
        errors.append("record.record_status must be null or contain field_name and the original value")

    retrieval = record.get("retrieval")
    if not isinstance(retrieval, dict):
        errors.append("record.retrieval must be an object")
    else:
        if retrieval.get("status") not in {"success", "metadata_only", "partial", "inaccessible", "stale", "not_checked", "failed"}:
            errors.append("record.retrieval.status is invalid")
        if not _is_nonempty(retrieval.get("method")) or not _is_nonempty(retrieval.get("robots_policy")):
            errors.append("record.retrieval.method and robots_policy must be non-empty")
        code = retrieval.get("http_status")
        if code is not None and (not isinstance(code, int) or isinstance(code, bool) or not 100 <= code <= 599):
            errors.append("record.retrieval.http_status must be null or an HTTP status integer")

    completeness = record.get("completeness")
    if completeness not in COMPLETENESS:
        errors.append("record.completeness is invalid")
    elif isinstance(retrieval, dict) and retrieval.get("status") != completeness and not (
        retrieval.get("status") == "success" and completeness == "complete"
    ):
        errors.append("record.retrieval.status and record.completeness must agree")

    documents = record.get("documents")
    if not isinstance(documents, list):
        errors.append("record.documents must be an array")
        documents = []
    seen_docs: set[str] = set()
    for index, doc in enumerate(documents):
        prefix = f"record.documents[{index}]"
        if not isinstance(doc, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for key in ("document_id", "title"):
            if not _is_nonempty(doc.get(key)):
                errors.append(f"{prefix}.{key} must be a non-empty stable value")
        doc_id = doc.get("document_id")
        if _is_nonempty(doc_id):
            if doc_id in seen_docs:
                errors.append(f"{prefix}.document_id duplicates {doc_id!r}")
            seen_docs.add(doc_id)
        if doc.get("agency_document_id") is not None and not _is_nonempty(doc.get("agency_document_id")):
            errors.append(f"{prefix}.agency_document_id must be null or non-empty")
        if not _is_https(doc.get("source_url")):
            errors.append(f"{prefix}.source_url must be an absolute HTTPS URL")
        for key in ("retrieved_at", "source_modified_at"):
            if not _is_utc_datetime(doc.get(key), nullable=True):
                errors.append(f"{prefix}.{key} must be null or an ISO-8601 UTC timestamp")
        if doc.get("retrieval_status") not in {"retrieved", "metadata_only", "inaccessible", "blocked", "not_checked", "failed"}:
            errors.append(f"{prefix}.retrieval_status is invalid")
        if doc.get("provenance_class") not in {"live_agency_document", "demo_fixture"}:
            errors.append(f"{prefix}.provenance_class is invalid")
        if not isinstance(doc.get("bytes_stored"), bool):
            errors.append(f"{prefix}.bytes_stored must be boolean")
        if doc.get("bytes_stored") and not re.fullmatch(r"[a-fA-F0-9]{64}", str(doc.get("sha256") or "")):
            errors.append(f"{prefix}.sha256 must be a SHA-256 hash when bytes_stored is true")
        if not doc.get("bytes_stored") and doc.get("sha256") is not None:
            errors.append(f"{prefix}.sha256 must be null when bytes_stored is false")
        if doc.get("retrieval_status") != "retrieved" and doc.get("bytes_stored"):
            errors.append(f"{prefix} cannot store bytes when retrieval_status is not retrieved")
        if doc.get("extracted_text_ref") is not None and not _is_nonempty(doc.get("extracted_text_ref")):
            errors.append(f"{prefix}.extracted_text_ref must be null or non-empty")
        if doc.get("limitation") is not None and not isinstance(doc.get("limitation"), str):
            errors.append(f"{prefix}.limitation must be null or a string")
        _validate_rights(doc.get("rights"), f"{prefix}.rights", errors)
        doc_exemption = doc.get("exemption_review")
        if not isinstance(doc_exemption, dict) or doc_exemption.get("status") not in {
            "not_reviewed", "cleared", "exempt", "restricted", "needs_review"
        }:
            errors.append(f"{prefix}.exemption_review.status is invalid")
        elif doc_exemption.get("status") == "cleared":
            if not _is_date(doc_exemption.get("reviewed_at")) or not doc_exemption.get("evidence"):
                errors.append(f"{prefix}.cleared exemption review requires reviewed_at and evidence")
        if isinstance(doc_exemption, dict) and not isinstance(doc_exemption.get("evidence"), list):
            errors.append(f"{prefix}.exemption_review.evidence must be an array")
        doc_publication = doc.get("publication")
        if not isinstance(doc_publication, dict) or doc_publication.get("eligibility") not in {
            "eligible", "metadata_only", "blocked", "review_required"
        }:
            errors.append(f"{prefix}.publication.eligibility is invalid")
        elif doc_publication["eligibility"] in {"eligible", "metadata_only"}:
            doc_rights = doc.get("rights") if isinstance(doc.get("rights"), dict) else {}
            doc_statuses = {
                key: (doc_rights.get(key) or {}).get("status")
                for key in RIGHTS_OPERATIONS if isinstance(doc_rights.get(key), dict)
            }
            if not isinstance(doc_exemption, dict) or doc_exemption.get("status") != "cleared":
                errors.append(f"{prefix} publishable document requires cleared exemption review")
            if doc_publication["eligibility"] == "eligible":
                if doc.get("retrieval_status") != "retrieved" or not doc.get("bytes_stored"):
                    errors.append(f"{prefix} eligible document requires retrieved original bytes")
                if any(doc_statuses.get(key) != "permitted" for key in RIGHTS_OPERATIONS):
                    errors.append(f"{prefix} eligible document requires all five rights operations permitted")
            else:
                if doc.get("retrieval_status") != "metadata_only" or doc.get("bytes_stored") or doc.get("extracted_text_ref") is not None:
                    errors.append(f"{prefix} metadata_only document cannot expose bytes or extracted text")
                if doc_statuses.get("automated_capture") != "permitted" or doc_statuses.get("public_display") != "permitted":
                    errors.append(f"{prefix} metadata_only document requires permitted automated_capture and public_display")

    _validate_rights(record.get("rights"), "record.rights", errors)

    exemption = record.get("exemption_review")
    if not isinstance(exemption, dict) or exemption.get("status") not in {
        "not_reviewed", "cleared", "exempt", "restricted", "needs_review"
    }:
        errors.append("record.exemption_review.status is invalid")
    elif exemption.get("status") == "cleared":
        if not _is_date(exemption.get("reviewed_at")) or not exemption.get("evidence"):
            errors.append("cleared exemption review requires reviewed_at and evidence")
    if isinstance(exemption, dict) and not isinstance(exemption.get("evidence"), list):
        errors.append("record.exemption_review.evidence must be an array")

    publication = record.get("publication")
    if not isinstance(publication, dict) or publication.get("eligibility") not in {
        "eligible", "metadata_only", "blocked", "review_required"
    }:
        errors.append("record.publication.eligibility is invalid")
    else:
        eligibility = publication["eligibility"]
        rights = record.get("rights") if isinstance(record.get("rights"), dict) else {}
        right_statuses = {
            key: (rights.get(key) or {}).get("status")
            for key in RIGHTS_OPERATIONS
            if isinstance(rights.get(key), dict)
        }
        exemption_cleared = isinstance(exemption, dict) and exemption.get("status") == "cleared"
        if eligibility == "eligible":
            if completeness != "complete" or not exemption_cleared:
                errors.append("eligible publication requires complete retrieval and cleared exemption review")
            if any(right_statuses.get(key) != "permitted" for key in RIGHTS_OPERATIONS):
                errors.append("eligible publication requires all five rights operations to be permitted")
            if any(doc.get("retrieval_status") != "retrieved" for doc in documents if isinstance(doc, dict)):
                errors.append("eligible publication cannot include un-retrieved documents")
        if eligibility == "metadata_only":
            if completeness != "metadata_only" or not exemption_cleared:
                errors.append("metadata_only publication requires metadata_only completeness and cleared exemption review")
            if right_statuses.get("automated_capture") != "permitted" or right_statuses.get("public_display") != "permitted":
                errors.append("metadata_only publication requires permitted automated_capture and public_display")
            if any(
                isinstance(doc, dict) and (doc.get("bytes_stored") or doc.get("extracted_text_ref") is not None)
                for doc in documents
            ):
                errors.append("metadata_only publication cannot expose document bytes or extracted text")
        if eligibility in {"eligible", "metadata_only"} and completeness in NON_PUBLISHABLE_COMPLETENESS:
            errors.append("non-complete source coverage cannot be publishable")

    source_manifest_path = ROOT / "config" / "permit-intelligence-source-access.json"
    try:
        source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
        known_source_ids = {item.get("id") for item in source_manifest.get("sources", []) if isinstance(item, dict)}
        if record.get("source_id") not in known_source_ids:
            errors.append("record.source_id must match an id in the source-access manifest")
    except (OSError, json.JSONDecodeError, AttributeError):
        errors.append("cannot verify record.source_id against the source-access manifest")

    claims = data.get("derived_claims")
    if not isinstance(claims, list):
        errors.append("derived_claims must be an array")
        claims = []
    seen_claims: set[str] = set()
    for index, claim in enumerate(claims):
        prefix = f"derived_claims[{index}]"
        if not isinstance(claim, dict):
            errors.append(f"{prefix} must be an object")
            continue
        claim_id = claim.get("claim_id")
        if not _is_nonempty(claim_id):
            errors.append(f"{prefix}.claim_id must be non-empty")
        elif claim_id in seen_claims:
            errors.append(f"{prefix}.claim_id duplicates {claim_id!r}")
        else:
            seen_claims.add(claim_id)
        if not _is_nonempty(claim.get("text")) or claim.get("provenance_class") != "derived":
            errors.append(f"{prefix} must have text and provenance_class=derived")
        evidence = claim.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{prefix}.evidence must be a non-empty array")
            evidence = []
        evidence_classes: set[str] = set()
        for eindex, item in enumerate(evidence):
            ep = f"{prefix}.evidence[{eindex}]"
            if not isinstance(item, dict):
                errors.append(f"{ep} must be an object")
                continue
            if not _is_nonempty(item.get("record_id")) or not _is_nonempty(item.get("field_path")):
                errors.append(f"{ep} requires record_id and field_path")
            if item.get("provenance_class") not in {"live_agency_record", "live_agency_document", "demo_fixture"}:
                errors.append(f"{ep}.provenance_class is invalid")
            else:
                evidence_classes.add(item["provenance_class"])
            if item.get("record_id") != record.get("record_id"):
                errors.append(f"{ep}.record_id must identify this manifest's record")
            if item.get("document_id") is not None:
                if item.get("document_id") not in seen_docs:
                    errors.append(f"{ep}.document_id must identify a document in this record")
                else:
                    matched_doc = next((doc for doc in documents if isinstance(doc, dict) and doc.get("document_id") == item.get("document_id")), None)
                    expected_class = matched_doc.get("provenance_class") if matched_doc else None
                    if item.get("provenance_class") != expected_class:
                        errors.append(f"{ep}.provenance_class must match the referenced document")
            else:
                expected_class = "live_agency_record" if record.get("provenance_class") == "live_agency_record" else "demo_fixture"
                if item.get("provenance_class") != expected_class:
                    errors.append(f"{ep}.provenance_class must match the record provenance")
        mixed = len(evidence_classes) > 1
        if claim.get("mixed_provenance") is not mixed:
            errors.append(f"{prefix}.mixed_provenance must explicitly match evidence provenance classes")
        if mixed and claim.get("review_status") != "needs_review":
            errors.append(f"{prefix} mixing live and demo evidence must remain needs_review")
        if claim.get("review_status") not in {"unreviewed", "needs_review", "human_reviewed", "rejected"}:
            errors.append(f"{prefix}.review_status is invalid")
        if not _is_nonempty(claim.get("method")):
            errors.append(f"{prefix}.method must be non-empty")
        confidence = claim.get("confidence")
        if confidence is not None and (
            not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= confidence <= 1
        ):
            errors.append(f"{prefix}.confidence must be null or between 0 and 1")

    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read valid JSON from {path}: {exc}", file=sys.stderr)
        return 2
    errors = validate_manifest(data)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: record/document provenance structure valid ({path})")
    print("NOTE: structural validity is not source verification, legal approval, or publication authorization.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
