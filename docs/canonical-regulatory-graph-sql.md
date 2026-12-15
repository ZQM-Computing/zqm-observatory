# Canonical regulatory graph SQL contract

## Scope

`sql/canonical-regulatory-model.postgis.sql` is a PostgreSQL/PostGIS schema contract for the five core entities—Authority, Source, Case, Record, Event—plus spatial features and record relationships. It is not an instruction to deploy a database or begin collection.

The existing JSON registries remain the source-of-truth inventories. This DDL is the persistence contract; it does not promote any authority or source to verified status.

## Identity

- Case identity is scoped to `(authority_id, native_case_id)`; retain native identifiers exactly as received.
- Record identity is scoped to `(source_id, native_record_id, record_type)`.
- Event identity is record-scoped and sequence-aware; preserve an upstream event ID when supplied.
- Observatory UIDs are opaque stable identifiers, not replacements for native identifiers. Do not infer cross-agency identity from geometry, address, parcel, owner/applicant names, or fuzzy similarity alone.

## Spatial fidelity

Store `native_geom` with its original `native_srid`. Store `geom_4326` only as a derived representation, with transformation lineage and source geometry hash. Do not overwrite native geometry during reprojection. Every submitted or digitized feature has `legal_boundary_assertion = false`.

Authority jurisdiction geometries and watershed/context layers have a dedicated versioned PostGIS store (`authority_jurisdiction_geometries`) with source ID, dataset ID, vintage, retrieval time, content hash, native CRS/geometry and derived EPSG:4326 geometry. A dataset may be linked to an authority or retained as non-authority spatial context (for example HUC watersheds). The schema does not itself declare any geometry legally controlling. Record-level spatial features are not substitutes for official jurisdiction boundaries.

## Rights and ingestion gate

The source table stores the source's approval lifecycle, host group, operational constraints, rights-register reference, and operation-specific assessment. The `source_ingestion_gate` view returns true only when:

1. the source is explicitly `approved`;
2. the rights review is explicitly approved; and
3. automated capture, raw storage, and transformation are each explicitly true.

Null, missing, or unknown rights are denied. Public display, raw redistribution, derived redistribution, commercial use, attachment extraction, and attachment mirroring remain independent decisions and are not implied by ingestion approval. The existing PR #100 rights contract remains authoritative.

No source is promoted by this change. In particular, the candidate FDEP, SJRWMD, SRWMD, NWFWMD, SWFWMD, FWC, Volusia and New Smyrna Beach endpoints remain `unapproved` and `BLOCKED_PENDING_REVIEW`.

## Relationships

`record_relationships` is an evidence-bearing edge table. Its `from_record_uid` and `to_record_uid` fields are foreign keys to native record identities; `assertion_method`, `confidence_score`, `review_status`, and `review_evidence` align with the canonical JSON Schema. Spatial intersection can create a co-occurrence candidate but cannot create a verified same-project relationship. Probabilistic linkage must remain an explicitly labeled candidate until independently reviewed; it must not rewrite case or record identity.

## Adapter contract

An adapter should:

1. identify the authority and registered source;
2. refuse work unless the source gate is true;
3. fetch only through a source-specific allowlist and operational constraints;
4. preserve native IDs, source payload, original geometry and CRS;
5. emit provenance (URL, retrieval time, source vintage, content hash, rights ID, transformation lineage);
6. create Case, Record and Event rows without merging across authorities;
7. quarantine records pending redaction, sensitive-location and mosaic-risk review before public projection.

The current collector remains a source-faithful ArcGIS acquisition utility, not a rights authorization service. It must not be wired to these new candidate endpoints while their gates are closed.

## Endpoint candidate inventory additions

Eight user-supplied endpoint candidates were added to the official source catalog: the SJRWMD, SRWMD and NWFWMD shared-host ERP MapServers; SWFWMD Regulation Layers MapServer; FDEP OGC API Records definition; FWC REST directory; Volusia County zoning MapServer; and the New Smyrna Beach development-activity dashboard.

These are candidate URLs, not claims of current availability or runtime verification. CRS, layer IDs, availability windows, pagination behavior, service schema, access controls, and terms remain unverified. The SWFWMD 06:00–22:00 America/New_York availability statement is retained only as an unverified source-supplied constraint, not an enforced scheduler rule. The three shared SJRWMD-host endpoints share a host group so future workers can enforce a host-wide rate limit rather than issuing independent parallel requests.

No HTTP requests were made to these endpoints in this change. All eight remain unapproved with every operation permission unknown.
