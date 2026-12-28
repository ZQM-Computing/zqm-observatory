"""Full permit-history inventory backfill (all five Florida WMDs).

Bulk-but-polite ingestion of each district's public permit-inventory
sources into a dedicated internal store (``data/permit_history.db``,
separate from the demo/monitor DB so dashboard demo counts are never
polluted). Sources are public ArcGIS REST layers (district GIS permit
inventories) queried with pagination (``resultOffset`` /
``resultRecordCount``, ordered by OBJECTID), checkpointed per page so a
run can resume, deduped on (district, source, source record id), with
provenance (source URL, retrieved_at, attribute hash) on every record
and failures recorded in ``backfill_runs`` -- never silent.

Geometry policy (owner directive 2026-12-14): full detail, no
simplification. Queries omit ``maxAllowableOffset`` and
``geometryPrecision``; geometry is stored vertex-for-vertex as
published. Rendering thousands of full polygons is a display concern
(points/clustering at low zoom, full polygon on selection); stored
geometry is never degraded.

Honest scope: a GIS inventory layer is the district's published
current-state inventory (it typically includes historical/expired
permits with issue/expiry dates, but it is not a document index and
not a status-change history). Document-index history is collected
separately where metadata APIs legitimately allow it; see
docs/FULL_HISTORY.md. License for derived products: UNDECIDED; the
full dataset is internal, never published as bulk download.

ZQM is Alex Zelenski's portfolio pen name, not a registered entity.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from .site_map import PoliteFetcher, SiteMapError

DEFAULT_HISTORY_DB = "data/permit_history.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS inventory_sources (
    source_key TEXT PRIMARY KEY,
    district TEXT NOT NULL,
    kind TEXT NOT NULL,
    layer_url TEXT NOT NULL,
    description TEXT,
    source_total INTEGER,
    total_checked_at TEXT,
    notes TEXT
);
CREATE TABLE IF NOT EXISTS inventory_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    district TEXT NOT NULL,
    source_key TEXT NOT NULL,
    source_record_id TEXT NOT NULL,
    permit_no TEXT,
    sequence TEXT,
    title TEXT,
    applicant TEXT,
    status TEXT,
    county TEXT,
    issue_date TEXT,
    expiry_date TEXT,
    received_date TEXT,
    attributes_json TEXT NOT NULL,
    geometry_json TEXT,
    vertex_count INTEGER NOT NULL DEFAULT 0,
    bbox_json TEXT,
    attr_hash TEXT NOT NULL,
    record_hash TEXT,
    source_url TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    UNIQUE(district, source_key, source_record_id)
);
CREATE INDEX IF NOT EXISTS idx_inv_district_permit
    ON inventory_records(district, permit_no, sequence);
CREATE TABLE IF NOT EXISTS backfill_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL,
    district TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    status TEXT NOT NULL DEFAULT 'running',
    source_total INTEGER,
    next_offset INTEGER NOT NULL DEFAULT 0,
    pages INTEGER NOT NULL DEFAULT 0,
    records_seen INTEGER NOT NULL DEFAULT 0,
    records_new INTEGER NOT NULL DEFAULT 0,
    records_changed INTEGER NOT NULL DEFAULT 0,
    error TEXT
);
CREATE TABLE IF NOT EXISTS backfill_run_records (
    run_id INTEGER NOT NULL REFERENCES backfill_runs(id),
    source_key TEXT NOT NULL,
    source_record_id TEXT NOT NULL,
    record_hash TEXT NOT NULL,
    snapshot_json TEXT,
    observed_at TEXT,
    source_url TEXT,
    PRIMARY KEY(run_id, source_key, source_record_id)
);
CREATE INDEX IF NOT EXISTS idx_backfill_run_records_source
    ON backfill_run_records(source_key, run_id);
CREATE TABLE IF NOT EXISTS document_index (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    district TEXT NOT NULL,
    permit_no TEXT NOT NULL,
    sequence TEXT NOT NULL,
    doc_id TEXT NOT NULL,
    title TEXT,
    doc_date TEXT,
    attributes_json TEXT NOT NULL,
    source_url TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    UNIQUE(district, permit_no, sequence, doc_id)
);
CREATE INDEX IF NOT EXISTS idx_docidx_permit
    ON document_index(district, permit_no, sequence);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect_history(path: str | Path | None = None) -> sqlite3.Connection:
    path = str(path or DEFAULT_HISTORY_DB)
    if path != ":memory:":
        parent = Path(path).expanduser().parent
        if str(parent):
            parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    record_columns = {row[1] for row in conn.execute(
        "PRAGMA table_info(inventory_records)")}
    if "record_hash" not in record_columns:
        conn.execute("ALTER TABLE inventory_records ADD COLUMN record_hash TEXT")
    # Legacy attr_hash excludes geometry. Leave record_hash NULL so the
    # first upgraded read can recompute it from the stored attributes+geometry.
    run_record_columns = {row[1] for row in conn.execute(
        "PRAGMA table_info(backfill_run_records)")}
    for column in ("snapshot_json", "observed_at", "source_url"):
        if column not in run_record_columns:
            conn.execute(
                f"ALTER TABLE backfill_run_records ADD COLUMN {column} TEXT")
    conn.commit()
    return conn


# ------------------------------------------------------------- sources
# Field maps: candidate attribute names, first present wins. Sources are
# added only after live verification (layer metadata + count query);
# see docs/FULL_HISTORY.md for receipts per source.
SOURCES: dict[str, dict] = {}


def register_source(key, district, layer_url, description, field_map,
                    notes="", kind="arcgis_layer", enabled=True,
                    window_et=None):
    SOURCES[key] = {
        "source_key": key, "district": district, "kind": kind,
        "layer_url": layer_url, "description": description,
        "field_map": field_map, "notes": notes,
        "enabled": enabled, "window_et": window_et,
    }


def window_open(source: dict, now=None) -> bool:
    """True if the source's ET service window (start,end hours) is open."""
    window = source.get("window_et")
    if not window:
        return True
    from zoneinfo import ZoneInfo
    now = now or datetime.now(ZoneInfo("America/New_York"))
    return window[0] <= now.hour < window[1]


