"""Evidence claims with provenance and correction history (WS3).

A claim is a single factual assertion tied to a permit and, wherever
possible, to the source document it was extracted from, with a retrieval
timestamp and an honest confidence.  Lifecycle:

    extracted -> verified
    extracted/verified -> corrected   (prior text preserved in the note)
    any non-retired state -> retired  (stays visible as retired)

Claims are **never deleted**: a retired or corrected claim remains in
:func:`claims_for_permit` output with its status and correction history, so
a report can show what was once believed and why it changed.

Stdlib only; tables are owned by WS1 (``db.py``).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

__all__ = [
    "CLAIM_STATUSES",
    "add_claim",
    "verify_claim",
    "correct_claim",
    "retire_claim",
    "claims_for_permit",
    "get_claim",
    "populate_claims",
]

CLAIM_STATUSES = ("extracted", "verified", "corrected", "retired")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _validate_confidence(confidence: float) -> float:
    try:
        value = float(confidence)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"confidence must be a number, got {confidence!r}") from exc
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"confidence must be within [0, 1], got {value}")
    return value


def _row_to_dict(row) -> dict:
    keys = (
        "id", "permit_id", "claim", "source_document_id", "retrieved_at",
        "confidence", "status", "correction_note", "verified_by",
        "verified_at",
    )
    result = dict(zip(keys, row))
    result["id"] = int(result["id"])
    if result["source_document_id"] is not None:
        result["source_document_id"] = int(result["source_document_id"])
    if result["confidence"] is not None:
        result["confidence"] = float(result["confidence"])
    return result


_SELECT = (
    "SELECT id, permit_id, claim, source_document_id, retrieved_at, "
    "confidence, status, correction_note, verified_by, verified_at "
    "FROM evidence_claims"
)


def get_claim(conn: sqlite3.Connection, claim_id: int) -> dict | None:
    """Return one claim as a dict, or None if it does not exist."""
    row = conn.execute(_SELECT + " WHERE id = ?", (claim_id,)).fetchone()
    return _row_to_dict(row) if row is not None else None


def _require_claim(conn: sqlite3.Connection, claim_id: int) -> dict:
    claim = get_claim(conn, claim_id)
    if claim is None:
        raise ValueError(f"evidence claim #{claim_id} does not exist")
    return claim


def add_claim(
    conn: sqlite3.Connection,
    permit_id: str,
    claim: str,
    source_document_id: int | None = None,
    retrieved_at: str | None = None,
    confidence: float = 0.5,
    status: str = "extracted",
    correction_note: str = "",
    verified_by: str | None = None,
    verified_at: str | None = None,
) -> int:
    """Record a claim with provenance; return its id.

    ``retrieved_at`` defaults to now (UTC, ISO 8601).  New claims normally
    start ``extracted``; ``verified`` requires naming ``verified_by``.
    """
    text = (claim or "").strip()
    if not text:
        raise ValueError("claim text must not be empty")
    if status not in CLAIM_STATUSES:
        raise ValueError(f"status must be one of {CLAIM_STATUSES}, got {status!r}")
    if status == "verified" and not verified_by:
        raise ValueError("a claim added as 'verified' must name verified_by")
    conf = _validate_confidence(confidence)
    if status == "verified" and not verified_at:
        verified_at = _now()
    cur = conn.execute(
        """
        INSERT INTO evidence_claims
            (permit_id, claim, source_document_id, retrieved_at, confidence,
             status, correction_note, verified_by, verified_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            permit_id, text, source_document_id, retrieved_at or _now(), conf,
            status, correction_note or "", verified_by, verified_at,
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def verify_claim(
    conn: sqlite3.Connection,
    claim_id: int,
    by: str,
    verified_at: str | None = None,
) -> dict:
    """Mark a claim verified by a named person/process; return the claim.

    A retired claim cannot be verified -- add a fresh claim instead, so the
    retirement stays on the record.
    """
    if not (by or "").strip():
        raise ValueError("verify_claim requires a non-empty 'by'")
    existing = _require_claim(conn, claim_id)
    if existing["status"] == "retired":
        raise ValueError(
            f"claim #{claim_id} is retired and cannot be verified; "
            "add a new claim instead"
        )
    conn.execute(
        "UPDATE evidence_claims SET status = 'verified', verified_by = ?, "
        "verified_at = ? WHERE id = ?",
        (by.strip(), verified_at or _now(), claim_id),
    )
    conn.commit()
    return _require_claim(conn, claim_id)


def correct_claim(
    conn: sqlite3.Connection,
    claim_id: int,
    corrected_text: str,
    correction_note: str = "",
    by: str | None = None,
    confidence: float | None = None,
) -> dict:
    """Replace a claim's text, preserving the prior text in its history.

    The correction note accumulates: each correction appends a timestamped
    entry recording the superseded text, so the full history travels with
    the claim.  Status becomes ``corrected`` (a later :func:`verify_claim`
    can re-verify the corrected text).
    """
    new_text = (corrected_text or "").strip()
    if not new_text:
        raise ValueError("corrected claim text must not be empty")
    existing = _require_claim(conn, claim_id)
    if existing["status"] == "retired":
        raise ValueError(
            f"claim #{claim_id} is retired and cannot be corrected; "
            "add a new claim instead"
        )
    entry = f"[{_now()}] corrected"
    if by:
        entry += f" by {by}"
    entry += f": superseded text was: {existing['claim']!r}"
    if correction_note:
        entry += f" -- {correction_note}"
    history = (existing["correction_note"] or "").strip()
    history = f"{history}\n{entry}" if history else entry
    conf = (
        existing["confidence"]
        if confidence is None
        else _validate_confidence(confidence)
    )
    conn.execute(
        "UPDATE evidence_claims SET claim = ?, status = 'corrected', "
        "correction_note = ?, confidence = ? WHERE id = ?",
        (new_text, history, conf, claim_id),
    )
    conn.commit()
    return _require_claim(conn, claim_id)


def retire_claim(
    conn: sqlite3.Connection,
    claim_id: int,
    reason: str = "",
    by: str | None = None,
) -> dict:
    """Retire a claim.  It stays visible as retired; it is never deleted."""
    existing = _require_claim(conn, claim_id)
    if existing["status"] == "retired":
        return existing  # idempotent; original retirement note stands
    entry = f"[{_now()}] retired"
    if by:
        entry += f" by {by}"
    if reason:
        entry += f": {reason}"
    history = (existing["correction_note"] or "").strip()
    history = f"{history}\n{entry}" if history else entry
    conn.execute(
        "UPDATE evidence_claims SET status = 'retired', correction_note = ? "
        "WHERE id = ?",
        (history, claim_id),
    )
    conn.commit()
    return _require_claim(conn, claim_id)


def claims_for_permit(
    conn: sqlite3.Connection,
    permit_id: str,
    include_retired: bool = True,
) -> list[dict]:
    """All claims for a permit, oldest first, retired included by default.

    Retired claims are part of the evidence record; pass
    ``include_retired=False`` only for a current-claims-only view.
    """
    sql = _SELECT + " WHERE permit_id = ?"
    if not include_retired:
        sql += " AND status != 'retired'"
    sql += " ORDER BY id"
    rows = conn.execute(sql, (permit_id,)).fetchall()
    return [_row_to_dict(row) for row in rows]


def populate_claims(conn: sqlite3.Connection, permit_id: str) -> int:
    """Derive evidence claims from analysis results for one permit.

    Creates (idempotently, deduped on claim text + source document)
    claims for: RAI items extracted per source document, reconciliation
    verdict tallies (fee_only explicitly), and uncertain relationships.
    Each claim cites its source document and carries the underlying
    confidence where one exists. Returns the number of new claims.
    """
    created = 0

    def ensure(claim, source_document_id, confidence):
        nonlocal created
        existing = conn.execute(
            "SELECT id FROM evidence_claims WHERE permit_id = ? "
            "AND claim = ? AND source_document_id IS ? "
            "AND status != 'retired'",
            (permit_id, claim, source_document_id)).fetchone()
        if existing:
            return
        add_claim(conn, permit_id, claim,
                  source_document_id=source_document_id,
                  confidence=confidence)
        created += 1

    for row in conn.execute(
            "SELECT r.document_id, COUNT(*) AS n, "
            "SUM(CASE WHEN r.status = 'unresolved_gap' THEN 1 ELSE 0 END) "
            "AS gaps, AVG(r.confidence) AS conf, d.title, d.is_demo "
            "FROM rai_items r JOIN documents d ON d.id = r.document_id "
            "WHERE r.permit_id = ? GROUP BY r.document_id",
            (permit_id,)).fetchall():
        doc_id, n, gaps, conf, title, is_demo = row
        label = "demo excerpt" if is_demo else "live-monitored document"
        ensure(
            f"{n} RAI item(s) extracted from document #{doc_id} "
            f"({title!r}, {label}); {gaps or 0} unresolved_gap after "
            f"reconciliation.",
            doc_id, conf if conf is not None else 0.5)

    for row in conn.execute(
            "SELECT rec.verdict, rec.document_id, COUNT(*) AS n, "
            "AVG(rec.confidence) AS conf, d.title, d.is_demo "
            "FROM reconciliations rec "
            "JOIN rai_items r ON r.id = rec.rai_item_id "
            "JOIN documents d ON d.id = rec.document_id "
            "WHERE r.permit_id = ? "
            "GROUP BY rec.verdict, rec.document_id",
            (permit_id,)).fetchall():
        verdict, doc_id, n, conf, title, is_demo = row
        label = "demo excerpt" if is_demo else "live-monitored document"
        extra = (" Fee receipts never count as substantive responses."
                 if verdict == "fee_only" else "")
        ensure(
            f"Reconciliation verdict {verdict!r} for {n} RAI item(s) "
            f"against document #{doc_id} ({title!r}, {label}).{extra}",
            doc_id, conf if conf is not None else 0.5)

    for row in conn.execute(
            "SELECT rel.role, rel.confidence, rel.evidence_document_id, "
            "e.name FROM relationships rel "
            "JOIN entities e ON e.id = rel.entity_id "
            "WHERE rel.permit_id = ? AND rel.uncertain = 1",
            (permit_id,)).fetchall():
        role, conf, doc_id, name = row
        ensure(
            f"Uncertain relationship (verify before asserting): {name} "
            f"as {role}, confidence "
            f"{conf if conf is not None else 'unknown'}.",
            doc_id, conf if conf is not None else 0.5)

    conn.commit()
    return created
