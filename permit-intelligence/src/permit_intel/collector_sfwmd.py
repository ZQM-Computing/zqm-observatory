"""Polite SFWMD collector: public ArcGIS permit/application metadata.

South Florida Water Management District surfaces, verified
2026-12-13/14 (see docs/SFWMD_INTEGRATION.md for receipts):

- RegPermitting (the district's permit-file search, linked as
  https://www.sfwmd.gov/regpermitting) redirects a plain fetch to a
  Pega login page on apps.sfwmd.gov, and that host drops connections
  from this identifying user-agent (robots.txt included, two spaced
  attempts). That is a login/bot wall for automated collection: it is
  documented and NOT circumvented. No document index, RAI letters, or
  permit-file documents are collected from RegPermitting.
- The district's public ArcGIS REST service
  Regulation_ApplicationPermits/EnvironmentalResourceApplications_
  RegPermitting on geoweb.sfwmd.gov (no robots.txt: HTTP 404, so no
  path is disallowed) publishes ERP application boundaries with
  attribution synced nightly from the Regulation Permitting system
  (service description). Layer 16, "All Environmental Resource
  Applications", carries APP_NO, PERMIT_NO, PROJECT_NAME,
  ApplicantName, AppStatus, PermitStatus, dates, acres, land use.
  That metadata -- and only that metadata -- is what this collector
  gathers, by targeted query for one known permit/application number
  (no enumeration: an ordered latest-N query on the pending layer
  dropped the connection 2026-12-14 and enumeration is not needed
  for watchlist monitoring anyway).

Query mechanics, honestly stated: ArcGIS supports the query
operation over GET and POST. GET query requests to this service
dropped the connection four times on 2026-12-14 (metadata GETs on
the same host succeeded); the same query as a form-encoded POST --
the standard ArcGIS query operation, same public data, same
identifying user-agent -- succeeded. POST is therefore the verified
path. This is not a workaround for any access control: the service
is public, no-login, and robots-unrestricted; if POST ever starts
failing, runs record 'failed' visibly rather than escalating.

Identity crosswalk: SFWMD applications are numbered YYMMDD-<serial>
(e.g. 260326-62786; older serials are short, e.g. 181228-2) and
issued permits <2-digit prefix>-<serial>-P (e.g. 49-116453-P). One
permit accumulates many applications (new, modification, renewal),
the analog of SJRWMD sequences, so the internal id is
SFWMD-<PERMIT_NO>-<APP_NO> with permit_no=<PERMIT_NO> and
sequence=<APP_NO>. A pending application with no permit number yet
is SFWMD-APP-<APP_NO>.

The GIS layer has no document index. Each record therefore carries
exactly one document entry: a clearly labeled metadata snapshot of
the application attributes, fingerprinted so attribute/status
changes surface as revised_document change events on re-monitoring.
It is not a district document and must never be read as one; its
classification is pinned to 'other'.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request

from .collector import (USER_AGENT, CollectorError, SJRWMDCollector,
                        _clean_str, _epoch_ms_to_date, _opt_str)
from .db import now_iso, record_monitor_run

DEFAULT_BASE_URL = "https://geoweb.sfwmd.gov"
SERVICE_PATH = ("/agsext1/rest/services/Regulation_ApplicationPermits/"
                "EnvironmentalResourceApplications_RegPermitting/MapServer")
LAYER_ALL_APPLICATIONS = 16
QUERY_PATH = f"{SERVICE_PATH}/{LAYER_ALL_APPLICATIONS}/query"

# Fields requested from the layer: everything the parser uses, and
# nothing else. Applicant street address / postal code / GlobalID /
# shape measures are deliberately not requested (not needed, and the
# address is the applicant's, not the project's).
OUT_FIELDS = (
    "APP_NO", "PERMIT_NO", "APP_PERMIT_NO", "PROJECT_NAME",
    "MostRecentApp", "AppType", "AppTypeDesc", "PermitFamily",
    "PermitSubFamilyDesc", "PermitType", "ApplicantName",
    "ApplicantCompanyName", "AppStatus", "PermitStatus", "LandUse",
    "ProjectAcres", "PermitAcres", "AppReceivedDate",
    "AppFinalActionDate", "LegalCompDate", "IssueDate",
    "PermitExpirationDate", "City", "State", "Link",
)

# Whitelist for identifiers interpolated into the ArcGIS where clause.
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$")


def _num(value):
    """Numeric field as float, or None (never raises, bools rejected)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _parse_feature(attrs, source_url: str, retrieved_at: str) -> dict:
    """One GIS feature's attributes -> one collector record.

    Same shape as collector.parse_prmtdocs_index records:
    {"permit": {...}, "documents": [...], "rejects": [...],
     "source": ..., "retrieved_at": ..., "is_demo": 0}.
    Extra permit keys (application_no, app_status, ...) are carried
    for the coordinator; ingest filters to db.PERMIT_FIELDS.
    County and lat/lon are omitted: the layer publishes no county
    field (the permit-number prefix is not asserted as a county code
    without a district source), and geometry/centroid are not fetched
    (metadata-only collection; MapServer did not return a centroid
    when asked on 2026-12-14).
    """
    if not isinstance(attrs, dict):
        raise ValueError(
            f"feature attributes are not a JSON object (got "
            f"{type(attrs).__name__})")
    app_no = _clean_str(attrs.get("APP_NO"))
    if not app_no:
        raise ValueError(
            f"feature without a usable APP_NO (got "
            f"{attrs.get('APP_NO')!r:.80})")
    permit_no = _clean_str(attrs.get("PERMIT_NO")) or None
    app_status = _clean_str(attrs.get("AppStatus")) or None
    permit_status = _clean_str(attrs.get("PermitStatus")) or None
    status = " / ".join(s for s in (app_status, permit_status) if s) \
        or None
    if permit_no:
        permit_id = f"SFWMD-{permit_no}-{app_no}"
    else:
        permit_id = f"SFWMD-APP-{app_no}"
    received = _epoch_ms_to_date(attrs.get("AppReceivedDate"))
    canonical = json.dumps(
        {k: attrs.get(k) for k in OUT_FIELDS},
        sort_keys=True, default=str)
    permit = {
        "id": permit_id,
        "agency": "SFWMD",
        "permit_no": permit_no or app_no,
        "sequence": app_no,
        "title": _clean_str(attrs.get("PROJECT_NAME")) or None,
        "applicant_name": _clean_str(attrs.get("ApplicantName")) or None,
        "status": status,
        "source_url": source_url,
        "is_demo": 0,
        # Extra crosswalk/metadata (filtered out at ingest):
        "application_no": app_no,
        "district_permit_no": permit_no,
        "app_status": app_status,
        "permit_status": permit_status,
        "app_type": _opt_str(attrs.get("AppType")),
        "app_type_desc": _opt_str(attrs.get("AppTypeDesc")),
        "permit_family": _opt_str(attrs.get("PermitFamily")),
        "permit_subfamily_desc": _opt_str(
            attrs.get("PermitSubFamilyDesc")),
        "permit_type": _opt_str(attrs.get("PermitType")),
        "applicant_company_name": _opt_str(
            attrs.get("ApplicantCompanyName")),
        "land_use": _opt_str(attrs.get("LandUse")),
        "project_acres": _num(attrs.get("ProjectAcres")),
        "permit_acres": _num(attrs.get("PermitAcres")),
        "app_received_date": received,
        "app_final_action_date": _epoch_ms_to_date(
            attrs.get("AppFinalActionDate")),
        "legal_comp_date": _epoch_ms_to_date(attrs.get("LegalCompDate")),
        "issue_date": _epoch_ms_to_date(attrs.get("IssueDate")),
        "permit_expiration_date": _epoch_ms_to_date(
            attrs.get("PermitExpirationDate")),
        "most_recent_app": _opt_str(attrs.get("MostRecentApp")),
        "city": _opt_str(attrs.get("City")),
        "state": _opt_str(attrs.get("State")),
        "regpermitting_link": _opt_str(attrs.get("Link")),
    }
    snapshot = {
        "title": (f"[{app_no}] Application record metadata snapshot "
                  f"(SFWMD GIS layer {LAYER_ALL_APPLICATIONS}; "
                  "not a permit document)"),
        "doc_type": "metadata_snapshot",
        "source_url": source_url,
        "source_document_id": _clean_str(attrs.get("APP_PERMIT_NO"))
        or app_no,
        "published_at": received,
        "retrieved_at": retrieved_at,
        "sha256": hashlib.sha256(canonical.encode()).hexdigest(),
        "classification": "other",
        "classification_confidence": 1.0,
        "is_demo": 0,
    }
    return {
        "permit": permit,
        "documents": [snapshot],
        "rejects": [],
        "source": source_url,
        "retrieved_at": retrieved_at,
        "is_demo": 0,
        "notes": ("GIS metadata only: this layer carries no document "
                  "index, and RegPermitting permit-file documents "
                  "are not collected (login/bot-walled for automated "
                  "fetch; see docs/SFWMD_INTEGRATION.md)."),
    }


