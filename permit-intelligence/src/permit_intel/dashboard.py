"""ZQM Permit Intelligence dashboard (WS4).

Stdlib-only HTTP dashboard. Reads the contract SQLite schema directly
(read-only connections); the only cross-workstream import is a lazy,
optional import of ``permit_intel.reports`` for report export, with a
graceful dashboard-generated fallback summary when that module is absent.

Routes
------
GET /                              search + permit list + monitor-health banner
GET /permit/<id>                   permit detail (timeline, documents, RAI
                                   items + verdicts, consultant graph, geo
                                   overlay + inline SVG map, evidence claims)
GET /api/permits?q=                JSON permit search
GET /api/permit/<id>               JSON permit detail
GET /api/monitor                   JSON monitor runs + health summary
GET /permit/<id>/report?fmt=md|html|json   report download

No external CDN, fonts, or map tiles: all CSS/JS is inline and the map is
server-rendered SVG from ``geo_features.geometry_json`` polygons.
All database/user data is HTML-escaped before rendering.
"""

from __future__ import annotations

import argparse
import html
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

__all__ = ["make_server", "main"]

SEED_HINT = (
    "No permit data yet. Initialise and seed the demo database, then reload: "
    "PYTHONPATH=src python3 -m permit_intel.cli init && "
    "PYTHONPATH=src python3 -m permit_intel.cli seed && "
    "PYTHONPATH=src python3 -m permit_intel.cli analyze"
)

# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------


def esc(value) -> str:
    """HTML-escape any database/user value (None -> em dash placeholder)."""
    if value is None or value == "":
        return "&mdash;"
    return html.escape(str(value), quote=True)


