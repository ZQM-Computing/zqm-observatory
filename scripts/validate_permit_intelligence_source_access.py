#!/usr/bin/env python3
"""Validate the Permit Intelligence source-access manifest.

This checks manifest structure only. It does not establish legal rights,
source accessibility, exemption status, or permission to publish any record.
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "config" / "permit-intelligence-source-access.json"
REQUIRED_POLICY_FLAGS = (
    "public_record_contact_fields_are_not_automatically_leaks",
    "public_access_does_not_automatically_grant_unrestricted_redistribution",
    "source_status_and_rights_are_independent",
    "restricted_or_authenticated_sources_must_not_be_bypassed",
    "unknown_status_must_not_be_rendered_as_no_activity",
)
REQUIRED_RIGHTS = (
    "automated_capture",
    "transformation",
    "public_display",
    "raw_redistribution",
    "derived_redistribution",
)
REQUIRED_SOURCE_FIELDS = (
    "id",
    "publisher",
    "public_search",
    "observed_interface",
    "document_download",
    "rights",
    "known_limitations",
    "references",
)


def validate_manifest(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest root must be a JSON object"]

    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")

    reviewed_at = data.get("reviewed_at")
    try:
        if not isinstance(reviewed_at, str):
            raise ValueError
        date.fromisoformat(reviewed_at)
    except ValueError:
        errors.append("reviewed_at must be an ISO date (YYYY-MM-DD)")

    if data.get("product_model") != "agency_record_mirror_plus_separate_observatory_intelligence":
        errors.append("product_model must identify the agency mirror and separate intelligence model")

    policy = data.get("policy")
    if not isinstance(policy, dict):
        errors.append("policy must be an object")
    else:
        for key in REQUIRED_POLICY_FLAGS:
            if not isinstance(policy.get(key), bool):
                errors.append(f"policy.{key} must be a boolean")

    sources = data.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("sources must be a non-empty array")
        sources = []

    seen_ids: set[str] = set()
    for index, source in enumerate(sources):
        prefix = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{prefix} must be an object")
            continue

        for key in REQUIRED_SOURCE_FIELDS:
            if key not in source:
                errors.append(f"{prefix}.{key} is required")

        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id.strip():
            errors.append(f"{prefix}.id must be a non-empty string")
        elif source_id in seen_ids:
            errors.append(f"{prefix}.id duplicates {source_id!r}")
        else:
            seen_ids.add(source_id)

        for key in ("publisher", "public_search", "observed_interface", "document_download"):
            if not isinstance(source.get(key), str) or not source[key].strip():
                errors.append(f"{prefix}.{key} must be a non-empty string")

        rights = source.get("rights")
        if not isinstance(rights, dict):
            errors.append(f"{prefix}.rights must be an object")
        else:
            for key in REQUIRED_RIGHTS:
                if not isinstance(rights.get(key), str) or not rights[key].strip():
                    errors.append(f"{prefix}.rights.{key} must be a non-empty status string")

        limitations = source.get("known_limitations")
        if not isinstance(limitations, list) or any(
            not isinstance(item, str) or not item.strip() for item in limitations
        ):
            errors.append(f"{prefix}.known_limitations must be an array of non-empty strings")

        references = source.get("references")
        if not isinstance(references, list):
            errors.append(f"{prefix}.references must be an array")
        else:
            for ref_index, reference in enumerate(references):
                parsed = urlparse(reference) if isinstance(reference, str) else None
                if parsed is None or parsed.scheme != "https" or not parsed.netloc:
                    errors.append(f"{prefix}.references[{ref_index}] must be an absolute HTTPS URL")

    if not isinstance(data.get("publication_rule"), str) or not data["publication_rule"].strip():
        errors.append("publication_rule must be a non-empty string")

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

    print(f"OK: source-access manifest structure valid ({path})")
    print("NOTE: structural validity is not a source-rights or publication approval.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
