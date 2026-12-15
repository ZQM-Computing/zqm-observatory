"""Opportunity tracking (module C) for ZQM Permit Intelligence (WS3).

What is live today: **demo data only.**  :func:`seed_demo_opportunities`
writes sample procurement-style opportunities, each labelled demo in its
title, source and ``is_demo`` flag.  Scoring is a transparent keyword /
timing heuristic with a written rationale -- a triage aid, not a validated
win-probability model.

Procurement-source interface (NOT YET LIVE)
-------------------------------------------
A production collector is expected to implement::

    fetch_procurement_opportunities(source, since=None) -> list[dict]

returning dicts shaped like the ``opportunities`` rows (``title, source,
source_url, posted_at, due_at, description, related_permit_id``) from
public procurement postings -- e.g. the Florida Vendor Bid System, agency
procurement pages, or water-management-district solicitation listings --
respecting each site's terms/robots, rate-limiting, and stamping provenance
(source + retrieval time) on every record.  Until that collector exists and
is verified, :func:`fetch_procurement_opportunities` raises
``NotImplementedError`` instead of inventing listings.

Stdlib only; tables are owned by WS1 (``db.py``).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

__all__ = [
    "seed_demo_opportunities",
    "list_opportunities",
    "score_opportunity",
    "rescore_opportunity",
    "fetch_procurement_opportunities",
]

# (keyword, points) -- relevance of an opportunity to permit/RAI/GIS work.
_KEYWORDS: tuple[tuple[str, float], ...] = (
    ("permit", 10.0),
    ("rai", 8.0),
    ("environmental resource", 8.0),
    ("wetland", 7.0),
    ("stormwater", 7.0),
    ("gis", 8.0),
    ("geospatial", 8.0),
    ("floodplain", 6.0),
    ("mitigation", 6.0),
    ("environmental", 5.0),
    ("water quality", 5.0),
    ("delineation", 5.0),
    ("monitoring", 4.0),
    ("data management", 4.0),
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_dt(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = datetime.strptime(text, "%Y-%m-%d")
        except ValueError:
            return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def score_opportunity(opportunity: dict | None = None, **fields) -> tuple[float, str]:
    """Score an opportunity 0-100 with a written rationale.

    Accepts a dict (e.g. an ``opportunities`` row) and/or keyword fields
    (``title, description, due_at, source, related_permit_id, is_demo``).
    Returns ``(score, rationale)``.  Heuristic components, each named in
    the rationale: keyword relevance (max 55), due-date window (max 25),
    description detail (max 10), related-permit link (10).  Past-due
    opportunities score 0 on timing and say so; demo rows are labelled.
    """
    data: dict = dict(opportunity or {})
    data.update(fields)
    title = str(data.get("title") or "")
    description = str(data.get("description") or "")
    haystack = f"{title} {description}".lower()
    reasons: list[str] = []

    keyword_points = 0.0
    matched: list[str] = []
    for keyword, points in _KEYWORDS:
        if keyword in haystack:
            keyword_points += points
            matched.append(keyword)
    keyword_points = min(keyword_points, 55.0)
    if matched:
        reasons.append(
            f"relevance +{keyword_points:.0f} (keywords: {', '.join(matched)})"
        )
    else:
        reasons.append("relevance +0 (no permit/GIS/environmental keywords)")

    due = _parse_dt(data.get("due_at"))
    if due is None:
        timing_points = 5.0
        reasons.append("timing +5 (no due date recorded -- verify deadline)")
    else:
        days = (due - _now()).total_seconds() / 86400.0
        if days < 0:
            timing_points = 0.0
            reasons.append(f"timing +0 (past due by {-days:.0f} day(s))")
        elif days < 7:
            timing_points = 10.0
            reasons.append(f"timing +10 (due in {days:.0f} day(s) -- tight)")
        elif days <= 45:
            timing_points = 25.0
            reasons.append(f"timing +25 (due in {days:.0f} day(s) -- workable window)")
        elif days <= 90:
            timing_points = 18.0
            reasons.append(f"timing +18 (due in {days:.0f} day(s))")
        else:
            timing_points = 10.0
            reasons.append(f"timing +10 (due in {days:.0f} day(s) -- distant)")
    if len(description) >= 240:
        detail_points = 10.0
        reasons.append("detail +10 (substantive description)")
    elif len(description) >= 80:
        detail_points = 6.0
        reasons.append("detail +6 (brief description)")
    elif description:
        detail_points = 2.0
        reasons.append("detail +2 (minimal description)")
    else:
        detail_points = 0.0
        reasons.append("detail +0 (no description)")

    related_points = 10.0 if data.get("related_permit_id") else 0.0
    if related_points:
        reasons.append(
            f"related permit +10 ({data['related_permit_id']})"
        )

    score = max(0.0, min(100.0, keyword_points + timing_points
                         + detail_points + related_points))
    rationale = "; ".join(reasons)
    if data.get("is_demo"):
        rationale += "; DEMO opportunity -- sample data, not a live solicitation"
    rationale += ". Heuristic triage score, not a validated win probability."
    return round(score, 1), rationale


def _row_to_dict(row) -> dict:
    keys = (
        "id", "title", "source", "source_url", "posted_at", "due_at",
        "description", "related_permit_id", "score", "score_rationale",
        "is_demo",
    )
    result = dict(zip(keys, row))
    result["id"] = int(result["id"])
    result["is_demo"] = bool(result["is_demo"])
    if result["score"] is not None:
        result["score"] = float(result["score"])
    return result


_SELECT = (
    "SELECT id, title, source, source_url, posted_at, due_at, description, "
    "related_permit_id, score, score_rationale, is_demo FROM opportunities"
)


def seed_demo_opportunities(conn: sqlite3.Connection) -> list[int]:
    """Seed labelled demo opportunities; return their ids.

    Idempotent: prior demo opportunities are replaced.  Due dates are
    relative to seeding time so the demo scoring stays illustrative.
    """
    conn.execute("DELETE FROM opportunities WHERE is_demo = 1")
    now = _now()
    samples = [
        {
            "title": "[DEMO] Environmental permitting support services",
            "description": (
                "Demo solicitation: environmental resource permit and RAI "
                "response support, wetland delineation review, stormwater "
                "and floodplain GIS analysis, mitigation monitoring data "
                "management for a Florida public agency. Sample text only."
            ),
            "due_in_days": 21,
        },
        {
            "title": "[DEMO] Geospatial data management and GIS dashboard",
            "description": (
                "Demo solicitation: geospatial data management, GIS "
                "dashboard development and permit monitoring automation "
                "for environmental programs. Sample text only."
            ),
            "due_in_days": 35,
        },
        {
            "title": "[DEMO] Wetland mitigation monitoring",
            "description": (
                "Demo solicitation: wetland mitigation monitoring, water "
                "quality sampling support and environmental reporting. "
                "Sample text only."
            ),
            "due_in_days": 12,
        },
        {
            "title": "[DEMO] Office supplies blanket purchase",
            "description": "Demo solicitation: office supplies. Sample text only.",
            "due_in_days": 60,
        },
    ]
    ids: list[int] = []
    for sample in samples:
        fields = {
            "title": sample["title"],
            "source": "demo: seeded sample (not a live procurement source)",
            "source_url": None,
            "posted_at": now.isoformat(timespec="seconds"),
            "due_at": (now + timedelta(days=sample["due_in_days"])).isoformat(
                timespec="seconds"
            ),
            "description": sample["description"],
            "related_permit_id": None,
            "is_demo": 1,
        }
        score, rationale = score_opportunity(fields)
        cur = conn.execute(
            """
            INSERT INTO opportunities
                (title, source, source_url, posted_at, due_at, description,
                 related_permit_id, score, score_rationale, is_demo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fields["title"], fields["source"], fields["source_url"],
                fields["posted_at"], fields["due_at"], fields["description"],
                fields["related_permit_id"], score, rationale, 1,
            ),
        )
        ids.append(int(cur.lastrowid))
    conn.commit()
    return ids