def esc_attr(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _table_columns(conn, table: str) -> set[str]:
    """Column names for a table; empty on failure (callers treat absence as zero)."""
    try:
        rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    except sqlite3.Error:
        return set()
    return {str(row[1]) for row in rows}


def provenance_label(demo_docs, live_docs) -> str:
    """Honest demo/live label from document counts (not the raw flag)."""
    demo_docs = int(demo_docs or 0); live_docs = int(live_docs or 0)
    if demo_docs and live_docs:
        return f"mixed demo + live data ({demo_docs} demo / {live_docs} live docs)"
    if demo_docs:
        return "demo data"
    if live_docs:
        return "live-monitored data"
    return "provenance unknown (no documents)"


def _demo_badge(p) -> str:
    label = p.get("provenance_label")
    if not label:
        label = provenance_label(p.get("documents_demo"),
                                 p.get("documents_live"))
        if label.startswith("provenance unknown") and _truthy(p.get("is_demo")):
            label = "demo data"
    if label == "live-monitored data":
        return ""
    return f' <span class="badge badge-demo">{esc(label)}</span>'


def fmt_conf(value) -> str:
    if value is None:
        return "&mdash;"
    try:
        return f"{float(value) * 100:.0f}%"
    except (TypeError, ValueError):
        return esc(value)


def _truthy(value) -> bool:
    return value in (1, "1", True, "true", "True")


def _reference_label(doc: dict) -> str:
    mode = doc.get("reference_mode") or "unknown"
    if mode == "live_direct":
        source_id = doc.get("source_document_id")
        return f"live (source record {source_id})" if source_id else \
               "live (source record not recorded)"
    if mode == "local_copy":
        return "local copy (content or local path)"
    return "reference not classified"


CLASSIFICATION_LABELS = {
    "rai_letter": "RAI letter",
    "substantive_response": "Substantive response",
    "partial_response": "Partial response",
    "fee_receipt": "Fee receipt",
    "extension_request": "Extension request",
    "administrative": "Administrative",
    "permit_issued": "Permit issued",
    "tsr": "TSR",
    "plans": "Plans",
    "other": "Other",
    "unknown": "Unknown",
}


def classification_badge(classification) -> str:
    key = str(classification or "unknown").strip().lower()
    label = CLASSIFICATION_LABELS.get(key, key.replace("_", " ").title())
    if key == "fee_receipt":
        # Visually distinct on purpose: a fee receipt is never a
        # substantive response and must not read as one.
        return (
            '<span class="badge badge-fee" title="Payment/fee document only '
            '&mdash; not a substantive response">&#9888; Fee receipt &mdash; '
            "not a substantive response</span>"
        )
    return f'<span class="badge badge-{esc_attr(key)}">{esc(label)}</span>'


def status_badge(status) -> str:
    key = str(status or "unknown").strip().lower().replace(" ", "_")
    label = str(status or "unknown").replace("_", " ")
    return f'<span class="badge badge-status-{esc_attr(key)}">{esc(label)}</span>'


def verdict_badge(verdict) -> str:
    key = str(verdict or "").strip().lower()
    label = key.replace("_", " ") or "no verdict"
    extra = ""
    if key == "fee_only":
        extra = " (fee only &mdash; does not answer the item)"
    return f'<span class="badge badge-verdict-{esc_attr(key)}">{esc(label)}{extra}</span>'


# ---------------------------------------------------------------------------
# Database access (read-only, defensive about missing DB / tables)
# ---------------------------------------------------------------------------


def _connect_ro(db_path):
    """Open a read-only connection, or return None if the DB file is absent.

    Never creates a database file as a side effect of viewing the dashboard.
    """
    if db_path is None:
        return None
    if str(db_path) == ":memory:":
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        return conn
    path = Path(db_path).expanduser()
    if not path.is_file():
        return None
    uri = "file:" + quote(str(path.resolve())) + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn


def _tables(conn) -> set:
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    except sqlite3.Error:
        return set()
    return {r[0] for r in rows}


def _rows(conn, tables, table, sql, params=()):
    if table not in tables:
        return []
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    except sqlite3.Error:
        return []


def load_monitor(conn, tables) -> dict:
    """Monitor health. Absence of runs is 'unknown', never 'no activity'."""
    runs = _rows(
        conn,
        tables,
        "monitor_runs",
        "SELECT * FROM monitor_runs ORDER BY COALESCE(started_at,'') DESC, id DESC LIMIT 20",
    )
    failed = [r for r in runs if str(r.get("status") or "").lower() == "failed"]
    partial = [r for r in runs if str(r.get("status") or "").lower() == "partial"]
    if not runs:
        health = "unknown"
    elif failed:
        health = "failed"
    elif partial:
        health = "partial"
    else:
        health = "ok"
    return {
        "health": health,
        "runs": runs,
        "failed_count": len(failed),
        "partial_count": len(partial),
        "latest": runs[0] if runs else None,
    }


def load_permits(conn, tables, query="") -> list:
    if "permits" not in tables:
        return []
    doc_count = (
        "(SELECT COUNT(*) FROM documents d WHERE d.permit_id = p.id)"
        if "documents" in tables
        else "0"
    )
    open_rai = (
        "(SELECT COUNT(*) FROM rai_items r WHERE r.permit_id = p.id "
        "AND r.status IN ('open','partially_responded','unresolved_gap'))"
        if "rai_items" in tables
        else "0"
    )
    demo_docs = (
        "(SELECT COUNT(*) FROM documents d WHERE d.permit_id = p.id "
        "AND d.is_demo = 1)" if "documents" in tables else "0")
    live_docs = (
        "(SELECT COUNT(*) FROM documents d WHERE d.permit_id = p.id "
        "AND d.is_demo = 0)" if "documents" in tables else "0")
    doc_cols = (
        _table_columns(conn, "documents")
        if "documents" in tables else set()
    )
    def _mode_count(mode: str) -> str:
        if "documents" not in tables or "reference_mode" not in doc_cols:
            return "0"
        return (
            "(SELECT COUNT(*) FROM documents d WHERE d.permit_id = p.id "
            f"AND d.reference_mode = '{mode}')"
        )
    direct_docs = _mode_count("live_direct")
    local_docs = _mode_count("local_copy")
    unknown_docs = _mode_count("unknown")
    sql = (
        f"SELECT p.*, {doc_count} AS document_count, "
        f"{open_rai} AS open_rai_count, {demo_docs} AS documents_demo, "
        f"{live_docs} AS documents_live, {direct_docs} AS documents_live_direct, "
        f"{local_docs} AS documents_local_copy, "
        f"{unknown_docs} AS documents_reference_unknown FROM permits p"
    )
    params = []
    q = (query or "").strip()
    if q:
        escaped = (q.replace("\\", "\\\\").replace("%", "\\%")
                   .replace("_", "\\_"))
        like = f"%{escaped}%"
        sql += (
            " WHERE p.id LIKE ? ESCAPE '\\' OR p.title LIKE ? ESCAPE '\\'"
            " OR p.applicant_name LIKE ? ESCAPE '\\'"
            " OR p.permit_no LIKE ? ESCAPE '\\'"
            " OR p.county LIKE ? ESCAPE '\\'"
            " OR p.status LIKE ? ESCAPE '\\'"
            " OR p.agency LIKE ? ESCAPE '\\'"
        )
        params = [like] * 7
    sql += " ORDER BY COALESCE(p.last_seen,'') DESC, p.id"
    try:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    except sqlite3.Error:
        return []
    for row in rows:
        row["provenance_label"] = provenance_label(
            row.get("documents_demo"), row.get("documents_live"))
        if (row["provenance_label"].startswith("provenance unknown")
                and _truthy(row.get("is_demo"))):
            row["provenance_label"] = "demo data"
        row["is_demo"] = row["provenance_label"] != "live-monitored data"
    return rows


def load_permit_detail(conn, tables, permit_id):
    permits = _rows(
        conn, tables, "permits", "SELECT * FROM permits WHERE id = ?", (permit_id,)
    )
    if not permits:
        return None
    detail = {"permit": permits[0]}
    if "documents" in tables:
        counts = conn.execute(
            "SELECT SUM(is_demo = 1), SUM(is_demo = 0) FROM documents "
            "WHERE permit_id = ?", (permit_id,)).fetchone()
        demo_n, live_n = (counts[0] or 0), (counts[1] or 0)
        mode_counts = (
            conn.execute(
                "SELECT reference_mode, COUNT(*) FROM documents "
                "WHERE permit_id = ? GROUP BY reference_mode",
                (permit_id,)).fetchall()
            if "reference_mode" in _table_columns(conn, "documents") else []
        )
    else:
        demo_n = live_n = 0
        mode_counts = []
    direct_n = sum(int(n) for mode, n in mode_counts if mode == "live_direct")
    local_n = sum(int(n) for mode, n in mode_counts if mode == "local_copy")
    unknown_n = sum(int(n) for mode, n in mode_counts if mode == "unknown")
    detail["permit"]["documents_demo"] = demo_n
    detail["permit"]["documents_live"] = live_n
    detail["permit"]["documents_live_direct"] = direct_n
    detail["permit"]["documents_local_copy"] = local_n
    detail["permit"]["documents_reference_unknown"] = unknown_n
    detail["permit"]["provenance_label"] = provenance_label(demo_n, live_n)
    if (detail["permit"]["provenance_label"].startswith("provenance unknown")
            and _truthy(detail["permit"].get("is_demo"))):
        detail["permit"]["provenance_label"] = "demo data"
    detail["status_events"] = _rows(
        conn,
        tables,
        "status_events",
        "SELECT * FROM status_events WHERE permit_id = ? "
        "ORDER BY COALESCE(observed_at,''), id",
        (permit_id,),
    )
    detail["documents"] = _rows(
        conn,
        tables,
        "documents",
        "SELECT * FROM documents WHERE permit_id = ? "
        "ORDER BY COALESCE(published_at, retrieved_at, ''), id",
        (permit_id,),
    )
    detail["change_events"] = _rows(
        conn,
        tables,
        "change_events",
        "SELECT * FROM change_events WHERE permit_id = ? "
        "ORDER BY COALESCE(detected_at,''), id",
        (permit_id,),
    )
    detail["rai_items"] = _rows(
        conn,
        tables,
        "rai_items",
        "SELECT * FROM rai_items WHERE permit_id = ? ORDER BY item_no, id",
        (permit_id,),
    )
    if "reconciliations" in tables and "rai_items" in tables:
        detail["reconciliations"] = _rows(
            conn,
            tables,
            "reconciliations",
            "SELECT rec.*, ri.item_no AS item_no, "
            "doc.title AS response_title, doc.classification AS response_classification "
            "FROM reconciliations rec "
            "JOIN rai_items ri ON ri.id = rec.rai_item_id "
            "LEFT JOIN documents doc ON doc.id = rec.document_id "
            "WHERE ri.permit_id = ? ORDER BY ri.item_no, rec.id",
            (permit_id,),
        )
    else:
        detail["reconciliations"] = []
    if "relationships" in tables and "entities" in tables:
        detail["relationships"] = _rows(
            conn,
            tables,
            "relationships",
            "SELECT rel.*, e.name AS entity_name, e.kind AS entity_kind "
            "FROM relationships rel JOIN entities e ON e.id = rel.entity_id "
            "WHERE rel.permit_id = ? ORDER BY rel.role, e.name",
            (permit_id,),
        )
    else:
        detail["relationships"] = _rows(
            conn,
            tables,
            "relationships",
            "SELECT * FROM relationships WHERE permit_id = ? ORDER BY role",
            (permit_id,),
        )
    detail["evidence_claims"] = _rows(
        conn,
        tables,
        "evidence_claims",
        "SELECT * FROM evidence_claims WHERE permit_id = ? ORDER BY id",
        (permit_id,),
    )
    detail["geo_features"] = _rows(
        conn,
        tables,
        "geo_features",
        "SELECT * FROM geo_features WHERE permit_id = ? ORDER BY layer, name",
        (permit_id,),
    )
    detail["monitor"] = load_monitor(conn, tables)
    return detail


def load_opportunities(conn, tables) -> list:
    return _rows(
        conn,
        tables,
        "opportunities",
        "SELECT * FROM opportunities ORDER BY COALESCE(score,0) DESC, "
        "COALESCE(due_at,'') LIMIT 10",
    )


# ---------------------------------------------------------------------------
# Geometry -> inline SVG (no map tiles, no external requests)
# ---------------------------------------------------------------------------

LAYER_COLORS = {
    "parcel": "#2563eb",
    "wetland": "#0e7c61",
    "flood_zone": "#b45309",
    "watershed": "#6d28d9",
    "land_use": "#64748b",
}


def _is_position(obj) -> bool:
    return (
        isinstance(obj, (list, tuple))
        and len(obj) >= 2
        and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in obj[:2])
    )


