#!/usr/bin/env python3
"""Validate offline source coverage profiles without making network requests."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def validate_profile(profile: object) -> list[str]:
    """Return deterministic semantic errors not expressible in JSON Schema alone."""
    if not isinstance(profile, dict):
        return ["profile must be a JSON object"]

    errors: list[str] = []
    scope = profile.get("scope")
    universe = profile.get("universe")
    observation = profile.get("observation")
    coverage = profile.get("coverage")
    quality = profile.get("quality")
    if not all(isinstance(value, dict) for value in (scope, universe, observation, coverage, quality)):
        return ["scope, universe, observation, quality, and coverage must be objects"]

    denominator_status = universe.get("denominator_status")
    denominator = universe.get("denominator_count")
    comparable = universe.get("comparable")
    capture_status = observation.get("capture_status")
    record_count = observation.get("record_count")
    unique_count = observation.get("unique_record_count")
    coverage_status = coverage.get("status")
    percentage = coverage.get("percentage")

    if denominator_status == "measured":
        if not isinstance(denominator, int) or isinstance(denominator, bool) or denominator < 0:
            errors.append("a measured denominator requires a non-negative integer denominator_count")
        if not universe.get("denominator_source") or not universe.get("denominator_method") or not universe.get("denominator_observed_at"):
            errors.append("a measured denominator requires denominator_source, denominator_method, and denominator_observed_at")
        if comparable is not True:
            errors.append("a measured denominator must explicitly be comparable")
    elif denominator_status in {"unknown", "not_applicable"}:
        if denominator is not None:
            errors.append("an unknown or not-applicable denominator must have denominator_count=null")
        if percentage is not None:
            errors.append("coverage percentage must be null when the denominator is not measured")
        if coverage_status == "complete":
            errors.append("coverage cannot be complete without a measured denominator")
    else:
        errors.append("denominator_status must be measured, unknown, or not_applicable")

    for name, value in (("record_count", record_count), ("unique_record_count", unique_count)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            errors.append(f"observation.{name} must be a non-negative integer")
    if isinstance(record_count, int) and isinstance(unique_count, int):
        if unique_count > record_count:
            errors.append("unique_record_count cannot exceed record_count")
    if isinstance(quality.get("duplicate_count"), int) and isinstance(record_count, int):
        if quality["duplicate_count"] > record_count:
            errors.append("duplicate_count cannot exceed record_count")
    if isinstance(quality.get("rejected_count"), int) and isinstance(record_count, int):
        if quality["rejected_count"] > record_count:
            errors.append("rejected_count cannot exceed record_count")

    if capture_status == "complete":
        if not observation.get("capture_id") or not observation.get("captured_at") or not observation.get("lineage_reference"):
            errors.append("a complete capture requires capture_id, captured_at, and lineage_reference")
    if capture_status == "out_of_scope":
        if percentage is not None:
            errors.append("out_of_scope coverage must not include a percentage")
        if coverage_status != "out_of_scope":
            errors.append("out_of_scope capture must produce out_of_scope coverage")
    elif capture_status == "stale":
        if percentage is not None:
            errors.append("stale coverage must not include a percentage")
        if coverage_status != "stale":
            errors.append("stale capture must produce stale coverage")
    elif capture_status == "inaccessible":
        if percentage is not None:
            errors.append("inaccessible coverage must not include a percentage")
        if coverage_status != "inaccessible":
            errors.append("inaccessible capture must produce inaccessible coverage")
    elif capture_status in {"failed", "incomplete", "not_attempted"}:
        expected_status = "incomplete" if capture_status == "incomplete" else "unknown"
        if coverage_status != expected_status:
            errors.append(f"{capture_status} capture must produce {expected_status} coverage")
        if coverage_status == "complete":
            errors.append("failed, incomplete, or unattempted capture cannot produce complete coverage")
        if percentage is not None:
            errors.append("partial or absent capture cannot claim a coverage percentage")
    elif capture_status == "complete":
        if denominator_status == "measured" and comparable is True and isinstance(denominator, int) and denominator > 0:
            if isinstance(unique_count, int) and unique_count > denominator:
                errors.append("unique_record_count cannot exceed the comparable denominator")
            expected = (unique_count / denominator) * 100 if isinstance(unique_count, int) else math.nan
            if percentage is None or not isinstance(percentage, (int, float)) or isinstance(percentage, bool):
                errors.append("complete comparable capture requires a numeric coverage percentage")
            elif not math.isclose(float(percentage), expected, rel_tol=0, abs_tol=0.000001):
                errors.append("coverage percentage does not match unique_record_count / denominator_count")
            if coverage_status == "complete" and unique_count != denominator:
                errors.append("coverage status complete requires unique_record_count to equal denominator_count")
            if coverage_status == "incomplete" and unique_count == denominator:
                errors.append("coverage status incomplete conflicts with a fully matched denominator")
        else:
            if percentage is not None:
                errors.append("coverage percentage requires a measured, comparable denominator")
            if coverage_status == "complete":
                errors.append("coverage cannot be complete without a measured, comparable denominator")
    else:
        errors.append("observation.capture_status is not recognized")

    if coverage_status not in {"complete", "incomplete", "unknown", "stale", "inaccessible", "out_of_scope", "not_applicable"}:
        errors.append("coverage.status is not recognized")
    if percentage is not None and (
        not isinstance(percentage, (int, float)) or isinstance(percentage, bool) or not 0 <= percentage <= 100
    ):
        errors.append("coverage.percentage must be null or a number from 0 to 100")

    if capture_status == "complete" and quality.get("schema_conformance") == "fail" and coverage_status == "complete":
        errors.append("schema conformance failure prevents a complete coverage claim")
    if not isinstance(scope.get("source_id"), str) or not scope["source_id"].strip():
        errors.append("scope.source_id is required")
    if not isinstance(scope.get("record_class"), str) or not scope["record_class"].strip():
        errors.append("scope.record_class is required")
    if not isinstance(coverage.get("limitations"), list):
        errors.append("coverage.limitations must be an array")
    if quality.get("duplicate_count") is not None and (
        not isinstance(quality.get("duplicate_count"), int)
        or isinstance(quality.get("duplicate_count"), bool)
        or quality["duplicate_count"] < 0
    ):
        errors.append("quality.duplicate_count must be null or a non-negative integer")
    if quality.get("rejected_count") is not None and (
        not isinstance(quality.get("rejected_count"), int)
        or isinstance(quality.get("rejected_count"), bool)
        or quality["rejected_count"] < 0
    ):
        errors.append("quality.rejected_count must be null or a non-negative integer")
    operational = profile.get("operational_health")
    if operational is not None:
        if not isinstance(operational, dict):
            errors.append("operational_health must be an object when supplied")
        else:
            states = {"CURRENT", "STALE", "SOURCE_ERROR", "SKIPPED", "MISSING", "INVALID_TIMESTAMP", "FUTURE_TIMESTAMP"}
            if operational.get("freshness_state") not in states:
                errors.append("operational_health.freshness_state is not recognized")
            if not isinstance(operational.get("source_health_id"), str) or not operational["source_health_id"].strip():
                errors.append("operational_health.source_health_id is required")
            digest = operational.get("report_sha256")
            if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
                errors.append("operational_health.report_sha256 must be a lowercase SHA-256 digest")
            if operational.get("report_reconciliation_status") not in {"CONSISTENT", "ISSUES"}:
                errors.append("operational_health.report_reconciliation_status is not recognized")
            issue_count = operational.get("report_reconciliation_issue_count")
            if not isinstance(issue_count, int) or isinstance(issue_count, bool) or issue_count < 0:
                errors.append("operational_health.report_reconciliation_issue_count must be a non-negative integer")
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "config/source-coverage-profile.example.json"
    try:
        profile: Any = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: unable to load profile: {exc}", file=sys.stderr)
        return 2
    errors = validate_profile(profile)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"OK: source coverage profile {profile.get('profile_id', '<unnamed>')} is semantically consistent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
