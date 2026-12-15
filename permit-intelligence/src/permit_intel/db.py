"""Core SQLite data layer for ZQM Permit Intelligence (WS1).

Schema per CONTRACT.md. SQLite is the local engine; the design is
PostGIS-ready (geo_features.geometry_json holds GeoJSON that maps to a
PostGIS geometry column, permits.lat/lon map to a point column).

Provenance rule: every record carries its source (source_url and/or
local_path) and a retrieved_at / first_seen timestamp. Demo rows are
flagged is_demo=1 and must be labeled as demo wherever displayed.

ZQM is a portfolio pen name for Alex Zelenski, not an LLC or entity.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = "data/permit_intel.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS permits (
    id TEXT PRIMARY KEY,
    agency TEXT,
    permit_no TEXT,
    sequence TEXT,
    title TEXT,
    applicant_name TEXT,
    status TEXT,
    county TEXT,
    lat REAL,
    lon REAL,
    source_url TEXT,
    first_seen TEXT,
    last_seen TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS status_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permit_id TEXT NOT NULL REFERENCES permits(id),
    old_status TEXT,
    new_status TEXT,
    observed_at TEXT,
    source_document_id INTEGER REFERENCES documents(id),
    note TEXT
);
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permit_id TEXT NOT NULL REFERENCES permits(id),
    title TEXT,
    doc_type TEXT,
    source_url TEXT,
    source_document_id TEXT,
    local_path TEXT,
    reference_mode TEXT NOT NULL DEFAULT 'unknown',
    sha256 TEXT,
    retrieved_at TEXT,
    published_at TEXT,
    text TEXT,
    classification TEXT DEFAULT 'unknown',
    classification_confidence REAL,
    is_demo INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS change_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permit_id TEXT NOT NULL REFERENCES permits(id),
    document_id INTEGER REFERENCES documents(id),
    kind TEXT,
    detail TEXT,
    detected_at TEXT,
    old_sha256 TEXT,
    new_sha256 TEXT
);
CREATE TABLE IF NOT EXISTS rai_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permit_id TEXT NOT NULL REFERENCES permits(id),
    document_id INTEGER NOT NULL REFERENCES documents(id),
    item_no TEXT,
    text TEXT,
    discipline TEXT,
    deliverable TEXT,
    deadline TEXT,
    status TEXT DEFAULT 'open',
    confidence REAL,
    is_demo INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS reconciliations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    rai_item_id INTEGER NOT NULL REFERENCES rai_items(id),
    document_id INTEGER REFERENCES documents(id),
    verdict TEXT,
    rationale TEXT,
    confidence REAL,
    verified_by TEXT,
    verified_at TEXT
);
CREATE TABLE IF NOT EXISTS entities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    kind TEXT,
    normalized_name TEXT UNIQUE
);
CREATE TABLE IF NOT EXISTS relationships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permit_id TEXT NOT NULL REFERENCES permits(id),
    entity_id INTEGER NOT NULL REFERENCES entities(id),
    role TEXT,
    confidence REAL,
    uncertain INTEGER NOT NULL DEFAULT 0,
    evidence_document_id INTEGER REFERENCES documents(id),
    note TEXT
);
CREATE TABLE IF NOT EXISTS evidence_claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permit_id TEXT NOT NULL REFERENCES permits(id),
    claim TEXT,
    source_document_id INTEGER REFERENCES documents(id),
    retrieved_at TEXT,
    confidence REAL,
    status TEXT DEFAULT 'extracted',
    correction_note TEXT,
    verified_by TEXT,
    verified_at TEXT
);
CREATE TABLE IF NOT EXISTS monitor_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT,
    started_at TEXT,
    finished_at TEXT,
    status TEXT,
    error TEXT,
    docs_seen INTEGER NOT NULL DEFAULT 0,
    docs_new INTEGER NOT NULL DEFAULT 0,
    docs_changed INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS geo_features (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    permit_id TEXT NOT NULL REFERENCES permits(id),
    layer TEXT,
    name TEXT,
    attributes_json TEXT,
    geometry_json TEXT,
    source TEXT
);
CREATE TABLE IF NOT EXISTS opportunities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    source TEXT,
    source_url TEXT,
    posted_at TEXT,
    due_at TEXT,
    description TEXT,
    related_permit_id TEXT REFERENCES permits(id),
    score REAL,
    score_rationale TEXT,
    is_demo INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_documents_permit_title
    ON documents(permit_id, title);
CREATE INDEX IF NOT EXISTS idx_status_events_permit
    ON status_events(permit_id);
CREATE INDEX IF NOT EXISTS idx_change_events_permit
    ON change_events(permit_id);
"""

