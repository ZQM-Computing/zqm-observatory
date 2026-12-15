"""Polite NWFWMD collector, following the SJRWMDCollector patterns.

Northwest Florida Water Management District (NWFWMD) runs its public
ePermit portal on the same host as SJRWMD:
  https://permitting.sjrwmd.com/nwep/          (public Angular app)
  API base (from the app's public assets/config.json, DIST=nwfwmd):
  https://permitting.sjrwmd.com/restapi-nw/
Verified live 2026-12-13 (evening ET; see docs/NWFWMD_INTEGRATION.md):
  GET restapi-nw/api/custom/search/prmtDocs/0/{offclId}/{seq}/0/0
      -> JSON document-metadata rows, same shape as SJRWMD prmtDocs
         (regDocId, docType, docName, docDt/uploadDt epoch-ms,
         docSize, webCmmnts, letterCmmnts, docUrl, fullAppNo, curId)
  GET restapi-nw/api/custom/search/projectDtls/{curId}
      -> project title (projNm), applicant (applicantNm), status
         (prmtStts), fullAppNo, recvDt -- public, no login
  GET restapi-nw/api/custom/search/NWRcptNoticesList/
      -> recent receipt notices (projNm, applNm, cntyNm, recvDt,
         ruleTpAlias, fullAppNo, curId); 216 rows on 2026-12-13
         covering receipts 2026-11-30..2026-12-11

Identity: NWFWMD fullAppNo looks like "IND-113-333789-1"
(type-countycode-offclId-sequence); water-use example
"2E-005-294884-6". The collector keys permits as
NWFWMD-{offclId}-{sequence} (district-namespaced, parallel to
SJRWMD-{permit_no}-{sequence}) and carries fullAppNo/curId in the
record's "nwfwmd" crosswalk dict. Note curId (the current-sequence
record id, used by projectDtls) is NOT always equal to offclId.

Collection rules are inherited from SJRWMDCollector: robots.txt
checked before every fetch (permitting.sjrwmd.com/robots.txt
disallows /apps, /nwapps, /srapps -- so NWFWMD document *downloads*,
whose docUrl path is /nwapps/idcplg, are robots-disallowed and are
NOT fetched; /restapi-nw/ and /nwep/ are not disallowed, so the
metadata index is collected politely), identifying user-agent,
per-host rate limiting honoring crawl-delay, provenance on every
record, per-row reject isolation, failures recorded in monitor_runs
and raised as CollectorError -- never "no activity". Document text
is not fetched; each document carries a SHA-256 fingerprint of its
canonical index metadata, exactly as the SJRWMD parser does.

Enumeration: there is no verified polite full-search path yet (the
app's projSrch/regProjSrch POSTs were not exercised; SJRWMD's
regProjSrch dropped connections 2026-12-13). Sequences must be
named explicitly, and fetch_receipt_notices() covers discovery of
recently received applications.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse

from .collector import (CollectorError, SJRWMDCollector, USER_AGENT,
                        _clean_str, _epoch_ms_to_date, _opt_str)
from .db import now_iso

DEFAULT_BASE_URL = "https://permitting.sjrwmd.com"
PRMTDOCS_PATH = ("/restapi-nw/api/custom/search/prmtDocs"
                 "/0/{permit_no}/{seq}/0/0")
PROJECTDTLS_PATH = "/restapi-nw/api/custom/search/projectDtls/{cur_id}"
RCPT_NOTICES_PATH = "/restapi-nw/api/custom/search/NWRcptNoticesList/"

# fullAppNo tail: ...-{offclId}-{sequence}, e.g. IND-113-333789-1
_FULL_APP_TAIL = re.compile(r"-(\d+)-(\d+)$")


def parse_nwfwmd_prmtdocs(rows, permit_no: str, sequence,
                          source_url: str, retrieved_at: str) -> dict:
    """Parse one NWFWMD prmtDocs response into the collector shape.

    Same shape as collector.parse_prmtdocs_index: {"permit": {...},
    "documents": [...], "rejects": [...], "source": ...,
    "retrieved_at": ..., "is_demo": 0}, plus a "nwfwmd" crosswalk
    {"full_app_no", "cur_id"} taken from the rows when consistent.
    Per-row error isolation: one malformed row lands in ``rejects``
    and the good rows still parse, so
    ``len(documents) + len(rejects) == len(rows)`` always. Only when
    *every* row is rejected does this raise CollectorError. The
    index states document metadata only (appNm is null in verified
    responses), so title/applicant/status are omitted here rather
    than invented; fetch_permit_index enriches them from the public
    projectDtls endpoint when enabled.
    """
    if not isinstance(rows, list):
        raise CollectorError(
            f"NWFWMD prmtDocs response for {permit_no}-{sequence} is "
            f"not a JSON list (got {type(rows).__name__}); refusing "
            "to guess at the shape")
    documents = []
    rejects = []
    full_app_nos = set()
    cur_ids = set()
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
            if _clean_str(row.get("fullAppNo")):
                full_app_nos.add(_clean_str(row.get("fullAppNo")))
            if isinstance(row.get("curId"), int) and not isinstance(
                    row.get("curId"), bool):
                cur_ids.add(row["curId"])
        except Exception as exc:  # per-row isolation: accounted, visible
            rejects.append({
                "row_index": index,
                "reason": f"{type(exc).__name__}: {exc}",
                "row_repr": repr(row)[:200],
            })
    if rows and not documents:
        raise CollectorError(
            f"NWFWMD prmtDocs index for {permit_no}-{sequence}: all "
            f"{len(rows)} row(s) rejected, no usable documents "
            f"(first reject: row {rejects[0]['row_index']}: "
            f"{rejects[0]['reason']}; row={rejects[0]['row_repr']})")
    return {
        "permit": {
            "id": f"NWFWMD-{permit_no}-{sequence}",
            "agency": "NWFWMD",
            "permit_no": str(permit_no),
            "sequence": str(sequence),
            "source_url": source_url,
            "is_demo": 0,
        },
        "documents": documents,
        "rejects": rejects,
        "nwfwmd": {
            # Crosswalk only when the index is unambiguous; a mixed
            # index must not silently assert one identity.
            "full_app_no": (full_app_nos.pop()
                            if len(full_app_nos) == 1 else None),
            "cur_id": cur_ids.pop() if len(cur_ids) == 1 else None,
        },
        "source": source_url,
        "retrieved_at": retrieved_at,
        "is_demo": 0,
    }


def parse_nwfwmd_projectdtls(payload, permit_no: str, sequence) -> dict:
    """Validate a projectDtls payload; return permit-field enrichment.

    Raises CollectorError if the payload is not an object or its
    offclId/seqNo (when present) do not match the requested permit --
    enrichment must never attach another project's title/status.
    Blank title/applicant/status fields are omitted, not invented.
    """
    if not isinstance(payload, dict):
        raise CollectorError(
            f"NWFWMD projectDtls for {permit_no}-{sequence} is not a "
            f"JSON object (got {type(payload).__name__})")
    for field, expected in (("offclId", str(permit_no)),
                            ("seqNo", str(sequence))):
        actual = payload.get(field)
        if actual is not None and str(actual) != expected:
            raise CollectorError(
                f"NWFWMD projectDtls identity mismatch for "
                f"{permit_no}-{sequence}: {field}={actual!r}")
    enrichment = {}
    for field, key in (("title", "projNm"),
                       ("applicant_name", "applicantNm"),
                       ("status", "prmtStts")):
        value = _clean_str(payload.get(key))
        if value:
            enrichment[field] = value
    return enrichment


def parse_nwfwmd_receipt_notices(rows, source_url: str,
                                 retrieved_at: str) -> dict:
    """Parse NWRcptNoticesList rows into permit-skeleton records.

    Returns {"notices": [...], "rejects": [...], "source": ...,
    "retrieved_at": ..., "is_demo": 0}. Each notice record has the
    collector shape with an empty documents list (a receipt notice
    states title/applicant/county/rule/received date, not documents)
    and a "nwfwmd" crosswalk {full_app_no, cur_id, rule_type,
    received_at}. permit_no/sequence come from the fullAppNo tail
    (-{offclId}-{sequence}); a row whose fullAppNo does not carry
    that tail is rejected per-row, never guessed. Raises
    CollectorError when rows exist but every row is rejected.
    """
    if not isinstance(rows, list):
        raise CollectorError(
            f"NWFWMD receipt-notices response is not a JSON list "
            f"(got {type(rows).__name__}); refusing to guess at "
            "the shape")
    notices = []
    rejects = []
    for index, row in enumerate(rows):
        try:
            if not isinstance(row, dict):
                raise ValueError(
                    f"row is not a JSON object (got "
                    f"{type(row).__name__})")
            full_app_no = _clean_str(row.get("fullAppNo"))
            match = _FULL_APP_TAIL.search(full_app_no)
            if not match:
                raise ValueError(
                    f"fullAppNo without -offclId-sequence tail "
                    f"(got {full_app_no!r:.80})")
            permit_no, sequence = match.group(1), match.group(2)
            permit = {
                "id": f"NWFWMD-{permit_no}-{sequence}",
                "agency": "NWFWMD",
                "permit_no": permit_no,
                "sequence": sequence,
                "source_url": source_url,
                "is_demo": 0,
            }
            for field, key in (("title", "projNm"),
                               ("applicant_name", "applNm"),
                               ("county", "cntyNm")):
                value = _clean_str(row.get(key))
                if value:
                    permit[field] = value
            cur_id = row.get("curId")
            notices.append({
                "permit": permit,
                "documents": [],
                "rejects": [],
                "nwfwmd": {
                    "full_app_no": full_app_no,
                    "cur_id": (cur_id if isinstance(cur_id, int)
                               and not isinstance(cur_id, bool)
                               else None),
                    "rule_type": _clean_str(row.get("ruleTpAlias"))
                                 or None,
                    "received_at": _clean_str(row.get("recvDt"))
                                   or None,
                },
                "source": source_url,
                "retrieved_at": retrieved_at,
                "is_demo": 0,
            })
        except Exception as exc:  # per-row isolation: accounted, visible
            rejects.append({
                "row_index": index,
                "reason": f"{type(exc).__name__}: {exc}",
                "row_repr": repr(row)[:200],
            })
    if rows and not notices:
        raise CollectorError(
            f"NWFWMD receipt notices: all {len(rows)} row(s) "
            f"rejected (first reject: row {rejects[0]['row_index']}: "
            f"{rejects[0]['reason']})")
    return {
        "notices": notices,
        "rejects": rejects,
        "source": source_url,
        "retrieved_at": retrieved_at,
        "is_demo": 0,
    }


class NWFWMDCollector(SJRWMDCollector):
    """Collector for Northwest Florida Water Management District.

    Reuses SJRWMDCollector's polite fetch (robots, rate limiting,
    identifying UA, bounded transient retries, monitor_runs
    recording via fetch_permit_index). Live mode only: there is no
    NWFWMD fixture-manifest mode, and fixture_dir is refused rather
    than silently reading an SJRWMD-shaped manifest.
    """

    source_name = "nwfwmd"

    def __init__(self, conn=None, fixture_dir=None,
                 base_url: str = DEFAULT_BASE_URL,
                 user_agent: str = USER_AGENT,
                 min_interval: float = 2.0,
                 timeout: float = 15.0,
                 opener=None,
                 enrich: bool = True):
        super().__init__(conn=conn, fixture_dir=fixture_dir,
                         base_url=base_url, user_agent=user_agent,
                         min_interval=min_interval, timeout=timeout,
                         opener=opener)
        # enrich: one extra polite GET per sequence to projectDtls
        # for title/applicant/status. Disable for index-only runs.
        self.enrich = enrich

    def fetch_permit_index(self, permit_no: str,
                           sequences=None) -> list[dict]:
        if self.fixture_dir is not None:
            raise CollectorError(
                "NWFWMD collector has no fixture-manifest mode; "
                "refusing to read an SJRWMD-shaped manifest as "
                "NWFWMD data")
        return super().fetch_permit_index(str(permit_no),
                                          sequences=sequences)

    def _fetch_live(self, permit_no: str, sequences) -> list[dict]:
        if not sequences:
            raise CollectorError(
                "live NWFWMD collection requires explicit sequences "
                "(e.g. sequences=[1]): the verified prmtDocs "
                "endpoint is per-sequence and no polite full-search "
                "enumeration path is verified yet (projSrch POST "
                "not exercised). Use fetch_receipt_notices() for "
                "recent-receipt discovery. Refusing to guess.")
        records = []
        for seq in sequences:
            url = self.base_url + PRMTDOCS_PATH.format(
                permit_no=urllib.parse.quote(str(permit_no), safe=""),
                seq=urllib.parse.quote(str(seq), safe=""))
            body = self.fetch_url(url)  # robots + rate limit inside
            rows = self._json_body(body, f"prmtDocs {permit_no}-{seq}")
            if isinstance(rows, list) and not rows:
                raise CollectorError(
                    f"NWFWMD prmtDocs returned no documents for "
                    f"{permit_no}-{seq} (empty index is reported as "
                    "a failure, never as 'no activity' -- check the "
                    "permit/sequence numbers; note the SJRWMD "
                    "/restapi/ namespace also returns [] for NWFWMD "
                    "ids, the NW namespace is /restapi-nw/)")
            record = parse_nwfwmd_prmtdocs(
                rows, str(permit_no), seq, url, now_iso())
            if self.enrich:
                self._enrich(record, permit_no, seq)
            records.append(record)
        return records

    def _enrich(self, record: dict, permit_no: str, seq) -> None:
        cur_id = record.get("nwfwmd", {}).get("cur_id")
        if cur_id is None:
            raise CollectorError(
                f"NWFWMD enrichment for {permit_no}-{seq}: index "
                "rows carry no single curId, so projectDtls cannot "
                "be addressed unambiguously (run with enrich=False "
                "for index-only collection)")
        url = self.base_url + PROJECTDTLS_PATH.format(
            cur_id=urllib.parse.quote(str(cur_id), safe=""))
        body = self.fetch_url(url)  # robots + rate limit inside
        payload = self._json_body(
            body, f"projectDtls {permit_no}-{seq}")
        record["permit"].update(parse_nwfwmd_projectdtls(
            payload, str(permit_no), seq))
        record["nwfwmd"]["projectdtls_url"] = url

    def fetch_receipt_notices(self) -> dict:
        """Fetch recent receipt notices (discovery surface).

        Every run is recorded in monitor_runs when a connection was
        supplied (partial when rows were rejected). A failure raises
        CollectorError -- never disguised as "no new applications".
        """
        started_at = now_iso()
        url = self.base_url + RCPT_NOTICES_PATH
        try:
            body = self.fetch_url(url)  # robots + rate limit inside
            rows = self._json_body(body, "receipt notices")
            if isinstance(rows, list) and not rows:
                raise CollectorError(
                    "NWFWMD receipt-notices list is empty (reported "
                    "as a failure, never as 'no new applications')")
            result = parse_nwfwmd_receipt_notices(
                rows, url, now_iso())
        except CollectorError as exc:
            self._record(started_at, "failed", error=str(exc))
            raise
        except Exception as exc:  # unexpected: still visible
            err = CollectorError(f"collector failure: {exc}")
            self._record(started_at, "failed", error=str(err))
            raise err from exc
        if result["rejects"]:
            notes = [f"row {r['row_index']}: {r['reason']}"
                     for r in result["rejects"]]
            self._record(
                started_at, "partial",
                docs_seen=len(result["notices"]),
                error=(f"{len(notes)} receipt-notice row(s) rejected "
                       f"during parse (good rows kept): "
                       + "; ".join(notes))[:1000])
        else:
            self._record(started_at, "ok",
                         docs_seen=len(result["notices"]))
        return result

    @staticmethod
    def _json_body(body: bytes, what: str):
        try:
            return json.loads(body.decode("utf-8", errors="strict"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise CollectorError(
                f"NWFWMD {what} response is not valid JSON: {exc}"
            ) from exc
