"""Site-map export for the Observatory map dashboard (Workstream A).

Writes site-ready, staging-only data files from the local database plus
*cached, verified public GIS source layers*:

- ``districts.geojson``     Florida's five water management district
                            boundaries (public district GIS service,
                            full-detail geometry as published; source
                            cited).
- ``permits.geojson``       Every permit in the database. Geometry is the
                            district-published project-boundary polygon
                            where a verified public GIS source has been
                            ingested; otherwise ``geometry: null`` with
                            the reason recorded. Coordinates are never
                            invented, approximated silently, or geocoded.
- ``permit-points.geojson`` Derived marker points: the area centroid of
                            each verified boundary polygon (method stated
                            on every feature), for permits that have one.
- ``summary.json``          Counts, RAI aging, per-district status,
                            coordinate coverage, provenance, gaps.

Demo overlay polygons (``geo_features`` rows seeded by
:mod:`permit_intel.geo`) are *never* exported as real layers; they are
counted in the summary as excluded demo data. Demo-labeled permits /
documents / RAI items stay labeled demo in the export.

Verified geometry sources wired today:

- SJRWMD: the district's own public ArcGIS service
  ``SJRWMD/EPermit_ERP`` layer 1 ("Pending") on
  permitting.sjrwmd.com. Boundaries are applicant-supplied location-map
  polygons (generally 1:24,000 USGS quad / DOQ quality per the layer
  description) -- screening-grade, not surveyed footprints.
- SFWMD: the district's public ArcGIS service
  ``Regulation_ApplicationPermits/EnvironmentalResourceApplications_
  RegPermitting`` layer 16 on geoweb.sfwmd.gov (same service the
  metadata collector uses; see docs/SFWMD_INTEGRATION.md).
- District boundaries: SWFWMD's public ``BaseVector/WMDBoundary``
  service (service description: public use allowed; available
  06:00-22:00 daily), layer 1. FDEP's own ``ca.dep.state.fl.us``
  WMD layer was tried first on 2026-12-14: metadata answered, query
  requests timed out repeatedly, so it is recorded as a documented
  alternate, not silently swapped.
- SRWMD / NWFWMD / SWFWMD permit geometry: no verified source wired
  yet, so permits from those districts export with null geometry and
  that reason, never with invented coordinates.

Geometry policy (owner directive 2026-12-14): full detail, no
simplification. Fetch queries omit ``maxAllowableOffset`` and
``geometryPrecision`` so the source's own coordinate precision is
returned, and the export passes polygon geometry through
vertex-for-vertex with no generalization and no coordinate rounding
(rounding is simplification). File size is not a reason to degrade
geometry; compact JSON serialization (whitespace only) is the only
size measure taken.

Fetching (``--fetch``) is polite and fail-closed, mirroring the
collectors: robots.txt is checked before any fetch on a host (HTTP
404 = no robots restrictions; 401/403 = disallow-all), an identifying
user-agent is sent, requests to a host are paced, only explicitly
named permit numbers from the database are queried (no enumeration),
and failures raise visibly instead of producing partial data dressed
up as complete. The default export is offline and reads the cached
source layers under ``data/map_sources/`` with their provenance
sidecar, so refreshes are explicit and auditable.

The generic export and source-cache sidecar remain UNDECIDED. A
narrow public-view exception applies only when this exporter writes the
dated 2026-12-14 site-map snapshot: the map and its supporting files may
be viewed publicly, but the publisher-created derived product is not
open data and redistribution/rehosting/commercial use requires an
individual license. Upstream public-record geometry remains source
material with attribution and quality notices. Other snapshot dates
and other derived products remain UNDECIDED. Nothing here sends, posts,
or publishes anything; output is a staging directory for review.
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

from .collector import USER_AGENT
from .districts import DISTRICTS
from .geo import permit_provenance

LICENSE = "UNDECIDED"
LICENSE_NOTE = ("UNDECIDED - pending owner decision on the "
                "open/commercial boundary; do not redistribute as "
                "open data")

# Operator-approved public-view exception: this exact dated site-map
# snapshot only. Other snapshot dates and other derived products remain
# UNDECIDED; this does not authorize open redistribution or commercial use.
PUBLIC_VIEW_SNAPSHOT_DATE = date(2026, 12, 14)
PUBLIC_VIEW_LICENSE = "PUBLIC_INFO_VIEW — CONTACT_FOR_REDISTRIBUTION"
PUBLIC_VIEW_LICENSE_NOTE = (
    "Public information access is granted to view the December 14, 2026 "
    "snapshot through the Observatory map and its supporting files. The "
    "publisher does not grant open-data redistribution or commercial-use "
    "rights in the publisher-created derived product. Contact the publisher "
    "for a specific license; a fee may apply. This notice does not claim "
    "ownership of or restrict upstream SJRWMD/SWFWMD public-record geometry; "
    "retain source attribution and quality notices. Screening-grade only; "
    "not a survey or boundary determination.")
PUBLIC_VIEW_LICENSE_SCOPE = (
    "Applies to the publisher-created selection, compilation, organization, "
    "annotations, and derived fields only; it does not claim ownership of or "
    "restrict upstream public-record source geometry or other third-party "
    "materials.")
PUBLIC_VIEW_UPSTREAM_NOTE = (
    "SJRWMD and SWFWMD district geometry is treated as public-record source "
    "material. Retain source attribution and the originating agencies' "
    "quality notices; this publisher notice does not purport to grant or "
    "restrict rights in upstream source material.")


def _apply_public_view_license(payload):
    """Apply the narrow operator-approved license metadata to one payload."""
    payload.update({
        "license": PUBLIC_VIEW_LICENSE,
        "license_note": PUBLIC_VIEW_LICENSE_NOTE,
        "license_scope": PUBLIC_VIEW_LICENSE_SCOPE,
        "upstream_source_note": PUBLIC_VIEW_UPSTREAM_NOTE,
    })

DISTRICT_NAMES = {
    "NWFWMD": "Northwest Florida Water Management District",
    "SRWMD": "Suwannee River Water Management District",
    "SJRWMD": "St. Johns River Water Management District",
    "SWFWMD": "Southwest Florida Water Management District",
    "SFWMD": "South Florida Water Management District",
}

# Verified public GIS sources. URLs are cited verbatim in outputs.
SJRWMD_ERP_QUERY_URL = (
    "https://permitting.sjrwmd.com/arcgis02/rest/services/"
    "SJRWMD/EPermit_ERP/MapServer/1/query")
SJRWMD_ERP_LAYER_URL = (
    "https://permitting.sjrwmd.com/arcgis02/rest/services/"
    "SJRWMD/EPermit_ERP/MapServer/1")
SFWMD_ERP_QUERY_URL = (
    "https://geoweb.sfwmd.gov/agsext1/rest/services/"
    "Regulation_ApplicationPermits/"
    "EnvironmentalResourceApplications_RegPermitting/MapServer/16/query")
WMD_BOUNDARY_QUERY_URL = (
    "https://www25.swfwmd.state.fl.us/arcgis12/rest/services/"
    "BaseVector/WMDBoundary/MapServer/1/query")
WMD_BOUNDARY_LAYER_URL = (
    "https://www25.swfwmd.state.fl.us/arcgis12/rest/services/"
    "BaseVector/WMDBoundary/MapServer/1")
FDEP_WMD_LAYER_URL = (
    "https://ca.dep.state.fl.us/arcgis/rest/services/"
    "External_Services/FCO_WaterResourceCautionAreas/MapServer/0")

SJRWMD_OUT_FIELDS = (
    "CUR_PRMT_ID,OFFCL_PRMT_ID,SEQ_NO,SITE_NM,SEQ_TYPE,"
    "RULE_TYPE_DESC,PRMT_PROJ_NM,PRMT_DECISION_DT,PRMT_EXPIR_DT,"
    "APPLICANT,RECEIVINGWB,IMPAIREDWB,LAST_EDITED_DATE")
SFWMD_OUT_FIELDS = (
    "APP_NO,PERMIT_NO,PROJECT_NAME,ApplicantName,AppStatus,"
    "PermitStatus,ProjectAcres,IssueDate,City")

#: Florida sanity envelope; verified geometry outside it is rejected
#: as a probable source/parse error rather than mapped.
FL_BBOX = (-88.0, 24.0, -79.0, 32.0)

#: Stamped on layers/features/summary so provenance travels with data.
GEOMETRY_METHOD = (
    "full-detail geometry as published by the source; no "
    "simplification, generalization, or coordinate rounding applied "
    "by this export (fetch omits maxAllowableOffset and "
    "geometryPrecision so source coordinate precision is returned)")

OPEN_RAI_STATUSES = ("open", "partially_responded", "unresolved_gap")


class SiteMapError(RuntimeError):
    """Visible export/fetch failure; never dressed up as empty data."""


# ---------------------------------------------------------------- fetch

class PoliteFetcher:
    """Robots-first, identifying-UA, per-host-paced POST/GET fetcher.

    ``opener`` is a test seam: callable(url, data_bytes|None, headers)
    -> (status, body_bytes). Production uses urllib.
    """

    def __init__(self, user_agent=USER_AGENT, min_interval_s=2.5,
                 opener=None, sleep=time.sleep, clock=time.monotonic):
        self.user_agent = user_agent
        self.min_interval_s = min_interval_s
        self._opener = opener or self._urllib_open
        self._sleep = sleep
        self._clock = clock
        self._robots = {}
        self._last_by_host = {}
        self.request_log = []

    def _urllib_open(self, url, data, headers):
        req = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read() if hasattr(exc, "read") else b""

    def _pace(self, host):
        last = self._last_by_host.get(host)
        if last is not None:
            wait = self.min_interval_s - (self._clock() - last)
            if wait > 0:
                self._sleep(wait)
        self._last_by_host[host] = self._clock()

    def _robots_for(self, scheme, host):
        key = f"{scheme}://{host}"
        if key in self._robots:
            return self._robots[key]
        robots_url = f"{key}/robots.txt"
        self._pace(host)
        last_exc = None
        for attempt in range(3):
            try:
                status, body = self._opener(
                    robots_url, None, {"User-Agent": self.user_agent})
                break
            except Exception as exc:  # transient drop: bounded retry
                last_exc = exc
                if attempt < 2:
                    self._sleep(5.0 * (attempt + 1))
        else:  # fail closed: unverifiable robots
            raise SiteMapError(
                f"robots.txt fetch failed for {host} after 3 "
                f"attempts: {last_exc}; refusing to fetch "
                "(fail-closed)") from last_exc
        self.request_log.append(
            {"url": robots_url, "status": status, "bytes": len(body)})
        parser = urllib.robotparser.RobotFileParser()
        if status == 404:
            parser.parse([])  # no robots.txt: nothing disallowed
        elif status in (401, 403):
            parser.parse(["User-agent: *", "Disallow: /"])
        elif status == 200:
            parser.parse(body.decode("utf-8", "replace").splitlines())
        else:
            raise SiteMapError(
                f"robots.txt for {host} returned HTTP {status}; "
                "refusing to fetch (fail-closed)")
        self._robots[key] = parser
        return parser

    def post_form(self, url, params):
        parsed = urllib.parse.urlparse(url)
        parser = self._robots_for(parsed.scheme, parsed.netloc)
        if not parser.can_fetch(self.user_agent, url):
            raise SiteMapError(
                f"blocked by robots.txt (reported, not circumvented): "
                f"{url}")
        self._pace(parsed.netloc)
        data = urllib.parse.urlencode(params).encode()
        # Bounded retries on transient connection drops only (the
        # district ArcGIS host drops connections intermittently);
        # HTTP errors are never retried.
        last_exc = None
        for attempt in range(3):
            try:
                status, body = self._opener(url, data, {
                    "User-Agent": self.user_agent,
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json"})
                break
            except Exception as exc:
                last_exc = exc
                if attempt < 2:
                    self._sleep(5.0 * (attempt + 1))
                    self._last_by_host[parsed.netloc] = self._clock()
        else:
            raise SiteMapError(
                f"fetch failed for {url} after 3 attempts: "
                f"{last_exc}") from last_exc
        self.request_log.append(
            {"url": url, "status": status, "bytes": len(body)})
        if status != 200:
            raise SiteMapError(
                f"fetch of {url} returned HTTP {status}; "
                "no data recorded from this source")
        return body

    def fetch(self, url):
        """Robots-checked, paced GET -> (status, body).

        Same fail-closed robots policy and bounded transient-drop
        retries as post_form; HTTP error statuses are returned to the
        caller (never retried) so callers can record them visibly.
        """
        parsed = urllib.parse.urlparse(url)
        parser = self._robots_for(parsed.scheme, parsed.netloc)
        if not parser.can_fetch(self.user_agent, url):
            raise SiteMapError(
                f"blocked by robots.txt (reported, not circumvented): "
                f"{url}")
        self._pace(parsed.netloc)
        last_exc = None
        for attempt in range(3):
            try:
                status, body = self._opener(url, None, {
                    "User-Agent": self.user_agent,
                    "Accept": "application/json"})
                break
            except Exception as exc:
                last_exc = exc
                if attempt < 2:
                    self._sleep(5.0 * (attempt + 1))
                    self._last_by_host[parsed.netloc] = self._clock()
        else:
            raise SiteMapError(
                f"fetch failed for {url} after 3 attempts: "
                f"{last_exc}") from last_exc
        self.request_log.append(
            {"url": url, "status": status, "bytes": len(body)})
        return status, body


def _arcgis_geojson(body, source_url):
    try:
        payload = json.loads(body)
    except ValueError as exc:
        raise SiteMapError(
            f"non-JSON response from {source_url}") from exc
    if isinstance(payload, dict) and payload.get("error"):
        raise SiteMapError(
            f"ArcGIS error from {source_url}: {payload['error']}")
    if payload.get("type") != "FeatureCollection":
        raise SiteMapError(
            f"unexpected payload from {source_url}: not GeoJSON")
    if payload.get("exceededTransferLimit"):
        # Full-detail policy: a truncated transfer must never be
        # cached/exported as if it were the complete geometry.
        raise SiteMapError(
            f"response from {source_url} reports "
            "exceededTransferLimit; refusing partial geometry")
    return payload


def fetch_sjrwmd_boundaries(fetcher, permit_no, sequences):
    """One targeted query for explicitly named SJRWMD sequences."""
    if not re.fullmatch(r"\d+", str(permit_no)):
        raise SiteMapError(f"refusing non-numeric SJRWMD permit_no "
                           f"{permit_no!r}")
    seqs = []
    for seq in sequences:
        if not re.fullmatch(r"\d+", str(seq)):
            raise SiteMapError(
                f"refusing non-numeric SJRWMD sequence {seq!r}")
        seqs.append(int(seq))
    if not seqs:
        raise SiteMapError("SJRWMD boundary fetch requires explicit "
                           "sequences; refusing to enumerate")
    where = (f"OFFCL_PRMT_ID={int(permit_no)} AND SEQ_NO IN "
             f"({','.join(str(s) for s in seqs)})")
    body = fetcher.post_form(SJRWMD_ERP_QUERY_URL, {
        "where": where, "outFields": SJRWMD_OUT_FIELDS,
        "returnGeometry": "true", "outSR": "4326", "f": "geojson"})
    return _arcgis_geojson(body, SJRWMD_ERP_QUERY_URL)


def fetch_sfwmd_boundaries(fetcher, permit_no):
    """One targeted query for one named SFWMD permit number."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", str(permit_no)):
        raise SiteMapError(f"refusing malformed SFWMD permit_no "
                           f"{permit_no!r}")
    body = fetcher.post_form(SFWMD_ERP_QUERY_URL, {
        "where": f"PERMIT_NO='{permit_no}'",
        "outFields": SFWMD_OUT_FIELDS,
        "returnGeometry": "true", "outSR": "4326", "f": "geojson"})
    return _arcgis_geojson(body, SFWMD_ERP_QUERY_URL)