def _pick(attrs: dict, candidates):
    for name in candidates or []:
        if name in attrs and attrs[name] not in (None, ""):
            return attrs[name]
    return None


def _iso_date(value):
    """ArcGIS epoch-ms or ISO string -> ISO date string or None."""
    if value in (None, "", 0):
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(
                value / 1000.0, tz=timezone.utc).date().isoformat()
        except (OverflowError, OSError, ValueError):
            return None
    text = str(value).strip()
    return text[:10] if len(text) >= 10 else text or None


def count_vertices(geometry) -> int:
    if not geometry:
        return 0
    coords = geometry.get("coordinates")
    if coords is None:
        return 1 if geometry.get("type") == "Point" else 0

    def walk(c):
        if isinstance(c, (list, tuple)):
            if c and all(isinstance(x, (int, float)) for x in c):
                return 1
            return sum(walk(x) for x in c)
        return 0
    return walk(coords)


def geometry_bbox(geometry):
    pts = []

    def walk(c):
        if isinstance(c, (list, tuple)):
            if len(c) >= 2 and all(
                    isinstance(x, (int, float)) for x in c[:2]):
                pts.append((c[0], c[1]))
            else:
                for x in c:
                    walk(x)
    if geometry:
        walk(geometry.get("coordinates"))
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]


class HistoryError(RuntimeError):
    pass


class ArcGISInventoryClient:
    """Paginated, robots-first ArcGIS layer reader (metadata + features)."""

    def __init__(self, fetcher: PoliteFetcher | None = None):
        self.fetcher = fetcher or PoliteFetcher()

    def _get_json(self, url: str) -> dict:
        status, body = self.fetcher.fetch(url)
        if status != 200:
            raise HistoryError(f"GET {url} -> HTTP {status}")
        try:
            data = json.loads(body.decode("utf-8", "replace"))
        except json.JSONDecodeError as exc:
            raise HistoryError(f"GET {url} -> invalid JSON: {exc}")
        if isinstance(data, dict) and data.get("error"):
            raise HistoryError(
                f"GET {url} -> ArcGIS error {data['error']}")
        return data

    def layer_metadata(self, layer_url: str) -> dict:
        return self._get_json(layer_url + "?f=json")

    def _post_json(self, url: str, params: dict) -> dict:
        # POST form: district ArcGIS hosts drop long GETs / large
        # responses intermittently (observed 2026-12-14); post_form
        # carries the bounded transient-drop retry policy.
        body = self.fetcher.post_form(url, params)
        try:
            data = json.loads(body.decode("utf-8", "replace"))
        except json.JSONDecodeError as exc:
            raise HistoryError(f"POST {url} -> invalid JSON: {exc}")
        if isinstance(data, dict) and data.get("error"):
            raise HistoryError(f"POST {url} -> ArcGIS error {data['error']}")
        return data

    def count(self, layer_url: str, where: str = "1=1") -> int:
        data = self._post_json(f"{layer_url}/query",
                               {"where": where,
                                "returnCountOnly": "true", "f": "json"})
        if "count" not in data:
            raise HistoryError(f"count query missing count: {data!r:.200}")
        return int(data["count"])

    def page(self, layer_url: str, offset: int, page_size: int,
             order_field: str = "OBJECTID", where: str = "1=1") -> dict:
        """One GeoJSON page. No simplification parameters, ever."""
        return self._post_json(f"{layer_url}/query", {
            "where": where,
            "outFields": "*",
            "returnGeometry": "true",
            "outSR": "4326",
            "orderByFields": f"{order_field} ASC",
            "resultOffset": offset,
            "resultRecordCount": page_size,
            "f": "geojson",
        })


