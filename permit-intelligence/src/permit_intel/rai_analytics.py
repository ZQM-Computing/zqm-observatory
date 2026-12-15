"""RAI aging / deadline / extraction-quality analytics (Phase 2, WS-B).

APIs
----
  rai_aging(conn, permit_id=None, as_of=None) -> dict
  deadline_report(conn, permit_id=None, as_of=None) -> list[dict]
  render_rai_timeline(conn, permit_id, as_of=None) -> str  (HTML fragment)
  extraction_quality_report(conn, permit_id) -> dict
  render_extraction_quality_markdown(report) -> str
  extraction_quality_markdown(conn, permit_id) -> str  (convenience)

Honesty notes (caveats travel with the numbers)
----------------------------------------------
* **Aging basis.** ``days_open`` is measured from the *source RAI
  document's* date: ``documents.published_at`` when present, otherwise
  ``documents.retrieved_at``, otherwise unknown (``days_open is None``).
  The basis used is reported per item (``source_date_basis``).
  ``published_at`` is the stored document/manifest date -- it is not
  independently verified to be the letter's signing date.
  ``retrieved_at`` is when this system ingested the document, so aging
  from it *understates* how long the item has really been open.
  There is no per-item "opened at" or "closed at" timestamp in the
  schema, so ``days_open`` means "days since the source letter (as
  dated above) as of ``as_of``" -- for a responded/resolved item it is
  NOT a time-to-response measurement.
* **Deadlines.** An item with no stored deadline is labelled
  "no deadline extracted" -- that is an absence of *extraction*, not
  evidence that no deadline exists.  A stored deadline that is an
  unanchored phrase (e.g. ``"within 90 days"``, which ``rai.py`` emits
  when it cannot anchor the phrase to a letter date) is reported as
  such and is never treated as a computable date.
* **Overdue** means: a parseable deadline date strictly before
  ``as_of`` AND the item is still in an unresolved status
  (``open`` / ``partially_responded`` / ``unresolved_gap``).  For
  ``responded``/``resolved`` items the schema records no response
  date, so timeliness cannot be verified either way; they are flagged
  ``deadline_passed_status_responded`` rather than overdue.
* **Confidence** values are heuristic judgement bands from
  ``rai.py``/``classify.py``, not measured probabilities.  The bands
  used here are defined in ``CONFIDENCE_BANDS`` and in
  ``docs/RAI_TAXONOMY.md``.
* Fee receipts never advance an item (see ``rai.reconcile``); a
  ``fee_only`` verdict is surfaced verbatim wherever verdicts appear.

LLM slot-ins are stubs only (see ``docs/RAI_TAXONOMY.md``): nothing in
this module calls a model, local or otherwise.
"""

from __future__ import annotations

import html
import re
import statistics
from collections import Counter, defaultdict
from datetime import date, datetime, timezone

__all__ = [
    "AGING_BUCKETS",
    "CONFIDENCE_BANDS",
    "NO_DEADLINE_LABEL",
    "UNRESOLVED_STATUSES",
    "deadline_report",
    "extraction_quality_markdown",
    "extraction_quality_report",
    "llm_extract_rai_items_stub",
    "llm_reconcile_scoring_stub",
    "rai_aging",
    "render_extraction_quality_markdown",
    "render_rai_timeline",
]

#: Aging buckets.  ``"90+"`` means strictly more than 90 days (91+), so
#: the buckets never overlap; ``"unknown"`` = no usable source date and
#: ``"future_dated"`` = source date after ``as_of`` (a data problem,
#: surfaced rather than silently bucketed as 0-30).
AGING_BUCKETS = ("0-30", "31-60", "61-90", "90+", "unknown", "future_dated")

UNRESOLVED_STATUSES = ("open", "partially_responded", "unresolved_gap")

NO_DEADLINE_LABEL = (
    "no deadline extracted "
    "(absence of extraction, not absence of a deadline)")

#: Heuristic judgement bands for extraction confidence.  These are
#: triage labels over the score ``rai.py`` assigns (base 0.55, capped
#: at 0.92); they are NOT probabilities that an item is correct.
CONFIDENCE_BANDS = (
    ("low (<0.60)", 0.0, 0.60),
    ("moderate (0.60-<0.75)", 0.60, 0.75),
    ("higher (0.75-<0.90)", 0.75, 0.90),
    ("highest heuristic band (>=0.90)", 0.90, float("inf")),
)

