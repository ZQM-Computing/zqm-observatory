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
    source_url TEXT NOT NULL,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    UNIQUE(district, source_key, source_record_id)
);
CREATE TABLE IF NOT EXISTS inventory_record_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inventory_record_id INTEGER NOT NULL REFERENCES inventory_records(id) ON DELETE RESTRICT,
    version_no INTEGER NOT NULL,
    captured_at TEXT NOT NULL,
    capture_run_id INTEGER REFERENCES backfill_runs(id) ON DELETE RESTRICT,
    attr_hash TEXT NOT NULL,
    snapshot_json TEXT NOT NULL,
    UNIQUE(inventory_record_id, version_no)
);
CREATE INDEX IF NOT EXISTS idx_inventory_versions_record
    ON inventory_record_versions(inventory_record_id, version_no);
CREATE TRIGGER IF NOT EXISTS inventory_record_versions_no_update
BEFORE UPDATE ON inventory_record_versions
BEGIN
    SELECT RAISE(ABORT, 'inventory record versions are immutable');
END;
CREATE TRIGGER IF NOT EXISTS inventory_record_versions_no_delete
BEFORE DELETE ON inventory_record_versions
BEGIN
    SELECT RAISE(ABORT, 'inventory record versions are immutable');
END;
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


SCAN_RECONCILIATION_SCHEMA = """
CREATE TABLE IF NOT EXISTS backfill_run_records (
    run_id INTEGER NOT NULL REFERENCES backfill_runs(id) ON DELETE CASCADE,
    source_record_id TEXT NOT NULL,
    PRIMARY KEY(run_id, source_record_id)
);
CREATE TABLE IF NOT EXISTS inventory_record_missing_observations (
    source_key TEXT NOT NULL,
    source_record_id TEXT NOT NULL,
    miss_count INTEGER NOT NULL DEFAULT 0,
    last_complete_run_id INTEGER NOT NULL,
    scope_hash TEXT NOT NULL DEFAULT '',
    first_missing_at TEXT NOT NULL,
    last_missing_at TEXT NOT NULL,
    PRIMARY KEY(source_key, source_record_id)
);
CREATE TABLE IF NOT EXISTS inventory_record_lifecycle_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL,
    district TEXT NOT NULL,
    source_record_id TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK(event_type IN ('tombstoned','restored')),
    observed_at TEXT NOT NULL,
    confirming_run_id INTEGER NOT NULL REFERENCES backfill_runs(id),
    reason TEXT NOT NULL,
    UNIQUE(source_key, source_record_id, event_type, confirming_run_id)
);
CREATE INDEX IF NOT EXISTS idx_lifecycle_record
    ON inventory_record_lifecycle_events(source_key, source_record_id, id);
CREATE TRIGGER IF NOT EXISTS inventory_record_lifecycle_no_update
BEFORE UPDATE ON inventory_record_lifecycle_events
BEGIN
    SELECT RAISE(ABORT, 'inventory lifecycle events are immutable');
END;
CREATE TRIGGER IF NOT EXISTS inventory_record_lifecycle_no_delete
BEFORE DELETE ON inventory_record_lifecycle_events
BEGIN
    SELECT RAISE(ABORT, 'inventory lifecycle events are immutable');
END;
"""


def ensure_version_lineage_schema(conn) -> None:
    """Add nullable capture-run lineage to existing version tables.

    Baseline versions created before scan lineage remain explicitly
    unlinked (NULL); new versions created by a backfill reference the
    exact run that observed them.
    """
    columns = {row[1] for row in conn.execute(
        "PRAGMA table_info(inventory_record_versions)")}
    if "capture_run_id" not in columns:
        conn.execute(
            "ALTER TABLE inventory_record_versions ADD COLUMN "
            "capture_run_id INTEGER REFERENCES backfill_runs(id) ON DELETE RESTRICT")