def _record_snapshot(source: dict, feature: dict):
    attrs = feature.get("properties") or {}
    fm = source["field_map"]
    record_id = _pick(attrs, fm.get("record_id"))
    if record_id is None:
        record_id = feature.get("id")
    if record_id is None:
        raise HistoryError(
            f"{source['source_key']}: feature without record id: "
            f"{str(attrs)[:200]}")
    geometry = feature.get("geometry")
    attr_json = json.dumps(attrs, sort_keys=True, default=str)
    geometry_json = (json.dumps(geometry, sort_keys=True, default=str)
                     if geometry is not None else None)
    attr_hash = hashlib.sha256(attr_json.encode()).hexdigest()
    geometry_hash = (hashlib.sha256(geometry_json.encode()).hexdigest()
                     if geometry_json is not None else None)
    record_hash = hashlib.sha256(json.dumps(
        {"attributes": attrs, "geometry": geometry},
        sort_keys=True, default=str).encode()).hexdigest()
    values = {
        "district": source["district"],
        "source_key": source["source_key"],
        "source_record_id": str(record_id),
        "permit_no": _s(_pick(attrs, fm.get("permit_no"))),
        "sequence": _s(_pick(attrs, fm.get("sequence"))),
        "title": _s(_pick(attrs, fm.get("title"))),
        "applicant": _s(_pick(attrs, fm.get("applicant"))),
        "status": _s(_pick(attrs, fm.get("status"))),
        "county": _s(_pick(attrs, fm.get("county"))),
        "issue_date": _iso_date(_pick(attrs, fm.get("issue_date"))),
        "expiry_date": _iso_date(_pick(attrs, fm.get("expiry_date"))),
        "received_date": _iso_date(_pick(attrs, fm.get("received_date"))),
        "attributes_json": attr_json,
        "geometry_json": geometry_json,
        "vertex_count": count_vertices(geometry),
        "bbox_json": (json.dumps(geometry_bbox(geometry))
                      if geometry else None),
        "attr_hash": attr_hash,
        "record_hash": record_hash,
        "source_url": source["layer_url"],
    }
    snapshot = {
        "normalized": {key: values[key] for key in (
            "district", "source_key", "source_record_id", "permit_no",
            "sequence", "title", "applicant", "status", "county",
            "issue_date", "expiry_date", "received_date")},
        "attributes": attrs,
        "geometry_hash": geometry_hash,
        "source_url": source["layer_url"],
    }
    return values, snapshot


def upsert_record(conn, source: dict, feature: dict, retrieved_at: str,
                  run_id: int | None = None):
    values, snapshot = _record_snapshot(source, feature)
    existing = conn.execute(
        "SELECT id, attr_hash, record_hash, attributes_json, geometry_json "
        "FROM inventory_records WHERE district=? AND source_key=? "
        "AND source_record_id=?",
        (values["district"], values["source_key"],
         values["source_record_id"])).fetchone()
    if existing is None:
        conn.execute(
            "INSERT INTO inventory_records (district, source_key, "
            "source_record_id, permit_no, sequence, title, applicant, "
            "status, county, issue_date, expiry_date, received_date, "
            "attributes_json, geometry_json, vertex_count, bbox_json, "
            "attr_hash, record_hash, source_url, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (values["district"], values["source_key"],
             values["source_record_id"], values["permit_no"],
             values["sequence"], values["title"], values["applicant"],
             values["status"], values["county"], values["issue_date"],
             values["expiry_date"], values["received_date"],
             values["attributes_json"], values["geometry_json"],
             values["vertex_count"], values["bbox_json"],
             values["attr_hash"], values["record_hash"],
             values["source_url"], retrieved_at, retrieved_at))
        result = "new"
    else:
        prior_hash = existing["record_hash"]
        if not prior_hash:
            prior_attrs = json.loads(existing["attributes_json"] or "{}")
            prior_geometry = (json.loads(existing["geometry_json"])
                              if existing["geometry_json"] else None)
            prior_hash = hashlib.sha256(json.dumps(
                {"attributes": prior_attrs, "geometry": prior_geometry},
                sort_keys=True, default=str).encode()).hexdigest()
        changed = prior_hash != values["record_hash"]
        conn.execute(
            "UPDATE inventory_records SET permit_no=?, sequence=?, title=?, "
            "applicant=?, status=?, county=?, issue_date=?, expiry_date=?, "
            "received_date=?, attributes_json=?, geometry_json=?, "
            "vertex_count=?, bbox_json=?, attr_hash=?, record_hash=?, "
            "last_seen=? WHERE id=?",
            (values["permit_no"], values["sequence"], values["title"],
             values["applicant"], values["status"], values["county"],
             values["issue_date"], values["expiry_date"],
             values["received_date"], values["attributes_json"],
             values["geometry_json"], values["vertex_count"],
             values["bbox_json"], values["attr_hash"], values["record_hash"],
             retrieved_at, existing["id"]))
        result = "changed" if changed else "seen"

    if run_id is not None:
        conn.execute(
            "INSERT OR IGNORE INTO backfill_run_records "
            "(run_id, source_key, source_record_id, record_hash, "
            "snapshot_json, observed_at, source_url) "
            "VALUES (?,?,?,?,?,?,?)",
            (run_id, values["source_key"], values["source_record_id"],
             values["record_hash"],
             json.dumps(snapshot, sort_keys=True, default=str),
             retrieved_at, values["source_url"]))
    return result