PERMIT_FIELDS = (
    "id", "agency", "permit_no", "sequence", "title", "applicant_name",
    "status", "county", "lat", "lon", "source_url", "first_seen",
    "last_seen", "is_demo",
)
DOCUMENT_FIELDS = (
    "permit_id", "title", "doc_type", "source_url", "source_document_id",
    "local_path", "reference_mode", "sha256", "retrieved_at",
    "published_at", "text", "classification",
    "classification_confidence", "is_demo",
)
CLASSIFICATIONS = {
    "rai_letter", "substantive_response", "partial_response",
    "fee_receipt", "extension_request", "administrative",
    "permit_issued", "tsr", "plans", "other", "unknown",
}
REFERENCE_MODES = ("live_direct", "local_copy", "unknown")


def document_columns(conn: sqlite3.Connection) -> set[str]:
    """Column names on ``documents``; empty if the table is unavailable."""
    try:
        rows = conn.execute("PRAGMA table_info(documents)").fetchall()
    except sqlite3.Error:
        return set()
    return {str(row[1]) for row in rows}


def now_iso() -> str:
    """Current UTC time as an ISO-8601 string (provenance timestamps)."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def fingerprint(text: str | bytes | None) -> str:
    """SHA-256 hex fingerprint of document content (str encoded UTF-8)."""
    if text is None:
        data = b""
    elif isinstance(text, str):
        data = text.encode("utf-8")
    else:
        data = text
    return hashlib.sha256(data).hexdigest()


def connect(path: str | Path | None = None) -> sqlite3.Connection:
    """Open the SQLite DB (env PERMIT_INTEL_DB overrides the default).

    row_factory is sqlite3.Row and foreign keys are enforced. Parent
    directories are created for file-backed databases.
    """
    if path is None:
        path = os.environ.get("PERMIT_INTEL_DB", DEFAULT_DB)
    path = str(path)
    if path != ":memory:":
        parent = Path(path).expanduser().parent
        if str(parent):
            parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _infer_reference_mode(fields: dict) -> str:
    """Classify a document as a live direct reference or a local copy.

    A local copy wins when either a text body or a local path is present.
    A live direct reference has a source URL or a source document id and
    neither a text body nor a local path.  Anything else is unknown and
    is never guessed as live.
    """
    if fields.get("local_path") or fields.get("text"):
        return "local_copy"
    if fields.get("source_url") or fields.get("source_document_id"):
        return "live_direct"
    return "unknown"


_LIVE_REFERENCE_FIELDS = (
    "title", "doc_type", "source_url", "source_document_id", "published_at",
)


def _live_metadata_fingerprint(fields: dict) -> str:
    """Stable fingerprint for metadata-only live references.

    Content fingerprints are the empty string when there is no text or
    local path; that would make distinct source records collide.  For a
    live reference with no content, fingerprint the canonical metadata
    instead.
    """
    payload = {key: fields.get(key) for key in _LIVE_REFERENCE_FIELDS}
    return fingerprint(json.dumps(payload, sort_keys=True, default=str))


def _migrate_documents(conn: sqlite3.Connection) -> None:
    """Add source_document_id/reference_mode and backfill reference modes."""
    def ensure(column: str, decl: str) -> None:
        cols = {r[1]: r for r in conn.execute("PRAGMA table_info(documents)")}
        if column not in cols:
            conn.execute(f"ALTER TABLE documents ADD COLUMN {column} {decl}")

    ensure("source_document_id", "TEXT")
    ensure("reference_mode",
           "TEXT NOT NULL DEFAULT 'unknown'")
    ensure("local_path", "TEXT")
    ensure("source_url", "TEXT")
    ensure("doc_type", "TEXT")
    ensure("text", "TEXT")
    ensure("sha256", "TEXT")
    ensure("retrieved_at", "TEXT")
    ensure("published_at", "TEXT")
    ensure("classification", "TEXT DEFAULT 'unknown'")
    ensure("classification_confidence", "REAL")
    ensure("is_demo", "INTEGER NOT NULL DEFAULT 0")
    conn.execute(
        "UPDATE documents SET reference_mode = CASE "
        "WHEN (local_path IS NOT NULL AND local_path != '') "
        "   OR (text IS NOT NULL AND text != '') "
        "   THEN 'local_copy' "
        "WHEN (source_url IS NOT NULL AND source_url != '') "
        "   OR (source_document_id IS NOT NULL AND source_document_id != '') "
        "   THEN 'live_direct' "
        "ELSE 'unknown' END "
        "WHERE reference_mode = 'unknown'")


def _migrate(conn: sqlite3.Connection) -> None:
    """Idempotent migrations for databases created before audit fixes.

    - rai_items.is_demo: added and backfilled from the source document.
    - rai_items.document_id NOT NULL: table rebuilt when the column is
      still nullable and no orphan rows exist (orphans, if any, are left
      untouched and visible rather than silently deleted).
    - documents.source_document_id / reference_mode: added and backfilled
      from local_path/text versus source_url/source_document_id.
    """
    _migrate_documents(conn)
    cols = {r[1]: r for r in conn.execute("PRAGMA table_info(rai_items)")}
    if not cols:
        return
    if "is_demo" not in cols:
        conn.execute(
            "ALTER TABLE rai_items ADD COLUMN "
            "is_demo INTEGER NOT NULL DEFAULT 0")
        cols = {r[1]: r for r in conn.execute("PRAGMA table_info(rai_items)")}
    conn.execute(
        "UPDATE rai_items SET is_demo = COALESCE((SELECT is_demo FROM "
        "documents WHERE documents.id = rai_items.document_id), is_demo)")
    doc_col = cols.get("document_id")
    if doc_col is not None and not doc_col[3]:  # notnull flag is 0
        orphans = conn.execute(
            "SELECT COUNT(*) FROM rai_items WHERE document_id IS NULL"
        ).fetchone()[0]
        if orphans == 0:
            col_names = [r[1] for r in
                         conn.execute("PRAGMA table_info(rai_items)")]
            defs = {
                "id": "id INTEGER PRIMARY KEY AUTOINCREMENT",
                "permit_id": "permit_id TEXT NOT NULL REFERENCES permits(id)",
                "document_id": ("document_id INTEGER NOT NULL "
                                "REFERENCES documents(id)"),
                "is_demo": "is_demo INTEGER NOT NULL DEFAULT 0",
            }
            col_defs = ", ".join(
                defs.get(c, f"{c} TEXT" if c not in
                         ("confidence",) else "confidence REAL")
                for c in col_names)
            joined = ", ".join(col_names)
            conn.execute("PRAGMA foreign_keys = OFF")
            try:
                conn.execute(
                    f"CREATE TABLE rai_items_new ({col_defs})")
                conn.execute(
                    f"INSERT INTO rai_items_new ({joined}) "
                    f"SELECT {joined} FROM rai_items")
                conn.execute("DROP TABLE rai_items")
                conn.execute(
                    "ALTER TABLE rai_items_new RENAME TO rai_items")
            finally:
                conn.execute("PRAGMA foreign_keys = ON")


def init_db(conn: sqlite3.Connection) -> None:
    """Create all tables/indexes if they do not exist (idempotent)."""
    conn.executescript(SCHEMA)
    _migrate(conn)
    conn.commit()


def provenance(conn: sqlite3.Connection, permit_id: str) -> dict:
    """Honest demo/live provenance for one permit, derived from records.

    permits.is_demo alone is not trustworthy once live monitoring touches
    a demo-seeded permit, so the label is computed from the documents
    and RAI items actually present: 'demo' (only demo records), 'live'
    (only live-monitored records), 'mixed' (both), or 'unknown' (none).
    """
    def count(sql):
        try:
            return int(conn.execute(sql, (permit_id,)).fetchone()[0])
        except sqlite3.Error:
            return 0

    docs_demo = count("SELECT COUNT(*) FROM documents "
                      "WHERE permit_id = ? AND is_demo = 1")
    docs_live = count("SELECT COUNT(*) FROM documents "
                      "WHERE permit_id = ? AND is_demo = 0")
    docs_live_direct = count("SELECT COUNT(*) FROM documents "
                             "WHERE permit_id = ? AND reference_mode = 'live_direct'")
    docs_local_copy = count("SELECT COUNT(*) FROM documents "
                            "WHERE permit_id = ? AND reference_mode = 'local_copy'")
    docs_reference_unknown = count("SELECT COUNT(*) FROM documents "
                                  "WHERE permit_id = ? "
                                  "AND reference_mode = 'unknown'")
    rai_demo = count(
        "SELECT COUNT(*) FROM rai_items r JOIN documents d "
        "ON d.id = r.document_id WHERE r.permit_id = ? AND d.is_demo = 1")
    rai_live = count(
        "SELECT COUNT(*) FROM rai_items r JOIN documents d "
        "ON d.id = r.document_id WHERE r.permit_id = ? AND d.is_demo = 0")
    if docs_demo and docs_live:
        label = "mixed"
    elif docs_demo:
        label = "demo"
    elif docs_live:
        label = "live"
    else:
        label = "unknown"
    if label == "mixed":
        text = (f"mixed demo + live-monitored data ({docs_demo} demo "
                f"document(s), {docs_live} live-monitored document(s); "
                f"{rai_demo} RAI item(s) from demo excerpts, "
                f"{rai_live} from live records)")
    elif label == "demo":
        text = (f"demo data ({docs_demo} demo document(s), "
                f"{rai_demo} RAI item(s) from demo excerpts)")
    elif label == "live":
        text = (f"live-monitored data ({docs_live} document(s), "
                f"{rai_live} RAI item(s))")
    else:
        text = "no documents recorded; provenance unknown"
    return {
        "label": label,
        "text": text,
        "document_count": docs_demo + docs_live,
        "documents_demo": docs_demo,
        "documents_live": docs_live,
        "live_direct_document_count": docs_live_direct,
        "local_copy_document_count": docs_local_copy,
        "unknown_reference_document_count": docs_reference_unknown,
        "documents_live_direct": docs_live_direct,
        "documents_local_copy": docs_local_copy,
        "documents_reference_unknown": docs_reference_unknown,
        "rai_items_demo": rai_demo,
        "rai_items_live": rai_live,
        "contains_demo": docs_demo > 0,
    }


def _permit_id(fields: dict) -> str:
    if fields.get("id"):
        return str(fields["id"])
    agency = fields.get("agency") or "UNKNOWN"
    permit_no = fields.get("permit_no")
    sequence = fields.get("sequence")
    if permit_no is None:
        raise ValueError("upsert_permit requires id or permit_no")
    pid = f"{agency}-{permit_no}"
    if sequence is not None:
        pid += f"-{sequence}"
    return pid


def upsert_permit(conn: sqlite3.Connection, **fields) -> str:
    """Insert or update a permit, returning its persistent id.

    The id is stable across re-ingestion (e.g. 'SJRWMD-15570-92'), so
    history accumulates on one row. A status_events row is recorded
    whenever the status first appears or changes, with optional
    source_document_id / note / observed_at keyword arguments.
    Unknown fields are rejected rather than silently dropped.
    """
    source_document_id = fields.pop("source_document_id", None)
    note = fields.pop("note", None)
    observed_at = fields.pop("observed_at", None) or now_iso()
    unknown = set(fields) - set(PERMIT_FIELDS)
    if unknown:
        raise ValueError(f"unknown permit fields: {sorted(unknown)}")
    pid = _permit_id(fields)
    fields["id"] = pid
    if fields.get("sequence") is not None:
        fields["sequence"] = str(fields["sequence"])
    if fields.get("permit_no") is not None:
        fields["permit_no"] = str(fields["permit_no"])
    row = conn.execute("SELECT * FROM permits WHERE id = ?", (pid,)).fetchone()
    if row is None:
        fields.setdefault("first_seen", observed_at)
        fields.setdefault("last_seen", observed_at)
        fields.setdefault("is_demo", 0)
        cols = [c for c in PERMIT_FIELDS if c in fields]
        conn.execute(
            f"INSERT INTO permits ({', '.join(cols)}) "
            f"VALUES ({', '.join('?' for _ in cols)})",
            [fields[c] for c in cols],
        )
        old_status = None
    else:
        old_status = row["status"]
        updates = {
            c: fields[c] for c in PERMIT_FIELDS
            if c in fields and c not in ("id", "first_seen")
            and fields[c] is not None
        }
        if "is_demo" in updates:
            # Demo provenance is monotonic: live monitoring of a
            # demo-seeded permit must never relabel it as purely live.
            updates["is_demo"] = max(int(row["is_demo"] or 0),
                                     int(updates["is_demo"] or 0))
        updates["last_seen"] = fields.get("last_seen") or observed_at
        assignments = ", ".join(f"{c} = ?" for c in updates)
        conn.execute(
            f"UPDATE permits SET {assignments} WHERE id = ?",
            [*updates.values(), pid],
        )
    new_status = fields.get("status")
    if new_status is not None and new_status != old_status:
        conn.execute(
            "INSERT INTO status_events (permit_id, old_status, new_status,"
            " observed_at, source_document_id, note) VALUES (?, ?, ?, ?, ?, ?)",
            (pid, old_status, new_status, observed_at,
             source_document_id, note),
        )
    conn.commit()
    return pid


def _classify(title: str, text: str) -> tuple[str, float]:
    """Best-effort classification via WS2's classify module if present."""
    try:
        from .classify import classify_document
    except Exception:
        return "unknown", 0.0
    try:
        result = classify_document(title or "", text or "")
        classification, confidence = result[0], float(result[1])
    except Exception:
        return "unknown", 0.0
    if classification not in CLASSIFICATIONS:
        return "unknown", 0.0
    return classification, confidence