def ensure_scan_reconciliation_schema(conn) -> None:
    conn.executescript(SCAN_RECONCILIATION_SCHEMA)
    run_columns = {row[1] for row in conn.execute(
        "PRAGMA table_info(backfill_runs)")}
    if "scope_hash" not in run_columns:
        conn.execute("ALTER TABLE backfill_runs ADD COLUMN scope_hash TEXT")
    missing_columns = {row[1] for row in conn.execute(
        "PRAGMA table_info(inventory_record_missing_observations)")}
    if "scope_hash" not in missing_columns:
        conn.execute(
            "ALTER TABLE inventory_record_missing_observations "
            "ADD COLUMN scope_hash TEXT NOT NULL DEFAULT ''")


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
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    ensure_version_lineage_schema(conn)
    ensure_scan_reconciliation_schema(conn)
    _backfill_initial_versions(conn)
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


def _version_snapshot(values: dict) -> str:
    """Serialize a complete source-record state for immutable history."""
    return json.dumps(values, sort_keys=True, separators=(",", ":"), default=str)


def _append_record_version(conn, record_id: int, values: dict,
                           captured_at: str,
                           capture_run_id: int | None = None) -> int:
    row = conn.execute(
        "SELECT COALESCE(MAX(version_no), 0) + 1 AS next_version "
        "FROM inventory_record_versions WHERE inventory_record_id=?",
        (record_id,)).fetchone()
    version_no = int(row["next_version"])
    conn.execute(
        "INSERT INTO inventory_record_versions "
        "(inventory_record_id, version_no, captured_at, capture_run_id, "
        "attr_hash, snapshot_json) VALUES (?,?,?,?,?,?)",
        (record_id, version_no, captured_at, capture_run_id,
         values["attr_hash"], _version_snapshot(values)))
    return version_no


def _backfill_initial_versions(conn) -> int:
    """Seed version 1 from pre-existing current rows after migration.

    Historical states before this migration cannot be reconstructed;
    the first version is explicitly anchored to the row's first_seen.
    """
    rows = conn.execute(
        "SELECT * FROM inventory_records r WHERE NOT EXISTS "
        "(SELECT 1 FROM inventory_record_versions v "
        "WHERE v.inventory_record_id=r.id)").fetchall()
    for row in rows:
        try:
            attributes = json.loads(row["attributes_json"] or "{}")
        except (TypeError, json.JSONDecodeError):
            attributes = {"_unparsed_source_attributes": row["attributes_json"]}
        try:
            geometry = (json.loads(row["geometry_json"])
                        if row["geometry_json"] else None)
        except (TypeError, json.JSONDecodeError):
            geometry = {"_unparsed_source_geometry": row["geometry_json"]}
        # Older databases hashed attributes only. Recompute the combined
        # source-state hash during baseline migration to avoid a false
        # "changed" version on the first post-migration inventory scan.
        state_hash = hashlib.sha256(json.dumps(
            {"attributes": attributes, "geometry": geometry},
            sort_keys=True, separators=(",", ":"), default=str
        ).encode()).hexdigest()
        values = {key: row[key] for key in (
            "district", "source_key", "source_record_id", "permit_no",
            "sequence", "title", "applicant", "status", "county",
            "issue_date", "expiry_date", "received_date", "attributes_json",
            "geometry_json", "vertex_count", "bbox_json", "source_url")}
        values["attr_hash"] = state_hash
        conn.execute("UPDATE inventory_records SET attr_hash=? WHERE id=?",
                     (state_hash, row["id"]))
        _append_record_version(conn, row["id"], values, row["first_seen"])
    return len(rows)


def record_versions(conn, district: str, source_key: str,
                    source_record_id: str) -> list[dict]:
    """Return immutable source-record snapshots in version order."""
    row = conn.execute(
        "SELECT id FROM inventory_records WHERE district=? AND source_key=? "
        "AND source_record_id=?",
        (district, source_key, str(source_record_id))).fetchone()
    if row is None:
        return []
    return [dict(item) for item in conn.execute(
        "SELECT version_no, captured_at, capture_run_id, attr_hash, snapshot_json "
        "FROM inventory_record_versions WHERE inventory_record_id=? "
        "ORDER BY version_no",
        (row["id"],))]