def fetch_wmd_boundaries(fetcher):
    """Five district boundaries at full published detail."""
    # Named fields only: outFields=* (which pulls SHAPE.STArea() /
    # STLength() computed fields) made this service hang on
    # 2026-12-14; the named-field query answers in ~1 s.
    body = fetcher.post_form(WMD_BOUNDARY_QUERY_URL, {
        "where": "1=1",
        "outFields": "WATERMANAGEMENTDISTRICTNAME,FULLNAME",
        "returnGeometry": "true",
        "outSR": "4326", "f": "geojson"})
    return _arcgis_geojson(body, WMD_BOUNDARY_QUERY_URL)


def fetch_sources(conn, cache_dir, fetcher=None):
    """Refresh cached verified source layers from public GIS services.

    Queries only permits already in the database (SJRWMD/SFWMD) plus
    the five district boundaries. Writes GeoJSON caches and a
    provenance sidecar; returns the sidecar dict.
    """
    fetcher = fetcher or PoliteFetcher()
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    retrieved = datetime.now(timezone.utc).isoformat()
    sources = []

    permits = [dict(r) for r in conn.execute(
        "SELECT agency, permit_no, sequence FROM permits ORDER BY id")]
    sjrwmd = {}
    for p in permits:
        if (p["agency"] or "").upper() == "SJRWMD":
            sjrwmd.setdefault(str(p["permit_no"]), []).append(
                str(p["sequence"]))
    sj_features = []
    for permit_no, seqs in sorted(sjrwmd.items()):
        fc = fetch_sjrwmd_boundaries(fetcher, permit_no, seqs)
        sj_features.extend(fc["features"])
    if sjrwmd:
        (cache_dir / "sjrwmd_permit_boundaries.geojson").write_text(
            json.dumps({"type": "FeatureCollection",
                        "features": sj_features}), encoding="utf-8")
        sources.append({
            "name": "SJRWMD ERP project boundaries (Pending layer)",
            "url": SJRWMD_ERP_QUERY_URL, "layer_url": SJRWMD_ERP_LAYER_URL,
            "retrieved_at": retrieved,
            "features": len(sj_features),
            "geometry_method": GEOMETRY_METHOD,
            "note": ("Full-detail geometry as published. "
                     "Applicant-supplied location-map polygons "
                     "(generally 1:24,000 USGS quad / DOQ quality per "
                     "layer description); screening-grade, not "
                     "surveyed footprints. Robots: permitting."
                     "sjrwmd.com disallows /apps, /nwapps, /srapps "
                     "only; /arcgis02 is allowed.")})

    sfwmd_nos = sorted({str(p["permit_no"]) for p in permits
                        if (p["agency"] or "").upper() == "SFWMD"})
    sf_features = []
    for permit_no in sfwmd_nos:
        fc = fetch_sfwmd_boundaries(fetcher, permit_no)
        sf_features.extend(fc["features"])
    if sfwmd_nos:
        (cache_dir / "sfwmd_permit_boundaries.geojson").write_text(
            json.dumps({"type": "FeatureCollection",
                        "features": sf_features}), encoding="utf-8")
        sources.append({
            "name": "SFWMD ERP application boundaries (layer 16)",
            "url": SFWMD_ERP_QUERY_URL, "retrieved_at": retrieved,
            "features": len(sf_features),
            "geometry_method": GEOMETRY_METHOD,
            "note": ("Full-detail geometry as published. District "
                     "public ArcGIS service; geoweb.sfwmd.gov "
                     "has no robots.txt (HTTP 404).")})

    districts = fetch_wmd_boundaries(fetcher)
    (cache_dir / "wmd_boundaries.geojson").write_text(
        json.dumps(districts), encoding="utf-8")
    sources.append({
        "name": "Florida water management district boundaries",
        "url": WMD_BOUNDARY_QUERY_URL,
        "layer_url": WMD_BOUNDARY_LAYER_URL,
        "retrieved_at": retrieved,
        "features": len(districts["features"]),
        "geometry_method": GEOMETRY_METHOD,
        "note": ("Full-detail geometry as published. SWFWMD public "
                 "BaseVector/WMDBoundary service; "
                 "service description states public use is allowed "
                 "(available 06:00-22:00 daily). "
                 "www25.swfwmd.state."
                 "fl.us has no robots.txt (HTTP 404). FDEP alternate "
                 f"{FDEP_WMD_LAYER_URL} was tried 2026-12-14: layer "
                 "metadata answered but query requests timed out "
                 "repeatedly, so it was not used.")})

    sidecar = {"retrieved_at": retrieved, "sources": sources,
               "geometry_method": GEOMETRY_METHOD,
               "request_log": fetcher.request_log,
               "license": LICENSE, "license_note": LICENSE_NOTE}
    (cache_dir / "sources.json").write_text(
        json.dumps(sidecar, indent=2), encoding="utf-8")
    return sidecar


