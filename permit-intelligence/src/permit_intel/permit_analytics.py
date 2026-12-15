"""Permit-level analytics for ZQM Permit Intelligence (Phase 2, WS-C).

Watchlist loading, cross-sequence timelines, document-derived status
signals, and consultant-graph enrichment from already-local corpus
excerpts.  Honesty rules from CONTRACT.md:

* Everything here is derived from rows/text already in the local index
  (SQLite) or the local fixture excerpts -- no network access at all.
* Absence of a document (e.g. a Technical Staff Report) is phrased as
  absence *in the indexed corpus*, never as proof it does not exist.
* Status signals never assert a permit status the index does not
  state: each signal is labelled ``stated`` or ``inferred`` and carries
  a confidence, the evidence document ids, and a rationale.
* A fee receipt is never a substantive RAI response.
* Graph enrichment only links entities literally named in local text;
  weak patterns score below 0.7 and are stored ``uncertain=1`` by
  ``graph.add_relationship``.  A role with no named entity is skipped
  and counted as unnamed -- never invented.
* Demo rows stay labelled demo.

Stdlib only.  Tables are owned by WS1 (``db.py``); the graph tables and
write APIs are owned by WS3 (``graph.py``, imported read-only here).
License: UNDECIDED.
"""

from __future__ import annotations

import html
import json
import re
import sqlite3
from pathlib import Path

from . import graph
from .db import now_iso

__all__ = [
    "DEFAULT_WATCHLIST_PATH",
    "TSR_CAVEAT",
    "load_watchlist",
    "sequence_timeline",
    "status_signals",
    "enrich_graph_from_fixtures",
    "render_sequence_timeline",
]

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WATCHLIST_PATH = _PROJECT_ROOT / "config" / "watchlist.json"
_DEFAULT_FIXTURE_DIR = _PROJECT_ROOT / "data" / "fixtures"

#: Required phrasing for TSR (and similar) absence.
TSR_CAVEAT = (
    "Absence here means no such document is present in the indexed "
    "corpus; it is not proof that the document does not exist or was "
    "never posted elsewhere."
)

_RESPONSE_CLASSIFICATIONS = ("substantive_response", "partial_response")


# --------------------------------------------------------------------------
# Watchlist
# --------------------------------------------------------------------------

def load_watchlist(path: str | Path | None = None) -> list[dict]:
    """Load and validate the named-explicitly watchlist.

    Default path is ``config/watchlist.json`` relative to the project
    root.  Returns a list of ``{"agency", "permit_no", "sequences"
    (list of str), "application_ids", "enabled", "label"}`` dicts.
    Sequences must be named explicitly where the district is
    sequence-addressed (SJRWMD/NWFWMD, and SRWMD unless permit_no is
    a full reference embedding its sequence); SFWMD/SWFWMD entries
    name a permit/application instead. Sequence enumeration is
    unverified everywhere -- see districts.py and the comment field
    in the shipped watchlist file. ``enabled: false`` entries load
    but are skipped loudly at collection time.

    Raises ``ValueError`` with a clear message on a missing file,
    malformed JSON, or any malformed entry.
    """
    watchlist_path = Path(path) if path is not None else DEFAULT_WATCHLIST_PATH
    if not watchlist_path.is_file():
        raise ValueError(f"watchlist file not found: {watchlist_path}")
    try:
        raw = json.loads(watchlist_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(
            f"watchlist file unreadable: {watchlist_path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"watchlist file is not valid JSON: {watchlist_path}: {exc}"
        ) from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("watchlist"), list):
        raise ValueError(
            "watchlist must be a JSON object with a 'watchlist' list, "
            f"got {type(raw).__name__} in {watchlist_path}")
    entries: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for index, entry in enumerate(raw["watchlist"]):
        where = f"watchlist entry {index} in {watchlist_path}"
        if not isinstance(entry, dict):
            raise ValueError(f"{where}: must be an object, got "
                             f"{type(entry).__name__}")
        agency = entry.get("agency")
        if not isinstance(agency, str) or not agency.strip():
            raise ValueError(f"{where}: 'agency' must be a non-empty string")
        permit_no = entry.get("permit_no")
        if isinstance(permit_no, int):
            permit_no = str(permit_no)
        if not isinstance(permit_no, str) or not permit_no.strip():
            raise ValueError(
                f"{where}: 'permit_no' must be a non-empty string")
        label = entry.get("label")
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"{where}: 'label' must be a non-empty string")
        sequences = entry.get("sequences", [])
        if not isinstance(sequences, list):
            raise ValueError(
                f"{where}: 'sequences' must be a list of explicitly "
                "named sequence strings (sequence enumeration is "
                "unverified; name each sequence)")
        agency_key = agency.strip().upper()
        if not sequences and agency_key not in ("SFWMD", "SWFWMD"):
            # SRWMD full references embed the sequence.
            if not (agency_key == "SRWMD"
                    and permit_no.strip().count("-") >= 3):
                raise ValueError(
                    f"{where}: 'sequences' must be a non-empty list "
                    "of explicitly named sequence strings for "
                    f"{agency_key} (sequence enumeration is "
                    "unverified; name each sequence)")
        normalized_sequences: list[str] = []
        for sequence in sequences:
            if isinstance(sequence, int):
                sequence = str(sequence)
            if not isinstance(sequence, str) or not sequence.strip():
                raise ValueError(
                    f"{where}: each sequence must be a non-empty string, "
                    f"got {sequence!r}")
            sequence = sequence.strip()
            if sequence not in normalized_sequences:
                normalized_sequences.append(sequence)
        key = (agency.strip(), permit_no.strip())
        if key in seen:
            raise ValueError(
                f"{where}: duplicate watchlist entry for "
                f"{key[0]} permit {key[1]}")
        seen.add(key)
        app_ids = entry.get("application_ids", [])
        if isinstance(app_ids, (str, int)):
            app_ids = [app_ids]
        if not isinstance(app_ids, list) or any(
                not str(a).strip() for a in app_ids):
            raise ValueError(
                f"{where}: 'application_ids' must be a list of "
                "non-empty application ID strings")
        enabled = entry.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError(f"{where}: 'enabled' must be a boolean")
        entries.append({
            "agency": agency.strip().upper(),
            "permit_no": permit_no.strip(),
            "sequences": normalized_sequences,
            "application_ids": [str(a).strip() for a in app_ids],
            "enabled": enabled,
            "label": label.strip(),
        })
    return entries