def parse_sfwmd_query(payload, source_url: str,
                      retrieved_at: str) -> dict:
    """Parse one ArcGIS query JSON payload.

    Returns {"records": [...], "rejects": [...],
    "exceeded_transfer_limit": bool}. Per-feature error isolation
    mirrors parse_prmtdocs_index: a malformed feature is recorded in
    rejects as {"row_index", "reason", "row_repr"} and good features
    still parse, so len(records) + len(rejects) == len(features).
    Raises CollectorError when the payload is not a query response,
    carries an ArcGIS error object, has zero features (a targeted
    query finding nothing is a visible failure, never "no
    activity"), or every feature is rejected.
    """
    if not isinstance(payload, dict):
        raise CollectorError(
            f"SFWMD query response is not a JSON object (got "
            f"{type(payload).__name__}); refusing to guess at the shape")
    if isinstance(payload.get("error"), dict):
        err = payload["error"]
        raise CollectorError(
            f"SFWMD ArcGIS query returned an error: code="
            f"{err.get('code')} message={err.get('message')!r:.200}")
    features = payload.get("features")
    if not isinstance(features, list):
        raise CollectorError(
            "SFWMD query response has no 'features' list; refusing "
            "to guess at the shape")
    if not features:
        raise CollectorError(
            "SFWMD query returned no features for the requested "
            "permit/application (empty result is reported as a "
            "failure, never as 'no activity' -- check the number, "
            "and note the GIS layer is ERP applications only)")
    records, rejects = [], []
    for index, feature in enumerate(features):
        try:
            attrs = feature.get("attributes") \
                if isinstance(feature, dict) else None
            if attrs is None:
                raise ValueError(
                    f"feature is not a JSON object with attributes "
                    f"(got {type(feature).__name__})")
            records.append(_parse_feature(attrs, source_url,
                                          retrieved_at))
        except Exception as exc:  # per-row isolation: accounted, visible
            rejects.append({
                "row_index": index,
                "reason": f"{type(exc).__name__}: {exc}",
                "row_repr": repr(feature)[:200],
            })
    if not records:
        raise CollectorError(
            f"SFWMD query: all {len(features)} feature(s) rejected, "
            f"no usable records (first reject: row "
            f"{rejects[0]['row_index']}: {rejects[0]['reason']}; "
            f"row={rejects[0]['row_repr']})")
    return {
        "records": records,
        "rejects": rejects,
        "exceeded_transfer_limit": bool(
            payload.get("exceededTransferLimit")),
    }


