"""District registry: one adapter interface over all five Florida
water management district collectors.

Each district collector subclasses ``SJRWMDCollector`` (robots before
fetch, identifying UA, per-host rate limiting honoring crawl-delay,
provenance on every record, per-row reject isolation, failures
recorded in monitor_runs and visible) and returns the same record
shape: ``{"permit": {...}, "documents": [...], ...}`` with permit IDs
namespaced by district. This module is the only place that knows how
a watchlist entry maps to a district's native identifiers:

- SJRWMD: ``permit_no`` + explicit ``sequences`` (prmtDocs index,
  metadata-only; /apps downloads robots-disallowed).
- SRWMD: ``permit_no`` as full reference (``ERP-075-255794-1``) or
  official id + explicit ``sequences`` (``/restapi-sr/`` namespace on
  the shared SJRWMD platform; metadata-only).
- NWFWMD: ``permit_no`` = official id + explicit ``sequences``
  (``/restapi-nw/`` namespace; metadata-only, projectDtls enrichment).
- SFWMD: ``permit_no`` = permit number (``49-116453-P``); sequences
  are application numbers returned by the query, not named in
  advance. Public ArcGIS metadata only; document/RAI surface is
  login-walled and not collected.
- SWFWMD: ``permit_no`` = ERP application ID (plain integer) or
  ``application_ids`` list. Collector is built dark / fail-closed:
  robots posture unverified 2026-12-13 (egress blocked, search host
  403), so live runs record a visible failure until verified.

Status labels are evidence-dated (2026-12-13) and must not be
upgraded without a live verification receipt. License for all
district-derived data products: UNDECIDED.
"""
from __future__ import annotations

from .collector import CollectorError, SJRWMDCollector
from .collector_nwfwmd import NWFWMDCollector
from .collector_sfwmd import SFWMDCollector
from .collector_srwmd import SRWMDCollector
from .collector_swfwmd import SWFWMDCollector

#: agency -> (collector class, status, status note)
DISTRICTS = {
    "SJRWMD": (SJRWMDCollector, "integrated-verified",
               "prmtDocs document-metadata index live-verified "
               "2026-12-13; metadata-only (downloads robots-"
               "disallowed)"),
    "SRWMD": (SRWMDCollector, "integrated-verified",
              "/restapi-sr/ prmtDocs index live-verified 2026-12-13 "
              "against two known permits; metadata-only"),
    "NWFWMD": (NWFWMDCollector, "integrated-verified",
               "/restapi-nw/ prmtDocs index + projectDtls "
               "live-verified 2026-12-13; metadata-only"),
    "SFWMD": (SFWMDCollector, "partial",
              "public ArcGIS ERP application/permit metadata "
              "live-verified 2026-12-13; document/RAI surface "
              "login-walled, not collected"),
    "SWFWMD": (SWFWMDCollector, "partial-blocked",
               "collector built dark (fail-closed); robots posture "
               "unverified 2026-12-13 (egress blocked, search host "
               "403); no live verification yet"),
}

#: Districts whose watchlist entries must name sequences explicitly
#: (sequence enumeration is unverified everywhere; never guess).
SEQUENCES_REQUIRED = ("SJRWMD", "NWFWMD")


def supported_agencies() -> tuple[str, ...]:
    return tuple(DISTRICTS)


def district_status(agency: str) -> dict | None:
    entry = DISTRICTS.get((agency or "").strip().upper())
    if entry is None:
        return None
    return {"agency": (agency or "").strip().upper(),
            "status": entry[1], "note": entry[2]}


def make_collector(agency: str, conn=None, fixture_dir=None):
    """Instantiate the district collector, or raise CollectorError."""
    key = (agency or "").strip().upper()
    entry = DISTRICTS.get(key)
    if entry is None:
        raise CollectorError(
            f"unsupported agency {agency!r}: supported districts are "
            f"{', '.join(DISTRICTS)}; nothing was collected")
    cls = entry[0]
    if key == "SJRWMD":
        return cls(conn=conn, fixture_dir=fixture_dir)
    if fixture_dir is not None:
        # Only SJRWMD has a fixture-manifest mode; other collectors
        # refuse fixture dirs themselves, but say so plainly here.
        return cls(conn=conn, fixture_dir=fixture_dir)
    return cls(conn=conn)


def validate_entry(entry: dict) -> str | None:
    """Return an error string if a watchlist entry cannot be
    collected as named, else None. Checked before any network use."""
    agency = (entry.get("agency") or "").strip().upper()
    if agency not in DISTRICTS:
        return (f"unsupported agency {entry.get('agency')!r}: "
                f"supported districts are {', '.join(DISTRICTS)}; "
                "nothing was collected for this entry")
    if agency == "SWFWMD":
        ids = entry.get("application_ids") or (
            [entry["permit_no"]] if entry.get("permit_no") else [])
        if not ids:
            return ("watchlist entry missing permit_no/application_ids; "
                    "SWFWMD collection requires explicit ERP "
                    "application IDs and refuses to enumerate")
        return None
    if not entry.get("permit_no"):
        return ("watchlist entry missing permit_no; live collection "
                "requires an explicitly named permit and refuses "
                "to guess")
    if agency in SEQUENCES_REQUIRED and not entry.get("sequences"):
        return ("watchlist entry missing permit_no and/or sequences; "
                f"live {agency} collection requires explicit "
                "sequences and refuses to guess")
    if agency == "SRWMD" and not entry.get("sequences"):
        # A full reference (ERP-075-255794-1) embeds its sequence;
        # a bare official id does not.
        ref = str(entry["permit_no"])
        if ref.count("-") < 3:
            return ("watchlist entry missing sequences; SRWMD "
                    "collection requires explicit sequences or a "
                    "full reference (e.g. ERP-075-255794-1) and "
                    "refuses to guess")
    return None


def fetch_entry(entry: dict, conn=None, collector_factory=None,
                fixture_dir=None) -> list[dict]:
    """Collect one watchlist entry via its district adapter.

    ``collector_factory`` is the publish test seam: called as
    ``collector_factory(conn=conn)`` and expected to provide
    ``fetch_permit_index(permit_no, sequences=...)``. When injected
    it is used as-is (tests); production routes by agency.
    """
    agency = (entry.get("agency") or "").strip().upper()
    sequences = entry.get("sequences") or None
    if collector_factory is not None:
        collector = collector_factory(conn=conn)
        return collector.fetch_permit_index(
            entry["permit_no"], sequences=sequences)
    collector = make_collector(agency, conn=conn,
                               fixture_dir=fixture_dir)
    if agency == "SWFWMD":
        ids = entry.get("application_ids") or [entry["permit_no"]]
        return collector.fetch_permit_index(ids)
    if agency == "SFWMD":
        return collector.fetch_permit(permit_no=str(entry["permit_no"]))
    return collector.fetch_permit_index(
        str(entry["permit_no"]), sequences=sequences)
