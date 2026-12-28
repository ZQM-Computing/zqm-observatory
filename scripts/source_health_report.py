#!/usr/bin/env python3
"""Build a local, read-only freshness and reconciliation report from source snapshots.

This tool never contacts source systems, requests records, or changes source rights.
It evaluates previously captured metadata-only/source-reference JSON reports.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_POLICY = Path("config/source-health-policy.json")
SUPPORTED_REPORT_TYPES = {
    "arcgis-layer-metadata-preflight",
    "live-agency-source-reference",
}
VALID_STATUSES = {"OK", "ERROR", "SKIPPED"}


def parse_utc(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def validate_policy(policy: Any) -> dict[str, Any]:
    if not isinstance(policy, dict) or type(policy.get("schema_version")) is not int or policy.get("schema_version") != 1:
        raise ValueError("policy must be an object with schema_version 1")
    default_age = policy.get("default_max_age_hours")
    if type(default_age) not in (int, float) or not math.isfinite(default_age) or default_age <= 0:
        raise ValueError("default_max_age_hours must be a positive number")
    expected = policy.get("expected_sources", [])
    if not isinstance(expected, list):
        raise ValueError("expected_sources must be an array")
    seen: set[str] = set()
    for index, item in enumerate(expected):
        if not isinstance(item, dict):
            raise ValueError(f"expected_sources[{index}] must be an object")
        source_id = item.get("id")
        age = item.get("max_age_hours", default_age)
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError(f"expected_sources[{index}].id must be non-empty")
        if source_id in seen:
            raise ValueError(f"duplicate expected source id: {source_id}")
        if type(age) not in (int, float) or not math.isfinite(age) or age <= 0:
            raise ValueError(f"expected_sources[{index}].max_age_hours must be positive")
        seen.add(source_id)
    return policy


def load_report(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    document = json.loads(raw.decode("utf-8"))
    if not isinstance(document, dict) or type(document.get("schema_version")) is not int or document.get("schema_version") != 1:
        raise ValueError(f"{path}: report must be an object with schema_version 1")
    report_type = document.get("report_type")
    if report_type not in SUPPORTED_REPORT_TYPES:
        raise ValueError(f"{path}: unsupported report_type {report_type!r}")
    if not isinstance(document.get("sources"), list):
        raise ValueError(f"{path}: sources must be an array")
    return document, digest


def reconcile_counts(report: dict[str, Any], path: Path) -> list[str]:
    counts = report.get("counts")
    if not isinstance(counts, dict):
        return [f"{path.name}: report counts object is missing"]
    records = report["sources"]
    expected = {
        "total": len(records),
        "ok": sum(isinstance(x, dict) and x.get("status") == "OK" for x in records),
        "errors": sum(isinstance(x, dict) and x.get("status") == "ERROR" for x in records),
        "skipped": sum(isinstance(x, dict) and x.get("status") == "SKIPPED" for x in records),
    }
    aliases = {"total": ("total", "sources"), "ok": ("ok",), "errors": ("errors",), "skipped": ("skipped",)}
    issues = []
    for key, actual in expected.items():
        present = next((counts[name] for name in aliases[key] if name in counts), None)
        if present is not None and (type(present) is not int or present != actual):
            issues.append(f"{path.name}: counts.{key} reports {present!r}; recomputed {actual}")
    return issues


def build_report(
    reports: list[tuple[Path, dict[str, Any], str]],
    policy: dict[str, Any],
    as_of: datetime | None = None,
) -> dict[str, Any]:
    policy = validate_policy(policy)
    now = as_of or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    now = now.astimezone(timezone.utc)

    latest: dict[str, dict[str, Any]] = {}
    reconciliation_issues: list[str] = []
    input_summaries = []
    for path, document, digest in reports:
        reconciliation_issues.extend(reconcile_counts(document, path))
        input_summaries.append({
            "name": path.name,
            "report_type": document["report_type"],
            "sha256": digest,
            "source_entries": len(document["sources"]),
        })
        for index, item in enumerate(document["sources"]):
            if not isinstance(item, dict):
                reconciliation_issues.append(f"{path.name}: sources[{index}] is not an object")
                continue
            source_id = item.get("source_id")
            status = item.get("status")
            if not isinstance(source_id, str) or not source_id.strip():
                reconciliation_issues.append(f"{path.name}: sources[{index}] has no source_id")
                continue
            if status not in VALID_STATUSES:
                reconciliation_issues.append(f"{path.name}: {source_id} has invalid status {status!r}")
                continue
            observed = parse_utc(item.get("retrieved_at_utc"))
            if observed is None:
                reconciliation_issues.append(f"{path.name}: {source_id} has invalid retrieved_at_utc")
            candidate = {
                "source_id": source_id,
                "title": item.get("title"),
                "publisher": item.get("publisher"),
                "status": status,
                "retrieved_at_utc": observed.isoformat() if observed else None,
                "report_type": document["report_type"],
                "report_name": path.name,
                "reason": item.get("reason"),
                "collection_gate": item.get("collection_gate"),
                "count_status": item.get("count_status"),
            }
            previous = latest.get(source_id)
            candidate_time = observed or datetime.min.replace(tzinfo=timezone.utc)
            previous_time = previous.get("_observed") if previous else None
            if previous is None or candidate_time >= previous_time:
                candidate["_observed"] = candidate_time
                latest[source_id] = candidate

    expected = {item["id"]: item for item in policy.get("expected_sources", [])}
    for source_id in expected:
        latest.setdefault(source_id, {
            "source_id": source_id, "status": "MISSING",
            "retrieved_at_utc": None, "report_type": None, "report_name": None,
            "reason": "No matching source entry found in supplied reports.",
            "collection_gate": None, "count_status": None,
            "_observed": None,
        })

    results = []
    for source_id in sorted(latest):
        item = latest[source_id]
        expected_item = expected.get(source_id, {})
        max_age = expected_item.get("max_age_hours", policy["default_max_age_hours"])
        observed = item.pop("_observed", None)
        age_hours = None
        if observed is not None:
            age_hours = max(0.0, (now - observed).total_seconds() / 3600)
        if item["status"] == "MISSING":
            freshness = "MISSING"
        elif observed is None:
            freshness = "INVALID_TIMESTAMP"
        elif observed > now:
            freshness = "FUTURE_TIMESTAMP"
        elif item["status"] == "ERROR":
            freshness = "SOURCE_ERROR"
        elif item["status"] == "SKIPPED":
            freshness = "SKIPPED"
        elif age_hours > max_age:
            freshness = "STALE"
        else:
            freshness = "CURRENT"
        item.update(
            freshness_state=freshness,
            age_hours=round(age_hours, 3) if age_hours is not None else None,
            max_age_hours=max_age,
            rights_state="UNCHANGED_NOT_REASSESSED",
        )
        results.append(item)

    counts = {state: sum(x["freshness_state"] == state for x in results)
              for state in ("CURRENT", "STALE", "SOURCE_ERROR", "SKIPPED", "MISSING", "INVALID_TIMESTAMP", "FUTURE_TIMESTAMP")}
    return {
        "schema_version": 1,
        "report_type": "source-health-and-reconciliation",
        "generated_at_utc": now.isoformat(),
        "evaluation_mode": "offline_snapshot_analysis_only",
        "safety_scope": {
            "network_requests_made": False,
            "feature_records_requested": False,
            "source_rights_changed": False,
            "collection_or_publication_authorized": False,
            "note": "Freshness indicates only the age/status of a supplied metadata snapshot. It does not establish source completeness, legal rights, data accuracy, or publication eligibility.",
        },
        "inputs": input_summaries,
        "counts": counts,
        "reconciliation": {
            "status": "ISSUES" if reconciliation_issues else "CONSISTENT",
            "issues": reconciliation_issues,
        },
        "sources": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", nargs="+", type=Path, required=True,
                        help="Previously captured metadata-preflight and/or live-source-reference JSON reports.")
    parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    parser.add_argument("--output", type=Path, help="Write report here; stdout if omitted.")
    parser.add_argument("--as-of", help="Optional timezone-aware ISO-8601 evaluation time for reproducible reviews.")
    parser.add_argument("--strict", action="store_true",
                        help="Exit nonzero for stale, failed, missing, invalid, future, or inconsistent observations.")
    args = parser.parse_args()
    try:
        policy = json.loads(args.policy.read_text(encoding="utf-8"))
        loaded = [(path, *load_report(path)) for path in args.reports]
        as_of = parse_utc(args.as_of) if args.as_of else None
        if args.as_of and as_of is None:
            raise ValueError("--as-of must be a timezone-aware ISO-8601 timestamp")
        report = build_report(loaded, policy, as_of=as_of)
        serialized = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(serialized, encoding="utf-8")
        else:
            print(serialized, end="")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: cannot build source health report: {exc}", file=sys.stderr)
        return 2
    print(
        "Source health: "
        + ", ".join(f"{key.lower()}={value}" for key, value in report["counts"].items())
        + f"; reconciliation={report['reconciliation']['status']}.",
        file=sys.stderr,
    )
    unhealthy = any(report["counts"][key] for key in (
        "STALE", "SOURCE_ERROR", "MISSING", "INVALID_TIMESTAMP", "FUTURE_TIMESTAMP"
    ))
    return 1 if args.strict and (unhealthy or report["reconciliation"]["issues"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
