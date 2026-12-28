"""Project GIS inventory snapshots into the permit intelligence event store."""
from __future__ import annotations

import json
import sqlite3

from .db import _permit_id as build_permit_id, now_iso, upsert_permit
from .history import HistoryError, snapshot_reconciliation


class InventoryProjectionError(RuntimeError):
    """Raised when a source capture cannot be safely projected."""


def _load_snapshot(row) -> dict:
    raw = row["snapshot_json"]
    if not raw:
        raise InventoryProjectionError(
            "run membership lacks versioned snapshot data")
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise InventoryProjectionError(
            "run membership contains invalid snapshot JSON") from exc
    if not isinstance(value, dict) or not isinstance(
            value.get("normalized"), dict):
        raise InventoryProjectionError(
            "run membership snapshot has an invalid structure")
    return value


def _permit_id(snapshot: dict) -> str | None:
    normalized = snapshot.get("normalized") or {}
    if not normalized.get("permit_no"):
        return None
    return build_permit_id({
        "agency": normalized.get("district") or "UNKNOWN",
        "permit_no": normalized["permit_no"],
        "sequence": normalized.get("sequence"),
    })


def _changed_fields(before: dict, after: dict) -> list[str]:
    old_n = before.get("normalized") or {}
    new_n = after.get("normalized") or {}
    old_a = before.get("attributes") or {}
    new_a = after.get("attributes") or {}
    changed = {
        "normalized." + key
        for key in set(old_n) | set(new_n)
        if old_n.get(key) != new_n.get(key)
    }
    changed.update(
        "attributes." + str(key)
        for key in set(old_a) | set(new_a)
        if old_a.get(key) != new_a.get(key)
    )
    if before.get("geometry_hash") != after.get("geometry_hash"):
        changed.add("geometry")
    return sorted(changed)


def _insert_event(conn: sqlite3.Connection, *, event_class: str,
                  event_kind: str, source_key: str, source_record_id: str,
                  source_run_id: int, permit_id: str | None,
                  observed_at: str, source_url: str | None,
                  prior_record_hash: str | None, record_hash: str | None,
                  changed_fields: list[str], before: dict | None,
                  after: dict | None, verification_state: str):
    payload = {
        "event_class": event_class,
        "event_kind": event_kind,
        "source_key": source_key,
        "source_record_id": str(source_record_id),
        "source_run_id": source_run_id,
        "permit_id": permit_id,
        "observed_at": observed_at,
        "source_url": source_url,
        "prior_record_hash": prior_record_hash,
        "record_hash": record_hash,
        "changed_fields_json": json.dumps(changed_fields, sort_keys=True),
        "before_json": (
            json.dumps(before, sort_keys=True, default=str)
            if before is not None else None
        ),
        "after_json": (
            json.dumps(after, sort_keys=True, default=str)
            if after is not None else None
        ),
        "verification_state": verification_state,
    }
    columns = ", ".join(payload)
    placeholders = ", ".join("?" for _ in payload)
    cur = conn.execute(
        f"INSERT OR IGNORE INTO permit_source_events ({columns}) "
        f"VALUES ({placeholders})",
        tuple(payload.values()),
    )
    row = conn.execute(
        "SELECT * FROM permit_source_events WHERE source_key=? "
        "AND source_record_id=? AND source_run_id=? AND event_class=? "
        "AND event_kind=?",
        (source_key, str(source_record_id), source_run_id,
         event_class, event_kind),
    ).fetchone()
    if row is None:
        raise InventoryProjectionError("event insert could not be resolved")
    conflicts = [
        name for name, expected in payload.items()
        if row[name] != expected
    ]
    if conflicts:
        raise InventoryProjectionError(
            "idempotency conflict: existing event payload differs for "
            + ", ".join(conflicts)
        )
    return int(row["id"]), cur.rowcount == 1