def upsert_record(conn, source: dict, feature: dict, retrieved_at: str,
                  capture_run_id: int | None = None):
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
    # Legacy column name retained for compatibility; this is a full
    # source-state fingerprint so geometry-only edits are versioned too.
    attr_hash = hashlib.sha256(json.dumps(
        {"attributes": attrs, "geometry": geometry},
        sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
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
        "attributes_json": json.dumps(attrs, default=str),
        "geometry_json": (json.dumps(geometry) if geometry else None),
        "vertex_count": count_vertices(geometry),
        "bbox_json": (json.dumps(geometry_bbox(geometry))
                      if geometry else None),
        "attr_hash": attr_hash,
        "source_url": source["layer_url"],
    }
    existing = conn.execute(
        "SELECT id, attr_hash FROM inventory_records WHERE district=? "
        "AND source_key=? AND source_record_id=?",
        (values["district"], values["source_key"],
         values["source_record_id"])).fetchone()
    if existing is None:
        cur = conn.execute(
            "INSERT INTO inventory_records (district, source_key, "
            "source_record_id, permit_no, sequence, title, applicant, "
            "status, county, issue_date, expiry_date, received_date, "
            "attributes_json, geometry_json, vertex_count, bbox_json, "
            "attr_hash, source_url, first_seen, last_seen) VALUES "
            "(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (values["district"], values["source_key"],
             values["source_record_id"], values["permit_no"],
             values["sequence"], values["title"], values["applicant"],
             values["status"], values["county"], values["issue_date"],
             values["expiry_date"], values["received_date"],
             values["attributes_json"], values["geometry_json"],
             values["vertex_count"], values["bbox_json"],
             values["attr_hash"], values["source_url"],
             retrieved_at, retrieved_at))
        _append_record_version(conn, cur.lastrowid, values, retrieved_at, capture_run_id)
        return "new"
    changed = existing["attr_hash"] != attr_hash
    if changed:
        _append_record_version(conn, existing["id"], values, retrieved_at, capture_run_id)
    conn.execute(
        "UPDATE inventory_records SET permit_no=?, sequence=?, title=?, "
        "applicant=?, status=?, county=?, issue_date=?, expiry_date=?, "
        "received_date=?, attributes_json=?, geometry_json=?, "
        "vertex_count=?, bbox_json=?, attr_hash=?, last_seen=? "
        "WHERE id=?",
        (values["permit_no"], values["sequence"], values["title"],
         values["applicant"], values["status"], values["county"],
         values["issue_date"], values["expiry_date"],
         values["received_date"], values["attributes_json"],
         values["geometry_json"], values["vertex_count"],
         values["bbox_json"], values["attr_hash"], retrieved_at,
         existing["id"]))
    return "changed" if changed else "seen"


def _s(value):
    return None if value is None else str(value)