def _s(value):
    return None if value is None else str(value)


def backfill_source(conn, source: dict, client: ArcGISInventoryClient,
                    page_size: int = 1000, resume: bool = True,
                    max_pages: int | None = None,
                    sleep=time.sleep) -> dict:
    """Backfill one source; checkpoint after every page; resumable."""
    conn.execute(
        "INSERT INTO inventory_sources (source_key, district, kind, "
        "layer_url, description, notes) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(source_key) DO UPDATE SET layer_url=excluded.layer_url,"
        " description=excluded.description, notes=excluded.notes",
        (source["source_key"], source["district"], source["kind"],
         source["layer_url"], source["description"], source["notes"]))
    conn.commit()

    run = None
    if resume:
        run = conn.execute(
            "SELECT * FROM backfill_runs WHERE source_key=? AND "
            "status IN ('running','failed','partial') "
            "ORDER BY id DESC LIMIT 1",
            (source["source_key"],)).fetchone()
    total = client.count(source["layer_url"])
    if run is not None and run["source_total"] != total:
        conn.execute(
            "UPDATE backfill_runs SET status='failed', finished_at=?, error=? "
            "WHERE id=?",
            (now_iso(),
             "source total changed since checkpoint; refusing to mix captures",
             run["id"]))
        conn.commit()
        run = None
    checked = now_iso()
    conn.execute(
        "UPDATE inventory_sources SET source_total=?, "
        "total_checked_at=? WHERE source_key=?",
        (total, checked, source["source_key"]))
    if run is None:
        cur = conn.execute(
            "INSERT INTO backfill_runs (source_key, district, started_at,"
            " status, source_total) VALUES (?,?,?,'running',?)",
            (source["source_key"], source["district"], checked, total))
        run_id, offset = cur.lastrowid, 0
        seen = new = changed = pages = 0
    else:
        run_id, offset = run["id"], run["next_offset"]
        seen, new = run["records_seen"], run["records_new"]
        changed, pages = run["records_changed"], run["pages"]
        conn.execute(
            "UPDATE backfill_runs SET status='running', error=NULL, "
            "source_total=? WHERE id=?", (total, run_id))
    conn.commit()

    order_field = source["field_map"].get("order_field", "OBJECTID")
    try:
        while offset < total:
            if max_pages is not None and pages >= max_pages:
                conn.execute(
                    "UPDATE backfill_runs SET status='partial', "
                    "next_offset=?, pages=?, records_seen=?, "
                    "records_new=?, records_changed=? WHERE id=?",
                    (offset, pages, seen, new, changed, run_id))
                conn.commit()
                return _run_summary(conn, run_id, total)
            data = client.page(source["layer_url"], offset, page_size,
                               order_field=order_field)
            features = data.get("features")
            if features is None:
                raise HistoryError(
                    f"page at offset {offset} has no features key")
            retrieved = now_iso()
            for feature in features:
                result = upsert_record(
                    conn, source, feature, retrieved, run_id=run_id)
                seen += 1
                if result == "new":
                    new += 1
                elif result == "changed":
                    changed += 1
            pages += 1
            offset += len(features)
            conn.execute(
                "UPDATE backfill_runs SET next_offset=?, pages=?, "
                "records_seen=?, records_new=?, records_changed=? "
                "WHERE id=?",
                (offset, pages, seen, new, changed, run_id))
            conn.commit()
            if not features:
                break
    except Exception as exc:  # recorded, never silent
        conn.execute(
            "UPDATE backfill_runs SET status='failed', error=?, "
            "next_offset=?, pages=?, records_seen=?, records_new=?, "
            "records_changed=? WHERE id=?",
            (f"{type(exc).__name__}: {exc}", offset, pages, seen, new,
             changed, run_id))
        conn.commit()
        raise
    conn.execute(
        "UPDATE backfill_runs SET status='complete', finished_at=?, "
        "next_offset=?, pages=?, records_seen=?, records_new=?, "
        "records_changed=? WHERE id=?",
        (now_iso(), offset, pages, seen, new, changed, run_id))
    conn.commit()
    return _run_summary(conn, run_id, total)