def list_opportunities(
    conn: sqlite3.Connection,
    include_demo: bool = True,
    min_score: float | None = None,
    limit: int | None = None,
) -> list[dict]:
    """Opportunities, highest score first (unscored last)."""
    sql = _SELECT
    clauses: list[str] = []
    params: list = []
    if not include_demo:
        clauses.append("(is_demo IS NULL OR is_demo = 0)")
    if min_score is not None:
        clauses.append("score >= ?")
        params.append(float(min_score))
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY (score IS NULL), score DESC, due_at, id"
    if limit is not None:
        sql += " LIMIT ?"
        params.append(int(limit))
    rows = conn.execute(sql, params).fetchall()
    return [_row_to_dict(row) for row in rows]


def rescore_opportunity(conn: sqlite3.Connection, opportunity_id: int) -> dict:
    """Recompute and store an opportunity's score + rationale; return the row."""
    row = conn.execute(_SELECT + " WHERE id = ?", (opportunity_id,)).fetchone()
    if row is None:
        raise ValueError(f"opportunity #{opportunity_id} does not exist")
    opportunity = _row_to_dict(row)
    score, rationale = score_opportunity(opportunity)
    conn.execute(
        "UPDATE opportunities SET score = ?, score_rationale = ? WHERE id = ?",
        (score, rationale, opportunity_id),
    )
    conn.commit()
    opportunity["score"] = score
    opportunity["score_rationale"] = rationale
    return opportunity


def fetch_procurement_opportunities(source: str, since: str | None = None) -> list[dict]:
    """NOT YET LIVE -- interface stub for real procurement sources.

    See the module docstring.  Raises rather than returning placeholder
    listings that could be mistaken for live solicitations.
    """
    raise NotImplementedError(
        "procurement-source collection is not yet live; only labelled demo "
        "opportunities are available"
    )
