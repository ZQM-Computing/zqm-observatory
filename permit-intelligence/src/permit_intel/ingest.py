"""Fixture ingestion and demo seeding (WS1).

A fixture directory contains manifest.json plus the excerpt files it
references. Manifest shape:

    {"demo": true, "label": "...", "notes": [...],
     "permits": [{"id": "SJRWMD-15570-92", "agency": ..., ...,
                  "documents": [{"title": ..., "doc_type": ...,
                                 "classification": ...,
                                 "published_at": "2025-09-17" | null,
                                 "file": "92_rai_letter.txt",
                                 "source_url": ... | null}]}]}

Everything seeded from fixtures is labeled demo (is_demo=1) unless the
manifest explicitly says otherwise. Seeding is idempotent: persistent
permit ids + document fingerprints mean a second run adds nothing.
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

from .db import DOCUMENT_FIELDS, PERMIT_FIELDS, add_document, now_iso, upsert_permit


def default_fixture_dir() -> Path:
    """Locate data/fixtures relative to the package (or env override)."""
    env = os.environ.get("PERMIT_INTEL_FIXTURES")
    if env:
        return Path(env)
    # src/permit_intel/ingest.py -> project root is two levels up.
    return Path(__file__).resolve().parents[2] / "data" / "fixtures"


def ingest_fixture_dir(conn: sqlite3.Connection,
                       fixture_dir: str | Path) -> dict:
    """Load a fixture directory's manifest into the DB; return stats.

    Stats: permits, documents (referenced), documents_new (actually
    inserted this run), documents_unchanged, demo (bool).
    """
    fixture_dir = Path(fixture_dir)
    manifest_path = fixture_dir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"no manifest.json in {fixture_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    is_demo = 1 if manifest.get("demo", True) else 0
    retrieved_at = now_iso()
    stats = {"permits": 0, "documents": 0, "documents_new": 0,
             "documents_unchanged": 0, "demo": bool(is_demo),
             "fixture_dir": str(fixture_dir)}

    for permit in manifest.get("permits", []):
        permit_fields = {k: permit[k] for k in PERMIT_FIELDS if k in permit}
        permit_fields.setdefault("is_demo", is_demo)
        permit_fields.setdefault("first_seen", retrieved_at)
        permit_fields.setdefault("last_seen", retrieved_at)
        if permit.get("status_note"):
            permit_fields["note"] = permit["status_note"]
        permit_id = upsert_permit(conn, **permit_fields)
        stats["permits"] += 1

        for doc in permit.get("documents", []):
            stats["documents"] += 1
            doc_fields = {k: doc[k] for k in DOCUMENT_FIELDS if k in doc}
            doc_fields["permit_id"] = permit_id
            doc_fields.setdefault("is_demo", is_demo)
            doc_fields.setdefault("retrieved_at", retrieved_at)
            if doc.get("file"):
                path = fixture_dir / doc["file"]
                if not path.is_file():
                    raise FileNotFoundError(
                        f"fixture file missing: {path}")
                doc_fields["text"] = path.read_text(
                    encoding="utf-8", errors="ignore")
                doc_fields.setdefault("local_path", str(path))
            before = conn.execute(
                "SELECT COUNT(*) AS n FROM documents").fetchone()["n"]
            add_document(conn, **doc_fields)
            after = conn.execute(
                "SELECT COUNT(*) AS n FROM documents").fetchone()["n"]
            if after > before:
                stats["documents_new"] += 1
            else:
                stats["documents_unchanged"] += 1
    return stats


def seed_demo(conn: sqlite3.Connection,
              fixture_dir: str | Path | None = None) -> dict:
    """Seed the labeled demo permits (SJRWMD 15570 seq 92/97/104).

    Loads data/fixtures/ (real public-record excerpts, truncated where
    noted in the manifest). Idempotent: safe to run repeatedly.
    """
    return ingest_fixture_dir(conn, fixture_dir or default_fixture_dir())