def _snapshot_is_count_complete(conn, run) -> bool:
    if run is None or run["status"] != "complete":
        return False
    expected = run["source_total"]
    if not isinstance(expected, int) or expected < 0:
        return False
    membership = conn.execute(
        "SELECT COUNT(*) n, COUNT(DISTINCT source_record_id) distinct_n "
        "FROM backfill_run_records WHERE run_id=? AND source_key=?",
        (run["id"], run["source_key"])).fetchone()
    return (run["records_seen"] == expected
            and membership["n"] == expected
            and membership["distinct_n"] == expected)


def snapshot_reconciliation(conn, source_key: str,
                            run_id: int | None = None) -> dict:
    """Compare two count-complete inventory captures without tombstoning.

    A run is eligible only when it completed and its unique captured record
    IDs equal both the run's source count and records_seen. Older runs made
    before run-membership tracking was installed are intentionally ineligible.
    Missing IDs are reported as unobserved, never as deleted.
    """
    if run_id is None:
        current = conn.execute(
            "SELECT * FROM backfill_runs WHERE source_key=? "
            "ORDER BY id DESC LIMIT 1", (source_key,)).fetchone()
    else:
        current = conn.execute(
            "SELECT * FROM backfill_runs WHERE source_key=? AND id=?",
            (source_key, run_id)).fetchone()
    if current is None:
        raise HistoryError(f"no backfill run found for source {source_key!r}")
    base = {
        "source_key": source_key,
        "run_id": current["id"],
        "run_status": current["status"],
        "source_total": current["source_total"],
        "records_seen": current["records_seen"],
        "snapshot_eligible": _snapshot_is_count_complete(conn, current),
        "baseline_run_id": None,
        "new_since_baseline": 0,
        "unobserved_since_baseline": 0,
        "changed_since_baseline": 0,
        "new_ids_sample": [],
        "unobserved_ids_sample": [],
        "changed_ids_sample": [],
        "deletion_inference": "NOT_MADE",
    }
    if not base["snapshot_eligible"]:
        base["comparison_state"] = "incomplete_capture"
        base["limitation"] = (
            "Run is partial, failed, count-mismatched, or lacks complete "
            "per-run ID membership; no absence comparison is safe.")
        return base

    candidates = conn.execute(
        "SELECT * FROM backfill_runs WHERE source_key=? AND id<? "
        "AND status='complete' ORDER BY id DESC",
        (source_key, current["id"])).fetchall()
    previous = next((candidate for candidate in candidates
                     if _snapshot_is_count_complete(conn, candidate)), None)
    if previous is None:
        base["comparison_state"] = "baseline_unavailable"
        base["limitation"] = (
            "No earlier count-complete run with captured ID membership "
            "exists; legacy runs are not retroactively treated as baselines.")
        return base

    old_rows = conn.execute(
        "SELECT source_record_id, record_hash FROM backfill_run_records "
        "WHERE run_id=? AND source_key=?",
        (previous["id"], source_key)).fetchall()
    new_rows = conn.execute(
        "SELECT source_record_id, record_hash FROM backfill_run_records "
        "WHERE run_id=? AND source_key=?",
        (current["id"], source_key)).fetchall()
    old = {row["source_record_id"]: row["record_hash"] for row in old_rows}
    new = {row["source_record_id"]: row["record_hash"] for row in new_rows}
    added = sorted(new.keys() - old.keys())
    missing = sorted(old.keys() - new.keys())
    changed = sorted(key for key in old.keys() & new.keys()
                     if old[key] != new[key])
    base.update({
        "comparison_state": "compared",
        "baseline_run_id": previous["id"],
        "new_since_baseline": len(added),
        "unobserved_since_baseline": len(missing),
        "changed_since_baseline": len(changed),
        "new_ids_sample": added[:100],
        "unobserved_ids_sample": missing[:100],
        "changed_ids_sample": changed[:100],
        "limitation": (
            "ArcGIS count and paginated reads are not an atomic snapshot. "
            "These are observed membership differences, not proof of "
            "deletion; source-side edits during pagination may affect results.")
    })
    return base


def _run_summary(conn, run_id, total):
    row = conn.execute(
        "SELECT * FROM backfill_runs WHERE id=?", (run_id,)).fetchone()
    ingested = conn.execute(
        "SELECT COUNT(*) FROM inventory_records WHERE source_key=?",
        (row["source_key"],)).fetchone()[0]
    membership = conn.execute(
        "SELECT COUNT(*) FROM backfill_run_records "
        "WHERE run_id=? AND source_key=?",
        (run_id, row["source_key"])).fetchone()[0]
    complete = _snapshot_is_count_complete(conn, row)
    return {**dict(row), "source_total_now": total,
            "ingested_total": ingested,
            "run_membership_records": membership,
            "reconciled": bool(complete and ingested == total),
            "snapshot_reconciliation": snapshot_reconciliation(
                conn, row["source_key"], run_id)}


