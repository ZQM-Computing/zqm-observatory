"""RAI item extraction + reconciliation for ZQM Permit Intelligence (WS2).

APIs (per CONTRACT.md):
  extract_rai_items(document_id, permit_id, text) -> list[dict]
  store_rai_items(conn, items) -> list[ids]
  reconcile(conn, permit_id) -> list[dict]

Honesty notes
-------------
Extraction and reconciliation are **heuristics** (numbering/structure
parsing + keyword/discipline overlap), not an LLM and not human review.
Per-item / per-verdict confidence is a judgement band, capped below what
a human-verified match would carry, and ``verified_by`` on reconciliation
rows names the heuristic explicitly.  A strong keyword match moves an
item to ``responded`` at most -- never ``resolved``, which is reserved
for agency/human verification that the answer was accepted.

Absence is reported, not smoothed: when a permit has response-phase
documents (responses and/or fee receipts) and an item has no substantive
match, the item is marked ``unresolved_gap``.  Fee receipts produce
``fee_only`` verdicts and can never move an item to responded/resolved --
including documents whose stored classification wrongly claims to be a
response but whose body re-classifies as a fee receipt (defense in depth:
reconcile re-runs the classifier's fee gate on the body text).

Where an LLM extractor would slot in: behind ``extract_rai_items`` /
the scoring step of ``reconcile``, producing the same dict shapes with
its own confidence, still subject to the fee gate and to the rule that
only a human/agency acceptance can set ``resolved``.
"""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timedelta, timezone

from .classify import classify_document

# ------------------------------------------------------------ disciplines

# Order matters only for tie-breaking; scoring is by keyword hits.
DISCIPLINE_KEYWORDS = {
    "stormwater": (
        "stormwater", "basin", "discharge", "peak rate", "peak discharge",
        "attenuation", "icpr", "stage-storage", "stage storage", "culvert",
        "runoff", "impervious", "drainage", "outfall", "hydrograph",
        "detention", "retention pond", "treatment volume", "pond",
        "pre-development", "post-development", "predevelopment",
        "postdevelopment", "tailwater", "weir", "orifice",
    ),
    "wetlands/environmental": (
        "wetland", "umam", "mitigation", "delineation", "buffer",
        "surface water", "dredge", "fill", "environmental resource",
        "secondary impact", "cumulative impact", "wetland impact",
        "conservation easement", "preservation area",
    ),
    "water quality/nutrients": (
        "nutrient", "nitrogen", "phosphorus", "water quality", "tmdl",
        "bmap", "loading", "impaired", "pollutant", "treatment train",
        "denitrification", "septic", "ostds",
    ),
    "geotechnical/karst": (
        "geotechnical", "boring", "karst", "sinkhole", "limestone",
        "soil", "permeability", "infiltration test", "groundwater",
        "clay", "bedrock", "subsidence", "depression",
    ),
    "species/wildlife": (
        "species", "gopher tortoise", "wildlife", "habitat", "fwc",
        "listed species", "eagle", "scrub-jay", "scrub jay", "manatee",
        "burrow", "nesting", "protected species",
    ),
    "floodplain": (
        "floodplain", "flood zone", "fema", "base flood",
        "compensatory storage", "floodway", "flood elevation",
        "floodplain compensation", "100-year flood", "flood insurance",
    ),
    "operations & maintenance": (
        "operations and maintenance", "operation and maintenance", "o&m",
        "maintenance entity", "responsible entity", "inspection",
        "mowing", "maintenance plan", "operation phase",
    ),
    "legal/administrative": (
        "authorization", "authorized agent", "agent authorization",
        "signature", "notarized", "deed", "ownership", "legal description",
        "application form", "fee", "applicant name", "entity documents",
        "articles of incorporation", "section 62-", "rule 62-",
    ),
}

