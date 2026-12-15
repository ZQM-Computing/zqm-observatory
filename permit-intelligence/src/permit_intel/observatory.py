"""ZQM Observatory integration layer.

Permit Intelligence is positioned as an Observatory data product: the
regulatory-records (OSINT) line, with the geospatial overlay as its
GEOINT line. This module shapes the same database into Observatory
products in addition to the SaaS dashboard:

- living map layers as GeoJSON FeatureCollections (OGC/tiles-ready:
  load into PostGIS/GeoServer or tile with tippecanoe unchanged),
- a STAC-catalog-ready metadata document (Collection + one Item per
  permit, with source / retrieval date / method on every item —
  Observatory verify-before-claim),
- a dated intel digest (markdown) reporting aggregates and public
  permit records only — never individuals.

Boundary: this is the OPEN layer. It exports public-records-derived
facts and aggregates. The commercial SaaS layer (per-customer
monitoring, alerts, reconciliation workflow, support) stays separate
in the dashboard/reports modules. What is published under what
license is Alex's decision — nothing here publishes anything.

Observatory principles honored: public/open sources only, passive
collection, verify-before-claim (source + retrieval date + method),
aggregates never individuals (person names are excluded from the
digest; firms/agencies appear only as public-record roles in the
graph export, flagged with confidence).
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from .geo import PERMIT_METHOD, permit_provenance, permits_geojson_layer

METHOD = PERMIT_METHOD


def _rows(conn, sql, args=()):
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


def export_geojson_layers(conn) -> dict:
    """Return {layer_name: GeoJSON FeatureCollection}.

    Layers: permits (every permit -- Point geometry where lat/lon
    are recorded, null geometry plus an explanatory top-level note
    where they are not, so the layer is never silently empty just
    because no verified coordinate source has been ingested yet),
    plus one layer per geo_features.layer value
    (parcel/wetland/flood_zone/watershed/land_use). Demo features
    keep their demo source label; permits demo/live labels derive
    from documents/RAI provenance counts, not permits.is_demo alone.
    """
    layers = {"permits": permits_geojson_layer(conn)}

    for f in _rows(conn, "SELECT * FROM geo_features ORDER BY layer, id"):
        try:
            geom = json.loads(f["geometry_json"]) if f["geometry_json"] else None
        except (TypeError, ValueError):
            geom = None
        try:
            attrs = json.loads(f["attributes_json"]) if f["attributes_json"] else {}
        except (TypeError, ValueError):
            attrs = {}
        layers.setdefault(f["layer"], {"type": "FeatureCollection",
                                       "features": []})
        layers[f["layer"]]["features"].append({
            "type": "Feature", "geometry": geom,
            "properties": {"name": f["name"], "permit_id": f["permit_id"],
                           "source": f["source"], **attrs},
        })
    return layers


def stac_catalog(conn, generated_at=None) -> dict:
    """STAC-ready catalog: one Collection, one Item per permit.

    Not a live STAC API — a static catalog document that can be
    dropped into a STAC browser / pystac-client unchanged.
    """
    generated_at = generated_at or datetime.now(timezone.utc).isoformat()
    provenance = permit_provenance(conn)
    items = []
    for p in _rows(conn, "SELECT * FROM permits ORDER BY id"):
        docs = _rows(conn,
                     "SELECT id, title, classification, retrieved_at, "
                     "source_url, sha256, is_demo FROM documents "
                     "WHERE permit_id=? ORDER BY id", (p["id"],))
        prov = provenance.get(p["id"], {})
        has_coords = p["lat"] is not None and p["lon"] is not None
        if p["source_url"]:
            source = p["source_url"]
        elif prov.get("provenance_status") == "demo_only":
            source = "local demo fixture"
        elif prov.get("has_live_documents"):
            source = ("local permit-intelligence database "
                      "(source_url not recorded on the permit row)")
        else:
            source = ("local permit-intelligence database "
                      "(no source_url recorded; no documents)")
        items.append({
            "type": "Feature", "stac_version": "1.0.0",
            "id": p["id"],
            "geometry": ({"type": "Point",
                          "coordinates": [p["lon"], p["lat"]]}
                         if p["lat"] is not None and p["lon"] is not None
                         else None),
            "bbox": None,
            "properties": {
                "datetime": p["last_seen"],
                "permit:agency": p["agency"], "permit:status": p["status"],
                "permit:county": p["county"],
                "observatory:line": "regulatory-records",
                "observatory:method": METHOD,
                "observatory:source": source,
                # Derived from documents/RAI provenance counts, not
                # the permits.is_demo flag alone (stale after a live
                # upsert); the raw flag is kept for transparency.
                "observatory:is_demo": bool(prov.get("is_demo")),
                "observatory:provenance_status":
                    prov.get("provenance_status", "no_documents"),
                "observatory:demo_document_count":
                    prov.get("demo_document_count", 0),
                "observatory:live_document_count":
                    prov.get("live_document_count", 0),
                "observatory:rai_item_count":
                    prov.get("rai_item_count", 0),
                "observatory:permit_is_demo_flag": bool(p["is_demo"]),
                "observatory:has_coordinates": has_coords,
                "observatory:coordinate_note": (
                    "coordinates present in the local database"
                    if has_coords else
                    "no coordinates recorded and no verified public "
                    "coordinate source ingested yet; geometry is null "
                    "rather than invented"),
            },
            "assets": {
                f"document-{d['id']}": {
                    "title": d["title"],
                    "roles": ["source-record"],
                    "permit:classification": d["classification"],
                    "observatory:retrieved_at": d["retrieved_at"],
                    "observatory:sha256": d["sha256"],
                    "observatory:is_demo": bool(d["is_demo"]),
                    "href": d["source_url"] or f"local://documents/{d['id']}",
                } for d in docs
            },
            "links": [],
        })
    return {
        "type": "Catalog", "stac_version": "1.0.0",
        "id": "zqm-observatory-permit-intelligence",
        "title": "ZQM Observatory — Permit Intelligence (regulatory records)",
        "description": ("Public permit/RAI records structured as "
                        "verifiable intelligence. Demo seed data is "
                        "labeled is_demo; verify before claim."),
        "generated_at": generated_at,
        "license": "UNDECIDED — pending owner decision (see docs/OBSERVATORY.md)",
        "items": items,
        "links": [],
    }


def intel_digest(conn, digest_date=None) -> str:
    """Dated intel digest (markdown). Aggregates + public records only."""
    digest_date = digest_date or datetime.now(timezone.utc).date().isoformat()
    permits = _rows(conn, "SELECT * FROM permits ORDER BY id")
    by_status, by_county = {}, {}
    for p in permits:
        by_status[p["status"] or "unknown"] = by_status.get(p["status"] or "unknown", 0) + 1
        by_county[p["county"] or "unknown"] = by_county.get(p["county"] or "unknown", 0) + 1
    rai_by_discipline = _rows(
        conn, "SELECT discipline, status, COUNT(*) n FROM rai_items "
              "GROUP BY discipline, status ORDER BY discipline, status")
    changes = _rows(conn, "SELECT * FROM change_events ORDER BY detected_at DESC LIMIT 20")
    runs = _rows(conn, "SELECT * FROM monitor_runs ORDER BY started_at DESC LIMIT 5")
    provenance = permit_provenance(conn)
    by_provenance = {}
    for p in permits:
        status = provenance.get(p["id"], {}).get(
            "provenance_status", "no_documents")
        by_provenance[status] = by_provenance.get(status, 0) + 1
    lines = [
        f"# Observatory Intel Digest — Permit Intelligence — {digest_date}",
        "",
        "Regulatory-records line. Public sources only; every figure "
        "below traces to a source document with retrieval date and "
        "method in the underlying database. Demo seed records are "
        "labeled demo and must not be cited as live monitoring.",
        "",
        f"## Coverage",
        f"- Permits tracked: {len(permits)} "
        f"({by_provenance.get('demo_only', 0)} demo-only, "
        f"{by_provenance.get('live_only', 0)} live-only, "
        f"{by_provenance.get('mixed_demo_and_live', 0)} "
        "mixed demo+live, "
        f"{by_provenance.get('no_documents', 0)} with no documents; "
        "labels derived from document provenance counts, not the "
        "permit row flag alone)",
        f"- Permits without coordinates: "
        f"{sum(1 for p in permits if p['lat'] is None or p['lon'] is None)}"
        f" of {len(permits)} (no verified public coordinate source "
        "ingested yet; coordinates are not invented)",
        "- By status: " + (", ".join(f"{k}: {v}" for k, v in sorted(by_status.items())) or "none"),
        "- By county: " + (", ".join(f"{k}: {v}" for k, v in sorted(by_county.items())) or "none"),
        "",
        "## Open RAI load (aggregate, by discipline)",
    ]
    if rai_by_discipline:
        for r in rai_by_discipline:
            lines.append(f"- {r['discipline'] or 'general'} / {r['status']}: {r['n']}")
    else:
        lines.append("- No RAI items extracted yet (absence of extraction, "
                     "not absence of RAIs).")
    lines += ["", "## Recent record changes"]
    if changes:
        for c in changes:
            lines.append(f"- {c['detected_at']} {c['permit_id']} "
                         f"{c['kind']}: {c['detail'] or ''}")
    else:
        lines.append("- No change events recorded.")
    lines += ["", "## Collection health"]
    if runs:
        for r in runs:
            flag = "FAILED" if r["status"] == "failed" else r["status"]
            lines.append(f"- {r['started_at']} {r['source']}: {flag} "
                         f"(seen {r['docs_seen']}, new {r['docs_new']})"
                         + (f" — {r['error']}" if r["error"] else ""))
    else:
        lines.append("- No monitor runs recorded. Silence is unknown, "
                     "not 'no activity'.")
    lines += ["", f"Method: {METHOD}."]
    return "\n".join(lines) + "\n"


def write_observatory_products(conn, out_dir) -> list:
    """Write layers/*.geojson, stac-catalog.json, intel-digest.md."""
    os.makedirs(os.path.join(out_dir, "layers"), exist_ok=True)
    written = []
    for name, fc in export_geojson_layers(conn).items():
        path = os.path.join(out_dir, "layers", f"{name}.geojson")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(fc, fh, indent=2)
        written.append(path)
    path = os.path.join(out_dir, "stac-catalog.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(stac_catalog(conn), fh, indent=2)
    written.append(path)
    path = os.path.join(out_dir, "intel-digest.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(intel_digest(conn))
    written.append(path)
    return written
