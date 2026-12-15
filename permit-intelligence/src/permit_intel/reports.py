"""Evidence-backed permit reports (WS3).

:func:`export_report` renders one permit as Markdown, HTML or JSON.  Every
format carries the same evidence, assembled once into a structured dict:

* permit identity and full status history;
* documents with their classifications and confidences;
* every RAI item citing its **source document (id + title)**, with its
  reconciliation verdicts (each citing the response document id + title);
* the consultant/party graph with **uncertain flags explicit** -- an
  uncertain relationship is labelled UNCERTAIN, never presented as fact;
* evidence claims with confidence and status (retired claims stay visible
  as retired, with their correction history);
* monitor health, including failed runs -- failures are shown, not hidden,
  and "no runs recorded" is reported as unknown health;
* a prominent DEMO banner when the permit is demo data.

HTML output escapes all interpolated values.  Stdlib only; tables are owned
by WS1 (``db.py``).
"""

from __future__ import annotations

import html
import json
import sqlite3
from datetime import datetime, timezone

from . import evidence as evidence_module
from . import geo as geo_module
from . import graph as graph_module
from .db import provenance as _provenance
from .db import document_columns

__all__ = ["export_report", "report_data", "REPORT_FORMATS"]

REPORT_FORMATS = ("md", "html", "json")

_DEMO_BANNER = (
    "DEMO DATA -- this permit record is seeded demonstration data, not a "
    "live agency record. Do not quote it as a real permit."
)
_MIXED_BANNER = (
    "MIXED DEMO + LIVE DATA -- this record combines seeded demo excerpts "
    "with live-monitored agency index metadata. Demo-derived items are "
    "labeled in the provenance line; do not quote demo excerpts as live "
    "records."
)


