#!/usr/bin/env python3
"""Offline, candidate-only reconciliation for two DEP PA layer exports.

This tool never contacts a source, merges records, or emits raw attribute values.
It measures field quality and conservative cross-layer candidate overlap only.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

STATEWIDE_SOURCE = "fdep-mapdirect-pa-statewide-layer"
ERP_SOURCE = "fdep-open-data-erp-pa-layer"

PROFILE_FIELDS = {
    STATEWIDE_SOURCE: [
        "PK_PROJECT", "AK_SITE", "APP_PER_NO", "PROJ_NO", "PROGRAM",
        "PROGRAM_ABBREV", "AP_RCVD_DT", "ISS_DATE", "EXPIR_DATE",
        "COMP_DATE", "LASTNAME", "FIRSTNAME", "COMPANY", "JOB_TITLE",
        "ADDRESS_1", "CITY", "COUNTY",
    ],
    ERP_SOURCE: [
        "APP_NO", "SITE_ID", "PROJ_NO", "PP_PROJECT_ID", "PROGRAM",
        "PROGRAM_ABBREV", "RCVD_DATE", "ACT_DATE", "EXPIR_DATE",
        "COMP_DATE", "APP_NAME", "COMPANY", "ADDRESS", "CITY",
        "COUNTY_ID", "DISTRICT",
    ],
}
DATE_FIELDS = {
    STATEWIDE_SOURCE: ["AP_RCVD_DT", "ISS_DATE", "EXPIR_DATE", "COMP_DATE"],
    ERP_SOURCE: ["RCVD_DATE", "ACT_DATE", "EXPIR_DATE", "COMP_DATE"],
}
CATEGORY_FIELDS = {
    STATEWIDE_SOURCE: ["PROGRAM", "PROGRAM_ABBREV", "PER_TYPE", "PER_SUB"],
    ERP_SOURCE: ["PROGRAM", "PROGRAM_ABBREV", "PER_TYPE", "PER_SUB"],
}
CANDIDATE_RULES = [
    {
        "id": "application_permit_number",
        "left_fields": ["APP_PER_NO"],
        "right_fields": ["APP_NO"],
        "meaning": "application/permit number",
        "strength": "candidate",
    },
    {
        "id": "site_identifier",
        "left_fields": ["AK_SITE"],
        "right_fields": ["SITE_ID"],
        "meaning": "site identifier",
        "strength": "candidate",
    },
    {
        "id": "project_number",
        "left_fields": ["PROJ_NO"],
        "right_fields": ["PROJ_NO"],
        "meaning": "project number",
        "strength": "candidate",
    },
    {
        "id": "site_plus_project",
        "left_fields": ["AK_SITE", "PROJ_NO"],
        "right_fields": ["SITE_ID", "PROJ_NO"],
        "meaning": "site and project composite",
        "strength": "candidate",
    },
]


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
            seconds = number / 1000 if abs(number) >= 100_000_000_000 else number
            return datetime.fromtimestamp(seconds, tz=timezone.utc)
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
    result: dict[str, Any] = {}
    for field in fields:
        counts = Counter(str(record[field]).strip() for record in records if _nonblank(record.get(field)))
        result[field] = dict(sorted(counts.items(), key=lambda item: item[0]))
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
        "decision": "candidate_only_not_merged",
        "normalization": "trim_and_casefold_only",
        "warning": "Field-name similarity and unique value overlap do not prove shared identifier semantics.",
    }


def reconcile(statewide: list[dict[str, Any]], erp: list[dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(statewide, list) or not isinstance(erp, list):
        raise TypeError("both inputs must be record lists")
    candidates = {
        rule["id"]: compare_candidate(statewide, erp, rule["left_fields"], rule["right_fields"])
        for rule in CANDIDATE_RULES
    }
    return {
        "schema_version": 1,
        "tool": "fdep-pa-offline-reconciliation",
        "run_mode": "offline_no_network",
        "sources": {
            STATEWIDE_SOURCE: {
                "record_count": len(statewide),
                "field_profile": field_profile(statewide, PROFILE_FIELDS[STATEWIDE_SOURCE]),
                "date_profile": date_profiles(statewide, DATE_FIELDS[STATEWIDE_SOURCE]),
                "category_distribution": category_profiles(statewide, CATEGORY_FIELDS[STATEWIDE_SOURCE]),
            },
            ERP_SOURCE: {
                "record_count": len(erp),
                "field_profile": field_profile(erp, PROFILE_FIELDS[ERP_SOURCE]),
                "date_profile": date_profiles(erp, DATE_FIELDS[ERP_SOURCE]),
                "category_distribution": category_profiles(erp, CATEGORY_FIELDS[ERP_SOURCE]),
            },
        },
        "candidate_reconciliation": candidates,
        "controls": {
            "records_merged": 0,
            "records_written": 0,
            "raw_attribute_values_emitted": False,
            "network_requests_made": 0,
            "identity_semantics_verified": False,
            "source_rights_verified": False,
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
    parser.add_argument("--statewide-pa", required=True, type=Path, help="Local export of DEP MapDirect Program Support layer 19")
    parser.add_argument("--erp-pa", required=True, type=Path, help="Local export of DEP OpenData ERP layer 3")
    parser.add_argument("--output", required=True, type=Path, help="Output JSON report path")
    args = parser.parse_args()
    try:
        report = reconcile(load_records(args.statewide_pa), load_records(args.erp_pa))
    except (OSError, json.JSONDecodeError, csv.Error, ValueError, TypeError) as exc:
        parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "valid": True,
        "output": str(args.output),
        "statewide_pa_records": report["sources"][STATEWIDE_SOURCE]["record_count"],
        "erp_pa_records": report["sources"][ERP_SOURCE]["record_count"],
        "candidate_rules": len(report["candidate_reconciliation"]),
        "records_merged": 0,
        "network_requests_made": 0,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
