"""Polite SRWMD collector (Suwannee River Water Management District).

Evidence (docs/SRWMD_INTEGRATION.md, verified live 2026-12-13 ET /
2026-12-14 UTC): SRWMD e-permitting is hosted on the SJRWMD
permitting platform. The district ERP page
(https://www.mysuwanneeriver.com/91/Environmental-Resource-Permit)
links ePermit to https://permitting.sjrwmd.com/srep/#/ep, and that
app's public runtime config (``/srep/assets/config.json``) names
``API_URL = https://permitting.sjrwmd.com/restapi-sr/``. The
document-metadata index is therefore the SRWMD twin of the SJRWMD
endpoint:

  GET https://permitting.sjrwmd.com/restapi-sr/api/custom/search/
      prmtDocs/0/{offclId}/{seqNo}/0/0

returning the same JSON row shape as SJRWMD prmtDocs, except
``fullAppNo`` carries the district application number in
``{type}-{county3}-{offclId}-{seqNo}`` form (e.g.
``ERP-007-247081-1``, ``2-007-220177-3`` for a water-use permit).

Collision hazard (verified 2026-12-13): the SJRWMD namespace
(``/restapi/``) contains *different* applications under the same
numeric ids -- ``/restapi/.../prmtDocs/0/247081/1/0/0`` returns an
unrelated 2026 well-construction file, not SRWMD's
ERP-007-247081-1. This collector therefore (a) only ever queries
``/restapi-sr/`` and (b) rejects any row whose ``fullAppNo`` is not
in SRWMD ``{type}-{county3}-{offclId}-{seqNo}`` form for the
requested application, so a cross-district mix-up can never be
silently ingested as SRWMD data.

Politeness is inherited from SJRWMDCollector unchanged: robots.txt
checked before every fetch (permitting.sjrwmd.com disallows
/apps, /nwapps, /srapps -- SRWMD document downloads live under
/srapps and are therefore metadata-only here, never fetched),
identifying user-agent, per-host rate limiting honoring
crawl-delay, provenance on every record, per-row reject isolation,
failures recorded in monitor_runs and raised, never disguised as
"no activity". The district website host
(www.mysuwanneeriver.com) is not fetched by this collector; its
robots.txt sets Crawl-delay: 10, which any future notice-page
collector for that host must honor.
"""
from __future__ import annotations

import json
import re
import urllib.parse

from .collector import (CollectorError, SJRWMDCollector,
                        parse_prmtdocs_index)
from .db import now_iso

SRWMD_PRMTDOCS_PATH = ("/restapi-sr/api/custom/search/prmtDocs"
                       "/0/{permit_no}/{seq}/0/0")

# SRWMD fullAppNo: {type}-{county3}-{offclId}-{seqNo},
# e.g. ERP-007-247081-1 (ERP, Bradford Co.), 2-007-220177-3 (WUP).
_FULL_APP_NO_RE = re.compile(
    r"^(?P<type>[A-Za-z0-9]+)-(?P<county>\d{3})-"
    r"(?P<offcl>\d+)-(?P<seq>\d+)$")


def parse_permit_ref(ref: str) -> tuple[str | None, str, str | None]:
    """Parse an SRWMD permit reference.

    Accepts ``ERP-007-247081-1`` (full application number),
    ``ERP-007-247081`` (prefix + official id, sequence supplied
    separately), ``247081-1`` (official id + sequence), or a bare
    official id ``247081``. Returns ``(prefix, offcl_id, seq)``
    where prefix is the ``{type}-{county3}`` part or None, and seq
    is None when not present in the reference. Raises CollectorError
    on anything else -- refusing to guess at identity.
    """
    text = str(ref).strip()
    match = _FULL_APP_NO_RE.match(text)
    if match:
        return (f"{match['type']}-{match['county']}",
                match["offcl"], match["seq"])
    match = re.match(r"^([A-Za-z0-9]+-\d{3})-(\d+)$", text)
    if match:
        return match.group(1), match.group(2), None
    match = re.match(r"^(\d+)-(\d+)$", text)
    if match:
        return None, match.group(1), match.group(2)
    if re.match(r"^\d+$", text):
        return None, text, None
    raise CollectorError(
        f"unrecognized SRWMD permit reference {ref!r}: expected "
        "ERP-007-247081-1, ERP-007-247081, 247081-1, or 247081")