def _rings_from_coords(coords) -> list:
    """Normalise GeoJSON-ish coordinate nesting into a list of rings."""
    if not isinstance(coords, (list, tuple)) or not coords:
        return []
    if _is_position(coords):
        return [[(float(coords[0]), float(coords[1]))]]
    if all(_is_position(p) for p in coords):
        return [[(float(p[0]), float(p[1])) for p in coords]]
    rings = []
    for child in coords:
        rings.extend(_rings_from_coords(child))
    return rings


def extract_rings(geometry_json) -> list:
    """Accept GeoJSON Polygon/MultiPolygon/Feature(/Collection), a bare
    coordinate array, or {'polygon': [...]} / {'ring': [...]} / {'points': [...]}."""
    if geometry_json is None:
        return []
    obj = geometry_json
    if isinstance(obj, str):
        try:
            obj = json.loads(obj)
        except (ValueError, TypeError):
            return []
    if isinstance(obj, dict):
        if "coordinates" in obj:
            return _rings_from_coords(obj["coordinates"])
        if "geometry" in obj:
            return extract_rings(obj["geometry"])
        if "features" in obj and isinstance(obj["features"], list):
            rings = []
            for feat in obj["features"]:
                rings.extend(extract_rings(feat))
            return rings
        for key in ("polygon", "ring", "points", "vertices"):
            if key in obj:
                return _rings_from_coords(obj[key])
        return []
    if isinstance(obj, (list, tuple)):
        return _rings_from_coords(obj)
    return []


def render_svg_map(features, permit) -> str:
    """Server-rendered SVG from geometry_json polygons (lon/lat, linear)."""
    layers = []  # (feature, rings)
    all_points = []
    for feat in features:
        rings = [r for r in extract_rings(feat.get("geometry_json")) if len(r) >= 2]
        if rings:
            layers.append((feat, rings))
            for ring in rings:
                all_points.extend(ring)
    lat, lon = permit.get("lat"), permit.get("lon")
    has_pin = isinstance(lat, (int, float)) and isinstance(lon, (int, float))
    if has_pin:
        all_points.append((float(lon), float(lat)))
    if not all_points:
        return (
            '<p class="muted">No geometry stored for this permit yet, so no '
            "map can be drawn. Geometry appears here once geo features are "
            "seeded or collected.</p>"
        )
    xs = [p[0] for p in all_points]
    ys = [p[1] for p in all_points]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    span_x = (max_x - min_x) or 0.001
    span_y = (max_y - min_y) or 0.001
    width, height, pad = 820, 460, 28

    def project(point):
        x = pad + (point[0] - min_x) / span_x * (width - 2 * pad)
        y = height - pad - (point[1] - min_y) / span_y * (height - 2 * pad)
        return f"{x:.1f},{y:.1f}"

    parts = [
        f'<svg class="map" viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Permit geometry map (schematic, not to survey scale)">',
        f'<rect x="0" y="0" width="{width}" height="{height}" class="map-bg"/>',
    ]
    # Draw larger-context layers first, parcel last (on top).
    order = {"watershed": 0, "land_use": 1, "flood_zone": 2, "wetland": 3, "parcel": 4}
    for feat, rings in sorted(layers, key=lambda fr: order.get(fr[0].get("layer"), 2)):
        color = LAYER_COLORS.get(str(feat.get("layer")), "#475569")
        title = esc(f"{feat.get('layer') or 'feature'}: {feat.get('name') or ''}")
        for ring in rings:
            points = " ".join(project(p) for p in ring)
            parts.append(
                f'<polygon points="{points}" fill="{color}" fill-opacity="0.28" '
                f'stroke="{color}" stroke-width="2"><title>{title}</title></polygon>'
            )
    if has_pin:
        cx, cy = project((float(lon), float(lat))).split(",")
        parts.append(
            f'<circle cx="{cx}" cy="{cy}" r="6" class="map-pin">'
            f"<title>Permit location {esc(lat)}, {esc(lon)}</title></circle>"
        )
    parts.append("</svg>")
    legend_items = []
    seen = []
    for feat, _ in layers:
        layer = str(feat.get("layer") or "feature")
        if layer not in seen:
            seen.append(layer)
            color = LAYER_COLORS.get(layer, "#475569")
            legend_items.append(
                f'<span class="legend"><span class="swatch" '
                f'style="background:{color}"></span>{esc(layer.replace("_", " "))}</span>'
            )
    legend = " ".join(legend_items)
    return (
        "".join(parts)
        + f'<p class="map-legend">{legend}</p>'
        + '<p class="muted small">Schematic SVG rendered from stored '
        "geometry_json polygons (linear lon/lat projection, no external map "
        "tiles). Not a survey; verify boundaries against source data.</p>"
    )


# ---------------------------------------------------------------------------
# HTML rendering
# ---------------------------------------------------------------------------

