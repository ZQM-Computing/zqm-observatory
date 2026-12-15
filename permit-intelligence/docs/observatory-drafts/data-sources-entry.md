# Data sources — environmental resource permits

<!-- DRAFT for the ZQM Observatory docs (data-sources) — NOT PUBLISHED.
     Approval-ready draft, 2026-12-13. Pending Alex's approval; do not
     publish, post, or copy into a public repo without it. -->

## Regulatory records — environmental resource permits (Florida)

Shared craft, stated plainly: we read the same public permit record
any practitioner can read, and we structure it so its provenance,
gaps, and changes can be checked. Nothing here is collected from
private, credentialed, or paywalled sources.

- **What:** Environmental Resource Permit (ERP) records — applications,
  agency Requests for Additional Information (RAI) and applicant
  responses, technical staff reports, permit issuance and modification
  records, fee receipts, and related correspondence. These are public
  records under Florida Chapter 119.
- **Sources:** Florida water management district e-permitting portals
  and Florida DEP public records. All five district pipelines are
  built; per-district verification status as of 2026-12-13 is below —
  a district named here is not necessarily a live collection.
- **First pipeline — SJRWMD, verified 2026-12-13.** The St. Johns River
  Water Management District e-Permitting document index
  (`permitting.sjrwmd.com/restapi/…/prmtDocs`, a per-sequence metadata
  index) was live-verified on 2026-12-13 for permit 15570, sequences
  92 / 97 / 104: 80 / 23 / 97 document rows, matching the December 2026
  public portal corpus index exactly. The district's robots.txt allows
  `/restapi/` and disallows `/apps` (also `/nwapps`, `/srapps`); the
  document files themselves live under `/apps`, so **document files
  are never fetched** — live collection is metadata-index only:
  document type, title/comments, dates, size, and district document
  ID. Sequences are named explicitly from public records; the
  project-search endpoint that could enumerate sequences dropped
  connections on polite attempts and is not used.
- **All five districts (2026-12-13):** SJRWMD, SRWMD
  (`/restapi-sr/`), and NWFWMD (`/restapi-nw/`) are
  integrated-verified against known permits — the latter two run on
  the same hosted platform with district API namespaces, same
  robots posture (index allowed, downloads disallowed, metadata
  only). SFWMD is partial: ERP application/permit metadata from the
  district's public ArcGIS service (synced nightly from Regulation
  Permitting) is live-verified, while the permit-file document
  surface sits behind a login and is not collected. SWFWMD is
  partial-blocked: the collector is built fail-closed, but robots
  posture could not be verified (network egress blocked; search
  host returned 403) and no live collection has occurred. Blocked
  surfaces are documented and never circumvented; absence of
  documents for a district means "not collected", never "no
  activity".
- **Collection posture:** Passive and polite. robots.txt is checked
  before every fetch and disallowed paths are not fetched; the
  collector identifies itself by user-agent, paces requests per host
  (at least 2 seconds apart, longer when a crawl-delay asks), and
  backs off rather than retry-storming. A blocked or failed source is
  recorded as a collection failure with its error — never interpreted
  as "no activity."
- **Provenance:** Every record carries its source, retrieval date, and
  a SHA-256 fingerprint (of document text where text is lawfully in
  hand; of the index metadata for live-collected rows). Revised
  documents surface as change events, never silent overwrites.
- **Demo seed, labeled demo:** The worked example is SJRWMD permit
  15570 (the Surge / Graham Woods matter, Alachua County), sequences
  92 / 97 / 104, built from bounded public-record excerpts and labeled
  demo wherever it appears. In that seed, the 20 extracted RAI items
  for sequence 92 stand as `unresolved_gap`, and the fee receipt
  reconciles as `fee_only` against all 20 — a receipt is evidence of
  payment, not an answer. Absence claims are phrased against the
  corpus actually read: e.g. no technical staff report for these
  sequences in the December 2026 public portal corpus — not "none
  exists."
- **Products:** Permit/RAI map layers, STAC-catalog metadata, and a
  dated digest reporting aggregates, public permit records, and
  collection health — including failures.
- **License: UNDECIDED (pending owner decision).** A CC BY 4.0
  DATA-LICENSE was planned to land with the first Observatory data
  product. Whether this dataset is that product, and where the open
  dataset ends and any commercial layer (dashboard, monitoring
  workflow, support) begins, is an explicit decision still to be
  made. Until then, no license is granted by this draft and nothing
  here should be reused as if one were.
