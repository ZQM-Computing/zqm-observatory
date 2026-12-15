"""Polite SJRWMD collector (WS1), following the CIO charter patterns.

Collection rules (~/workspace/zqm-chief-of-information/CHARTER.md):
- robots.txt is checked before every live fetch; a disallowed path is
  reported as blocked, never circumvented. No login walls, paywalls,
  or CAPTCHAs are bypassed.
- The collector identifies itself with a descriptive user-agent.
- Per-host rate limiting: at least `min_interval` seconds between
  requests to the same host (robots crawl-delay honored when larger).
- Provenance on every record: source + retrieved_at.
- Failures are recorded in monitor_runs (status='failed', error text)
  and raised as CollectorError -- never silently reported as
  "no activity".

Offline mode: pass fixture_dir to read the demo fixture manifest
instead of the network (used by tests and the demo seed).

Live verification status: VERIFIED 2026-12-13 (late evening ET).
Endpoint evidence came from the Surge corpus record
(~/workspace/documents/surge-deep/node3-corpus.md, Dec 11-12 corpus
pull): the district e-Permitting document index is
  GET https://permitting.sjrwmd.com/restapi/api/custom/search/
      prmtDocs/0/{offclId}/{seqNo}/0/0
returning a JSON list of document rows (regDocId, docType, docName,
docDt/uploadDt epoch-ms, docSize, webCmmnts, docUrl, ...).
permitting.sjrwmd.com/robots.txt (fetched 2026-12-13) disallows
/apps, /nwapps, /srapps -- so document *downloads* (the /apps/idcplg
docUrl path) are robots-disallowed and are NOT fetched; /restapi/
is not disallowed, so the metadata index is collected politely.
Live runs for permit 15570 seq 92/97/104 returned 80/23/97 rows,
exactly matching the Dec 2026 corpus index, including RAI letter
regDocId 8629801 (2025-09-17) and fee receipt regDocId 8817752,
with no Technical Staff Report row for any of the three sequences.
The project-search POST (api/custom/search/regProjSrch) dropped the
connection on two polite attempts 2026-12-13 and is NOT used;
sequences must therefore be named explicitly until a polite
enumeration path is verified. The district host also drops
connections intermittently, so transient disconnects get a bounded
retry (never on HTTP errors -- a 403/429 is a stop, recorded).
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path

from .db import now_iso, record_monitor_run

USER_AGENT = ("ZQM-Permit-Intelligence/0.1 "
              "(public permit monitoring; contact: zqmcomputing@gmail.com)")
DEFAULT_BASE_URL = "https://permitting.sjrwmd.com"
PRMTDOCS_PATH = "/restapi/api/custom/search/prmtDocs/0/{permit_no}/{seq}/0/0"


def _epoch_ms_to_date(value) -> str | None:
    """Epoch milliseconds -> ISO date (UTC), or None if unusable."""
    try:
        ms = int(value)
    except (TypeError, ValueError):
        return None
    if ms <= 0:
        return None
    return datetime.fromtimestamp(ms / 1000, timezone.utc).date().isoformat()


def _clean_str(value) -> str:
    """String value stripped, or "" for any non-string (never raises).

    Index fields are untrusted JSON: a numeric/list/dict webCmmnts must
    be ignored (falling back to the next label field), not crash the
    batch with AttributeError on ``.strip()``.
    """
    return value.strip() if isinstance(value, str) else ""


def _opt_str(value) -> str | None:
    """Optional string field: keep strings, coerce scalars, else None."""
    if value is None or isinstance(value, str):
        return value
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return str(value)
    return None


def parse_prmtdocs_index(rows, permit_no: str, sequence,
                         source_url: str, retrieved_at: str) -> dict:
    """Parse one prmtDocs JSON response into the collector record shape.

    Same shape as fixture records: {"permit": {...}, "documents": [...],
    "rejects": [...], "source": ..., "retrieved_at": ..., "is_demo": 0}.
    Per-row error isolation (audit fix): one malformed row (missing /
    blank / non-scalar regDocId, non-dict row, unexpected field shapes)
    is recorded in ``rejects`` as {"row_index", "reason", "row_repr"}
    and the good rows still parse -- never silently dropped, so
    ``len(documents) + len(rejects) == len(rows)`` always.  Non-string
    comment/label fields are ignored safely with fallback.  Only when
    *every* row is rejected does this raise CollectorError (an index
    with no usable documents is a visible failure, not "no activity").
    The index states
    document metadata only -- it does not state project title, applicant,
    or permit status (appNm is null in verified responses), so those
    permit fields are omitted rather than invented, and no party
    attribution is asserted from index rows. Document text is not
    fetched: the download path is robots-disallowed (see module
    docstring), so each document carries a SHA-256 fingerprint of its
    canonical index metadata; a metadata change therefore surfaces as
    a revised_document change event on re-monitoring.
    """
    if not isinstance(rows, list):
        raise CollectorError(
            f"prmtDocs response for {permit_no}-{sequence} is not a "
            f"JSON list (got {type(rows).__name__}); refusing to guess "
            "at the shape")
    documents = []
    rejects = []
    for index, row in enumerate(rows):
        try:
            if not isinstance(row, dict):
                raise ValueError(
                    f"row is not a JSON object (got "
                    f"{type(row).__name__})")
            raw_id = row.get("regDocId")
            if isinstance(raw_id, bool) or not isinstance(
                    raw_id, (str, int)) or not str(raw_id).strip():
                raise ValueError(
                    f"row without a usable regDocId (got {raw_id!r:.80})")
            reg_doc_id = str(raw_id).strip()
            comment = (_clean_str(row.get("webCmmnts"))
                       or _clean_str(row.get("letterCmmnts"))
                       or _clean_str(row.get("docDsc")))
            label = (comment or _clean_str(row.get("docName"))
                     or _clean_str(row.get("docType")) or "document")
            canonical = json.dumps(
                {k: row.get(k) for k in (
                    "regDocId", "docType", "docName", "docDt", "uploadDt",
                    "docSize", "webCmmnts", "letterCmmnts", "docDsc")},
                sort_keys=True, default=str)
            documents.append({
                "title": f"[{reg_doc_id}] {label}",
                "doc_type": _opt_str(row.get("docType")),
                "source_url": _opt_str(row.get("docUrl")),
                "source_document_id": reg_doc_id,
                "published_at": _epoch_ms_to_date(row.get("docDt")),
                "retrieved_at": retrieved_at,
                "sha256": hashlib.sha256(canonical.encode()).hexdigest(),
                "is_demo": 0,
            })
        except Exception as exc:  # per-row isolation: accounted, visible
            rejects.append({
                "row_index": index,
                "reason": f"{type(exc).__name__}: {exc}",
                "row_repr": repr(row)[:200],
            })
    if rows and not documents:
        raise CollectorError(
            f"prmtDocs index for {permit_no}-{sequence}: all "
            f"{len(rows)} row(s) rejected, no usable documents "
            f"(first reject: row {rejects[0]['row_index']}: "
            f"{rejects[0]['reason']}; row={rejects[0]['row_repr']})")
    return {
        "permit": {
            "id": f"SJRWMD-{permit_no}-{sequence}",
            "agency": "SJRWMD",
            "permit_no": str(permit_no),
            "sequence": str(sequence),
            "source_url": source_url,
            "is_demo": 0,
        },
        "documents": documents,
        "rejects": rejects,
        "source": source_url,
        "retrieved_at": retrieved_at,
        "is_demo": 0,
    }


class CollectorError(Exception):
    """A collection failure that must be visible, not silent."""


class SJRWMDCollector:
    """Collector for St. Johns River Water Management District permits."""

    source_name = "sjrwmd"

    def __init__(self, conn: sqlite3.Connection | None = None,
                 fixture_dir: str | Path | None = None,
                 base_url: str = DEFAULT_BASE_URL,
                 user_agent: str = USER_AGENT,
                 min_interval: float = 2.0,
                 timeout: float = 15.0,
                 opener=None):
        self.conn = conn
        self.fixture_dir = Path(fixture_dir) if fixture_dir else None
        self.base_url = base_url.rstrip("/")
        self.user_agent = user_agent
        self.min_interval = min_interval
        self.timeout = timeout
        # opener(url, headers, timeout) -> bytes; injectable for tests.
        self._opener = opener or self._default_opener
        self._last_fetch: dict[str, float] = {}
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}

    # -- low-level polite fetch -------------------------------------
    def _default_opener(self, url: str, headers: dict,
                        timeout: float) -> bytes:
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return resp.read()

    def _rate_limit(self, host: str, extra_delay: float = 0.0) -> None:
        delay = max(self.min_interval, extra_delay)
        last = self._last_fetch.get(host)
        if last is not None:
            wait = delay - (time.monotonic() - last)
            if wait > 0:
                time.sleep(wait)
        self._last_fetch[host] = time.monotonic()

    def _robots_for(self, scheme: str, host: str):
        key = f"{scheme}://{host}"
        if key in self._robots:
            return self._robots[key]
        robots_url = f"{key}/robots.txt"
        parser = urllib.robotparser.RobotFileParser()
        body = None
        last_exc = None
        for attempt in range(3):  # transient drops observed 2026-12-13
            self._rate_limit(host)
            try:
                body = self._opener(
                    robots_url, {"User-Agent": self.user_agent},
                    self.timeout)
                break
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403):
                    parser.parse(["User-agent: *", "Disallow: /"])
                    self._robots[key] = parser
                    return parser
                if exc.code == 404:
                    parser.parse([])  # no robots.txt: nothing disallowed
                    self._robots[key] = parser
                    return parser
                raise CollectorError(
                    f"robots.txt fetch failed for {host}: "
                    f"HTTP {exc.code}") from exc
            except (urllib.error.URLError, ConnectionError,
                    TimeoutError) as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(3 * (attempt + 1))
            except Exception as exc:
                raise CollectorError(
                    f"robots.txt fetch failed for {host}: {exc}") from exc
        if body is None:
            # Cannot verify politeness rules -> do not fetch blindly.
            raise CollectorError(
                f"robots.txt fetch failed for {host} after 3 "
                f"attempts: {last_exc}") from last_exc
        parser.parse(body.decode("utf-8", errors="ignore").splitlines())
        self._robots[key] = parser
        return parser

    def fetch_url(self, url: str) -> bytes:
        """Fetch one URL politely: robots check, rate limit, UA header.

        Transient connection drops (observed on the district host
        2026-12-13) get up to two bounded retries with backoff. HTTP
        errors are never retried: a 403/429 is a stop, recorded as a
        visible failure, not worked around.
        """
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise CollectorError(f"refusing non-http(s) URL: {url!r}")
        parser = self._robots_for(parsed.scheme, parsed.netloc)
        if not parser.can_fetch(self.user_agent, url):
            raise CollectorError(
                f"blocked by robots.txt (reported, not circumvented): {url}")
        crawl_delay = parser.crawl_delay(self.user_agent) or 0
        last_exc: Exception | None = None
        for attempt in range(3):
            self._rate_limit(parsed.netloc,
                             extra_delay=float(crawl_delay))
            try:
                return self._opener(
                    url, {"User-Agent": self.user_agent,
                          "Accept": "application/json"}, self.timeout)
            except urllib.error.HTTPError as exc:
                raise CollectorError(
                    f"fetch failed for {url}: HTTP {exc.code} "
                    "(not retried; recorded, not circumvented)") from exc
            except (urllib.error.URLError, ConnectionError,
                    TimeoutError) as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(3 * (attempt + 1))
            except Exception as exc:
                raise CollectorError(
                    f"fetch failed for {url}: {exc}") from exc
        raise CollectorError(
            f"fetch failed for {url} after 3 attempts: {last_exc}")

    # -- permit index ------------------------------------------------
    def fetch_permit_index(self, permit_no: str,
                           sequences=None) -> list[dict]:
        """Return permit records for a permit number, or raise.

        Each record: {"permit": {...}, "documents": [{...}],
        "source": ..., "retrieved_at": ..., "is_demo": 0|1}.
        Every run (ok or failed) is recorded in monitor_runs when a
        connection was supplied. A failure raises CollectorError --
        it is never disguised as an empty/no-activity result.

        Live mode requires explicit `sequences` (e.g. [92, 97, 104]):
        the verified prmtDocs endpoint is per-sequence, and the
        project-search endpoint that could enumerate sequences
        dropped connections on polite attempts 2026-12-13, so it is
        not used. Fixture mode ignores `sequences`.
        """
        started_at = now_iso()
        try:
            if self.fixture_dir is not None:
                records = self._fetch_from_fixtures(str(permit_no))
            else:
                records = self._fetch_live(str(permit_no), sequences)
        except CollectorError as exc:
            self._record(started_at, "failed", error=str(exc))
            raise
        except Exception as exc:  # unexpected: still visible
            err = CollectorError(f"collector failure: {exc}")
            self._record(started_at, "failed", error=str(err))
            raise err from exc
        docs_seen = sum(len(r.get("documents", [])) for r in records)
        # Rejected rows are accounted in each record's "rejects" list
        # and surfaced here as a partial run with the reasons -- a run
        # that dropped rows must never read as a clean "ok".
        reject_notes = [
            f"{r.get('permit', {}).get('id', '?')} row "
            f"{rej['row_index']}: {rej['reason']}"
            for r in records for rej in r.get("rejects", [])]
        if reject_notes:
            self._record(
                started_at, "partial", docs_seen=docs_seen,
                error=(f"{len(reject_notes)} prmtDocs row(s) rejected "
                       f"during parse (good rows ingested): "
                       + "; ".join(reject_notes))[:1000])
        else:
            self._record(started_at, "ok", docs_seen=docs_seen)
        return records

    def _record(self, started_at: str, status: str, error: str | None = None,
                docs_seen: int = 0) -> None:
        if self.conn is None:
            return
        source = self.source_name + (
            ":fixtures" if self.fixture_dir is not None else ":live")
        record_monitor_run(
            self.conn, source=source, started_at=started_at,
            finished_at=now_iso(), status=status, error=error,
            docs_seen=docs_seen)

    def _fetch_from_fixtures(self, permit_no: str) -> list[dict]:
        manifest_path = self.fixture_dir / "manifest.json"
        if not manifest_path.is_file():
            raise CollectorError(
                f"fixture manifest not found: {manifest_path}")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        retrieved_at = now_iso()
        records = []
        for permit in manifest.get("permits", []):
            if str(permit.get("permit_no")) != permit_no:
                continue
            documents = []
            for doc in permit.get("documents", []):
                entry = dict(doc)
                if doc.get("file"):
                    path = self.fixture_dir / doc["file"]
                    if not path.is_file():
                        raise CollectorError(
                            f"fixture file missing: {path}")
                    entry["text"] = path.read_text(
                        encoding="utf-8", errors="ignore")
                    entry["local_path"] = str(path)
                entry.setdefault("retrieved_at", retrieved_at)
                documents.append(entry)
            permit_fields = {k: v for k, v in permit.items()
                             if k != "documents"}
            records.append({
                "permit": permit_fields,
                "documents": documents,
                "source": f"fixtures:{self.fixture_dir}",
                "retrieved_at": retrieved_at,
                "is_demo": 1 if manifest.get("demo", True) else 0,
            })
        if not records:
            raise CollectorError(
                f"no fixture records for permit_no={permit_no!r} "
                f"in {self.fixture_dir}")
        return records

    def _fetch_live(self, permit_no: str, sequences) -> list[dict]:
        if not sequences:
            raise CollectorError(
                "live SJRWMD collection requires explicit sequences "
                "(e.g. sequences=[92, 97, 104]): the verified "
                "prmtDocs endpoint is per-sequence and no polite "
                "sequence-enumeration path is verified yet "
                "(regProjSrch dropped connections 2026-12-13). "
                "Refusing to guess.")
        records = []
        for seq in sequences:
            url = self.base_url + PRMTDOCS_PATH.format(
                permit_no=urllib.parse.quote(str(permit_no), safe=""),
                seq=urllib.parse.quote(str(seq), safe=""))
            body = self.fetch_url(url)  # robots + rate limit inside
            try:
                rows = json.loads(body.decode("utf-8", errors="strict"))
            except (ValueError, UnicodeDecodeError) as exc:
                raise CollectorError(
                    f"prmtDocs response for {permit_no}-{seq} is not "
                    f"valid JSON: {exc}") from exc
            if isinstance(rows, list) and not rows:
                raise CollectorError(
                    f"prmtDocs returned no documents for "
                    f"{permit_no}-{seq} (empty index is reported as a "
                    "failure, never as 'no activity' -- check the "
                    "permit/sequence numbers)")
            records.append(parse_prmtdocs_index(
                rows, str(permit_no), seq, url, now_iso()))
        return records

    @staticmethod
    def _scheme_host(url: str) -> tuple[str, str]:
        parsed = urllib.parse.urlparse(url)
        return parsed.scheme, parsed.netloc
