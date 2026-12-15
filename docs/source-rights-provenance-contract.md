# Source rights and provenance contract

## Purpose

This is the machine-readable control plane for multi-agency Observatory collection and publication. It separates four questions that must never be collapsed:

1. **Can we access or query this endpoint?** Public accessibility and access-control status.
2. **What is this record legally?** Public-record basis, exemptions, and source-specific conditions.
3. **Who owns or controls the content?** Government-authored data, facts, third-party submissions, licenses, and attribution.
4. **Which operations are approved?** Discovery, query, download, raw retention, transformation, fact extraction, display, raw/derived redistribution, and commercial use.

A public-records law is not a universal copyright license. A government disclaimer is not necessarily an access restriction. A public endpoint is not permission to bypass authentication, CAPTCHA, WAF blocks, explicit objections, or unlinked-ID protections. Rights are assessed per source, record class, attachment class, field group, and operation.

## Files

- `schemas/source-rights-provenance.schema.json`: JSON Schema Draft 2020-12 contract for the canonical register.
- `config/source-rights.json`: canonical source-rights register, retaining the existing Volusia inventory and adding the four FDEP/SJRWMD permit layers.
- `scripts/validate_source_rights.py`: standard-library fail-closed policy validator.

## Default posture

All operations are denied until a specific decision is recorded with a basis, evidence references, reviewer, review timestamp, and (where applicable) expiry. Missing or unknown information is not approval. The four newly registered FDEP/SJRWMD permit layers remain unreviewed and blocked; existing Volusia source decisions are preserved.

The Observatory's desired CC BY 4.0 public release is an output policy only. Do not write `CC-BY-4.0` into an upstream source license field unless the upstream source actually grants it or the legal basis for that specific government-authored dataset has been assessed and recorded. A mixed dataset inherits the most restrictive applicable component unless records/fields are separated and independently evaluated. The legacy `permitted_uses` fields remain the release decision surface; `rights_assessment.operations` records the distinct legal basis and scope for capture, storage, transformation, spatial joins, fact extraction, display, redistribution, and commercial use. The validator rejects a legacy product permission unless its corresponding operation-specific rights decision is explicitly true. Both must agree before an operation is enabled.

## Operation matrix

| Operation | What it means | Independent decision required |
| --- | --- | --- |
| discover | Read official catalog/service metadata | Yes |
| query | Request record attributes/geometry | Yes |
| download | Retrieve bulk files or attachments | Yes |
| retain_raw | Persist original source payloads | Yes |
| transform | Normalize/reproject/clean | Yes |
| spatial_join | Combine records or geometries across sources | Yes |
| derive_facts | Extract factual attributes/measurements | Yes |
| display_public | Show source material in public workspace | Yes |
| redistribute_raw | Republish original source records/files | Yes |
| redistribute_derived | Publish normalized/derived output | Yes |
| commercial_use | Use data in paid products/services | Yes |

Approval of one operation never implies approval of another. In particular, query approval does not authorize retention, display, redistribution, or commercial use.

## Privacy and mosaic controls

Record the source's sensitivity classification and whether protected-person or sensitive-location data may occur. Assess statutory exemptions before release. Suppression controls must cover source-provided redaction markers and approved suppression lists. Do not attempt to reverse redactions, infer shielded parcels, join protected persons to residential parcels, or create a mosaic that defeats statutory protections. Keep public, private, customer, and field/operational datasets separated.

Presidio or other PII detection may be used as a secondary control, not as a legal determination or substitute for source-specific review. False negatives are possible. A row-level or field-level release gate must remain fail-closed when sensitivity is unknown.

## Attachments and third-party material

Treat attachment rights independently from permit metadata. Architectural drawings, sealed surveys, applicant engineering reports, photographs, and consultant work may have third-party rights even when the agency holds a public copy. Security plans, critical-infrastructure material, protected cultural-site coordinates, and exempt personal information require exclusion or restricted handling.

Ephemeral extraction is still downloading and processing. It requires its own approval; deleting the source PDF afterward does not retroactively grant a right to acquire or process it. Store extracted facts with provenance, method, confidence, and a link to the official source. Do not mirror the raw file unless raw redistribution is explicitly approved.

## Collection and service safety

Every adapter must enforce sequential requests, a non-overridable 500 ms minimum interval, source-specific ceilings, caching/conditional requests where supported, full Retry-After compliance, bounded retry budgets, and stop-on-sustained-latency behavior. Stop on 401/403, CAPTCHA, WAF challenge, explicit block, agency objection, or evidence of service impact. Never rotate IPs or credentials to evade restrictions, enumerate unlinked identifiers, or force bulk server-side queries when an official export or records-request process is directed.

## Publication gate

A release can be labelled CC BY 4.0 only when:

- every included record class and field group has an approved redistribution decision;
- upstream rights, attribution, exemptions, privacy, and mosaic risks are assessed;
- all source-required notices and conditions are included;
- no mixed/unknown/third-party restricted component is included;
- the release manifest identifies source versions, retrieval times, hashes, transformations, and reviewers.

Otherwise the release is withheld, segmented, or labelled with the actual applicable terms. Apache 2.0 applies to Observatory software code, not automatically to data.

## Legal review note

This contract operationalizes conservative engineering gates; it is not a legal opinion. Federal FOIA exemptions, federal agency data policies, state public-records statutes, local ordinances/terms, copyright law, and computer-access statutes differ by jurisdiction and record class. The registry must be reviewed and updated per source and when terms, law, endpoint behavior, or data composition changes.