def _validate_reference_fields(fields: dict) -> None:
    """Reject a mode claim that its stored evidence cannot support.

    Mode is a truth claim about how a record is referenced, not a storage
    hint.  A live reference needs a source URL or source document id; a
    local copy needs text or a local path.  ``unknown`` is allowed.
    """
    mode = fields.get("reference_mode", "unknown")
    has_source = bool(fields.get("source_url")
                      or fields.get("source_document_id"))
    has_local = bool(fields.get("local_path") or fields.get("text"))
    if mode == "live_direct" and not has_source:
        raise ValueError(
            "reference_mode 'live_direct' requires source_url or "
            "source_document_id")
    if mode == "local_copy" and not has_local:
        raise ValueError(
            "reference_mode 'local_copy' requires text or local_path")


def add_document(conn: sqlite3.Connection, **fields) -> int:
    """Add a document to a permit, returning the document id.

    The content is fingerprinted with SHA-256 (computed from text, or
    from local_path bytes when no text is given, unless sha256 is
    supplied). Re-adding the same permit+title+sha256 is a no-op that
    returns the existing id (idempotent seeding / re-monitoring). The
    same permit+title with a different fingerprint inserts a new row
    (history is preserved, never overwritten) and records a
    change_events row of kind 'revised_document'; a first-seen title
    records 'new_document'. Classification defaults to WS2's
    classify_document when available, else 'unknown' at 0.0 confidence
    -- never guessed here. Fee receipts must classify as fee_receipt
    (enforced by the classifier / explicit manifest classification),
    never as substantive responses.
    """
    unknown = set(fields) - set(DOCUMENT_FIELDS)
    if unknown:
        raise ValueError(f"unknown document fields: {sorted(unknown)}")
    if not fields.get("permit_id"):
        raise ValueError("add_document requires permit_id")
    if not fields.get("title"):
        raise ValueError("add_document requires title")
    text = fields.get("text")
    if text is None and fields.get("local_path"):
        p = Path(fields["local_path"])
        if p.is_file():
            text = p.read_text(encoding="utf-8", errors="ignore")
            fields["text"] = text
    if "reference_mode" not in fields:
        fields["reference_mode"] = _infer_reference_mode(fields)
    elif fields["reference_mode"] not in REFERENCE_MODES:
        raise ValueError(
            f"reference_mode must be one of {sorted(REFERENCE_MODES)}")
    _validate_reference_fields(fields)
    if text is None and not fields.get("local_path"):
        # Metadata-only live reference: fingerprint its canonical metadata
        # so distinct source documents cannot share the empty-content hash.
        sha = fields.get("sha256") or _live_metadata_fingerprint(fields)
    else:
        sha = fields.get("sha256") or fingerprint(text or "")
    fields["sha256"] = sha
    fields.setdefault("retrieved_at", now_iso())
    fields.setdefault("is_demo", 0)
    if not fields.get("classification"):
        classification, confidence = _classify(fields["title"], text or "")
        fields["classification"] = classification
        fields.setdefault("classification_confidence", confidence)
    elif fields["classification"] not in CLASSIFICATIONS:
        raise ValueError(
            f"classification must be one of {sorted(CLASSIFICATIONS)}")

    existing = conn.execute(
        "SELECT id FROM documents WHERE permit_id = ? AND title = ?"
        " AND sha256 = ? ORDER BY id LIMIT 1",
        (fields["permit_id"], fields["title"], sha),
    ).fetchone()
    if existing is not None:
        return int(existing["id"])

    prior = conn.execute(
        "SELECT id, sha256 FROM documents WHERE permit_id = ? AND title = ?"
        " ORDER BY id DESC LIMIT 1",
        (fields["permit_id"], fields["title"]),
    ).fetchone()

    cols = [c for c in DOCUMENT_FIELDS if c in fields]
    cur = conn.execute(
        f"INSERT INTO documents ({', '.join(cols)}) "
        f"VALUES ({', '.join('?' for _ in cols)})",
        [fields[c] for c in cols],
    )
    doc_id = int(cur.lastrowid)
    if prior is None:
        kind, old_sha = "new_document", None
        detail = f"New document observed: {fields['title']}"
    else:
        kind, old_sha = "revised_document", prior["sha256"]
        detail = (f"Document revised (fingerprint changed): "
                  f"{fields['title']}")
    conn.execute(
        "INSERT INTO change_events (permit_id, document_id, kind, detail,"
        " detected_at, old_sha256, new_sha256) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (fields["permit_id"], doc_id, kind, detail,
         fields["retrieved_at"], old_sha, sha),
    )
    conn.commit()
    return doc_id