CSS = """
:root{--ink:#14202b;--muted:#5b6b7a;--line:#d8e0e8;--bg:#f4f7fa;--card:#fff;
--navy:#0f2a43;--teal:#0e7c61;--amber:#92400e;--amber-bg:#fef3c7;
--red:#991b1b;--red-bg:#fee2e2;--green:#166534;--green-bg:#dcfce7}
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,"Segoe UI",Roboto,
Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg);line-height:1.45}
header{background:var(--navy);color:#fff;padding:18px 28px}
header a{color:#fff;text-decoration:none}header .brand{font-size:20px;font-weight:700}
header .tag{color:#bcd2e6;font-size:13px;margin-top:2px}
main{max-width:1120px;margin:0 auto;padding:24px 20px 48px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;
padding:18px 20px;margin:16px 0;box-shadow:0 1px 2px rgba(15,42,67,.05)}
h1{font-size:24px;margin:6px 0}h2{font-size:17px;margin:4px 0 12px;color:var(--navy)}
h3{font-size:14px;margin:14px 0 8px}.muted{color:var(--muted)}.small{font-size:12.5px}
table{border-collapse:collapse;width:100%;font-size:13.5px}
th,td{border-bottom:1px solid var(--line);padding:8px 9px;text-align:left;vertical-align:top}
th{color:var(--muted);font-weight:600;font-size:12px;text-transform:uppercase;letter-spacing:.04em}
tr.fee-row{background:#fff7ed}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;font-size:11.5px;
font-weight:600;background:#e2e8f0;color:#334155;white-space:nowrap}
.badge-fee{background:var(--amber-bg);color:var(--amber);border:1.5px dashed var(--amber)}
.badge-rai_letter{background:#dbeafe;color:#1e40af}
.badge-substantive_response{background:var(--green-bg);color:var(--green)}
.badge-partial_response{background:#fef9c3;color:#854d0e}
.badge-permit_issued{background:#ccfbf1;color:#115e59}
.badge-tsr{background:#ede9fe;color:#5b21b6}
.badge-verdict-addresses{background:var(--green-bg);color:var(--green)}
.badge-verdict-partially_addresses{background:#fef9c3;color:#854d0e}
.badge-verdict-does_not_address,.badge-verdict-fee_only{background:var(--red-bg);color:var(--red)}
.badge-uncertain{background:var(--amber-bg);color:var(--amber);border:1px solid var(--amber)}
.badge-demo{background:#f1f5f9;color:#475569;border:1px solid var(--line)}
.banner{border-radius:10px;padding:14px 18px;margin:16px 0;border:1px solid}
.banner-ok{background:var(--green-bg);border-color:#86efac;color:#14532d}
.banner-failed{background:var(--red-bg);border-color:#fca5a5;color:#7f1d1d}
.banner-partial,.banner-unknown{background:var(--amber-bg);border-color:#fcd34d;color:#78350f}
.banner strong{text-transform:uppercase;letter-spacing:.03em}
.search{display:flex;gap:10px}.search input{flex:1;padding:11px 14px;font-size:15px;
border:1px solid var(--line);border-radius:8px}
.search button,.btn{padding:11px 18px;background:var(--teal);color:#fff;border:0;
border-radius:8px;font-size:14px;font-weight:600;cursor:pointer;text-decoration:none;display:inline-block}
.btn-secondary{background:var(--navy)}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
.stat{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.stat .n{font-size:26px;font-weight:700;color:var(--navy)}
.stat .l{color:var(--muted);font-size:12.5px;text-transform:uppercase;letter-spacing:.04em}
.timeline{list-style:none;margin:0;padding:0 0 0 18px;border-left:2px solid var(--line)}
.timeline li{padding:6px 0 6px 10px;position:relative}
.timeline li::before{content:"";position:absolute;left:-24px;top:13px;width:9px;height:9px;
border-radius:50%;background:var(--teal)}
.map{width:100%;height:auto;border:1px solid var(--line);border-radius:8px}
.map-bg{fill:#eef4f8}.map-pin{fill:#dc2626;stroke:#fff;stroke-width:2}
.swatch{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.legend{margin-right:14px;font-size:13px}
code{background:#eef2f7;padding:1px 5px;border-radius:4px;font-size:12.5px}
footer{color:var(--muted);font-size:12.5px;max-width:1120px;margin:0 auto;padding:0 20px 32px}
a{color:#0b5cad}
"""

JS = """
(function(){
  var input=document.getElementById('q'); if(!input) return;
  var tbody=document.getElementById('permit-rows'); var timer=null;
  function cell(text){var td=document.createElement('td');td.textContent=text||'\\u2014';return td;}
  input.addEventListener('input',function(){
    clearTimeout(timer);
    timer=setTimeout(function(){
      fetch('/api/permits?q='+encodeURIComponent(input.value))
        .then(function(r){return r.json();})
        .then(function(data){
          tbody.textContent='';
          (data.permits||[]).forEach(function(p){
            var tr=document.createElement('tr');
            var td=document.createElement('td');
            var a=document.createElement('a');
            a.href='/permit/'+encodeURIComponent(p.id);
            a.textContent=p.title||p.id; td.appendChild(a);
            var sub=document.createElement('div'); sub.className='muted small';
            sub.textContent=p.id+(p.provenance_label?' \\u00b7 '+p.provenance_label:'');
            td.appendChild(sub); tr.appendChild(td);
            tr.appendChild(cell(p.applicant_name));
            tr.appendChild(cell(p.status));
            tr.appendChild(cell(p.county));
            tr.appendChild(cell(String(p.document_count==null?'\\u2014':p.document_count)));
            tr.appendChild(cell(String(p.open_rai_count==null?'\\u2014':p.open_rai_count)));
            tr.appendChild(cell(p.last_seen));
            tbody.appendChild(tr);
          });
          if(!(data.permits||[]).length){
            var tr=document.createElement('tr'); var td=cell('No permits match this search.');
            td.colSpan=7; tr.appendChild(td); tbody.appendChild(tr);
          }
        }).catch(function(){/* server-rendered list remains as fallback */});
    },250);
  });
})();
"""


def page(title, body) -> str:
    return (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{esc(title)} &middot; ZQM Permit Intelligence</title>"
        f"<style>{CSS}</style></head><body>"
        '<header><a class="brand" href="/">ZQM Permit Intelligence</a>'
        '<div class="tag">Permit &amp; RAI monitoring for environmental '
        "consulting teams &mdash; every claim tied to its source document.</div>"
        "</header>"
        f"<main>{body}</main>"
        "<footer>ZQM is Alex Zelenski&rsquo;s portfolio pen name, not a "
        "registered entity. Demo records are labeled as demo. Extraction is "
        "heuristic and confidence-scored; verify against source documents "
        "before acting.</footer>"
        f"<script>{JS}</script></body></html>"
    )


