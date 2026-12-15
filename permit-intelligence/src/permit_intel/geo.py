"""Geospatial overlay module (module B) for ZQM Permit Intelligence (WS3).

What is live today: **demo data only.**  :func:`seed_demo_geo` writes sample
parcel / wetland / flood-zone / watershed / land-use polygons around a
plausible Alachua County, Florida location (near Gainesville), every feature
labelled ``demo`` in its ``source`` field and attributes.  They exist so the
overlay summary, risk flags and dashboard map can be exercised end to end.
They are **not** FEMA, NWI or parcel records and must never be quoted as
site facts.

Interface for real sources (NOT YET LIVE)
-----------------------------------------
A production loader is expected to implement, per permit::

    fetch_real_geo_features(permit_id, lat, lon, radius_m) -> list[dict]

returning feature dicts shaped like the ``geo_features`` rows
(``layer, name, attributes_json, geometry_json, source``) with real
provenance, from sources such as:

* **FEMA National Flood Hazard Layer (NFHL)** -- flood zones / SFHA,
  via the FEMA NFHL ArcGIS REST service or state GIS downloads.
* **USFWS National Wetlands Inventory (NWI)** -- wetland polygons and
  Cowardin codes, via the NWI ArcGIS REST service / Wetlands Mapper data.
* **County parcel data** -- e.g. the Alachua County Property Appraiser /
  county GIS parcel layer (parcel id, acreage, land use).
* **Watershed boundaries** -- USGS Watershed Boundary Dataset (HUC12).
* **PostGIS** -- the documented production store: geometries in
  ``geometry(MultiPolygon, 4326)`` columns with GiST indexes, overlays via
  ``ST_Intersects`` / ``ST_Intersection`` + ``ST_Area(...::geography)`` for
  overlap acreage, replacing the attribute-carried demo overlap figures.

Until that loader exists and is verified, :func:`fetch_real_geo_features`
raises ``NotImplementedError`` rather than returning anything that could be
mistaken for real data.  Any real fetch must respect source terms/robots,
rate-limit, and stamp ``source`` + retrieval time on every feature.

The permits GeoJSON layer (:func:`permits_geojson_layer`) is separate
from those demo overlay polygons: it lists every permit, with Point
geometry only where lat/lon are actually recorded and null geometry
plus an explanatory note where they are not -- coordinates are never
invented, because no verified public coordinate source has been
ingested yet.  Its demo/live labels derive from documents/RAI
provenance counts, not the ``permits.is_demo`` flag alone.

Stdlib only; tables are owned by WS1 (``db.py``).
"""

from __future__ import annotations

import json
import sqlite3

from .db import document_columns

__all__ = [
    "GEO_LAYERS",
    "DEMO_SOURCE",
    "seed_demo_geo",
    "overlay_summary",
    "fetch_real_geo_features",
    "permit_provenance",
    "permits_geojson_layer",
]

# RAI statuses counted as still-open in the permits layer.
OPEN_RAI_STATUSES = ("open", "partially_responded", "unresolved_gap")

PERMIT_METHOD = (
    "permit_intel heuristic extraction over public agency records; "
    "confidence labeled per record; human verification required "
    "before operational use"
)

GEO_LAYERS = ("parcel", "wetland", "flood_zone", "watershed", "land_use")

DEMO_SOURCE = "demo: seeded sample polygon (not FEMA/NWI/parcel data)"

# Plausible Alachua County, FL demo location (near Gainesville).  Demo only.
_DEMO_CENTER = (29.6516, -82.3248)  # lat, lon


def _polygon(points: list[tuple[float, float]]) -> str:
    """GeoJSON Polygon string from (lon, lat) points; ring is closed."""
    ring = [[lon, lat] for lon, lat in points]
    if ring[0] != ring[-1]:
        ring.append(list(ring[0]))
    return json.dumps({"type": "Polygon", "coordinates": [ring]})