# --------------------------------------------------------------------------
# Shared row helpers
# --------------------------------------------------------------------------

def _rows(conn: sqlite3.Connection, sql: str, params: tuple) -> list[dict]:
    cursor = conn.execute(sql, params)
    columns = [d[0] for d in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _doc_ref(doc: dict) -> dict:
    return {
        "id": int(doc["id"]),
        "title": doc.get("title"),
        "classification": doc.get("classification") or "unknown",
        "published_at": doc.get("published_at"),
        "is_demo": bool(doc.get("is_demo")),
    }


def _doc_sort_key(doc: dict) -> tuple[str, int]:
    """Chronological key from dates actually present (never invented)."""
    date = doc.get("published_at") or (doc.get("retrieved_at") or "")[:10]
    return (date or "", int(doc["id"]))


def _sequence_sort_key(sequence) -> tuple[int, str]:
    text = str(sequence or "")
    return (int(text), "") if text.isdigit() else (1 << 30, text)


# --------------------------------------------------------------------------
# Cross-sequence timeline
# --------------------------------------------------------------------------

def sequence_timeline(conn: sqlite3.Connection, permit_no) -> list[dict]:
    """Per-sequence summary across every sequence of one permit number.

    Derived only from indexed rows.  Each entry carries first/last
    document dates (``published_at`` values actually present; undated
    documents are counted, not dated by guesswork), document counts by
    classification, RAI letters, fee receipts, responses,
    permit-issued / TSR presence in the indexed corpus, and change
    events.  TSR absence carries :data:`TSR_CAVEAT`.  Returns ``[]``
    when the permit number is not in the index.
    """
    permits = _rows(
        conn,
        "SELECT * FROM permits WHERE permit_no = ?",
        (str(permit_no),),
    )
    permits.sort(key=lambda p: _sequence_sort_key(p.get("sequence")))
    timeline: list[dict] = []
    for permit in permits:
        permit_id = permit["id"]
        documents = _rows(
            conn,
            "SELECT id, permit_id, title, classification, "
            "classification_confidence, published_at, retrieved_at, "
            "is_demo FROM documents WHERE permit_id = ? ORDER BY id",
            (permit_id,),
        )
        documents.sort(key=_doc_sort_key)
        by_classification: dict[str, int] = {}
        for doc in documents:
            classification = doc.get("classification") or "unknown"
            by_classification[classification] = (
                by_classification.get(classification, 0) + 1)
        dated = [d["published_at"] for d in documents if d.get("published_at")]
        change_events = _rows(
            conn,
            "SELECT id, document_id, kind, detail, detected_at "
            "FROM change_events WHERE permit_id = ? ORDER BY id",
            (permit_id,),
        )
        changes_by_kind: dict[str, int] = {}
        for event in change_events:
            kind = event.get("kind") or "unknown"
            changes_by_kind[kind] = changes_by_kind.get(kind, 0) + 1
        status_events = _rows(
            conn,
            "SELECT id, old_status, new_status, observed_at, "
            "source_document_id, note FROM status_events "
            "WHERE permit_id = ? ORDER BY id",
            (permit_id,),
        )

        def refs(classification: str) -> list[dict]:
            return [_doc_ref(d) for d in documents
                    if (d.get("classification") or "unknown") == classification]

        tsr_documents = refs("tsr")
        issued_documents = refs("permit_issued")
        substantive = refs("substantive_response")
        partial = refs("partial_response")
        timeline.append({
            "permit_id": permit_id,
            "agency": permit.get("agency"),
            "permit_no": str(permit.get("permit_no")),
            "sequence": (str(permit["sequence"])
                         if permit.get("sequence") is not None else None),
            "title": permit.get("title"),
            "applicant_name": permit.get("applicant_name"),
            "status": permit.get("status"),
            "county": permit.get("county"),
            "is_demo": bool(permit.get("is_demo")),
            "document_count": len(documents),
            "first_document_date": min(dated) if dated else None,
            "last_document_date": max(dated) if dated else None,
            "undated_document_count": len(documents) - len(dated),
            "documents_by_classification": dict(
                sorted(by_classification.items())),
            "documents": [_doc_ref(d) for d in documents],
            "rai_letters": refs("rai_letter"),
            "fee_receipts": refs("fee_receipt"),
            "responses": substantive + partial,
            "substantive_responses": substantive,
            "partial_responses": partial,
            "permit_issued": {
                "present_in_indexed_corpus": bool(issued_documents),
                "documents": issued_documents,
                "caveat": TSR_CAVEAT,
            },
            "tsr": {
                "present_in_indexed_corpus": bool(tsr_documents),
                "documents": tsr_documents,
                "caveat": TSR_CAVEAT,
            },
            "change_events": change_events,
            "change_event_count": len(change_events),
            "change_events_by_kind": dict(sorted(changes_by_kind.items())),
            "status_events": status_events,
            "caveat": TSR_CAVEAT,
        })
    return timeline


# --------------------------------------------------------------------------
# Status signals
# --------------------------------------------------------------------------

def status_signals(conn: sqlite3.Connection, permit_id: str) -> list[dict]:
    """Status signals derived only from document rows actually present.

    Every signal is ``{signal, kind: stated|inferred, confidence,
    evidence_document_ids, rationale, as_of}`` (plus a ``source`` note
    where one exists).  A status stored on the permit row is surfaced
    as ``stated`` with its source; everything else is labelled
    inference.  A fee receipt after an RAI letter produces an explicit
    "not a response" signal and never clears the awaiting-response
    inference.  Raises ``ValueError`` for an unknown permit id.
    """
    permits = _rows(conn, "SELECT * FROM permits WHERE id = ?", (permit_id,))
    if not permits:
        raise ValueError(f"unknown permit_id: {permit_id!r}")
    permit = permits[0]
    documents = _rows(
        conn,
        "SELECT id, title, classification, classification_confidence, "
        "published_at, retrieved_at, is_demo FROM documents "
        "WHERE permit_id = ? ORDER BY id",
        (permit_id,),
    )
    documents.sort(key=_doc_sort_key)
    demo_note = " (demo data)" if permit.get("is_demo") else ""
    dates = [d.get("published_at") for d in documents]
    dates = [d for d in dates if d]
    as_of = max(dates) if dates else (
        (permit.get("last_seen") or "")[:10] or now_iso()[:10])

    signals: list[dict] = []

    def add(signal, kind, confidence, evidence_ids, rationale, source=None):
        entry = {
            "signal": signal,
            "kind": kind,
            "confidence": round(float(confidence), 3),
            "evidence_document_ids": [int(i) for i in evidence_ids],
            "rationale": rationale,
            "as_of": as_of,
        }
        if source:
            entry["source"] = source
        signals.append(entry)

    # 1. Status the index itself states, with its source.
    if permit.get("status"):
        events = _rows(
            conn,
            "SELECT new_status, observed_at, source_document_id, note "
            "FROM status_events WHERE permit_id = ? AND new_status = ? "
            "ORDER BY id DESC LIMIT 1",
            (permit_id, permit["status"]),
        )
        evidence = []
        source = f"permits.status in the local index{demo_note}"
        if permit.get("source_url"):
            source += f"; permit source_url: {permit['source_url']}"
        if events:
            event = events[0]
            if event.get("source_document_id") is not None:
                evidence = [event["source_document_id"]]
            source += (f"; latest matching status_event observed_at="
                       f"{event.get('observed_at')}")
            if event.get("note"):
                source += f"; note: {event['note']}"
        add(
            f"permit status stated in index: {permit['status']}",
            "stated", 1.0, evidence,
            "Surfaced exactly as stored on the permit row; not inferred "
            f"from documents{demo_note}.",
            source=source,
        )

    def docs_of(classification: str) -> list[dict]:
        return [d for d in documents
                if (d.get("classification") or "unknown") == classification]

    # 2. Permit-issued / TSR documents actually present (stated), or
    #    their absence in the corpus (inferred, caveated).
    for classification, label in (("permit_issued", "permit-issued"),
                                  ("tsr", "Technical Staff Report (TSR)")):
        found = docs_of(classification)
        if found:
            confidence = min(
                (d.get("classification_confidence") or 0.9) for d in found)
            add(
                f"{label} document present in indexed corpus",
                "stated", confidence, [d["id"] for d in found],
                f"{len(found)} document row(s) classified "
                f"'{classification}' are present for this permit"
                f"{demo_note}; classification confidence is carried "
                "through, not upgraded.",
            )
        elif classification == "tsr":
            add(
                "no TSR document in indexed corpus",
                "inferred", 0.6, [],
                TSR_CAVEAT + f" Corpus checked{demo_note}: "
                f"{len(documents)} document row(s) for this permit.",
            )

    # 3. RAI / response relationship, from document rows only.
    rai_letters = docs_of("rai_letter")
    if not rai_letters:
        add(
            "no RAI letter in indexed corpus",
            "inferred", 0.6, [],
            "No document row classified 'rai_letter' is present for "
            f"this permit{demo_note}. " + TSR_CAVEAT,
        )
    else:
        latest_rai = rai_letters[-1]
        after = [d for d in documents
                 if _doc_sort_key(d) > _doc_sort_key(latest_rai)]
        substantive_after = [d for d in after if d.get("classification")
                             == "substantive_response"]
        partial_after = [d for d in after if d.get("classification")
                         == "partial_response"]
        fees_after = [d for d in after if d.get("classification")
                      == "fee_receipt"]
        extensions_after = [d for d in after if d.get("classification")
                            == "extension_request"]
        if fees_after:
            add(
                "fee receipt after RAI letter is not a substantive "
                "response",
                "inferred", 0.95,
                [latest_rai["id"]] + [d["id"] for d in fees_after],
                "Fee receipt document(s) postdate the latest RAI letter "
                "in the indexed corpus. A fee receipt evidences payment "
                "only; it never counts as a substantive (or partial) "
                "RAI response and does not clear any awaiting-response "
                "inference.",
            )
        if substantive_after:
            add(
                "substantive response present after latest RAI letter "
                "in indexed corpus",
                "inferred", 0.8,
                [latest_rai["id"]] + [d["id"] for d in substantive_after],
                "A document classified 'substantive_response' postdates "
                "the latest RAI letter. Whether it resolves the RAI "
                "items is a reconciliation question, not asserted here.",
            )
        else:
            rationale = (
                "Latest RAI letter in the indexed corpus has no later "
                "document classified 'substantive_response'"
                f"{demo_note}. Inference from document rows only; the "
                "index does not itself state this status.")
            if partial_after:
                rationale += (
                    " A partial response is present after the RAI "
                    "letter, so the response on record is at most "
                    "partial.")
            if fees_after:
                rationale += (
                    " Fee receipt(s) after the RAI letter are payment "
                    "evidence only and do not count as a response.")
            add(
                "awaiting substantive RAI response",
                "inferred", 0.75,
                [latest_rai["id"]]
                + [d["id"] for d in partial_after + fees_after],
                rationale,
            )
            if partial_after:
                add(
                    "partial response present after latest RAI letter "
                    "in indexed corpus",
                    "inferred", 0.75,
                    [latest_rai["id"]] + [d["id"] for d in partial_after],
                    "A document classified 'partial_response' postdates "
                    "the latest RAI letter; completeness is not asserted.",
                )
        if extensions_after:
            add(
                "extension request present after latest RAI letter in "
                "indexed corpus",
                "inferred", 0.75,
                [latest_rai["id"]] + [d["id"] for d in extensions_after],
                "A document classified 'extension_request' postdates "
                "the latest RAI letter; whether it was granted is not "
                "stated by these rows.",
            )
    return signals


# --------------------------------------------------------------------------
# Graph enrichment from local excerpts only
# --------------------------------------------------------------------------

#: Roles this enrichment looks for, in report order.
_ENRICH_ROLES = (
    "applicant", "engineer", "agent", "fee_payer",
    "environmental_consultant",
)

_ORG_WORDS = {
    "llc", "inc", "corp", "corporation", "company", "co", "engineering",
    "engineers", "consulting", "consultants", "group", "associates",
    "environmental", "university", "district", "department", "county",
    "properties", "partners", "solutions", "services", "construction",
    "holdings", "enterprises", "jbpro",
}
_AGENCY_WORDS = ("university", "district", "department", "county",
                 "city of", "town of", "state of", "commission",
                 "authority", "agency")
_REJECT_NAMES = {
    "", "n/a", "na", "none", "unknown", "see attached", "attached",
    "tbd", "same", "same as above", "the applicant", "applicant",
    "owner", "see application", "see form", "-", "--", "system generated",
}


def _clean_name(raw: str) -> str | None:
    """Trim a captured candidate; None if it does not look like a party."""
    name = (raw or "").strip(" \t\r\n\"'“”")
    name = re.split(r"\s+\(|\s+-\s+|\s+\|\s+", name, maxsplit=1)[0]
    name = name.rstrip(" ,;:")
    if name.endswith(".") and not re.search(
            r"\b(inc|co|corp|ltd|p\.e|p\.a|jr|sr)\.$", name, re.IGNORECASE):
        name = name[:-1].rstrip(" ,;:")
    name = re.sub(r"\s+", " ", name).strip()
    if len(name) < 3 or len(name) > 90:
        return None
    if name.lower() in _REJECT_NAMES:
        return None
    if not re.search(r"[A-Za-z]", name) or ":" in name or ")" in name:
        return None
    if name.lower().startswith(("the ", "this ", "see ")):
        return None
    if len(name.split()) > 9:
        return None
    # Street-address fragments are not parties.
    if re.match(r"^\d", name):
        return None
    return name


def _entity_from_contact_value(raw: str) -> tuple[str, str] | None:
    """Parse 'Person, Org, street address' contact values.

    Returns ``(entity_name, note_suffix)``: the organisation segment
    when one is named (the person is kept in the note), otherwise the
    first segment.  Address segments (starting with a digit) and
    city/state/zip tails are dropped.  Only segments literally present
    in the text are returned.
    """
    segments = [s.strip() for s in (raw or "").split(",")]
    if len(segments) >= 2 and segments[1].rstrip(".").lower() in (
            "jr", "sr", "ii", "iii", "iv"):
        segments = [f"{segments[0]}, {segments[1]}"] + segments[2:]
    segments = [s for s in segments if s and not re.match(r"^\d", s)]
    # Drop a trailing 'FL' / state-only segment and anything after an
    # address segment was removed that is just a place name tail is
    # hard to prove; keep it simple: consider the first two segments.
    if not segments:
        return None
    if len(segments) >= 2:
        second = _clean_name(segments[1])
        first = _clean_name(segments[0])
        if second and (set(re.findall(r"[a-z]+", second.lower()))
                       & _ORG_WORDS):
            note = f" (named contact: {first})" if first else ""
            return second, note
    first = _clean_name(segments[0])
    return (first, "") if first else None


def _infer_kind(name: str) -> str:
    lowered = name.lower()
    if any(word in lowered for word in _AGENCY_WORDS):
        return "agency"
    tokens = set(re.findall(r"[a-z]+", lowered))
    if tokens & _ORG_WORDS:
        return "firm"
    words = name.split()
    if 2 <= len(words) <= 4 and all(w[:1].isupper() for w in words):
        return "person"
    return "firm"


def _candidates_from_text(text: str, classification: str) -> list[dict]:
    """Role candidates literally named in one excerpt.

    Each candidate: ``{entity_name, role, confidence, note}``.
    Explicit labelled fields / application-form sections score
    >= 0.7; prose or signature patterns score < 0.7 and are therefore
    stored uncertain by graph.py -- flagged, never asserted.
    """
    found: list[dict] = []

    def add(name, role, confidence, note):
        cleaned = _clean_name(name) if name else None
        if cleaned:
            found.append({"entity_name": cleaned, "role": role,
                          "confidence": confidence, "note": note})

    # -- explicit labelled contact fields (fee-receipt style) --
    for role, label, display in (
            ("applicant", r"applicant", "Applicant"),
            ("agent", r"(?:authorized agent|agent)", "Agent"),
            ("engineer", r"(?:engineer of record|engineer)", "Engineer"),
            ("environmental_consultant", r"environmental consultant",
             "Environmental Consultant")):
        for match in re.finditer(
                rf"^\s*{label}\s*[:\-]\s*(.+?)\s*$", text,
                re.IGNORECASE | re.MULTILINE):
            parsed = _entity_from_contact_value(match.group(1))
            if parsed:
                name, suffix = parsed
                add(name, role, 0.88,
                    f"explicit '{display}:' field in local excerpt{suffix}")
    for match in re.finditer(
            r"^\s*(?:fee payer|fees? paid by|payment received from|"
            r"paid by|payer information)\s*[:\-]\s*(.+?)\s*$", text,
            re.IGNORECASE | re.MULTILINE):
        parsed = _entity_from_contact_value(match.group(1))
        if parsed:
            name, suffix = parsed
            add(name, "fee_payer", 0.86,
                f"explicit fee-payer field in local excerpt{suffix}")
    # ePermit account holder on a fee receipt: named, but being the
    # account holder is not proof of being the payer -> uncertain.
    for match in re.finditer(
            r"^\s*ePermit Account\s*[:\-]\s*(.+?)\s*$", text,
            re.IGNORECASE | re.MULTILINE):
        parsed = _entity_from_contact_value(match.group(1))
        if parsed:
            name, suffix = parsed
            add(name, "fee_payer", 0.55,
                "ePermit account named on fee receipt; account holder "
                f"is not asserted to be the payer -- uncertain{suffix}")

    # -- application-form party sections (Part 3 A/E/F/G) --
    section_roles = [
        (r"A\.\s+Applicant\b", "applicant", 0.90,
         "application form section A (Applicant) Company field"),
        (r"E\.\s+Registered Professional Consultant\b", "engineer", 0.65,
         "application form section E (Registered Professional "
         "Consultant) Company field; mapped to engineer as an "
         "inference -- uncertain"),
        (r"F\.\s+Environmental Consultant\b", "environmental_consultant",
         0.88, "application form section F (Environmental Consultant) "
         "Company field"),
        (r"G\.\s+Agent Authorized to Secure Permit\b", "agent", 0.88,
         "application form section G (Agent Authorized to Secure "
         "Permit) Company field"),
    ]
    for header, role, confidence, note in section_roles:
        for match in re.finditer(header, text):
            window = text[match.end():match.end() + 700]
            # Stop at the next lettered party section.
            window = re.split(r"\n\s*[A-H]\.\s+[A-Z]", window,
                              maxsplit=1)[0]
            company = re.search(r"Company:[ \t]*([^\n]*)", window)
            if company and company.group(1).strip():
                add(company.group(1), role, confidence, note)
                continue
            person = re.search(
                r"Name:\s*Last:\s*(\S+)\s+First:\s*(\S+)", window)
            if person:
                add(f"{person.group(2)} {person.group(1)}", role,
                    confidence, note.replace("Company", "Name"))
            # Blank section: no candidate; the role is counted unnamed
            # by the caller if nothing else names it.  Never invented.

    # -- RAI-letter applicant phrasing --
    for match in re.finditer(
            r"lists the applicant as\s+([A-Z][a-z]+ [A-Z][a-z]+)\s+with "
            r"the\s+([A-Z][A-Za-z ]+?)(?:;|\.|,|\n)", text):
        add(match.group(2), "applicant", 0.85,
            "RAI letter states the application form lists the applicant "
            f"as {match.group(1)} with this organisation")

    # -- engineering-report submitter (role inferred -> uncertain) --
    for match in re.finditer(
            r"^([A-Z][A-Za-z&., ]*?(?:Engineering|Engineers)"
            r"[A-Za-z&., ]*?)\s+\([A-Z]+\)\s+is pleased to submit",
            text, re.MULTILINE):
        add(match.group(1), "engineer", 0.65,
            "engineering firm submitting a report in the local "
            "excerpt; engineer role inferred -- uncertain")

    # -- weak prose / signature patterns: uncertain, never asserted --
    # Signature P.E. patterns only outside agency correspondence, so a
    # district reviewer's signature is not misread as the applicant's
    # engineer.
    if classification not in ("rai_letter", "administrative"):
        for match in re.finditer(
                r"\b([A-Z][a-z]+(?:\s+[A-Z]\.)?\s+[A-Z][a-z]+),\s*P\.E\.",
                text):
            add(match.group(1), "engineer", 0.60,
                "weak pattern 'Name, P.E.' signature -- uncertain")
    for role, pattern, note in (
            ("agent", r"\b(?i:submitted by)\s+([A-Z][^\n.;()]{2,80})",
             "weak pattern 'submitted by' -- uncertain"),
            ("unknown", r"\b(?i:prepared by)\s+([A-Z][^\n.;()]{2,80})",
             "weak pattern 'prepared by' (role unknown) -- uncertain")):
        for match in re.finditer(pattern, text):
            parsed = _entity_from_contact_value(match.group(1))
            if parsed:
                name, suffix = parsed
                # Prose captures must look like a party, not a clause.
                if len(name.split()) >= 2 or (
                        set(re.findall(r"[a-z]+", name.lower()))
                        & _ORG_WORDS):
                    add(name, role, 0.52, note + suffix)
    return found


def _local_corpus(conn: sqlite3.Connection, permit_id: str,
                  fixture_dir: Path) -> tuple[list[dict], int]:
    """(evidence_document_id|None, text, source) excerpts, local only.

    Sources: ``documents.text`` for the permit, the on-disk excerpt a
    document's ``local_path`` points at when text is empty, and the
    fixture manifest's files for this permit (mapped to a document row
    by title/local_path basename when one exists).  No other data.
    """
    corpus: list[dict] = []
    documents = _rows(
        conn,
        "SELECT id, title, classification, text, local_path FROM "
        "documents WHERE permit_id = ? ORDER BY id",
        (permit_id,),
    )
    by_title: dict[str, dict] = {}
    by_basename: dict[str, dict] = {}
    for doc in documents:
        if doc.get("title"):
            by_title[doc["title"]] = doc
        if doc.get("local_path"):
            by_basename[Path(doc["local_path"]).name] = doc
        text = doc.get("text") or ""
        source = f"documents.text #{doc['id']}"
        if not text.strip() and doc.get("local_path"):
            path = Path(doc["local_path"])
            if path.is_file():
                text = path.read_text(encoding="utf-8", errors="ignore")
                source = f"local excerpt {path.name} (document #{doc['id']})"
        if text.strip():
            corpus.append({
                "evidence_document_id": int(doc["id"]),
                "classification": doc.get("classification") or "unknown",
                "text": text,
                "source": source,
            })
    fixture_files = 0
    manifest_path = fixture_dir / "manifest.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(
                manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            manifest = {}
        covered = {c["evidence_document_id"] for c in corpus}
        for permit in manifest.get("permits", []):
            if permit.get("id") != permit_id:
                continue
            for doc in permit.get("documents", []):
                if not doc.get("file"):
                    continue
                path = fixture_dir / doc["file"]
                if not path.is_file():
                    continue
                fixture_files += 1
                match = (by_title.get(doc.get("title"))
                         or by_basename.get(Path(doc["file"]).name))
                evidence_id = int(match["id"]) if match else None
                if evidence_id is not None and evidence_id in covered:
                    continue  # same excerpt already scanned via the DB
                corpus.append({
                    "evidence_document_id": evidence_id,
                    "classification": doc.get("classification") or "unknown",
                    "text": path.read_text(encoding="utf-8",
                                            errors="ignore"),
                    "source": f"fixture excerpt {doc['file']}",
                })
                if evidence_id is not None:
                    covered.add(evidence_id)
    return corpus, fixture_files


def enrich_graph_from_fixtures(
        conn: sqlite3.Connection, permit_id: str,
        fixture_dir: str | Path | None = None) -> dict:
    """Enrich the consultant graph from already-local excerpts only.

    Scans ``documents.text`` plus the ``data/fixtures/`` excerpts for
    this permit (see :func:`_local_corpus`) for applicant / engineer /
    agent / fee-payer / environmental-consultant patterns and stores
    candidates through ``graph.add_relationship`` (confidence < 0.7
    is stored uncertain automatically).  Only entities literally
    named in the text are linked; a sought role with no named entity
    is skipped and counted in ``unnamed`` / ``unnamed_roles``.

    Idempotent: an existing permit/entity/role/evidence-document
    relationship is checked before insert and counted in ``skipped``,
    so a re-run adds nothing.  Returns counts plus the relationship
    detail.  Raises ``ValueError`` for an unknown permit id.
    """
    permits = _rows(conn, "SELECT id, is_demo FROM permits WHERE id = ?",
                    (permit_id,))
    if not permits:
        raise ValueError(f"unknown permit_id: {permit_id!r}")
    corpus, fixture_files = _local_corpus(
        conn, permit_id,
        Path(fixture_dir) if fixture_dir else _DEFAULT_FIXTURE_DIR)

    # Strongest candidate per (normalized name, role, evidence doc).
    best: dict[tuple[str, str, int | None], dict] = {}
    for excerpt in corpus:
        for candidate in _candidates_from_text(
                excerpt["text"], excerpt["classification"]):
            candidate = dict(candidate)
            candidate["evidence_document_id"] = (
                excerpt["evidence_document_id"])
            candidate["note"] = (
                f"extracted from {excerpt['source']}: "
                f"{candidate['note']}")
            if permits[0].get("is_demo"):
                candidate["note"] += " (demo data)"
            key = (graph.normalize_name(candidate["entity_name"]),
                   candidate["role"], candidate["evidence_document_id"])
            if key not in best or (
                    candidate["confidence"] > best[key]["confidence"]):
                best[key] = candidate

    existing = {
        (row["normalized_name"], row["role"], row["evidence_document_id"])
        for row in _rows(
            conn,
            "SELECT e.normalized_name, r.role, r.evidence_document_id "
            "FROM relationships r JOIN entities e ON e.id = r.entity_id "
            "WHERE r.permit_id = ?",
            (permit_id,),
        )
    }
    added = skipped = 0
    relationships: list[dict] = []
    for candidate in sorted(
            best.values(),
            key=lambda c: (c["role"], c["entity_name"],
                           c["evidence_document_id"] or 0)):
        key = (graph.normalize_name(candidate["entity_name"]),
               candidate["role"], candidate["evidence_document_id"])
        kind = _infer_kind(candidate["entity_name"])
        if key in existing:
            skipped += 1
            status = "skipped_existing"
            rel_id = None
        else:
            rel_id = graph.add_relationship(
                conn, permit_id, candidate["entity_name"], kind,
                candidate["role"], candidate["confidence"],
                evidence_document_id=candidate["evidence_document_id"],
                note=candidate["note"])
            existing.add(key)
            added += 1
            status = "added"
        relationships.append({
            "relationship_id": rel_id,
            "entity_name": candidate["entity_name"],
            "kind": kind,
            "role": candidate["role"],
            "confidence": candidate["confidence"],
            "uncertain": candidate["confidence"] < graph.UNCERTAIN_THRESHOLD,
            "evidence_document_id": candidate["evidence_document_id"],
            "note": candidate["note"],
            "status": status,
        })
    named_roles = {c["role"] for c in best.values()}
    unnamed_roles = [role for role in _ENRICH_ROLES
                     if role not in named_roles]
    return {
        "permit_id": permit_id,
        "is_demo": bool(permits[0].get("is_demo")),
        "added": added,
        "skipped": skipped,
        "unnamed": len(unnamed_roles),
        "unnamed_roles": unnamed_roles,
        "relationships": relationships,
        "entities": sorted({r["entity_name"] for r in relationships}),
        "documents_scanned": len(corpus),
        "fixture_files_seen": fixture_files,
        "note": (
            "Entities are only those literally named in already-local "
            "excerpts (documents.text + data/fixtures/); confidence "
            "< 0.7 is stored uncertain and never asserted. Roles with "
            "no named entity were skipped, not invented."),
    }


# --------------------------------------------------------------------------
# HTML rendering (fragment for the coordinator's dashboard wiring)
# --------------------------------------------------------------------------

def render_sequence_timeline(conn: sqlite3.Connection,
                             permit_no) -> str:
    """HTML fragment (inline styles, escaped) for one permit number."""
    esc = html.escape
    timeline = sequence_timeline(conn, permit_no)
    parts = [
        '<section style="font-family:system-ui,sans-serif;'
        'border:1px solid #ccc;border-radius:8px;padding:12px 16px;'
        'margin:12px 0">',
        f'<h2 style="margin:0 0 8px">Sequence timeline: permit '
        f'{esc(str(permit_no))}</h2>',
    ]
    if not timeline:
        parts.append(
            '<p style="margin:4px 0">No sequences for this permit '
            'number are present in the indexed corpus.</p>')
    for entry in timeline:
        demo = " (demo data)" if entry["is_demo"] else ""
        parts.append(
            f'<h3 style="margin:12px 0 4px">Sequence '
            f'{esc(str(entry["sequence"]))} &mdash; '
            f'{esc(str(entry["permit_id"]))}{esc(demo)}</h3>')
        if entry["title"]:
            parts.append(
                f'<p style="margin:2px 0">{esc(str(entry["title"]))}</p>')
        if entry["status"]:
            parts.append(
                '<p style="margin:2px 0">Status stated in index: '
                f'<strong>{esc(str(entry["status"]))}</strong></p>')
        dates = " to ".join(
            d for d in (entry["first_document_date"],
                        entry["last_document_date"]) if d) or "no dated documents"
        parts.append(
            f'<p style="margin:2px 0">{entry["document_count"]} '
            f'document(s) in indexed corpus, {esc(dates)}'
            + (f' ({entry["undated_document_count"]} undated)'
               if entry["undated_document_count"] else "")
            + f'; {entry["change_event_count"]} change event(s).</p>')
        if entry["documents_by_classification"]:
            counts = ", ".join(
                f"{esc(k)}: {v}"
                for k, v in entry["documents_by_classification"].items())
            parts.append(
                f'<p style="margin:2px 0">By classification: {counts}</p>')
        rows = []
        for label, refs in (
                ("RAI letters", entry["rai_letters"]),
                ("Fee receipts (payment only, never a response)",
                 entry["fee_receipts"]),
                ("Substantive responses", entry["substantive_responses"]),
                ("Partial responses", entry["partial_responses"])):
            rows.append((label, str(len(refs))))
        for label, key in (("Permit-issued document", "permit_issued"),
                           ("Technical Staff Report (TSR)", "tsr")):
            present = entry[key]["present_in_indexed_corpus"]
            rows.append((label, "present in indexed corpus" if present
                         else "not present in indexed corpus"))
        parts.append(
            '<table style="border-collapse:collapse;margin:6px 0">'
            + "".join(
                '<tr><td style="border:1px solid #ddd;padding:3px 8px">'
                f'{esc(label)}</td>'
                '<td style="border:1px solid #ddd;padding:3px 8px">'
                f'{esc(value)}</td></tr>'
                for label, value in rows)
            + "</table>")
    parts.append(
        f'<p style="margin:8px 0 0;color:#555;font-size:0.9em">'
        f'{esc(TSR_CAVEAT)}</p>')
    parts.append("</section>")
    return "\n".join(parts)