def monitor_banner(monitor) -> str:
    health = monitor["health"]
    runs = monitor["runs"]
    if health == "unknown":
        return (
            '<div class="banner banner-unknown" role="alert">'
            "<strong>Monitoring status unknown.</strong> No monitor runs are "
            "recorded, so silence here does <em>not</em> mean &ldquo;no "
            "activity&rdquo; &mdash; it means monitoring has not run (or has "
            "not reported). Run the seed/monitor step, then reload.</div>"
        )
    if health in ("failed", "partial"):
        bad = [r for r in runs if str(r.get("status")).lower() in ("failed", "partial")]
        items = "".join(
            f"<li>{esc(r.get('source'))} &mdash; {esc(r.get('status'))} "
            f"at {esc(r.get('started_at'))}"
            + (f": {esc(r.get('error'))}" if r.get("error") else "")
            + "</li>"
            for r in bad[:5]
        )
        label = "Monitor failure" if health == "failed" else "Monitor partially failed"
        return (
            f'<div class="banner banner-{health}" role="alert">'
            f"<strong>{label}.</strong> {monitor['failed_count']} failed and "
            f"{monitor['partial_count']} partial run(s) in the recent record. "
            "Permit data below may be stale &mdash; a failed check is never "
            f"reported as &ldquo;no activity.&rdquo;<ul>{items}</ul></div>"
        )
    latest = monitor["latest"] or {}
    return (
        '<div class="banner banner-ok"><strong>Monitoring healthy.</strong> '
        f"Latest run: {esc(latest.get('source'))} at "
        f"{esc(latest.get('started_at'))} &mdash; "
        f"{esc(latest.get('docs_seen'))} documents seen, "
        f"{esc(latest.get('docs_new'))} new, "
        f"{esc(latest.get('docs_changed'))} changed.</div>"
    )


def _mode_breakdown(p) -> str:
    """Small subtitle showing live-direct/local-copy/unknown document counts."""
    if not any(
        p.get(k) not in (None, 0, "0")
        for k in ("documents_live_direct", "documents_local_copy",
                  "documents_reference_unknown")
    ):
        return ""
    parts = []
    for key, label in (
        ("documents_live_direct", "live"),
        ("documents_local_copy", "local copy"),
        ("documents_reference_unknown", "unknown"),
    ):
        n = int(p.get(key) or 0)
        if n:
            parts.append(f"{n} {label}")
    return f'<div class="muted tiny">docs: {" / ".join(parts)}</div>'


def _permit_row(p) -> str:
    demo = _demo_badge(p)
    return (
        "<tr>"
        f'<td><a href="/permit/{quote(str(p.get("id")), safe="")}">{esc(p.get("title") or p.get("id"))}</a>'
        f'<div class="muted small">{esc(p.get("id"))}{demo}</div></td>'
        f"<td>{esc(p.get('applicant_name'))}</td>"
        f"<td>{status_badge(p.get('status'))}</td>"
        f"<td>{esc(p.get('county'))}</td>"
        f"<td>{esc(p.get('document_count'))}"
        + _mode_breakdown(p)
        + "</td>"
        f"<td>{esc(p.get('open_rai_count'))}</td>"
        f"<td>{esc(p.get('last_seen'))}</td>"
        "</tr>"
    )


def render_home(permits, monitor, opportunities, query, db_state) -> str:
    parts = ["<h1>Tracked permits</h1>", monitor_banner(monitor)]
    if db_state:
        parts.append(
            f'<div class="card"><h2>Getting started</h2><p>{esc(db_state)}</p>'
            f"<p><code>{esc(SEED_HINT)}</code></p></div>"
        )
    total_docs = sum(int(p.get("document_count") or 0) for p in permits)
    total_open = sum(int(p.get("open_rai_count") or 0) for p in permits)
    parts.append(
        '<div class="grid">'
        f'<div class="stat"><div class="n">{len(permits)}</div>'
        '<div class="l">Permits shown</div></div>'
        f'<div class="stat"><div class="n">{total_docs}</div>'
        '<div class="l">Documents tracked</div></div>'
        f'<div class="stat"><div class="n">{total_open}</div>'
        '<div class="l">Open RAI items</div></div>'
        f'<div class="stat"><div class="n">{esc(monitor["health"])}</div>'
        '<div class="l">Monitor health</div></div></div>'
    )
    parts.append(
        '<div class="card"><form class="search" method="get" action="/">'
        f'<input id="q" name="q" type="search" value="{esc_attr(query)}" '
        'placeholder="Search by permit, applicant, county, status&hellip;" '
        'aria-label="Search permits">'
        '<button type="submit">Search</button></form>'
        '<table><thead><tr><th>Permit</th><th>Applicant</th><th>Status</th>'
        "<th>County</th><th>Docs</th><th>Open RAI</th><th>Last seen</th>"
        '</tr></thead><tbody id="permit-rows">'
    )
    if permits:
        parts.extend(_permit_row(p) for p in permits)
    else:
        parts.append(
            '<tr><td colspan="7" class="muted">No permits to show. '
            + (esc(SEED_HINT) if not query else "Try a different search.")
            + "</td></tr>"
        )
    parts.append("</tbody></table></div>")
    if opportunities:
        rows = "".join(
            "<tr>"
            f"<td>{esc(o.get('title'))}"
            + (' <span class="badge badge-demo">demo</span>' if _truthy(o.get("is_demo")) else "")
            + f"</td><td>{esc(o.get('source'))}</td><td>{esc(o.get('due_at'))}</td>"
            f"<td>{esc(o.get('score'))}</td><td>{esc(o.get('score_rationale'))}</td></tr>"
            for o in opportunities
        )
        parts.append(
            '<div class="card"><h2>Opportunity radar</h2>'
            "<table><thead><tr><th>Opportunity</th><th>Source</th><th>Due</th>"
            f"<th>Score</th><th>Why</th></tr></thead><tbody>{rows}</tbody></table></div>"
        )
    return page("Tracked permits", "".join(parts))