def backfill_source(conn, source: dict, client: ArcGISInventoryClient,
                    page_size: int = 1000, resume: bool = True,
                    max_pages: int | None = None,
                    sleep=time.sleep) -> dict:
    """Backfill one source; only verified full scans become complete.

    A complete scan must consume the exact initial count, contain exactly
    that many unique source IDs, and match a second count query at the end.
    Any short/empty page before the expected end is incomplete, never a
    deletion signal. Run membership is persisted for resumability.
    """
    if page_size <= 0:
        raise ValueError("page_size must be positive")
    ensure_scan_reconciliation_schema(conn)
    conn.execute(
        "INSERT INTO inventory_sources (source_key, district, kind, "
        "layer_url, description, notes) VALUES (?,?,?,?,?,?) "
        "ON CONFLICT(source_key) DO UPDATE SET layer_url=excluded.layer_url,"
        " description=excluded.description, notes=excluded.notes",
        (source["source_key"], source["district"], source["kind"],
         source["layer_url"], source["description"], source["notes"]))
    conn.commit()

    order_field = source["field_map"].get("order_field", "OBJECTID")
    scope_descriptor = {
        "source_key": source["source_key"],
        "district": source["district"],
        "layer_url": source["layer_url"],
        "where": "1=1",
        "record_id_fields": source["field_map"].get("record_id") or [],
        "order_field": order_field,
    }
    scope_hash = hashlib.sha256(json.dumps(
        scope_descriptor, sort_keys=True, separators=(",", ":")
    ).encode()).hexdigest()

    run = None
    if resume:
        run = conn.execute(
            "SELECT * FROM backfill_runs WHERE source_key=? AND "
            "status IN ('running','failed','partial') "
            "ORDER BY id DESC LIMIT 1",
            (source["source_key"],)).fetchone()
    total = client.count(source["layer_url"])
    if total < 0:
        raise HistoryError(f"invalid negative source count: {total}")
    checked = now_iso()
    conn.execute(
        "UPDATE inventory_sources SET source_total=?, "
        "total_checked_at=? WHERE source_key=?",
        (total, checked, source["source_key"]))
    if run is not None and (
            run["source_total"] != total or run["scope_hash"] != scope_hash):
        reason = (
            "source count changed since checkpoint; restart required"
            if run["source_total"] != total else
            "source scope changed since checkpoint; restart required")
        conn.execute(
            "UPDATE backfill_runs SET status='incomplete', finished_at=?, "
            "error=? WHERE id=?",
            (checked, reason, run["id"]))
        conn.commit()
        run = None
    if run is None:
        cur = conn.execute(
            "INSERT INTO backfill_runs (source_key, district, started_at,"
            " status, source_total, scope_hash) "
            "VALUES (?,?,?,'running',?,?)",
            (source["source_key"], source["district"], checked, total,
             scope_hash))
        run_id, offset = cur.lastrowid, 0
        seen = new = changed = pages = 0
    else:
        run_id, offset = run["id"], run["next_offset"]
        seen, new = run["records_seen"], run["records_new"]
        changed, pages = run["records_changed"], run["pages"]
        conn.execute(
            "UPDATE backfill_runs SET status='running', error=NULL, "
            "finished_at=NULL WHERE id=?", (run_id,))
    conn.commit()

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
            if not isinstance(features, list):
                raise HistoryError(
                    f"page at offset {offset} has no valid features list")
            expected = min(page_size, total - offset)
            if len(features) != expected:
                raise HistoryError(
                    f"incomplete page at offset {offset}: expected "
                    f"{expected} features, received {len(features)}")
            retrieved = now_iso()
            for feature in features:
                if not isinstance(feature, dict):
                    raise HistoryError(
                        f"{source['source_key']}: page feature must be a JSON object")
                attrs = feature.get("properties")
                if attrs is None:
                    attrs = {}
                if not isinstance(attrs, dict):
                    raise HistoryError(
                        f"{source['source_key']}: feature properties must be a JSON object")
                source_record_id = _pick(
                    attrs, source["field_map"].get("record_id"))
                if source_record_id is None:
                    source_record_id = feature.get("id")
                if source_record_id is None:
                    raise HistoryError(
                        f"{source['source_key']}: page feature has no source ID")
                source_record_id = str(source_record_id)
                cur_observation = conn.execute(
                    "INSERT OR IGNORE INTO backfill_run_records "
                    "(run_id, source_record_id) VALUES (?,?)",
                    (run_id, source_record_id))
                if cur_observation.rowcount != 1:
                    raise HistoryError(
                        f"duplicate source record ID {source_record_id!r} "
                        f"within scan {run_id}")
                result = upsert_record(conn, source, feature, retrieved, run_id)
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

        observed_count = conn.execute(
            "SELECT COUNT(*) FROM backfill_run_records WHERE run_id=?",
            (run_id,)).fetchone()[0]
        ending_total = client.count(source["layer_url"])
        if not (offset == total and seen == total and
                observed_count == total and ending_total == total):
            reason = (
                "scan coverage not proven: "
                f"initial_count={total}, ending_count={ending_total}, "
                f"offset={offset}, records_seen={seen}, "
                f"unique_source_ids={observed_count}")
            conn.execute(
                "UPDATE backfill_runs SET status='incomplete', error=?, "
                "finished_at=?, next_offset=?, pages=?, records_seen=?, "
                "records_new=?, records_changed=? WHERE id=?",
                (reason, now_iso(), offset, pages, seen, new, changed, run_id))
            conn.commit()
            return _run_summary(conn, run_id, ending_total)
    except Exception as exc:  # recorded, never silent
        conn.rollback()  # discard the incomplete page; keep prior checkpoints
        # The Python counters may include records from the page just rolled
        # back. Restore the last committed checkpoint before persisting the
        # failed run, so a retry does not double-count discarded writes.
        checkpoint = conn.execute(
            "SELECT records_seen, records_new, records_changed, pages, "
            "next_offset FROM backfill_runs WHERE id=?",
            (run_id,)).fetchone()
        if checkpoint is not None:
            seen = int(checkpoint["records_seen"])
            new = int(checkpoint["records_new"])
            changed = int(checkpoint["records_changed"])
            pages = int(checkpoint["pages"])
            offset = int(checkpoint["next_offset"])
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
    reconciliation = reconcile_missing_records(
        conn, source["source_key"], run_id)
    summary = _run_summary(conn, run_id, total)
    summary["reconciliation"] = reconciliation
    return summary


