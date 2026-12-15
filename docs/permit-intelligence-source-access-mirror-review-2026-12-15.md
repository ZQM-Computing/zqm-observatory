# Permit Intelligence source-access and mirror review

**Review date:** 2026-12-15  
**Scope:** public-facing Observatory and the Permit Intelligence snapshot on `developing/permit-intelligence`.  
**Decision:** preserve the public-record mirror objective. Do not classify applicant, agent, consultant, or other contact fields as a leak solely because Observatory indexes or republishes them. Verify the upstream record and any applicable exemptions, source terms, and access controls item by item.

## Executive decision

The intended product is a high-fidelity mirror of records that the responsible agency makes publicly accessible, with a separate Observatory intelligence layer. The two layers must remain distinguishable:

1. **Agency record:** exact source values, original document or source link, agency identifier, source URL, source timestamps, retrieval timestamp, and source status.
2. **Observatory-derived intelligence:** extracted entities, RAI classification/reconciliation, cross-permit relationships, spatial overlays, change detection, risk screening, and analyst conclusions. Each derived item must cite its supporting source record and disclose confidence and verification status.

Public accessibility is evidence of access, not by itself a blanket redistribution license. Conversely, an unresolved license field is not proof that a public record is prohibited from being mirrored. Record access, automated retrieval, transformation, public display, and redistribution should be evaluated separately.

## What is established

### SJRWMD

- SJRWMD states that many Consumptive Use Permit and Environmental Resource Permit records are searchable through its ePermit site. Its public participation page says users can search pending applications and compliance reports by permit/application number, project name, permit type, or county, and view details.
- The District's public-records page describes public records broadly and says many CUP/ERP records are searchable online. It also notes that applicants should identify material that may be exempt from disclosure.
- The Permit Intelligence README records a live verification of the SJRWMD document-index endpoint on 2026-12-13 for permit 15570 sequences 92, 97, and 104. It also states that document downloads were not fetched because the district's robots.txt disallows the relevant `/apps` path. Treat this as index-metadata verification, not proof that Observatory can download or republish the underlying files.
- The extracted sequence-92 text fixtures contain contact fields. This review does not reproduce those values. Their publication classification must be tied to the exact original document and its current public availability/exemption status; do not automatically redact them merely because they are personal contact details, and do not assume they are public merely because they appear in a fixture.

### SRWMD

- SRWMD publicly directs users to its e-permitting system to view issued permits and provides a public-records request process. Its public notice pages are time-bounded, while older records remain searchable through e-permitting.
- The committed collector evidence indicates metadata/index capture for selected records. It does not establish blanket rights to bulk-download or redistribute all attachments.

### SFWMD

- The current project inventory characterizes the integration as partial: public ArcGIS permit metadata was verified, while the RegPermitting document/RAI area was login-walled. Keep the public metadata path separate from the restricted document path. Do not attempt to bypass authentication or infer that the document corpus is public because permit metadata is public.

### SWFWMD

- The District's current ePermitting page says ERP moved to the Appian system beginning July 7, 2026; Well Construction and Water Use permitting continue in the legacy system.
- The Permit Intelligence inventory describes the existing SWFWMD adapter as disabled/fail-closed because its search path returned access/backend errors and egress/robots status was not verified. Preserve that state until a current, public, permitted interface is verified. Do not treat an HTTP error as evidence that no permit or document exists.

### NWFWMD

- The committed integration evidence describes public permit-document index and project-detail metadata captures for selected records. That is evidence for those captured endpoints and records only, not a district-wide guarantee of document availability, rights, or coverage.
- Maintain the current collector's polite-fetch limits and source-specific robots/access checks. Revalidate before expanding coverage.

## Publication classifications