# -------------------------------------------------------------- geometry

def _rings(geometry):
    if not geometry:
        return []
    if geometry.get("type") == "Polygon":
        return geometry["coordinates"]
    if geometry.get("type") == "MultiPolygon":
        return [ring for poly in geometry["coordinates"] for ring in poly]
    return []


def geometry_bbox(geometry):
    pts = [pt for ring in _rings(geometry) for pt in ring]
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]


def _in_florida(geometry):
    bbox = geometry_bbox(geometry)
    if bbox is None:
        return False
    return (FL_BBOX[0] <= bbox[0] and bbox[2] <= FL_BBOX[2]
            and FL_BBOX[1] <= bbox[1] and bbox[3] <= FL_BBOX[3])


def polygon_centroid(geometry):
    """Area centroid (lon, lat) of a Polygon/MultiPolygon.

    Planar shoelace centroid in degrees -- adequate for a map marker
    at project scale and stated as derived wherever used. Falls back
    to the vertex mean for degenerate (zero-area) rings.
    """
    total_area = 0.0
    cx = cy = 0.0
    fallback = []
    for ring in _rings(geometry):
        fallback.extend(ring)
        area2 = 0.0
        rx = ry = 0.0
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            cross = x1 * y2 - x2 * y1
            area2 += cross
            rx += (x1 + x2) * cross
            ry += (y1 + y2) * cross
        if area2:
            # Signed area keeps holes (opposite winding) subtractive.
            cx += rx / 3.0
            cy += ry / 3.0
            total_area += area2 / 2.0
    if total_area:
        return (cx / (2.0 * total_area), cy / (2.0 * total_area))
    if fallback:
        return (sum(p[0] for p in fallback) / len(fallback),
                sum(p[1] for p in fallback) / len(fallback))
    return None