def record_monitor_run(conn: sqlite3.Connection, **fields) -> int:
    """Record one monitoring run (ok|failed|partial) and return its id.

    Failures are first-class rows with the error text -- a failed run
    must never be indistinguishable from 'no activity'.
    """
    allowed = {"source", "started_at", "finished_at", "status", "error",
                "docs_seen", "docs_new", "docs_changed"}
    unknown = set(fields) - allowed
    if unknown:
        raise ValueError(f"unknown monitor_run fields: {sorted(unknown)}")
    if fields.get("status") not in (None, "ok", "failed", "partial"):
        raise ValueError("monitor run status must be ok|failed|partial")
    fields.setdefault("started_at", now_iso())
    fields.setdefault("finished_at", now_iso())
    fields.setdefault("status", "ok")
    for key in ("docs_seen", "docs_new", "docs_changed"):
        fields.setdefault(key, 0)
    cols = [c for c in ("source", "started_at", "finished_at", "status",
                        "error", "docs_seen", "docs_new", "docs_changed")
            if c in fields]
    cur = conn.execute(
        f"INSERT INTO monitor_runs ({', '.join(cols)}) "
        f"VALUES ({', '.join('?' for _ in cols)})",
        [fields[c] for c in cols],
    )
    conn.commit()
    return int(cur.lastrowid)