def coverage_report(conn) -> list[dict]:
    """Per-source coverage: source total vs ingested, spans, geometry."""
    out = []
    for src in conn.execute(
            "SELECT * FROM inventory_sources ORDER BY district, source_key"):
        agg = conn.execute(
            "SELECT COUNT(*) n, COUNT(DISTINCT permit_no) permits, "
            "SUM(CASE WHEN geometry_json IS NOT NULL THEN 1 ELSE 0 END) "
            "with_geom, COALESCE(SUM(vertex_count),0) vertices, "
            "MIN(issue_date) min_issue, MAX(issue_date) max_issue, "
            "MIN(received_date) min_recv, MAX(received_date) max_recv "
            "FROM inventory_records WHERE source_key=?",
            (src["source_key"],)).fetchone()
        last_run = conn.execute(
            "SELECT status, error, next_offset, finished_at FROM "
            "backfill_runs WHERE source_key=? ORDER BY id DESC LIMIT 1",
            (src["source_key"],)).fetchone()
        out.append({**dict(src), **dict(agg),
                    "last_run": dict(last_run) if last_run else None})
    return out


# ------------------------------------------------------- document index
# Full document-index history: one queue row per (district, permit,
# sequence) discovered in the GIS inventory. Batches are resumable and
# polite; a sequence failure is recorded on its queue row, never
# silent, and does not abort the batch. Metadata-index only: document
# files are never downloaded where robots disallows it (SJRWMD /apps).

DOC_QUEUE_SCHEMA = """
CREATE TABLE IF NOT EXISTS doc_index_queue (
    district TEXT NOT NULL,
    permit_no TEXT NOT NULL,
    sequence TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    docs_seen INTEGER,
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    queued_at TEXT NOT NULL,
    completed_at TEXT,
    PRIMARY KEY (district, permit_no, sequence)
);
"""


def ensure_doc_queue(conn) -> None:
    conn.executescript(DOC_QUEUE_SCHEMA)
    conn.commit()


def seed_doc_queue(conn, district: str) -> int:
    """Queue every distinct permit/sequence in the inventory."""
    ensure_doc_queue(conn)
    cur = conn.execute(
        "INSERT OR IGNORE INTO doc_index_queue (district, permit_no, "
        "sequence, queued_at) SELECT DISTINCT district, permit_no, "
        "sequence, ? FROM inventory_records WHERE district=? AND "
        "permit_no IS NOT NULL AND sequence IS NOT NULL",
        (now_iso(), district))
    conn.commit()
    return cur.rowcount


def doc_queue_status(conn) -> list[dict]:
    ensure_doc_queue(conn)
    rows = conn.execute(
        "SELECT district, status, COUNT(*) n, "
        "COALESCE(SUM(docs_seen),0) docs FROM doc_index_queue "
        "GROUP BY district, status ORDER BY district, status").fetchall()
    return [dict(r) for r in rows]


def run_doc_index_batch(conn, district: str, fetch_index,
                        batch_size: int = 100) -> dict:
    """Process up to batch_size pending sequences.

    ``fetch_index(permit_no, sequence)`` returns (source_url, rows)
    where rows are dicts with doc_id/title/doc_date/attributes.
    """
    ensure_doc_queue(conn)
    pending = conn.execute(
        "SELECT permit_no, sequence FROM doc_index_queue WHERE "
        "district=? AND status='pending' ORDER BY permit_no, sequence "
        "LIMIT ?", (district, batch_size)).fetchall()
    done = failed = docs = 0
    for item in pending:
        permit_no, sequence = item["permit_no"], item["sequence"]
        try:
            source_url, rows = fetch_index(permit_no, sequence)
            retrieved = now_iso()
            for row in rows:
                conn.execute(
                    "INSERT INTO document_index (district, permit_no, "
                    "sequence, doc_id, title, doc_date, attributes_json,"
                    " source_url, first_seen, last_seen) VALUES "
                    "(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(district, "
                    "permit_no, sequence, doc_id) DO UPDATE SET "
                    "title=excluded.title, doc_date=excluded.doc_date, "
                    "attributes_json=excluded.attributes_json, "
                    "last_seen=excluded.last_seen",
                    (district, permit_no, sequence, str(row["doc_id"]),
                     row.get("title"), row.get("doc_date"),
                     json.dumps(row.get("attributes") or {}, default=str),
                     source_url, retrieved, retrieved))
            conn.execute(
                "UPDATE doc_index_queue SET status='done', docs_seen=?, "
                "attempts=attempts+1, last_error=NULL, completed_at=? "
                "WHERE district=? AND permit_no=? AND sequence=?",
                (len(rows), retrieved, district, permit_no, sequence))
            docs += len(rows)
            done += 1
        except Exception as exc:  # recorded per sequence, batch continues
            conn.execute(
                "UPDATE doc_index_queue SET status='failed', "
                "attempts=attempts+1, last_error=? WHERE district=? "
                "AND permit_no=? AND sequence=?",
                (f"{type(exc).__name__}: {exc}", district, permit_no,
                 sequence))
            failed += 1
        conn.commit()
    return {"district": district, "processed": len(pending),
            "done": done, "failed": failed, "docs_indexed": docs}


