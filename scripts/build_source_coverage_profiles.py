#!/usr/bin/env python3
"""Build read-only source coverage profiles from permit capture ledgers.

The SQLite database is opened in read-only mode. Optional source-health
snapshots are joined only through an explicit source-key mapping.
No network requests, collection, migrations, or database writes occur.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

try:
    from scripts.validate_source_coverage_profile import validate_profile
except ModuleNotFoundError:  # direct execution as python scripts/<tool>.py
    from validate_source_coverage_profile import validate_profile


DEFAULT_OUTPUT = Path("build/source-coverage")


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


def open_history_readonly(path: Path) -> sqlite3.Connection:
    """Open an existing SQLite file without permitting writes."""
    if not path.is_file():
        raise FileNotFoundError(f"history database does not exist: {path}")
    uri = f"file:{quote(str(path.resolve()), safe='/')}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=ON")
    return conn


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _latest_run(conn: sqlite3.Connection, source_key: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM backfill_runs WHERE source_key=? ORDER BY id DESC LIMIT 1",
        (source_key,),
    ).fetchone()


def _health_index(
    health_report: dict[str, Any] | None,
    health_map: dict[str, str],
) -> dict[str, dict[str, Any]]:
    if health_report is None:
        if health_map:
            raise ValueError("a source-health map was supplied without a source-health report")
        return {}
    if not isinstance(health_report, dict):
        raise ValueError("source-health report must be a JSON object")
    if not isinstance(health_map, dict):
        raise ValueError("source-health map must be a JSON object")
    if health_report.get("report_type") != "source-health-and-reconciliation":
        raise ValueError("unsupported source-health report_type")
    sources = health_report.get("sources")
    if not isinstance(sources, list):
        raise ValueError("source-health report must contain a sources array")
    reconciliation = health_report.get("reconciliation")
    if not isinstance(reconciliation, dict) or reconciliation.get("status") not in {"CONSISTENT", "ISSUES"}:
        raise ValueError("source-health report must contain a valid reconciliation status")
    if not isinstance(reconciliation.get("issues"), list):
        raise ValueError("source-health report reconciliation.issues must be an array")
    index: dict[str, dict[str, Any]] = {}
    for item in sources:
        if not isinstance(item, dict):
            raise ValueError("source-health report contains a non-object source entry")
        source_id = item.get("source_id")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("source-health report contains an entry without source_id")
        if source_id in index:
            raise ValueError(f"duplicate source-health source_id: {source_id}")
        index[source_id] = item
    for source_key, source_id in health_map.items():
        if not isinstance(source_key, str) or not source_key.strip():
            raise ValueError("source-health map keys must be non-empty source keys")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError(f"source-health map value for {source_key!r} must be a source ID")
        if source_id not in index:
            raise ValueError(f"mapped source-health ID {source_id!r} for {source_key!r} was not found")
    return index


def _capture_state(run: sqlite3.Row | None, membership_count: int, stored_record_count: int) -> tuple[str, list[str]]:
    if run is None:
        return "not_attempted", ["No backfill run exists for this source."]
    status = run["status"]
    issues: list[str] = []
    if status == "complete":
        total = run["source_total"]
        if (
            total is None
            or total < 0
            or not run["scope_hash"]
            or run["next_offset"] != total
            or run["records_seen"] != total
            or membership_count != total
            or stored_record_count != total
            or not run["finished_at"]
        ):
            issues.append("Run is marked complete but its persisted count, scope, membership, current-record projection, or finish evidence does not reconcile.")
            return "incomplete", issues
        return "complete", issues
    if status in {"partial", "running", "incomplete"}:
        return "incomplete", [f"Latest backfill run status is {status!r}; it is not a complete coverage observation."]
    if status == "failed":
        return "failed", [run["error"] or "Latest backfill run failed."]
    return "failed", [f"Unrecognized backfill run status: {status!r}."]


def build_profiles(
    conn: sqlite3.Connection,
    health_report: dict[str, Any] | None = None,
    health_report_sha256: str | None = None,
    health_map: dict[str, str] | None = None,
    as_of: datetime | None = None,
) -> list[dict[str, Any]]:
    """Derive one source coverage profile per registered inventory source."""
    required = ("inventory_sources", "inventory_records", "backfill_runs", "backfill_run_records")
    missing = [name for name in required if not _table_exists(conn, name)]
    if missing:
        raise ValueError("history database is missing required capture-ledger tables: " + ", ".join(missing))
    health_map = health_map or {}
    health_index = _health_index(health_report, health_map)
    if health_report is not None:
        if not isinstance(health_report_sha256, str) or len(health_report_sha256) != 64:
            raise ValueError("source-health report SHA-256 is required when a report is supplied")
        if not parse_utc(health_report.get("generated_at_utc")):
            raise ValueError("source-health report generated_at_utc must be timezone-aware")
    now = as_of or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("as_of must be timezone-aware")
    generated_at = now.astimezone(timezone.utc).isoformat()

    profiles: list[dict[str, Any]] = []
    sources = conn.execute(
        "SELECT * FROM inventory_sources ORDER BY district, source_key"
    ).fetchall()
    for source in sources:
        source_key = source["source_key"]
        run = _latest_run(conn, source_key)
        membership_count = 0
        stored_record_count = 0
        if run is not None:
            membership_count = int(conn.execute(
                "SELECT COUNT(*) FROM backfill_run_records WHERE run_id=?",
                (run["id"],),
            ).fetchone()[0])
            stored_record_count = int(conn.execute(
                "SELECT COUNT(*) FROM backfill_run_records o "
                "JOIN inventory_records r ON r.source_key=? AND r.district=? "
                "AND r.source_record_id=o.source_record_id "
                "WHERE o.run_id=?",
                (source["source_key"], source["district"], run["id"]),
            ).fetchone()[0])
        capture_status, limitations = _capture_state(run, membership_count, stored_record_count)

        denominator_status = "unknown"
        denominator_count = None
        denominator_source = None
        denominator_method = None
        denominator_observed_at = None
        comparable = False
        capture_id = None
        captured_at = None
        lineage_reference = None
        record_count = 0
        unique_record_count = 0
        duplicate_count = None
        rejected_count = None
        coverage_status = "unknown"
        percentage = None
        scope_hash = None

        if run is not None:
            capture_id = str(run["id"])
            captured_at = run["finished_at"] or run["started_at"]
            lineage_reference = f"backfill_runs:{run['id']};backfill_run_records:{run['id']}"
            record_count = int(run["records_seen"]) if run["records_seen"] is not None else -1
            unique_record_count = membership_count
            scope_hash = run["scope_hash"]
            if run["source_total"] is not None and int(run["source_total"]) >= 0 and scope_hash:
                denominator_status = "measured"
                denominator_count = int(run["source_total"])
                denominator_source = source["layer_url"] + "/query"
                denominator_method = (
                    "ArcGIS returnCountOnly count using where=1=1; "
                    f"source scope fingerprint {scope_hash}; "
                    "compare only with membership from this same backfill run."
                )
                denominator_observed_at = run["started_at"]
                comparable = True

            if capture_status == "complete" and denominator_status == "measured":
                if denominator_count == 0:
                    coverage_status = "not_applicable"
                else:
                    percentage = round(unique_record_count / denominator_count * 100, 6)
                    coverage_status = "complete" if unique_record_count == denominator_count else "incomplete"
                duplicate_count = 0
                rejected_count = 0
            elif capture_status == "incomplete":
                coverage_status = "incomplete"
                limitations.extend([
                    "No percentage is emitted for an incomplete or running capture.",
                    "A source count is retained as denominator evidence only when its scope fingerprint is present.",
                ])
            elif capture_status == "failed":
                coverage_status = "unknown"
                limitations.append("A failed capture is not evidence of an empty source or a measurable coverage percentage.")

        profile: dict[str, Any] = {
            "schema_version": 1,
            "profile_id": f"{source_key}-run-{capture_id or 'none'}",
            "generated_at": generated_at,
            "status": "offline_assessment",
            "scope": {
                "source_id": source_key,
                "authority_id": source["district"],
                "record_class": source["description"] or source["kind"] or "source inventory records",
                "geography": {
                    "description": f"Source inventory for district {source['district']}; no verified boundary is asserted by this report.",
                    "boundary_status": "unknown",
                    "boundary_reference": None,
                },
                "period": {
                    "start": None,
                    "end": None,
                    "temporal_basis": "unknown",
                },
            },
            "universe": {
                "definition": "Records returned by the configured source layer under the backfill query scope (where=1=1); this is the source's measured query universe, not a claim of agency-wide legal completeness.",
                "denominator_status": denominator_status,
                "denominator_count": denominator_count,
                "denominator_source": denominator_source,
                "denominator_method": denominator_method,
                "denominator_observed_at": denominator_observed_at,
                "comparable": comparable,
            },
            "observation": {
                "capture_id": capture_id,
                "capture_status": capture_status,
                "captured_at": captured_at,
                "record_count": record_count,
                "unique_record_count": unique_record_count,
                "lineage_reference": lineage_reference,
            },
            "quality": {
                "schema_conformance": "not_assessed",
                "duplicate_count": duplicate_count,
                "rejected_count": rejected_count,
                "checks": [
                    "Capture-run membership is counted from persisted backfill_run_records.",
                    "Complete scans require exact source count, offset, records_seen, unique membership, matching current inventory rows, and a finish timestamp.",
                    "Source feature schema and geometry validity are not assessed by this report.",
                ],
            },
            "coverage": {
                "status": coverage_status,
                "percentage": percentage,
                "basis": (
                    "Unique source IDs observed in this complete backfill run divided by its measured source count."
                    if percentage is not None
                    else "No defensible percentage is available for this capture state or denominator."
                ),
                "limitations": limitations + [
                    "A complete match is limited to this source layer, query, and scan scope; it does not prove the agency's broader program universe is exhaustive.",
                    "Freshness and source availability are reported separately from record coverage.",
                ],
            },
        }

        mapped_health_id = health_map.get(source_key)
        if mapped_health_id:
            health = health_index[mapped_health_id]
            state = health.get("freshness_state")
            valid_states = {"CURRENT", "STALE", "SOURCE_ERROR", "SKIPPED", "MISSING", "INVALID_TIMESTAMP", "FUTURE_TIMESTAMP"}
            if state not in valid_states:
                raise ValueError(f"mapped source-health entry {mapped_health_id!r} has invalid freshness_state")
            profile["operational_health"] = {
                "source_health_id": mapped_health_id,
                "freshness_state": state,
                "observed_at_utc": health.get("retrieved_at_utc"),
                "report_generated_at_utc": health_report["generated_at_utc"],
                "report_sha256": health_report_sha256,
                "report_reconciliation_status": health_report["reconciliation"]["status"],
                "report_reconciliation_issue_count": len(health_report["reconciliation"]["issues"]),
            }

        errors = validate_profile(profile)
        if errors:
            raise ValueError(f"derived profile for {source_key!r} is invalid: " + "; ".join(errors))
        profiles.append(profile)
    unused_mappings = set(health_map) - {source["source_key"] for source in sources}
    if unused_mappings:
        raise ValueError("source-health map contains unknown inventory source keys: " + ", ".join(sorted(unused_mappings)))
    return profiles


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Existing permit history SQLite database (read-only).")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--health-report", type=Path, help="Previously generated source-health-and-reconciliation JSON.")
    parser.add_argument("--health-map", type=Path, help="Explicit JSON object mapping inventory source_key to source-health source_id.")
    parser.add_argument("--as-of", help="Timezone-aware ISO-8601 profile generation time.")
    args = parser.parse_args()

    conn = None
    try:
        health_report = None
        health_digest = None
        health_map: dict[str, str] = {}
        if args.health_report:
            raw = args.health_report.read_bytes()
            health_digest = hashlib.sha256(raw).hexdigest()
            health_report = json.loads(raw.decode("utf-8"))
        if args.health_map:
            mapping_document = json.loads(args.health_map.read_text(encoding="utf-8"))
            if not isinstance(mapping_document, dict):
                raise ValueError("health map must be a JSON object")
            if "source_health_by_inventory_source_key" in mapping_document:
                if type(mapping_document.get("schema_version")) is not int or mapping_document.get("schema_version") != 1:
                    raise ValueError("health map schema_version must be 1")
                health_map = mapping_document["source_health_by_inventory_source_key"]
            else:
                health_map = mapping_document
            if not isinstance(health_map, dict):
                raise ValueError("source_health_by_inventory_source_key must be a JSON object")
        as_of = parse_utc(args.as_of) if args.as_of else None
        if args.as_of and as_of is None:
            raise ValueError("--as-of must be a timezone-aware ISO-8601 timestamp")
        conn = open_history_readonly(args.db)
        conn.execute("BEGIN")
        profiles = build_profiles(conn, health_report, health_digest, health_map, as_of)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        manifest = {
            "schema_version": 1,
            "report_type": "source-coverage-profile-bundle",
            "generated_at": (as_of or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat(),
            "database": args.db.name,
            "database_read_only": True,
            "source_count": len(profiles),
            "profiles": [],
        }
        for profile in profiles:
            safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", profile["profile_id"]).strip("._") or "source"
            suffix = hashlib.sha256(profile["profile_id"].encode("utf-8")).hexdigest()[:8]
            filename = f"{safe_name}-{suffix}.json"
            target = args.output_dir / filename
            target.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            manifest["profiles"].append({"profile_id": profile["profile_id"], "file": filename})
        (args.output_dir / "manifest.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"Wrote {len(profiles)} source coverage profiles to {args.output_dir}")
        return 0
    except (OSError, UnicodeError, sqlite3.Error, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: cannot build source coverage profiles: {exc}", file=sys.stderr)
        return 2
    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