def render_permit(detail) -> str:
    p = detail["permit"]
    pid = str(p.get("id"))
    demo = _demo_badge(p)
    parts = [
        '<p><a href="/">&larr; All permits</a></p>',
        f"<h1>{esc(p.get('title') or pid)}{demo}</h1>",
        f'<p class="muted">{esc(pid)} &middot; {esc(p.get("agency"))} '
        f"permit {esc(p.get('permit_no'))} seq {esc(p.get('sequence'))} "
        f"&middot; {esc(p.get('county'))} County &middot; applicant "
        f"{esc(p.get('applicant_name'))}</p>",
        f"<p>Status: {status_badge(p.get('status'))} "
        f'<span class="muted small">first seen {esc(p.get("first_seen"))}, '
        f'last seen {esc(p.get("last_seen"))}</span></p>',
        monitor_banner(detail["monitor"]),
        '<p>Download evidence report: '
        + " &middot; ".join(
            f'<a class="btn btn-secondary" href="/permit/{quote(pid, safe="")}'
            f'/report?fmt={fmt}">{fmt.upper()}</a>'
            for fmt in ("md", "html", "json")
        )
        + "</p>",
    ]
    if p.get("source_url"):
        parts.append(
            f'<p class="small">Source: <a href="{esc_attr(p.get("source_url"))}" '
            f'rel="noopener noreferrer">{esc(p.get("source_url"))}</a></p>'
        )

    # Status timeline (+ change events)
    parts.append('<div class="card"><h2>Status timeline</h2>')
    if detail["status_events"]:
        items = "".join(
            "<li>"
            f"<strong>{esc(e.get('observed_at'))}</strong> &mdash; "
            f"{esc(e.get('old_status') or 'new')} &rarr; "
            f"{status_badge(e.get('new_status'))}"
            + (f' <span class="muted">{esc(e.get("note"))}</span>' if e.get("note") else "")
            + "</li>"
            for e in detail["status_events"]
        )
        parts.append(f'<ul class="timeline">{items}</ul>')
    else:
        parts.append('<p class="muted">No status events recorded yet.</p>')
    if detail["change_events"]:
        rows = "".join(
            f"<tr><td>{esc(c.get('detected_at'))}</td><td>{esc(c.get('kind'))}</td>"
            f"<td>{esc(c.get('detail'))}</td></tr>"
            for c in detail["change_events"]
        )
        parts.append(
            "<h3>Document / record changes</h3><table><thead><tr><th>Detected</th>"
            f"<th>Kind</th><th>Detail</th></tr></thead><tbody>{rows}</tbody></table>"
        )
    parts.append("</div>")

    # Documents
    parts.append('<div class="card"><h2>Documents</h2>')
    if detail["documents"]:
        rows = []
        for d in detail["documents"]:
            cls = str(d.get("classification") or "unknown").lower()
            row_class = ' class="fee-row"' if cls == "fee_receipt" else ""
            title = esc(d.get("title"))
            if d.get("source_url"):
                title = (
                    f'<a href="{esc_attr(d.get("source_url"))}" '
                    f'rel="noopener noreferrer">{title}</a>'
                )
            rows.append(
                f"<tr{row_class}><td>{title}"
                f'<div class="muted small">doc #{esc(d.get("id"))}'
                + (' &middot; demo' if _truthy(d.get("is_demo")) else "")
                + f"</div></td><td>{classification_badge(cls)}"
                f'<div class="muted small">confidence {fmt_conf(d.get("classification_confidence"))}</div></td>'
                f"<td>{esc(d.get('doc_type'))}</td>"
                f"<td>{esc(_reference_label(d))}</td>"
                f"<td>{esc(d.get('published_at') or d.get('retrieved_at'))}</td></tr>"
            )
        parts.append(
            "<table><thead><tr><th>Title</th><th>Classification</th><th>Type</th>"
            f"<th>Reference</th><th>Date</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
            '<p class="muted small">Fee receipts are highlighted and never '
            "counted as substantive RAI responses.</p>"
        )
    else:
        parts.append('<p class="muted">No documents stored for this permit yet.</p>')
    parts.append("</div>")

    # RAI items + reconciliation verdicts
    parts.append('<div class="card"><h2>RAI items &amp; reconciliation</h2>')
    verdicts_by_item = {}
    for rec in detail["reconciliations"]:
        verdicts_by_item.setdefault(rec.get("rai_item_id"), []).append(rec)
    if detail["rai_items"]:
        rows = []
        for item in detail["rai_items"]:
            recs = verdicts_by_item.get(item.get("id"), [])
            if recs:
                verdict_html = "<br>".join(
                    verdict_badge(r.get("verdict"))
                    + f' <span class="muted small">vs {esc(r.get("response_title") or ("doc #" + str(r.get("document_id"))))}'
                    f" ({fmt_conf(r.get('confidence'))})"
                    + (f" &mdash; {esc(r.get('rationale'))}" if r.get("rationale") else "")
                    + "</span>"
                    for r in recs
                )
            else:
                verdict_html = '<span class="muted">no response reconciled yet</span>'
            rows.append(
                f"<tr><td><strong>{esc(item.get('item_no'))}</strong></td>"
                f"<td>{esc(item.get('text'))}"
                f'<div class="muted small">{esc(item.get("discipline"))} &middot; '
                f"deliverable: {esc(item.get('deliverable'))} &middot; deadline: "
                f"{esc(item.get('deadline'))} &middot; extraction confidence "
                f"{fmt_conf(item.get('confidence'))}</div></td>"
                f"<td>{status_badge(item.get('status'))}</td>"
                f"<td>{verdict_html}</td></tr>"
            )
        parts.append(
            "<table><thead><tr><th>#</th><th>RAI item</th><th>Status</th>"
            f"<th>Reconciliation verdicts</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
        )
    else:
        parts.append(
            '<p class="muted">No RAI items extracted yet. Items appear after '
            "an RAI letter is ingested and processed.</p>"
        )
    parts.append("</div>")

    # Consultant / relationship graph table
    parts.append('<div class="card"><h2>Consultant &amp; party graph</h2>')
    if detail["relationships"]:
        rows = []
        for rel in detail["relationships"]:
            uncertain = _truthy(rel.get("uncertain")) or (
                isinstance(rel.get("confidence"), (int, float))
                and rel["confidence"] < 0.7
            )
            flag = (
                ' <span class="badge badge-uncertain">uncertain &mdash; verify</span>'
                if uncertain
                else ""
            )
            rows.append(
                f"<tr><td>{esc(rel.get('entity_name'))}{flag}"
                f'<div class="muted small">{esc(rel.get("entity_kind"))}</div></td>'
                f"<td>{esc(str(rel.get('role') or '').replace('_', ' '))}</td>"
                f"<td>{fmt_conf(rel.get('confidence'))}</td>"
                f"<td>{esc(rel.get('note'))}"
                + (
                    f'<div class="muted small">evidence doc #{esc(rel.get("evidence_document_id"))}</div>'
                    if rel.get("evidence_document_id")
                    else ""
                )
                + "</td></tr>"
            )
        parts.append(
            "<table><thead><tr><th>Entity</th><th>Role</th><th>Confidence</th>"
            f"<th>Evidence / note</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
            '<p class="muted small">Relationships below 70% confidence are '
            "flagged uncertain and are never asserted as fact.</p>"
        )
    else:
        parts.append('<p class="muted">No relationships extracted yet.</p>')
    parts.append("</div>")

    # Geo overlay + SVG map
    features = detail["geo_features"]
    parts.append('<div class="card"><h2>Geo overlay</h2>')
    if features:
        by_layer = {}
        for f in features:
            by_layer.setdefault(str(f.get("layer") or "other"), []).append(f)
        summary = " &middot; ".join(
            f"<strong>{esc(layer.replace('_', ' '))}</strong>: {len(items)}"
            for layer, items in sorted(by_layer.items())
        )
        parts.append(f"<p>{summary}</p>")
        if _truthy(p.get("is_demo")):
            parts.append(
                '<p class="muted small">Demo geo data &mdash; illustrative '
                "polygons, not surveyed boundaries or regulatory determinations.</p>"
            )
        rows = []
        for f in features:
            attrs = f.get("attributes_json")
            if isinstance(attrs, str):
                try:
                    attrs = json.loads(attrs)
                except ValueError:
                    attrs = {"raw": attrs}
            attr_text = ""
            if isinstance(attrs, dict) and attrs:
                attr_text = "; ".join(
                    f"{k}: {v}" for k, v in list(attrs.items())[:6]
                )
            rows.append(
                f"<tr><td>{esc(str(f.get('layer') or '').replace('_', ' '))}</td>"
                f"<td>{esc(f.get('name'))}</td><td>{esc(attr_text)}</td>"
                f"<td>{esc(f.get('source'))}</td></tr>"
            )
        parts.append(
            "<table><thead><tr><th>Layer</th><th>Feature</th><th>Attributes</th>"
            f"<th>Source</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
        )
    else:
        parts.append('<p class="muted">No geo features stored for this permit yet.</p>')
    parts.append(render_svg_map(features, p))
    parts.append("</div>")

    # Evidence claims
    parts.append('<div class="card"><h2>Evidence claims</h2>')
    if detail["evidence_claims"]:
        rows = []
        for c in detail["evidence_claims"]:
            rows.append(
                f"<tr><td>{esc(c.get('claim'))}"
                + (
                    f'<div class="muted small">correction: {esc(c.get("correction_note"))}</div>'
                    if c.get("correction_note")
                    else ""
                )
                + f"</td><td>{status_badge(c.get('status'))}</td>"
                f"<td>{fmt_conf(c.get('confidence'))}</td>"
                f"<td>doc #{esc(c.get('source_document_id'))}"
                f'<div class="muted small">retrieved {esc(c.get("retrieved_at"))}</div></td></tr>'
            )
        parts.append(
            "<table><thead><tr><th>Claim</th><th>Status</th><th>Confidence</th>"
            f"<th>Provenance</th></tr></thead><tbody>{''.join(rows)}</tbody></table>"
        )
    else:
        parts.append('<p class="muted">No evidence claims recorded yet.</p>')
    parts.append("</div>")

    return page(str(p.get("title") or pid), "".join(parts))


