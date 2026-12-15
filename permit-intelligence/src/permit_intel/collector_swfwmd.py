"""Polite SWFWMD collector (ERP metadata/geometry via public ArcGIS REST).

Status: BUILT DARK -- NOT live-verified as of 2026-12-13.  See
docs/SWFWMD_INTEGRATION.md for the full evidence record.  Summary:

- SWFWMD ERP moved to Appian on 2026-07-07 (district ERP page);
  Water Use / Well Construction remain on WMIS.  The public
  "Application & Permit Search Tools" at www.watermatters.org/permits/
  are named in current public notices as the public-inspection route,
  and the district has stated searches there can be done without
  registering (legacy ePermitting description).  On 2026-12-13 that
  host returned HTTP 403 to this collector's identifying user-agent,
  so it is treated as bot-walled: reported, never circumvented (no
  user-agent spoofing, no login, no workaround).
- The district's other hosts (www.swfwmd.state.fl.us,
  www25.swfwmd.state.fl.us, www38.swfwmd.state.fl.us) could not be
  reached from the build environment at all: the VM egress proxy
  refused the CONNECT tunnel (403) before any request reached the
  district, while permitting.sjrwmd.com answered normally.  That is
  an environment egress limit, NOT a district block, and it means
  robots.txt posture for those hosts is UNVERIFIED.
- The one public, no-login, machine-readable surface identified is
  the district's Open Data ArcGIS REST service
  OpenData/Regulatory_HU, layer 0 "Environmental Resource Permit
  Project Activity Areas and Total Land Areas" (service description:
  "This service is for the Open Data Download application"; query
  formats JSON/GeoJSON; fields incl. ERP_APPLICATION_ID,
  ERP_PERMIT_NBR, ERP_REVISION_NBR, PERMITTEE_NAME, PROJECT_NAME,
  ERP_STATUS_DESC).  Sibling district REST services state public use
  is allowed provided it does not hinder performance, that the
  district monitors and may block use, and that some services are
  available only 06:00-22:00 daily; whether those exact terms attach
  to Regulatory_HU is unverified, so this collector defaults to a
  slower rate limit than SJRWMD and operators should schedule runs
  inside 06:00-22:00 America/New_York as prudence.

Collection rules are inherited from SJRWMDCollector (collector.py):
robots.txt checked before every live fetch and fail-closed when it
cannot be verified (a robots fetch failure raises; HTTP 401/403 on
robots.txt means disallow-all), identifying user-agent, per-host
rate limiting honoring crawl-delay, provenance on every record,
per-row reject isolation, failures recorded in monitor_runs and
raised as CollectorError -- never silently "no activity".  Until
egress to www25.swfwmd.state.fl.us exists AND its robots.txt allows
the query path, every live run of this collector will fail closed
and visibly.  That is intentional.

What this surface does NOT provide: documents.  The GIS layer states
permit identity/status/geography only -- no document index, no RAI
correspondence.  Records therefore carry ``documents: []`` rather
than fabricated document rows; document/RAI monitoring for SWFWMD
remains blocked on a polite public document surface (see
docs/SWFWMD_INTEGRATION.md).  License for any SWFWMD-derived data
product: UNDECIDED.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import urllib.parse
from pathlib import Path

from .collector import (CollectorError, SJRWMDCollector, _clean_str,
                        _epoch_ms_to_date, _opt_str)
from .db import now_iso

DEFAULT_BASE_URL = "https://www25.swfwmd.state.fl.us"
REGULATORY_HU_QUERY_PATH = (
    "/arcgis12/rest/services/OpenData/Regulatory_HU/FeatureServer/0/query")
# Field names verified from the layer's published schema (search-indexed
# service description, accessed 2026-12-13; see SWFWMD_INTEGRATION.md).
OUT_FIELDS = (
    "OBJECTID", "ERP_APPLICATION_ID", "ERP_PERMIT_NBR",
    "ERP_REVISION_NBR", "PERMITTEE_NAME", "PROJECT_NAME",
    "PERMIT_DEPARTMENT_NAME", "ERP_PERMIT_TYPE_DESC", "LETTER_MOD_FLG",
    "ERP_STATUS_DESC", "ERP_ACTIVITY_DESC", "ERP_DELETE_REASON_DESC",
    "LAST_UPDATE_DT", "GIS_UPDATE_DT", "INSP_ENG_AD_NAME",
)
_APPLICATION_ID_RE = re.compile(r"^\d{1,12}$")


def _int_or_none(value) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def parse_regulatory_hu_query(payload, source_url: str,
                              retrieved_at: str) -> list[dict]:
    """Parse one Regulatory_HU layer-0 query response into records.

    Same record shape as parse_prmtdocs_index ({"permit", "documents",
    "rejects", "source", "retrieved_at", "is_demo"}), plus
    "geo_features" (one per polygon feature; a permit can have both a
    project-activity polygon and a total-land polygon) and
    "attributes" (the identity crosswalk the layer states).
    ``documents`` is always []: this layer states no documents, and
    none are invented.

    Identity: the stable key is the ERP application ID
    (``SWFWMD-APP-<id>``), because applications exist before a permit
    number is assigned; ERP_PERMIT_NBR / ERP_REVISION_NBR ride along
    as permit_no / sequence when present.  Per-feature error
    isolation mirrors the SJRWMD parser: malformed features land in
    the owning record's "rejects" (or a rejects-only pseudo-record
    when no application ID is usable), never silently dropped.  An
    ArcGIS error payload, a non-object payload, or a payload whose
    every feature is rejected raises CollectorError.
    """
    if not isinstance(payload, dict):
        raise CollectorError(
            "Regulatory_HU response is not a JSON object "
            f"(got {type(payload).__name__}); refusing to guess")
    if isinstance(payload.get("error"), dict):
        err = payload["error"]
        raise CollectorError(
            "Regulatory_HU query returned an ArcGIS error: "
            f"code={err.get('code')!r} message={err.get('message')!r} "
            "(recorded, not circumvented)")
    if payload.get("status") == "error":
        # Observed live from Node-3 egress 2026-12-14 ~00:02 ET:
        # {"status":"error","messages":["Could not access any server
        # machines..."]} -- backend unavailable (sibling services
        # state 06:00-22:00 availability).  Visible failure, retry
        # inside service hours; never read as "no activity".
        raise CollectorError(
            "Regulatory_HU backend unavailable: "
            f"messages={payload.get('messages')!r} "
            "(recorded, not circumvented; retry inside the "
            "06:00-22:00 America/New_York service window)")
    features = payload.get("features")
    if not isinstance(features, list):
        raise CollectorError(
            "Regulatory_HU response has no 'features' list "
            f"(got {type(features).__name__}); refusing to guess")

    records: dict[str, dict] = {}
    orphan_rejects: list[dict] = []
    for index, feature in enumerate(features):
        try:
            if not isinstance(feature, dict):
                raise ValueError(
                    f"feature is not a JSON object "
                    f"(got {type(feature).__name__})")
            attrs = feature.get("attributes")
            if not isinstance(attrs, dict):
                raise ValueError("feature without an attributes object")
            app_id = _int_or_none(attrs.get("ERP_APPLICATION_ID"))
            if app_id is None:
                raise ValueError(
                    "feature without a usable ERP_APPLICATION_ID "
                    f"(got {attrs.get('ERP_APPLICATION_ID')!r:.80})")
        except Exception as exc:  # per-feature isolation, visible
            orphan_rejects.append({
                "row_index": index,
                "reason": f"{type(exc).__name__}: {exc}",
                "row_repr": repr(feature)[:200],
            })
            continue

        record_id = f"SWFWMD-APP-{app_id}"
        record = records.get(record_id)
        if record is None:
            permit_nbr = _int_or_none(attrs.get("ERP_PERMIT_NBR"))
            revision = _int_or_none(attrs.get("ERP_REVISION_NBR"))
            record = {
                "permit": {
                    "id": record_id,
                    "agency": "SWFWMD",
                    "permit_no": (str(permit_nbr)
                                  if permit_nbr is not None else None),
                    "sequence": (str(revision)
                                 if revision is not None else None),
                    "title": _clean_str(attrs.get("PROJECT_NAME")) or None,
                    "applicant_name": (
                        _clean_str(attrs.get("PERMITTEE_NAME")) or None),
                    "status": (_clean_str(attrs.get("ERP_STATUS_DESC"))
                               or None),
                    "source_url": source_url,
                    "is_demo": 0,
                },
                "documents": [],
                "geo_features": [],
                "attributes": {
                    "erp_application_id": app_id,
                    "erp_permit_nbr": permit_nbr,
                    "erp_revision_nbr": revision,
                    # Display form seen in public records, e.g.
                    # "48707.000" for permit 48707 revision 0.
                    "permit_display": (
                        f"{permit_nbr}.{revision:03d}"
                        if permit_nbr is not None
                        and revision is not None else None),
                    "permit_department_name": _opt_str(
                        attrs.get("PERMIT_DEPARTMENT_NAME")),
                    "erp_permit_type_desc": _opt_str(
                        attrs.get("ERP_PERMIT_TYPE_DESC")),
                    "erp_activity_desc": _opt_str(
                        attrs.get("ERP_ACTIVITY_DESC")),
                    "letter_mod_flg": _opt_str(
                        attrs.get("LETTER_MOD_FLG")),
                    "erp_delete_reason_desc": _opt_str(
                        attrs.get("ERP_DELETE_REASON_DESC")),
                    "insp_eng_ad_name": _opt_str(
                        attrs.get("INSP_ENG_AD_NAME")),
                    "last_update_dt": _epoch_ms_to_date(
                        attrs.get("LAST_UPDATE_DT")),
                    "gis_update_dt": _epoch_ms_to_date(
                        attrs.get("GIS_UPDATE_DT")),
                },
                "rejects": [],
                "source": source_url,
                "retrieved_at": retrieved_at,
                "is_demo": 0,
            }
            records[record_id] = record

        geometry = feature.get("geometry")
        canonical = json.dumps(
            {"attributes": attrs, "geometry": geometry},
            sort_keys=True, default=str)
        record["geo_features"].append({
            "layer": "swfwmd_erp_project_areas",
            "name": record_id,
            "attributes_json": json.dumps(attrs, sort_keys=True,
                                          default=str),
            "geometry_json": (json.dumps(geometry, sort_keys=True,
                                         default=str)
                              if geometry is not None else None),
            "source": source_url,
            "sha256": hashlib.sha256(canonical.encode()).hexdigest(),
            "retrieved_at": retrieved_at,
        })

    if features and not records:
        raise CollectorError(
            f"Regulatory_HU query: all {len(features)} feature(s) "
            "rejected, no usable permits (first reject: row "
            f"{orphan_rejects[0]['row_index']}: "
            f"{orphan_rejects[0]['reason']})")
    result = list(records.values())
    if orphan_rejects and result:
        # Accounted on the first record so the run reads as partial,
        # never as a clean ok (same contract as SJRWMD rejects).
        result[0]["rejects"].extend(orphan_rejects)
    return result


class SWFWMDCollector(SJRWMDCollector):
    """Collector for SWFWMD ERP permits via the public GIS layer.

    Inherits the polite-fetch machinery (robots-first fail-closed,
    identifying UA, per-host rate limiting, monitor_runs recording).
    ``fetch_permit_index`` here takes ERP application IDs (plain
    integers, e.g. 941389) instead of a permit/sequence pair.
    """

    source_name = "swfwmd"

    def __init__(self, conn: sqlite3.Connection | None = None,
                 fixture_dir: str | Path | None = None,
                 base_url: str = DEFAULT_BASE_URL,
                 user_agent: str | None = None,
                 min_interval: float = 5.0,
                 timeout: float = 20.0,
                 opener=None):
        kwargs = {}
        if user_agent is not None:
            kwargs["user_agent"] = user_agent
        super().__init__(conn=conn, fixture_dir=fixture_dir,
                         base_url=base_url, min_interval=min_interval,
                         timeout=timeout, opener=opener, **kwargs)

    def query_url(self, application_ids) -> str:
        """Build the layer-0 query URL for explicit application IDs.

        IDs are validated as plain integers before interpolation, so
        the where clause cannot be injected through an ID value.
        """
        ids = []
        for raw in application_ids:
            text = str(raw).strip()
            if not _APPLICATION_ID_RE.match(text):
                raise CollectorError(
                    f"refusing non-integer ERP application ID: {raw!r} "
                    "(SWFWMD application IDs are plain integers)")
            ids.append(text)
        if not ids:
            raise CollectorError(
                "SWFWMD collection requires explicit application IDs "
                "(e.g. [941389]); refusing to enumerate the layer")
        params = {
            "where": f"ERP_APPLICATION_ID IN ({','.join(ids)})",
            "outFields": ",".join(OUT_FIELDS),
            "returnGeometry": "true",
            "outSR": "4326",
            "orderByFields": "OBJECTID",
            "resultRecordCount": "100",
            "f": "json",
        }
        return (self.base_url + REGULATORY_HU_QUERY_PATH + "?"
                + urllib.parse.urlencode(params))

    def fetch_permit_index(self, application_ids) -> list[dict]:
        """Return permit records for ERP application IDs, or raise.

        Every run (ok / partial / failed) is recorded in monitor_runs
        when a connection was supplied.  An empty feature list raises:
        a new application may legitimately have no GIS polygon yet,
        but that must read as a visible failure to verify, never as
        "no activity".
        """
        started_at = now_iso()
        try:
            if self.fixture_dir is not None:
                raise CollectorError(
                    "SWFWMD fixture mode is not wired: no recorded "
                    "live response exists yet (egress/robots "
                    "unverified 2026-12-13); see "
                    "docs/SWFWMD_INTEGRATION.md")
            url = self.query_url(application_ids)
            body = self.fetch_url(url)  # robots + rate limit inside
            try:
                payload = json.loads(body.decode("utf-8", errors="strict"))
            except (ValueError, UnicodeDecodeError) as exc:
                raise CollectorError(
                    f"Regulatory_HU response is not valid JSON: {exc}"
                ) from exc
            records = parse_regulatory_hu_query(payload, url, now_iso())
            if not records:
                raise CollectorError(
                    "Regulatory_HU returned no features for "
                    f"application ID(s) {list(application_ids)!r} "
                    "(empty result is reported as a failure, never as "
                    "'no activity' -- the application may have no GIS "
                    "polygon yet, or the ID may be wrong)")
        except CollectorError as exc:
            self._record(started_at, "failed", error=str(exc))
            raise
        except Exception as exc:  # unexpected: still visible
            err = CollectorError(f"collector failure: {exc}")
            self._record(started_at, "failed", error=str(err))
            raise err from exc
        features_seen = sum(len(r.get("geo_features", []))
                            for r in records)
        reject_notes = [
            f"{r.get('permit', {}).get('id', '?')} row "
            f"{rej['row_index']}: {rej['reason']}"
            for r in records for rej in r.get("rejects", [])]
        if reject_notes:
            self._record(
                started_at, "partial", docs_seen=features_seen,
                error=(f"{len(reject_notes)} Regulatory_HU feature(s) "
                       "rejected during parse (good features kept): "
                       + "; ".join(reject_notes))[:1000])
        else:
            self._record(started_at, "ok", docs_seen=features_seen)
        return records