def parse_srwmd_prmtdocs_index(rows, offcl_id: str, sequence,
                               source_url: str, retrieved_at: str,
                               expected_prefix: str | None = None) -> dict:
    """Parse one SRWMD prmtDocs response into the collector shape.

    Same record shape as ``parse_prmtdocs_index``. Identity is taken
    from the rows' ``fullAppNo`` (verified against the requested
    official id/sequence and, when given, the expected
    ``{type}-{county3}`` prefix): the internal permit id is
    ``SRWMD-{fullAppNo}`` (e.g. ``SRWMD-ERP-007-247081-1``),
    ``permit_no`` is ``{type}-{county3}-{offclId}`` and ``sequence``
    the trailing sequence number. Rows whose fullAppNo is missing,
    malformed, or for a different application -- including SJRWMD
    rows (``247081-1`` form) returned by the wrong namespace -- are
    recorded in ``rejects``, never ingested; good rows still parse.
    Title/applicant/status are not stated by the index (appNm is
    null in verified responses) and are omitted, not invented.
    """
    if not isinstance(rows, list):
        raise CollectorError(
            f"SRWMD prmtDocs response for {offcl_id}-{sequence} is "
            f"not a JSON list (got {type(rows).__name__}); refusing "
            "to guess at the shape")
    offcl_id = str(offcl_id)
    sequence = str(sequence)
    good_rows: list[tuple[int, dict]] = []
    rejects = []
    full_app_no = None
    for index, row in enumerate(rows):
        reason = None
        if not isinstance(row, dict):
            reason = (f"row is not a JSON object (got "
                      f"{type(row).__name__})")
        else:
            raw_full = row.get("fullAppNo")
            match = (_FULL_APP_NO_RE.match(raw_full.strip())
                     if isinstance(raw_full, str) else None)
            if match is None:
                reason = (f"fullAppNo {raw_full!r:.80} is not in "
                          "SRWMD {type}-{county3}-{offclId}-{seqNo} "
                          "form (wrong namespace or malformed row; "
                          "not ingested)")
            elif match["offcl"] != offcl_id or match["seq"] != sequence:
                reason = (f"fullAppNo {raw_full!r} is for application "
                          f"{match['offcl']}-{match['seq']}, not the "
                          f"requested {offcl_id}-{sequence}")
            elif expected_prefix and (
                    f"{match['type']}-{match['county']}"
                    != expected_prefix):
                reason = (f"fullAppNo {raw_full!r} prefix does not "
                          f"match expected {expected_prefix!r}")
            elif full_app_no is not None and raw_full.strip() != full_app_no:
                reason = (f"fullAppNo {raw_full!r} disagrees with "
                          f"{full_app_no!r} from earlier rows")
            else:
                full_app_no = raw_full.strip()
        if reason is not None:
            rejects.append({
                "row_index": index,
                "reason": f"ValueError: {reason}",
                "row_repr": repr(row)[:200],
            })
        else:
            good_rows.append((index, row))
    if rows and not good_rows:
        raise CollectorError(
            f"SRWMD prmtDocs index for {offcl_id}-{sequence}: all "
            f"{len(rows)} row(s) rejected, no usable documents "
            f"(first reject: row {rejects[0]['row_index']}: "
            f"{rejects[0]['reason']}; row={rejects[0]['row_repr']})")
    record = parse_prmtdocs_index(
        [row for _, row in good_rows], offcl_id, sequence,
        source_url, retrieved_at)
    # Delegate rejects carry positions within good_rows; remap them
    # to original row indices so rejects account for the raw input.
    for reject in record["rejects"]:
        reject["row_index"] = good_rows[reject["row_index"]][0]
    record["rejects"] = sorted(
        rejects + record["rejects"], key=lambda r: r["row_index"])
    if full_app_no is not None:
        permit_no = full_app_no.rsplit("-", 1)[0]
        record["permit"] = {
            "id": f"SRWMD-{full_app_no}",
            "agency": "SRWMD",
            "permit_no": permit_no,
            "sequence": sequence,
            "source_url": source_url,
            "is_demo": 0,
        }
    return record