|  Material |  Current classification |  Required treatment |
| ---| ---| ---| 
|  Agency permit index fields and status |  Public-record mirror candidate, source-specific verification required |  Preserve original values and source provenance; show last checked time and coverage gaps |
|  Agency-hosted documents |  Public-record mirror candidate only when the exact document is publicly retrievable and not exempt/restricted |  Prefer original agency link; retain original bytes only when access and reuse conditions permit |
|  Extracted text from an agency document |  Derived representation of a source record |  Link to exact source document; retain extraction method/version; never imply OCR/text is the original |
|  Applicant/agent/consultant contact details in a verified public record |  Public-record field, not automatically a leak |  Preserve when present in the public source and not exempt; do not enrich with private contact data |
|  Observatory entity graph, RAI labels, confidence scores, risk flags, spatial joins |  Observatory-derived intelligence |  Clearly label as computed/extracted/analyst-reviewed; cite evidence and confidence |
|  Demo fixtures, synthetic geometry, invented records |  Demonstration data |  Keep visibly labeled demo; never blend with live agency records |
|  Login-walled, robots-disallowed, access-denied, or otherwise restricted material |  Not available for automated mirror on current evidence |  Show limitation and official access route; never bypass controls |
|  Internal database, logs, service configuration, private network details, credentials, operator paths |  Internal operational/security information |  Keep out of public repositories, bundles, APIs, and client-side assets |

## Mirror acceptance contract

A permit record is eligible for the public mirror only when its record-level manifest contains:

- Agency and source system name.
- Stable agency record identifier and, where relevant, sequence/document identifier.
- Canonical agency record URL and original document URL (or an explicit unavailable reason).
- Retrieval timestamp in UTC, source modification timestamp if supplied, and last successful check.
- Retrieval method and response outcome; robots/access restrictions respected.
- Original agency fields preserved without silent normalization or replacement.
- Document metadata separated from document bytes and extracted text.
- Source rights/access decision scoped independently for capture, transformation, public display, raw redistribution, and derived redistribution.
- Exemption/restriction review state and a correction/removal contact path.
- Version/change history so revisions and removals are visible.
- Explicit completeness state: complete, metadata-only, partial, inaccessible, stale, or not checked.

A missing document is not a negative finding. An inaccessible endpoint is not evidence of no activity. A failed collection run must remain visibly failed/unknown rather than being represented as an empty permit file.

## Required implementation sequence

1. Add a record-level source manifest and adapter status contract; do not infer rights from a domain-level label.
2. Separate raw agency records, extracted text, and Observatory intelligence in storage and API responses.
3. Make document retrieval obey source-specific robots, authentication, rate, and terms gates. Where only metadata is accessible, expose metadata plus the agency link and an honest limitation.
4. Add a public-record exemption/restriction review state without blanket suppression of ordinary public contact fields.
5. Add source parity checks: compare record IDs, document lists, dates, statuses, and original values against the agency source at a recorded retrieval time.
6. Add change history and correction handling; never silently overwrite source facts.
7. Gate publication by the exact proposed records and output operations, not by a broad district-wide assumption.
8. Keep Node 3, its SQLite database, logs, and internal dashboard private. Only reviewed projections should cross a dedicated authenticated API boundary.

## Evidence and limits

This is a source-access and product-governance review, not a legal opinion or a complete source-by-source license determination. It relies on the public agency pages linked below and the current repository documentation/snapshot. It does not independently verify every original permit attachment, exemption status, API response, robots directive, or redistribution term. Do not upgrade a source to unrestricted redistribution without evidence for that exact use.

### Public agency references

- [SJRWMD public records](https://www.sjrwmd.com/publicrecordsrequest/)
- [SJRWMD public participation and permit search](https://www.sjrwmd.com/permitting/public/)
- [SJRWMD permitting resources](https://www.sjrwmd.com/permitting/businesses/)
- [SRWMD public records](https://www.mysuwanneeriver.com/456/Public-Records-Request)
- [SRWMD issued permits and e-permitting](https://www.srwmd.org/89/Water-Use-Permit)
- [SWFWMD ePermitting and July 2026 system transition](https://www.swfwmd.state.fl.us/permits)

### Repository evidence reviewed

- `permit-intelligence/README.md` and `permit-intelligence/docs/OBSERVATORY_INVENTORY.md` on `developing/permit-intelligence`.
- `permit-intelligence/data/fixtures/manifest.json` and the sequence-92 extracted-text fixture set.
- Existing `docs/source-rights-review.md`, `docs/item-level-source-audit.md`, and `config/source-rights.json`.

## Decision

**Proceed with a public-record mirror architecture, not a blanket republication assumption.** Retain verified public agency information and ordinary public-record fields; preserve provenance and source limitations; keep Observatory intelligence visibly separate; and block only records/operations that are restricted, exempt, inaccessible, or not yet supported by source-specific evidence.