_MONTHS = {m: i + 1 for i, m in enumerate(
    ("january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"))}
_DATE_LONG_RE = re.compile(
    r"\b(january|february|march|april|may|june|july|august|september|"
    r"october|november|december)\s+(\d{1,2})(?:st|nd|rd|th)?,\s*(\d{4})\b",
    re.IGNORECASE)
_DATE_ISO_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")
_DATE_SLASH_RE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})$")


# ------------------------------------------------------------------ dates

def _coerce_as_of(as_of) -> date:
    """Accept None (-> today, UTC), date, datetime, or ISO-ish string."""
    if as_of is None:
        return datetime.now(timezone.utc).date()
    if isinstance(as_of, datetime):
        return as_of.date()
    if isinstance(as_of, date):
        return as_of
    parsed = _parse_date(as_of)
    if parsed is None:
        raise ValueError("unparseable as_of value: %r" % (as_of,))
    return parsed


def _parse_date(value):
    """Parse a stored date/datetime string to ``date`` or return None.

    Handles ISO dates and datetimes (``2025-09-17``,
    ``2026-12-14T04:33:06+00:00``), ``MM/DD/YYYY`` and
    ``Month D, YYYY``.  Anything else (including unanchored phrases
    like ``"within 90 days"``) returns None -- never guessed.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    s = str(value).strip()
    if not s:
        return None
    m = _DATE_ISO_RE.match(s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = _DATE_SLASH_RE.match(s)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        except ValueError:
            return None
    m = _DATE_LONG_RE.search(s)
    if m:
        try:
            return date(int(m.group(3)), _MONTHS[m.group(1).lower()],
                        int(m.group(2)))
        except ValueError:
            return None
    return None


def _bucket(days_open):
    if days_open is None:
        return "unknown"
    if days_open < 0:
        return "future_dated"
    if days_open <= 30:
        return "0-30"
    if days_open <= 60:
        return "31-60"
    if days_open <= 90:
        return "61-90"
    return "90+"


# ------------------------------------------------------------------ loading

def _rows(conn, sql, params=()):
    cur = conn.execute(sql, params)
    cols = [d[0] for d in cur.description]
    out = []
    for row in cur.fetchall():
        if hasattr(row, "keys"):
            out.append({k: row[k] for k in row.keys()})
        else:
            out.append(dict(zip(cols, row)))
    return out


def _load_items(conn, permit_id=None):
    """RAI items joined to their source document (LEFT JOIN so orphans
    stay visible instead of being silently dropped)."""
    sql = (
        "SELECT i.id AS id, i.permit_id AS permit_id, "
        "i.document_id AS document_id, i.item_no AS item_no, "
        "i.text AS text, i.discipline AS discipline, "
        "i.deliverable AS deliverable, i.deadline AS deadline, "
        "i.status AS status, i.confidence AS confidence, "
        "d.id AS source_doc_id, d.title AS source_title, "
        "d.published_at AS source_published_at, "
        "d.retrieved_at AS source_retrieved_at, "
        "d.classification AS source_classification, "
        "d.permit_id AS source_permit_id, d.is_demo AS source_is_demo "
        "FROM rai_items i LEFT JOIN documents d ON d.id = i.document_id")
    params = ()
    if permit_id is not None:
        sql += " WHERE i.permit_id = ?"
        params = (permit_id,)
    sql += " ORDER BY i.permit_id, i.document_id, i.id"
    return _rows(conn, sql, params)


def _load_verdicts(conn, permit_id=None):
    sql = (
        "SELECT r.id AS id, r.rai_item_id AS rai_item_id, "
        "r.document_id AS document_id, r.verdict AS verdict, "
        "r.rationale AS rationale, r.confidence AS confidence, "
        "r.verified_by AS verified_by, r.verified_at AS verified_at, "
        "d.title AS document_title, d.classification AS document_class "
        "FROM reconciliations r "
        "JOIN rai_items i ON i.id = r.rai_item_id "
        "LEFT JOIN documents d ON d.id = r.document_id")
    params = ()
    if permit_id is not None:
        sql += " WHERE i.permit_id = ?"
        params = (permit_id,)
    sql += " ORDER BY r.id"
    return _rows(conn, sql, params)


def _permit_row(conn, permit_id):
    rows = _rows(conn, "SELECT * FROM permits WHERE id = ?", (permit_id,))
    return rows[0] if rows else None


def _enrich(item, as_of):
    """Add aging + deadline fields to one raw item row (new dict)."""
    out = dict(item)
    published = _parse_date(item.get("source_published_at"))
    retrieved = _parse_date(item.get("source_retrieved_at"))
    if published is not None:
        source_date, basis = published, "published_at"
    elif retrieved is not None:
        source_date, basis = retrieved, "retrieved_at"
    else:
        source_date, basis = None, "unknown"
    days_open = (as_of - source_date).days if source_date else None

    deadline_raw = item.get("deadline")
    deadline_raw = deadline_raw.strip() if isinstance(
        deadline_raw, str) else deadline_raw
    deadline_date = _parse_date(deadline_raw) if deadline_raw else None
    status = item.get("status") or "open"
    unresolved = status in UNRESOLVED_STATUSES

    if not deadline_raw:
        deadline_state = "no_deadline_extracted"
        deadline_label = NO_DEADLINE_LABEL
    elif deadline_date is None:
        deadline_state = "unanchored_phrase"
        deadline_label = (
            "deadline phrase extracted but not anchored to a date: %s "
            "(not computable; not evidence of any specific due date)"
            % deadline_raw)
    elif deadline_date < as_of and unresolved:
        deadline_state = "overdue"
        deadline_label = "overdue since %s" % deadline_date.isoformat()
    elif deadline_date < as_of:
        deadline_state = "deadline_passed_status_responded"
        deadline_label = (
            "deadline %s has passed and status is %s; no response date "
            "is stored, so timeliness cannot be verified"
            % (deadline_date.isoformat(), status))
    elif deadline_date == as_of:
        deadline_state = "due_today" if unresolved else "due_today_responded"
        deadline_label = "due today (%s)" % deadline_date.isoformat()
    else:
        deadline_state = "upcoming" if unresolved else "upcoming_responded"
        deadline_label = "due %s" % deadline_date.isoformat()

    days_to = (deadline_date - as_of).days if deadline_date else None
    out.update({
        "status": status,
        "discipline": item.get("discipline") or "general",
        "source_date": source_date.isoformat() if source_date else None,
        "source_date_basis": basis,
        "days_open": days_open,
        "aging_bucket": _bucket(days_open),
        "deadline_raw": deadline_raw or None,
        "deadline_date": (deadline_date.isoformat()
                          if deadline_date else None),
        "deadline_state": deadline_state,
        "deadline_label": deadline_label,
        "days_to_deadline": days_to,
        "days_past_deadline": (-days_to if days_to is not None
                               and days_to < 0 else 0),
        "overdue": deadline_state == "overdue",
        "unresolved": unresolved,
    })
    return out


def _group_summary(items):
    days = [i["days_open"] for i in items if i["days_open"] is not None]
    return {
        "total": len(items),
        "by_status": dict(sorted(Counter(
            i["status"] for i in items).items())),
        "buckets": {b: sum(1 for i in items if i["aging_bucket"] == b)
                    for b in AGING_BUCKETS},
        "overdue": sum(1 for i in items if i["overdue"]),
        "with_deadline_date": sum(
            1 for i in items if i["deadline_date"]),
        "no_deadline_extracted": sum(
            1 for i in items
            if i["deadline_state"] == "no_deadline_extracted"),
        "unanchored_deadline_phrase": sum(
            1 for i in items
            if i["deadline_state"] == "unanchored_phrase"),
        "oldest_days_open": max(days) if days else None,
        "median_days_open": (statistics.median(days) if days else None),
    }


# ------------------------------------------------------------------ aging

def rai_aging(conn, permit_id=None, as_of=None) -> dict:
    """Per-item RAI aging + deadline tracking, grouped two ways.

    ``permit_id=None`` covers every permit in the DB.  ``as_of`` is
    injectable (date/datetime/ISO string) for deterministic tests;
    default is today (UTC).  See module docstring for the aging basis
    and the overdue definition -- both are also returned in
    ``caveats`` so they travel with the numbers.
    """
    as_of_date = _coerce_as_of(as_of)
    items = [_enrich(r, as_of_date)
             for r in _load_items(conn, permit_id)]

    by_discipline = {}
    for disc in sorted({i["discipline"] for i in items}):
        by_discipline[disc] = _group_summary(
            [i for i in items if i["discipline"] == disc])
    by_status = {}
    for status in sorted({i["status"] for i in items}):
        by_status[status] = _group_summary(
            [i for i in items if i["status"] == status])

    summary = _group_summary(items)
    summary.update({
        "unresolved": sum(1 for i in items if i["unresolved"]),
        "due_within_30_days": sum(
            1 for i in items if i["unresolved"]
            and i["days_to_deadline"] is not None
            and 0 <= i["days_to_deadline"] <= 30),
        "source_date_basis_counts": dict(sorted(Counter(
            i["source_date_basis"] for i in items).items())),
    })
    return {
        "permit_id": permit_id,
        "as_of": as_of_date.isoformat(),
        "item_count": len(items),
        "summary": summary,
        "by_discipline": by_discipline,
        "by_status": by_status,
        "items": items,
        "caveats": [
            "days_open is measured from the source RAI document's "
            "published_at when present, else its retrieved_at (ingestion "
            "time, which understates true age), else unknown; the basis "
            "is reported per item as source_date_basis.",
            "days_open is days since the source letter as of as_of, "
            "not a time-to-response: no per-item response date is stored.",
            "Items labelled '%s' may still have a real deadline that "
            "extraction missed." % NO_DEADLINE_LABEL,
            "Overdue = parseable deadline before as_of while status is "
            "open/partially_responded/unresolved_gap. Responded/resolved "
            "items past a deadline are flagged separately because "
            "timeliness cannot be verified from stored data.",
            "Aging bucket '90+' means more than 90 days; 'unknown' "
            "means no usable source-document date; 'future_dated' means "
            "the source date is after as_of (data problem, surfaced).",
        ],
    }


def deadline_report(conn, permit_id=None, as_of=None) -> list[dict]:
    """All RAI items sorted by deadline urgency.

    Order: overdue first (most days past deadline first), then
    upcoming/due-today unresolved items (soonest first), then
    unresolved items with an unanchored deadline phrase, then
    unresolved items with no deadline extracted (oldest first -- they
    are not assumed safe), then responded/resolved items last.
    Each row carries ``urgency_rank`` (1 = most urgent) and the same
    aging/deadline fields as :func:`rai_aging`.
    """
    as_of_date = _coerce_as_of(as_of)
    items = [_enrich(r, as_of_date)
             for r in _load_items(conn, permit_id)]

    def sort_key(i):
        state = i["deadline_state"]
        if state == "overdue":
            return (0, -i["days_past_deadline"], -(i["days_open"] or 0))
        if state in ("due_today", "upcoming"):
            return (1, i["days_to_deadline"], -(i["days_open"] or 0))
        if state == "unanchored_phrase" and i["unresolved"]:
            return (2, 0, -(i["days_open"] or 0))
        if state == "no_deadline_extracted" and i["unresolved"]:
            return (3, 0, -(i["days_open"] or 0))
        # responded/resolved (any deadline state) last, soonest first.
        return (4, i["days_to_deadline"]
                if i["days_to_deadline"] is not None else 10 ** 9,
                -(i["days_open"] or 0))

    items.sort(key=sort_key)
    for rank, item in enumerate(items, start=1):
        item["urgency_rank"] = rank
        item["as_of"] = as_of_date.isoformat()
    return items


# ------------------------------------------------------------------ quality

def _confidence_band(value):
    if value is None:
        return "missing"
    for label, lo, hi in CONFIDENCE_BANDS:
        if lo <= value < hi:
            return label
    return "missing"


def extraction_quality_report(conn, permit_id) -> dict:
    """Extraction/reconciliation quality snapshot for one permit.

    Surfaces the stored truth as-is -- including when that truth is
    "everything is an unresolved gap and the only verdicts are
    fee_only".  Coverage percentages are over extracted items; a low
    deadline-coverage percentage means extraction found few deadlines,
    not that few deadlines exist.
    """
    permit = _permit_row(conn, permit_id)
    raw_items = _load_items(conn, permit_id)
    verdicts = _load_verdicts(conn, permit_id)
    total = len(raw_items)

    def pct(n):
        return round(100.0 * n / total, 1) if total else None

    confidences = [i["confidence"] for i in raw_items
                   if isinstance(i.get("confidence"), (int, float))]
    band_counts = {label: 0 for label, _lo, _hi in CONFIDENCE_BANDS}
    band_counts["missing"] = 0
    for i in raw_items:
        band_counts[_confidence_band(i.get("confidence"))] += 1

    with_deadline_date = sum(
        1 for i in raw_items
        if i.get("deadline") and _parse_date(i["deadline"]))
    with_deadline_phrase = sum(
        1 for i in raw_items
        if i.get("deadline") and not _parse_date(i["deadline"]))
    with_deliverable = sum(
        1 for i in raw_items
        if (i.get("deliverable") or "").strip())

    orphan_ids = [i["id"] for i in raw_items
                  if i.get("document_id") is None
                  or i.get("source_doc_id") is None]
    permit_mismatch_ids = [
        i["id"] for i in raw_items
        if i.get("source_doc_id") is not None
        and i.get("source_permit_id") != permit_id]

    verdict_counts = dict(sorted(Counter(
        v["verdict"] for v in verdicts).items()))
    items_with_verdict = {v["rai_item_id"] for v in verdicts}

    source_docs = {}
    for i in raw_items:
        if i.get("source_doc_id") is not None:
            source_docs[i["source_doc_id"]] = {
                "document_id": i["source_doc_id"],
                "title": i.get("source_title"),
                "published_at": i.get("source_published_at"),
                "retrieved_at": i.get("source_retrieved_at"),
                "classification": i.get("source_classification"),
                "items_extracted": source_docs.get(
                    i["source_doc_id"], {}).get("items_extracted", 0) + 1,
            }

    return {
        "permit_id": permit_id,
        "permit_found": permit is not None,
        "is_demo": bool(permit and permit.get("is_demo")),
        "item_count": total,
        "discipline_distribution": dict(sorted(Counter(
            (i.get("discipline") or "general")
            for i in raw_items).items())),
        "status_distribution": dict(sorted(Counter(
            (i.get("status") or "open") for i in raw_items).items())),
        "confidence": {
            "bands": band_counts,
            "band_meaning": (
                "heuristic judgement bands over the score assigned by "
                "rai.extract_rai_items (base 0.55, capped 0.92); "
                "not a probability that an item is correct"),
            "count": len(confidences),
            "missing": total - len(confidences),
            "min": min(confidences) if confidences else None,
            "max": max(confidences) if confidences else None,
            "mean": (round(statistics.mean(confidences), 3)
                     if confidences else None),
            "median": (statistics.median(confidences)
                       if confidences else None),
        },
        "deadline_coverage": {
            "with_deadline_date": with_deadline_date,
            "with_unanchored_phrase": with_deadline_phrase,
            "no_deadline_extracted": total - with_deadline_date
                                     - with_deadline_phrase,
            "deadline_date_coverage_pct": pct(with_deadline_date),
            "label": NO_DEADLINE_LABEL,
        },
        "deliverable_coverage": {
            "with_deliverable": with_deliverable,
            "without_deliverable": total - with_deliverable,
            "coverage_pct": pct(with_deliverable),
        },
        "source_linkage": {
            "linked": total - len(orphan_ids),
            "orphans": len(orphan_ids),
            "orphan_item_ids": orphan_ids,
            "permit_mismatch_item_ids": permit_mismatch_ids,
            "check": ("every item's document_id resolves to a stored "
                      "document" if not orphan_ids else
                      "ORPHAN ITEMS PRESENT: document_id missing or "
                      "unresolvable"),
        },
        "reconciliation": {
            "verdict_counts": verdict_counts,
            "total_verdicts": len(verdicts),
            "items_with_verdict": len(items_with_verdict),
            "items_without_verdict": total - len(items_with_verdict),
            "fee_only_count": verdict_counts.get("fee_only", 0),
        },
        "source_documents": sorted(
            source_docs.values(), key=lambda d: str(d["document_id"])),
        "caveats": [
            "Extraction and reconciliation are keyword/structure "
            "heuristics (rai.py/classify.py), not human review and not "
            "an LLM; confidence is a judgement band, not a probability.",
            "Deadline coverage measures extraction success only: '%s'."
            % NO_DEADLINE_LABEL,
            "A fee_only verdict means the only matched response-phase "
            "document was a fee receipt; payment never counts as a "
            "substantive response and never advances an item.",
            "Discipline is the single best keyword-scoring label; "
            "multi-discipline items carry only that one label.",
        ],
    }


def _md_cell(value) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_extraction_quality_markdown(report: dict) -> str:
    """Markdown rendering of :func:`extraction_quality_report` output."""
    demo = " (demo data)" if report.get("is_demo") else ""
    lines = [
        "# RAI extraction quality — %s%s"
        % (_md_cell(report.get("permit_id")), demo),
        "",
        "- Items extracted: **%d**" % report["item_count"],
        "- Source linkage: %d linked, **%d orphan(s)** — %s" % (
            report["source_linkage"]["linked"],
            report["source_linkage"]["orphans"],
            report["source_linkage"]["check"]),
        "",
        "## Discipline distribution",
        "",
        "| Discipline | Items |",
        "|---|---|",
    ]
    for disc, n in report["discipline_distribution"].items():
        lines.append("| %s | %d |" % (_md_cell(disc), n))
    lines += ["", "## Status distribution", "",
              "| Status | Items |", "|---|---|"]
    for status, n in report["status_distribution"].items():
        lines.append("| %s | %d |" % (_md_cell(status), n))

    conf = report["confidence"]
    lines += [
        "", "## Confidence (heuristic judgement bands, not probabilities)",
        "",
        "| Band | Items |", "|---|---|",
    ]
    for band, n in conf["bands"].items():
        lines.append("| %s | %d |" % (_md_cell(band), n))
    lines.append("")
    lines.append("min %s · median %s · mean %s · max %s (%s)" % (
        conf["min"], conf["median"], conf["mean"], conf["max"],
        conf["band_meaning"]))

    dl = report["deadline_coverage"]
    dv = report["deliverable_coverage"]
    lines += [
        "", "## Coverage", "",
        "- Deadline date extracted: %d/%d (%s%%); unanchored phrase: %d; "
        "%s: %d" % (dl["with_deadline_date"], report["item_count"],
                    dl["deadline_date_coverage_pct"],
                    dl["with_unanchored_phrase"], dl["label"],
                    dl["no_deadline_extracted"]),
        "- Deliverable extracted: %d/%d (%s%%)" % (
            dv["with_deliverable"], report["item_count"],
            dv["coverage_pct"]),
        "", "## Reconciliation verdicts", "",
        "| Verdict | Count |", "|---|---|",
    ]
    if report["reconciliation"]["verdict_counts"]:
        for verdict, n in report["reconciliation"][
                "verdict_counts"].items():
            lines.append("| %s | %d |" % (_md_cell(verdict), n))
    else:
        lines.append("| (none recorded) | 0 |")
    lines += [
        "",
        "Items with a verdict: %d; without: %d. fee_only verdicts: %d "
        "(a fee receipt never counts as a substantive response)." % (
            report["reconciliation"]["items_with_verdict"],
            report["reconciliation"]["items_without_verdict"],
            report["reconciliation"]["fee_only_count"]),
        "", "## Source documents", "",
    ]
    if report["source_documents"]:
        for doc in report["source_documents"]:
            lines.append("- [%s] %s — published_at %s, retrieved_at %s, "
                         "%d item(s)" % (
                             _md_cell(doc["document_id"]),
                             _md_cell(doc["title"] or "(untitled)"),
                             _md_cell(doc["published_at"] or "unknown"),
                             _md_cell(doc["retrieved_at"] or "unknown"),
                             doc["items_extracted"]))
    else:
        lines.append("- (none — no items extracted)")
    lines += ["", "## Caveats", ""]
    lines += ["- %s" % c for c in report["caveats"]]
    lines.append("")
    return "\n".join(lines)


def extraction_quality_markdown(conn, permit_id) -> str:
    """Convenience: quality report for ``permit_id`` as Markdown."""
    return render_extraction_quality_markdown(
        extraction_quality_report(conn, permit_id))


# ------------------------------------------------------------------ timeline

_BADGE = ("display:inline-block;padding:1px 7px;border-radius:9px;"
          "font-size:11px;font-weight:600;margin-right:4px;")
_BADGE_STYLES = {
    "overdue": "background:#b3261e;color:#fff;",
    "fee_only": "background:#b3261e;color:#fff;",
    "unresolved_gap": "background:#b3261e;color:#fff;",
    "open": "background:#f9ab00;color:#202124;",
    "partially_responded": "background:#f9ab00;color:#202124;",
    "partially_addresses": "background:#f9ab00;color:#202124;",
    "does_not_address": "background:#f9ab00;color:#202124;",
    "responded": "background:#137333;color:#fff;",
    "resolved": "background:#137333;color:#fff;",
    "addresses": "background:#137333;color:#fff;",
    "demo": "background:#5f6368;color:#fff;",
    "neutral": "background:#e8eaed;color:#202124;",
    "deadline": "background:#e8f0fe;color:#174ea6;",
}


def _badge(label, kind="neutral", title=None):
    style = _BADGE + _BADGE_STYLES.get(kind, _BADGE_STYLES["neutral"])
    title_attr = (' title="%s"' % html.escape(str(title), quote=True)
                  if title else "")
    return '<span style="%s"%s>%s</span>' % (
        style, title_attr, html.escape(str(label)))


def render_rai_timeline(conn, permit_id, as_of=None) -> str:
    """Self-contained HTML fragment: RAI letters + items by discipline.

    Inline styles only, no external assets, all stored text escaped.
    The coordinator wires this into the dashboard; it is a fragment,
    not a full page.  ``fee_only`` verdicts and ``unresolved_gap``
    statuses are rendered as visible badges, never hidden.
    """
    as_of_date = _coerce_as_of(as_of)
    permit = _permit_row(conn, permit_id)
    items = [_enrich(r, as_of_date)
             for r in _load_items(conn, permit_id)]
    verdicts = _load_verdicts(conn, permit_id)
    verdicts_by_item = defaultdict(list)
    for v in verdicts:
        verdicts_by_item[v["rai_item_id"]].append(v)

    esc = html.escape
    parts = [
        '<section class="rai-timeline" style="font-family:system-ui,'
        'sans-serif;font-size:14px;line-height:1.45;color:#202124;'
        'border:1px solid #dadce0;border-radius:8px;padding:14px 16px;'
        'margin:12px 0;">',
        '<h3 style="margin:0 0 6px 0;font-size:16px;">RAI timeline — %s%s'
        '</h3>' % (esc(str(permit_id)),
                   " " + _badge("demo data", "demo")
                   if permit and permit.get("is_demo") else ""),
    ]
    if permit and permit.get("title"):
        parts.append('<p style="margin:0 0 6px 0;color:#5f6368;">%s</p>'
                     % esc(str(permit["title"])))
    parts.append(
        '<p style="margin:0 0 10px 0;color:#5f6368;font-size:12px;">'
        'Aging as of %s, measured from each source RAI document\'s '
        'published_at when present, else retrieved_at (ingestion time, '
        'which understates true age). Confidence is a heuristic '
        'judgement band, not a probability. “%s” may still hide a '
        'real deadline.</p>' % (esc(as_of_date.isoformat()),
                                esc(NO_DEADLINE_LABEL)))

    if not items:
        parts.append(
            '<p style="margin:0;">No RAI items extracted for this '
            'permit. That is an absence of extraction, not proof that '
            'no RAI was issued.</p></section>')
        return "".join(parts)

    # --- source RAI letters, oldest first
    letters = {}
    for i in items:
        key = i.get("document_id")
        if key not in letters:
            letters[key] = i
    parts.append('<h4 style="margin:10px 0 4px 0;font-size:14px;">'
                 'Source RAI document(s)</h4><ul style="margin:0 0 8px 0;'
                 'padding-left:18px;">')
    for i in sorted(letters.values(),
                    key=lambda x: (x["source_date"] or "9999-99-99",
                                   str(x.get("document_id")))):
        count = sum(1 for x in items
                    if x.get("document_id") == i.get("document_id"))
        parts.append(
            '<li>%s — RAI letter date: <strong>%s</strong> '
            '(basis: %s) · %d item(s) · document %s</li>' % (
                esc(str(i.get("source_title") or "(untitled)")),
                esc(i["source_date"] or "unknown"),
                esc(i["source_date_basis"]), count,
                esc(str(i.get("document_id")))))
    parts.append("</ul>")

    # --- items grouped by discipline
    for disc in sorted({i["discipline"] for i in items}):
        group = [i for i in items if i["discipline"] == disc]
        group.sort(key=lambda x: (x["source_date"] or "9999-99-99",
                                  str(x.get("item_no") or ""), x["id"]
                                  if isinstance(x["id"], (int, float))
                                  else 0))
        parts.append(
            '<h4 style="margin:12px 0 4px 0;font-size:14px;">%s '
            '<span style="color:#5f6368;font-weight:400;">(%d item(s), '
            '%d unresolved, %d overdue)</span></h4>' % (
                esc(disc), len(group),
                sum(1 for i in group if i["unresolved"]),
                sum(1 for i in group if i["overdue"])))
        parts.append('<ul style="margin:0;padding-left:18px;">')
        for i in group:
            badges = [_badge(i["status"], i["status"])]
            if i["days_open"] is None:
                badges.append(_badge("age unknown (no source date)"))
            elif i["days_open"] < 0:
                badges.append(_badge(
                    "future-dated source (%d days)" % i["days_open"],
                    "overdue"))
            else:
                badges.append(_badge("%d days open (%s)"
                                     % (i["days_open"],
                                        i["aging_bucket"])))
            if i["overdue"]:
                badges.append(_badge(
                    "OVERDUE %d day(s) — deadline %s" % (
                        i["days_past_deadline"], i["deadline_date"]),
                    "overdue"))
            elif i["deadline_state"] == "no_deadline_extracted":
                badges.append(_badge(NO_DEADLINE_LABEL, "neutral"))
            elif i["deadline_state"] == "unanchored_phrase":
                badges.append(_badge(
                    "deadline phrase, unanchored: %s"
                    % i["deadline_raw"], "deadline"))
            else:
                badges.append(_badge(i["deadline_label"], "deadline"))
            for v in verdicts_by_item.get(i["id"], []):
                badges.append(_badge(
                    "verdict: %s" % v["verdict"], v["verdict"],
                    title=v.get("rationale") or ""))
            deliverable = (i.get("deliverable") or "").strip()
            meta = []
            if deliverable:
                meta.append("deliverable: %s" % deliverable)
            if isinstance(i.get("confidence"), (int, float)):
                meta.append("extraction confidence %.2f (heuristic band)"
                            % i["confidence"])
            meta.append("source document %s, letter date %s (%s)" % (
                i.get("document_id"), i["source_date"] or "unknown",
                i["source_date_basis"]))
            parts.append(
                '<li style="margin:0 0 8px 0;"><strong>Item %s.</strong> '
                '%s<br>%s<br><span style="color:#5f6368;font-size:12px;">'
                '%s</span></li>' % (
                    esc(str(i.get("item_no") or "?")),
                    esc(str(i.get("text") or "")),
                    "".join(badges),
                    esc(" · ".join(meta))))
        parts.append("</ul>")

    verdict_counts = Counter(v["verdict"] for v in verdicts)
    if verdict_counts:
        parts.append(
            '<p style="margin:10px 0 0 0;font-size:12px;color:#5f6368;">'
            'Reconciliation verdicts: %s. A fee_only verdict means the '
            'only matched response-phase document was a fee receipt; '
            'payment never counts as a substantive response.</p>'
            % esc(", ".join("%s ×%d" % (k, verdict_counts[k])
                            for k in sorted(verdict_counts))))
    parts.append("</section>")
    return "".join(parts)


# ------------------------------------------------------------------ LLM stubs

def llm_extract_rai_items_stub(document_id, permit_id, text):
    """STUB -- not implemented, never called by this module.

    Slot-in point: an LLM extractor behind the same signature/shape as
    ``rai.extract_rai_items``.  Any future implementation must still
    pass the fee gate in ``classify.py``, carry its own honestly
    labelled confidence, and be validated against the heuristic
    extractor + human review before its output is trusted.  See
    ``docs/RAI_TAXONOMY.md`` for the reachability check result.
    """
    raise NotImplementedError(
        "LLM RAI extraction is a documented stub, not implemented")


def llm_reconcile_scoring_stub(item, doc_title, doc_text):
    """STUB -- not implemented, never called by this module.

    Slot-in point: LLM scoring behind ``rai._match_score``'s shape.
    The fee gate and the rule that only agency/human acceptance can
    set ``resolved`` would still apply unchanged.
    """
    raise NotImplementedError(
        "LLM reconciliation scoring is a documented stub, "
        "not implemented")