def _demo_features() -> list[dict]:
    lat, lon = _DEMO_CENTER
    d = 0.004  # ~400 m half-width for the demo parcel
    parcel = [
        (lon - d, lat - d), (lon + d, lat - d),
        (lon + d, lat + d), (lon - d, lat + d),
    ]
    # Wetland overlapping the parcel's south-east corner.
    wetland = [
        (lon + d * 0.2, lat - d * 1.4), (lon + d * 1.6, lat - d * 1.2),
        (lon + d * 1.5, lat + d * 0.1), (lon + d * 0.4, lat + d * 0.3),
        (lon + d * 0.1, lat - d * 0.4),
    ]
    # Flood-zone band along the southern edge, overlapping the parcel.
    flood = [
        (lon - d * 1.8, lat - d * 1.8), (lon + d * 1.8, lat - d * 1.8),
        (lon + d * 1.8, lat - d * 0.55), (lon - d * 1.8, lat - d * 0.75),
    ]
    # Watershed containing the whole demo site.
    watershed = [
        (lon - d * 6, lat - d * 5), (lon + d * 6, lat - d * 5),
        (lon + d * 6, lat + d * 5), (lon - d * 6, lat + d * 5),
    ]
    land_use = list(parcel)
    return [
        {
            "layer": "parcel",
            "name": "Demo parcel (Alachua County, FL area)",
            "attributes": {
                "demo": True,
                "parcel_id": "DEMO-0000-000",
                "county": "Alachua (demo)",
                "acres": 12.4,
                "land_use": "vacant / agricultural (demo)",
            },
            "geometry": _polygon(parcel),
        },
        {
            "layer": "wetland",
            "name": "Demo forested wetland",
            "attributes": {
                "demo": True,
                "wetland_type": "forested wetland (demo)",
                "nwi_code": "PFO1C (demo)",
                "acres": 2.1,
                "overlap_acres": 0.8,
            },
            "geometry": _polygon(wetland),
        },
        {
            "layer": "flood_zone",
            "name": "Demo flood zone AE",
            "attributes": {
                "demo": True,
                "zone": "AE",
                "sfha": True,
                "base_flood_elevation_ft": 72.0,
                "overlap_acres": 1.3,
            },
            "geometry": _polygon(flood),
        },
        {
            "layer": "watershed",
            "name": "Demo watershed",
            "attributes": {
                "demo": True,
                "huc12": "DEMO-HUC12",
                "watershed_name": "Demo creek watershed (Alachua County area)",
            },
            "geometry": _polygon(watershed),
        },
        {
            "layer": "land_use",
            "name": "Demo land use",
            "attributes": {
                "demo": True,
                "category": "agricultural / vacant (demo)",
                "future_land_use": "rural (demo)",
            },
            "geometry": _polygon(land_use),
        },
    ]


