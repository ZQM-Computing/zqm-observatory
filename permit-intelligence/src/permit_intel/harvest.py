"""Harvest: collect every enabled watchlist entry through its district
collector and ingest the results into the monitor DB, in one command.

This is the "widen collection" entry point over the existing, verified
machinery -- it invents no new collection paths:

- ``permit_analytics.load_watchlist`` (named-explicitly watchlist, with
  the loud-skip policy for ``enabled: false`` entries).
- ``districts.validate_entry`` before any network use, exactly like
  ``cli.cmd_monitor``: an entry that cannot be collected as named fails
  visibly with the reason, nothing is guessed.
- ``districts.fetch_entry`` routes to the district adapter (SJRWMD /
  SRWMD / NWFWMD per-sequence prmtDocs metadata index, SFWMD targeted
  ArcGIS query, SWFWMD explicit application IDs). Every collector run
  (ok / partial / failed) is already recorded in ``monitor_runs`` by
  the collector itself when a connection is supplied.
- Ingest mirrors ``cli.cmd_monitor``: upsert permits, add documents
  (idempotent, fingerprinted), count new rows.

Offline (default) uses the fixture manifest (SJRWMD only, labeled
demo); ``--live`` collects politely from the districts' verified
public surfaces. Failed entries are reported and the run continues
with the next entry -- a failure in one district never silences the
rest, and a failed run is never reported as "no activity".
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from .collector import CollectorError
from .db import (DOCUMENT_FIELDS, PERMIT_FIELDS, add_document, connect,
                 init_db, now_iso, record_monitor_run, upsert_permit)
from .districts import fetch_entry, validate_entry
from .ingest import default_fixture_dir
from .permit_analytics import load_watchlist


def _table_count(conn: sqlite3.Connection, table: str) -> int:
    return int(conn.execute(
        f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"])


def _max_id(conn: sqlite3.Connection, table: str) -> int:
    return int(conn.execute(
        f"SELECT COALESCE(MAX(id), 0) AS n FROM {table}").fetchone()["n"])


def _ingest_records(conn: sqlite3.Connection, records: list[dict]) -> dict:
    """Ingest collector records and return durable collection counts.

    Change events, not row deltas, decide new vs revised vs unchanged:
    a document whose content is unchanged must not inflate docs_new.
    """
    permits_new = 0
    docs_new = 0
    docs_changed = 0
    docs_unchanged = 0
    permits_touched = 0
    permits_before = _table_count(conn, "permits")
    for record in records:
        permit_fields = {k: record["permit"][k] for k in PERMIT_FIELDS
                         if k in record["permit"]}
        permit_fields.setdefault("is_demo", record.get("is_demo", 0))
        permit_id = upsert_permit(conn, **permit_fields)
        permits_touched += 1
        for doc in record.get("documents", []):
            doc_fields = {k: doc[k] for k in DOCUMENT_FIELDS if k in doc}
            doc_fields["permit_id"] = permit_id
            doc_fields.setdefault("is_demo", record.get("is_demo", 0))
            before_events = _max_id(conn, "change_events")
            add_document(conn, **doc_fields)
            row = conn.execute(
                "SELECT kind FROM change_events WHERE id > ? "
                "ORDER BY id DESC LIMIT 1",
                (before_events,)).fetchone()
            if row is None:
                docs_unchanged += 1
            elif row["kind"] == "revised_document":
                docs_changed += 1
            else:
                docs_new += 1
    permits_new = _table_count(conn, "permits") - permits_before
    return {
        "permits_new": permits_new,
        "permits_touched": permits_touched,
        "docs_seen": sum(len(r.get("documents", [])) for r in records),
        "docs_new": docs_new,
        "docs_changed": docs_changed,
        "docs_unchanged": docs_unchanged,
    }


def _monitor_max_id(conn: sqlite3.Connection) -> int:
    return _max_id(conn, "monitor_runs")


def _refresh_monitor_run(conn: sqlite3.Connection, before_run_id: int,
                        *, source: str, docs_seen: int, docs_new: int,
                        docs_changed: int, status: str = "ok",
                        error: str | None = None) -> int:
    """Update the collector's run with post-ingestion counts, or record one.

    The collector records its run before ingestion, when it cannot know
    whether a document is new or revised. Ingest updates that run so the
    durable monitor record matches what actually happened.
    """
    row = conn.execute(
        "SELECT id FROM monitor_runs WHERE id > ? ORDER BY id DESC LIMIT 1",
        (before_run_id,)).fetchone()
    if row is None:
        return record_monitor_run(
            conn, source=source, status=status, error=error,
            docs_seen=docs_seen, docs_new=docs_new,
            docs_changed=docs_changed)
    conn.execute(
        "UPDATE monitor_runs SET status = ?, error = ?, docs_seen = ?, "
        "docs_new = ?, docs_changed = ? WHERE id = ?",
        (status, error, docs_seen, docs_new, docs_changed, int(row["id"])))
    conn.commit()
    return int(row["id"])


def run_harvest(db_path: str | Path | None = None,
                watchlist_path: str | Path | None = None,
                live: bool = False,
                fixtures: str | Path | None = None) -> dict:
    """Run every enabled watchlist entry; return a per-entry summary."""
    conn = connect(db_path)
    init_db(conn)
    entries = load_watchlist(watchlist_path)
    fixture_dir = None if live else (Path(fixtures)
                                     if fixtures else default_fixture_dir())
    # The shipped fixture manifest covers SJRWMD only; no other
    # district has an offline mode, so don't route them at it -- mark
    # failed with a plain reason instead of crashing.
    offline_ok = {"SJRWMD"}
    summary = {"mode": "live" if live else "offline",
               "watchlist": str(watchlist_path or "config/watchlist.json"),
               "entries": [], "totals": {}}
    for entry in entries:
        agency = entry.get("agency", "?")
        permit_no = entry.get("permit_no")
        label = entry.get("label", "")
        if entry.get("enabled") is False:
            summary["entries"].append({
                "agency": agency, "permit_no": permit_no, "label": label,
                "status": "skipped",
                "note": "watchlist entry disabled (loud skip, not silence)"})
            continue
        item = {"agency": agency, "permit_no": permit_no,
                "label": label, "status": "failed", "error": None,
                "permits": 0, "docs": 0, "docs_seen": 0}
        summary["entries"].append(item)
        if not live and agency not in offline_ok:
            item["error"] = (f"offline mode: fixture manifest covers "
                             f"SJRWMD only; {agency} has no fixture mode")
            record_monitor_run(
                conn, source=f"harvest:{agency}",
                status="failed", error=item["error"])
            continue
        validation_error = validate_entry(entry)
        if validation_error:
            item["error"] = validation_error
            record_monitor_run(
                conn, source=f"harvest:{agency}",
                status="failed", error=validation_error)
            continue
        before_run_id = _monitor_max_id(conn)
        try:
            records = fetch_entry(entry, conn=conn,
                                  fixture_dir=fixture_dir)
        except CollectorError as exc:
            item["error"] = str(exc)
            record_monitor_run(
                conn, source=f"harvest:{agency}",
                status="failed", error=str(exc))
            continue
        except Exception as exc:  # unexpected: still visible
            item["error"] = f"{type(exc).__name__}: {exc}"
            record_monitor_run(
                conn, source=f"harvest:{agency}",
                status="failed", error=item["error"])
            continue
        item["docs_seen"] = sum(len(r.get("documents", []))
                                for r in records)
        try:
            ingested = _ingest_records(conn, records)
        except Exception as exc:
            item["error"] = f"ingest failed: {type(exc).__name__}: {exc}"
            _refresh_monitor_run(
                conn, before_run_id, source=f"harvest:{agency}",
                docs_seen=item["docs_seen"], docs_new=0,
                docs_changed=0, status="failed", error=item["error"])
            continue
        item["permits"] = ingested["permits_touched"]
        item["permits_new"] = ingested["permits_new"]
        item["docs"] = ingested["docs_new"]
        item["docs_changed"] = ingested["docs_changed"]
        item["docs_unchanged"] = ingested["docs_unchanged"]
        reject_count = sum(len(r.get("rejects", [])) for r in records)
        if reject_count:
            item["status"] = "partial"
            item["error"] = (f"{reject_count} row(s) rejected "
                             "during parse (good rows ingested)")
        else:
            item["status"] = "ok"
        _refresh_monitor_run(
            conn, before_run_id, source=f"harvest:{agency}",
            docs_seen=ingested["docs_seen"],
            docs_new=ingested["docs_new"],
            docs_changed=ingested["docs_changed"],
            status=item["status"], error=item["error"])
    conn.commit()
    conn.close()
    summary["totals"] = {
        "entries": len(summary["entries"]),
        "entries_ok": sum(1 for e in summary["entries"]
                          if e["status"] == "ok"),
        "entries_partial": sum(1 for e in summary["entries"]
                               if e["status"] == "partial"),
        "entries_failed": sum(1 for e in summary["entries"]
                              if e["status"] == "failed"),
        "entries_skipped": sum(1 for e in summary["entries"]
                               if e["status"] == "skipped"),
        "permits_touched": sum(e.get("permits", 0)
                               for e in summary["entries"]),
        "docs_new": sum(e.get("docs", 0) for e in summary["entries"]),
        "docs_changed": sum(e.get("docs_changed", 0)
                            for e in summary["entries"]),
        "docs_unchanged": sum(e.get("docs_unchanged", 0)
                              for e in summary["entries"]),
        "docs_seen": sum(e.get("docs_seen", 0)
                         for e in summary["entries"]),
    }
    return summary


def _cli_harvest(argv: list[str] | None = None) -> int:
    import argparse
    import json

    parser = argparse.ArgumentParser(
        prog="permit_intel.harvest",
        description="Harvest all enabled watchlist entries into the "
                    "monitor DB (offline by default; --live for polite "
                    "live collection).")
    parser.add_argument("--db", default=None,
                          help="SQLite path (default: data/permit_intel.db)")
    parser.add_argument("--watchlist", default=None,
                          help="Path to watchlist JSON "
                               "(default: config/watchlist.json)")
    parser.add_argument("--live", action="store_true", default=False,
                          help="Collect politely from the districts' "
                               "verified public surfaces")
    parser.add_argument("--fixtures", default=None,
                          help="Fixture directory for offline mode "
                               "(SJRWMD only; default: data/fixtures)")
    args = parser.parse_args(argv)
    summary = run_harvest(db_path=args.db,
                          watchlist_path=args.watchlist,
                          live=args.live,
                          fixtures=args.fixtures)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["totals"]["entries_failed"] == 0 else 1


if __name__ == "__main__":
    import sys
    raise SystemExit(_cli_harvest())