# ---------------------------------------------------------------- export

def _load_cache(cache_dir):
    cache_dir = Path(cache_dir)
    sidecar_path = cache_dir / "sources.json"
    if not sidecar_path.exists():
        raise SiteMapError(
            f"no cached GIS sources at {cache_dir}; run with --fetch "
            "first (polite, robots-checked) -- refusing to export a "
            "map with invented or missing boundaries")
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    caches = {}
    for name in ("sjrwmd_permit_boundaries", "sfwmd_permit_boundaries",
                 "wmd_boundaries"):
        path = cache_dir / f"{name}.geojson"
        caches[name] = (json.loads(path.read_text(encoding="utf-8"))
                        if path.exists() else None)
    return sidecar, caches


def _district_acronym(props):
    text = " ".join(str(v) for v in props.values() if v is not None)
    for acronym, full in DISTRICT_NAMES.items():
        if acronym in text or full.lower() in text.lower():
            return acronym
    # Common short forms in district layers.
    lowered = text.lower()
    for acronym, needle in (("NWFWMD", "northwest"),
                            ("SRWMD", "suwannee"),
                            ("SJRWMD", "st. johns"),
                            ("SJRWMD", "st johns"),
                            ("SWFWMD", "southwest"),
                            ("SFWMD", "south florida")):
        if needle in lowered:
            return acronym
    return None