# ------------------------------------------------- verified source registry
# Added only after live verification (layer metadata + source-reported
# count, robots-first). Receipts: docs/FULL_HISTORY.md.
_ERP_FIELD_MAP = {
    "record_id": ["OBJECTID"],
    "permit_no": ["OFFCL_PRMT_ID"],
    "sequence": ["SEQ_NO"],
    "title": ["PRMT_PROJ_NM", "SITE_NM"],
    "applicant": ["APPLICANT"],
    "status": ["PRMT_STTS"],
    "county": ["COUNTY"],
    "received_date": ["RECV_DT"],
    "issue_date": ["PRMT_DECISION_DT"],
    "expiry_date": ["PRMT_EXPIR_DT"],
    "order_field": "OBJECTID",
}

register_source(
    "srwmd-erp-boundaries", "SRWMD",
    "https://permitting.sjrwmd.com/arcgis02/rest/services/"
    "SVC/prmtsr/MapServer/3",
    "SRWMD ERP Boundaries (full inventory incl. historical statuses)",
    _ERP_FIELD_MAP,
    notes="13,371 features verified 2026-12-14; features != distinct "
          "permits (multi-polygon); RECV_DT has bogus legacy 2099 "
          "values; current-state snapshot, not change history")
register_source(
    "srwmd-cup-boundaries", "SRWMD",
    "https://permitting.sjrwmd.com/arcgis02/rest/services/"
    "SVC/prmtsr/MapServer/4",
    "SRWMD CUP Boundaries (full inventory)",
    _ERP_FIELD_MAP,
    notes="2,567 features verified 2026-12-14 (count only; fields "
          "expected to mirror ERP, verified on ingest)")
register_source(
    "nwfwmd-erp-boundaries", "NWFWMD",
    "https://permitting.sjrwmd.com/arcgis02/rest/services/"
    "SVC/prmtnw/MapServer/3",
    "NWFWMD ERP Boundaries (full inventory incl. historical statuses)",
    _ERP_FIELD_MAP,
    notes="14,739 features verified 2026-12-14; legacy rows with null "
          "dates; features != distinct permits")
register_source(
    "nwfwmd-cup-boundaries", "NWFWMD",
    "https://permitting.sjrwmd.com/arcgis02/rest/services/"
    "SVC/prmtnw/MapServer/4",
    "NWFWMD CUP Boundaries (full inventory)",
    _ERP_FIELD_MAP,
    notes="1,764 features verified 2026-12-14; RECV_DT "
          "1984-05-23..2026-12-11")

register_source(
    "sjrwmd-erp-boundaries", "SJRWMD",
    "https://permitting.sjrwmd.com/arcgis02/rest/services/"
    "SVC/prmtsjr/MapServer/6",
    "SJRWMD ERP Boundaries (full inventory incl. historical statuses)",
    _ERP_FIELD_MAP,
    notes="97,811 features verified 2026-12-14; RECV_DT "
          "1975-08-29..2026-12-14; EPermit_ERP Pending/Currently "
          "Permitted are filtered views of this universe")
register_source(
    "sjrwmd-cup-boundaries", "SJRWMD",
    "https://permitting.sjrwmd.com/arcgis02/rest/services/"
    "SVC/prmtsjr/MapServer/8",
    "SJRWMD CUP Boundaries (full inventory)",
    _ERP_FIELD_MAP,
    notes="24,606 features verified 2026-12-14; RECV_DT "
          "1974-02-05..2026-12-14")

_SFWMD_ERP_FIELD_MAP = {
    "record_id": ["OBJECTID"],
    "permit_no": ["PERMIT_NO"],
    "sequence": ["APP_NO"],
    "title": ["PROJECT_NAME"],
    "applicant": ["ApplicantName", "FullNameOrCompany"],
    "status": ["PermitStatus", "AppStatus"],
    "county": ["City"],
    "received_date": ["AppReceivedDate"],
    "issue_date": ["IssueDate"],
    "expiry_date": ["PermitExpirationDate"],
    "order_field": "OBJECTID",
}
register_source(
    "sfwmd-erp-applications-all", "SFWMD",
    "https://geoweb.sfwmd.gov/agsext1/rest/services/"
    "Regulation_ApplicationPermits/"
    "EnvironmentalResourceApplications_RegPermitting/MapServer/16",
    "SFWMD All Environmental Resource Applications (full inventory)",
    _SFWMD_ERP_FIELD_MAP,
    notes="layer metadata verified 2026-12-14; count verified on "
          "ingest; documents/RAI login-walled, metadata only")

