#!/usr/bin/env python3
"""Fail-closed validator for Observatory source rights decisions.

This validates the rights register's structure and conservative decision rules.
It does not interpret licenses or provide legal advice.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

try:
    from scripts.strict_json import loads_strict
except ModuleNotFoundError:
    from strict_json import loads_strict
from typing import Any
from urllib.parse import urlparse

DECISIONS = {"APPROVED", "APPROVED_WITH_CONDITIONS", "INTERNAL_ONLY", "BLOCKED_PENDING_REVIEW", "REJECTED"}
USES = {"automated_capture", "transformation", "spatial_join", "public_display", "raw_redistribution", "derived_redistribution"}
PUBLIC_USES = {"public_display", "raw_redistribution", "derived_redistribution"}
REQUIRED_SOURCE = {
    "id", "title", "publisher", "service_url", "intended_product", "decision",
    "layer_id", "terms_url", "terms_evidence", "reviewed_at", "reviewer", "permitted_uses",
    "required_attribution", "unresolved_questions", "metadata_review_only",
}


def iso_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def https_url(value: Any) -> bool:
    if not isinstance(value, str) or any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None and (parsed.port is None or 1 <= parsed.port <= 65535)
    except ValueError:
        return False


def validate_document(document: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return ["root must be a JSON object"]
    if type(document.get("schema_version")) is not int or document.get("schema_version") != 1:
        errors.append("schema_version must be integer 1 (booleans are not valid versions)")
    policy = document.get("policy")
    if not isinstance(policy, dict):
        errors.append("policy must be an object")
    else:
        if policy.get("default_decision") != "BLOCKED_PENDING_REVIEW":
            errors.append("policy.default_decision must fail closed")
        if policy.get("publication_requires_explicit_approval") is not True:
            errors.append("policy.publication_requires_explicit_approval must be true")
    sources = document.get("sources")
    if not isinstance(sources, list) or not sources:
        return errors + ["sources must be a non-empty array"]

    seen: set[str] = set()
    for index, source in enumerate(sources):
        label = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{label} must be an object")
            continue
        missing = sorted(REQUIRED_SOURCE - source.keys())
        if missing:
            errors.append(f"{label} missing fields: {', '.join(missing)}")
            continue
        source_id = source["id"]
        if not isinstance(source_id, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", source_id):
            errors.append(f"{label}.id must be a unique lowercase kebab-case identifier")
        elif source_id in seen:
            errors.append(f"{label}.id duplicates {source_id!r}")
        else:
            seen.add(source_id)
        for field in ("title", "publisher", "intended_product"):
            if not isinstance(source[field], str) or not source[field].strip():
                errors.append(f"{label}.{field} must be a non-empty string")
        valid_service_url = https_url(source["service_url"])
        if not valid_service_url:
            errors.append(f"{label}.service_url must be a valid HTTPS URL")
        layer_id = source["layer_id"]
        if layer_id is not None and (not isinstance(layer_id, int) or isinstance(layer_id, bool) or layer_id < 0):
            errors.append(f"{label}.layer_id must be null or a non-negative integer")
        parsed_service_url = urlparse(source["service_url"]) if valid_service_url else None
        if parsed_service_url is not None:
            match = re.search(r"/FeatureServer/(\d+)/?$", parsed_service_url.path)
            if match and layer_id != int(match.group(1)):
                errors.append(f"{label}.layer_id must match the numeric layer in service_url")
            if not match and layer_id is not None:
                errors.append(f"{label}.layer_id must be null for a non-layer service URL")
        if source["terms_url"] is not None and not https_url(source["terms_url"]):
            errors.append(f"{label}.terms_url must be null or a valid HTTPS URL")
        decision = source["decision"]
        if not isinstance(decision, str) or decision not in DECISIONS:
            errors.append(f"{label}.decision is not an allowed decision")
            decision = None
        reviewer = source["reviewer"]
        reviewed_at = source["reviewed_at"]
        legal_review_status = source.get("rights_assessment", {}).get("legal_review", {}).get("status")
        if reviewer is None and reviewed_at is None:
            if decision != "BLOCKED_PENDING_REVIEW" or source.get("metadata_review_only") is not True or legal_review_status != "not_reviewed":
                errors.append(f"{label}: null reviewer/reviewed_at is allowed only for an unreviewed metadata-only blocked entry")
        else:
            if not isinstance(reviewer, str) or not reviewer.strip():
                errors.append(f"{label}.reviewer must be a non-empty string")
            if not iso_date(reviewed_at):
                errors.append(f"{label}.reviewed_at must be an ISO date")

        uses = source["permitted_uses"]
        if not isinstance(uses, dict) or set(uses) != USES:
            errors.append(f"{label}.permitted_uses must define exactly: {', '.join(sorted(USES))}")
            uses = {}
        else:
            for use, value in uses.items():
                if value is not True and value is not False and value is not None:
                    errors.append(f"{label}.permitted_uses.{use} must be true, false, or null")

        evidence = source["terms_evidence"]
        if not isinstance(evidence, list) or any(not isinstance(item, str) or not item.strip() for item in evidence):
            errors.append(f"{label}.terms_evidence must be an array of non-empty evidence references")
            evidence = []

        if decision in {"APPROVED", "APPROVED_WITH_CONDITIONS", "INTERNAL_ONLY"}:
            if not source["terms_url"] or not evidence:
                errors.append(f"{label}: {decision} requires a terms_url and retained terms_evidence")
            if not isinstance(source["required_attribution"], str) or not source["required_attribution"].strip():
                errors.append(f"{label}: approved decision requires explicit required_attribution (use 'None stated' only if evidenced)")
            if not isinstance(source["unresolved_questions"], list) or source["unresolved_questions"]:
                errors.append(f"{label}: approved decision cannot retain unresolved_questions")
            if decision == "APPROVED" and any(uses.get(use) is not True for use in USES):
                errors.append(f"{label}: APPROVED requires explicit true for every use; unknown is not permission")
            if decision == "APPROVED_WITH_CONDITIONS" and not any(uses.get(use) is True for use in USES):
                errors.append(f"{label}: conditional approval must identify at least one explicitly permitted use")
            if decision == "INTERNAL_ONLY" and any(uses.get(use) is True for use in PUBLIC_USES):
                errors.append(f"{label}: INTERNAL_ONLY cannot permit public display or redistribution")
            if decision == "INTERNAL_ONLY" and not any(uses.get(use) is True for use in USES - PUBLIC_USES):
                errors.append(f"{label}: INTERNAL_ONLY requires at least one explicitly permitted non-public use; unknown is not permission")
        if decision == "BLOCKED_PENDING_REVIEW" and (not isinstance(source["unresolved_questions"], list) or not source["unresolved_questions"]):
            errors.append(f"{label}: blocked source must state unresolved questions")
        if decision == "REJECTED" and (not isinstance(source["unresolved_questions"], list) or not source["unresolved_questions"]):
            errors.append(f"{label}: rejected source must document why it was rejected")
        metadata_review_only = source["metadata_review_only"]
        if not isinstance(metadata_review_only, bool):
            errors.append(f"{label}.metadata_review_only must be a boolean")
        if decision in {"BLOCKED_PENDING_REVIEW", "REJECTED"}:
            if metadata_review_only is not True:
                errors.append(f"{label}: blocked/rejected source must remain marked metadata_review_only until evidence review")
            if any(value is True for value in uses.values()):
                errors.append(f"{label}: blocked/rejected source cannot permit any use; true permissions require an approved decision")

        assessment = source.get("rights_assessment")
        required_assessment = {
            "jurisdiction", "source_system", "public_records", "copyright",
            "operations", "privacy", "attachments", "access", "provenance", "legal_review",
        }
        if not isinstance(assessment, dict) or not required_assessment.issubset(assessment):
            errors.append(f"{label}: rights_assessment is missing required legal/provenance domains")
            continue
        jurisdiction = assessment["jurisdiction"]
        if not isinstance(jurisdiction, dict) or jurisdiction.get("level") not in {
            "federal", "state", "regional", "county", "municipal", "tribal", "special_district", "other"
        }:
            errors.append(f"{label}: rights_assessment.jurisdiction.level is invalid")
        public_records = assessment["public_records"]
        if not isinstance(public_records, dict) or public_records.get("status") not in {
            "unknown", "not_assessed", "public_records_law_applies", "agency_designated_public", "mixed", "not_applicable"
        }:
            errors.append(f"{label}: public-record status must be explicit and valid")
        copyright = assessment["copyright"]
        if not isinstance(copyright, dict) or copyright.get("status") not in {
            "unknown", "government_authored", "third_party_authored", "mixed", "not_copyrightable_facts_only", "public_domain_confirmed"
        }:
            errors.append(f"{label}: copyright status must be explicit and valid")
        operation_rights = assessment["operations"]
        required_operations = {
            "automated_capture", "raw_storage", "transformation", "spatial_join", "fact_extraction",
            "public_display", "raw_redistribution", "derived_redistribution", "commercial_use",
        }
        if not isinstance(operation_rights, dict) or set(operation_rights) != required_operations:
            errors.append(f"{label}: rights_assessment.operations must define every independent use")
            operation_rights = {}
        for operation, allowed in operation_rights.items():
            if allowed is not True and allowed is not False and allowed is not None:
                errors.append(f"{label}: operation {operation} must be true, false, or null")
        if decision in {"BLOCKED_PENDING_REVIEW", "REJECTED"} and any(v is True for v in operation_rights.values()):
            errors.append(f"{label}: blocked/rejected source cannot authorize any rights_assessment operation")
        if decision in {"APPROVED", "APPROVED_WITH_CONDITIONS", "INTERNAL_ONLY"}:
            if not isinstance(assessment["legal_review"], dict) or assessment["legal_review"].get("status") not in {"approved", "approved_with_conditions"}:
                errors.append(f"{label}: an approved source decision requires completed legal_review")
        legacy_to_rights = {
            "automated_capture": "automated_capture",
            "transformation": "transformation",
            "spatial_join": "spatial_join",
            "public_display": "public_display",
            "raw_redistribution": "raw_redistribution",
            "derived_redistribution": "derived_redistribution",
        }
        for legacy_use, rights_use in legacy_to_rights.items():
            if uses.get(legacy_use) is True and operation_rights.get(rights_use) is not True:
                errors.append(f"{label}: {legacy_use} cannot be permitted unless rights_assessment.operations.{rights_use} is explicitly approved")
        privacy = assessment["privacy"]
        if not isinstance(privacy, dict) or privacy.get("classification") not in {"public", "mixed", "confidential", "restricted", "unknown"}:
            errors.append(f"{label}: privacy classification must be explicit")
        if isinstance(privacy, dict) and privacy.get("personal_data_processing_allowed") is True:
            if operation_rights.get("transformation") is not True:
                errors.append(f"{label}: personal-data processing cannot be enabled without transformation approval")
        access = assessment["access"]
        if not isinstance(access, dict) or access.get("request_concurrency") != 1 or access.get("minimum_interval_seconds", 0) < 0.5:
            errors.append(f"{label}: access profile must enforce sequential requests and a 500 ms minimum")
        elif access.get("bypass_prohibited") is not True or access.get("unlinked_id_enumeration_prohibited") is not True:
            errors.append(f"{label}: access-control bypass and unlinked-ID enumeration must be prohibited")
        attachments = assessment["attachments"]
        if not isinstance(attachments, dict):
            errors.append(f"{label}: attachment rights assessment is required")
        elif attachments.get("public_mirroring_allowed") is True and operation_rights.get("raw_redistribution") is not True:
            errors.append(f"{label}: attachment mirroring cannot be enabled without raw redistribution approval")
        provenance = assessment["provenance"]
        if not isinstance(provenance, dict) or any(provenance.get(k) is not True for k in (
            "source_record_id_required", "source_url_required", "retrieved_at_required",
            "content_hash_required", "source_vintage_required", "transformation_lineage_required"
        )):
            errors.append(f"{label}: provenance requirements cannot be weakened")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=Path("config/source-rights.json"))
    args = parser.parse_args()
    try:
        document = loads_strict(args.path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ERROR: cannot read {args.path}: {exc}", file=sys.stderr)
        return 2
    errors = validate_document(document)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"Source rights validation failed: {len(errors)} error(s).", file=sys.stderr)
        return 1
    print(f"Source rights register valid: {len(document['sources'])} source decisions; publication remains subject to the recorded decisions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
