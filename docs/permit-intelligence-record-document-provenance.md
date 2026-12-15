# Permit Intelligence record and document provenance contract

**Status:** engineering contract; not a source-rights decision or publication approval.  
**Schema:** `config/permit-intelligence-record-provenance.schema.json`  
**Example:** `config/permit-intelligence-record-provenance.example.json`

## Purpose

A district-level source inventory is not enough to support a public-record mirror. Every record and document must carry its own stable identity, source, retrieval state, completeness, rights decision, exemption review, and publication disposition. Derived intelligence must point to the exact record/document evidence used to produce it.

The contract separates four layers:

1. **Agency record:** source identifiers, canonical URL, agency-provided values, agency status, source timestamps, and retrieval evidence. Preserve source values; normalization belongs in a separately named derived field.
2. **Agency document:** stable source document identifier, title, original URL, retrieval status, media type, byte hash when bytes are stored, and a distinct extracted-text reference. Metadata is not document bytes; extracted text is not the original.
3. **Derived claim:** Observatory classification, entity relationship, RAI finding, risk indicator, spatial join, or analyst conclusion with evidence references, method, confidence, and review state.
4. **Publication decision:** item-specific eligibility based on access, rights, exemption review, completeness, and the exact output operation.

## Required record fields

- Stable Observatory `record_id` and stable `agency_record_id`.
- `source_id` matching the reviewed source-access manifest; `source_system` and publisher.
- Canonical HTTPS agency URL.
- UTC `retrieved_at`; nullable source modification and last-successful-check timestamps.
- `raw_fields` preserving agency-provided values without silent replacement.
- Agency status represented separately, including the source field name.
- Retrieval outcome and method, completeness state, and explicit provenance class.
- Per-operation rights evidence for automated capture, transformation, public display, raw redistribution, and derived redistribution.
- Exemption/restriction review state and a publication eligibility disposition.

## Document rules

Every document has a stable `document_id`, agency document identifier where supplied, title, original HTTPS URL, retrieval status, and provenance class. It also carries its own five-operation rights decision, exemption review, and publication eligibility; record-level decisions do not automatically authorize an individual attachment. Record `sha256` only when original bytes are actually stored; set `bytes_stored` consistently. Extracted text is a separate reference and must never be presented as original bytes. A missing, blocked, inaccessible, or unchecked document must retain that exact state and limitation.

## Completeness and access states

`complete`, `metadata_only`, `partial`, `inaccessible`, `stale`, `not_checked`, and `failed` are distinct states. They are not interchangeable. In particular, an inaccessible or failed query must not become an empty result or a “no activity” conclusion. A metadata-only record can support only metadata-level display; it does not establish document access.

## Rights and exemption states

Each of the five operations is decided independently as `permitted`, `prohibited`, `conditional`, `undetermined`, or `not_applicable`. Decisions other than `undetermined`/ `not_applicable` require evidence. A public URL does not automatically permit raw redistribution. A blank or unresolved rights field is not permission. Exemption review is independently recorded as `not_reviewed`, `cleared`, `exempt`, `restricted`, or `needs_review`.

The validator checks internal consistency only. It cannot determine whether the evidence is authentic, whether an exemption applies, or whether a source grants the claimed rights.

## Derived intelligence and mixed provenance

Every derived claim must identify the exact record and/or document and field path supporting it, plus method, confidence, and review status. Evidence items explicitly identify their provenance class as live agency data or demo fixture. A claim that combines live and demo evidence must set `mixed_provenance: true` and remain `needs_review`; the validator rejects silent blending. Demo fixtures must never be represented as live agency records.

## Publication gate

- Record `eligible` requires complete record retrieval, cleared exemption review, and permitted evidence for all five operations. Each document independently requires retrieved original bytes, cleared exemption review, and all five operations permitted before its own `eligible` disposition.
- `metadata_only` requires metadata-only completeness, cleared exemption review, and permitted automated capture and public display; no document bytes or extracted text may be exposed.
- `blocked` and `review_required` are non-publishable.
- Any stale, partial, inaccessible, failed, unchecked, mixed-provenance, or rights-undetermined item remains non-publishable until specifically reviewed.

This is a conservative structural gate. A passing validator is not legal approval, source verification, or authorization to publish.

## Validate

```sh
python scripts/validate_permit_intelligence_record_provenance.py
python -m unittest discover -s tests -v
```

The default validator input is the checked-in example. Supply a different JSON path as the first argument to validate a specific record manifest. CI runs offline and does not contact government systems.