def permit_history(conn: sqlite3.Connection, permit_id: str) -> dict:
    """Full traceable history for one permit as plain dicts.

    Returns {permit, status_events, documents, change_events}; permit
    is None when the id is unknown. Documents omit the full text body
    (use a direct query when text is needed) but keep provenance,
    fingerprint, and classification.
    """
    row = conn.execute(
        "SELECT * FROM permits WHERE id = ?", (permit_id,)).fetchone()
    if row is None:
        return {"permit": None, "status_events": [], "documents": [],
                "change_events": []}
    status_events = [dict(r) for r in conn.execute(
        "SELECT * FROM status_events WHERE permit_id = ? ORDER BY id",
        (permit_id,))]
    cols = document_columns(conn)
    wanted = ["id", "permit_id", "title", "doc_type", "source_url",
              "source_document_id", "local_path", "reference_mode", "sha256",
              "retrieved_at", "published_at", "classification",
              "classification_confidence", "is_demo"]
    select_cols = [c for c in wanted if c in cols]
    if "text" in cols:
        select_cols.append("length(COALESCE(text, '')) AS text_chars")
    documents = [dict(r) for r in conn.execute(
        "SELECT " + ", ".join(select_cols) +
        " FROM documents WHERE permit_id = ? ORDER BY id",
        (permit_id,))]
    change_events = [dict(r) for r in conn.execute(
        "SELECT * FROM change_events WHERE permit_id = ? ORDER BY id",
        (permit_id,))]
    return {"permit": dict(row), "status_events": status_events,
            "documents": documents, "change_events": change_events}


