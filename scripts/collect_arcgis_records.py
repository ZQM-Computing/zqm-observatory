#!/usr/bin/env python3
"""Fail-closed, resumable capture of explicitly authorized ArcGIS permit layers."""
from __future__ import annotations

import argparse
import hashlib
import email.utils
import json
import math
import os
import re
import stat
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "arcgis-record-collection.json"
MAX_RESPONSE_BYTES = 32 * 1024 * 1024
TIMEOUT_SECONDS = 45
MAX_RATE_LIMIT_RETRIES = 1
MAX_RATE_LIMIT_WAIT_SECONDS = 300
MAX_ADAPTIVE_INTERVAL_SECONDS = 10
MAX_CONSECUTIVE_SLOW_RESPONSES = 3
SLOW_RESPONSE_SECONDS = 5.0
USER_AGENT = "ZQM-Observatory-Authorized-Record-Collector/1.0 (+https://github.com/ZQM-Computing/zqm-observatory)"
ALLOWED_ENDPOINTS = {
    "https://ca.dep.state.fl.us/arcgis/rest/services/Map_Direct/Program_Support/MapServer/19",
    "https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/3",
    "https://ags.dep.state.fl.us/arcgis/rest/services/OpenData/ERP/MapServer/1",
    "https://services.arcgis.com/s8wtJX9suxFen6TA/ArcGIS/rest/services/Environmental_Resource_Permit_ERP/FeatureServer/0",
}


class NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def atomic_write(path: Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temp = path.with_name(path.name + ".tmp")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    finally:
        if temp.exists():
            temp.unlink()


def write_json(path: Path, value) -> bytes:
    raw = (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    atomic_write(path, raw)
    return raw


def validate_source(source):
    if not isinstance(source, dict):
        return None, "source entry must be an object"
    url, layer_id = source.get("metadata_url"), source.get("layer_id")
    if not isinstance(url, str) or not isinstance(layer_id, int) or isinstance(layer_id, bool):
        return None, "metadata_url and integer layer_id are required"
    if url not in ALLOWED_ENDPOINTS or not url.startswith("https://") or "?" in url or "#" in url:
        return None, "metadata URL is not an exact approved HTTPS endpoint"
    if url.rsplit("/", 1)[-1] != str(layer_id):
        return None, "layer ID does not match metadata URL"
    return url, None


def validate_authorization(source, now=None):
    if not isinstance(source, dict):
        return False, "source entry is invalid"
    if source.get("feature_query_authorized") is not True:
        return False, "feature queries are not authorized for this source"
    if source.get("raw_storage_authorized") is not True:
        return False, "private raw-record storage is not authorized for this source"
    if source.get("personal_data_handling_authorized") is not True:
        return False, "handling of personal and precise-location fields is not authorized for this source"
    if source.get("storage_encryption_verified") is not True:
        return False, "private storage encryption has not been verified for this source"
    if not isinstance(source.get("authorization_reference"), str) or not source["authorization_reference"].strip():
        return False, "authorization reference is missing"
    if not isinstance(source.get("approved_by"), str) or not source["approved_by"].strip():
        return False, "approver identity is missing"
    expiry = source.get("authorization_expires_utc")
    if not isinstance(expiry, str) or not expiry.strip():
        return False, "authorization expiry is missing"
    try:
        parsed = datetime.fromisoformat(expiry.replace("Z", "+00:00"))
    except ValueError:
        return False, "authorization expiry is not ISO-8601"
    if parsed.tzinfo is None:
        return False, "authorization expiry must include a timezone"
    if parsed <= (now or datetime.now(timezone.utc)):
        return False, "authorization has expired"
    return True, "authorized"


def validate_private_root(path):
    resolved = path.expanduser().resolve()
    if resolved == Path(resolved.anchor):
        raise ValueError("filesystem root cannot be used as private capture storage")
    try:
        resolved.relative_to(ROOT)
    except ValueError:
        pass
    else:
        raise ValueError("private capture root must be outside the Git repository")
    if resolved.exists():
        if not resolved.is_dir():
            raise ValueError("private capture root is not a directory")
        if stat.S_IMODE(resolved.stat().st_mode) & 0o077:
            raise ValueError("existing private capture root has group/other permissions; secure it before use")
    else:
        resolved.mkdir(parents=True, exist_ok=False, mode=0o700)
        os.chmod(resolved, 0o700)
    if not resolved.is_dir():
        raise ValueError("private capture root is not a directory")
    return resolved


class RequestPacer:
    """Enforce a minimum delay between requests to a single source."""
    def __init__(self, interval_seconds=0.5, clock=time.monotonic, sleep=time.sleep):
        if (not isinstance(interval_seconds, (int, float)) or isinstance(interval_seconds, bool)
                or not math.isfinite(interval_seconds) or interval_seconds < 0.5):
            raise ValueError("request interval must be finite and cannot be lower than the 500 ms safety floor")
        self.interval_seconds = float(interval_seconds)
        self.clock = clock
        self.sleep = sleep
        self.last_request_at = None
        self.slow_responses = 0
        self.consecutive_slow_responses = 0

    def observe(self, elapsed_seconds):
        if elapsed_seconds >= SLOW_RESPONSE_SECONDS:
            self.consecutive_slow_responses += 1
            self.interval_seconds = min(MAX_ADAPTIVE_INTERVAL_SECONDS, max(0.5, self.interval_seconds * 2))
            if self.consecutive_slow_responses >= MAX_CONSECUTIVE_SLOW_RESPONSES:
                raise RuntimeError("source response latency remains elevated; stopping collection to protect service availability")
        else:
            self.consecutive_slow_responses = 0
            if elapsed_seconds < 1.0:
                self.slow_responses += 1
                if self.slow_responses >= 10:
                    self.interval_seconds = max(0.5, self.interval_seconds * 0.9)
                    self.slow_responses = 0

    def wait(self):
        now = self.clock()
        if self.last_request_at is not None:
            remaining = self.interval_seconds - (now - self.last_request_at)
            if remaining > 0:
                self.sleep(remaining)
        self.last_request_at = self.clock()


def retry_after_seconds(value):
    if not value:
        return None
    if value.isdigit():
        return int(value)
    try:
        target = email.utils.parsedate_to_datetime(value)
        if target.tzinfo is None:
            target = target.replace(tzinfo=timezone.utc)
        return max(0, (target - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None


def request_json(url, opener, params=None, pacer=None, source=None): 
    body = urlencode(params).encode("ascii") if params is not None else None
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if body is not None:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    request = Request(url, data=body, headers=headers, method="POST" if body is not None else "GET")
    for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
        try:
            if pacer is not None:
                pacer.wait()
            if source is None:
                raise PermissionError("source authorization context is required for every request")
            authorized, reason = validate_authorization(source)
            if not authorized:
                raise PermissionError(reason)
            started = time.monotonic()
            with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
                status = response.status
                content_type = response.headers.get("Content-Type", "")
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            elapsed = time.monotonic() - started
            if pacer is not None:
                pacer.observe(elapsed)
            if status != 200 or len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError("unexpected HTTP status or response exceeds 32 MiB")
            if "json" not in content_type.lower() and "text/plain" not in content_type.lower():
                raise ValueError("response content type is not JSON")
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict) or "error" in payload:
                raise ValueError("ArcGIS response is not a successful JSON object")
            return payload, raw
        except HTTPError as exc:
            # Only a single bounded retry is allowed for explicit rate limiting.
            if exc.code not in (429, 503) or attempt >= MAX_RATE_LIMIT_RETRIES:
                raise
            retry = exc.headers.get("Retry-After") if exc.headers else None
            delay = retry_after_seconds(retry)
            if delay is None:
                delay = 30
            if delay > MAX_RATE_LIMIT_WAIT_SECONDS:
                raise RuntimeError("Retry-After exceeds five-minute safety ceiling; stopping collection") from exc
            time.sleep(delay)
    raise RuntimeError("rate-limit retry budget exhausted")


def request_with_event_log(url, opener, run_dir, stage, params=None, pacer=None, source=None):
    try:
        return request_json(url, opener, params=params, pacer=pacer, source=source)
    except Exception as exc:
        event_path = run_dir / "operator-events.json"
        try:
            events = json.loads(event_path.read_text(encoding="utf-8")) if event_path.is_file() else []
        except (OSError, ValueError):
            events = []
        events.append({
            "stage": stage,
            "error_type": type(exc).__name__,
            "occurred_at_utc": utc_now(),
            "action": "collection_stopped",
        })
        write_json(event_path, events)
        raise


def metadata_facts(payload, layer_id):
    if payload.get("id") != layer_id or not isinstance(payload.get("name"), str):
        raise ValueError("live metadata does not match registered layer")
    fields = payload.get("fields")
    if not isinstance(fields, list):
        raise ValueError("live metadata has no field list")
    advanced = payload.get("advancedQueryCapabilities")
    advanced = advanced if isinstance(advanced, dict) else {}
    editing = payload.get("editingInfo")
    editing = editing if isinstance(editing, dict) else {}
    names = {item.get("name") for item in fields if isinstance(item, dict)}
    oid = payload.get("objectIdField") or payload.get("objectIdFieldName")
    if not isinstance(oid, str) or oid not in names:
        oid_fields = [item.get("name") for item in fields if isinstance(item, dict) and item.get("type") == "esriFieldTypeOID"]
        oid = oid_fields[0] if len(oid_fields) == 1 else None
    max_records = payload.get("maxRecordCount")
    if not isinstance(oid, str) or oid not in names:
        raise ValueError("object ID field is missing or ambiguous in live field schema")
    if not isinstance(max_records, int) or max_records < 1:
        raise ValueError("invalid live maxRecordCount")
    if advanced.get("supportsPagination") is not True:
        raise ValueError("source does not advertise pagination support")
    if "Query" not in str(payload.get("capabilities", "")):
        raise ValueError("source metadata does not advertise Query capability")
    return {
        "id": payload["id"], "name": payload["name"], "object_id_field": oid,
        "max_record_count": max_records, "supports_pagination": True,
        "supports_order_by": advanced.get("supportsOrderBy"),
        "has_attachments": payload.get("hasAttachments"),
        "geometry_type": payload.get("geometryType"),
        "last_edit_date_ms": editing.get("lastEditDate"),
        "data_last_edit_date_ms": editing.get("dataLastEditDate"),
        "schema_last_edit_date_ms": editing.get("schemaLastEditDate"),
        "field_names": sorted(name for name in names if isinstance(name, str)),
    }


def stable_batches(values, size):
    if size < 1:
        raise ValueError("batch size must be positive")
    return [values[i:i + size] for i in range(0, len(values), size)]


def verify_resume(run_dir, metadata_sha, source_id=None, run_id=None, metadata_facts_expected=None):
    manifest_path, ids_path = run_dir / "manifest.json", run_dir / "object-ids.json"
    if not manifest_path.is_file() or not ids_path.is_file():
        raise ValueError("resume requires manifest and object ID snapshot")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("resume manifest must be an object")
    if manifest.get("source_id") != source_id or manifest.get("run_id") != run_id:
        raise ValueError("resume source or run identity does not match the requested capture")
    ids_raw = ids_path.read_bytes()
    if sha256(ids_raw) != manifest.get("object_ids_sha256"):
        raise ValueError("object ID snapshot checksum mismatch")
    if manifest.get("metadata_sha256") != metadata_sha:
        raise ValueError("source metadata changed; start a new capture")
    if metadata_facts_expected is not None and manifest.get("metadata_facts") != metadata_facts_expected:
        raise ValueError("resume metadata facts do not match the current validated source schema")
    ids_payload = json.loads(ids_raw.decode("utf-8"))
    ids = ids_payload.get("object_ids") if isinstance(ids_payload, dict) else None
    if (not isinstance(ids, list)
            or any(not isinstance(value, (int, str)) or isinstance(value, bool)
                   or (isinstance(value, str) and not value.strip()) for value in ids)
            or len(ids) != len(set(ids))
            or manifest.get("object_id_count") != len(ids)):
        raise ValueError("object ID snapshot is malformed or does not match its declared count")
    pages = manifest.get("pages")
    if not isinstance(pages, list):
        raise ValueError("resume manifest pages must be an array")
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("path"), str):
            raise ValueError("resume manifest contains a malformed page entry")
        path = (run_dir / page["path"]).resolve()
        try:
            path.relative_to(run_dir.resolve())
        except ValueError:
            raise ValueError("checkpoint page path escapes the run directory")
        if not path.is_file() or sha256(path.read_bytes()) != page["sha256"]:
            raise ValueError("existing page checksum mismatch: " + page.get("path", "unknown"))
    return manifest, ids


def verify_page_checkpoints(run_dir, manifest, object_ids, batch_size):
    """Validate checkpoint structure and page contents against the immutable ID snapshot.

    The manifest is a recovery index, not a trust root: every page is re-read,
    parsed, and reconciled to the exact deterministic batch before it is skipped
    on resume or counted toward completion.
    """
    if not isinstance(manifest, dict) or not isinstance(manifest.get("pages"), list):
        raise ValueError("checkpoint manifest pages must be an array")
    batches = stable_batches(object_ids, batch_size)
    expected_by_page = {number: batch for number, batch in enumerate(batches, start=1)}
    seen_pages = set()
    seen_paths = set()
    verified = {}
    total_records = 0

    for entry in manifest["pages"]:
        if not isinstance(entry, dict):
            raise ValueError("checkpoint page entry must be an object")
        number = entry.get("page_number")
        if type(number) is not int or number not in expected_by_page:
            raise ValueError("checkpoint page number is invalid or outside the expected batch range")
        if number in seen_pages:
            raise ValueError("duplicate checkpoint page number")
        seen_pages.add(number)
        expected_path = Path("pages") / ("page-%06d.json" % number)
        if entry.get("path") != str(expected_path):
            raise ValueError("checkpoint page path does not match its deterministic page number")
        if str(expected_path) in seen_paths:
            raise ValueError("duplicate checkpoint page path")
        seen_paths.add(str(expected_path))
        expected_ids = expected_by_page[number]
        if type(entry.get("requested_ids")) is not int or entry["requested_ids"] != len(expected_ids):
            raise ValueError("checkpoint requested ID count does not match the immutable ID batch")
        if type(entry.get("returned_records")) is not int or entry["returned_records"] != len(expected_ids):
            raise ValueError("checkpoint returned record count does not match the immutable ID batch")
        digest = entry.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("checkpoint page SHA-256 is malformed")
        page_path = run_dir / expected_path
        if not page_path.is_file():
            raise ValueError("checkpoint page file is missing: " + str(expected_path))
        raw = page_path.read_bytes()
        if sha256(raw) != digest:
            raise ValueError("checkpoint page checksum mismatch: " + str(expected_path))
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("checkpoint page is not valid UTF-8 JSON: " + str(expected_path)) from exc
        features = payload.get("features") if isinstance(payload, dict) else None
        if not isinstance(features, list) or payload.get("exceededTransferLimit") is True:
            raise ValueError("checkpoint page has invalid features or a transfer-limit flag")
        metadata_facts_record = manifest.get("metadata_facts")
        object_id_field = metadata_facts_record.get("object_id_field") if isinstance(metadata_facts_record, dict) else None
        if not isinstance(object_id_field, str) or not object_id_field:
            raise ValueError("checkpoint manifest has no validated object ID field")
        returned_ids = []
        for feature in features:
            attrs = feature.get("attributes") if isinstance(feature, dict) else None
            value = attrs.get(object_id_field) if isinstance(attrs, dict) else None
            if (not isinstance(attrs, dict) or object_id_field not in attrs
                    or isinstance(value, bool) or not isinstance(value, (int, str))
                    or (isinstance(value, str) and not value.strip())):
                raise ValueError("checkpoint feature lacks a valid object ID")
            returned_ids.append(value)
        if len(returned_ids) != len(set(returned_ids)) or set(returned_ids) != set(expected_ids):
            raise ValueError("checkpoint feature IDs do not exactly match the immutable page batch")
        verified[number] = entry
        total_records += len(features)

    pages_dir = run_dir / "pages"
    if pages_dir.exists():
        actual_pages = {path.name for path in pages_dir.iterdir() if path.is_file()}
        expected_files = {Path(path).name for path in seen_paths}
        if actual_pages != expected_files:
            raise ValueError("orphan or untracked files exist in the pages directory; manual recovery required")
    declared_total = manifest.get("records_captured")
    if type(declared_total) is not int or declared_total != total_records:
        raise ValueError("manifest records_captured does not reconcile with verified page contents")
    return verified


def build_where_clause(source, modified_since_epoch_ms=None, overlap_seconds=None):
    delta_field = source.get("delta_field") if isinstance(source, dict) else None
    if modified_since_epoch_ms is None:
        if overlap_seconds is not None:
            raise ValueError("--overlap-seconds requires --modified-since-epoch-ms")
        return "1=1", None, None, None
    if not isinstance(modified_since_epoch_ms, int) or isinstance(modified_since_epoch_ms, bool) or modified_since_epoch_ms < 0:
        raise ValueError("--modified-since-epoch-ms must be a non-negative integer")
    if not isinstance(delta_field, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", delta_field):
        raise ValueError("this source has no verified delta field")
    if overlap_seconds is None:
        overlap_seconds = source.get("delta_overlap_seconds", 86400)
    if not isinstance(overlap_seconds, int) or isinstance(overlap_seconds, bool) or overlap_seconds < 0 or overlap_seconds > 604800:
        raise ValueError("delta overlap must be between 0 and 604800 seconds")
    effective_since_ms = max(0, modified_since_epoch_ms - overlap_seconds * 1000)
    delta_time = datetime.fromtimestamp(effective_since_ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    return f"{delta_field} >= TIMESTAMP '{delta_time}'", effective_since_ms, overlap_seconds, delta_field


def collect(source, private_root, run_id, resume=False, opener=None, max_records=None, modified_since_epoch_ms=None, overlap_seconds=None):
    authorized, reason = validate_authorization(source)
    if not authorized:
        raise PermissionError(reason)
    url, reason = validate_source(source)
    if reason:
        raise ValueError(reason)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", run_id):
        raise ValueError("run ID must be a simple 1-80 character slug")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,99}", str(source.get("id", ""))):
        raise ValueError("source ID must be a safe lowercase slug")
    if max_records is not None and max_records < 0:
        raise ValueError("--max-records must be non-negative")
    where_clause, effective_since_ms, overlap_seconds, delta_field = build_where_clause(
        source, modified_since_epoch_ms, overlap_seconds
    )
    root = validate_private_root(private_root)
    source_dir = root / source["id"]
    source_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    if source_dir.resolve().parent != root.resolve():
        raise ValueError("source storage path escapes private root")
    try:
        os.chmod(source_dir, 0o700)
    except OSError:
        pass
    run_dir = source_dir / run_id
    if run_dir.exists() and run_dir.resolve().parent != source_dir.resolve():
        raise ValueError("run storage path escapes source directory")
    if run_dir.exists() and not resume:
        raise FileExistsError("run exists; use --resume with the same run ID")
    run_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(run_dir, 0o700)
    except OSError:
        pass
    opener = opener or build_opener(NoRedirectHandler())
    interval = source.get("minimum_request_interval_seconds", 0.5)
    pacer = RequestPacer(interval)
    write_json(run_dir / "operator-events.json", [])
    metadata, metadata_raw = request_with_event_log(url + "?f=pjson", opener, run_dir, "initial_metadata", pacer=pacer, source=source)
    facts = metadata_facts(metadata, source["layer_id"])
    metadata_sha = sha256(metadata_raw)
    if resume:
        manifest, object_ids = verify_resume(
            run_dir, metadata_sha, source_id=source["id"], run_id=run_id,
            metadata_facts_expected=facts,
        )
        if manifest.get("requested_record_cap") != max_records:
            raise ValueError("resume max-records setting differs from the original run")
        if manifest.get("where_clause") != where_clause or manifest.get("delta_requested_since_epoch_ms") != modified_since_epoch_ms:
            raise ValueError("resume delta watermark differs from the original run")
    else:
        ids_payload, _ = request_with_event_log(url + "/query", opener, run_dir, "object_id_snapshot", {
            "where": where_clause, "returnIdsOnly": "true", "returnGeometry": "false", "f": "json",
        }, pacer=pacer, source=source)
        object_ids = ids_payload.get("objectIds")
        if not isinstance(object_ids, list) or any(not isinstance(value, (int, str)) or isinstance(value, bool) or (isinstance(value, str) and not value.strip()) for value in object_ids):
            raise ValueError("ArcGIS did not return a valid scalar objectIds array")
        if ids_payload.get("exceededTransferLimit") is True or len(object_ids) >= 1_000_000:
            raise ValueError("object ID response may be truncated by the ArcGIS one-million-ID ceiling; refusing completeness claim")
        if len(object_ids) != len(set(object_ids)):
            raise ValueError("object ID snapshot contains duplicates")
        object_ids = sorted(object_ids, key=lambda value: (isinstance(value, str), value if isinstance(value, int) else str(value)))
        ids_raw = (json.dumps({"object_ids": object_ids}, separators=(",", ":")) + "\n").encode("utf-8")
        atomic_write(run_dir / "object-ids.json", ids_raw)
        write_json(run_dir / "source-metadata.json", metadata)
        manifest = {
            "schema_version": 1, "source_id": source["id"], "run_id": run_id,
            "status": "initializing", "started_at_utc": utc_now(),
            "metadata_url": url, "metadata_sha256": metadata_sha, "metadata_facts": facts,
            "object_ids_sha256": sha256(ids_raw), "object_id_count": len(object_ids),
            "capture_mode": "delta" if modified_since_epoch_ms is not None else "baseline",
            "delta_field": delta_field if modified_since_epoch_ms is not None else None,
            "delta_requested_since_epoch_ms": modified_since_epoch_ms,
            "delta_effective_since_epoch_ms": effective_since_ms,
            "delta_overlap_seconds": overlap_seconds if modified_since_epoch_ms is not None else None,
            "where_clause": where_clause,
            "query_parameters": {"where": where_clause, "returnIdsOnly": True, "feature_out_fields": "*", "returnGeometry": True},
            "pages": [], "errors": [], "records_captured": 0, "pagination_complete": False,
            "requested_record_cap": max_records,
        }
        write_json(run_dir / "manifest.json", manifest)
    if max_records is not None:
        if max_records < 0:
            raise ValueError("--max-records must be non-negative")
        object_ids = object_ids[:max_records]
        manifest["requested_record_cap"] = max_records
    batch_size = min(facts["max_record_count"], 500)
    batches = stable_batches(object_ids, batch_size)
    completed = set(verify_page_checkpoints(run_dir, manifest, object_ids, batch_size))
    for page_number, batch in enumerate(batches, start=1):
        if page_number in completed:
            continue
        try:
            payload, raw = request_with_event_log(url + "/query", opener, run_dir, "feature_page_%06d" % page_number, {
                "objectIds": ",".join(str(value) for value in batch),
                "outFields": "*", "returnGeometry": "true", "f": "json",
            }, pacer=pacer, source=source)
            features = payload.get("features")
            if not isinstance(features, list) or payload.get("exceededTransferLimit") is True:
                raise ValueError("page response is missing features or reports exceededTransferLimit")
            returned_ids = []
            for feature in features:
                attrs = feature.get("attributes") if isinstance(feature, dict) else None
                if not isinstance(attrs, dict) or facts["object_id_field"] not in attrs:
                    raise ValueError("feature lacks registered object ID")
                returned_ids.append(attrs[facts["object_id_field"]])
            if len(returned_ids) != len(set(returned_ids)) or set(returned_ids) != set(batch):
                raise ValueError("returned feature IDs do not exactly match requested IDs")
            relpath = Path("pages") / ("page-%06d.json" % page_number)
            if (run_dir / relpath).exists():
                raise ValueError("orphan page file exists without a committed manifest entry; manual recovery required")
            atomic_write(run_dir / relpath, raw)
            manifest.setdefault("pages", []).append({
                "page_number": page_number, "path": str(relpath),
                "requested_ids": len(batch), "returned_records": len(features),
                "sha256": sha256(raw), "captured_at_utc": utc_now(),
            })
            manifest["records_captured"] = sum(item["returned_records"] for item in manifest["pages"])
            manifest["status"] = "running"
            write_json(run_dir / "manifest.json", manifest)
        except Exception as exc:
            manifest.setdefault("errors", []).append({
                "page_number": page_number, "stage": "page_fetch_or_validation",
                "error_type": type(exc).__name__, "occurred_at_utc": utc_now(),
            })
            manifest["status"] = "interrupted"
            write_json(run_dir / "manifest.json", manifest)
            raise
    final_metadata, final_raw = request_with_event_log(url + "?f=pjson", opener, run_dir, "final_metadata", pacer=pacer, source=source)
    final_facts = metadata_facts(final_metadata, source["layer_id"])
    start_marker = facts.get("data_last_edit_date_ms") or facts.get("last_edit_date_ms")
    end_marker = final_facts.get("data_last_edit_date_ms") or final_facts.get("last_edit_date_ms")
    timestamp_available = start_marker is not None and end_marker is not None
    changed = timestamp_available and end_marker != start_marker
    expected = len(object_ids)
    verified_pages = verify_page_checkpoints(run_dir, manifest, object_ids, batch_size)
    captured = sum(item["returned_records"] for item in verified_pages.values())
    capped = max_records is not None and max_records < manifest.get("object_id_count", 0)
    complete = not capped and captured == expected and timestamp_available and not changed
    manifest.update({
        "finished_at_utc": utc_now(), "final_metadata_sha256": sha256(final_raw),
        "final_data_last_edit_date_ms": final_facts.get("data_last_edit_date_ms"),
        "source_edit_marker_available": timestamp_available,
        "source_data_changed_during_capture": changed,
        "source_change_check_available": timestamp_available,
        "pagination_complete": complete, "status": "complete" if complete else "partial_or_source_changed",
        "records_captured": captured, "expected_records": expected,
        "partial_reason": None if complete else ("source data changed during capture" if changed else ("source edit timestamp unavailable" if not timestamp_available else "record cap or incomplete page coverage")),
    })
    write_json(run_dir / "manifest.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--private-root", type=Path, required=True)
    parser.add_argument("--run-id", default=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--max-records", type=int)
    parser.add_argument("--modified-since-epoch-ms", type=int, help="Capture records whose verified source delta field is at or after this UTC epoch-millisecond watermark")
    parser.add_argument("--overlap-seconds", type=int, help="Overlap window for incremental capture; defaults to the source registry setting")
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        if config.get("schema_version") != 1 or not isinstance(config.get("sources"), list):
            raise ValueError("invalid authorization registry")
        matches = [item for item in config["sources"] if item.get("id") == args.source_id]
        if len(matches) != 1:
            raise ValueError("source ID absent or duplicated")
        source = matches[0]
        # Gate is checked before any network request or storage creation.
        ok, reason = validate_authorization(source)
        if not ok:
            raise PermissionError(reason)
        manifest = collect(source, args.private_root, args.run_id, args.resume, max_records=args.max_records, modified_since_epoch_ms=args.modified_since_epoch_ms, overlap_seconds=args.overlap_seconds)
    except PermissionError as exc:
        print("BLOCKED: " + str(exc), file=sys.stderr)
        return 3
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, HTTPError, URLError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps({
        "source_id": manifest["source_id"], "run_id": manifest["run_id"],
        "status": manifest["status"], "records_captured": manifest["records_captured"],
        "pagination_complete": manifest["pagination_complete"],
        "source_data_changed_during_capture": manifest["source_data_changed_during_capture"],
    }, indent=2))
    return 0 if manifest["status"] == "complete" else 1


if __name__ == "__main__":
    raise SystemExit(main())
