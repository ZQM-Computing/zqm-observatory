# Observatory site-map export

Repeatable export of site-ready map data for the Observatory map
dashboard. Staging only: nothing here sends, posts, or publishes.

**Date-scoped publication decision (2026-12-30):** the exact
2026-12-14 site-map snapshot is authorized for public information
viewing through the Observatory map and its supporting files. It is
not open data. Redistribution, rehosting, or commercial use of the
publisher-created derived product requires an individual license;
a fee may apply. Upstream SJRWMD/SWFWMD geometry remains public-record
source material with attribution and quality notices. Other snapshot
dates and other derived products remain **UNDECIDED**. ZQM is
Alex Zelenski's portfolio pen name, not a registered entity.

## Geometry policy: full detail, no simplification

Owner directive 2026-12-14. All polygon geometry is exported
**full-detail, exactly as published by the source**:

- Fetch queries omit `maxAllowableOffset` and `geometryPrecision`
  entirely, so the source's own coordinate precision is returned
  (no server-side generalization, no precision truncation).
- The export passes cached source geometry through
  vertex-for-vertex: no Douglas–Peucker or other simplification,
  and no coordinate rounding (rounding is simplification). The
  former simplify/round code and the <300 KB districts size target
  were removed, not merely disabled.
- Derived centroid marker points are written at full computed
  precision, unrounded.
- The only size measure is compact JSON serialization (whitespace
  only) for `.geojson` outputs. A response reporting
  `exceededTransferLimit` is refused rather than cached as partial
  geometry.
- Every layer, district/permit feature, source-cache sidecar entry,
  and `summary.json` carries a `geometry_method` stamp stating
  full-detail-as-published, plus source URL and retrieval timestamp.

Measured 2026-12-14 (fetch 13:43 UTC; gzip = level 9):

| File | Vertices | Raw | Gzip |
| --- | ---: | ---: | ---: |
| `districts.geojson` | 23,029 (NWFWMD 4,061; SFWMD 7,309; SJRWMD 6,250; SRWMD 1,328; SWFWMD 4,081) | 914,587 B | 374,144 B |
| `permits.geojson` | 42 (SJRWMD 15570 seq 92/97/104: 9/9/24) | 8,043 B | 2,234 B |
| `permit-points.geojson` | 3 derived centroids | 3,840 B | 1,048 B |
| `summary.json` | — | 7,811 B | 2,505 B |
| cache `data/map_sources/wmd_boundaries.geojson` | 23,029 | 956,493 B | 373,716 B |
| cache `data/map_sources/sjrwmd_permit_boundaries.geojson` | 42 | 3,291 B | 1,219 B |

For scale, the previous generalized/rounded districts layer was
8,207 vertices / 175,132 B (gzip 57,981 B). Full detail is ~5.2× the
raw bytes; serve it gzip/brotli-compressed and expect ~374 KB on the
wire for districts. Sizes will move with the source data; they are
reported, never enforced by degrading geometry.

## Refresh

