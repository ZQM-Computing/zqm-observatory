"""Change detection for incoming document listings (WS1).

detect_changes is a pure comparison: it does not write to the DB.
Callers (collector/CLI) decide what to ingest via db.add_document,
which records the corresponding change_events rows.
"""
from __future__ import annotations

import sqlite3

from .db import fingerprint


def detect_changes(conn: sqlite3.Connection, permit_id: str,
                   incoming_docs: list[dict]) -> list[dict]:
    """Compare incoming docs against the latest stored version per title.

    Each incoming doc is a dict with at least 'title' and either
    'text' or a precomputed 'sha256'. Returns a list of change dicts:
    kind 'new_document' (title not seen for this permit) or
    'revised_document' (same title, different fingerprint), each with
    permit_id, title, document_id (existing row id or None),
    old_sha256, new_sha256, and a human-readable detail. Unchanged
    documents produce no entry.
    """
    latest: dict[str, sqlite3.Row] = {}
    for row in conn.execute(
            "SELECT id, title, sha256 FROM documents WHERE permit_id = ?"
            " ORDER BY id", (permit_id,)):
        latest[row["title"]] = row  # later rows supersede earlier ones

    changes: list[dict] = []
    for doc in incoming_docs:
        title = doc.get("title")
        if not title:
            raise ValueError("incoming doc requires a title")
        new_sha = doc.get("sha256") or fingerprint(doc.get("text") or "")
        prior = latest.get(title)
        if prior is None:
            changes.append({
                "permit_id": permit_id,
                "document_id": None,
                "kind": "new_document",
                "title": title,
                "detail": f"New document observed: {title}",
                "old_sha256": None,
                "new_sha256": new_sha,
            })
        elif prior["sha256"] != new_sha:
            changes.append({
                "permit_id": permit_id,
                "document_id": int(prior["id"]),
                "kind": "revised_document",
                "title": title,
                "detail": f"Document revised (fingerprint changed): {title}",
                "old_sha256": prior["sha256"],
                "new_sha256": new_sha,
            })
    return changes
