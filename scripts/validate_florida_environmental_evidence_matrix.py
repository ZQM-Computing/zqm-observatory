#!/usr/bin/env python3
"""Validate the Florida environmental evidence matrix against Observatory registers."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse


def _normalized_url(value: object) -> str | None:
    """Normalize an HTTPS URL for strict source-identity comparison."""
    if not _https(value):
        return None
    parsed = urlparse(value)
    host = (parsed.hostname or "").lower()
    port = parsed.port
    if port == 443:
        port = None
    authority = f"{host}:{port}" if port is not None else host
    path = parsed.path.rstrip("/") or "/"
    return f"https://{authority}{path}{'?' + parsed.query if parsed.query else ''}"


def _same_parent_service(source_url: object, rights_url: object, layer_id: object) -> bool:
    """Return true only when a rights child-layer URL belongs to the source service."""
    if not isinstance(layer_id, int) or isinstance(layer_id, bool):
        return False
    source = urlparse(source_url) if _https(source_url) else None
    rights = urlparse(rights_url) if _https(rights_url) else None
    if source is None or rights is None or rights.path.rstrip("/").split("/")[-1] != str(layer_id):
        return False
    source_base = _normalized_url(f"https://{source.netloc}{source.path}")
    rights_parent = _normalized_url(f"https://{rights.netloc}{rights.path.rsplit('/', 1)[0]}")
    return source_base == rights_parent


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

    authority_ids = {item.get("id") for item in authority_items if isinstance(item, dict)}
    catalog_ids = {item.get("id") for item in catalog_items if isinstance(item, dict)}
    catalog_by_id = {item.get("id"): item for item in catalog_items if isinstance(item, dict)}
    rights_by_id = {item.get("id"): item for item in rights_items if isinstance(item, dict)}
    for index, catalog_source in enumerate(catalog_items):
        if not isinstance(catalog_source, dict) or catalog_source.get("authority_id") not in authority_ids:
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
        if source.get("authority_id") not in authority_ids:
            errors.append(f"{label}.authority_id does not resolve to an authority")
        if not _https(source.get("source_url")):
            errors.append(f"{label}.source_url must be an HTTPS URL")
        catalog_id = source.get("source_catalog_id")
        if catalog_id is not None and catalog_id not in catalog_ids:
            errors.append(f"{label}.source_catalog_id does not resolve")
        elif catalog_id is not None and catalog_by_id[catalog_id].get("authority_id") != source.get("authority_id"):
            errors.append(f"{label}.authority_id does not match its source-catalog authority")
        rights_id = source.get("rights_register_source_id")
        if rights_id is None:
            if source.get("rights_status") != "not_registered_blocked":
                errors.append(f"{label} without a rights ID must remain not_registered_blocked")
            if source.get("rights_linkage") is not None:
                errors.append(f"{label} without a rights ID must have null rights_linkage")
        else:
            rights_record = rights_by_id.get(rights_id)
            if rights_record is None:
                errors.append(f"{label}.rights_register_source_id does not resolve")
            elif rights_record.get("decision") != "BLOCKED_PENDING_REVIEW":
                errors.append(f"{label} rights record must remain BLOCKED_PENDING_REVIEW")
            linkage = source.get("rights_linkage")
            if not isinstance(linkage, dict):
                errors.append(f"{label}.rights_linkage must explicitly classify the source-to-rights relationship")
            else:
                linkage_type = linkage.get("type")
                if linkage_type == "exact_service":
                    if _normalized_url(source.get("source_url")) != _normalized_url(rights_record.get("service_url") if rights_record else None):
                        errors.append(f"{label} exact_service linkage does not match the rights-register service URL")
                elif linkage_type == "child_layer":
                    if not rights_record or not _same_parent_service(source.get("source_url"), rights_record.get("service_url"), linkage.get("layer_id")):
                        errors.append(f"{label} child_layer linkage does not match the rights-register service and layer")
                    elif rights_record.get("layer_id") != linkage.get("layer_id"):
                        errors.append(f"{label} child_layer linkage layer_id does not match the rights record")
                elif linkage_type in {"portal_resolves_to", "derived_from"}:
                    if not _https(linkage.get("evidence_url")) or not isinstance(linkage.get("evidence_note"), str) or not linkage.get("evidence_note", "").strip():
                        errors.append(f"{label} {linkage_type} linkage requires an HTTPS evidence_url and non-empty evidence_note")
                elif linkage_type == "unresolved":
                    if source.get("rights_status") != "blocked_pending_review":
                        errors.append(f"{label} unresolved rights linkage must remain blocked_pending_review")
                    if not isinstance(linkage.get("evidence_note"), str) or not linkage.get("evidence_note", "").strip():
                        errors.append(f"{label} unresolved rights linkage requires an explanatory evidence_note")
                else:
                    errors.append(f"{label}.rights_linkage.type is unsupported")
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