def reference_health(conn: sqlite3.Connection) -> dict:
    """Check every document for a coherent live/local reference contract.

    Modes are a truth claim, not a storage hint.  A live direct reference
    must name a source URL or source document id; a local copy must name
    a local path or text body; unknown is allowed only as an explicit
    legacy state and is counted separately, not silently treated as live.
    """
    counts = {mode: 0 for mode in REFERENCE_MODES}
    total = 0
    for mode, n in conn.execute(
            "SELECT reference_mode, COUNT(*) FROM documents "
            "GROUP BY reference_mode"):
        counts[mode or "unknown"] = int(n)
        total += int(n)
    counts["total"] = total
    anomalies = []
    for row in conn.execute(
            "SELECT id, permit_id, title, reference_mode, source_url,"
            " source_document_id, local_path, text FROM documents "
            "ORDER BY id"):
        mode = row["reference_mode"] or "unknown"
        has_source = bool(row["source_url"] or row["source_document_id"])
        has_local = bool(row["local_path"] or row["text"])
        reason = None
        if mode == "live_direct" and not has_source:
            reason = "live_direct without source_url or source_document_id"
        elif mode == "local_copy" and not has_local:
            reason = "local_copy without local_path or text"
        if reason:
            anomalies.append({
                "document_id": row["id"],
                "permit_id": row["permit_id"],
                "title": row["title"],
                "reference_mode": mode,
                "reason": reason,
            })
    return {"total": total, "counts": counts, "anomalies": anomalies,
            "ok": not anomalies}