class SRWMDCollector(SJRWMDCollector):
    """Collector for Suwannee River Water Management District permits.

    Inherits the SJRWMD politeness machinery (robots, rate limit,
    identifying UA, monitor_runs recording, fixture mode); only the
    endpoint namespace (``/restapi-sr/``) and identity parsing
    differ. ``fetch_permit_index`` accepts any reference form
    understood by :func:`parse_permit_ref`; explicit ``sequences``
    override/extend a sequence embedded in the reference. Sequence
    enumeration is not verified (the project-search POST is not
    used, same posture as SJRWMD), so sequences must be named.
    """

    source_name = "srwmd"

    def fetch_permit_index(self, permit_no: str,
                           sequences=None) -> list[dict]:
        if self.fixture_dir is not None:
            return super().fetch_permit_index(permit_no, sequences)
        prefix, offcl_id, ref_seq = parse_permit_ref(str(permit_no))
        if not sequences and ref_seq is not None:
            sequences = [ref_seq]
        started_at = now_iso()
        try:
            records = self._fetch_live_srwmd(
                offcl_id, sequences, expected_prefix=prefix)
        except CollectorError as exc:
            self._record(started_at, "failed", error=str(exc))
            raise
        except Exception as exc:  # unexpected: still visible
            err = CollectorError(f"collector failure: {exc}")
            self._record(started_at, "failed", error=str(err))
            raise err from exc
        docs_seen = sum(len(r.get("documents", [])) for r in records)
        reject_notes = [
            f"{r.get('permit', {}).get('id', '?')} row "
            f"{rej['row_index']}: {rej['reason']}"
            for r in records for rej in r.get("rejects", [])]
        if reject_notes:
            self._record(
                started_at, "partial", docs_seen=docs_seen,
                error=(f"{len(reject_notes)} SRWMD prmtDocs row(s) "
                       f"rejected during parse (good rows ingested): "
                       + "; ".join(reject_notes))[:1000])
        else:
            self._record(started_at, "ok", docs_seen=docs_seen)
        return records

    def _fetch_live_srwmd(self, offcl_id: str, sequences,
                          expected_prefix: str | None = None
                          ) -> list[dict]:
        if not sequences:
            raise CollectorError(
                "live SRWMD collection requires explicit sequences "
                "(e.g. fetch_permit_index('ERP-007-247081', "
                "sequences=[1]) or a full reference "
                "'ERP-007-247081-1'): the verified prmtDocs endpoint "
                "is per-sequence and no polite sequence-enumeration "
                "path is verified yet. Refusing to guess.")
        records = []
        for seq in sequences:
            url = self.base_url + SRWMD_PRMTDOCS_PATH.format(
                permit_no=urllib.parse.quote(str(offcl_id), safe=""),
                seq=urllib.parse.quote(str(seq), safe=""))
            body = self.fetch_url(url)  # robots + rate limit inside
            try:
                rows = json.loads(body.decode("utf-8", errors="strict"))
            except (ValueError, UnicodeDecodeError) as exc:
                raise CollectorError(
                    f"SRWMD prmtDocs response for {offcl_id}-{seq} "
                    f"is not valid JSON: {exc}") from exc
            if isinstance(rows, list) and not rows:
                raise CollectorError(
                    f"SRWMD prmtDocs returned no documents for "
                    f"{offcl_id}-{seq} (empty index is reported as a "
                    "failure, never as 'no activity' -- check the "
                    "permit/sequence numbers and district)")
            records.append(parse_srwmd_prmtdocs_index(
                rows, str(offcl_id), seq, url, now_iso(),
                expected_prefix=expected_prefix))
        return records
