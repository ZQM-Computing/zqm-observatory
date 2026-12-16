#!/usr/bin/env python3
"""Validate the official authority source-discovery catalog against authority and rights registers."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

try:
    from scripts.strict_json import loads_strict
except ModuleNotFoundError:
    from strict_json import loads_strict


def https_url(value: object) -> bool:
    if not isinstance(value, str) or any(ch.isspace() or ord(ch) < 32 for ch in value):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None
    except ValueError:
        return False


def validate_documents(catalog: object, authorities: object, rights: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(catalog, dict) or not isinstance(authorities, dict) or not isinstance(rights, dict):
        return ["catalog, authority registry, and source-rights register must be JSON objects"]
    if type(catalog.get("schema_version")) is not int or catalog.get("schema_version") != 1:
        errors.append("catalog schema_version must be integer 1")
    if catalog.get("catalog_status") not in {
        "official_portal_discovery_not_endpoint_validation", "endpoint_inventory_in_progress", "endpoint_inventory_verified"
    }:
        errors.append("catalog_status must explicitly describe discovery maturity")
    policy = catalog.get("policy")
    required_policy = {
        "collection_authorized": False,
        "publication_authorized": False,
        "authenticated_session_automation_allowed": False,
        "captcha_or_access_control_bypass_allowed": False,
        "unlinked_identifier_enumeration_allowed": False,
        "bulk_download_preferred_when_officially_provided": True,
    }
    if not isinstance(policy, dict):
        errors.append("catalog policy must be an object")
    else:
        for key, value in required_policy.items():
            if policy.get(key) is not value:
                errors.append(f"catalog policy.{key} must be {value!r}")
    source_items = catalog.get("sources")
    authority_items = authorities.get("authorities")
    rights_items = rights.get("sources")
    if not isinstance(source_items, list) or not source_items:
        return errors + ["catalog sources must be a non-empty array"]
    if not isinstance(authority_items, list) or not isinstance(rights_items, list):
        return errors + ["authority and rights registers must contain source arrays"]
    if catalog.get("source_count") != len(source_items):
        errors.append("source_count must equal sources array length")
    authority_ids = {a.get("id") for a in authority_items if isinstance(a, dict)}
    rights_ids = {s.get("id") for s in rights_items if isinstance(s, dict)}
    seen: set[str] = set()
    for i, source in enumerate(source_items):
        label = f"sources[{i}]"
        if not isinstance(source, dict):
            errors.append(f"{label} must be an object")
            continue
        sid = source.get("id")
        if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", sid) or sid in seen:
            errors.append(f"{label}.id must be unique lowercase kebab-case")
        else:
            seen.add(sid)
        if source.get("authority_id") not in authority_ids:
            errors.append(f"{label}.authority_id must reference a registered authority")
        if not https_url(source.get("source_url")):
            errors.append(f"{label}.source_url must be HTTPS")
        if source.get("discovery_status") not in {"official_source_page_found", "user_supplied_candidate_not_verified"}:
            errors.append(f"{label}.discovery_status must distinguish official discovery from user-supplied candidates")
        if source.get("endpoint_status") not in {
            "landing_page_only", "documented_or_visible_endpoint_not_runtime_tested", "user_supplied_candidate_not_verified", "endpoint_runtime_tested"
        }:
            errors.append(f"{label}.endpoint_status is invalid")
        if source.get("rights_register_source_id") not in rights_ids:
            errors.append(f"{label}.rights_register_source_id must resolve in source-rights register")
        if source.get("collection_authorized") is not False:
            errors.append(f"{label}.collection_authorized must remain false")
        if source.get("approval_status") not in {"unapproved", "under_review", "approved", "suspended"}:
            errors.append(f"{label}.approval_status must use the explicit approval lifecycle")
        if not isinstance(source.get("host_group"), str) or not source["host_group"]:
            errors.append(f"{label}.host_group must be set for host-wide rate limiting")
        constraints = source.get("operational_constraints")
        if not isinstance(constraints, dict) or constraints.get("concurrency") != 1:
            errors.append(f"{label}.operational_constraints must enforce concurrency=1")
        elif not isinstance(constraints.get("max_requests_per_second"), (int, float)) or not 0 < constraints["max_requests_per_second"] <= 2:
            errors.append(f"{label}.operational_constraints.max_requests_per_second must be in (0, 2]")
        if source.get("approval_status") == "approved":
            linked_rights = next((r for r in rights_items if isinstance(r, dict) and r.get("id") == source.get("rights_register_source_id")), {})
            assessment = linked_rights.get("rights_assessment", {})
            operations = assessment.get("operations", {}) if isinstance(assessment, dict) else {}
            if linked_rights.get("decision") != "APPROVED" or assessment.get("legal_review", {}).get("status") != "approved":
                errors.append(f"{label} cannot be approved before the linked rights and legal review are approved")
            if any(operations.get(k) is not True for k in ("automated_capture", "raw_storage", "transformation")):
                errors.append(f"{label} cannot be approved without explicit capture, storage, and transformation rights")
        if not isinstance(source.get("notes"), list) or not source["notes"]:
            errors.append(f"{label}.notes must preserve source-specific caveats")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", default="config/authority-source-catalog.json")
    parser.add_argument("--authorities", default="config/florida-authority-source-registry.json")
    parser.add_argument("--rights", default="config/source-rights.json")
    args = parser.parse_args()
    try:
        catalog = loads_strict(Path(args.catalog).read_text(encoding="utf-8"))
        authorities = loads_strict(Path(args.authorities).read_text(encoding="utf-8"))
        rights = loads_strict(Path(args.rights).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_documents(catalog, authorities, rights)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {len(catalog['sources'])} source discovery entries resolve to {len(authorities['authorities'])} authorities and {len(rights['sources'])} blocked/assessed rights entries; collection remains disabled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
