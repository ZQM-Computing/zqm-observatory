#!/usr/bin/env python3
"""Validate the Florida environmental evidence matrix against Observatory registers."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]


def _https(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme == "https" and bool(parsed.hostname) and parsed.username is None and parsed.password is None
    except ValueError:
        return False


def validate_matrix(matrix: object, authorities: object, source_catalog: object, rights: object) -> list[str]:
    errors: list[str] = []
    if not all(isinstance(item, dict) for item in (matrix, authorities, source_catalog, rights)):
        return ["matrix and supporting registers must be JSON objects"]

    policy = matrix.get("policy")
    required_policy = {
        "collection_authorized": False,
        "publication_authorized": False,
        "authenticated_automation_allowed": False,
        "access_control_bypass_allowed": False,
        "unlinked_identifier_enumeration_allowed": False,
        "rights_register_is_authoritative": True,
        "unknown_or_unregistered_rights_block_operations": True,
    }
    if not isinstance(policy, dict):
        errors.append("matrix policy must be an object")
    else:
        for key, expected in required_policy.items():
            if policy.get(key) is not expected:
                errors.append(f"policy.{key} must be {expected!r}")

    sources = matrix.get("sources")
    authority_items = authorities.get("authorities")
    catalog_items = source_catalog.get("sources")
    rights_items = rights.get("sources")
    if not isinstance(sources, list) or not sources:
        return errors + ["sources must be a non-empty array"]
    if not all(isinstance(items, list) for items in (authority_items, catalog_items, rights_items)):
        return errors + ["supporting registers must contain arrays"]

    authority_ids: set[str] = set()
    for index, item in enumerate(authority_items):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            errors.append(f"authorities[{index}].id must be a non-empty string")
        else:
            if item["id"] in authority_ids:
                errors.append(f"authorities[{index}].id duplicates {item['id']!r}")
            authority_ids.add(item["id"])

    catalog_ids: set[str] = set()
    catalog_by_id: dict[str, dict] = {}
    for index, item in enumerate(catalog_items):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            errors.append(f"catalog.sources[{index}].id must be a non-empty string")
        else:
            if item["id"] in catalog_ids:
                errors.append(f"catalog.sources[{index}].id duplicates {item['id']!r}")
            catalog_ids.add(item["id"])
            catalog_by_id[item["id"]] = item

    rights_by_id: dict[str, dict] = {}
    for index, item in enumerate(rights_items):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
            errors.append(f"rights.sources[{index}].id must be a non-empty string")
        else:
            if item["id"] in rights_by_id:
                errors.append(f"rights.sources[{index}].id duplicates {item['id']!r}")
            rights_by_id[item["id"]] = item

    for index, catalog_source in enumerate(catalog_items):
        authority_ref = catalog_source.get("authority_id") if isinstance(catalog_source, dict) else None
        if not isinstance(authority_ref, str) or authority_ref not in authority_ids:
            errors.append(f"catalog.sources[{index}].authority_id does not resolve to an authority")
    seen: set[str] = set()

    for index, source in enumerate(sources):
        label = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{label} must be an object")
            continue
        sid = source.get("id")
        if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", sid) or sid in seen:
            errors.append(f"{label}.id must be unique lowercase kebab-case")
        else:
            seen.add(sid)
        authority_ref = source.get("authority_id")
        if not isinstance(authority_ref, str) or authority_ref not in authority_ids:
            errors.append(f"{label}.authority_id does not resolve to an authority")
        if not _https(source.get("source_url")):
            errors.append(f"{label}.source_url must be an HTTPS URL")
        catalog_id = source.get("source_catalog_id")
        if catalog_id is not None and (
            not isinstance(catalog_id, str) or catalog_id not in catalog_ids
        ):
            errors.append(f"{label}.source_catalog_id does not resolve")
        elif catalog_id is not None and catalog_by_id[catalog_id].get("authority_id") != authority_ref:
            errors.append(f"{label}.authority_id does not match its source-catalog authority")
        rights_ids = source.get("rights_register_source_ids")
        if rights_ids is not None:
            if not isinstance(rights_ids, list) or not rights_ids or any(not isinstance(value, str) or not value for value in rights_ids):
                errors.append(f"{label}.rights_register_source_ids must be a non-empty array of IDs")
            elif len(rights_ids) != len(set(rights_ids)):
                errors.append(f"{label}.rights_register_source_ids must not contain duplicates")
            else:
                if source.get("rights_status") != "blocked_pending_review":
                    errors.append(f"{label} with rights-register IDs must remain blocked_pending_review")
                for child_rights_id in rights_ids:
                    child_record = rights_by_id.get(child_rights_id)
                    if child_record is None:
                        errors.append(f"{label}.rights_register_source_ids contains unresolved ID {child_rights_id!r}")
                    elif child_record.get("decision") != "BLOCKED_PENDING_REVIEW":
                        errors.append(f"{label}.rights_register_source_ids entry {child_rights_id!r} must remain BLOCKED_PENDING_REVIEW")
        rights_id = source.get("rights_register_source_id")
        if isinstance(rights_ids, list) and isinstance(rights_id, str) and rights_id not in rights_ids:
            errors.append(f"{label}.rights_register_source_id must be included in rights_register_source_ids")
        if rights_id is None:
            if source.get("rights_status") != "not_registered_blocked":
                errors.append(f"{label} without a rights ID must remain not_registered_blocked")
        else:
            rights_record = rights_by_id.get(rights_id) if isinstance(rights_id, str) else None
            if rights_record is None:
                errors.append(f"{label}.rights_register_source_id does not resolve")
            elif rights_record.get("decision") != "BLOCKED_PENDING_REVIEW":
                errors.append(f"{label} rights record must remain BLOCKED_PENDING_REVIEW")
            if source.get("rights_status") != "blocked_pending_review":
                errors.append(f"{label} with a rights ID must remain blocked_pending_review")
        if source.get("technical_validation") != "metadata_reviewed" and source.get("discovery_status") == "candidate":
            if source.get("interface_status") != "not_runtime_tested":
                errors.append(f"{label} candidate endpoint must not imply runtime validation")
        if not source.get("known_exclusions"):
            errors.append(f"{label}.known_exclusions must explicitly record coverage limitations")
        if not source.get("next_validation"):
            errors.append(f"{label}.next_validation must not be empty")

    if len(seen) != len(sources):
        errors.append("source IDs must be unique")
    return errors


def main() -> int:
    paths = {
        "matrix": ROOT / "config/florida-environmental-evidence-matrix.json",
        "authorities": ROOT / "config/florida-authority-source-registry.json",
        "catalog": ROOT / "config/authority-source-catalog.json",
        "rights": ROOT / "config/source-rights.json",
    }
    try:
        docs = {key: json.loads(path.read_text(encoding="utf-8")) for key, path in paths.items()}
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: unable to load matrix/register inputs: {exc}", file=sys.stderr)
        return 2
    errors = validate_matrix(docs["matrix"], docs["authorities"], docs["catalog"], docs["rights"])
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: {len(docs['matrix']['sources'])} source rows; authority, catalog, rights, and fail-closed policy references resolve.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