class SFWMDCollector(SJRWMDCollector):
    """Collector for SFWMD ERP application/permit GIS metadata.

    Inherits SJRWMDCollector's robots handling, per-host rate
    limiting (crawl-delay honored), identifying user-agent, and
    visible-failure discipline. Adds the ArcGIS POST query.
    """

    source_name = "sfwmd"

    def __init__(self, conn: sqlite3.Connection | None = None,
                 base_url: str = DEFAULT_BASE_URL,
                 user_agent: str = USER_AGENT,
                 min_interval: float = 2.0,
                 timeout: float = 30.0,
                 opener=None):
        # opener(url, headers, timeout, data=None) -> bytes.
        # No fixture_dir mode: recorded responses live in
        # data/fixtures_live/sfwmd_*.json and are parsed directly
        # in tests, exactly like the SJRWMD live-parser tests.
        super().__init__(conn=conn, fixture_dir=None,
                         base_url=base_url, user_agent=user_agent,
                         min_interval=min_interval, timeout=timeout,
                         opener=opener or self._default_opener_post)

    @staticmethod
    def _default_opener_post(url: str, headers: dict, timeout: float,
                             data: bytes | None = None) -> bytes:
        request = urllib.request.Request(url, headers=headers,
                                         data=data)
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return resp.read()

    def _post_query(self, where: str) -> tuple[dict, str]:
        """One targeted ArcGIS query: robots, rate limit, POST.

        Transient connection drops get up to two bounded retries
        with backoff (district hosts drop connections; observed
        2026-12-14). HTTP errors are never retried: a 403/429 is a
        stop, recorded, not worked around.
        """
        url = self.base_url + QUERY_PATH
        parsed = urllib.parse.urlparse(url)
        parser = self._robots_for(parsed.scheme, parsed.netloc)
        if not parser.can_fetch(self.user_agent, url):
            raise CollectorError(
                f"blocked by robots.txt (reported, not "
                f"circumvented): {url}")
        crawl_delay = parser.crawl_delay(self.user_agent) or 0
        body = urllib.parse.urlencode({
            "where": where,
            "outFields": ",".join(OUT_FIELDS),
            "returnGeometry": "false",
            "f": "json",
        }).encode()
        last_exc: Exception | None = None
        for attempt in range(3):
            self._rate_limit(parsed.netloc,
                             extra_delay=float(crawl_delay))
            try:
                raw = self._opener(
                    url,
                    {"User-Agent": self.user_agent,
                     "Accept": "application/json",
                     "Content-Type":
                         "application/x-www-form-urlencoded"},
                    self.timeout, data=body)
                break
            except urllib.error.HTTPError as exc:
                raise CollectorError(
                    f"query failed for {url}: HTTP {exc.code} "
                    "(not retried; recorded, not circumvented)"
                ) from exc
            except (urllib.error.URLError, ConnectionError,
                    TimeoutError) as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(3 * (attempt + 1))
            except Exception as exc:
                raise CollectorError(
                    f"query failed for {url}: {exc}") from exc
        else:
            raise CollectorError(
                f"query failed for {url} after 3 attempts: {last_exc}")
        try:
            payload = json.loads(raw.decode("utf-8", errors="strict"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise CollectorError(
                f"SFWMD query response is not valid JSON: {exc}"
            ) from exc
        return payload, url

    def fetch_permit(self, permit_no: str | None = None,
                     application_no: str | None = None) -> list[dict]:
        """Records for one known permit or application, or raise.

        Exactly one of permit_no (e.g. '49-116453-P'; returns every
        application record for that permit in the layer) or
        application_no (e.g. '260326-62786') is required. There is
        deliberately no enumeration/search API: watchlist numbers
        are named explicitly, as with SJRWMD sequences. Every run
        is recorded in monitor_runs when a connection was supplied;
        failures raise CollectorError and are never disguised as
        empty/no-activity results.
        """
        started_at = now_iso()
        try:
            if bool(permit_no) == bool(application_no):
                raise CollectorError(
                    "fetch_permit requires exactly one of permit_no "
                    "or application_no (targeted query only; no "
                    "enumeration path is offered)")
            field, value = (("PERMIT_NO", permit_no) if permit_no
                            else ("APP_NO", application_no))
            value = str(value).strip()
            if not _ID_RE.match(value):
                raise CollectorError(
                    f"refusing malformed SFWMD identifier "
                    f"{value!r}: expected letters/digits/hyphens "
                    "(e.g. permit '49-116453-P', application "
                    "'260326-62786')")
            payload, url = self._post_query(f"{field}='{value}'")
            parsed = parse_sfwmd_query(payload, url, now_iso())
        except CollectorError as exc:
            self._record(started_at, "failed", error=str(exc))
            raise
        except Exception as exc:  # unexpected: still visible
            err = CollectorError(f"collector failure: {exc}")
            self._record(started_at, "failed", error=str(err))
            raise err from exc
        records = parsed["records"]
        docs_seen = sum(len(r.get("documents", [])) for r in records)
        notes = [
            f"feature row {rej['row_index']}: {rej['reason']}"
            for rej in parsed["rejects"]]
        if parsed["exceeded_transfer_limit"]:
            notes.append(
                "ArcGIS exceededTransferLimit=true: result set may "
                "be truncated; records are partial")
        if notes:
            self._record(
                started_at, "partial", docs_seen=docs_seen,
                error=("; ".join(notes))[:1000])
        else:
            self._record(started_at, "ok", docs_seen=docs_seen)
        return records

    def fetch_permit_index(self, permit_no: str,
                           sequences=None) -> list[dict]:
        """SJRWMD-shaped alias for coordinator unification.

        `sequences` is accepted for signature compatibility and
        ignored: SFWMD application numbers are returned by the
        permit query itself, not named in advance. To fetch one
        application directly use fetch_permit(application_no=...).
        """
        return self.fetch_permit(permit_no=str(permit_no))
