# Florida authority registry and canonical regulatory model

## Scope and maturity

This is a **seeded, non-exhaustive authority inventory**, not a statewide coverage claim. The initial register contains 21 federal, state, regional, county, and municipal authorities; nine program/authority relationships; and five routing rules. Every authority remains a candidate pending authority-by-authority verification. The register does not authorize collection, retention, transformation, display, or publication.

Files:

- `config/authority-registry.json`: authority candidates, program roles, evidence URLs, jurisdiction geometry requirements, typed authority relationships, and routing rules.
- `schemas/authority-registry.schema.json`: JSON Schema Draft 2020-12 contract.
- `schemas/regulatory-model.schema.json`: canonical case, record, event, relationship, provenance, privacy, lifecycle, and spatial-feature contracts.
- `scripts/validate_authority_registry.py`: standard-library fail-closed registry validator.
- `tests/test_authority_registry.py`: registry and schema regression tests.

## Jurisdiction is overlapping, not a hierarchy

An activity may require independent local, regional, state, and federal authorizations. A permit from one authority does not establish that all other required authorizations have been obtained. Store each authority action as its own native record and link related records only with evidence.

The five WMDs are separate authority records. The registry includes DEP's published whole- and partial-county coverage descriptions, but these are only an index; their legal/geographic footprints must be represented by official boundary geometry with source, vintage, and CRS. County membership lists are not a substitute for boundary geometry. DEP's current district page identifies Volusia County within SJRWMD. The same applies to federal district boundaries, municipal limits, coastal jurisdiction, watersheds, and protected-resource areas.

## Florida ERP routing

FDEP states that ERP applications and sovereignty submerged-lands authorizations are processed by either DEP district offices or one of the five WMDs, with operating agreements defining which agency processes each application type. Some local governments have program-specific delegations. The registry therefore distinguishes operating agreements, legal delegations, and shared program administration. It records:

- Five DEP/WMD ERP operating-agreement relationships.
- Broward and Hillsborough ERP delegations.
- Miami-Dade sovereignty submerged-lands delegation only—not a blanket Miami-Dade ERP delegation.

Volusia is included as a local authority, but is not labeled as an ERP-delegated local government based on the current FDEP published local delegation list. Volusia's building/development authority must be mapped by service area: the City of New Smyrna Beach notes that Volusia County performs permitting and related functions for unincorporated county areas under an interlocal service-boundary agreement. This does not imply that Volusia lacks other local permitting or delegated program responsibilities.

## Important program-routing distinctions

- **NPDES:** EPA identifies Florida DEP as the delegated issuer of Florida NPDES permits; EPA retains federal oversight. Do not attribute routine state-issued NPDES permits to EPA Region 4.
- **OSTDS/septic:** DEP administers the statewide program; county health departments continue operational permitting and inspections in counties not yet transitioned. The DEP transfer is phased and county-specific. Preserve the issuing office and effective date on each record.
- **Floodplain:** FEMA supplies NFIP maps and program standards; local participating communities administer local floodplain development controls and permits.
- **Species:** Route species and action-specific consultations between FWC, USFWS, and NOAA Fisheries according to the actual statutory responsibility. Do not infer a lead agency from a generic species label.
- **Section 404/Section 10:** Keep federal USACE actions distinct from state ERP and State 404 program actions. Determine current jurisdiction and retained waters per project; do not infer from a map overlay alone.

## Canonical object model

The model deliberately separates:

1. **Authority** — agency, tier, statutory/program role, geographic footprint, and authority relationships.
2. **Source** — a particular portal, API, dataset, or document repository. Source rights remain in the separate source-rights register.
3. **Case** — the agency's native application or regulatory matter.
4. **Record** — application, permit, authorization, inspection, compliance item, enforcement action, notice, decision, staff report, or attachment metadata.
5. **Event** — a dated lifecycle transition or agency action.
6. **Relationship** — a sourced link between records, cases, authorities, or events.

The record schema preserves native IDs and raw attributes alongside normalized fields. Do not replace source-native values with inferred normalized values.

### Identity and cross-agency matching

A deterministic Observatory UID may be generated from the immutable tuple `authority_id + source_id + native_record_id + record_type`, but the native identifiers must always remain stored separately. Do not use parcel owner, applicant name, geometry overlap, address similarity, or sequential permit number as proof of cross-agency identity.

Relationships carry a match basis, confidence, review state, and evidence. Spatial overlap alone creates a candidate relationship, never a verified same-project link.

### Spatial representation

Preserve original geometry and original CRS. Normalized geometry is a derived field with explicit lineage. Geometry role distinguishes applicant site, project boundary, review area, impact area, parcel reference, facility point, watershed context, and jurisdiction boundary. The schema hard-codes `legal_boundary_assertion: false`: a submitted or digitized geometry must not be presented as a survey-grade or legally controlling boundary without separate evidence.

### Lifecycle and event history

Keep source-native status text and map it to a controlled status vocabulary without discarding the original. Events are append-only evidence of submission, completeness, public notice, issuance, amendment, transfer, renewal, expiration, inspection, violation, enforcement, withdrawal, denial, closure, and reopening. Do not overwrite prior lifecycle history when a current status changes.

### Provenance and rights

Every record/event requires authority and source identifiers, source URL, retrieval timestamp, source vintage, SHA-256 content hash, and a reference to the source-rights register. Transformation steps record software, version, execution time, and parameter hash.

Rights are evaluated independently per source, record class, attachment class, field group, and operation. The authority registry does not override PR #100's source-rights gates. No CC BY 4.0 output license is assigned by this model.

### Privacy and sensitive information

Privacy review is explicit and separate for statutory redactions, sensitive species/cultural locations, and mosaic risk. Unreviewed or failed content must not enter public releases. Do not attempt to reconstruct protected identities or parcels by joining alternate public sources.

## Validation

Run:

```bash
python scripts/validate_authority_registry.py
python -m unittest discover -s tests -p 'test_authority_registry.py'
```

The validator checks registry integrity, five WMD entries, delegation references, source URLs, routing evidence, and fail-closed collection/publication flags. It does not establish legal completeness, validate agency boundaries, or authorize any live data acquisition.

## Official reference sources

- FDEP ERP coordination and WMD division of responsibilities: <https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/environmental-resource-permitting>
- FDEP operating agreements: <https://floridadep.gov/owper/water-policy/content/water-management-districts>
- FDEP operating agreements: <https://floridadep.gov/ogc/ogc/content/operating-agreements>
- New Smyrna Beach building inspections and Volusia unincorporated-area service boundary: <https://www.cityofnsb.com/69/Building-Inspections>
- FDEP local ERP delegation status: <https://floridadep.gov/water/submerged-lands-environmental-resources-coordination/content/erp-local-program-delegation>
- EPA Florida NPDES delegation: <https://www.epa.gov/npdes-permits/florida-npdes-permits>
- DEP OSTDS transition: <https://floridadep.gov/water/onsite-sewage/content/onsite-sewage-faq-permitting>
- USACE Jacksonville District regulatory program: <https://www.saj.usace.army.mil/Missions/Regulatory/>
