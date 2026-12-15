#!/usr/bin/env python3
"""Fetch live agency ArcGIS layer metadata and aggregate counts only.

No feature records, attachments, documents, or personal attributes are requested.
This is a live source-reference utility, not a permit collector or rights grant.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse, urlunparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "live-florida-source-reference.json"
MAX_RESPONSE_BYTES = 2_000_000
TIMEOUT_SECONDS = 20
USER_AGENT = "ZQM-Observatory-Live-Source-Reference/1.0 (+https://github.com/ZQM-Computing/zqm-observatory)"
PARTY_FIELD_MARKERS = ("APPLICANT", "PERMITTEE", "OWNER", "FIRSTNAME", "LASTNAME", "MIDDLENAME", "COMPANY", "JOB_TITLE", "PARTY", "CONTACT", "EMAIL", "PHONE", "MOBILE", "FAX", "CREATED_USER", "LAST_EDITED_USER", "EDITOR", "REVIEWER")
LOCATION_FIELD_MARKERS = ("ADDRESS", "ZIP", "POSTAL", "LATITUDE", "LONGITUDE", "LAT_", "LONG_", "LON_", "COORD", "GEOMETRY", "LOCATION")
ALLOWED_ENDPOINTS = {
    "https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19",
    "https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3",
    "https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/1",
    "https://services.arcgis.com/s8wtJX9suxFen6TA/ArcGIS/rest/services/Environmental_Resource_Permit_ERP/FeatureServer/0",
}

class NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def validate_source(source: Any) -> tuple[str | None, str | None]:
    """Validate a fixed ArcGIS layer URL and expected layer ID before networking."""
    if not isinstance(source, dict):
        return None, "source entry must be an object"
    url, layer_id = source.get("metadata_url"), source.get("layer_id")
    if not isinstance(url, str) or not isinstance(layer_id, int) or isinstance(layer_id, bool) or layer_id < 0:
        return None, "metadata_url and non-negative integer layer_id are required"
    try:
        parsed, port = urlparse(url), urlparse(url).port
    except ValueError:
        return None, "malformed metadata URL"
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or port not in (None, 443):
        return None, "only credential-free HTTPS URLs on the standard port are allowed"
    if parsed.query or parsed.fragment:
        return None, "registered metadata URLs must not contain a query or fragment"
    if url not in ALLOWED_ENDPOINTS:
        return None, "metadata URL is not in the code-level source allowlist"
    if parsed.path.rstrip("/").rsplit("/", 1)[-1] != str(layer_id):
        return None, "layer_id does not match the final URL path segment"
    path_lower = parsed.path.lower()
    if not ("/arcgis/rest/services/" in path_lower and path_lower.endswith(("/mapserver/" + str(layer_id), "/featureserver/" + str(layer_id)))):
        return None, "URL is not an ArcGIS REST layer endpoint"
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), "", "", "")), None

def _epoch_utc(value: Any) -> str | None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    try:
        return datetime.fromtimestamp(value / 1000, tz=timezone.utc).isoformat()
    except (ValueError, OverflowError, OSError):
        return None

def summarize_metadata(payload: Any, expected_layer_id: int) -> dict[str, Any]:
    if not isinstance(payload, dict) or "error" in payload or "features" in payload:
        raise ValueError("response is not an ArcGIS layer metadata object")
    if payload.get("id") != expected_layer_id or not isinstance(payload.get("name"), str):
        raise ValueError("response layer ID/name does not match the registered source")
    fields = payload.get("fields", [])
    if not isinstance(fields, list) or any(not isinstance(item, dict) or not isinstance(item.get("name"), str) for item in fields):
        raise ValueError("metadata fields must be an array of named field objects")
    editing = payload.get("editingInfo") if isinstance(payload.get("editingInfo"), dict) else {}
    advanced = payload.get("advancedQueryCapabilities") if isinstance(payload.get("advancedQueryCapabilities"), dict) else {}
    extent = payload.get("extent") if isinstance(payload.get("extent"), dict) else {}
    spatial = extent.get("spatialReference") if isinstance(extent.get("spatialReference"), dict) else payload.get("spatialReference")
    wkid = (spatial.get("latestWkid") or spatial.get("wkid")) if isinstance(spatial, dict) else None
    return {
        "layer_id": payload["id"], "name": payload["name"], "description": payload.get("description"),
        "type": payload.get("type"), "geometry_type": payload.get("geometryType"),
        "spatial_reference_wkid": wkid, "max_record_count": payload.get("maxRecordCount"),
        "has_attachments": payload.get("hasAttachments"),
        "supports_pagination": advanced.get("supportsPagination"),
        "supports_statistics": advanced.get("supportsStatistics"),
        "object_id_field": payload.get("objectIdField"), "global_id_field": payload.get("globalIdField"),
        "last_edit_utc": _epoch_utc(editing.get("lastEditDate")),
        "schema_last_edit_utc": _epoch_utc(editing.get("schemaLastEditDate")),
        "field_count": len(fields),
        "fields": [{"name": item.get("name"), "type": item.get("type"), "alias": item.get("alias")} for item in fields],
        "party_or_personal_data_review_fields": [item["name"] for item in fields if any(marker in item["name"].upper() for marker in PARTY_FIELD_MARKERS)],
        "location_precision_review_fields": [item["name"] for item in fields if any(marker in item["name"].upper() for marker in LOCATION_FIELD_MARKERS)],
    }

def parse_count(payload: Any) -> int:
    if not isinstance(payload, dict) or "error" in payload or "features" in payload:
        raise ValueError("count response is not a count-only ArcGIS response")
    count = payload.get("count")
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise ValueError("count response lacks a non-negative integer count")
    return count

def _request_json(url: str, opener: Any) -> tuple[dict[str, Any], int, str]:
    request = Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
    with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
        status, content_type = response.status, response.headers.get("Content-Type", "")
        raw = response.read(MAX_RESPONSE_BYTES + 1)
    if status != 200:
        raise ValueError(f"unexpected HTTP status {status}")
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("response exceeds configured byte limit")
    if "json" not in content_type.lower() and "text/plain" not in content_type.lower():
        raise ValueError("response content type is neither JSON nor ArcGIS text/plain JSON")
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("response JSON root is not an object")
    return payload, len(raw), hashlib.sha256(raw).hexdigest()

def capture_source(source: dict[str, Any], include_counts: bool = False, opener: Any = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "source_id": source.get("id"), "title": source.get("title"), "publisher": source.get("publisher"),
        "source_scope": source.get("source_scope"), "rights_state": source.get("rights_state", "unknown"),
        "record_collection": "blocked_pending_source_specific_rights_review",
        "feature_records_requested": False, "attachments_requested": False,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(), "status": "ERROR",
        "count_status": "NOT_REQUESTED",
    }
    url, reason = validate_source(source)
    if reason:
        result["reason"] = reason
        return result
    result["metadata_url"] = url + "?f=pjson"
    opener = opener or build_opener(NoRedirectHandler())
    try:
        payload, byte_count, digest = _request_json(result["metadata_url"], opener)
        metadata = summarize_metadata(payload, source["layer_id"])
        result.update(status="OK", metadata=metadata, metadata_response_bytes=byte_count, metadata_sha256=digest)
    except HTTPError as exc:
        result["reason"] = f"metadata HTTP error {exc.code}"
        return result
    except (URLError, TimeoutError, OSError, HTTPException, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        result["reason"] = f"metadata request failed: {exc}"
        return result
    if include_counts and source.get("aggregate_count_query_allowed") is not True:
        result["count_status"] = "BLOCKED_BY_SOURCE_REVIEW"
    elif include_counts:
        query_url = url + "/query?" + urlencode({"where": "1=1", "returnCountOnly": "true", "f": "json"})
        try:
            count_payload, count_bytes, count_digest = _request_json(query_url, opener)
            result["record_count_reference"] = {
                "count": parse_count(count_payload), "query_type": "aggregate_count_only",
                "response_bytes": count_bytes, "response_sha256": count_digest,
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                "interpretation": "Live source-reported feature count; not a permit census or completeness claim.",
            }
            result["count_status"] = "OK"
        except HTTPError as exc:
            result.update(count_status="ERROR", count_error=f"HTTP error {exc.code}")
        except (URLError, TimeoutError, OSError, HTTPException, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            result.update(count_status="ERROR", count_error=str(exc))
    return result

def build_report(config: Any, include_counts: bool = False, opener: Any = None) -> dict[str, Any]:
    if not isinstance(config, dict) or config.get("schema_version") != 1 or not isinstance(config.get("sources"), list):
        raise ValueError("config must be schema_version 1 with a sources array")
    ids = [item.get("id") for item in config["sources"] if isinstance(item, dict)]
    if len(ids) != len(config["sources"]) or len(ids) != len(set(ids)):
        raise ValueError("source entries must be objects with unique IDs")
    sources = [capture_source(item, include_counts=include_counts, opener=opener) for item in config["sources"]]
    return {
        "schema_version": 1, "report_type": "live-agency-source-reference",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": {
            "live_metadata_requested": True, "aggregate_count_requested": include_counts,
            "feature_records_requested": False, "attachments_requested": False, "documents_requested": False,
            "record_collection_authorized": False, "publication_authorized": False,
            "note": "Live source references only. No permit/application feature records are fetched, stored, transformed, or published.",
        },
        "counts": {
            "sources": len(sources), "ok": sum(x.get("status") == "OK" for x in sources),
            "errors": sum(x.get("status") == "ERROR" for x in sources),
            "count_errors": sum(x.get("count_status") == "ERROR" for x in sources),
            "count_queries_blocked_by_source_review": sum(x.get("count_status") == "BLOCKED_BY_SOURCE_REVIEW" for x in sources),
            "with_live_count": sum("record_count_reference" in x for x in sources),
        },
        "sources": sources,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, help="Write report to a private/local path; stdout if omitted.")
    parser.add_argument("--include-counts", action="store_true", help="Request aggregate counts only where the source registry explicitly allows this operation.")
    parser.add_argument("--strict", action="store_true", help="Exit nonzero if any source reference fails.")
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        report = build_report(config, include_counts=args.include_counts)
        serialized = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(serialized, encoding="utf-8")
        else:
            print(serialized, end="")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: cannot build live source reference: {exc}", file=sys.stderr)
        return 2
    print(f"Live source reference: {report['counts']['ok']} OK, {report['counts']['errors']} errors, {report['counts']['with_live_count']} aggregate counts; no feature records requested.", file=sys.stderr)
    return 1 if args.strict and (report["counts"]["errors"] or report["counts"]["count_errors"]) else 0

if __name__ == "__main__":
    raise SystemExit(main())