def reconcile_missing_records(conn, source_key: str, run_id: int,
                               min_consecutive_misses: int = 2) -> dict:
    """Record soft tombstones only after repeated absence in complete scans.

    A scan must be marked complete and have exact count/offset/unique-ID
    coverage. Presence in any complete scan resets a pending absence.
    Lifecycle events are append-only; restoration never deletes a tombstone.
    """
    if min_consecutive_misses < 2:
        raise ValueError("min_consecutive_misses must be at least 2")
    ensure_scan_reconciliation_schema(conn)
    run = conn.execute(
        "SELECT * FROM backfill_runs WHERE id=? AND source_key=?",
        (run_id, source_key)).fetchone()
    if run is None or run["status"] != "complete":
        raise HistoryError("reconciliation requires a completed source scan")
    latest_run = conn.execute(
        "SELECT id FROM backfill_runs WHERE source_key=? "
        "ORDER BY id DESC LIMIT 1", (source_key,)).fetchone()
    if latest_run is None or latest_run["id"] != run_id:
        raise HistoryError("only the most recent source scan may be reconciled")
    observed_count = conn.execute(
        "SELECT COUNT(*) FROM backfill_run_records WHERE run_id=?",
        (run_id,)).fetchone()[0]
    if (not run["scope_hash"] or run["source_total"] is None
            or run["next_offset"] != run["source_total"]
            or run["records_seen"] != run["source_total"]
            or observed_count != run["source_total"]):
        raise HistoryError("scan does not satisfy exact full-coverage checks")

    now = now_iso()
    present_rows = conn.execute(
        "SELECT source_record_id FROM backfill_run_records WHERE run_id=?",
        (run_id,)).fetchall()
    present = {row["source_record_id"] for row in present_rows}
    for record_id in present:
        conn.execute(
            "DELETE FROM inventory_record_missing_observations "
            "WHERE source_key=? AND source_record_id=?",
            (source_key, record_id))
        latest = conn.execute(
            "SELECT event_type FROM inventory_record_lifecycle_events "
            "WHERE source_key=? AND source_record_id=? ORDER BY id DESC LIMIT 1",
            (source_key, record_id)).fetchone()
        if latest and latest["event_type"] == "tombstoned":
            district_row = conn.execute(
                "SELECT district FROM inventory_records WHERE source_key=? "
                "AND source_record_id=? LIMIT 1", (source_key, record_id)
            ).fetchone()
            conn.execute(
                "INSERT OR IGNORE INTO inventory_record_lifecycle_events "
                "(source_key,district,source_record_id,event_type,observed_at,"
                "confirming_run_id,reason) VALUES (?,?,?,'restored',?,?,?)",
                (source_key, district_row["district"], record_id, now, run_id,
                 "record reappeared in a verified complete source scan"))

    candidates = conn.execute(
        "SELECT r.source_record_id, r.district FROM inventory_records r "
        "WHERE r.source_key=? AND NOT EXISTS (SELECT 1 FROM "
        "backfill_run_records o WHERE o.run_id=? AND "
        "o.source_record_id=r.source_record_id)",
        (source_key, run_id)).fetchall()
    tombstoned = 0
    for candidate in candidates:
        record_id = candidate["source_record_id"]
        prior = conn.execute(
            "SELECT * FROM inventory_record_missing_observations "
            "WHERE source_key=? AND source_record_id=?",
            (source_key, record_id)).fetchone()
        if prior and prior["last_complete_run_id"] == run_id:
            misses = prior["miss_count"]
        elif prior and prior["scope_hash"] == run["scope_hash"]:
            misses = prior["miss_count"] + 1
            conn.execute(
                "UPDATE inventory_record_missing_observations SET miss_count=?, "
                "last_complete_run_id=?, last_missing_at=? WHERE source_key=? "
                "AND source_record_id=?",
                (misses, run_id, now, source_key, record_id))
        elif prior:
            # A changed layer/query/identity scope starts a new absence streak.
            misses = 1
            conn.execute(
                "UPDATE inventory_record_missing_observations SET miss_count=1, "
                "last_complete_run_id=?, scope_hash=?, first_missing_at=?, "
                "last_missing_at=? WHERE source_key=? AND source_record_id=?",
                (run_id, run["scope_hash"], now, now, source_key, record_id))
        else:
            misses = 1
            conn.execute(
                "INSERT INTO inventory_record_missing_observations "
                "(source_key,source_record_id,miss_count,last_complete_run_id,"
                "scope_hash,first_missing_at,last_missing_at) "
                "VALUES (?,?,1,?,?,?,?)",
                (source_key, record_id, run_id, run["scope_hash"], now, now))
        latest = conn.execute(
            "SELECT event_type FROM inventory_record_lifecycle_events "
            "WHERE source_key=? AND source_record_id=? ORDER BY id DESC LIMIT 1",
            (source_key, record_id)).fetchone()
        if misses >= min_consecutive_misses and not (
                latest and latest["event_type"] == "tombstoned"):
            conn.execute(
                "INSERT OR IGNORE INTO inventory_record_lifecycle_events "
                "(source_key,district,source_record_id,event_type,observed_at,"
                "confirming_run_id,reason) VALUES (?,?,?,'tombstoned',?,?,?)",
                (source_key, candidate["district"], record_id, now, run_id,
                 f"absent from {misses} consecutive verified complete scans"))
            tombstoned += 1
    conn.commit()
    return {"source_key": source_key, "run_id": run_id,
            "present": len(present), "missing_candidates": len(candidates),
            "tombstoned": tombstoned,
            "minimum_consecutive_misses": min_consecutive_misses}


