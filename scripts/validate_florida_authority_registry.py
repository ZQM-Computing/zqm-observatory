#!/usr/bin/env python3
"""Validate the Florida authority/source inventory without network access.

This is a structural control only. It does not test source reachability,
record completeness, legal rights, factual accuracy, or publication approval.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / "config" / "florida-authority-source-registry.json"

STATE_FIELDS = {
    "discovery": "discovery",
    "access": "access",
    "integration": "integration",
    "coverage": "coverage",
    "parity": "parity",
    "documents": "documents",
    "freshness": "freshness",
}
RIGHTS_OPERATIONS = (
    "automated_capture",
    "transformation",
    "public_display",
    "raw_redistribution",
    "derived_redistribution",
)


def load_registry(path: str | Path = DEFAULT_REGISTRY) -> Any:
    with Path(path).open("r", encoding="utf-8") as stream:
        return json.load(stream)


def _unique_string_ids(items: list[Any], kind: str, errors: list[str]) -> set[str]:
    valid_ids: list[str] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        identifier = item.get("id")
        if not isinstance(identifier, str) or not identifier.strip():
            errors.append(f"{kind} at index {index}: id is required")
            continue
        valid_ids.append(identifier)
    if len(valid_ids) != len(set(valid_ids)):
        duplicate_label = "source-system" if kind == "source" else kind
        errors.append(f"{duplicate_label} ids must be unique")
    return set(valid_ids)


def validate_registry(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["registry root must be an object"]
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if data.get("registry_id") != "florida-environmental-water-management":
        errors.append("unexpected registry_id")
    scope = data.get("scope")
    if not isinstance(scope, dict) or scope.get("completeness_claim") != "none":
        errors.append("initial registry must not claim statewide completeness")

    authorities = data.get("authorities")
    sources = data.get("source_systems")
    if not isinstance(authorities, list) or not authorities:
        errors.append("authorities must be a non-empty array")
        authorities = []
    if not isinstance(sources, list) or not sources:
        errors.append("source_systems must be a non-empty array")
        sources = []

    authority_ids = _unique_string_ids(authorities, "authority", errors)
    _unique_string_ids(sources, "source", errors)

    states = data.get("controlled_states", {})
    if not isinstance(states, dict):
        errors.append("controlled_states must be an object")
        states = {}
    for source in sources:
        if not isinstance(source, dict):
            errors.append("each source_system must be an object")
            continue
        sid = source.get("id", "<missing-id>")
        authority_id = source.get("authority_id")
        if not isinstance(authority_id, str) or authority_id not in authority_ids:
            errors.append(f"{sid}: authority_id does not reference a registered authority")
        for field, state_key in STATE_FIELDS.items():
            allowed = states.get(state_key, [])
            if not isinstance(allowed, list) or source.get(field) not in allowed:
                errors.append(f"{sid}: invalid {field} state {source.get(field)!r}")
        for field in ("name", "url", "evidence_date"):
            if not isinstance(source.get(field), str) or not source[field].strip():
                errors.append(f"{sid}: {field} is required")
        if isinstance(source.get("url"), str) and not source["url"].startswith("https://"):
            errors.append(f"{sid}: source url must use https")
        evidence = source.get("evidence_urls")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{sid}: at least one evidence_url is required")
        elif any(not isinstance(url, str) or not url.startswith("https://") for url in evidence):
            errors.append(f"{sid}: evidence_urls must all use https")
        if source.get("rights_state") != "unknown":
            errors.append(f"{sid}: rights_state must remain unknown until operation-specific review")
        operation_rights = source.get("operation_rights")
        if not isinstance(operation_rights, dict):
            errors.append(f"{sid}: operation_rights must be an object")
        else:
            if set(operation_rights) != set(RIGHTS_OPERATIONS):
                errors.append(f"{sid}: operation_rights must enumerate exactly {', '.join(RIGHTS_OPERATIONS)}")
            for operation, decision in operation_rights.items():
                if decision != "unknown":
                    errors.append(f"{sid}: {operation} must remain unknown pending source-specific review")

    for authority in authorities:
        if not isinstance(authority, dict):
            errors.append("each authority must be an object")
            continue
        aid = authority.get("id", "<missing-id>")
        if not authority.get("name") or not authority.get("authority_level"):
            errors.append(f"{aid}: name and authority_level are required")
        if authority.get("inventory_state") not in ("verified", "discovered", "inventory_incomplete", "not_assessed"):
            errors.append(f"{aid}: invalid inventory_state")
        evidence = authority.get("evidence_urls")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{aid}: at least one evidence_url is required")

    contexts = data.get("context_sources", [])
    if not isinstance(contexts, list):
        errors.append("context_sources must be an array")
        contexts = []
    for index, context in enumerate(contexts):
        if not isinstance(context, dict):
            errors.append(f"context source at index {index} must be an object")
            continue
        if context.get("rights") != "unknown":
            errors.append(f"{context.get('id', '<missing-id>')}: context-source rights must remain unknown")
        if not str(context.get("url", "")).startswith("https://"):
            errors.append(f"{context.get('id', '<missing-id>')}: context-source url must use https")

    return errors


def coverage_summary(data: Any) -> dict[str, Any]:
    """Return a safe summary even when the registry root is malformed."""
    if not isinstance(data, dict):
        return {
            "registry_id": None,
            "reviewed_on": None,
            "authority_count": 0,
            "source_system_count": 0,
            "context_source_count": 0,
            "integration_states": {},
            "access_states": {},
            "coverage_states": {},
            "rights_approved_source_operations": 0,
            "statewide_completeness_claimed": False,
            "note": "Invalid registry root; no coverage summary can be derived."
        }
    raw_sources = data.get("source_systems", [])
    sources = [source for source in raw_sources if isinstance(source, dict)] if isinstance(raw_sources, list) else []
    authorities = data.get("authorities", [])
    contexts = data.get("context_sources", [])
    def summary_key(value: Any) -> Any:
        if isinstance(value, (str, int, float, bool)) or value is None:
            return value
        return "<invalid>"

    return {
        "registry_id": data.get("registry_id"),
        "reviewed_on": data.get("reviewed_on"),
        "authority_count": len(authorities) if isinstance(authorities, list) else 0,
        "source_system_count": len(raw_sources) if isinstance(raw_sources, list) else 0,
        "context_source_count": len(contexts) if isinstance(contexts, list) else 0,
        "integration_states": dict(sorted(Counter(summary_key(s.get("integration", "<missing>")) for s in sources).items(), key=lambda item: str(item[0]))),
        "access_states": dict(sorted(Counter(summary_key(s.get("access", "<missing>")) for s in sources).items(), key=lambda item: str(item[0]))),
        "coverage_states": dict(sorted(Counter(summary_key(s.get("coverage", "<missing>")) for s in sources).items(), key=lambda item: str(item[0]))),
        "rights_approved_source_operations": 0,
        "statewide_completeness_claimed": False,
        "note": "Inventory counts are not permit counts or coverage denominators. No statewide completeness or publication rights are established."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    args = parser.parse_args()
    try:
        data = load_registry(args.registry)
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"valid": False, "errors": [str(exc)]}, indent=2))
        return 1
    errors = validate_registry(data)
    result = {"valid": not errors, "errors": errors, "summary": coverage_summary(data)}
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
