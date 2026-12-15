#!/usr/bin/env python3
"""Offline, candidate-only reconciliation for two DEP PA layer exports.

This tool never contacts a source, merges records, or emits raw attribute values.
It measures field quality and conservative cross-layer candidate overlap only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

STATEWIDE_SOURCE = "fdep-mapdirect-pa-statewide-layer"
ERP_SOURCE = "fdep-open-data-erp-pa-layer"

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "fdep-pa-reconciliation.json"


def load_config(path: str | Path = DEFAULT_CONFIG) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as stream:
        config = json.load(stream)
    if not isinstance(config, dict) or config.get("schema_version") != 1:
        raise ValueError("reconciliation config must be an object with schema_version 1")
    sources = config.get("sources")
    if not isinstance(sources, dict):
        raise ValueError("reconciliation config must define sources")
    for key in ("statewide_pa", "erp_pa"):
        source = sources.get(key)
        if not isinstance(source, dict) or not isinstance(source.get("source_id"), str):
            raise ValueError(f"reconciliation config is missing sources.{key}.source_id")
        fields = source.get("fields")
        if not isinstance(fields, dict) or not fields:
            raise ValueError(f"reconciliation config is missing sources.{key}.fields")
        for field_group in ("profile_fields", "date_fields", "category_fields"):
            values = source.get(field_group)
            if not isinstance(values, list) or any(not isinstance(item, str) for item in values):
                raise ValueError(f"sources.{key}.{field_group} must be an array of field names")
    rules = config.get("candidate_rules")
    if not isinstance(rules, list) or not rules:
        raise ValueError("reconciliation config must define candidate_rules")
    rule_ids: list[str] = []
    for rule in rules:
        if not isinstance(rule, dict) or not isinstance(rule.get("id"), str):
            raise ValueError("each candidate rule must have a string id")
        rule_ids.append(rule["id"])
        for side in ("left", "right"):
            values = rule.get(side)
            if not isinstance(values, list) or not values or any(not isinstance(item, str) for item in values):
                raise ValueError(f"candidate rule {rule['id']} must define non-empty {side} fields")
    if len(rule_ids) != len(set(rule_ids)):
        raise ValueError("candidate rule ids must be unique")
    return config


def _nonblank(value: Any) -> bool:
    return value is not None and str(value).strip() != ""


def _normalise(value: Any) -> str | None:
    """Trim and case-fold only; do not strip punctuation or infer equivalence."""
    if not _nonblank(value):
        return None
    return str(value).strip().casefold()


def _composite(record: dict[str, Any], fields: list[str]) -> tuple[str, ...] | None:
    values = tuple(_normalise(record.get(field)) for field in fields)
    if any(value is None for value in values):
        return None
    return values  # type: ignore[return-value]


def load_records(path: str | Path) -> list[dict[str, Any]]:
    source = Path(path)
    if source.suffix.lower() == ".csv":
        with source.open("r", encoding="utf-8-sig", newline="") as stream:
            return [dict(row) for row in csv.DictReader(stream)]
    with source.open("r", encoding="utf-8") as stream:
        payload = json.load(stream)
    if isinstance(payload, list):
        records = payload
    elif isinstance(payload, dict) and isinstance(payload.get("features"), list):
        records = payload["features"]
    elif isinstance(payload, dict) and isinstance(payload.get("records"), list):
        records = payload["records"]
    elif isinstance(payload, dict) and payload.get("type") == "FeatureCollection" and isinstance(payload.get("features"), list):
        records = payload["features"]
    else:
        raise ValueError(f"{source}: expected a record array, ArcGIS features, GeoJSON FeatureCollection, or an object containing a records array")
    output: list[dict[str, Any]] = []
    for index, item in enumerate(records):
        if not isinstance(item, dict):
            raise ValueError(f"{source}: record {index} is not an object")
        if isinstance(item.get("attributes"), dict):
            output.append(dict(item["attributes"]))
        elif isinstance(item.get("properties"), dict):
            output.append(dict(item["properties"]))
        else:
            output.append(dict(item))
    return output


def field_profile(records: list[dict[str, Any]], fields: Iterable[str]) -> dict[str, Any]:
    profile: dict[str, Any] = {}
    for field in fields:
        values = [_normalise(record.get(field)) for record in records]
        present = [value for value in values if value is not None]
        counts = Counter(present)
        profile[field] = {
            "present": len(present),
            "null_or_blank": len(records) - len(present),
            "null_rate": round((len(records) - len(present)) / len(records), 6) if records else None,
            "distinct_nonblank": len(counts),
            "duplicate_excess": sum(count - 1 for count in counts.values() if count > 1),
        }
    return profile


def _parse_date(value: Any) -> datetime | None:
    if not _nonblank(value):
        return None
    try:
        if isinstance(value, (int, float)) or re.fullmatch(r"-?\d+(\.\d+)?", str(value).strip()):
            number = float(value)
            # ArcGIS date fields are Unix epoch milliseconds, including older dates.
            return datetime.fromtimestamp(number / 1000, tz=timezone.utc)
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


def date_profiles(records: list[dict[str, Any]], fields: Iterable[str]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for field in fields:
        raw = [record.get(field) for record in records]
        parsed = [value for value in (_parse_date(item) for item in raw) if value is not None]
        result[field] = {
            "present": sum(_nonblank(item) for item in raw),
            "null_or_blank": sum(not _nonblank(item) for item in raw),
            "unparseable_nonblank": sum(_nonblank(item) for item in raw) - len(parsed),
            "min_utc": min(parsed).isoformat() if parsed else None,
            "max_utc": max(parsed).isoformat() if parsed else None,
        }
    return result


def category_profiles(records: list[dict[str, Any]], fields: Iterable[str]) -> dict[str, Any]:
    """Report category cardinality only; never copy source values into a report."""
    result: dict[str, Any] = {}
    for field in fields:
        values = [_normalise(record.get(field)) for record in records]
        present = [value for value in values if value is not None]
        result[field] = {
            "present": len(present),
            "null_or_blank": len(records) - len(present),
            "distinct_nonblank": len(set(present)),
        }
    return result


def compare_candidate(
    left: list[dict[str, Any]],
    right: list[dict[str, Any]],
    left_fields: list[str],
    right_fields: list[str],
) -> dict[str, Any]:
    left_keys = [_composite(record, left_fields) for record in left]
    right_keys = [_composite(record, right_fields) for record in right]
    left_counts = Counter(key for key in left_keys if key is not None)
    right_counts = Counter(key for key in right_keys if key is not None)
    overlap = set(left_counts) & set(right_counts)
    unique_overlap = {key for key in overlap if left_counts[key] == 1 and right_counts[key] == 1}
    ambiguous_overlap = overlap - unique_overlap
    return {
        "left_fields": left_fields,
        "right_fields": right_fields,
        "left_present_records": sum(key is not None for key in left_keys),
        "right_present_records": sum(key is not None for key in right_keys),
        "left_duplicate_excess": sum(count - 1 for count in left_counts.values() if count > 1),
        "right_duplicate_excess": sum(count - 1 for count in right_counts.values() if count > 1),
        "overlapping_distinct_keys": len(overlap),
        "unique_on_both_sides_candidate_keys": len(unique_overlap),
        "ambiguous_overlapping_keys": len(ambiguous_overlap),
        "left_unmatched_distinct_keys": len(set(left_counts) - overlap),
        "right_unmatched_distinct_keys": len(set(right_counts) - overlap),
        "left_unmatched_records": sum(count for key, count in left_counts.items() if key not in overlap),
        "right_unmatched_records": sum(count for key, count in right_counts.items() if key not in overlap),
        "left_records_in_unique_candidate_pairs": len(unique_overlap),
        "right_records_in_unique_candidate_pairs": len(unique_overlap),
        "left_missing_key_records": sum(key is None for key in left_keys),
        "right_missing_key_records": sum(key is None for key in right_keys),
        "unmatched_record_totals_exclude_missing_key_records": True,
        "decision": "candidate_only_not_merged",
        "normalization": "trim_and_casefold_only",
        "warning": "Field-name similarity and unique value overlap do not prove shared identifier semantics.",
    }


def validate_config_object(config: Any) -> dict[str, Any]:
    if not isinstance(config, dict) or config.get("schema_version") != 1:
        raise ValueError("reconciliation config must be an object with schema_version 1")
    sources = config.get("sources")
    if not isinstance(sources, dict):
        raise ValueError("reconciliation config must define sources")
    for key in ("statewide_pa", "erp_pa"):
        source = sources.get(key)
        if not isinstance(source, dict) or not isinstance(source.get("source_id"), str):
            raise ValueError(f"reconciliation config is missing sources.{key}.source_id")
        if not isinstance(source.get("fields"), dict) or not source["fields"]:
            raise ValueError(f"reconciliation config is missing sources.{key}.fields")
        metadata = source.get("metadata")
        if not isinstance(metadata, dict) or not str(metadata.get("url", "")).startswith("https://"):
            raise ValueError(f"sources.{key}.metadata must include an HTTPS URL")
        if not isinstance(metadata.get("max_record_count"), int) or metadata["max_record_count"] <= 0:
            raise ValueError(f"sources.{key}.metadata.max_record_count must be positive")
        if not isinstance(metadata.get("supports_pagination"), bool) or not isinstance(metadata.get("has_attachments"), bool):
            raise ValueError(f"sources.{key}.metadata pagination and attachment flags must be boolean")
        for group in ("profile_fields", "date_fields", "category_fields"):
            values = source.get(group)
            if not isinstance(values, list) or any(not isinstance(item, str) for item in values):
                raise ValueError(f"sources.{key}.{group} must be an array of field names")
    if sources["statewide_pa"]["source_id"] != STATEWIDE_SOURCE or sources["erp_pa"]["source_id"] != ERP_SOURCE:
        raise ValueError("reconciliation config source IDs do not match the supported DEP PA source pair")
    left_fields = set(sources["statewide_pa"]["fields"].values())
    right_fields = set(sources["erp_pa"]["fields"].values())
    for rule in config.get("candidate_rules", []):
        if not isinstance(rule, dict):
            continue
        if any(field not in left_fields for field in rule.get("left", [])):
            raise ValueError(f"candidate rule {rule.get('id')} references an unmapped statewide PA field")
        if any(field not in right_fields for field in rule.get("right", [])):
            raise ValueError(f"candidate rule {rule.get('id')} references an unmapped ERP PA field")
    rules = config.get("candidate_rules")
    if not isinstance(rules, list) or not rules:
        raise ValueError("reconciliation config must define candidate_rules")
    ids: list[str] = []
    for rule in rules:
        if not isinstance(rule, dict) or not isinstance(rule.get("id"), str):
            raise ValueError("each candidate rule must have a string id")
        ids.append(rule["id"])
        for side in ("left", "right"):
            values = rule.get(side)
            if not isinstance(values, list) or not values or any(not isinstance(item, str) for item in values):
                raise ValueError(f"candidate rule {rule['id']} must define non-empty {side} fields")
        if len(rule["left"]) != len(rule["right"]):
            raise ValueError(f"candidate rule {rule['id']} must use equal-width left and right keys")
    if len(ids) != len(set(ids)):
        raise ValueError("candidate rule ids must be unique")
    return config


def validate_extract_manifest(
    manifest: Any,
    statewide_count: int,
    erp_count: int,
    expected_metadata_urls: dict[str, str] | None = None,
) -> dict[str, Any]:
    if manifest is None:
        return {
            "status": "not_provided",
            "sources": {},
            "note": "Extraction provenance is absent; record counts describe only the supplied files.",
        }
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ValueError("extract manifest must be an object with schema_version 1")
    source_entries = manifest.get("sources")
    if not isinstance(source_entries, dict):
        raise ValueError("extract manifest must define sources")
    expected = {
        STATEWIDE_SOURCE: statewide_count,
        ERP_SOURCE: erp_count,
    }
    result: dict[str, Any] = {}
    for source_id, actual_count in expected.items():
        item = source_entries.get(source_id)
        if not isinstance(item, dict):
            raise ValueError(f"extract manifest is missing {source_id}")
        retrieved = item.get("retrieved_at_utc")
        metadata_url = item.get("service_metadata_url")
        metadata_retrieved = item.get("service_metadata_retrieved_at_utc")
        query_parameters = item.get("query_parameters")
        returned = item.get("returned_record_count")
        pagination_complete = item.get("pagination_complete")
        errors = item.get("errors")
        if not isinstance(retrieved, str) or not retrieved.strip():
            raise ValueError(f"{source_id}: retrieved_at_utc is required")
        if not isinstance(metadata_url, str) or not metadata_url.startswith("https://"):
            raise ValueError(f"{source_id}: service_metadata_url must be HTTPS")
        if expected_metadata_urls is not None and metadata_url != expected_metadata_urls.get(source_id):
            raise ValueError(f"{source_id}: service_metadata_url does not match the configured source metadata URL")
        if not isinstance(metadata_retrieved, str) or not metadata_retrieved.strip():
            raise ValueError(f"{source_id}: service_metadata_retrieved_at_utc is required")
        metadata_hash = item.get("service_metadata_sha256")
        if not isinstance(metadata_hash, str) or not re.fullmatch(r"[a-f0-9]{64}", metadata_hash):
            raise ValueError(f"{source_id}: service_metadata_sha256 must be a lowercase SHA-256 hex digest")
        if not isinstance(query_parameters, dict):
            raise ValueError(f"{source_id}: query_parameters must be an object")
        if not isinstance(returned, int) or isinstance(returned, bool) or returned < 0:
            raise ValueError(f"{source_id}: returned_record_count must be a non-negative integer")
        if not isinstance(pagination_complete, bool):
            raise ValueError(f"{source_id}: pagination_complete must be boolean")
        if not isinstance(errors, list):
            raise ValueError(f"{source_id}: errors must be an array")
        query_hash = hashlib.sha256(
            json.dumps(query_parameters, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        count_matches = returned == actual_count
        complete = count_matches and pagination_complete and len(errors) == 0
        result[source_id] = {
            "retrieved_at_utc": retrieved,
            "service_metadata_url": metadata_url,
            "service_metadata_retrieved_at_utc": metadata_retrieved,
            "declared_service_metadata_sha256": item.get("service_metadata_sha256"),
            "query_parameters_sha256": query_hash,
            "returned_record_count": returned,
            "input_record_count": actual_count,
            "record_count_matches": count_matches,
            "declared_pagination_complete": pagination_complete,
            "error_count": len(errors),
            "status": "manifest_consistent" if complete else "partial_or_inconsistent",
        }
    return {
        "status": "manifest_consistent" if all(item["status"] == "manifest_consistent" for item in result.values()) else "partial_or_inconsistent",
        "sources": result,
        "note": "This checks supplied manifest assertions and file counts; it does not independently verify source-side pagination. Query parameter values are not copied into the report; preserve the source manifest privately for reproducibility.",
    }


def reconcile(
    statewide: list[dict[str, Any]],
    erp: list[dict[str, Any]],
    config: dict[str, Any] | None = None,
    extract_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not isinstance(statewide, list) or not isinstance(erp, list):
        raise TypeError("both inputs must be record lists")
    config = config if config is not None else load_config()
    config = validate_config_object(config)
    left_source = config["sources"]["statewide_pa"]
    right_source = config["sources"]["erp_pa"]
    left_id = left_source["source_id"]
    right_id = right_source["source_id"]
    candidates = {
        rule["id"]: compare_candidate(statewide, erp, rule["left"], rule["right"])
        for rule in config["candidate_rules"]
    }
    expected_metadata_urls = {left_id: left_source["metadata"]["url"], right_id: right_source["metadata"]["url"]}
    extraction = validate_extract_manifest(extract_manifest, len(statewide), len(erp), expected_metadata_urls)
    return {
        "schema_version": 1,
        "tool": "fdep-pa-offline-reconciliation",
        "config_id": config.get("id"),
        "run_mode": "offline_no_network",
        "sources": {
            left_id: {
                "record_count": len(statewide),
                "field_profile": field_profile(statewide, left_source["profile_fields"]),
                "date_profile": date_profiles(statewide, left_source["date_fields"]),
                "category_profile": category_profiles(statewide, left_source["category_fields"]),
            },
            right_id: {
                "record_count": len(erp),
                "field_profile": field_profile(erp, right_source["profile_fields"]),
                "date_profile": date_profiles(erp, right_source["date_fields"]),
                "category_distribution": category_profiles(erp, right_source["category_fields"]),
            },
        },
        "candidate_reconciliation": candidates,
        "extract_manifest": extraction,
        "controls": {
            "records_merged": 0,
            "records_written": 0,
            "raw_attribute_values_emitted": False,
            "network_requests_made": 0,
            "identity_semantics_verified": False,
            "source_rights_verified": False,
            "extract_manifest_consistent": extraction["status"] == "manifest_consistent",
            "publication_authorized": False,
            "statewide_permit_completeness_established": False,
        },
        "limitations": [
            "The MapDirect PA layer is described by DEP as statewide PA coverage; the ERP PA layer is explicitly filtered to Environmental Resource Permitting and Beaches and Coastal Systems.",
            "These are application-tracking representations, not a complete issued-permit, exempt-activity, document, inspection, compliance, or enforcement history.",
            "Candidate overlap is not proof of identity. No records are merged or silently deduplicated.",
            "Counts and distributions describe only the supplied exports and their extraction windows.",
            "This tool does not establish automated-capture, transformation, public-display, or redistribution rights.",
            "Do not use party-name, company, job-title, address, comments, usernames, or other personal fields as automatic identity keys.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Reconciliation field and candidate-rule configuration")
    parser.add_argument("--statewide-pa", required=True, type=Path, help="Local export of DEP MapDirect Program Support layer 19")
    parser.add_argument("--erp-pa", required=True, type=Path, help="Local export of DEP OpenData ERP layer 3")
    parser.add_argument("--output", required=True, type=Path, help="Output JSON report path")
    parser.add_argument("--manifest", type=Path, help="Optional private extraction manifest with counts, timestamps, query-parameter hash inputs, pagination, and errors")
    args = parser.parse_args()
    try:
        config = load_config(args.config)
        manifest = json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else None
        report = reconcile(load_records(args.statewide_pa), load_records(args.erp_pa), config, manifest)
    except (OSError, json.JSONDecodeError, csv.Error, ValueError, TypeError) as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "valid": True,
        "output": str(args.output),
        "statewide_pa_records": report["sources"][config["sources"]["statewide_pa"]["source_id"]]["record_count"],
        "erp_pa_records": report["sources"][config["sources"]["erp_pa"]["source_id"]]["record_count"],
        "candidate_rules": len(report["candidate_reconciliation"]),
        "records_merged": 0,
        "network_requests_made": 0,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
