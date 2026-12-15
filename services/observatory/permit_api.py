"""Read-only, private API projection over the Permit Intelligence SQLite store.

This adapter never initializes or mutates the source database. It exposes only
an allowlisted subset of permit metadata; applicant names, document text,
document-local paths, and unreviewed coordinates are deliberately excluded.
The HTTP integration is disabled unless explicitly enabled by the operator.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

DEFAULT_LIMIT = 25
MAX_LIMIT = 100
MAX_OFFSET = 10_000


def safe_source_url(value):
    """Allow only ordinary HTTPS source links; never pass active URL schemes through."""
    if not isinstance(value, str) or len(value) > 2048:
        return None
    try:
        parsed = urlsplit(value)
        if parsed.scheme.lower() != "https" or not parsed.hostname:
            return None
        if parsed.username is not None or parsed.password is not None:
            return None
        if parsed.hostname.lower() == "localhost" or parsed.hostname.lower().endswith(".local"):
            return None
        return value
    except ValueError:
        return None


class PermitStoreUnavailable(RuntimeError):
    """The configured read-only Permit Intelligence store is unavailable."""


class PermitReadStore:
    def __init__(self, db_path: str | Path | None = None, *, enabled: bool = False):
        self.db_path = Path(db_path).expanduser().resolve() if db_path else None
        self.enabled = enabled is True

    def _connect(self):
        if not self.enabled:
            raise PermissionError("Permit Intelligence API is disabled.")
        if self.db_path is None or not self.db_path.is_file():
            raise PermitStoreUnavailable("Permit Intelligence database is not configured.")
        # URI mode=ro prevents accidental database creation and writes.
        uri = self.db_path.as_uri() + "?mode=ro"
        try:
            conn = sqlite3.connect(uri, uri=True, timeout=3)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA query_only = ON")
            return conn
        except sqlite3.Error as exc:
            raise PermitStoreUnavailable("Permit Intelligence database is unavailable.") from exc

    def summary(self) -> dict:
        try:
            with closing(self._connect()) as conn:
                row = conn.execute(
                    """
                    SELECT COUNT(*) AS total,
                           SUM(CASE WHEN is_demo = 1 THEN 1 ELSE 0 END) AS demo,
                           SUM(CASE WHEN is_demo = 0 THEN 1 ELSE 0 END) AS source_records,
                           COUNT(DISTINCT NULLIF(agency, '')) AS agencies,
                           COUNT(DISTINCT NULLIF(county, '')) AS counties,
                           MAX(last_seen) AS latest_observation
                    FROM permits
                    """
                ).fetchone()
                return {
                    "total_records": int(row["total"] or 0),
                    "demo_records": int(row["demo"] or 0),
                    "unreviewed_source_records": int(row["source_records"] or 0),
                    "agency_count": int(row["agencies"] or 0),
                    "county_count": int(row["counties"] or 0),
                    "latest_observation": row["latest_observation"],
                    "publication_authorized": False,
                    "publication_status": "blocked_pending_source_rights_and_record_review",
                }
        except sqlite3.Error as exc:
            raise PermitStoreUnavailable("Permit Intelligence schema is unavailable.") from exc

    @staticmethod
    def _bounded_int(value, default, minimum, maximum):
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return default
        return parsed if minimum <= parsed <= maximum else default

    def list_permits(self, *, limit=DEFAULT_LIMIT, offset=0, q="", agency="", county="", status="") -> dict:
        limit = self._bounded_int(limit, DEFAULT_LIMIT, 1, MAX_LIMIT)
        offset = self._bounded_int(offset, 0, 0, MAX_OFFSET)
        filters = []
        args = []
        for column, value in (("agency", agency), ("county", county), ("status", status)):
            value = str(value or "").strip()
            if value:
                if len(value) > 120:
                    raise ValueError("Filter value is too long.")
                filters.append(f"LOWER(COALESCE({column}, '')) = LOWER(?)")
                args.append(value)
        q = str(q or "").strip()
        if len(q) > 120:
            raise ValueError("Search text is too long.")
        if q:
            escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            filters.append("(COALESCE(permit_no, '') LIKE ? ESCAPE '\\' OR COALESCE(title, '') LIKE ? ESCAPE '\\')")
            args.extend([f"%{escaped}%", f"%{escaped}%"])
        where = " WHERE " + " AND ".join(filters) if filters else ""
        try:
            with closing(self._connect()) as conn:
                total = conn.execute("SELECT COUNT(*) FROM permits" + where, args).fetchone()[0]
                rows = conn.execute(
                    """
                    SELECT id, agency, permit_no, sequence, title, status, county,
                           source_url, first_seen, last_seen, is_demo,
                           CASE WHEN lat IS NOT NULL AND lon IS NOT NULL THEN 1 ELSE 0 END AS has_coordinates
                    FROM permits
                    """ + where + """
                    ORDER BY COALESCE(last_seen, '') DESC, id ASC
                    LIMIT ? OFFSET ?
                    """,
                    [*args, limit, offset],
                ).fetchall()
                items = []
                for row in rows:
                    is_demo = bool(row["is_demo"])
                    items.append({
                        "id": row["id"],
                        "agency": row["agency"],
                        "permit_no": row["permit_no"],
                        "sequence": row["sequence"],
                        "title": row["title"],
                        "status": row["status"],
                        "county": row["county"],
                        "source_url": safe_source_url(row["source_url"]),
                        "first_seen": row["first_seen"],
                        "last_seen": row["last_seen"],
                        "is_demo": is_demo,
                        "data_status": "demo" if is_demo else "unreviewed_source_record",
                        "has_coordinates": bool(row["has_coordinates"]),
                        "location_review_status": "not_reviewed",
                        "publication_authorized": False,
                    })
                return {
                    "items": items,
                    "total": int(total),
                    "limit": limit,
                    "offset": offset,
                    "publication_authorized": False,
                    "publication_status": "blocked_pending_source_rights_and_record_review",
                }
        except sqlite3.Error as exc:
            raise PermitStoreUnavailable("Permit Intelligence schema is unavailable.") from exc