# ---------------------------------------------------------------------------
# Report export (lazy optional import + graceful fallback)
# ---------------------------------------------------------------------------


def _fallback_report(detail, fmt, reason) -> str:
    """Dashboard-generated summary used when permit_intel.reports is absent."""
    p = detail["permit"]
    message = (
        "Full evidence report generator (permit_intel.reports) is not "
        f"available in this build ({reason}). Showing a dashboard-generated "
        "summary instead; no data has been omitted silently."
    )
    if fmt == "json":
        return json.dumps(
            {"fallback": True, "message": message, "permit": p,
             "documents": detail["documents"], "rai_items": detail["rai_items"],
             "reconciliations": detail["reconciliations"],
             "relationships": detail["relationships"],
             "evidence_claims": detail["evidence_claims"],
             "monitor_health": detail["monitor"]["health"]},
            indent=2, default=str,
        )
    lines = [
        f"# Permit report: {p.get('title') or p.get('id')}",
        "",
        f"> {message}",
        "",
        f"- Permit: {p.get('id')} ({p.get('agency')} {p.get('permit_no')} "
        f"seq {p.get('sequence')})",
        f"- Applicant: {p.get('applicant_name')}",
        f"- Status: {p.get('status')}",
        f"- County: {p.get('county')}",
        f"- Data provenance: {p.get('provenance_label') or 'unknown'}",
        f"- Monitor health: {detail['monitor']['health']}",
        "",
        "## Documents",
    ]
    for d in detail["documents"]:
        lines.append(
            f"- [{d.get('classification') or 'unknown'}] {d.get('title')} "
            f"(doc #{d.get('id')})"
        )
    lines += ["", "## RAI items"]
    for item in detail["rai_items"]:
        lines.append(
            f"- Item {item.get('item_no')} [{item.get('status')}]: {item.get('text')}"
        )
    if fmt == "html":
        body = (
            f"<h1>Permit report: {esc(p.get('title') or p.get('id'))}</h1>"
            f'<div class="banner banner-unknown">{esc(message)}</div>'
            f"<pre>{esc(chr(10).join(lines))}</pre>"
        )
        return page("Permit report", body)
    return "\n".join(lines) + "\n"


def build_report(db_path, detail, fmt) -> str:
    """Use WS3 reports.export_report when present; else the fallback."""
    try:
        from permit_intel import reports  # lazy, optional cross-WS import

        export = getattr(reports, "export_report", None)
        if export is None:
            raise ImportError("permit_intel.reports has no export_report")
        conn = _connect_ro(db_path)
        if conn is None:
            raise RuntimeError("database unavailable")
        try:
            return export(conn, detail["permit"]["id"], fmt=fmt)
        finally:
            conn.close()
    except Exception as exc:  # absent module or export failure: be explicit
        return _fallback_report(detail, fmt, f"{type(exc).__name__}: {exc}")


# ---------------------------------------------------------------------------
# HTTP server
# ---------------------------------------------------------------------------

REPORT_CONTENT_TYPES = {
    "md": "text/markdown; charset=utf-8",
    "html": "text/html; charset=utf-8",
    "json": "application/json; charset=utf-8",
}



def _phase2_fragments(conn, detail) -> str:
    """RAI timeline + sequence timeline + status signals (phase 2).

    Each fragment is best-effort: a failure renders a visible note,
    never a silent omission or a 500 for the whole page.
    """
    permit = detail.get("permit") or {}
    permit_id = permit.get("id")
    parts = []
    try:
        from .rai_analytics import render_rai_timeline
        parts.append(render_rai_timeline(conn, permit_id))
    except Exception as exc:
        parts.append(f"<section><h2>RAI timeline</h2><p>Unavailable: "
                     f"{esc(type(exc).__name__)}: {esc(exc)}</p></section>")
    try:
        from .permit_analytics import (render_sequence_timeline,
                                       status_signals)
        signals = status_signals(conn, permit_id)
        rows = "".join(
            "<tr>"
            f"<td>{esc(sig.get('signal'))}</td>"
            f"<td>{esc(sig.get('kind'))}</td>"
            f"<td>{esc(fmt_conf(sig.get('confidence')))}</td>"
            f"<td>{esc(sig.get('rationale'))}</td>"
            "</tr>" for sig in signals)
        parts.append(
            "<section><h2>Status signals</h2>"
            "<p>Stated signals come from stored/indexed records; "
            "inferred signals are labeled inference with evidence, "
            "never asserted status.</p>"
            "<table><thead><tr><th>Signal</th><th>Kind</th>"
            "<th>Confidence</th><th>Rationale</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></section>")
        if permit.get("permit_no"):
            parts.append(render_sequence_timeline(
                conn, permit["permit_no"]))
    except Exception as exc:
        parts.append(f"<section><h2>Permit timeline</h2><p>Unavailable: "
                     f"{esc(type(exc).__name__)}: {esc(exc)}</p></section>")
    return "".join(parts)