# Known deliverable noun phrases, longest/most specific first.
_DELIVERABLES = (
    "operations and maintenance plan", "operation and maintenance plan",
    "floodplain compensation calculations", "compensatory storage calculations",
    "nutrient loading analysis", "water quality calculations",
    "stormwater calculations", "revised stormwater calculations",
    "stage-storage table", "stage storage table", "umam assessment",
    "umam analysis", "wetland delineation", "mitigation plan",
    "geotechnical report", "geotechnical investigation",
    "listed species survey", "species survey", "gopher tortoise survey",
    "cross-sections", "cross sections", "cross-section",
    "revised plan sheets", "plan sheets", "construction plans",
    "authorization letter", "agent authorization", "legal description",
    "maintenance entity documents", "inspection report",
    "hydrograph", "calculations", "survey", "report", "plan",
    "table", "exhibit", "narrative", "analysis",
)
_DELIVERABLE_VERB_RE = re.compile(
    r"\b(?:provide|submit|include|revise|prepare|furnish|supply)\s+"
    r"(?:a|an|the|revised|updated|signed|sealed)?\s*"
    r"([a-z][a-z0-9 /&-]{3,70}?)(?=\s+(?:that|to|for|demonstrating|showing|"
    r"addressing|in accordance|pursuant)\b|[.;:]|$)",
    re.IGNORECASE,
)

# ------------------------------------------------------------ deadlines

