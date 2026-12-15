"""Consultant / party graph for ZQM Permit Intelligence (WS3).

Entities (firms, people, agencies, landowners, contractors) are linked to a
permit by typed relationships.  Honesty rules from the build contract:

* A relationship with ``confidence < 0.7`` is stored with ``uncertain = 1``
  automatically -- callers cannot assert a weak relationship as fact.
* :func:`extract_relationships` only *proposes* relationships from document
  text.  Explicit labelled patterns (``Applicant: ...``) score high; weak
  patterns (``prepared by ...``, ``on behalf of ...``) score low and are
  therefore flagged uncertain, never asserted.

Stdlib only.  Tables are owned by WS1 (``db.py``); this module codes against
the contract schema and does not create tables.
"""

from __future__ import annotations

import re
import sqlite3

__all__ = [
    "ENTITY_KINDS",
    "ROLES",
    "UNCERTAIN_THRESHOLD",
    "normalize_name",
    "upsert_entity",
    "add_relationship",
    "extract_relationships",
    "project_graph",
]

ENTITY_KINDS = ("firm", "person", "agency", "landowner", "contractor")
ROLES = (
    "applicant",
    "fee_payer",
    "engineer",
    "environmental_consultant",
    "agent",
    "landowner",
    "contractor",
    "agency",
    "unknown",
)

#: Relationships below this confidence are flagged uncertain.
UNCERTAIN_THRESHOLD = 0.7


def normalize_name(name: str) -> str:
    """Canonical key for entity de-duplication (``normalized_name`` UNIQUE)."""
    text = (name or "").strip().lower()
    text = text.replace("&", " and ")
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _validate_confidence(confidence: float) -> float:
    try:
        value = float(confidence)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"confidence must be a number, got {confidence!r}") from exc
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"confidence must be within [0, 1], got {value}")
    return value


def upsert_entity(conn: sqlite3.Connection, name: str, kind: str) -> int:
    """Insert an entity, or return the existing id for the same normalized name.

    The first-seen display name/kind win; later variants (punctuation, case)
    resolve to the same row via ``normalized_name``.
    """
    display = (name or "").strip()
    if not display:
        raise ValueError("entity name must not be empty")
    if kind not in ENTITY_KINDS:
        raise ValueError(f"kind must be one of {ENTITY_KINDS}, got {kind!r}")
    normalized = normalize_name(display)
    if not normalized:
        raise ValueError(f"entity name {name!r} has no usable characters")
    row = conn.execute(
        "SELECT id FROM entities WHERE normalized_name = ?", (normalized,)
    ).fetchone()
    if row is not None:
        return int(row[0])
    cur = conn.execute(
        "INSERT INTO entities (name, kind, normalized_name) VALUES (?, ?, ?)",
        (display, kind, normalized),
    )
    conn.commit()
    return int(cur.lastrowid)