```bash
cd zqm-permit-intelligence
# Offline export from the database + cached verified GIS sources:
PYTHONPATH=src python3 scripts/export_site_map.py \
    --out ~/workspace/goals/zqm-permit-intelligence-build/hidden_files/observatory-map

# Refresh the cached GIS sources first (polite: robots-checked,
# identifying user-agent, paced, targeted queries only for permits
# already in the database; SWFWMD boundary service is available
# 06:00-22:00 daily):
PYTHONPATH=src python3 scripts/export_site_map.py --fetch \
    --out ~/workspace/goals/zqm-permit-intelligence-build/hidden_files/observatory-map

# Tests:
PYTHONPATH=src python3 -m unittest tests.test_site_map
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Outputs

| File | Contents |
| --- | --- |
| `districts.geojson` | Five Florida WMD boundaries (MultiPolygon), full-detail geometry as published (no simplification/generalization/rounding), compact JSON. Properties carry integration status, permits-in-database, source, retrieval timestamp, and `geometry_method` per district. |
| `permits.geojson` | Every permit in the database. Geometry = full-detail district-published project-boundary polygon as published where a verified public GIS source has been ingested; otherwise `geometry: null` with the reason. Centroid lon/lat (unrounded) + method, coordinate source + retrieval date, `geometry_method`, demo/live provenance, document and open-RAI counts are properties. |
| `permit-points.geojson` | Derived marker points: planar area centroids of the full-detail verified boundary polygons, at full computed precision (not rounded). Permits without verified geometry have no point. |
| `summary.json` | Snapshot date, stats, RAI aging (source-document date → snapshot date), per-district status/watchlist, coordinate gaps, sources, recent monitor runs, license note. |

Top-level foreign members (`license`, `license_note`, `license_scope`,
`upstream_source_note`, `snapshot_date`, `note`, …) ride along in the
GeoJSON files; MapLibre/Leaflet ignore them. The public-view metadata is
applied only to the exact 2026-12-14 snapshot; other snapshot dates retain
`UNDECIDED` and are not authorized for public consumption. The separate
snapshot-history manifest and internal full snapshots remain unchanged.

## Geometry sources (verified 2026-12-14)

- **SJRWMD permits:** district's own public ArcGIS service
  `SJRWMD/EPermit_ERP` layer 1 ("Pending"),
  `https://permitting.sjrwmd.com/arcgis02/rest/services/SJRWMD/EPermit_ERP/MapServer/1/query`,
  queried by `OFFCL_PRMT_ID` + `SEQ_NO` for sequences named in the
  database. Boundaries are applicant-supplied location-map polygons
  (generally 1:24,000 USGS quad / DOQ quality per the layer
  description) — screening-grade, not surveyed footprints.
  robots.txt on that host disallows `/apps`, `/nwapps`, `/srapps`
  only; `/arcgis02` is allowed.
- **SFWMD permits:** district public ArcGIS service layer 16 on
  `geoweb.sfwmd.gov` (no robots.txt, HTTP 404), queried by
  `PERMIT_NO`. Exercised 2026-12-14 for watchlist permit
  49-116453-P (polygon returned); that permit is not in the
  database, so it is not exported as a permit.
- **District boundaries:** SWFWMD public `BaseVector/WMDBoundary`
  layer 1 on `www25.swfwmd.state.fl.us` (no robots.txt, HTTP 404;
  service description states public use is allowed, 06:00–22:00
  daily). Named fields only — `outFields=*` (computed
  `SHAPE.STArea()`/`STLength()`) made the service hang.
  FDEP's own `ca.dep.state.fl.us` WMD layer was tried first:
  metadata answered, query requests timed out repeatedly, so it is
  a documented alternate, not the source used. ArcGIS Online hosted
  copies (`services.arcgis.com`, `services1.arcgis.com`) returned
  HTTP 403 on robots.txt and were not used (fail-closed).
- **SRWMD / NWFWMD / SWFWMD permit geometry:** no verified source
  wired yet; those permits export with null geometry and that
  reason. Coordinates are never invented, approximated silently, or
  geocoded.

No SFWMD permit geometry is fetched until an SFWMD permit is in the
database (fetch queries only named database permits); the SFWMD
query likewise omits all simplification parameters and is covered
by unit tests.

Cached source layers + provenance sidecar live in
`data/map_sources/` (`sources.json` carries URLs, retrieval
timestamps, and the request log). The default export is offline and
fails visibly if the cache is missing — it never fabricates a map.

## Demo-data rule

Seeded demo overlay polygons (`geo_features`, parcel/wetland/
flood-zone/watershed/land-use around a plausible Alachua County
point) are **excluded** from every map layer and counted in
`summary.json` as `demo_geo_features_excluded`. Demo-labeled
documents/RAI items stay labeled via provenance properties.