_MONTHS = {m: i + 1 for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"))}
_DATE_LONG_RE = re.compile(
    r"\b(january|february|march|april|may|june|july|august|september|"
    r"october|november|december)\s+(\d{1,2})(?:st|nd|rd|th)?,\s*(\d{4})\b",
    re.IGNORECASE)
_DATE_ISO_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_DATE_SLASH_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")
_WITHIN_DAYS_RE = re.compile(
    r"\bwithin\s+(\d{1,3})\s+(?:calendar\s+)?days\b", re.IGNORECASE)
_DEADLINE_CUE_RE = re.compile(
    r"(?:no later than|respond by|response (?:is )?due|due (?:on|by)|"
    r"submit(?:ted)? by|deadline(?: is)?)\s*[:\-]?\s*"
    r"((?:january|february|march|april|may|june|july|august|september|"
    r"october|november|december)\s+\d{1,2}(?:st|nd|rd|th)?,\s*\d{4}|"
    r"\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})",
    re.IGNORECASE)


def _parse_date_str(s: str):
    s = s.strip()
    m = _DATE_LONG_RE.search(s)
    if m:
        try:
            return date(int(m.group(3)), _MONTHS[m.group(1).lower()],
                        int(m.group(2)))
        except ValueError:
            return None
    m = _DATE_ISO_RE.search(s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = _DATE_SLASH_RE.search(s)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            return None
    return None


def parse_deadline(text: str, letter_date: date | None = None):
    """Extract a response deadline from RAI text.

    Returns an ISO date string when an explicit date is cued as a
    deadline, or when "within N days" can be anchored to the letter
    date; the literal phrase (e.g. "within 90 days") when it cannot be
    anchored; or None when no deadline language is present.  A bare date
    with no deadline cue is NOT treated as a deadline.
    """
    if not text:
        return None
    m = _DEADLINE_CUE_RE.search(text)
    if m:
        d = _parse_date_str(m.group(1))
        if d:
            return d.isoformat()
    m = _WITHIN_DAYS_RE.search(text)
    if m:
        days = int(m.group(1))
        anchor = letter_date or _letter_date(text)
        if anchor:
            return (anchor + timedelta(days=days)).isoformat()
        return "within %d days" % days
    return None


def _letter_date(text: str):
    """First plausible letter date in the opening lines, else None."""
    head = "\n".join((text or "").splitlines()[:15])
    for rx in (_DATE_LONG_RE, _DATE_ISO_RE, _DATE_SLASH_RE):
        m = rx.search(head)
        if m:
            d = _parse_date_str(m.group(0))
            if d:
                return d
    return None


# ------------------------------------------------------------ extraction

_ITEM_START_RE = re.compile(
    r"^\s*(?:comment|item|question|rai item)?\s*\(?(\d{1,2})[.)]\s+(.*\S)\s*$",
    re.IGNORECASE)
_ITEM_COLON_RE = re.compile(
    r"^\s*(?:comment|item|question)\s+(\d{1,2})\s*[:\-]\s+(.*\S)\s*$",
    re.IGNORECASE)
_BULLET_RE = re.compile(r"^\s*[•\-\*]\s+(.*\S)\s*$")
_CLOSING_RE = re.compile(
    r"^\s*(sincerely|respectfully|if you have (any )?questions|"
    r"please contact|thank you for your|cc:|enclosures?:|attachments?:)",
    re.IGNORECASE)
_HEADING_HINTS = (
    ("stormwater", "stormwater"), ("drainage", "stormwater"),
    ("wetland", "wetlands/environmental"),
    ("environmental", "wetlands/environmental"),
    ("water quality", "water quality/nutrients"),
    ("nutrient", "water quality/nutrients"),
    ("geotechnical", "geotechnical/karst"), ("karst", "geotechnical/karst"),
    ("species", "species/wildlife"), ("wildlife", "species/wildlife"),
    ("floodplain", "floodplain"), ("flood", "floodplain"),
    ("operations", "operations & maintenance"),
    ("maintenance", "operations & maintenance"),
    ("administrative", "legal/administrative"),
    ("legal", "legal/administrative"), ("general", None),
)


def _discipline_for(text: str, heading_hint: str | None):
    low = text.lower()
    scores = {}
    for disc, kws in DISCIPLINE_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in low)
        if hits:
            scores[disc] = hits
    if heading_hint:
        scores[heading_hint] = scores.get(heading_hint, 0) + 2
    if not scores:
        return "general", 0
    best = max(scores.items(), key=lambda kv: kv[1])
    return best[0], best[1]


def _deliverable_for(text: str) -> str:
    low = text.lower()
    for phrase in _DELIVERABLES:
        if phrase in low:
            # Prefer a verb-anchored capture when it is more specific.
            m = _DELIVERABLE_VERB_RE.search(text)
            if m and len(m.group(1).strip()) > len(phrase) + 8:
                return m.group(1).strip().rstrip(",")
            return phrase
    m = _DELIVERABLE_VERB_RE.search(text)
    if m:
        cand = m.group(1).strip().rstrip(",")
        if 3 <= len(cand) <= 80:
            return cand
    return ""


def _is_heading(line: str):
    """Return (is_heading, discipline_hint) for short section headings."""
    s = line.strip().rstrip(":")
    if not s or len(s) > 60 or len(s.split()) > 7:
        return False, None
    if _ITEM_START_RE.match(line) or _BULLET_RE.match(line):
        return False, None
    low = s.lower()
    shouty = s.upper() == s and any(c.isalpha() for c in s)
    colon = line.strip().endswith(":")
    for key, disc in _HEADING_HINTS:
        if key in low and (shouty or colon or low == key):
            return True, disc
    if shouty and len(s.split()) <= 5:
        return True, None
    return False, None


def extract_rai_items(document_id, permit_id, text):
    """Parse numbered/bulleted RAI items out of a letter's text.

    Each item dict: permit_id, document_id (source link, always set),
    item_no, text, discipline, deliverable, deadline, status='open',
    confidence, method='heuristic'.  Returns [] when no item structure
    and no request sentences are found -- absence, not invention.
    """
    text = text or ""
    if not text.strip():
        return []
    global_deadline = parse_deadline(text)
    lines = text.splitlines()

    raw_items = []          # dicts with item_no, text parts, hint, kind
    current = None
    hint = None
    last_no = 0
    bullet_no = 0

    def flush():
        nonlocal current
        if current is not None:
            raw_items.append(current)
            current = None

    for line in lines:
        if _CLOSING_RE.match(line):
            flush()
            hint = None
            continue
        is_head, head_hint = _is_heading(line)
        if is_head:
            flush()
            hint = head_hint
            continue
        m = _ITEM_START_RE.match(line) or _ITEM_COLON_RE.match(line)
        if m:
            no = int(m.group(1))
            body = m.group(2).strip()
            # Sequence sanity: numbering is usually continuous across
            # discipline headings (1,2 under STORMWATER, 3,4 under
            # WETLANDS), but some letters restart at 1 per section.
            # Accept the first item, a restart at 1, or last+1/last+2
            # (a skipped number); reject stray rule cites / addresses.
            first = last_no == 0 and not raw_items and current is None
            restart = no == 1 and last_no >= 1
            sequential = last_no < no <= last_no + 2
            if (first or restart or sequential) and len(body) >= 15:
                flush()
                current = {"item_no": str(no), "parts": [body],
                           "hint": hint, "kind": "numbered"}
                last_no = no
                continue
        bm = _BULLET_RE.match(line)
        if bm and len(bm.group(1).strip()) >= 20:
            flush()
            bullet_no += 1
            current = {"item_no": "B%d" % bullet_no,
                       "parts": [bm.group(1).strip()],
                       "hint": hint, "kind": "bulleted"}
            continue
        if current is not None and line.strip():
            current["parts"].append(line.strip())
    flush()

    # Fallback: no list structure -- harvest explicit request sentences
    # at low confidence rather than inventing items from prose.
    if not raw_items:
        sentences = re.split(r"(?<=[.!?])\s+", " ".join(text.split()))
        for sent in sentences:
            if re.search(r"\bplease\s+(provide|submit|revise|clarify|"
                         r"demonstrate|address|include)\b", sent, re.I) \
                    and len(sent) >= 30:
                raw_items.append({
                    "item_no": str(len(raw_items) + 1),
                    "parts": [sent.strip()], "hint": None,
                    "kind": "sentence"})

    items = []
    for raw in raw_items:
        body = " ".join(raw["parts"])
        body = re.sub(r"\s+", " ", body).strip()
        if len(body) < 15:
            continue
        discipline, disc_hits = _discipline_for(body, raw["hint"])
        deliverable = _deliverable_for(body)
        item_deadline = parse_deadline(body) or global_deadline
        conf = 0.55
        if raw["kind"] == "numbered":
            conf += 0.15
        elif raw["kind"] == "bulleted":
            conf += 0.05
        else:
            conf -= 0.10
        if disc_hits >= 2:
            conf += 0.08
        elif disc_hits == 1:
            conf += 0.04
        if deliverable:
            conf += 0.05
        if len(body) >= 120:
            conf += 0.04
        if re.search(r"\b(please|provide|submit|revise|demonstrate|"
                     r"clarify)\b", body, re.I):
            conf += 0.04
        items.append({
            "permit_id": permit_id,
            "document_id": document_id,
            "item_no": raw["item_no"],
            "text": body,
            "discipline": discipline,
            "deliverable": deliverable,
            "deadline": item_deadline,
            "status": "open",
            "confidence": round(min(conf, 0.92), 2),
            "method": "heuristic",
        })
    return items


def _insert_with_id(conn, table, columns, values, preferred_id=None):
    """Insert honoring the table's id type (INTEGER PK in the contract
    schema; TEXT in some test fixtures). Returns the row id."""
    id_type = ""
    for col in conn.execute(f"PRAGMA table_info({table})"):
        if col[1] == "id":
            id_type = (col[2] or "").upper()
    cols = ", ".join(columns)
    marks = ", ".join("?" for _ in columns)
    if "INT" in id_type:
        cur = conn.execute(
            f"INSERT INTO {table} ({cols}) VALUES ({marks})", values)
        return cur.lastrowid
    row_id = preferred_id or uuid.uuid4().hex
    conn.execute(
        f"INSERT INTO {table} (id, {cols}) VALUES (?, {marks})",
        (row_id, *values))
    return row_id


def store_rai_items(conn, items):
    """Insert extracted items; idempotent on (document_id, item_no, text).

    Returns the list of rai_items ids in input order.
    """
    ids = []
    for item in items:
        existing = conn.execute(
            "SELECT id FROM rai_items WHERE document_id = ? AND item_no = ?"
            " AND text = ?",
            (item["document_id"], item["item_no"], item["text"]),
        ).fetchone()
        if existing:
            ids.append(existing[0])
            continue
        if item.get("document_id") is None:
            raise ValueError(
                "RAI item requires a source document_id; orphans are "
                "not stored")
        src = conn.execute(
            "SELECT is_demo FROM documents WHERE id = ?",
            (item["document_id"],)).fetchone()
        is_demo = int(src[0]) if src else int(item.get("is_demo") or 0)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(rai_items)")}
        columns = ["permit_id", "document_id", "item_no", "text",
                   "discipline", "deliverable", "deadline", "status",
                   "confidence"]
        values = [item["permit_id"], item["document_id"], item["item_no"],
                  item["text"], item.get("discipline"),
                  item.get("deliverable") or None, item.get("deadline"),
                  item.get("status") or "open", item.get("confidence")]
        if "is_demo" in cols:
            columns.append("is_demo")
            values.append(is_demo)
        item_id = _insert_with_id(
            conn, "rai_items", columns, tuple(values),
            preferred_id=item.get("id"))
        ids.append(item_id)
    conn.commit()
    return ids


# ------------------------------------------------------------ reconcile

_STOPWORDS = frozenset(
    "the a an and or of to in for on with by from as at is are be been "
    "please provide submit revised update updated include demonstrate "
    "that this these those it its will shall should must may can "
    "application applicant district permit project proposed provide "
    "information additional following accordance pursuant section rule "
    "chapter florida".split())
_TOKEN_RE = re.compile(r"[a-z][a-z0-9&/-]{2,}")


def _tokens(text: str) -> set:
    out = set()
    for tok in _TOKEN_RE.findall((text or "").lower()):
        tok = tok.strip("-/")
        if tok in _STOPWORDS or len(tok) < 3:
            continue
        # crude stem: plurals / verb endings, enough for overlap scoring
        for suf in ("ing", "ed", "es", "s"):
            if tok.endswith(suf) and len(tok) - len(suf) >= 4:
                tok = tok[: -len(suf)]
                break
        out.add(tok)
    return out


def _match_score(item: dict, doc_title: str, doc_text: str):
    """Keyword/discipline overlap score in [0, 1] plus rationale parts."""
    item_tokens = _tokens(
        "%s %s %s" % (item.get("text") or "", item.get("discipline") or "",
                       item.get("deliverable") or ""))
    doc_tokens = _tokens("%s %s" % (doc_title or "", doc_text or ""))
    if not item_tokens:
        return 0.0, []
    overlap = item_tokens & doc_tokens
    coverage = len(overlap) / len(item_tokens)
    reasons = ["keyword coverage %.0f%% (%d/%d item terms)"
               % (100 * coverage, len(overlap), len(item_tokens))]

    score = coverage
    # Explicit item reference ("Response to Comment 3") is strong evidence.
    ref_re = re.compile(
        r"\b(?:comment|item|question|rai)\s*#?\s*%s\b"
        % re.escape(str(item.get("item_no") or "")), re.IGNORECASE)
    if item.get("item_no") and ref_re.search(
            "%s %s" % (doc_title or "", doc_text or "")):
        score += 0.35
        reasons.append("document explicitly references item %s"
                       % item["item_no"])
    # Discipline vocabulary present in the response.
    disc = item.get("discipline") or ""
    disc_kws = DISCIPLINE_KEYWORDS.get(disc, ())
    low = (doc_text or "").lower()
    disc_hits = [kw for kw in disc_kws if kw in low]
    if disc_hits:
        score += min(0.20, 0.05 * len(disc_hits))
        reasons.append("discipline (%s) terms present: %s"
                       % (disc, ", ".join(disc_hits[:4])))
    # Deliverable named in the response.
    deliverable = (item.get("deliverable") or "").lower()
    if deliverable and len(deliverable) > 4 and deliverable in low:
        score += 0.15
        reasons.append("requested deliverable named: %s" % deliverable)
    return min(score, 1.0), reasons


def reconcile(conn, permit_id):
    """Match response documents to RAI items for one permit.

    Writes reconciliations rows, updates rai_items.status, and returns
    the reconciliation dicts written (or already present) this run.
    Fee receipts get verdict ``fee_only`` and never advance an item.
    Items with response-phase documents present but no substantive match
    become ``unresolved_gap``; with no response-phase documents at all
    they stay ``open``.  ``resolved`` is never set here.
    """
    now = datetime.now(timezone.utc).isoformat()
    items = [dict(r) for r in conn.execute(
        "SELECT * FROM rai_items WHERE permit_id = ?", (permit_id,))]
    docs = [dict(r) for r in conn.execute(
        "SELECT * FROM documents WHERE permit_id = ?", (permit_id,))]
    if not items:
        return []

    source_doc_ids = {it["document_id"] for it in items}
    fee_docs, response_docs = [], []
    for doc in docs:
        if doc["id"] in source_doc_ids:
            continue
        stored = doc.get("classification")
        # Defense in depth: re-run the fee gate on the body.  A document
        # stored as a "response" whose body is a receipt is a fee receipt.
        reclass, _conf, _reasons = classify_document(
            doc.get("title") or "", doc.get("text") or "")
        if stored == "fee_receipt" or reclass == "fee_receipt":
            fee_docs.append(doc)
        elif stored in ("substantive_response", "partial_response",
                        "plans") or (
                # Only truly unclassified docs get reclassification
                # promotion. A deliberate stored label ("other",
                # "administrative", ...) wins over the heuristic —
                # e.g. a hearing petition that mentions every RAI
                # topic must not close items as a "response".
                stored in (None, "", "unknown")
                and reclass in ("substantive_response",
                                "partial_response", "plans")):
            doc["_effective_class"] = (
                stored if stored in ("substantive_response",
                                     "partial_response", "plans")
                else reclass)
            response_docs.append(doc)
        # rai_letter / tsr / permit_issued / extension_request /
        # administrative documents do not answer items.

    results = []

    def record(item, doc, verdict, rationale, confidence):
        existing = conn.execute(
            "SELECT id FROM reconciliations WHERE rai_item_id = ?"
            " AND document_id = ? AND verdict = ?",
            (item["id"], doc["id"], verdict)).fetchone()
        if existing:
            rec_id = existing[0]
        else:
            rec_id = _insert_with_id(
                conn, "reconciliations",
                ["rai_item_id", "document_id", "verdict", "rationale",
                 "confidence", "verified_by", "verified_at"],
                (item["id"], doc["id"], verdict, rationale, confidence,
                 "heuristic:permit_intel.rai.reconcile", now))
        results.append({
            "id": rec_id, "rai_item_id": item["id"],
            "document_id": doc["id"], "verdict": verdict,
            "rationale": rationale, "confidence": confidence,
            "verified_by": "heuristic:permit_intel.rai.reconcile",
            "verified_at": now,
        })

    response_phase = bool(response_docs or fee_docs)
    for item in items:
        if item.get("status") == "resolved":
            continue  # human/agency-verified; heuristic never touches it
        best = None  # (score, doc, reasons)
        for doc in response_docs:
            score, why = _match_score(item, doc.get("title"),
                                      doc.get("text"))
            if best is None or score > best[0]:
                best = (score, doc, why)

        addressed = False
        if best and best[0] >= 0.30:
            score, doc, why = best
            eff = doc["_effective_class"]
            if eff == "partial_response" or score < 0.55:
                verdict = "partially_addresses"
                new_status = "partially_responded"
                conf = round(min(0.45 + 0.4 * score, 0.80), 2)
                why = why + [
                    "verdict capped at partially_addresses: %s"
                    % ("document is a partial response"
                       if eff == "partial_response"
                       else "overlap is moderate, not conclusive")]
            else:
                verdict = "addresses"
                new_status = "responded"
                conf = round(min(0.50 + 0.4 * score, 0.85), 2)
                why = why + ["status set to responded, not resolved: "
                             "resolution requires agency/human acceptance"]
            record(item, doc, verdict,
                   "Heuristic match: " + "; ".join(why), conf)
            # Never downgrade a previously responded item.
            if item.get("status") != "responded" or \
                    new_status == "responded":
                conn.execute(
                    "UPDATE rai_items SET status = ? WHERE id = ?",
                    (new_status, item["id"]))
                item["status"] = new_status
            addressed = True
        elif best and response_docs:
            score, doc, why = best
            record(item, doc, "does_not_address",
                   "Heuristic: best response document overlap too low "
                   "(score %.2f); %s" % (score, "; ".join(why)),
                   round(min(0.40 + 0.3 * (1 - score), 0.75), 2))

        if not addressed:
            for doc in fee_docs:
                record(item, doc, "fee_only",
                       "Fee receipt document; payment does not address "
                       "the technical item and cannot advance its status.",
                       0.90)
            if response_phase and item.get("status") in (
                    "open", "unresolved_gap", None):
                conn.execute(
                    "UPDATE rai_items SET status = 'unresolved_gap'"
                    " WHERE id = ?", (item["id"],))
                item["status"] = "unresolved_gap"
            # No response-phase documents yet: item simply stays open.

    conn.commit()
    return results