def build_districts_layer(caches, sidecar, district_status):
    fc = caches.get("wmd_boundaries")
    if not fc or not fc.get("features"):
        raise SiteMapError("cached WMD boundaries missing/empty; "
                           "re-run --fetch")
    source = next((s for s in sidecar["sources"]
                   if "district boundaries" in s["name"]), {})
    features = []
    for feat in fc["features"]:
        props = feat.get("properties") or {}
        acronym = _district_acronym(props)
        if acronym is None:
            raise SiteMapError(
                f"cannot identify district for boundary feature "
                f"with properties {props!r}; refusing to guess")
        geometry = feat.get("geometry")
        if not _in_florida(geometry):
            raise SiteMapError(
                f"district boundary {acronym} outside Florida sanity "
                f"envelope {FL_BBOX}; refusing to export")
        status = district_status.get(acronym, {})
        features.append({
            "type": "Feature", "geometry": geometry,
            "properties": {
                "agency": acronym,
                "name": DISTRICT_NAMES[acronym],
                "source_properties": props,
                "integration_status": status.get("status"),
                "integration_note": status.get("note"),
                "permits_in_database": status.get("permits_in_database", 0),
                "coordinate_source": source.get("url"),
                "retrieved_at": source.get("retrieved_at"),
                "geometry_method": GEOMETRY_METHOD,
            }})
    features.sort(key=lambda f: f["properties"]["agency"])
    found = {f["properties"]["agency"] for f in features}
    if found != set(DISTRICT_NAMES):
        raise SiteMapError(
            f"district boundaries cover {sorted(found)}, expected all "
            f"five {sorted(DISTRICT_NAMES)}; refusing partial map")

    # Full-detail passthrough: geometry objects above are the cached
    # source geometry unchanged (vertex-for-vertex, source precision).
    layer = {"type": "FeatureCollection", "features": features}
    layer.update({
        "license": LICENSE, "license_note": LICENSE_NOTE,
        "source": source.get("url"),
        "retrieved_at": source.get("retrieved_at"),
        "geometry_method": GEOMETRY_METHOD,
        "note": ("Full-detail district boundaries as published by "
                 "the source. General cartographic use; not a "
                 "legal/survey boundary determination."),
    })
    return layer


