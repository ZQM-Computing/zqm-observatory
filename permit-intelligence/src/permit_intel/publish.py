"""Observatory publishing pipeline (Phase 2, WS-A).

`run_publish` optionally runs one live WMD monitor pass per
watchlist entry, then regenerates the Observatory products as a dated
snapshot plus a "latest" copy at the output root:

    out_dir/
      layers/*.geojson, stac-catalog.json, intel-digest.md
      change-feed.json, change-feed.md, snapshot.json   (latest copy)
      snapshots/
        manifest.json            (history, one entry per snapshot)
        <YYYY-MM-DD>/            (first snapshot that day)
        <YYYY-MM-DD>-2/          (same-day republish; -3, -4, ...)
          layers/*.geojson, stac-catalog.json, intel-digest.md
          change-feed.json, change-feed.md, snapshot.json

Snapshot directories are versioned and never overwritten: a same-day
republish allocates the next revision suffix instead of destroying
the prior snapshot, and manifest.json keeps one history entry per
snapshot (keyed by snapshot_id, not just date). The root products are
a convenience copy of the most recent publish, not the history.

The change feed diffs the current document-fingerprint and RAI-status
inventories (stored in each snapshot.json) against the true previous
snapshot's inventories -- for a same-day republish that is the
earlier same-day snapshot, not the previous day. The first snapshot
is a baseline and is labeled as such -- its documents are NOT
reported as "new", because there is no prior observation to compare
against.

``generated_at`` is computed after collection and never precedes the
latest retrieval timestamp contained in the snapshot: if the
requested publish time is earlier than that retrieval (e.g. a fixed
``now`` against fresher records), generated_at is clamped to the
retrieval timestamp, the clamp is stated on the products, and the
snapshot date follows the clamped generation date.

Verify-before-claim: every product carries source, retrieval
date(s), method, generation time, and license. The license is stamped
UNDECIDED everywhere: the open/commercial boundary is the owner's
decision and has not been made. Nothing here sends, posts, or
publishes anything to a network destination; "publish" means writing
local product files. ZQM is a portfolio pen name for Alex Zelenski,
not an LLC or entity. Demo records stay labeled demo.

Collection failures are never silent and never abort the publish:
each watchlist entry is collected independently, failures are
recorded in monitor_runs (by the collector itself, or here when the
collector did not record one -- e.g. an unsupported agency), and the
failure is reflected in the summary, the snapshot manifest, and the
change feed / digest products. Overall status is "partial" when some
entries failed and "failed" when every live entry failed; products
are still regenerated from whatever the database already holds, with
the failure stated on them, so a failed collection can never be
mistaken for "no activity".

Offline mode (live=False, the default) skips collection entirely and
says so in the summary and on every product; the retrieval dates then
describe the records already in the database, not a fresh pull.

Test seam: `collector_factory` may be injected (called as
collector_factory(conn=conn), returning an object with
fetch_permit_index(permit_no, sequences=...)). Production code uses
the district registry in districts.py (live, robots-checked,
rate-limited, metadata only where robots restricts downloads).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

from .db import (DOCUMENT_FIELDS, PERMIT_FIELDS, add_document, init_db,
                 now_iso, record_monitor_run, upsert_permit,
                 document_columns)
from .geo import permit_provenance
from .observatory import METHOD, export_geojson_layers, intel_digest, stac_catalog

LICENSE = "UNDECIDED"
LICENSE_NOTE = ("UNDECIDED - pending owner decision on the "
                "open/commercial boundary; do not redistribute as "
                "open data")
PUBLISH_METHOD = (
    METHOD + "; snapshot diff of document SHA-256 fingerprint and "
    "RAI-item status inventories against the previous snapshot")
# Snapshot dir: <YYYY-MM-DD> (revision 1) or <YYYY-MM-DD>-<N> (N >= 2
# for same-day republishes; -1 is parsed if found, never allocated).
_SNAPSHOT_DIR = re.compile(r"^(\d{4}-\d{2}-\d{2})(?:-(\d+))?$")


def _parse_snapshot_id(name):
    """(date_str, revision) for a snapshot id/dir name, else None."""
    match = _SNAPSHOT_DIR.match(name or "")
    if not match:
        return None
    return match.group(1), int(match.group(2)) if match.group(2) else 1


def _snapshot_sort_key(snapshot_id):
    parsed = _parse_snapshot_id(snapshot_id)
    return parsed if parsed else ("", 0)


def _parse_timestamp(value):
    """Parse an ISO timestamp/date to aware UTC; None if unparsable."""
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


# ---------------------------------------------------------------- time
def _normalize_now(now) -> datetime:
    """Accept None | datetime | date | ISO string; return aware UTC."""
    if now is None:
        return datetime.now(timezone.utc)
    if isinstance(now, datetime):
        dt = now
    elif isinstance(now, date):
        dt = datetime(now.year, now.month, now.day)
    elif isinstance(now, str):
        dt = datetime.fromisoformat(now.replace("Z", "+00:00"))
    else:
        raise TypeError(f"now must be datetime/date/ISO str, got {type(now)}")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


# ------------------------------------------------------------ collection
def _normalize_watchlist(watchlist) -> list[dict]:
    entries = []
    for entry in watchlist or []:
        entry = dict(entry or {})
        sequences = entry.get("sequences") or []
        if isinstance(sequences, (str, int)):
            sequences = [sequences]
        app_ids = entry.get("application_ids") or []
        if isinstance(app_ids, (str, int)):
            app_ids = [app_ids]
        entries.append({
            "agency": entry.get("agency"),
            "permit_no": (str(entry["permit_no"])
                          if entry.get("permit_no") is not None else None),
            "sequences": [str(s) for s in sequences],
            "application_ids": [str(a) for a in app_ids],
            "enabled": entry.get("enabled", True) is not False,
            "label": entry.get("label"),
        })
    return entries


def _monitor_max_id(conn) -> int:
    row = conn.execute("SELECT COALESCE(MAX(id), 0) FROM monitor_runs").fetchone()
    return int(row[0])


def _failure_recorded_since(conn, after_id: int) -> bool:
    row = conn.execute(
        "SELECT COUNT(*) FROM monitor_runs WHERE id > ? AND status = 'failed'",
        (after_id,)).fetchone()
    return bool(row[0])


def _collect_entry(conn, entry, collector_factory) -> dict:
    """One live monitor pass for one watchlist entry; never raises."""
    result = {**entry, "status": "failed", "records": 0, "docs_seen": 0,
              "docs_new": 0, "docs_changed": 0, "docs_unchanged": 0,
              "error": None}
    agency = (entry.get("agency") or "").upper()
    source = f"publish:{agency.lower() or 'unknown'}"
    if entry.get("enabled") is False:
        # Disabled entries (e.g. SWFWMD while robots/egress are
        # unverified) are skipped loudly, never silently, and never
        # counted as failures or as "no activity".
        result["status"] = "skipped_disabled"
        result["error"] = (
            "watchlist entry disabled in config; not collected "
            "this run (see label/docs for why)")
        return result
    from .districts import fetch_entry, validate_entry
    validation_error = validate_entry(entry)
    if validation_error:
        result["error"] = validation_error
        record_monitor_run(conn, source=source, status="failed",
                           error=result["error"])
        return result

    before_run_id = _monitor_max_id(conn)
    try:
        records = fetch_entry(entry, conn=conn,
                              collector_factory=collector_factory)
    except Exception as exc:  # CollectorError or unexpected: visible
        result["error"] = str(exc) or repr(exc)
        if not _failure_recorded_since(conn, before_run_id):
            record_monitor_run(conn, source=source,
                               status="failed", error=result["error"])
        return result

    # Ingest loop replicated from cli.cmd_monitor (do not import cli):
    # upsert the permit, add each document (fingerprint/change-event
    # semantics live in db.add_document).
    ingested = 0
    try:
        for record in records:
            permit_fields = {k: record["permit"][k]
                             for k in PERMIT_FIELDS if k in record["permit"]}
            permit_fields.setdefault("is_demo", record.get("is_demo", 0))
            permit_id = upsert_permit(conn, **permit_fields)
            result["records"] += 1
            for doc in record.get("documents", []):
                result["docs_seen"] += 1
                doc_fields = {k: doc[k] for k in DOCUMENT_FIELDS if k in doc}
                doc_fields["permit_id"] = permit_id
                doc_fields.setdefault("is_demo", record.get("is_demo", 0))
                before_events = conn.execute(
                    "SELECT COALESCE(MAX(id), 0) FROM change_events"
                ).fetchone()[0]
                add_document(conn, **doc_fields)
                event = conn.execute(
                    "SELECT kind FROM change_events WHERE id > ? "
                    "ORDER BY id DESC LIMIT 1", (before_events,)).fetchone()
                if event is None:
                    result["docs_unchanged"] += 1
                elif event[0] == "revised_document":
                    result["docs_changed"] += 1
                else:
                    result["docs_new"] += 1
                ingested += 1
    except Exception as exc:
        result["error"] = f"ingest failed after fetch: {exc}"
        result["status"] = "partial" if ingested else "failed"
        record_monitor_run(
            conn, source=source, status=result["status"],
            error=result["error"], docs_seen=result["docs_seen"],
            docs_new=result["docs_new"],
            docs_changed=result["docs_changed"])
        return result
    result["status"] = "ok"
    return result


def _collect(conn, watchlist, live, collector_factory):
    """Return (collection_status, entries, note)."""
    if not live:
        entries = [{**e, "status": "skipped_offline", "records": 0,
                    "docs_seen": 0, "docs_new": 0, "docs_changed": 0,
                    "docs_unchanged": 0, "error": None} for e in watchlist]
        return ("skipped_offline", entries,
                "offline publish: collection skipped (live=False); "
                "products reflect records already in the database as "
                "of their retrieval dates -- absence of new documents "
                "here is NOT evidence of no permit activity")
    if not watchlist:
        return ("no_watchlist_entries", [],
                "live publish requested but the watchlist is empty; "
                "nothing was collected")
    entries = [_collect_entry(conn, e, collector_factory) for e in watchlist]
    statuses = [e["status"] for e in entries]
    active = [s for s in statuses if s != "skipped_disabled"]
    if active and all(s == "ok" for s in active):
        status = "ok"
    elif active and all(s == "failed" for s in active):
        status = "failed"
    elif not active:
        status = "partial"
    else:
        status = "partial"
    note = (f"live WMD permit-metadata collection "
            f"(robots-checked, rate-limited, per-district adapters): "
            f"{statuses.count('ok')} ok, "
            f"{statuses.count('partial')} partial, "
            f"{statuses.count('failed')} failed, "
            f"{statuses.count('skipped_disabled')} skipped-disabled "
            f"of {len(entries)} watchlist entries")
    return status, entries, note


# ------------------------------------------------------------- inventory
def _inventory(conn) -> dict:
    permits = _rows(conn, "SELECT id, agency, permit_no, sequence, status, "
                          "county, source_url, first_seen, last_seen, is_demo "
                          "FROM permits ORDER BY id")
    cols = document_columns(conn)
    doc_wanted = ["id", "permit_id", "title", "sha256", "classification",
                  "retrieved_at", "published_at", "source_url",
                  "source_document_id", "local_path", "reference_mode",
                  "is_demo"]
    doc_select = ["id AS document_id"] + [
        c for c in doc_wanted if c in cols]
    documents = _rows(
        conn,
        "SELECT " + ", ".join(doc_select) +
        " FROM documents ORDER BY permit_id, id"
    )
    rai_items = _rows(conn, "SELECT id, permit_id, document_id, item_no, "
                            "status, discipline FROM rai_items "
                            "ORDER BY permit_id, id")
    for row in documents:
        row["is_demo"] = bool(row["is_demo"])
    # Demo/live labels derive from documents/RAI provenance counts,
    # not permits.is_demo alone (stale after a live upsert); the raw
    # flag is preserved as permit_is_demo_flag for transparency.
    provenance = permit_provenance(conn)
    for row in permits:
        prov = provenance.get(row["id"], {})
        row["permit_is_demo_flag"] = bool(row["is_demo"])
        row["is_demo"] = bool(prov.get("is_demo"))
        row["provenance_status"] = prov.get(
            "provenance_status", "no_documents")
        row["document_count"] = prov.get("document_count", 0)
        row["demo_document_count"] = prov.get("demo_document_count", 0)
        row["live_document_count"] = prov.get("live_document_count", 0)
        row["rai_item_count"] = prov.get("rai_item_count", 0)
    # Latest/earliest retrieval by parsed instant (string order would
    # misorder mixed UTC offsets); keep the original string form.
    retrieved_pairs = [(parsed, d["retrieved_at"]) for d in documents
                       if d.get("retrieved_at")
                       for parsed in [_parse_timestamp(d["retrieved_at"])]
                       if parsed is not None]
    retrieved_pairs.sort(key=lambda pair: pair[0])
    retrieved = [raw for _, raw in retrieved_pairs]
    sources = sorted({p["source_url"] for p in permits if p.get("source_url")})
    rai_by_status = dict(sorted(Counter(
        r["status"] or "unknown" for r in rai_items).items()))
    by_provenance = Counter(p["provenance_status"] for p in permits)
    counts = {
        "permits": len(permits),
        # permits_demo = demo-only permits (derived, see above).
        "permits_demo": by_provenance.get("demo_only", 0),
        "permits_live": by_provenance.get("live_only", 0),
        "permits_mixed_demo_live": by_provenance.get(
            "mixed_demo_and_live", 0),
        "permits_without_documents": by_provenance.get(
            "no_documents", 0),
        "documents": len(documents),
        "documents_demo": sum(1 for d in documents if d["is_demo"]),
        "documents_live": sum(1 for d in documents if not d["is_demo"]),
        "documents_live_direct": sum(
            1 for d in documents
            if d.get("reference_mode") == "live_direct"),
        "documents_local_copy": sum(
            1 for d in documents
            if d.get("reference_mode") == "local_copy"),
        "documents_reference_unknown": sum(
            1 for d in documents
            if d.get("reference_mode") == "unknown"),
        "rai_items": len(rai_items),
        "rai_items_demo": sum(
            prov.get("demo_rai_item_count", 0)
            for prov in provenance.values()),
        "rai_items_live": sum(
            prov.get("live_rai_item_count", 0)
            for prov in provenance.values()),
        "rai_items_unknown_provenance": sum(
            prov.get("unknown_provenance_rai_item_count", 0)
            for prov in provenance.values()),
        "rai_by_status": rai_by_status,
        "geo_features": conn.execute(
            "SELECT COUNT(*) FROM geo_features").fetchone()[0],
    }
    return {
        "permits": permits, "documents": documents, "rai_items": rai_items,
        "counts": counts, "sources": sources,
        "retrieval_dates": sorted({r[:10] for r in retrieved}),
        "retrieved_at_range": {
            "earliest": retrieved[0] if retrieved else None,
            "latest": retrieved[-1] if retrieved else None,
        },
        "latest_retrieved_at": (retrieved_pairs[-1][0]
                                if retrieved_pairs else None),
    }


# ------------------------------------------------------------------ diff
def _diff_documents(previous_docs, current_docs):
    """New/revised/removed by (permit_id, title, sha256) multiset.

    A current document whose fingerprint was not in the previous
    inventory is "revised" when its permit+title existed before (the
    db layer preserves the old row, so both fingerprints are listed)
    and "new" otherwise.
    """
    remaining = Counter((d["permit_id"], d["title"], d.get("sha256"))
                        for d in previous_docs)
    prior_titles = {(d["permit_id"], d["title"]) for d in previous_docs}
    prior_shas = {}
    for d in previous_docs:
        prior_shas.setdefault((d["permit_id"], d["title"]), []).append(
            d.get("sha256"))
    new_docs, revised_docs = [], []
    for doc in current_docs:
        key = (doc["permit_id"], doc["title"], doc.get("sha256"))
        if remaining[key] > 0:
            remaining[key] -= 1
        elif (doc["permit_id"], doc["title"]) in prior_titles:
            revised_docs.append({**doc, "previous_sha256": sorted(
                s for s in prior_shas[(doc["permit_id"], doc["title"])] if s)})
        else:
            new_docs.append(dict(doc))
    removed_docs = []
    seen_removed = Counter()
    for doc in previous_docs:
        key = (doc["permit_id"], doc["title"], doc.get("sha256"))
        if seen_removed[key] < remaining[key]:
            seen_removed[key] += 1
            removed_docs.append(dict(doc))
    return new_docs, revised_docs, removed_docs


def _rai_key(item):
    if item.get("id") is not None:
        return (item.get("permit_id"), "id", item["id"])
    return (item.get("permit_id"), "item", item.get("document_id"),
            item.get("item_no"))


def _diff_rai(previous_items, current_items):
    previous = {_rai_key(i): i for i in previous_items}
    current = {_rai_key(i): i for i in current_items}
    status_changes, new_items = [], []
    for key, item in current.items():
        old = previous.get(key)
        if old is None:
            new_items.append(dict(item))
        elif old.get("status") != item.get("status"):
            status_changes.append({
                "permit_id": item.get("permit_id"),
                "rai_item_id": item.get("id"),
                "document_id": item.get("document_id"),
                "item_no": item.get("item_no"),
                "discipline": item.get("discipline"),
                "old_status": old.get("status"),
                "new_status": item.get("status"),
            })
    removed_items = [dict(i) for k, i in previous.items() if k not in current]
    return status_changes, new_items, removed_items


def _snapshot_dirs(snapshots_dir: Path) -> list[Path]:
    """Existing snapshot dirs (legacy <date> and <date>-<N>), sorted."""
    if not snapshots_dir.is_dir():
        return []
    return sorted(
        (p for p in snapshots_dir.iterdir()
         if p.is_dir() and _parse_snapshot_id(p.name)),
        key=lambda p: _snapshot_sort_key(p.name))


def _read_history(snapshots_dir: Path, warnings) -> list[dict]:
    """Manifest history entries; corrupt manifest -> rebuilt + warning."""
    manifest_path = snapshots_dir / "manifest.json"
    if not manifest_path.is_file():
        return []
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        history = data.get("snapshots", []) if isinstance(data, dict) else []
        if not isinstance(history, list):
            raise ValueError("snapshots is not a list")
        return [h for h in history if isinstance(h, dict)]
    except (OSError, ValueError) as exc:
        warnings.append(
            f"snapshots/manifest.json was unreadable ({exc}); "
            "history rebuilt from snapshot directories")
        return []


def _history_entry_id(entry: dict):
    """Snapshot id for a history entry (legacy entries: path/date)."""
    if entry.get("snapshot_id"):
        return entry["snapshot_id"]
    path = entry.get("path") or ""
    name = path.rstrip("/").rsplit("/", 1)[-1]
    if _parse_snapshot_id(name):
        return name
    return entry.get("date")


def _allocate_snapshot_id(snapshots_dir: Path, snapshot_date: str,
                          history) -> tuple[str, int]:
    """Next unused snapshot id for snapshot_date; never reuses one.

    First snapshot of a day is ``<date>`` (revision 1); same-day
    republishes get ``<date>-2``, ``<date>-3``, ...  Both existing
    directories and manifest history are consulted, so an id whose
    directory was removed is still not reused and overwritten in the
    history.
    """
    used = set()
    for path in _snapshot_dirs(snapshots_dir):
        parsed = _parse_snapshot_id(path.name)
        if parsed and parsed[0] == snapshot_date:
            used.add(parsed[1])
    for entry in history:
        parsed = _parse_snapshot_id(_history_entry_id(entry) or "")
        if parsed and parsed[0] == snapshot_date:
            used.add(parsed[1])
    revision = 1
    while revision in used:
        revision += 1
    snapshot_id = (snapshot_date if revision == 1
                   else f"{snapshot_date}-{revision}")
    # Belt and braces against a race / unlisted dir: never overwrite.
    while (snapshots_dir / snapshot_id).exists():
        revision += 1
        snapshot_id = f"{snapshot_date}-{revision}"
    return snapshot_id, revision


def _previous_snapshot(snapshots_dir: Path, snapshot_id: str, warnings):
    """Latest valid snapshot strictly before snapshot_id, or None.

    Ordering is (date, revision), so a same-day republish diffs
    against the true previous snapshot -- the earlier same-day
    revision when one exists, otherwise the latest earlier day.
    A corrupt snapshot.json is reported in warnings and skipped in
    favor of the next earlier valid snapshot -- never silently
    treated as a baseline.
    """
    new_key = _snapshot_sort_key(snapshot_id)
    candidates = [p for p in reversed(_snapshot_dirs(snapshots_dir))
                  if _snapshot_sort_key(p.name) < new_key]
    for candidate in candidates:
        manifest = candidate / "snapshot.json"
        if not manifest.is_file():
            warnings.append(
                f"prior snapshot {candidate.name} has no snapshot.json; "
                "skipped for diff")
            continue
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            warnings.append(
                f"prior snapshot {candidate.name} snapshot.json is "
                f"unreadable ({exc}); skipped for diff")
            continue
        date_str, revision = _parse_snapshot_id(candidate.name)
        return {"snapshot_id": candidate.name, "date": date_str,
                "revision": revision, "data": data}
    return None


# -------------------------------------------------------------- products
def _provenance_block(ctx) -> dict:
    counts = ctx["counts"]
    return {
        "source": ctx["source"],
        "sources": ctx["sources"],
        "retrieval_dates": ctx["retrieval_dates"],
        "retrieved_at_range": ctx["retrieved_at_range"],
        "generated_at": ctx["generated_at"],
        "generated_at_clamped": ctx["generated_at_clamped"],
        "generated_at_note": ctx["generated_at_note"],
        "snapshot_date": ctx["snapshot_date"],
        "snapshot_id": ctx["snapshot_id"],
        "snapshot_revision": ctx["snapshot_revision"],
        "method": PUBLISH_METHOD,
        "license": LICENSE,
        "license_note": LICENSE_NOTE,
        "live": ctx["live"],
        "collection_status": ctx["collection_status"],
        "collection_note": ctx["collection_note"],
        "demo_records_present": counts["documents_demo"] > 0
        or counts["permits_demo"] > 0
        or counts.get("permits_mixed_demo_live", 0) > 0,
        "demo_live_counts": {
            "documents_demo": counts["documents_demo"],
            "documents_live": counts.get("documents_live", 0),
            "permits_demo_only": counts["permits_demo"],
            "permits_live_only": counts.get("permits_live", 0),
            "permits_mixed_demo_live": counts.get(
                "permits_mixed_demo_live", 0),
            "permits_without_documents": counts.get(
                "permits_without_documents", 0),
        },
        "demo_label_basis": (
            "derived from documents.is_demo and rai_items "
            "source-document counts, not permits.is_demo alone"),
    }


def _change_feed(ctx, diff) -> dict:
    return {
        "title": "ZQM Observatory - Permit Intelligence change feed",
        **_provenance_block(ctx),
        "is_baseline": ctx["is_baseline"],
        "previous_snapshot": ctx["previous_snapshot"],
        "previous_snapshot_date": ctx["previous_snapshot_date"],
        "collection_failures": ctx["failures"],
        "counts": {k: len(v) for k, v in diff.items()},
        **diff,
        "note": ("baseline snapshot: no previous valid snapshot "
                 "exists, so no documents or RAI changes are "
                 "reported as new; this inventory is the comparison "
                 "point for the next snapshot"
                 if ctx["is_baseline"] else
                 "changes are diffs of document fingerprints and "
                 "RAI-item statuses against the true previous "
                 f"snapshot ({ctx['previous_snapshot']}); a revised "
                 "document keeps its prior row/fingerprint in the "
                 "database history"),
    }


def _change_feed_md(ctx, feed) -> str:
    lines = [
        f"# Observatory Change Feed - Permit Intelligence - "
        f"{ctx['snapshot_id']}",
        "",
        f"- License: {LICENSE} ({LICENSE_NOTE})",
        f"- Source: {ctx['source']}",
        f"- Retrieval dates (records in database): "
        f"{', '.join(ctx['retrieval_dates']) or 'none recorded'}",
        f"- Generated: {ctx['generated_at']}"
        + (f" ({ctx['generated_at_note']})"
           if ctx["generated_at_clamped"] else ""),
        f"- Snapshot: {ctx['snapshot_id']} "
        f"(date {ctx['snapshot_date']}, revision "
        f"{ctx['snapshot_revision']}; snapshot directories are "
        "versioned and never overwritten)",
        f"- Method: {PUBLISH_METHOD}",
        f"- Collection: {ctx['collection_status']} - "
        f"{ctx['collection_note']}",
    ]
    if (ctx["counts"]["documents_demo"] or ctx["counts"]["permits_demo"]
            or ctx["counts"].get("permits_mixed_demo_live")):
        lines.append(
            "- Demo: demo-labeled records are present in this "
            f"snapshot ({ctx['counts']['documents_demo']} demo / "
            f"{ctx['counts'].get('documents_live', 0)} live documents; "
            "labels derived from document provenance counts) and "
            "demo records must not be cited as live monitoring.")
    lines.append("")
    if ctx["failures"]:
        lines += ["## Collection failures (visible, not silent)", ""]
        for f in ctx["failures"]:
            lines.append(
                f"- FAILED {f.get('agency')} {f.get('permit_no')} "
                f"sequences {f.get('sequences')}"
                + (f" ({f['label']})" if f.get("label") else "")
                + f": {f.get('error')}")
        lines.append("")
    if feed["is_baseline"]:
        lines += [
            "## Baseline snapshot",
            "",
            "This is the first snapshot: there is no previous valid "
            "snapshot to diff against, so nothing is reported as "
            "new or changed. The document-fingerprint and RAI-status "
            "inventories in snapshot.json are the baseline for the "
            "next snapshot.",
            "",
            f"- Permits: {ctx['counts']['permits']} "
            f"({ctx['counts']['permits_demo']} demo-only, "
            f"{ctx['counts'].get('permits_live', 0)} live-only, "
            f"{ctx['counts'].get('permits_mixed_demo_live', 0)} "
            "mixed demo+live)",
            f"- Documents: {ctx['counts']['documents']} "
            f"({ctx['counts']['documents_demo']} demo, "
            f"{ctx['counts'].get('documents_live', 0)} live)",
            f"- RAI items: {ctx['counts']['rai_items']} "
            f"{ctx['counts']['rai_by_status']}",
            "",
        ]
        return "\n".join(lines)

    lines += [f"Previous snapshot: {feed['previous_snapshot']}", ""]

    def doc_section(title, docs, extra=None):
        lines.extend([f"## {title} ({len(docs)})", ""])
        if not docs:
            lines.extend(["- None.", ""])
            return
        for d in docs:
            line = (f"- {d['permit_id']} document {d.get('document_id')}: "
                    f"{d.get('title')} "
                    f"[sha256 {(d.get('sha256') or '')[:12]}..., "
                    f"classification {d.get('classification')}, "
                    f"retrieved {d.get('retrieved_at')}"
                    + (", demo" if d.get("is_demo") else "") + "]")
            if extra and d.get("previous_sha256"):
                line += (" previous sha256: " + ", ".join(
                    s[:12] + "..." for s in d["previous_sha256"]))
            lines.append(line)
        lines.append("")

    doc_section("New documents", feed["new_documents"])
    doc_section("Revised documents", feed["revised_documents"], extra=True)
    doc_section("Removed documents (in previous snapshot, not current)",
                feed["removed_documents"])

    lines += [f"## RAI status changes ({len(feed['rai_status_changes'])})", ""]
    if feed["rai_status_changes"]:
        for c in feed["rai_status_changes"]:
            lines.append(
                f"- {c['permit_id']} RAI item {c.get('item_no')} "
                f"(id {c.get('rai_item_id')}, {c.get('discipline')}): "
                f"{c['old_status']} -> {c['new_status']}")
    else:
        lines.append("- None.")
    lines += ["", f"## New RAI items ({len(feed['new_rai_items'])})", ""]
    if feed["new_rai_items"]:
        for i in feed["new_rai_items"]:
            lines.append(
                f"- {i['permit_id']} RAI item {i.get('item_no')} "
                f"(id {i.get('id')}, {i.get('discipline')}): "
                f"{i.get('status')}")
    else:
        lines.append("- None.")
    lines += ["", f"## Removed RAI items ({len(feed['removed_rai_items'])})",
              ""]
    if feed["removed_rai_items"]:
        for i in feed["removed_rai_items"]:
            lines.append(
                f"- {i['permit_id']} RAI item {i.get('item_no')} "
                f"(id {i.get('id')}, {i.get('discipline')}): "
                f"was {i.get('status')}")
    else:
        lines.append("- None.")
    lines.append("")
    return "\n".join(lines)


def _digest_with_provenance(conn, ctx) -> str:
    digest = intel_digest(conn, digest_date=ctx["snapshot_date"])
    lines = [digest.rstrip("\n"), "", "## Provenance, license, collection",
             "",
             f"- License: {LICENSE} ({LICENSE_NOTE})",
             f"- Source: {ctx['source']}",
             f"- Retrieval dates (records in database): "
             f"{', '.join(ctx['retrieval_dates']) or 'none recorded'}",
             f"- Generated: {ctx['generated_at']} "
             f"(snapshot {ctx['snapshot_id']}, date "
             f"{ctx['snapshot_date']}, revision "
             f"{ctx['snapshot_revision']})"
             + (f" - {ctx['generated_at_note']}"
                if ctx["generated_at_clamped"] else ""),
             f"- Method: {PUBLISH_METHOD}",
             f"- Collection: {ctx['collection_status']} - "
             f"{ctx['collection_note']}",
             f"- Demo/live documents: "
             f"{ctx['counts']['documents_demo']} demo / "
             f"{ctx['counts'].get('documents_live', 0)} live "
             "(labels derived from document provenance counts, not "
             "the permit row flag alone)"]
    if ctx["failures"]:
        lines.append("- Collection failures this publish:")
        for f in ctx["failures"]:
            lines.append(f"  - FAILED {f.get('agency')} "
                         f"{f.get('permit_no')} sequences "
                         f"{f.get('sequences')}: {f.get('error')}")
    if ctx["is_baseline"]:
        lines.append("- Change feed: baseline snapshot (no previous "
                     "valid snapshot to diff against).")
    else:
        lines.append(f"- Change feed: diff against previous snapshot "
                     f"{ctx['previous_snapshot']} "
                     f"(see change-feed.md).")
    return "\n".join(lines) + "\n"


def _write_products(conn, dest: Path, ctx, feed, snapshot_manifest) -> list:
    """Write the full product set into dest; remove stale layer files."""
    dest.mkdir(parents=True, exist_ok=True)
    layers_dir = dest / "layers"
    layers_dir.mkdir(exist_ok=True)
    written = []
    provenance = _provenance_block(ctx)
    layer_names = set()
    for name, fc in export_geojson_layers(conn).items():
        layer_names.add(f"{name}.geojson")
        stamped = {**fc, "license": LICENSE, "source": ctx["source"],
                   "retrieval_dates": ctx["retrieval_dates"],
                   "generated_at": ctx["generated_at"],
                   "generated_at_clamped": ctx["generated_at_clamped"],
                   "generated_at_note": ctx["generated_at_note"],
                   "snapshot_date": ctx["snapshot_date"],
                   "snapshot_id": ctx["snapshot_id"],
                   "snapshot_revision": ctx["snapshot_revision"],
                   "live": ctx["live"],
                   "collection_status": ctx["collection_status"],
                   "collection_note": ctx["collection_note"],
                   "method": PUBLISH_METHOD, "observatory": provenance}
        path = layers_dir / f"{name}.geojson"
        path.write_text(json.dumps(stamped, indent=2) + "\n",
                        encoding="utf-8")
        written.append(path)
    for stale in layers_dir.glob("*.geojson"):
        if stale.name not in layer_names:
            stale.unlink()

    catalog = stac_catalog(conn, generated_at=ctx["generated_at"])
    catalog["license"] = LICENSE
    catalog["license_note"] = LICENSE_NOTE
    catalog["observatory:source"] = ctx["source"]
    catalog["observatory:sources"] = ctx["sources"]
    catalog["observatory:retrieval_dates"] = ctx["retrieval_dates"]
    catalog["observatory:retrieved_at_range"] = ctx["retrieved_at_range"]
    catalog["observatory:method"] = PUBLISH_METHOD
    catalog["observatory:snapshot_date"] = ctx["snapshot_date"]
    catalog["observatory:snapshot_id"] = ctx["snapshot_id"]
    catalog["observatory:snapshot_revision"] = ctx["snapshot_revision"]
    catalog["observatory:generated_at_clamped"] = (
        ctx["generated_at_clamped"])
    catalog["observatory:generated_at_note"] = ctx["generated_at_note"]
    catalog["observatory:live"] = ctx["live"]
    catalog["observatory:collection_status"] = ctx["collection_status"]
    catalog["observatory:collection_note"] = ctx["collection_note"]
    catalog["observatory:collection_failures"] = ctx["failures"]
    for item in catalog.get("items", []):
        item.setdefault("properties", {})["observatory:license"] = LICENSE
    path = dest / "stac-catalog.json"
    path.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    written.append(path)

    path = dest / "intel-digest.md"
    path.write_text(_digest_with_provenance(conn, ctx), encoding="utf-8")
    written.append(path)

    path = dest / "change-feed.json"
    path.write_text(json.dumps(feed, indent=2) + "\n", encoding="utf-8")
    written.append(path)

    path = dest / "change-feed.md"
    path.write_text(_change_feed_md(ctx, feed), encoding="utf-8")
    written.append(path)

    path = dest / "snapshot.json"
    path.write_text(json.dumps(snapshot_manifest, indent=2) + "\n",
                    encoding="utf-8")
    written.append(path)
    return written


def _history_entry_from_dir(child: Path):
    """Rebuild a manifest entry from a snapshot dir, or None."""
    snap = child / "snapshot.json"
    if not snap.is_file():
        return None
    try:
        old = json.loads(snap.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    date_str, revision = _parse_snapshot_id(child.name)
    return {
        "date": date_str,
        "snapshot_id": child.name,
        "snapshot_revision": revision,
        "generated_at": old.get("generated_at"),
        "generated_at_clamped": old.get("generated_at_clamped", False),
        "source": old.get("source"),
        "sources": old.get("sources", []),
        "retrieval_dates": old.get("retrieval_dates", []),
        "retrieved_at_range": old.get("retrieved_at_range"),
        "method": old.get("method"),
        "counts": old.get("counts", {}),
        "change_counts": old.get("change_counts", {}),
        "license": LICENSE,
        "status": old.get("status"),
        "collection_status": old.get("collection_status"),
        "collection_failures": len(old.get("collection_failures", [])),
        "is_baseline": old.get("is_baseline"),
        "previous_snapshot": old.get("previous_snapshot"),
        "path": f"snapshots/{child.name}",
        "recovered_from_snapshot_dir": True,
    }


def _update_history(snapshots_dir: Path, entry: dict, warnings,
                    prior_history=None) -> Path:
    """Maintain snapshots/manifest.json: one entry per snapshot.

    Entries are keyed by snapshot_id, so same-day revisions each keep
    their own history entry instead of replacing the day's entry.
    Existing snapshot directories missing from the manifest (corrupt
    manifest, or a crash between snapshot write and manifest update)
    are reconciled back in from their snapshot.json.
    """
    manifest_path = snapshots_dir / "manifest.json"
    history = (list(prior_history) if prior_history is not None
               else _read_history(snapshots_dir, warnings))
    by_id = {}
    for item in history:
        item_id = _history_entry_id(item)
        if item_id:
            # Normalize legacy entries so every entry carries its id.
            parsed = _parse_snapshot_id(item_id)
            item = {**item, "snapshot_id": item_id}
            if parsed:
                item.setdefault("date", parsed[0])
                item.setdefault("snapshot_revision", parsed[1])
                item.setdefault("path", f"snapshots/{item_id}")
            by_id[item_id] = item
    for child in _snapshot_dirs(snapshots_dir):
        if child.name not in by_id:
            recovered = _history_entry_from_dir(child)
            if recovered is not None:
                by_id[child.name] = recovered
    by_id[entry["snapshot_id"]] = entry
    history = sorted(by_id.values(),
                       key=lambda h: _snapshot_sort_key(h["snapshot_id"]))
    latest = history[-1] if history else entry
    manifest = {
        "title": "ZQM Observatory - Permit Intelligence snapshot history",
        "license": LICENSE,
        "license_note": LICENSE_NOTE,
        "method": PUBLISH_METHOD,
        "generated_at": entry["generated_at"],
        "generated_at_clamped": entry.get("generated_at_clamped", False),
        "generated_at_note": entry.get("generated_at_note"),
        "latest_snapshot": latest["snapshot_id"],
        "latest_snapshot_id": latest["snapshot_id"],
        "latest_snapshot_date": latest.get("date"),
        "snapshot_count": len(history),
        "snapshots": history,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n",
                             encoding="utf-8")
    return manifest_path


# ------------------------------------------------------------------ main
def run_publish(conn: sqlite3.Connection, watchlist, out_dir,
                live: bool = False, now=None,
                collector_factory=None) -> dict:
    """Collect (if live) and regenerate Observatory snapshot products.

    watchlist: list of {agency, permit_no, sequences: [str], label}
    (config/loading is WS-C's; this accepts the list). Returns a
    JSON-serializable summary dict. See module docstring for the
    failure, offline, baseline, and license semantics.
    """
    init_db(conn)
    requested_moment = _normalize_now(now)
    out_dir = Path(out_dir)
    snapshots_dir = out_dir / "snapshots"
    snapshots_dir.mkdir(parents=True, exist_ok=True)
    entries_watch = _normalize_watchlist(watchlist)
    warnings: list[str] = []

    collection_status, collection, collection_note = _collect(
        conn, entries_watch, live, collector_factory)
    failures = [e for e in collection if e["status"] in ("failed", "partial")]

    inventory = _inventory(conn)

    # generated_at is computed AFTER collection and must never precede
    # the latest retrieval timestamp the snapshot contains. With no
    # explicit `now`, use the post-collection clock; with an explicit
    # earlier `now` (or future-dated retrievals), clamp to the latest
    # retrieval and say so on every product.
    moment = requested_moment if now is not None else _normalize_now(None)
    latest_retrieved = inventory.get("latest_retrieved_at")
    generated_at_clamped = bool(
        latest_retrieved is not None and moment < latest_retrieved)
    if generated_at_clamped:
        generated_moment = latest_retrieved
        generated_at = generated_moment.isoformat()
        generated_at_note = (
            "generated_at clamped: requested publish time "
            f"{moment.isoformat(timespec='seconds')} preceded the "
            "latest retrieval timestamp contained in this snapshot "
            f"({inventory['retrieved_at_range']['latest']}), so "
            "generated_at is that retrieval timestamp rather than a "
            "time before the records were retrieved")
        warnings.append(generated_at_note)
    else:
        generated_moment = moment
        generated_at = moment.isoformat(timespec="seconds")
        generated_at_note = (
            "generated_at computed after collection and is at or "
            "after the latest retrieval timestamp contained in this "
            "snapshot")
    snapshot_date = generated_moment.date().isoformat()

    # Versioned snapshot id: a same-day republish allocates the next
    # revision instead of overwriting the prior snapshot in place.
    prior_history = _read_history(snapshots_dir, warnings)
    snapshot_id, snapshot_revision = _allocate_snapshot_id(
        snapshots_dir, snapshot_date, prior_history)
    previous = _previous_snapshot(snapshots_dir, snapshot_id, warnings)
    is_baseline = previous is None
    if is_baseline:
        diff = {"new_documents": [], "revised_documents": [],
                "removed_documents": [], "rai_status_changes": [],
                "new_rai_items": [], "removed_rai_items": []}
    else:
        prev_data = previous["data"]
        new_docs, revised_docs, removed_docs = _diff_documents(
            prev_data.get("documents", []), inventory["documents"])
        rai_changes, new_rai, removed_rai = _diff_rai(
            prev_data.get("rai_items", []), inventory["rai_items"])
        diff = {"new_documents": new_docs, "revised_documents": revised_docs,
                "removed_documents": removed_docs,
                "rai_status_changes": rai_changes,
                "new_rai_items": new_rai, "removed_rai_items": removed_rai}

    if live and collection_status in ("ok", "partial", "failed"):
        source = ("Florida WMD public permit-metadata surfaces "
                  "(per-district adapters; public agency records; "
                  "document downloads not fetched where robots "
                  "disallows) plus records already in the local "
                  "database")
    elif live:
        source = ("local permit-intelligence database (live collection "
                  "requested but nothing was collected; see collection "
                  "note)")
    else:
        source = ("local permit-intelligence database (offline publish, "
                  "no collection this run; underlying records are "
                  "public agency records / labeled demo fixtures as "
                  "flagged per record)")

    if collection_status == "skipped_offline":
        status = "ok"
    elif collection_status == "no_watchlist_entries":
        status = "partial"
    else:
        status = collection_status

    ctx = {
        "snapshot_date": snapshot_date, "snapshot_id": snapshot_id,
        "snapshot_revision": snapshot_revision,
        "generated_at": generated_at,
        "generated_at_clamped": generated_at_clamped,
        "generated_at_note": generated_at_note,
        "live": bool(live),
        "source": source, "sources": inventory["sources"],
        "retrieval_dates": inventory["retrieval_dates"],
        "retrieved_at_range": inventory["retrieved_at_range"],
        "collection_status": collection_status,
        "collection_note": collection_note, "failures": failures,
        "counts": inventory["counts"], "is_baseline": is_baseline,
        "previous_snapshot": (previous["snapshot_id"]
                              if previous else None),
        "previous_snapshot_date": previous["date"] if previous else None,
    }
    feed = _change_feed(ctx, diff)
    snapshot_manifest = {
        "title": "ZQM Observatory - Permit Intelligence snapshot",
        **_provenance_block(ctx),
        "status": status,
        "live": bool(live),
        "watchlist": entries_watch,
        "collection": collection,
        "collection_failures": failures,
        "is_baseline": is_baseline,
        "previous_snapshot": ctx["previous_snapshot"],
        "previous_snapshot_date": ctx["previous_snapshot_date"],
        "change_counts": feed["counts"],
        "counts": inventory["counts"],
        "permits": inventory["permits"],
        "documents": inventory["documents"],
        "rai_items": inventory["rai_items"],
        "warnings": warnings,
    }

    # Build the snapshot in a temp dir, then move it into its
    # versioned directory. The target was allocated unused above and
    # is never deleted/replaced: a same-day republish preserves the
    # prior snapshot byte-for-byte.
    tmp_dir = snapshots_dir / f".tmp-publish-{snapshot_id}-{os.getpid()}"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    snapshot_dir = snapshots_dir / snapshot_id
    try:
        _write_products(conn, tmp_dir, ctx, feed, snapshot_manifest)
        if snapshot_dir.exists():
            raise FileExistsError(
                f"snapshot directory {snapshot_dir} already exists; "
                "refusing to overwrite snapshot history")
        tmp_dir.rename(snapshot_dir)
    finally:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)

    # Latest-published products at the root, for compatibility with
    # consumers of the pre-snapshot layout. This is a convenience
    # copy only; the versioned snapshot above is the history.
    root_products = _write_products(conn, out_dir, ctx, feed,
                                    snapshot_manifest)

    history_entry = {
        "date": snapshot_date,
        "snapshot_id": snapshot_id,
        "snapshot_revision": snapshot_revision,
        "generated_at": generated_at,
        "generated_at_clamped": generated_at_clamped,
        "generated_at_note": generated_at_note,
        "live": bool(live),
        "source": source,
        "sources": inventory["sources"],
        "retrieval_dates": inventory["retrieval_dates"],
        "retrieved_at_range": inventory["retrieved_at_range"],
        "method": PUBLISH_METHOD,
        "counts": inventory["counts"],
        "change_counts": feed["counts"],
        "license": LICENSE,
        "status": status,
        "collection_status": collection_status,
        "collection_failures": len(failures),
        "is_baseline": is_baseline,
        "previous_snapshot": ctx["previous_snapshot"],
        "previous_snapshot_date": ctx["previous_snapshot_date"],
        "path": f"snapshots/{snapshot_id}",
    }
    manifest_path = _update_history(snapshots_dir, history_entry, warnings,
                                    prior_history=prior_history)

    snapshot_products = sorted(
        str(p) for p in snapshot_dir.rglob("*") if p.is_file())
    return {
        "status": status,
        "live": bool(live),
        "collection_status": collection_status,
        "collection_note": collection_note,
        "collection": collection,
        "failures": failures,
        "snapshot_date": snapshot_date,
        "snapshot_id": snapshot_id,
        "snapshot_revision": snapshot_revision,
        "generated_at": generated_at,
        "generated_at_clamped": generated_at_clamped,
        "generated_at_note": generated_at_note,
        "out_dir": str(out_dir),
        "snapshot_dir": str(snapshot_dir),
        "manifest_path": str(manifest_path),
        "previous_snapshot": ctx["previous_snapshot"],
        "previous_snapshot_date": ctx["previous_snapshot_date"],
        "is_baseline": is_baseline,
        "counts": inventory["counts"],
        "changes": feed["counts"],
        "license": LICENSE,
        "source": source,
        "sources": inventory["sources"],
        "retrieval_dates": inventory["retrieval_dates"],
        "retrieved_at_range": inventory["retrieved_at_range"],
        "method": PUBLISH_METHOD,
        "products": snapshot_products + [str(p) for p in root_products]
        + [str(manifest_path)],
        "warnings": warnings,
    }