_SFWMD_WU_FIELD_MAP = {
    "record_id": ["OBJECTID"],
    "permit_no": ["PERMIT_NO"],
    "sequence": ["APP_NO"],
    "title": ["PROJECT_NAME"],
    "applicant": ["COMPANY", "NAME"],
    "status": ["PERMIT_STATUS", "APP_STATUS"],
    "county": ["COUNTY"],
    "received_date": ["APP_RCVD_DATE"],
    "issue_date": ["FINAL_ACTION_DATE"],
    "expiry_date": ["EXPIRATION_DATE"],
    "order_field": "OBJECTID",
}
for _key, _layer, _label, _count in [
        ("sfwmd-wu-primary", 3, "Water Use - Primary", "54,012"),
        ("sfwmd-wu-dewatering", 4, "Water Use - Dewatering", "14,032"),
        ("sfwmd-wu-public-supply", 5,
         "Water Use - Public Water Supply", "5,525"),
        ("sfwmd-wu-diversion", 6,
         "Water Use - Diversion and Impoundment", "317")]:
    register_source(
        _key, "SFWMD",
        "https://geoweb.sfwmd.gov/agsext1/rest/services/"
        f"Regulation_ApplicationPermits/Consumptive_Use_Permit/"
        f"MapServer/{_layer}",
        f"SFWMD Applications ({_label}) full inventory",
        _SFWMD_WU_FIELD_MAP,
        notes=f"{_count} features verified 2026-12-14")

_SWFWMD_FIELD_MAP = {
    "record_id": ["OBJECTID"],
    "permit_no": ["ERP_PERMIT_NBR"],
    "sequence": ["ERP_APPLICATION_ID"],
    "title": ["PROJECT_NAME"],
    "applicant": ["PERMITTEE_NAME"],
    "status": ["ERP_STATUS_DESC"],
    "county": [],
    "received_date": [],
    "issue_date": [],
    "expiry_date": [],
    "order_field": "OBJECTID",
}
register_source(
    "swfwmd-erp-regulatory-hu", "SWFWMD",
    "https://www25.swfwmd.state.fl.us/arcgis12/rest/services/"
    "OpenData/Regulatory_HU/FeatureServer/0",
    "SWFWMD ERP Project Activity Areas (Regulatory_HU layer 0)",
    _SWFWMD_FIELD_MAP,
    notes="QUEUED: service window 06:00-22:00 ET; count/fields "
          "unverified until in-hours run reconciles app 900116 "
          "(permit 48707.000)",
    window_et=(6, 22))
register_source(
    "swfwmd-wup-boundaries", "SWFWMD",
    "https://www25.swfwmd.state.fl.us/arcgis12/rest/services/"
    "OpenData/Regulatory_HU/FeatureServer/1",
    "SWFWMD Water Use Permit Boundaries (Regulatory_HU layer 1)",
    _SWFWMD_FIELD_MAP,
    notes="QUEUED: service window 06:00-22:00 ET; fields unverified "
          "until in-hours run",
    window_et=(6, 22))


DOC_INDEX_NAMESPACES = {
    "SJRWMD": "/restapi",
    "SRWMD": "/restapi-sr",
    "NWFWMD": "/restapi-nw",
    # SFWMD documents login-walled; SWFWMD no verified doc surface.
}


def make_doc_index_fetcher(district: str, fetcher=None):
    """fetch_index(permit_no, sequence) for run_doc_index_batch.

    Metadata-index only via the district's verified prmtDocs
    namespace; document files are never downloaded.
    """
    namespace = DOC_INDEX_NAMESPACES.get(district)
    if namespace is None:
        raise HistoryError(
            f"{district}: no verified public document-index surface "
            "(SFWMD login-walled; SWFWMD unverified) -- not circumvented")
    fetcher = fetcher or PoliteFetcher()

    def fetch_index(permit_no, sequence):
        url = ("https://permitting.sjrwmd.com" + namespace +
               f"/api/custom/search/prmtDocs/0/{permit_no}/{sequence}/0/0")
        status, body = fetcher.fetch(url)
        if status != 200:
            raise HistoryError(f"GET {url} -> HTTP {status}")
        rows = json.loads(body.decode("utf-8", "replace"))
        if not isinstance(rows, list):
            raise HistoryError(f"prmtDocs {permit_no}-{sequence}: "
                               "response is not a JSON list")
        out = []
        for row in rows:
            if not isinstance(row, dict) or not row.get("regDocId"):
                continue
            out.append({
                "doc_id": str(row["regDocId"]),
                "title": (row.get("webCmmnts") or row.get("letterCmmnts")
                          or row.get("docDsc") or row.get("docName")
                          or row.get("docType")),
                "doc_date": _iso_date(row.get("docDt")),
                "attributes": row,
            })
        return url, out

    return fetch_index