def _epoch_ms_date(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    if value <= 0:
        return None
    return datetime.fromtimestamp(
        value / 1000, timezone.utc).date().isoformat()


def _boundary_index(caches):
    """(agency, permit_no, sequence) -> (geometry, source props)."""
    index = {}
    sj = caches.get("sjrwmd_permit_boundaries") or {}
    for feat in sj.get("features", []):
        props = feat.get("properties") or {}
        key = ("SJRWMD", str(props.get("OFFCL_PRMT_ID")),
               str(props.get("SEQ_NO")))
        index[key] = (feat.get("geometry"), props, SJRWMD_ERP_QUERY_URL)
    sf = caches.get("sfwmd_permit_boundaries") or {}
    for feat in sf.get("features", []):
        props = feat.get("properties") or {}
        key = ("SFWMD", str(props.get("PERMIT_NO")),
               str(props.get("APP_NO")))
        index[key] = (feat.get("geometry"), props, SFWMD_ERP_QUERY_URL)
    return index


_NO_GEOMETRY_REASON = {
    "SJRWMD": ("no boundary polygon returned by the SJRWMD "
               "EPermit_ERP Pending layer for this permit/sequence "
               "at last fetch"),
    "SFWMD": ("no boundary polygon returned by the SFWMD ERP "
              "application layer for this permit at last fetch"),
}
_DEFAULT_NO_GEOMETRY = (
    "no verified public GIS geometry source is wired for this "
    "district yet (metadata-only integration); coordinates are not "
    "invented or geocoded")


def build_permits_layers(conn, caches, sidecar):
    retrieved = {s["url"]: s.get("retrieved_at")
                 for s in sidecar["sources"]}
    index = _boundary_index(caches)
    provenance = permit_provenance(conn)
    cursor = conn.execute("SELECT * FROM permits")
    columns = [d[0] for d in cursor.description]
    permits = [dict(zip(columns, row)) for row in cursor.fetchall()]

    def _sort_key(p):
        seq = str(p.get("sequence") or "")
        return ((p.get("agency") or ""), str(p.get("permit_no") or ""),
                (0, int(seq)) if seq.isdigit() else (1, seq))

    permits.sort(key=_sort_key)

    features, points, gaps = [], [], []
    for p in permits:
        agency = (p.get("agency") or "").upper()
        key = (agency, str(p.get("permit_no")), str(p.get("sequence")))
        hit = index.get(key)
        geometry = None
        centroid = None
        gis_props = {}
        coordinate_source = None
        if hit and hit[0] and _in_florida(hit[0]):
            geometry, gis_props, coordinate_source = hit
            centroid = polygon_centroid(geometry)
        elif hit and hit[0]:
            gaps.append({"permit_id": p["id"], "reason": (
                "district GIS geometry fell outside the Florida "
                "sanity envelope and was rejected, not mapped")})
        prov = provenance.get(p["id"], {})
        has_coords = geometry is not None
        if not has_coords and not any(
                g["permit_id"] == p["id"] for g in gaps):
            gaps.append({"permit_id": p["id"], "reason":
                         _NO_GEOMETRY_REASON.get(
                             agency, _DEFAULT_NO_GEOMETRY)})
        props = {
            "id": p["id"], "permit_id": p["id"], "agency": agency,
            "permit_no": p.get("permit_no"),
            "sequence": p.get("sequence"),
            "title": p.get("title"),
            "applicant_name": p.get("applicant_name"),
            "status": p.get("status"), "county": p.get("county"),
            "has_coordinates": has_coords,
            "geometry_kind": ("district_published_project_boundary"
                              if has_coords else None),
            "centroid_lon": (centroid[0] if centroid else None),
            "centroid_lat": (centroid[1] if centroid else None),
            "centroid_method": (
                "planar area centroid of the district-published "
                "boundary polygon, computed by this export; marker "
                "location only, not a surveyed point"
                if centroid else None),
            "coordinate_source": coordinate_source,
            "coordinate_retrieved_at": retrieved.get(coordinate_source),
            "geometry_method": (GEOMETRY_METHOD if has_coords else None),
            "coordinate_note": (
                "full-detail boundary polygon as published by the "
                "district's public GIS service (applicant-supplied "
                "location map, generally 1:24,000 quad/DOQ quality; "
                "screening-grade)"
                if has_coords else
                "no verified coordinates ingested for this permit; "
                "geometry is null rather than invented or geocoded"),
            "gis_site_name": gis_props.get("SITE_NM")
                or gis_props.get("PROJECT_NAME"),
            "gis_project_name": gis_props.get("PRMT_PROJ_NM"),
            "gis_applicant": gis_props.get("APPLICANT")
                or gis_props.get("ApplicantName"),
            "gis_receiving_waterbody": gis_props.get("RECEIVINGWB"),
            "gis_decision_date": _epoch_ms_date(
                gis_props.get("PRMT_DECISION_DT")
                or gis_props.get("IssueDate")),
            "document_count": prov.get("document_count", 0),
            "demo_document_count": prov.get("demo_document_count", 0),
            "live_document_count": prov.get("live_document_count", 0),
            "rai_item_count": prov.get("rai_item_count", 0),
            "open_rai_items": prov.get("open_rai_items", 0),
            "provenance_status": prov.get("provenance_status"),
            "is_demo": prov.get("is_demo", False),
            "has_demo_documents": prov.get("has_demo_documents", False),
            "source_url": p.get("source_url"),
            "first_seen": p.get("first_seen"),
            "last_seen": p.get("last_seen"),
        }
        features.append({"type": "Feature", "geometry": geometry,
                         "properties": props})
        if centroid:
            points.append({
                "type": "Feature",
                "geometry": {"type": "Point",
                             "coordinates": [centroid[0],
                                             centroid[1]]},
                "properties": {k: props[k] for k in (
                    "id", "permit_id", "agency", "permit_no",
                    "sequence", "title", "status", "county",
                    "provenance_status", "is_demo",
                    "has_demo_documents", "open_rai_items",
                    "document_count", "coordinate_source",
                    "coordinate_retrieved_at", "centroid_method",
                    "geometry_method")}})
    permits_layer = {
        "type": "FeatureCollection", "features": features,
        "license": LICENSE, "license_note": LICENSE_NOTE,
        "permits_total": len(features),
        "permits_with_coordinates": len(points),
        "permits_without_coordinates": len(features) - len(points),
        "geometry_method": GEOMETRY_METHOD,
        "note": ("Geometry is the full-detail district-published "
                 "project-boundary polygon, as published, where a "
                 "verified public GIS source has "
                 "been ingested; permits without verified geometry "
                 "carry null geometry and a recorded reason. No "
                 "coordinates are invented, approximated silently, "
                 "or geocoded. Demo overlay polygons are excluded."),
    }
    points_layer = {
        "type": "FeatureCollection", "features": points,
        "license": LICENSE, "license_note": LICENSE_NOTE,
        "geometry_method": (
            "derived planar area centroids of the full-detail "
            "boundary polygons as published (see permits.geojson "
            "geometry_method, coordinate_source and "
            "coordinate_retrieved_at per feature); centroid "
            "coordinates at full computed precision, not rounded"),
        "note": ("Derived marker points: planar area centroids of "
                 "the full-detail verified boundary polygons in "
                 "permits.geojson, at full computed precision (not "
                 "rounded). Permits without verified geometry have "
                 "no point."),
    }
    return permits_layer, points_layer, gaps


def rai_aging(conn, as_of):
    """RAI counts and age buckets from source-document dates."""
    rows = conn.execute(
        "SELECT r.status, r.discipline, r.is_demo, r.deadline, "
        "d.published_at FROM rai_items r "
        "LEFT JOIN documents d ON d.id = r.document_id").fetchall()
    by_status = Counter()
    by_discipline = Counter()
    buckets = Counter()
    ages = []
    demo = live = with_deadline = 0
    for status, discipline, is_demo, deadline, published in rows:
        by_status[status or "unknown"] += 1
        by_discipline[discipline or "unknown"] += 1
        if is_demo:
            demo += 1
        else:
            live += 1
        if deadline:
            with_deadline += 1
        age = None
        if published:
            try:
                age = (as_of - date.fromisoformat(
                    str(published)[:10])).days
            except ValueError:
                age = None
        if age is None:
            buckets["unknown_source_date"] += 1
        else:
            ages.append(age)
            if age < 0:
                buckets["future_dated"] += 1
            elif age <= 30:
                buckets["0_30d"] += 1
            elif age <= 90:
                buckets["31_90d"] += 1
            elif age <= 180:
                buckets["91_180d"] += 1
            elif age <= 365:
                buckets["181_365d"] += 1
            else:
                buckets["over_365d"] += 1
    open_n = sum(n for s, n in by_status.items()
                 if s in OPEN_RAI_STATUSES)
    return {
        "total": len(rows), "open": open_n,
        "by_status": dict(sorted(by_status.items())),
        "by_discipline": dict(sorted(by_discipline.items())),
        "demo_items": demo, "live_items": live,
        "items_with_deadline": with_deadline,
        "items_without_deadline": len(rows) - with_deadline,
        "age_basis": ("days from RAI source-document published_at to "
                      "the snapshot date; items carry no deadline in "
                      "the database unless counted above"),
        "age_days_min": min(ages) if ages else None,
        "age_days_max": max(ages) if ages else None,
        "age_days_median": (sorted(ages)[len(ages) // 2]
                            if ages else None),
        "age_buckets": dict(sorted(buckets.items())),
        "as_of": as_of.isoformat(),
    }


def build_summary(conn, sidecar, permits_layer, gaps, snapshot_date,
                  watchlist=None):
    permits = conn.execute(
        "SELECT agency, COUNT(*) FROM permits GROUP BY agency"
    ).fetchall()
    permits_by_agency = {(a or "").upper(): n for a, n in permits}
    docs = conn.execute(
        "SELECT is_demo, COUNT(*) FROM documents GROUP BY is_demo"
    ).fetchall()
    doc_counts = {bool(d): n for d, n in docs}
    demo_geo = conn.execute(
        "SELECT COUNT(*) FROM geo_features WHERE source LIKE 'demo%'"
    ).fetchone()[0]
    total_geo = conn.execute(
        "SELECT COUNT(*) FROM geo_features").fetchone()[0]
    monitor = [dict(zip(
        ("source", "started_at", "finished_at", "status", "error",
         "docs_seen", "docs_new", "docs_changed"), row))
        for row in conn.execute(
            "SELECT source, started_at, finished_at, status, error, "
            "docs_seen, docs_new, docs_changed FROM monitor_runs "
            "ORDER BY id DESC LIMIT 5")]
    district_status = {}
    for agency, (_cls, status, note) in DISTRICTS.items():
        district_status[agency] = {
            "agency": agency, "name": DISTRICT_NAMES[agency],
            "status": status, "note": note,
            "permits_in_database": permits_by_agency.get(agency, 0),
            "geometry_source": (
                "verified public GIS boundary layer wired and "
                "exercised" if agency == "SJRWMD" else
                "public GIS boundary layer wired and exercised "
                "2026-12-14 for watchlist permit 49-116453-P "
                "(geometry returned; that permit is not in the "
                "database, so it is not exported as a permit)"
                if agency == "SFWMD" else
                "none wired yet; permits export with null geometry"),
        }
    watch = {}
    for entry in (watchlist or []):
        watch.setdefault((entry.get("agency") or "").upper(),
                         []).append({
                             "permit_no": entry.get("permit_no"),
                             "sequences": entry.get("sequences"),
                             "label": entry.get("label"),
                             "enabled": entry.get("enabled", True)})
    for agency, entry in district_status.items():
        entry["watchlist"] = watch.get(agency, [])
    return {
        "title": "ZQM Observatory - Permit Intelligence map summary",
        "snapshot_date": snapshot_date.isoformat(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "license": LICENSE, "license_note": LICENSE_NOTE,
        "publisher_note": ("ZQM is Alex Zelenski's portfolio pen "
                           "name, not a registered entity."),
        "method": ("Counts and RAI aging derived directly from the "
                   "local permit-intelligence database; geometry "
                   "only from the cited verified public GIS sources, "
                   "full-detail as published with no simplification, "
                   "generalization, or coordinate rounding; "
                   "demo records labeled demo; demo overlay polygons "
                   "excluded from map layers."),
        "geometry_method": GEOMETRY_METHOD,
        "stats": {
            "permits_total": permits_layer["permits_total"],
            "permits_by_agency": dict(sorted(
                permits_by_agency.items())),
            "permits_with_coordinates":
                permits_layer["permits_with_coordinates"],
            "permits_without_coordinates":
                permits_layer["permits_without_coordinates"],
            "documents_total": sum(doc_counts.values()),
            "documents_demo": doc_counts.get(True, 0),
            "documents_live": doc_counts.get(False, 0),
            "rai": rai_aging(conn, snapshot_date),
            "demo_geo_features_excluded": demo_geo,
            "geo_features_total": total_geo,
        },
        "districts": [district_status[a] for a in sorted(
            district_status)],
        "coordinate_gaps": gaps,
        "sources": sidecar.get("sources", []),
        "monitor_runs_recent": monitor,
        "layers": {
            "districts.geojson": ("five WMD boundaries, full-detail "
                                  "geometry as published"),
            "permits.geojson": ("permit inventory; full-detail "
                                "boundary polygon as published where "
                                "verified, else null geometry"),
            "permit-points.geojson": ("derived boundary-centroid "
                                      "marker points (full computed "
                                      "precision, not rounded)"),
        },
    }, district_status


def export_site_map(conn, out_dir, cache_dir, snapshot_date=None,
                    watchlist=None):
    """Write districts/permits/points/summary into ``out_dir``.

    Offline: reads cached verified sources from ``cache_dir`` (see
    :func:`fetch_sources`). Returns {filename: Path}.
    """
    sidecar, caches = _load_cache(cache_dir)
    if snapshot_date is None:
        snapshot_date = datetime.now(timezone.utc).date()
    elif isinstance(snapshot_date, str):
        snapshot_date = date.fromisoformat(snapshot_date)
    permits_layer, points_layer, gaps = build_permits_layers(
        conn, caches, sidecar)
    summary, district_status = build_summary(
        conn, sidecar, permits_layer, gaps, snapshot_date,
        watchlist=watchlist)
    districts_layer = build_districts_layer(
        caches, sidecar, district_status)
    for layer in (permits_layer, points_layer, districts_layer):
        layer["snapshot_date"] = snapshot_date.isoformat()

    # The owner decision is date-scoped: do not silently grant this
    # public-view status to future or otherwise different snapshots.
    if snapshot_date == PUBLIC_VIEW_SNAPSHOT_DATE:
        for payload in (districts_layer, permits_layer,
                        points_layer, summary):
            _apply_public_view_license(payload)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = {}
    for name, payload in (("districts.geojson", districts_layer),
                          ("permits.geojson", permits_layer),
                          ("permit-points.geojson", points_layer),
                          ("summary.json", summary)):
        path = out_dir / name
        # GeoJSON is written compact (whitespace only -- coordinates
        # are never simplified or rounded to save space); indenting
        # full-detail coordinate arrays would multiply file size.
        text = (json.dumps(payload, separators=(",", ":"))
                if name.endswith(".geojson")
                else json.dumps(payload, indent=1))
        path.write_text(text, encoding="utf-8")
        written[name] = path
    return written
