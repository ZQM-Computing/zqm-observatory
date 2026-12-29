#!/usr/bin/env python3
"""Assess a local GeoJSON snapshot against an explicit source-specific QA profile.

Offline only: reads local files, makes no network requests, and never changes
the input snapshot or source registers. This is screening QA, not certification.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

GEOMETRY_TYPES = {"Point", "MultiPoint", "LineString", "MultiLineString", "Polygon", "MultiPolygon", "GeometryCollection"}
MAX_GEOMETRY_NESTING_DEPTH = 32


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _parse_temporal(value: Any) -> date | None:
    # ArcGIS REST date attributes are commonly serialized as epoch milliseconds;
    # RFC 7946 producers may instead emit ISO date/date-time strings.
    if _is_number(value):
        try:
            return datetime.fromtimestamp(float(value) / 1000.0, tz=timezone.utc).date()
        except (OverflowError, OSError, ValueError):
            return None
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        if len(value) == 10:
            return date.fromisoformat(value)
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.date()
    except ValueError:
        return None


def _positions(
    coords: Any, path: str, errors: list[str], depth: int = 0
) -> list[tuple[float, float]]:
    found: list[tuple[float, float]] = []
    if depth > MAX_GEOMETRY_NESTING_DEPTH:
        errors.append(f"{path}: coordinate nesting exceeds the safety limit")
        return found
    if not isinstance(coords, list) or not coords:
        errors.append(f"{path}: coordinates must be a non-empty array")
        return found
    # A position is a numeric coordinate tuple; otherwise recurse into nested arrays.
    if len(coords) >= 2 and _is_number(coords[0]) and _is_number(coords[1]):
        if any(not _is_number(value) for value in coords):
            errors.append(f"{path}: every coordinate ordinate must be a finite number")
            return found
        if not (-180 <= coords[0] <= 180 and -90 <= coords[1] <= 90):
            errors.append(f"{path}: coordinate is outside CRS84 longitude/latitude bounds")
        found.append((float(coords[0]), float(coords[1])))
        return found
    for index, child in enumerate(coords):
        found.extend(_positions(child, f"{path}[{index}]", errors, depth + 1))
    return found


def _valid_position(value: Any) -> bool:
    return isinstance(value, list) and len(value) >= 2 and all(_is_number(ordinate) for ordinate in value)


def _geometry_issues(
    geometry: Any, label: str, depth: int = 0
) -> tuple[list[str], list[tuple[float, float]]]:
    issues: list[str] = []
    if depth > MAX_GEOMETRY_NESTING_DEPTH:
        return [f"{label}: geometry nesting exceeds the safety limit"], []
    positions: list[tuple[float, float]] = []
    if not isinstance(geometry, dict):
        return [f"{label}: geometry must be an object (null geometry is not assessable)"], positions
    kind = geometry.get("type")
    if not isinstance(kind, str) or kind not in GEOMETRY_TYPES:
        return [f"{label}: unsupported or missing geometry type {kind!r}"], positions
    if kind == "GeometryCollection":
        items = geometry.get("geometries")
        if not isinstance(items, list):
            return [f"{label}: GeometryCollection.geometries must be an array"], positions
        for index, item in enumerate(items):
            child_issues, child_positions = _geometry_issues(item, f"{label}.geometries[{index}]", depth + 1)
            issues.extend(child_issues)
            positions.extend(child_positions)
        return issues, positions

    coords = geometry.get("coordinates")
    positions = _positions(coords, f"{label}.coordinates", issues)
    if kind == "Point":
        if not _valid_position(coords):
            issues.append(f"{label}: Point coordinates must be one numeric position")
    elif kind == "MultiPoint":
        if not isinstance(coords, list) or not coords or any(not _valid_position(point) for point in coords):
            issues.append(f"{label}: MultiPoint must contain numeric positions")
    elif kind == "LineString":
        if not isinstance(coords, list) or len(coords) < 2 or any(not _valid_position(point) for point in coords):
            issues.append(f"{label}: LineString must contain at least two numeric positions")
    elif kind == "MultiLineString":
        if not isinstance(coords, list) or not coords or any(
            not isinstance(line, list) or len(line) < 2 or any(not _valid_position(point) for point in line)
            for line in coords
        ):
            issues.append(f"{label}: every MultiLineString part must contain at least two numeric positions")
    elif kind == "Polygon":
        if not isinstance(coords, list) or not coords:
            issues.append(f"{label}: Polygon must contain at least one linear ring")
        else:
            for ring_index, ring in enumerate(coords):
                if not isinstance(ring, list) or len(ring) < 4 or any(not _valid_position(point) for point in ring):
                    issues.append(f"{label}: Polygon ring {ring_index} must contain at least four numeric positions")
                elif ring[0] != ring[-1]:
                    issues.append(f"{label}: Polygon ring {ring_index} is not closed")
    elif kind == "MultiPolygon":
        if not isinstance(coords, list) or not coords:
            issues.append(f"{label}: MultiPolygon must contain at least one polygon")
        else:
            for polygon_index, polygon in enumerate(coords):
                if not isinstance(polygon, list) or not polygon:
                    issues.append(f"{label}: MultiPolygon part {polygon_index} has no rings")
                    continue
                for ring_index, ring in enumerate(polygon):
                    if not isinstance(ring, list) or len(ring) < 4 or any(not _valid_position(point) for point in ring):
                        issues.append(f"{label}: MultiPolygon part {polygon_index} ring {ring_index} needs at least four numeric positions")
                    elif ring[0] != ring[-1]:
                        issues.append(f"{label}: MultiPolygon part {polygon_index} ring {ring_index} is not closed")
    return issues, positions


def validate_profile(profile: Any) -> list[str]:
    if not isinstance(profile, dict):
        return ["profile must be an object"]
    errors: list[str] = []
    if type(profile.get("schema_version")) is not int or profile.get("schema_version") != 1:
        errors.append("schema_version must be integer 1")
    for key in ("profile_id", "source_id", "record_class"):
        if not isinstance(profile.get(key), str) or not profile[key].strip():
            errors.append(f"{key} must be a non-empty string")
    for key in ("required_properties", "identifier_fields", "expected_properties", "allowed_geometry_types"):
        if key not in profile or not isinstance(profile[key], list) or any(not isinstance(v, str) or not v for v in profile[key]):
            errors.append(f"{key} must be an array of non-empty strings")
    if errors:
        return errors
    if profile.get("identifier_fields") and len(profile["identifier_fields"]) != 1:
        errors.append("identifier_fields must contain exactly one authoritative identifier field")
    for key in ("required_properties", "identifier_fields", "expected_properties", "allowed_geometry_types"):
        values = profile.get(key, [])
        if isinstance(values, list) and all(isinstance(value, str) for value in values) and len(values) != len(set(values)):
            errors.append(f"{key} must not contain duplicates")
    if any(value not in GEOMETRY_TYPES for value in profile.get("allowed_geometry_types", []) if isinstance(value, str)):
        errors.append("allowed_geometry_types contains an unsupported GeoJSON geometry type")
    expected_fields = set(profile.get("expected_properties", []))
    required_fields = set(profile.get("required_properties", []))
    if expected_fields and not required_fields.issubset(expected_fields):
        errors.append("expected_properties must include every required property")
    if expected_fields and profile.get("identifier_fields") and profile["identifier_fields"][0] not in expected_fields:
        errors.append("expected_properties must include the authoritative identifier field")
    if not profile.get("allowed_geometry_types"):
        errors.append("allowed_geometry_types must name at least one reviewed geometry type")
    if profile.get("allow_unexpected_properties") is False and not profile.get("expected_properties"):
        errors.append("expected_properties must be non-empty when unexpected properties are disallowed")
    if not isinstance(profile.get("allow_unexpected_properties"), bool):
        errors.append("allow_unexpected_properties must be a boolean")
    extent = profile.get("geographic_extent")
    if extent is not None and (
        not isinstance(extent, list) or len(extent) != 4 or not all(_is_number(v) for v in extent)
        or extent[0] > extent[2] or extent[1] > extent[3]
        or extent[0] < -180 or extent[2] > 180 or extent[1] < -90 or extent[3] > 90
    ):
        errors.append("geographic_extent must be [west,south,east,north] within CRS84 bounds")
    temporal = profile.get("temporal")
    if temporal is not None:
        if not isinstance(temporal, dict) or not isinstance(temporal.get("field"), str) or not temporal["field"]:
            errors.append("temporal must contain a non-empty field")
        else:
            for key in ("minimum", "maximum"):
                if temporal.get(key) is not None and _parse_temporal(temporal[key]) is None:
                    errors.append(f"temporal.{key} must be an ISO date or timezone-aware datetime")
            if temporal.get("minimum") and temporal.get("maximum") and _parse_temporal(temporal["minimum"]) and _parse_temporal(temporal["maximum"]) and _parse_temporal(temporal["minimum"]) > _parse_temporal(temporal["maximum"]):
                errors.append("temporal.minimum must not be later than temporal.maximum")
            if temporal.get("max_gap_days") is not None and (
                not isinstance(temporal["max_gap_days"], int) or isinstance(temporal["max_gap_days"], bool) or temporal["max_gap_days"] < 1
            ):
                errors.append("temporal.max_gap_days must be a positive integer")
    domains = profile.get("allowed_values", {})
    if not isinstance(domains, dict) or any(not isinstance(k, str) or not isinstance(v, list) for k, v in domains.items()):
        errors.append("allowed_values must map property names to arrays")
    return errors


def assess(snapshot: Any, profile: dict[str, Any], snapshot_bytes: bytes, as_of: datetime | None = None) -> dict[str, Any]:
    profile_errors = validate_profile(profile)
    if profile_errors:
        raise ValueError("invalid QA profile: " + "; ".join(profile_errors))
    if not isinstance(snapshot, dict) or snapshot.get("type") != "FeatureCollection" or not isinstance(snapshot.get("features"), list):
        raise ValueError("snapshot must be a GeoJSON FeatureCollection with a features array")

    features = snapshot["features"]
    required = set(profile.get("required_properties", []))
    expected = set(profile.get("expected_properties", []))
    identifiers = profile.get("identifier_fields", [])
    identifier = identifiers[0] if identifiers else None
    allowed_geometry = set(profile.get("allowed_geometry_types", list(GEOMETRY_TYPES)))
    domains = profile.get("allowed_values", {})
    allow_extra = profile.get("allow_unexpected_properties", True)
    extent = profile.get("geographic_extent")
    temporal = profile.get("temporal")
    timestamp = as_of or datetime.now(timezone.utc)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    observed_at = timestamp.astimezone(timezone.utc).isoformat()

    missing_required = 0
    missing_expected = 0
    unexpected_fields: set[str] = set()
    null_counts: dict[str, int] = {}
    seen_ids: set[str] = set()
    duplicate_ids = 0
    missing_ids = 0
    invalid_geometries = 0
    unexpected_geometry_types: dict[str, int] = {}
    outside_extent = 0
    domain_violations: dict[str, int] = {}
    missing_temporal_values = 0
    invalid_dates = 0
    outside_time_window = 0
    temporal_dates: list[date] = []
    errors: list[str] = []
    invalid_feature_records = 0
    feature_count = len(features)

    for index, feature in enumerate(features):
        label = f"features[{index}]"
        if not isinstance(feature, dict) or feature.get("type") != "Feature":
            invalid_feature_records += 1
            errors.append(f"{label}: must be a GeoJSON Feature")
            continue
        props = feature.get("properties")
        if not isinstance(props, dict):
            invalid_feature_records += 1
            errors.append(f"{label}: properties must be an object")
            continue
        keys = set(props)
        absent = required - keys
        missing_required += len(absent)
        missing_required += sum(
            1 for key in required & keys
            if props.get(key) is None or (isinstance(props.get(key), str) and not props[key].strip())
        )
        missing_expected += len(expected - keys)
        unexpected_fields.update(keys - expected if expected else set())
        for key, value in props.items():
            if value is None or (isinstance(value, str) and not value.strip()):
                null_counts[key] = null_counts.get(key, 0) + 1
        if identifier:
            raw_id = props.get(identifier)
            if raw_id is None or (isinstance(raw_id, str) and not raw_id.strip()):
                missing_ids += 1
            else:
                stable_id = str(raw_id)
                if stable_id in seen_ids:
                    duplicate_ids += 1
                seen_ids.add(stable_id)
        geometry = feature.get("geometry")
        kind = geometry.get("type") if isinstance(geometry, dict) else "missing"
        if not isinstance(kind, str) or kind not in allowed_geometry:
            unexpected_geometry_types[str(kind)] = unexpected_geometry_types.get(str(kind), 0) + 1
        geometry_errors, positions = _geometry_issues(geometry, label)
        if geometry_errors or not isinstance(kind, str) or kind not in allowed_geometry:
            invalid_geometries += 1
            errors.extend(geometry_errors[:5])
        if extent and positions:
            west, south, east, north = extent
            if any(not (west <= x <= east and south <= y <= north) for x, y in positions):
                outside_extent += 1
        for field, allowed in domains.items():
            if field in props and props[field] is not None and props[field] not in allowed:
                domain_violations[field] = domain_violations.get(field, 0) + 1
        if temporal:
            temporal_value = props.get(temporal["field"])
            if temporal["field"] not in props or temporal_value is None or (
                isinstance(temporal_value, str) and not temporal_value.strip()
            ):
                missing_temporal_values += 1
            else:
                parsed = _parse_temporal(temporal_value)
                if parsed is None:
                    invalid_dates += 1
                else:
                    temporal_dates.append(parsed)
                    if temporal.get("minimum") and parsed < _parse_temporal(temporal["minimum"]):
                        outside_time_window += 1
                    if temporal.get("maximum") and parsed > _parse_temporal(temporal["maximum"]):
                        outside_time_window += 1

    temporal_gap_count = 0
    if temporal and temporal.get("max_gap_days") and temporal_dates:
        ordered = sorted(set(temporal_dates))
        temporal_gap_count = sum((right - left).days > temporal["max_gap_days"] for left, right in zip(ordered, ordered[1:]))

    quality_checks = {
        "feature_collection_structure": True,
        "nonempty_snapshot": feature_count > 0,
        "feature_records": invalid_feature_records == 0,
        "required_properties": missing_required == 0 if required else None,
        "expected_schema": (
            missing_expected == 0 and (allow_extra or not unexpected_fields)
        ) if expected else None,
        "identifier_presence": missing_ids == 0 if identifier else None,
        "identifier_uniqueness": duplicate_ids == 0 if identifier else None,
        "geometry_structure": invalid_geometries == 0,
        "geographic_extent": outside_extent == 0 if extent else None,
        "coded_value_domains": not domain_violations if domains else None,
        "temporal_values": (
            missing_temporal_values == 0 and invalid_dates == 0
        ) if temporal else None,
        "temporal_window": (
            outside_time_window == 0
            if temporal and (temporal.get("minimum") or temporal.get("maximum")) else None
        ),
    }
    hard_failures = [name for name, passed in quality_checks.items() if passed is False]
    return {
        "schema_version": 1,
        "report_type": "source-specific-data-quality",
        "status": "failed" if hard_failures else "passed_with_limitations",
        "generated_at_utc": observed_at,
        "profile_id": profile["profile_id"],
        "source_id": profile["source_id"],
        "record_class": profile["record_class"],
        "snapshot": {
            "sha256": hashlib.sha256(snapshot_bytes).hexdigest(),
            "feature_count": feature_count,
            "input_format": "GeoJSON FeatureCollection",
            "crs_assumption": "OGC:CRS84 per RFC 7946; coordinates interpreted as longitude, latitude",
        },
        "counts": {
            "invalid_feature_records": invalid_feature_records,
            "missing_required_property_values": missing_required,
            "missing_expected_properties": missing_expected,
            "unexpected_property_names": sorted(unexpected_fields),
            "missing_identifiers": missing_ids,
            "duplicate_identifiers": duplicate_ids,
            "invalid_geometries": invalid_geometries,
            "unexpected_geometry_types": unexpected_geometry_types,
            "features_outside_declared_extent": outside_extent if extent else None,
            "null_or_blank_values_by_property": null_counts,
            "coded_value_domain_violations": domain_violations,
            "missing_temporal_values": missing_temporal_values,
            "invalid_temporal_values": invalid_dates,
            "temporal_values_outside_window": outside_time_window,
            "temporal_gaps_exceeding_max_days": temporal_gap_count if temporal and temporal.get("max_gap_days") else None,
        },
        "checks": quality_checks,
        "limitations": [
            "GeoJSON input is assumed to use CRS84 longitude/latitude; source CRS metadata is not transformed or independently verified.",
            "Geometry checks validate coordinate structure, ranges, and ring closure only; self-intersection, topology, positional accuracy, and network connectivity are not assessed.",
            "A bounding-box extent is a coarse geographic screen, not a jurisdiction-boundary test.",
            "Temporal gap counts describe gaps between distinct observed dates; they do not prove missing source records or expected reporting cadence.",
            "Passing checks establish conformance to this profile only, not source completeness, factual accuracy, legal status, rights, privacy safety, or publication eligibility.",
            "The profile must be based on reviewed source metadata and permitted record-level evidence; this tool does not authorize collection.",
        ],
        "errors": errors[:100],
    }


def _ensure_distinct_output(output_path: Path, protected_paths: list[Path]) -> None:
    """Prevent a report path from replacing an input snapshot or QA profile."""
    output_resolved = output_path.resolve()
    for protected_path in protected_paths:
        protected_resolved = protected_path.resolve()
        same_file = output_resolved == protected_resolved
        try:
            if output_path.exists() and protected_path.exists():
                same_file = same_file or output_path.samefile(protected_path)
        except OSError:
            # Resolution equality remains the conservative fallback.
            pass
        if same_file:
            raise ValueError(
                f"report output path must differ from protected input: {protected_path}"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Local GeoJSON FeatureCollection snapshot")
    parser.add_argument("--profile", required=True, type=Path, help="Reviewed source-specific QA profile JSON")
    parser.add_argument("--output", type=Path, help="Write report JSON; stdout if omitted")
    parser.add_argument("--validate-profile-only", action="store_true", help="Validate the profile contract without reading a snapshot")
    args = parser.parse_args()
    try:
        profile = json.loads(args.profile.read_text(encoding="utf-8"))
        profile_errors = validate_profile(profile)
        if profile_errors:
            raise ValueError("invalid QA profile: " + "; ".join(profile_errors))
        if args.validate_profile_only:
            print(f"OK: QA profile {profile['profile_id']} is semantically valid.")
            return 0
        if args.input is None:
            parser.error("--input is required unless --validate-profile-only is used")
        if args.output is not None:
            _ensure_distinct_output(args.output, [args.input, args.profile])
        raw = args.input.read_bytes()
        snapshot = json.loads(raw.decode("utf-8"))
        report = assess(snapshot, profile, raw)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, RecursionError) as exc:
        print(f"ERROR: source QA failed closed: {exc}", file=sys.stderr)
        return 2
    serialized = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    try:
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(serialized, encoding="utf-8")
        else:
            print(serialized, end="")
    except OSError as exc:
        print(f"ERROR: cannot write QA report: {exc}", file=sys.stderr)
        return 2
    print(f"Source QA: {report['status']} ({report['snapshot']['feature_count']} features; profile {report['profile_id']}).", file=sys.stderr)
    return 1 if report["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