def seed_demo_geo(conn: sqlite3.Connection, permit_id: str) -> list[int]:
    """Seed labelled demo geo features for a permit; return feature ids.

    Idempotent: prior demo features for the permit are replaced, so
    re-seeding never duplicates layers.  Non-demo features are untouched.
    """
    conn.execute(
        "DELETE FROM geo_features WHERE permit_id = ? AND source LIKE 'demo%'",
        (permit_id,),
    )
    ids: list[int] = []
    for feature in _demo_features():
        cur = conn.execute(
            """
            INSERT INTO geo_features
                (permit_id, layer, name, attributes_json, geometry_json, source)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                permit_id,
                feature["layer"],
                feature["name"],
                json.dumps(feature["attributes"]),
                feature["geometry"],
                DEMO_SOURCE,
            ),
        )
        ids.append(int(cur.lastrowid))
    conn.commit()
    return ids


def _risk_flags(features_by_layer: dict[str, list[dict]]) -> list[dict]:
    """Derive screening risk flags from feature attributes (honest, labelled)."""
    flags: list[dict] = []

    def add(flag: str, severity: str, detail: str, feature: dict) -> None:
        flags.append(
            {
                "flag": flag,
                "severity": severity,
                "detail": detail,
                "layer": feature["layer"],
                "feature_name": feature["name"],
                "source": feature["source"],
            }
        )

    for feature in features_by_layer.get("wetland", []):
        attrs = feature["attributes"]
        overlap = attrs.get("overlap_acres")
        if overlap:
            add(
                "wetland_overlap", "high",
                f"Wetland overlaps the site by {overlap} acre(s) "
                f"({attrs.get('wetland_type', 'wetland')}); delineation / "
                "UMAM and mitigation review likely required.",
                feature,
            )
        else:
            add(
                "wetland_present", "medium",
                "Wetland feature present; overlap acreage not recorded.",
                feature,
            )
    for feature in features_by_layer.get("flood_zone", []):
        attrs = feature["attributes"]
        zone = str(attrs.get("zone", "")).upper()
        if attrs.get("sfha") or zone.startswith(("A", "V")):
            overlap = attrs.get("overlap_acres")
            detail = (
                f"Flood zone {zone or 'SFHA'} (Special Flood Hazard Area)"
                + (f" overlaps the site by {overlap} acre(s)" if overlap else "")
                + "; floodplain compensation / elevation review likely."
            )
            add("flood_zone_sfha", "high", detail, feature)
        elif zone:
            add(
                "flood_zone_present", "low",
                f"Flood zone {zone} present (not flagged SFHA).", feature,
            )
    for feature in features_by_layer.get("watershed", []):
        add(
            "watershed_context", "info",
            "Site sits in watershed "
            f"{feature['attributes'].get('watershed_name', feature['name'])}; "
            "check basin / impaired-water requirements for the receiving water.",
            feature,
        )
    for feature in features_by_layer.get("parcel", []):
        acres = feature["attributes"].get("acres")
        if acres:
            add(
                "parcel_size", "info",
                f"Parcel is {acres} acre(s) per "
                f"{feature['attributes'].get('parcel_id', 'parcel record')}.",
                feature,
            )
    return flags


def overlay_summary(conn: sqlite3.Connection, permit_id: str) -> dict:
    """Summarise geo features for a permit, grouped by layer, with risk flags.

    ``is_demo_data`` is True when any feature is demo-labelled, and
    ``demo_note`` says so in plain language.  An empty overlay is reported
    as *unknown*, never as "no risk".
    """
    rows = conn.execute(
        """
        SELECT id, layer, name, attributes_json, geometry_json, source
        FROM geo_features WHERE permit_id = ? ORDER BY layer, id
        """,
        (permit_id,),
    ).fetchall()
    features_by_layer: dict[str, list[dict]] = {}
    is_demo = False
    for row in rows:
        feature_id, layer, name, attributes_json, geometry_json, source = row
        try:
            attributes = json.loads(attributes_json) if attributes_json else {}
        except (TypeError, ValueError):
            attributes = {"unparsed_attributes_json": attributes_json}
        try:
            geometry = json.loads(geometry_json) if geometry_json else None
        except (TypeError, ValueError):
            geometry = None
        if (source or "").lower().startswith("demo") or attributes.get("demo"):
            is_demo = True
        features_by_layer.setdefault(layer, []).append(
            {
                "id": int(feature_id),
                "layer": layer,
                "name": name,
                "attributes": attributes,
                "geometry": geometry,
                "source": source,
            }
        )
    risk_flags = _risk_flags(features_by_layer)
    if not rows:
        risk_flags.append(
            {
                "flag": "no_geo_data",
                "severity": "unknown",
                "detail": (
                    "No geo features recorded for this permit; overlay risk "
                    "is unknown, not absent."
                ),
                "layer": None,
                "feature_name": None,
                "source": None,
            }
        )
    return {
        "permit_id": permit_id,
        "feature_count": len(rows),
        "layers_present": sorted(features_by_layer),
        "features_by_layer": features_by_layer,
        "risk_flags": risk_flags,
        "is_demo_data": is_demo,
        "demo_note": (
            "DEMO DATA: these polygons are seeded samples, not FEMA NFHL, "
            "NWI, or county parcel records. Do not quote them as site facts."
            if is_demo
            else None
        ),
    }


def permit_provenance(conn: sqlite3.Connection) -> dict[str, dict]:
    """Demo/live provenance per permit, derived from child records.

    ``permits.is_demo`` is NOT trusted on its own: a live upsert can
    leave the flag stale (e.g. a permit first seeded as demo and later
    monitored live).  The label therefore derives from
    ``documents.is_demo`` counts, with RAI items attributed through
    their source document (``rai_items`` has no is_demo column of its
    own; items with no linked document are counted as unknown
    provenance, never guessed).

    Returns ``{permit_id: {...counts..., "provenance_status": ...,
    "is_demo": bool}}`` where provenance_status is one of
    ``demo_only`` / ``live_only`` / ``mixed_demo_and_live`` /
    ``no_documents`` and ``is_demo`` is True only for demo_only.
    """
    provenance: dict[str, dict] = {}

    def entry(permit_id: str) -> dict:
        return provenance.setdefault(permit_id, {
            "document_count": 0,
            "demo_document_count": 0,
            "live_document_count": 0,
            "live_direct_document_count": 0,
            "local_copy_document_count": 0,
            "unknown_reference_document_count": 0,
            "rai_item_count": 0,
            "open_rai_items": 0,
            "demo_rai_item_count": 0,
            "live_rai_item_count": 0,
            "unknown_provenance_rai_item_count": 0,
        })

    cols = document_columns(conn)
    if "reference_mode" in cols:
        doc_query = (
            "SELECT permit_id, COUNT(*), "
            "COALESCE(SUM(CASE WHEN is_demo THEN 1 ELSE 0 END), 0), "
            "COALESCE(SUM(CASE WHEN reference_mode = 'live_direct' "
            "THEN 1 ELSE 0 END), 0), "
            "COALESCE(SUM(CASE WHEN reference_mode = 'local_copy' "
            "THEN 1 ELSE 0 END), 0), "
            "COALESCE(SUM(CASE WHEN reference_mode = 'unknown' "
            "THEN 1 ELSE 0 END), 0) "
            "FROM documents GROUP BY permit_id"
        )
    else:
        doc_query = (
            "SELECT permit_id, COUNT(*), "
            "COALESCE(SUM(CASE WHEN is_demo THEN 1 ELSE 0 END), 0), "
            "0, 0, 0 FROM documents GROUP BY permit_id"
        )
    for permit_id, total, demo, live_direct, local_copy, unknown_ref in \
            conn.execute(doc_query):
        e = entry(permit_id)
        e["document_count"] = int(total)
        e["demo_document_count"] = int(demo)
        e["live_document_count"] = int(total) - int(demo)
        e["live_direct_document_count"] = int(live_direct)
        e["local_copy_document_count"] = int(local_copy)
        e["unknown_reference_document_count"] = int(unknown_ref)

    placeholders = ",".join("?" * len(OPEN_RAI_STATUSES))
    for row in conn.execute(
            "SELECT r.permit_id, COUNT(*), "
            f"COALESCE(SUM(CASE WHEN r.status IN ({placeholders}) "
            "THEN 1 ELSE 0 END), 0), "
            "COALESCE(SUM(CASE WHEN d.id IS NOT NULL AND d.is_demo "
            "THEN 1 ELSE 0 END), 0), "
            "COALESCE(SUM(CASE WHEN d.id IS NOT NULL AND NOT d.is_demo "
            "THEN 1 ELSE 0 END), 0), "
            "COALESCE(SUM(CASE WHEN d.id IS NULL THEN 1 ELSE 0 END), 0) "
            "FROM rai_items r LEFT JOIN documents d "
            "ON d.id = r.document_id GROUP BY r.permit_id",
            OPEN_RAI_STATUSES):
        permit_id, total, open_n, demo_n, live_n, unknown_n = row
        e = entry(permit_id)
        e["rai_item_count"] = int(total)
        e["open_rai_items"] = int(open_n)
        e["demo_rai_item_count"] = int(demo_n)
        e["live_rai_item_count"] = int(live_n)
        e["unknown_provenance_rai_item_count"] = int(unknown_n)

    for e in provenance.values():
        demo, live = e["demo_document_count"], e["live_document_count"]
        if demo and live:
            status = "mixed_demo_and_live"
        elif demo:
            status = "demo_only"
        elif live:
            status = "live_only"
        else:
            status = "no_documents"
        e["provenance_status"] = status
        e["is_demo"] = status == "demo_only"
        e["has_demo_documents"] = demo > 0
        e["has_live_documents"] = live > 0
    return provenance


def _empty_provenance() -> dict:
    return {
        "document_count": 0, "demo_document_count": 0,
        "live_document_count": 0,
        "live_direct_document_count": 0,
        "local_copy_document_count": 0,
        "unknown_reference_document_count": 0,
        "rai_item_count": 0,
        "open_rai_items": 0, "demo_rai_item_count": 0,
        "live_rai_item_count": 0,
        "unknown_provenance_rai_item_count": 0,
        "provenance_status": "no_documents", "is_demo": False,
        "has_demo_documents": False, "has_live_documents": False,
    }


def permits_geojson_layer(conn: sqlite3.Connection) -> dict:
    """GeoJSON FeatureCollection of ALL permits, coordinates or not.

    Permits with lat/lon in the database get Point geometry.  Permits
    without coordinates are still included, with ``geometry: null``
    (valid GeoJSON), rather than being silently dropped into an empty
    layer: no coordinates are invented or geocoded, because no
    verified public coordinate source has been ingested yet.  A
    top-level foreign-member note states the coverage counts and that
    explanation, and each null-geometry feature carries the same
    reason in its properties.  Demo/live properties derive from
    documents/RAI provenance counts (see :func:`permit_provenance`),
    not from the ``permits.is_demo`` flag alone.
    """
    cursor = conn.execute("SELECT * FROM permits ORDER BY id")
    columns = [d[0] for d in cursor.description]
    permits = [dict(zip(columns, row)) for row in cursor.fetchall()]
    provenance = permit_provenance(conn)

    features = []
    with_coords = 0
    by_status: dict[str, int] = {}
    for p in permits:
        prov = provenance.get(p["id"]) or _empty_provenance()
        by_status[prov["provenance_status"]] = (
            by_status.get(prov["provenance_status"], 0) + 1)
        has_coords = p.get("lat") is not None and p.get("lon") is not None
        if has_coords:
            with_coords += 1
            geometry = {"type": "Point",
                        "coordinates": [p["lon"], p["lat"]]}
            coordinate_note = (
                "coordinates present in the local database; their "
                "source is not separately recorded on the permit row")
        else:
            geometry = None
            coordinate_note = (
                "no coordinates: none are recorded for this permit "
                "and no verified public coordinate source has been "
                "ingested yet, so geometry is null rather than "
                "invented or geocoded")
        if p.get("source_url"):
            source = p["source_url"]
        elif prov["provenance_status"] == "demo_only":
            source = "local demo fixture"
        elif prov["has_live_documents"]:
            source = ("local permit-intelligence database "
                      "(source_url not recorded on the permit row)")
        else:
            source = ("local permit-intelligence database "
                      "(no source_url recorded; no documents)")
        features.append({
            "type": "Feature",
            "geometry": geometry,
            "properties": {
                "id": p["id"],
                "permit_id": p["id"],
                "agency": p.get("agency"),
                "permit_no": p.get("permit_no"),
                "sequence": p.get("sequence"),
                "status": p.get("status"),
                "county": p.get("county"),
                "has_coordinates": has_coords,
                "coordinate_note": coordinate_note,
                "document_count": prov["document_count"],
                "demo_document_count": prov["demo_document_count"],
                "live_document_count": prov["live_document_count"],
                "live_direct_document_count":
                    prov["live_direct_document_count"],
                "local_copy_document_count":
                    prov["local_copy_document_count"],
                "unknown_reference_document_count":
                    prov["unknown_reference_document_count"],
                "rai_item_count": prov["rai_item_count"],
                "open_rai_items": prov["open_rai_items"],
                "demo_rai_item_count": prov["demo_rai_item_count"],
                "live_rai_item_count": prov["live_rai_item_count"],
                "unknown_provenance_rai_item_count":
                    prov["unknown_provenance_rai_item_count"],
                "provenance_status": prov["provenance_status"],
                "is_demo": prov["is_demo"],
                "has_demo_documents": prov["has_demo_documents"],
                "has_live_documents": prov["has_live_documents"],
                "permit_is_demo_flag": bool(p.get("is_demo")),
                "demo_label_basis": (
                    "derived from documents.is_demo and rai_items "
                    "source-document counts; the permits.is_demo flag "
                    "(permit_is_demo_flag) is not used alone because "
                    "it can go stale after a live upsert"),
                "source": source,
                "first_seen": p.get("first_seen"),
                "last_seen": p.get("last_seen"),
                "method": PERMIT_METHOD,
            },
        })

    total = len(permits)
    without_coords = total - with_coords
    if without_coords:
        note = (
            f"{without_coords} of {total} permits have no coordinates "
            "and are included with null geometry (valid GeoJSON) so "
            "the permit inventory and its demo/live provenance stay "
            "visible instead of collapsing to an empty layer. "
            "Coordinates are absent because no verified public "
            "coordinate source has been ingested yet; no coordinates "
            "have been invented or geocoded. Null-geometry features "
            "will not render as map points until verified coordinates "
            "are ingested.")
    elif total:
        note = (
            f"All {total} permits carry coordinates present in the "
            "local database and are included as Point features; the "
            "coordinate source is not separately recorded on the "
            "permit rows.")
    else:
        note = ("No permits are recorded in the database, so this "
                "layer has no features; that is an empty inventory, "
                "not evidence of no permit activity.")
    return {
        "type": "FeatureCollection",
        "features": features,
        "permits_total": total,
        "permits_with_coordinates": with_coords,
        "permits_without_coordinates": without_coords,
        "coordinate_coverage": {
            "permits_total": total,
            "with_coordinates": with_coords,
            "without_coordinates": without_coords,
        },
        "coordinate_note": note,
        "note": note,
        "permits_by_provenance_status": dict(sorted(by_status.items())),
        "demo_live_note": (
            "Demo/live labeling derives from documents.is_demo and "
            "rai_items source-document provenance counts, not from "
            "the permits.is_demo flag alone (that flag can go stale "
            "after a live upsert). provenance_status is demo_only, "
            "live_only, mixed_demo_and_live, or no_documents per "
            "permit."),
    }


def fetch_real_geo_features(permit_id: str, lat: float, lon: float,
                            radius_m: float = 1000.0) -> list[dict]:
    """NOT YET LIVE -- interface stub for real FEMA NFHL / NWI / parcel data.

    See the module docstring for the intended sources and the PostGIS
    design.  Raises rather than returning placeholder data that could be
    mistaken for a real overlay.
    """
    raise NotImplementedError(
        "real geo sources (FEMA NFHL / USFWS NWI / county parcel / PostGIS) "
        "are not yet live; only labelled demo features are available"
    )
