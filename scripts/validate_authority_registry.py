#!/usr/bin/env python3
"""Fail-closed structural validator for the preliminary Florida authority registry.

This checks registry integrity, not the legal correctness or completeness of jurisdiction.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

try:
    from scripts.strict_json import loads_strict
except ModuleNotFoundError:
    from strict_json import loads_strict


TIERS = {"federal", "state", "regional_wmd", "county", "municipal", "tribal", "special_district"}
ROLES = {
    "regulatory_authority", "local_regulatory_authority", "delegated_regulator",
    "oversight", "consultation", "review_authority", "program_administrator",
    "data_provider", "standards_setter", "response_authority",
}
RELATIONSHIP_TYPES = {"operating_agreement", "delegation", "shared_program_administration", "oversight", "consultation"}
RELATIONSHIP_STATES = {
    "active_operating_agreement", "adopted_delegation", "county_specific_transition",
    "expired", "unknown", "under_review",
}


def https_url(value: object) -> bool:
    if not isinstance(value, str) or any(ch.isspace() or ord(ch) < 32 for ch in value):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None
    except ValueError:
        return False


def validate_document(document: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return ["root must be a JSON object"]
    if type(document.get("schema_version")) is not int or document.get("schema_version") != 1:
        errors.append("schema_version must be integer 1")
    if document.get("registry_status") not in {"seeded_not_exhaustive", "inventory_in_progress", "coverage_verified"}:
        errors.append("registry_status must explicitly describe coverage maturity")
    policy = document.get("policy")
    expected_policy = {
        "default_authority_status": "candidate",
        "jurisdictional_overlap_allowed": True,
        "county_membership_is_not_a_substitute_for_official_boundary_geometry": True,
        "delegation_must_be_program_and_scope_specific": True,
        "source_collection_authorized": False,
        "publication_authorized": False,
    }
    if not isinstance(policy, dict):
        errors.append("policy must be an object")
    else:
        for key, expected in expected_policy.items():
            if policy.get(key) != expected:
                errors.append(f"policy.{key} must equal {expected!r}")
    authorities = document.get("authorities")
    relationships = document.get("authority_relationships")
    routing = document.get("program_routing")
    if not isinstance(authorities, list) or not authorities:
        return errors + ["authorities must be a non-empty array"]
    if document.get("authority_count") != len(authorities):
        errors.append("authority_count must equal authorities array length")
    if not isinstance(relationships, list) or not isinstance(routing, list):
        return errors + ["authority_relationships and program_routing must be arrays"]

    ids: set[str] = set()
    by_id: dict[str, dict] = {}
    for i, authority in enumerate(authorities):
        label = f"authorities[{i}]"
        if not isinstance(authority, dict):
            errors.append(f"{label} must be an object")
            continue
        aid = authority.get("id")
        if not isinstance(aid, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", aid):
            errors.append(f"{label}.id must be lowercase kebab-case")
        elif aid in ids:
            errors.append(f"{label}.id duplicates {aid!r}")
        else:
            ids.add(aid)
            by_id[aid] = authority
        if not isinstance(authority.get("name"), str) or not authority["name"].strip():
            errors.append(f"{label}.name must be non-empty")
        if authority.get("tier") not in TIERS:
            errors.append(f"{label}.tier is invalid")
        roles = authority.get("role")
        if not isinstance(roles, list) or not roles or any(role not in ROLES for role in roles):
            errors.append(f"{label}.role must contain valid roles")
        if authority.get("verification_status") not in {"candidate", "source_backed", "reviewed", "rejected"}:
            errors.append(f"{label}.verification_status is invalid")
        geography = authority.get("geography")
        if not isinstance(geography, dict) or not isinstance(geography.get("coverage"), str) or not isinstance(geography.get("boundary_source_required"), bool):
            errors.append(f"{label}.geography must identify coverage and boundary evidence requirement")
        if authority.get("tier") == "regional_wmd":
            county_coverage = geography.get("county_coverage")
            if not isinstance(county_coverage, dict) or not isinstance(county_coverage.get("whole_counties"), list) or not isinstance(county_coverage.get("partial_counties"), list):
                errors.append(f"{label}.geography.county_coverage must separate whole and partial counties")
            if geography.get("boundary_source_required") is not True:
                errors.append(f"{label} must require official WMD boundary geometry")
        refs = authority.get("source_refs")
        if not isinstance(refs, list) or not refs or any(not https_url(ref) for ref in refs):
            errors.append(f"{label}.source_refs must contain HTTPS evidence URLs")

    wmd_ids = {"nwfwmd", "srwmd", "sjrwmd", "swfwmd", "sfwmd"}
    present_wmds = {aid for aid, a in by_id.items() if a.get("tier") == "regional_wmd"}
    if present_wmds != wmd_ids:
        errors.append("regional_wmd inventory must identify exactly the five Florida WMDs")
    if len([a for a in authorities if isinstance(a, dict) and a.get("tier") == "federal"]) < 1:
        errors.append("federal tier is missing")
    if len([a for a in authorities if isinstance(a, dict) and a.get("tier") == "state"]) < 1:
        errors.append("state tier is missing")
    if not {"volusia-county", "new-smyrna-beach"}.issubset(ids):
        errors.append("Volusia and New Smyrna Beach proving-ground authorities must remain registered")

    relationship_ids: set[str] = set()
    for i, delegation in enumerate(relationships):
        label = f"authority_relationships[{i}]"
        if not isinstance(delegation, dict):
            errors.append(f"{label} must be an object")
            continue
        did = delegation.get("id")
        if not isinstance(did, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", did) or did in relationship_ids:
            errors.append(f"{label}.id must be unique lowercase kebab-case")
        else:
            relationship_ids.add(did)
        if delegation.get("from_authority") not in ids or delegation.get("to_authority") not in ids:
            errors.append(f"{label} must reference registered authorities")
        if delegation.get("relationship_type") not in RELATIONSHIP_TYPES:
            errors.append(f"{label}.relationship_type is invalid")
        if delegation.get("status") not in RELATIONSHIP_STATES:
            errors.append(f"{label}.status is invalid")
        for field in ("program", "scope"):
            if not isinstance(delegation.get(field), str) or not delegation[field].strip():
                errors.append(f"{label}.{field} must be non-empty")
        effective_date = delegation.get("effective_date")
        if effective_date is not None:
            try:
                if date.fromisoformat(effective_date).isoformat() != effective_date:
                    raise ValueError("not canonical")
            except (TypeError, ValueError):
                errors.append(f"{label}.effective_date must be null or ISO YYYY-MM-DD")
        refs = delegation.get("source_refs")
        if not isinstance(refs, list) or not refs or any(not https_url(ref) for ref in refs):
            errors.append(f"{label}.source_refs must contain HTTPS evidence URLs")
    dep_wmd = {
        d.get("to_authority") for d in relationships
        if isinstance(d, dict) and d.get("from_authority") == "fdep" and d.get("program") == "ERP"
        and d.get("relationship_type") == "operating_agreement" and d.get("to_authority") in wmd_ids
    }
    if dep_wmd != wmd_ids:
        errors.append("DEP/WMD ERP operating-agreement registry must cover all five WMDs")

    for i, rule in enumerate(routing):
        label = f"program_routing[{i}]"
        if not isinstance(rule, dict):
            errors.append(f"{label} must be an object")
            continue
        candidates = rule.get("authority_candidates")
        if not isinstance(candidates, list) or not candidates or any(aid not in ids for aid in candidates):
            errors.append(f"{label}.authority_candidates must reference registered authorities")
        refs = rule.get("source_refs")
        if not isinstance(refs, list) or not refs or any(not https_url(ref) for ref in refs):
            errors.append(f"{label}.source_refs must contain HTTPS evidence URLs")
        if not isinstance(rule.get("decision_inputs"), list) or not rule["decision_inputs"]:
            errors.append(f"{label}.decision_inputs must state routing evidence needed")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", default="config/authority-registry.json")
    args = parser.parse_args()
    try:
        document = loads_strict(Path(args.path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    errors = validate_document(document)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {len(document['authorities'])} candidate authorities, {len(document['authority_relationships'])} authority relationships, {len(document['program_routing'])} program-routing rules; collection/publication remain disabled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