def _rows(conn: sqlite3.Connection, sql: str, params: tuple) -> list[dict]:
    cur = conn.execute(sql, params)
    columns = [d[0] for d in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


def _fmt_confidence(value) -> str:
    if value is None:
        return "n/a"
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return str(value)


def _reference_label(doc: dict) -> str:
    mode = doc.get("reference_mode") or "unknown"
    source_id = doc.get("source_document_id")
    if mode == "live_direct":
        if source_id:
            return f"live (source record {source_id})"
        return "live (source record not recorded)"
    if mode == "local_copy":
        return "local copy (content or local path)"
    return "reference not classified"


def report_data(conn: sqlite3.Connection, permit_id: str) -> dict:
    """Assemble the structured, JSON-ready evidence dict for a permit."""
    permit_rows = _rows(conn, "SELECT * FROM permits WHERE id = ?", (permit_id,))
    if not permit_rows:
        raise ValueError(f"permit {permit_id!r} not found")
    permit = permit_rows[0]
    prov = _provenance(conn, permit_id)
    permit["provenance"] = prov
    # is_demo means "contains demo data" (mixed included), derived from
    # records present -- never the raw flag alone.
    permit["is_demo"] = prov["contains_demo"] or bool(permit.get("is_demo"))

    status_events = _rows(
        conn,
        "SELECT * FROM status_events WHERE permit_id = ? "
        "ORDER BY observed_at, id",
        (permit_id,),
    )
    cols = document_columns(conn)
    wanted = ["id", "permit_id", "title", "doc_type", "source_url",
              "source_document_id", "local_path", "reference_mode", "sha256",
              "retrieved_at", "published_at", "classification",
              "classification_confidence", "is_demo"]
    select_cols = [c for c in wanted if c in cols]
    if "text" in cols:
        select_cols.append("length(COALESCE(text, '')) AS text_chars")
    documents = _rows(
        conn,
        "SELECT " + ", ".join(select_cols) + " FROM documents "
        "WHERE permit_id = ? ORDER BY id",
        (permit_id,),
    )
    for doc in documents:
        doc["is_demo"] = bool(doc.get("is_demo"))
    doc_titles = {int(d["id"]): d.get("title") for d in documents}

    rai_items = _rows(
        conn,
        "SELECT * FROM rai_items WHERE permit_id = ? ORDER BY document_id, "
        "CAST(item_no AS INTEGER), item_no, id",
        (permit_id,),
    )
    for item in rai_items:
        source_id = item.get("document_id")
        item["source_document"] = {
            "id": int(source_id) if source_id is not None else None,
            "title": doc_titles.get(int(source_id)) if source_id is not None
            else None,
        }
        reconciliations = _rows(
            conn,
            "SELECT * FROM reconciliations WHERE rai_item_id = ? ORDER BY id",
            (item["id"],),
        )
        for rec in reconciliations:
            response_id = rec.get("document_id")
            rec["response_document"] = {
                "id": int(response_id) if response_id is not None else None,
                "title": doc_titles.get(int(response_id))
                if response_id is not None else None,
            }
        item["reconciliations"] = reconciliations

    change_events = _rows(
        conn,
        "SELECT * FROM change_events WHERE permit_id = ? "
        "ORDER BY detected_at, id",
        (permit_id,),
    )

    monitor_runs = _rows(
        conn,
        "SELECT * FROM monitor_runs ORDER BY started_at DESC, id DESC LIMIT 20",
        (),
    )
    monitor_summary = {"ok": 0, "failed": 0, "partial": 0, "other": 0}
    for run in monitor_runs:
        status = (run.get("status") or "").lower()
        monitor_summary[status if status in monitor_summary else "other"] += 1

    return {
        "permit": permit,
        "is_demo": permit["is_demo"],
        "provenance": prov,
        "demo_banner": (_MIXED_BANNER if prov["label"] == "mixed"
                        else _DEMO_BANNER if permit["is_demo"] else None),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status_events": status_events,
        "documents": documents,
        "rai_items": rai_items,
        "change_events": change_events,
        "graph": graph_module.project_graph(conn, permit_id),
        "claims": evidence_module.claims_for_permit(conn, permit_id),
        "geo": geo_module.overlay_summary(conn, permit_id),
        "monitor_health": {
            "summary": monitor_summary,
            "recent_runs": monitor_runs,
            "note": (
                "No monitor runs recorded -- monitoring health is unknown, "
                "not assumed healthy."
                if not monitor_runs
                else "Failed and partial runs are listed explicitly below."
            ),
        },
    }


# --------------------------------------------------------------------------
# Markdown rendering
# --------------------------------------------------------------------------

def _md(value) -> str:
    if value is None:
        return ""
    return str(value).replace("|", "\\|").replace("\n", " ")


def _render_md(data: dict) -> str:
    permit = data["permit"]
    lines: list[str] = []
    title = permit.get("title") or permit["id"]
    lines.append(f"# Permit report: {title}")
    lines.append("")
    if data.get("demo_banner"):
        lines.append(f"> **{data['demo_banner']}**")
        lines.append("")
    lines.append(f"Generated: {data['generated_at']} (UTC)")
    lines.append("")
    lines.append("## Permit identity")
    lines.append("")
    for label, key in (
        ("Permit ID", "id"), ("Agency", "agency"),
        ("Permit number", "permit_no"), ("Sequence", "sequence"),
        ("Title", "title"), ("Applicant", "applicant_name"),
        ("Status", "status"), ("County", "county"),
        ("Latitude", "lat"), ("Longitude", "lon"),
        ("Source URL", "source_url"), ("First seen", "first_seen"),
        ("Last seen", "last_seen"),
    ):
        lines.append(f"- **{label}:** {_md(permit.get(key)) or '(not recorded)'}")
    lines.append(f"- **Data provenance:** {data['provenance']['text']}")
    lines.append("")

    lines.append("## Status history")
    lines.append("")
    if data["status_events"]:
        lines.append("| Observed | From | To | Source document | Note |")
        lines.append("|---|---|---|---|---|")
        for event in data["status_events"]:
            source = event.get("source_document_id")
            lines.append(
                f"| {_md(event.get('observed_at'))} "
                f"| {_md(event.get('old_status'))} "
                f"| {_md(event.get('new_status'))} "
                f"| {('#' + str(source)) if source is not None else ''} "
                f"| {_md(event.get('note'))} |"
            )
    else:
        lines.append("No status events recorded.")
    lines.append("")

    lines.append("## Documents")
    lines.append("")
    if data["documents"]:
        lines.append(
            "| ID | Title | Type | Classification | Confidence | "
            "Published | Retrieved | Reference | Source |"
        )
        lines.append("|---|---|---|---|---|---|---|---|---|")
        for doc in data["documents"]:
            lines.append(
                f"| {doc['id']} | {_md(doc.get('title'))} "
                f"| {_md(doc.get('doc_type'))} "
                f"| {_md(doc.get('classification')) or 'unknown'} "
                f"| {_fmt_confidence(doc.get('classification_confidence'))} "
                f"| {_md(doc.get('published_at'))} "
                f"| {_md(doc.get('retrieved_at'))} "
                f"| {_reference_label(doc)} "
                f"| {_md(doc.get('source_url'))} |"
            )
    else:
        lines.append("No documents recorded.")
    lines.append("")

    lines.append("## RAI items and reconciliation")
    lines.append("")
    if data["rai_items"]:
        for item in data["rai_items"]:
            source = item["source_document"]
            source_title = source["title"] or "(title not recorded)"
            lines.append(
                f"### RAI item {_md(item.get('item_no'))} "
                f"(status: {_md(item.get('status'))}, "
                f"confidence: {_fmt_confidence(item.get('confidence'))})"
            )
            lines.append("")
            lines.append(
                f"- **Source document:** #{source['id']} -- {source_title}"
            )
            lines.append(f"- **Discipline:** {_md(item.get('discipline')) or '(not recorded)'}")
            lines.append(f"- **Deliverable:** {_md(item.get('deliverable')) or '(not recorded)'}")
            lines.append(f"- **Deadline:** {_md(item.get('deadline')) or '(not recorded)'}")
            lines.append(f"- **Item text:** {_md(item.get('text'))}")
            if item["reconciliations"]:
                lines.append("- **Reconciliation verdicts:**")
                for rec in item["reconciliations"]:
                    response = rec["response_document"]
                    response_title = response["title"] or "(title not recorded)"
                    lines.append(
                        f"  - **{_md(rec.get('verdict'))}** "
                        f"(confidence: {_fmt_confidence(rec.get('confidence'))}) "
                        f"per response document #{response['id']} -- "
                        f"{response_title}. Rationale: {_md(rec.get('rationale'))}"
                        + (
                            f" Verified by {_md(rec.get('verified_by'))} "
                            f"at {_md(rec.get('verified_at'))}."
                            if rec.get("verified_by") else ""
                        )
                    )
            else:
                lines.append(
                    "- **Reconciliation verdicts:** none recorded -- this "
                    "item has no reconciled response on file."
                )
            lines.append("")
    else:
        lines.append("No RAI items recorded.")
        lines.append("")

    lines.append("## Consultant / party graph")
    lines.append("")
    edges = data["graph"]["edges"]
    if edges:
        lines.append(
            "| Entity | Kind | Role | Confidence | Uncertain | "
            "Evidence document | Note |"
        )
        lines.append("|---|---|---|---|---|---|---|")
        for edge in edges:
            uncertain = "**UNCERTAIN**" if edge["uncertain"] else "no"
            evidence = edge["evidence_document_id"]
            lines.append(
                f"| {_md(edge['entity_name'])} | {_md(edge['kind'])} "
                f"| {_md(edge['role'])} "
                f"| {_fmt_confidence(edge['confidence'])} "
                f"| {uncertain} "
                f"| {('#' + str(evidence)) if evidence is not None else ''} "
                f"| {_md(edge['note'])} |"
            )
        lines.append("")
        lines.append(
            "Relationships marked **UNCERTAIN** are low-confidence "
            "extractions and must not be asserted as fact."
        )
    else:
        lines.append("No relationships recorded.")
    lines.append("")

    lines.append("## Evidence claims")
    lines.append("")
    if data["claims"]:
        for claim in data["claims"]:
            status = claim["status"]
            label = "RETIRED" if status == "retired" else status
            lines.append(
                f"- **Claim #{claim['id']} [{label}]** "
                f"(confidence: {_fmt_confidence(claim['confidence'])}, "
                f"source document: "
                f"{('#' + str(claim['source_document_id'])) if claim['source_document_id'] is not None else 'none recorded'}, "
                f"retrieved: {_md(claim['retrieved_at'])}): "
                f"{_md(claim['claim'])}"
            )
            if claim.get("verified_by"):
                lines.append(
                    f"  - Verified by {_md(claim['verified_by'])} "
                    f"at {_md(claim['verified_at'])}"
                )
            if claim.get("correction_note"):
                lines.append(
                    f"  - Correction history: {_md(claim['correction_note'])}"
                )
    else:
        lines.append("No evidence claims recorded.")
    lines.append("")

    lines.append("## Geo overlay")
    lines.append("")
    geo = data["geo"]
    if geo["demo_note"]:
        lines.append(f"> **{geo['demo_note']}**")
        lines.append("")
    lines.append(
        f"Features: {geo['feature_count']} across layers: "
        f"{', '.join(geo['layers_present']) or 'none'}."
    )
    for flag in geo["risk_flags"]:
        lines.append(
            f"- **[{_md(flag['severity'])}] {_md(flag['flag'])}:** "
            f"{_md(flag['detail'])}"
        )
    lines.append("")

    lines.append("## Monitor health")
    lines.append("")
    health = data["monitor_health"]
    summary = health["summary"]
    lines.append(
        f"Recent runs: {summary['ok']} ok, {summary['failed']} failed, "
        f"{summary['partial']} partial"
        + (f", {summary['other']} other" if summary["other"] else "")
        + "."
    )
    lines.append("")
    lines.append(health["note"])
    lines.append("")
    if health["recent_runs"]:
        lines.append(
            "| Source | Started | Finished | Status | Docs seen/new/changed "
            "| Error |"
        )
        lines.append("|---|---|---|---|---|---|")
        for run in health["recent_runs"]:
            lines.append(
                f"| {_md(run.get('source'))} | {_md(run.get('started_at'))} "
                f"| {_md(run.get('finished_at'))} "
                f"| **{_md(run.get('status'))}** "
                f"| {run.get('docs_seen')}/{run.get('docs_new')}/"
                f"{run.get('docs_changed')} "
                f"| {_md(run.get('error'))} |"
            )
    lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# HTML rendering (everything interpolated is escaped)
# --------------------------------------------------------------------------

def _h(value) -> str:
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def _render_html(data: dict) -> str:
    permit = data["permit"]
    title = permit.get("title") or permit["id"]
    out: list[str] = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8">',
        f"<title>Permit report: {_h(title)}</title>",
        "<style>body{font-family:system-ui,sans-serif;margin:2rem;"
        "line-height:1.45}table{border-collapse:collapse;margin:1rem 0}"
        "th,td{border:1px solid #999;padding:.35rem .6rem;text-align:left;"
        "vertical-align:top}.demo{background:#fff3cd;border:2px solid #b58900;"
        "padding:1rem;font-weight:bold}.uncertain{font-weight:bold;"
        "color:#8a5a00}.failed{font-weight:bold;color:#a00}</style>",
        "</head><body>",
        f"<h1>Permit report: {_h(title)}</h1>",
    ]
    if data.get("demo_banner"):
        out.append(f'<div class="demo">{_h(data["demo_banner"])}</div>')
    out.append(f"<p>Generated: {_h(data['generated_at'])} (UTC)</p>")

    out.append("<h2>Permit identity</h2><ul>")
    for label, key in (
        ("Permit ID", "id"), ("Agency", "agency"),
        ("Permit number", "permit_no"), ("Sequence", "sequence"),
        ("Title", "title"), ("Applicant", "applicant_name"),
        ("Status", "status"), ("County", "county"),
        ("Latitude", "lat"), ("Longitude", "lon"),
        ("Source URL", "source_url"), ("First seen", "first_seen"),
        ("Last seen", "last_seen"),
    ):
        value = permit.get(key)
        out.append(
            f"<li><strong>{_h(label)}:</strong> "
            f"{_h(value) if value is not None else '(not recorded)'}</li>"
        )
    out.append(
        f"<li><strong>Data provenance:</strong> "
        f"{_h(data['provenance']['text'])}</li></ul>"
    )

    out.append("<h2>Status history</h2>")
    if data["status_events"]:
        out.append(
            "<table><tr><th>Observed</th><th>From</th><th>To</th>"
            "<th>Source document</th><th>Note</th></tr>"
        )
        for event in data["status_events"]:
            source = event.get("source_document_id")
            out.append(
                f"<tr><td>{_h(event.get('observed_at'))}</td>"
                f"<td>{_h(event.get('old_status'))}</td>"
                f"<td>{_h(event.get('new_status'))}</td>"
                f"<td>{('#' + _h(source)) if source is not None else ''}</td>"
                f"<td>{_h(event.get('note'))}</td></tr>"
            )
        out.append("</table>")
    else:
        out.append("<p>No status events recorded.</p>")

    out.append("<h2>Documents</h2>")
    if data["documents"]:
        out.append(
            "<table><tr><th>ID</th><th>Title</th><th>Type</th>"
            "<th>Classification</th><th>Confidence</th><th>Published</th>"
            "<th>Retrieved</th><th>Reference</th><th>Source</th></tr>"
        )
        for doc in data["documents"]:
            out.append(
                f"<tr><td>{_h(doc['id'])}</td><td>{_h(doc.get('title'))}</td>"
                f"<td>{_h(doc.get('doc_type'))}</td>"
                f"<td>{_h(doc.get('classification') or 'unknown')}</td>"
                f"<td>{_h(_fmt_confidence(doc.get('classification_confidence')))}</td>"
                f"<td>{_h(doc.get('published_at'))}</td>"
                f"<td>{_h(doc.get('retrieved_at'))}</td>"
                f"<td>{_h(_reference_label(doc))}</td>"
                f"<td>{_h(doc.get('source_url'))}</td></tr>"
            )
        out.append("</table>")
    else:
        out.append("<p>No documents recorded.</p>")

    out.append("<h2>RAI items and reconciliation</h2>")
    if data["rai_items"]:
        for item in data["rai_items"]:
            source = item["source_document"]
            out.append(
                f"<h3>RAI item {_h(item.get('item_no'))} "
                f"(status: {_h(item.get('status'))}, confidence: "
                f"{_h(_fmt_confidence(item.get('confidence')))})</h3><ul>"
            )
            out.append(
                f"<li><strong>Source document:</strong> #{_h(source['id'])} "
                f"-- {_h(source['title'] or '(title not recorded)')}</li>"
            )
            out.append(
                f"<li><strong>Discipline:</strong> "
                f"{_h(item.get('discipline') or '(not recorded)')}</li>"
            )
            out.append(
                f"<li><strong>Deliverable:</strong> "
                f"{_h(item.get('deliverable') or '(not recorded)')}</li>"
            )
            out.append(
                f"<li><strong>Deadline:</strong> "
                f"{_h(item.get('deadline') or '(not recorded)')}</li>"
            )
            out.append(
                f"<li><strong>Item text:</strong> {_h(item.get('text'))}</li>"
            )
            if item["reconciliations"]:
                out.append("<li><strong>Reconciliation verdicts:</strong><ul>")
                for rec in item["reconciliations"]:
                    response = rec["response_document"]
                    verified = ""
                    if rec.get("verified_by"):
                        verified = (
                            f" Verified by {_h(rec['verified_by'])} "
                            f"at {_h(rec.get('verified_at'))}."
                        )
                    out.append(
                        f"<li><strong>{_h(rec.get('verdict'))}</strong> "
                        f"(confidence: "
                        f"{_h(_fmt_confidence(rec.get('confidence')))}) "
                        f"per response document #{_h(response['id'])} -- "
                        f"{_h(response['title'] or '(title not recorded)')}. "
                        f"Rationale: {_h(rec.get('rationale'))}{verified}</li>"
                    )
                out.append("</ul></li>")
            else:
                out.append(
                    "<li><strong>Reconciliation verdicts:</strong> none "
                    "recorded -- this item has no reconciled response on "
                    "file.</li>"
                )
            out.append("</ul>")
    else:
        out.append("<p>No RAI items recorded.</p>")

    out.append("<h2>Consultant / party graph</h2>")
    edges = data["graph"]["edges"]
    if edges:
        out.append(
            "<table><tr><th>Entity</th><th>Kind</th><th>Role</th>"
            "<th>Confidence</th><th>Uncertain</th>"
            "<th>Evidence document</th><th>Note</th></tr>"
        )
        for edge in edges:
            uncertain = (
                '<span class="uncertain">UNCERTAIN</span>'
                if edge["uncertain"] else "no"
            )
            evidence = edge["evidence_document_id"]
            out.append(
                f"<tr><td>{_h(edge['entity_name'])}</td>"
                f"<td>{_h(edge['kind'])}</td><td>{_h(edge['role'])}</td>"
                f"<td>{_h(_fmt_confidence(edge['confidence']))}</td>"
                f"<td>{uncertain}</td>"
                f"<td>{('#' + _h(evidence)) if evidence is not None else ''}</td>"
                f"<td>{_h(edge['note'])}</td></tr>"
            )
        out.append("</table>")
        out.append(
            "<p>Relationships marked <strong>UNCERTAIN</strong> are "
            "low-confidence extractions and must not be asserted as fact.</p>"
        )
    else:
        out.append("<p>No relationships recorded.</p>")

    out.append("<h2>Evidence claims</h2>")
    if data["claims"]:
        out.append("<ul>")
        for claim in data["claims"]:
            label = "RETIRED" if claim["status"] == "retired" else claim["status"]
            source = claim["source_document_id"]
            out.append(
                f"<li><strong>Claim #{_h(claim['id'])} [{_h(label)}]</strong> "
                f"(confidence: {_h(_fmt_confidence(claim['confidence']))}, "
                f"source document: "
                f"{('#' + _h(source)) if source is not None else 'none recorded'}, "
                f"retrieved: {_h(claim['retrieved_at'])}): "
                f"{_h(claim['claim'])}"
            )
            if claim.get("verified_by"):
                out.append(
                    f"<br>Verified by {_h(claim['verified_by'])} "
                    f"at {_h(claim.get('verified_at'))}"
                )
            if claim.get("correction_note"):
                out.append(
                    f"<br>Correction history: "
                    f"{_h(claim['correction_note'])}"
                )
            out.append("</li>")
        out.append("</ul>")
    else:
        out.append("<p>No evidence claims recorded.</p>")

    geo = data["geo"]
    out.append("<h2>Geo overlay</h2>")
    if geo["demo_note"]:
        out.append(f'<div class="demo">{_h(geo["demo_note"])}</div>')
    out.append(
        f"<p>Features: {_h(geo['feature_count'])} across layers: "
        f"{_h(', '.join(geo['layers_present']) or 'none')}.</p><ul>"
    )
    for flag in geo["risk_flags"]:
        out.append(
            f"<li><strong>[{_h(flag['severity'])}] {_h(flag['flag'])}:</strong> "
            f"{_h(flag['detail'])}</li>"
        )
    out.append("</ul>")

    health = data["monitor_health"]
    summary = health["summary"]
    out.append("<h2>Monitor health</h2>")
    out.append(
        f"<p>Recent runs: {_h(summary['ok'])} ok, "
        f"{_h(summary['failed'])} failed, {_h(summary['partial'])} partial"
        + (f", {_h(summary['other'])} other" if summary["other"] else "")
        + f".</p><p>{_h(health['note'])}</p>"
    )
    if health["recent_runs"]:
        out.append(
            "<table><tr><th>Source</th><th>Started</th><th>Finished</th>"
            "<th>Status</th><th>Docs seen/new/changed</th><th>Error</th></tr>"
        )
        for run in health["recent_runs"]:
            status = run.get("status") or ""
            status_html = (
                f'<span class="failed">{_h(status)}</span>'
                if status.lower() == "failed" else f"<strong>{_h(status)}</strong>"
            )
            out.append(
                f"<tr><td>{_h(run.get('source'))}</td>"
                f"<td>{_h(run.get('started_at'))}</td>"
                f"<td>{_h(run.get('finished_at'))}</td>"
                f"<td>{status_html}</td>"
                f"<td>{_h(run.get('docs_seen'))}/{_h(run.get('docs_new'))}/"
                f"{_h(run.get('docs_changed'))}</td>"
                f"<td>{_h(run.get('error'))}</td></tr>"
            )
        out.append("</table>")
    out.append("</body></html>")
    return "\n".join(out)


def export_report(
    conn: sqlite3.Connection, permit_id: str, fmt: str = "md"
) -> str:
    """Export an evidence-backed report for a permit as md, html or json."""
    normalized = (fmt or "md").strip().lower()
    if normalized == "markdown":
        normalized = "md"
    if normalized not in REPORT_FORMATS:
        raise ValueError(
            f"fmt must be one of {REPORT_FORMATS}, got {fmt!r}"
        )
    data = report_data(conn, permit_id)
    if normalized == "json":
        return json.dumps(data, indent=2, default=str)
    if normalized == "html":
        return _render_html(data)
    return _render_md(data)