def project_inventory_run(history_conn: sqlite3.Connection,
                          permit_conn: sqlite3.Connection,
                          source_key: str,
                          run_id: int | None = None) -> dict:
    """Project one complete source capture into Permit Intelligence."""
    try:
        reconciliation = snapshot_reconciliation(
            history_conn, source_key, run_id)
    except (sqlite3.Error, HistoryError) as exc:
        raise InventoryProjectionError(str(exc)) from exc
    if not reconciliation["snapshot_eligible"]:
        raise InventoryProjectionError(
            "only count-complete, fully checkpointed captures can be projected")

    run = history_conn.execute(
        "SELECT * FROM backfill_runs WHERE id=? AND source_key=?",
        (reconciliation["run_id"], source_key)).fetchone()
    if run is None:
        raise InventoryProjectionError("source run disappeared during projection")
    latest_projected = permit_conn.execute(
        "SELECT MAX(source_run_id) FROM permit_source_events "
        "WHERE source_key=? AND event_class='agency_observation'",
        (source_key,)).fetchone()[0]
    if latest_projected is not None and run["id"] < latest_projected:
        raise InventoryProjectionError(
            "cannot project an older source run after a newer run")
    current_rows = history_conn.execute(
        "SELECT source_record_id, record_hash, snapshot_json, observed_at, "
        "source_url FROM backfill_run_records "
        "WHERE run_id=? AND source_key=? ORDER BY source_record_id",
        (run["id"], source_key)).fetchall()
    membership_count = history_conn.execute(
        "SELECT COUNT(*) FROM backfill_run_records "
        "WHERE run_id=? AND source_key=?",
        (run["id"], source_key)).fetchone()[0]
    if len(current_rows) != membership_count or any(
            not row["snapshot_json"] for row in current_rows):
        raise InventoryProjectionError(
            "current capture is missing versioned record snapshots")

    baseline_id = reconciliation.get("baseline_run_id")
    old_by_id = {}
    baseline_state = "unavailable"
    if baseline_id is not None:
        old_rows = history_conn.execute(
            "SELECT source_record_id, record_hash, snapshot_json "
            "FROM backfill_run_records WHERE run_id=? AND source_key=?",
            (baseline_id, source_key)).fetchall()
        old_count = history_conn.execute(
            "SELECT COUNT(*) FROM backfill_run_records "
            "WHERE run_id=? AND source_key=?",
            (baseline_id, source_key)).fetchone()[0]
        if len(old_rows) == old_count and all(
                row["snapshot_json"] for row in old_rows):
            old_by_id = {
                row["source_record_id"]: {
                    "record_hash": row["record_hash"],
                    "snapshot": _load_snapshot(row),
                }
                for row in old_rows
            }
            baseline_state = "available"
        else:
            baseline_id = None
            baseline_state = "snapshot_unavailable"

    current_by_id = {row["source_record_id"]: row for row in current_rows}
    permits_upserted = unmapped_records = 0
    permit_conn.execute("SAVEPOINT inventory_projection")
    try:
        for source_record_id, row in current_by_id.items():
            snapshot = _load_snapshot(row)
            normalized = snapshot["normalized"]
            permit_id = _permit_id(snapshot)
            observed_at = (
                row["observed_at"] or run["finished_at"] or run["started_at"])
            source_url = row["source_url"] or snapshot.get("source_url")
            agency_event_id, _ = _insert_event(
                permit_conn,
                event_class="agency_observation",
                event_kind="record_observed",
                source_key=source_key,
                source_record_id=source_record_id,
                source_run_id=run["id"],
                permit_id=permit_id,
                observed_at=observed_at,
                source_url=source_url,
                prior_record_hash=None,
                record_hash=row["record_hash"],
                changed_fields=[],
                before=None,
                after=snapshot,
                verification_state="not_required",
            )

            if permit_id is None:
                unmapped_records += 1
            else:
                permit_fields = {
                    "agency": normalized.get("district"),
                    "permit_no": normalized.get("permit_no"),
                    "sequence": normalized.get("sequence"),
                    "title": normalized.get("title"),
                    "applicant_name": normalized.get("applicant"),
                    "status": normalized.get("status"),
                    "county": normalized.get("county"),
                    "source_url": source_url,
                    "last_seen": observed_at,
                    "is_demo": 0,
                    "note": (
                        f"Source observation event {agency_event_id}; "
                        f"{source_key}/{source_record_id}, capture {run['id']}"),
                    "observed_at": observed_at,
                }
                if run["started_at"]:
                    permit_fields["first_seen"] = run["started_at"]
                upsert_permit(permit_conn, commit=False, **permit_fields)
                permits_upserted += 1

            if baseline_state == "available" and source_record_id in old_by_id:
                prior = old_by_id[source_record_id]
                before = prior["snapshot"]
                changed = _changed_fields(before, snapshot)
                if changed:
                    old_status = (before.get("normalized") or {}).get("status")
                    new_status = normalized.get("status")
                    kind = (
                        "status_changed" if old_status != new_status
                        else "record_changed")
                    _insert_event(
                        permit_conn,
                        event_class="inferred_change",
                        event_kind=kind,
                        source_key=source_key,
                        source_record_id=source_record_id,
                        source_run_id=run["id"],
                        permit_id=permit_id,
                        observed_at=observed_at,
                        source_url=source_url,
                        prior_record_hash=prior["record_hash"],
                        record_hash=row["record_hash"],
                        changed_fields=changed,
                        before=before,
                        after=snapshot,
                        verification_state="unverified",
                    )

        if baseline_state == "available":
            for source_record_id, prior in old_by_id.items():
                if source_record_id in current_by_id:
                    continue
                before = prior["snapshot"]
                _insert_event(
                    permit_conn,
                    event_class="inferred_change",
                    event_kind="not_observed_in_complete_capture",
                    source_key=source_key,
                    source_record_id=source_record_id,
                    source_run_id=run["id"],
                    permit_id=_permit_id(before),
                    observed_at=run["finished_at"] or run["started_at"],
                    source_url=before.get("source_url"),
                    prior_record_hash=prior["record_hash"],
                    record_hash=None,
                    changed_fields=["presence"],
                    before=before,
                    after=None,
                    verification_state="unverified",
                )

        permit_conn.execute("RELEASE SAVEPOINT inventory_projection")
        permit_conn.commit()
    except Exception:
        permit_conn.execute("ROLLBACK TO SAVEPOINT inventory_projection")
        permit_conn.execute("RELEASE SAVEPOINT inventory_projection")
        raise

    agency_count = permit_conn.execute(
        "SELECT COUNT(*) FROM permit_source_events WHERE source_key=? "
        "AND source_run_id=? AND event_class='agency_observation'",
        (source_key, run["id"])).fetchone()[0]
    inferred_count = permit_conn.execute(
        "SELECT COUNT(*) FROM permit_source_events WHERE source_key=? "
        "AND source_run_id=? AND event_class='inferred_change'",
        (source_key, run["id"])).fetchone()[0]
    unobserved_count = permit_conn.execute(
        "SELECT COUNT(*) FROM permit_source_events WHERE source_key=? "
        "AND source_run_id=? AND event_kind="
        "'not_observed_in_complete_capture'",
        (source_key, run["id"])).fetchone()[0]
    return {
        "source_key": source_key,
        "source_run_id": run["id"],
        "run_status": run["status"],
        "snapshot_eligible": True,
        "baseline_run_id": baseline_id,
        "baseline_state": baseline_state,
        "agency_observations": agency_count,
        "inferred_changes": inferred_count,
        "unobserved_records": unobserved_count,
        "permits_upserted": permits_upserted,
        "unmapped_records": unmapped_records,
        "records_deleted": 0,
        "verified_deletion_events_created": 0,
    }