def make_server(db_path, host="127.0.0.1", port=8765) -> ThreadingHTTPServer:
    """Create (but do not start) the dashboard server.

    ``db_path`` is the SQLite file path (contract default
    ``data/permit_intel.db``). A missing/empty database renders a clear
    "run seed" message instead of erroring.
    """

    class Handler(BaseHTTPRequestHandler):
        server_version = "PermitIntelDashboard/1.0"

        # -- plumbing ------------------------------------------------------
        def log_message(self, format, *args):  # keep demo/test output clean
            pass

        def _send(self, status, body, content_type="text/html; charset=utf-8",
                  extra_headers=None):
            payload = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; style-src 'unsafe-inline'; "
                "script-src 'unsafe-inline'; img-src data:; "
                "frame-ancestors 'none'",
            )
            self.send_header("Cache-Control", "no-store")
            for key, value in (extra_headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(payload)

        def _send_json(self, status, obj):
            self._send(status, json.dumps(obj, indent=2, default=str),
                       "application/json; charset=utf-8")

        def _open(self):
            """(conn, tables, db_state_message) — conn may be None."""
            conn = _connect_ro(db_path)
            if conn is None:
                return None, set(), (
                    f"Database not found at {db_path}. {SEED_HINT}"
                )
            tables = _tables(conn)
            if "permits" not in tables:
                return conn, tables, (
                    "Database exists but has no permit tables yet. " + SEED_HINT
                )
            return conn, tables, ""

        # -- routes --------------------------------------------------------
        def do_GET(self):  # noqa: N802 (stdlib handler API)
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            params = parse_qs(parsed.query)
            try:
                if path == "/":
                    self._home(params)
                elif path == "/api/permits":
                    self._api_permits(params)
                elif path == "/api/monitor":
                    self._api_monitor()
                elif path.startswith("/api/permit/"):
                    self._api_permit(unquote(path[len("/api/permit/"):]))
                elif path.startswith("/permit/") and path.endswith("/report"):
                    permit_id = unquote(path[len("/permit/"):-len("/report")])
                    self._report(permit_id, params)
                elif path.startswith("/permit/"):
                    self._permit(unquote(path[len("/permit/"):]))
                else:
                    self._send_json(404, {"error": "not found", "path": path})
            except BrokenPipeError:
                pass
            except Exception as exc:  # never leak a stack trace to the browser
                self._send_json(500, {"error": "internal error",
                                      "detail": f"{type(exc).__name__}: {exc}"})

        def _home(self, params):
            query = (params.get("q") or [""])[0]
            conn, tables, db_state = self._open()
            if conn is None:
                monitor = load_monitor_empty()
                self._send(200, render_home([], monitor, [], query, db_state))
                return
            try:
                permits = load_permits(conn, tables, query)
                if not permits and not query and not db_state:
                    db_state = "The database is empty. " + SEED_HINT
                body = render_home(
                    permits, load_monitor(conn, tables),
                    load_opportunities(conn, tables), query, db_state,
                )
            finally:
                conn.close()
            self._send(200, body)

        def _permit(self, permit_id):
            conn, tables, db_state = self._open()
            if conn is None:
                self._send(200, page("No data", f"<h1>No data yet</h1>"
                                     f"<p>{esc(db_state)}</p>"))
                return
            fragments = ""
            try:
                detail = load_permit_detail(conn, tables, permit_id)
                if detail is not None:
                    fragments = _phase2_fragments(conn, detail)
            finally:
                conn.close()
            if detail is None:
                self._send(404, page(
                    "Permit not found",
                    f"<h1>Permit not found</h1><p>No permit with id "
                    f"<code>{esc(permit_id)}</code>. "
                    f'<a href="/">Back to tracked permits</a>.</p>',
                ))
                return
            body = render_permit(detail)
            if fragments:
                body = body.replace("</main>", fragments + "</main>", 1)
            self._send(200, body)

        def _api_permits(self, params):
            query = (params.get("q") or [""])[0]
            conn, tables, db_state = self._open()
            if conn is None:
                self._send_json(200, {"permits": [], "count": 0,
                                      "db_state": db_state})
                return
            try:
                permits = load_permits(conn, tables, query)
                monitor = load_monitor(conn, tables)
            finally:
                conn.close()
            self._send_json(200, {
                "permits": permits, "count": len(permits), "query": query,
                "monitor_health": monitor["health"],
            })

        def _api_permit(self, permit_id):
            conn, tables, db_state = self._open()
            if conn is None:
                self._send_json(404, {"error": "database unavailable",
                                      "db_state": db_state})
                return
            try:
                detail = load_permit_detail(conn, tables, permit_id)
            finally:
                conn.close()
            if detail is None:
                self._send_json(404, {"error": "permit not found",
                                      "permit_id": permit_id})
                return
            # geometry_json/attributes_json stay as stored strings in JSON.
            self._send_json(200, detail)

        def _api_monitor(self):
            conn, tables, db_state = self._open()
            if conn is None:
                monitor = load_monitor_empty()
                monitor["db_state"] = db_state
                self._send_json(200, monitor)
                return
            try:
                monitor = load_monitor(conn, tables)
            finally:
                conn.close()
            self._send_json(200, monitor)

        def _report(self, permit_id, params):
            fmt = (params.get("fmt") or ["md"])[0].lower()
            if fmt not in REPORT_CONTENT_TYPES:
                self._send_json(400, {"error": "fmt must be md, html, or json"})
                return
            conn, tables, db_state = self._open()
            if conn is None:
                self._send_json(404, {"error": "database unavailable",
                                      "db_state": db_state})
                return
            try:
                detail = load_permit_detail(conn, tables, permit_id)
            finally:
                conn.close()
            if detail is None:
                self._send_json(404, {"error": "permit not found",
                                      "permit_id": permit_id})
                return
            body = build_report(db_path, detail, fmt)
            filename = f"{permit_id}-report.{fmt}"
            self._send(
                200, body, REPORT_CONTENT_TYPES[fmt],
                {"Content-Disposition": f'attachment; filename="{filename}"'},
            )

    return ThreadingHTTPServer((host, port), Handler)


def load_monitor_empty() -> dict:
    return {"health": "unknown", "runs": [], "failed_count": 0,
            "partial_count": 0, "latest": None}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="permit_intel.dashboard",
        description="Serve the ZQM Permit Intelligence dashboard.",
    )
    parser.add_argument("--db", default="data/permit_intel.db",
                        help="SQLite database path (default data/permit_intel.db)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    server = make_server(args.db, args.host, args.port)
    print(f"ZQM Permit Intelligence dashboard: http://{args.host}:{args.port}/ "
          f"(db: {args.db}) — Ctrl-C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