def record_lifecycle(conn, source_key: str, source_record_id: str) -> list[dict]:
    """Return append-only tombstone/restoration events for one source record."""
    ensure_scan_reconciliation_schema(conn)
    return [dict(row) for row in conn.execute(
        "SELECT event_type, observed_at, confirming_run_id, reason "
        "FROM inventory_record_lifecycle_events WHERE source_key=? "
        "AND source_record_id=? ORDER BY id",
        (source_key, str(source_record_id)))]


def active_inventory_records(conn, source_key: str) -> list[dict]:
    """Return current inventory rows not presently tombstoned."""
    ensure_scan_reconciliation_schema(conn)
    return [dict(row) for row in conn.execute(
        "SELECT r.* FROM inventory_records r WHERE r.source_key=? AND "
        "COALESCE((SELECT e.event_type FROM inventory_record_lifecycle_events e "
        "WHERE e.source_key=r.source_key AND "
        "e.source_record_id=r.source_record_id ORDER BY e.id DESC LIMIT 1),"
        "'active') != 'tombstoned' ORDER BY r.id", (source_key,))]

def _run_summary(conn, run_id, total):
    row = conn.execute(
        "SELECT * FROM backfill_runs WHERE id=?", (run_id,)).fetchone()
    ingested = conn.execute(
        "SELECT COUNT(*) FROM inventory_records WHERE source_key=?",
        (row["source_key"],)).fetchone()[0]
    scan_records = conn.execute(
        "SELECT COUNT(*) FROM backfill_run_records WHERE run_id=?",
        (run_id,)).fetchone()[0]
    complete_scan = (
        row["status"] == "complete"
        and row["source_total"] == total
        and row["next_offset"] == row["source_total"]
        and row["records_seen"] == row["source_total"]
        and scan_records == row["source_total"])
    return {**dict(row), "source_total_now": total,
            "ingested_total": ingested, "scan_record_count": scan_records,
            "complete_scan": complete_scan, "reconciled": complete_scan}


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
        conn.execute("SAVEPOINT doc_index_item")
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
            conn.execute("RELEASE SAVEPOINT doc_index_item")
            docs += len(rows)
            done += 1
        except Exception as exc:  # recorded per sequence, batch continues
            # A failed sequence is atomic: do not retain a partial document
            # index when a later row or queue update fails.
            conn.execute("ROLLBACK TO SAVEPOINT doc_index_item")
            conn.execute("RELEASE SAVEPOINT doc_index_item")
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