def verify_inventory_deletion(permit_conn: sqlite3.Connection, *,
                              source_key: str, source_record_id: str,
                              verified_by: str, evidence_ref: str,
                              rationale: str) -> int:
    """Append a human-verified deletion assertion; never removes a permit."""
    if source_record_id is None:
        raise ValueError("source_record_id is required")
    required = {
        "source_key": source_key,
        "source_record_id": str(source_record_id),
        "verified_by": verified_by,
        "evidence_ref": evidence_ref,
        "rationale": rationale,
    }
    if any(not isinstance(value, str) or not value.strip()
           for value in required.values()):
        raise ValueError(
            "source identity, verifier, evidence reference, and rationale are required")
    absence = permit_conn.execute(
        "SELECT * FROM permit_source_events WHERE source_key=? "
        "AND source_record_id=? AND event_class='inferred_change' "
        "AND event_kind='not_observed_in_complete_capture' "
        "ORDER BY id DESC LIMIT 1",
        (source_key, str(source_record_id)),
    ).fetchone()
    if absence is None:
        raise InventoryProjectionError(
            "no complete-capture absence observation exists to verify")
    reappeared = permit_conn.execute(
        "SELECT 1 FROM permit_source_events WHERE source_key=? "
        "AND source_record_id=? AND event_class='agency_observation' "
        "AND id>? LIMIT 1",
        (source_key, str(source_record_id), absence["id"]),
    ).fetchone()
    if reappeared:
        raise InventoryProjectionError(
            "record was observed again after the absence event")
    verified_at = now_iso()
    permit_conn.execute(
        "INSERT OR IGNORE INTO permit_source_events "
        "(event_class, event_kind, source_key, source_record_id, "
        "source_run_id, permit_id, observed_at, source_url, "
        "prior_record_hash, record_hash, changed_fields_json, before_json, "
        "after_json, verification_state, verified_by, verified_at, "
        "evidence_ref, rationale) VALUES "
        "('verified_deletion','verified_deleted',?,?,?,?,?,?,?,?,?,?,?,"
        "'verified',?,?,?,?)",
        (source_key, str(source_record_id), absence["source_run_id"],
         absence["permit_id"], verified_at, absence["source_url"],
         absence["prior_record_hash"], None, '["presence"]',
         absence["before_json"], None, verified_by, verified_at,
         evidence_ref, rationale),
    )
    row = permit_conn.execute(
        "SELECT id FROM permit_source_events WHERE source_key=? "
        "AND source_record_id=? AND source_run_id=? "
        "AND event_class='verified_deletion' AND event_kind='verified_deleted'",
        (source_key, str(source_record_id), absence["source_run_id"]),
    ).fetchone()
    permit_conn.commit()
    return int(row["id"])


def get_source_events(permit_conn: sqlite3.Connection,
                     permit_id: str) -> list[dict]:
    """Return the source event ledger for one canonical permit."""
    return [dict(row) for row in permit_conn.execute(
        "SELECT * FROM permit_source_events WHERE permit_id=? "
        "ORDER BY observed_at, id", (permit_id,)).fetchall()]