def add_relationship(
    conn: sqlite3.Connection,
    permit_id: str,
    entity_name: str,
    kind: str,
    role: str,
    confidence: float,
    evidence_document_id: int | None = None,
    note: str = "",
) -> int:
    """Link an entity to a permit in a role; return the relationship id.

    ``confidence < 0.7`` forces ``uncertain = 1``.  Re-adding the same
    permit/entity/role/evidence-document combination updates that row
    (confidence, uncertain flag, note) instead of duplicating it, so
    re-running extraction is idempotent.
    """
    if role not in ROLES:
        raise ValueError(f"role must be one of {ROLES}, got {role!r}")
    conf = _validate_confidence(confidence)
    uncertain = 1 if conf < UNCERTAIN_THRESHOLD else 0
    entity_id = upsert_entity(conn, entity_name, kind)
    existing = conn.execute(
        """
        SELECT id FROM relationships
        WHERE permit_id = ? AND entity_id = ? AND role = ?
          AND evidence_document_id IS ?
        """,
        (permit_id, entity_id, role, evidence_document_id),
    ).fetchone()
    if existing is not None:
        rel_id = int(existing[0])
        conn.execute(
            "UPDATE relationships SET confidence = ?, uncertain = ?, note = ? "
            "WHERE id = ?",
            (conf, uncertain, note or "", rel_id),
        )
        conn.commit()
        return rel_id
    cur = conn.execute(
        """
        INSERT INTO relationships
            (permit_id, entity_id, role, confidence, uncertain,
             evidence_document_id, note)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (permit_id, entity_id, role, conf, uncertain, evidence_document_id, note or ""),
    )
    conn.commit()
    return int(cur.lastrowid)


# --------------------------------------------------------------------------
# Extraction from document text
# --------------------------------------------------------------------------

_FIRM_WORDS = (
    "llc", "inc", "corp", "corporation", "company", "co", "engineering",
    "engineers", "consulting", "consultants", "group", "associates",
    "environmental", "geospatial", "surveying", "surveyors", "design",
    "development", "properties", "partners", "solutions", "services",
    "construction", "contracting", "holdings", "enterprises",
)
_AGENCY_WORDS = (
    "district", "department", "county", "city of", "town of", "state of",
    "florida dep", "fdep", "sjrwmd", "sfwmd", "swfwmd", "srwmd", "nwfwmd",
    "u.s. army", "usace", "agency", "commission", "authority",
)

# Values that are clearly not a party name.
_REJECT_VALUES = {
    "", "n/a", "na", "none", "unknown", "see attached", "attached", "tbd",
    "same", "same as above", "the applicant", "applicant", "owner",
    "see application", "see form", "-", "--",
}


def _infer_kind(name: str, role: str) -> str:
    lowered = name.lower()
    if any(word in lowered for word in _AGENCY_WORDS):
        return "agency"
    tokens = set(re.findall(r"[a-z]+", lowered))
    if tokens & set(_FIRM_WORDS):
        return "firm"
    if role == "landowner":
        return "landowner"
    if role == "contractor":
        return "contractor"
    words = [w for w in re.split(r"\s+", name.strip()) if w]
    # Two-to-four capitalised words with no firm vocabulary reads as a person.
    if 2 <= len(words) <= 4 and all(w[:1].isupper() for w in words):
        return "person"
    return "firm"


def _clean_candidate(raw: str) -> str | None:
    """Trim a captured name; return None if it does not look like a party."""
    name = (raw or "").strip(" \t\r\n\"'“”")
    # Cut trailing annotations: "Acme LLC (agent)", "Acme LLC - see p.2",
    # "Acme LLC | 123 Main St".
    name = re.split(r"\s+\(|\s+-\s+|\s+\|\s+", name, maxsplit=1)[0]
    # A sentence-ending period ends the name unless it is part of Inc./Co./P.E.
    name = name.rstrip(" ,;:")
    if name.endswith(".") and not re.search(
        r"\b(inc|co|corp|ltd|p\.e|p\.a|jr|sr)\.$", name, re.IGNORECASE
    ):
        name = name[:-1].rstrip(" ,;:")
    name = re.sub(r"\s+", " ", name).strip()
    if len(name) < 3 or len(name) > 90:
        return None
    if name.lower() in _REJECT_VALUES:
        return None
    if not re.search(r"[A-Za-z]", name):
        return None
    # Reject captures that are really the next labelled field or prose.
    if ":" in name or name.lower().startswith(("the ", "this ", "see ")):
        return None
    if len(name.split()) > 9:
        return None
    return name


# (role, confidence, regex with one capture group, note)
# Explicit labelled fields score >= 0.7; weak prose patterns score < 0.7 and
# are therefore stored uncertain.  Order matters only for de-duplication
# (highest confidence for a given entity+role wins).
_PATTERNS: list[tuple[str, float, re.Pattern[str], str]] = [
    ("applicant", 0.90,
     re.compile(r"^\s*applicant(?:\s+name)?\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "explicit 'Applicant:' field"),
    ("engineer", 0.88,
     re.compile(r"^\s*(?:engineer of record|engineer)\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "explicit 'Engineer of Record:' field"),
    ("environmental_consultant", 0.88,
     re.compile(r"^\s*environmental consultant\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "explicit 'Environmental Consultant:' field"),
    ("agent", 0.86,
     re.compile(r"^\s*(?:authorized agent|agent)\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "explicit 'Agent:' field"),
    ("fee_payer", 0.86,
     re.compile(r"^\s*(?:fee payer|fees? paid by|payment received from|"
                r"paid by)\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "explicit fee-payer field"),
    ("landowner", 0.84,
     re.compile(r"^\s*(?:landowner|property owner|owner)\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "explicit 'Owner:' field"),
    ("contractor", 0.86,
     re.compile(r"^\s*(?:general contractor|contractor)\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "explicit 'Contractor:' field"),
    ("agency", 0.80,
     re.compile(r"^\s*(?:reviewing agency|agency)\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "explicit 'Agency:' field"),
    # --- weak patterns: below 0.7, stored uncertain, never asserted ---
    ("agent", 0.55,
     re.compile(r"\b(?i:submitted by)\s+([A-Z][^\n.;]{2,80})"),
     "weak pattern 'submitted by' -- uncertain"),
    ("applicant", 0.55,
     re.compile(r"\b(?i:on behalf of)\s+([A-Z][^\n.;]{2,80})"),
     "weak pattern 'on behalf of' -- uncertain"),
    ("unknown", 0.50,
     re.compile(r"\b(?i:prepared by)\s+([A-Z][^\n.;]{2,80})"),
     "weak pattern 'prepared by' (role unknown) -- uncertain"),
    ("engineer", 0.60,
     re.compile(r"\b([A-Z][a-z]+(?:\s+[A-Z]\.)?\s+[A-Z][a-z]+),\s*P\.E\."),
     "weak pattern 'Name, P.E.' signature -- uncertain"),
    ("fee_payer", 0.55,
     re.compile(r"\bcheck (?:from|received from)\s+([A-Z][^\n.;]{2,80})",
                re.IGNORECASE),
     "weak pattern 'check from' -- uncertain"),
    ("agent", 0.45,
     re.compile(r"^\s*contact\s*[:\-]\s*(.+?)\s*$",
                re.IGNORECASE | re.MULTILINE),
     "weak pattern 'Contact:' field -- uncertain"),
]


def extract_relationships(conn: sqlite3.Connection, permit_id: str) -> list[dict]:
    """Scan the permit's document text for party/role patterns.

    Stores each candidate via :func:`add_relationship` (so weak patterns are
    flagged uncertain automatically) and returns the stored relationships as
    dicts: ``relationship_id, entity_id, entity_name, kind, role,
    confidence, uncertain (bool), evidence_document_id, note``.
    """
    docs = conn.execute(
        "SELECT id, text FROM documents WHERE permit_id = ? ORDER BY id",
        (permit_id,),
    ).fetchall()
    # Keep the strongest candidate per (normalized name, role, document).
    best: dict[tuple[str, str, int], dict] = {}
    for doc in docs:
        doc_id, text = int(doc[0]), doc[1] or ""
        if not text.strip():
            continue
        for role, confidence, pattern, note in _PATTERNS:
            for match in pattern.finditer(text):
                name = _clean_candidate(match.group(1))
                if name is None:
                    continue
                key = (normalize_name(name), role, doc_id)
                candidate = {
                    "entity_name": name,
                    "kind": _infer_kind(name, role),
                    "role": role,
                    "confidence": confidence,
                    "evidence_document_id": doc_id,
                    "note": f"extracted from document #{doc_id}: {note}",
                }
                if key not in best or confidence > best[key]["confidence"]:
                    best[key] = candidate
    results: list[dict] = []
    for candidate in sorted(
        best.values(),
        key=lambda c: (c["evidence_document_id"], c["role"], c["entity_name"]),
    ):
        rel_id = add_relationship(
            conn,
            permit_id,
            candidate["entity_name"],
            candidate["kind"],
            candidate["role"],
            candidate["confidence"],
            evidence_document_id=candidate["evidence_document_id"],
            note=candidate["note"],
        )
        entity_id = upsert_entity(conn, candidate["entity_name"], candidate["kind"])
        results.append(
            {
                "relationship_id": rel_id,
                "entity_id": entity_id,
                "entity_name": candidate["entity_name"],
                "kind": candidate["kind"],
                "role": candidate["role"],
                "confidence": candidate["confidence"],
                "uncertain": candidate["confidence"] < UNCERTAIN_THRESHOLD,
                "evidence_document_id": candidate["evidence_document_id"],
                "note": candidate["note"],
            }
        )
    return results


def project_graph(conn: sqlite3.Connection, permit_id: str) -> dict:
    """Return a JSON-ready ``{permit_id, nodes, edges}`` graph for a permit.

    The permit is the hub node; each entity is a node; each relationship is
    an edge carrying role, confidence and the ``uncertain`` flag (preserved,
    never dropped) plus its evidence document id.
    """
    permit = conn.execute(
        "SELECT id, title, applicant_name, status FROM permits WHERE id = ?",
        (permit_id,),
    ).fetchone()
    permit_label = permit_id
    permit_status = None
    if permit is not None:
        permit_label = permit[1] or permit[2] or permit_id
        permit_status = permit[3]
    permit_node_id = f"permit:{permit_id}"
    nodes: list[dict] = [
        {
            "id": permit_node_id,
            "type": "permit",
            "permit_id": permit_id,
            "label": permit_label,
            "status": permit_status,
        }
    ]
    edges: list[dict] = []
    seen_entities: set[int] = set()
    rows = conn.execute(
        """
        SELECT r.id, r.entity_id, e.name, e.kind, r.role, r.confidence,
               r.uncertain, r.evidence_document_id, r.note
        FROM relationships r
        JOIN entities e ON e.id = r.entity_id
        WHERE r.permit_id = ?
        ORDER BY r.role, e.name, r.id
        """,
        (permit_id,),
    ).fetchall()
    for row in rows:
        (rel_id, entity_id, name, kind, role, confidence, uncertain,
         evidence_document_id, note) = row
        entity_id = int(entity_id)
        if entity_id not in seen_entities:
            seen_entities.add(entity_id)
            nodes.append(
                {
                    "id": f"entity:{entity_id}",
                    "type": "entity",
                    "entity_id": entity_id,
                    "label": name,
                    "name": name,
                    "kind": kind,
                }
            )
        edges.append(
            {
                "id": int(rel_id),
                "source": permit_node_id,
                "target": f"entity:{entity_id}",
                "entity_id": entity_id,
                "entity_name": name,
                "kind": kind,
                "role": role,
                "confidence": float(confidence) if confidence is not None else None,
                "uncertain": bool(uncertain),
                "evidence_document_id": (
                    int(evidence_document_id)
                    if evidence_document_id is not None
                    else None
                ),
                "note": note or "",
            }
        )
    return {"permit_id": permit_id, "nodes": nodes, "edges": edges}
