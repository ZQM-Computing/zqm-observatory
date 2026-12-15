-- ZQM Observatory canonical regulatory graph — PostgreSQL 15+ / PostGIS 3.x
-- Schema contract only. This migration creates no collectors and authorizes no source access.
-- Apply only to a separately provisioned database after review.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS observatory;

CREATE TABLE IF NOT EXISTS observatory.authorities (
    authority_id text PRIMARY KEY,
    legal_name text NOT NULL,
    tier text NOT NULL CHECK (tier IN ('federal','state','regional_wmd','county','municipal','special_district')),
    statutory_mandates jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(statutory_mandates) = 'array'),
    programs jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(programs) = 'array'),
    jurisdiction_geometry_ref jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(jurisdiction_geometry_ref) = 'array'),
    verification_status text NOT NULL DEFAULT 'candidate' CHECK (verification_status IN ('candidate','under_review','verified','suspended','retired')),
    source_refs jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(source_refs) = 'array'),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS observatory.sources (
    source_id text PRIMARY KEY,
    authority_id text NOT NULL REFERENCES observatory.authorities(authority_id),
    source_name text NOT NULL,
    protocol text NOT NULL,
    endpoint_uri text NOT NULL,
    approval_status text NOT NULL DEFAULT 'unapproved'
        CHECK (approval_status IN ('unapproved','under_review','approved','suspended')),
    endpoint_verification_status text NOT NULL DEFAULT 'not_tested'
        CHECK (endpoint_verification_status IN ('not_tested','metadata_verified','runtime_verified','retired')),
    host_group text NOT NULL,
    native_srid integer CHECK (native_srid IS NULL OR native_srid > 0),
    operational_constraints jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(operational_constraints) = 'object'),
    rights_register_source_id text NOT NULL,
    rights_assessment jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(rights_assessment) = 'object'),
    privacy_controls jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(privacy_controls) = 'object'),
    source_metadata jsonb NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(source_metadata) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (endpoint_uri ~ '^https://'),
    CHECK (approval_status <> 'approved' OR endpoint_verification_status IN ('metadata_verified','runtime_verified'))
);

-- Versioned authority footprints and non-authority spatial context layers.
-- A published boundary is not automatically a legal determination for every program.
CREATE TABLE IF NOT EXISTS observatory.authority_jurisdiction_geometries (
    geometry_dataset_uid text PRIMARY KEY,
    authority_id text REFERENCES observatory.authorities(authority_id),
    source_id text NOT NULL REFERENCES observatory.sources(source_id),
    context_kind text NOT NULL CHECK (context_kind IN ('jurisdiction','watershed','coastal_boundary','species_range','protected_area','flood_zone','parcel_reference','other')),
    dataset_id text NOT NULL,
    vintage text NOT NULL,
    source_url text NOT NULL,
    retrieved_at timestamptz NOT NULL,
    content_sha256 char(64) NOT NULL CHECK (content_sha256 ~ '^[a-fA-F0-9]{64}
    case_uid text PRIMARY KEY,
    authority_id text NOT NULL REFERENCES observatory.authorities(authority_id),
    native_case_id text NOT NULL,
    program text NOT NULL,
    project_label text,
    lifecycle_status_raw text,
    lifecycle_status_normalized text NOT NULL DEFAULT 'unknown'
        CHECK (lifecycle_status_normalized IN ('pending','under_review','issued','active','expired','denied','withdrawn','suspended','revoked','closed','unknown')),
    source_id text NOT NULL REFERENCES observatory.sources(source_id),
    source_url text NOT NULL,
    retrieved_at timestamptz NOT NULL,
    source_vintage text,
    content_sha256 char(64) NOT NULL CHECK (content_sha256 ~ '^[a-fA-F0-9]{64}$'),
    rights_register_source_id text NOT NULL,
    privacy_classification text NOT NULL DEFAULT 'unknown'
        CHECK (privacy_classification IN ('public','mixed','confidential','restricted','unknown')),
    redaction_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (redaction_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    sensitive_location_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (sensitive_location_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    mosaic_risk_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (mosaic_risk_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    attributes_raw jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attributes_raw) = 'object'),
    attributes_normalized jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attributes_normalized) = 'object'),
    UNIQUE (authority_id, native_case_id)
);

CREATE TABLE IF NOT EXISTS observatory.regulatory_records (
    record_uid text PRIMARY KEY,
    case_uid text REFERENCES observatory.regulatory_cases(case_uid),
    authority_id text NOT NULL REFERENCES observatory.authorities(authority_id),
    source_id text NOT NULL REFERENCES observatory.sources(source_id),
    native_record_id text NOT NULL,
    native_parent_id text,
    record_type text NOT NULL CHECK (record_type IN ('application','permit','authorization','verification','inspection','compliance','enforcement','notice','decision','staff_report','correspondence_metadata','attachment_metadata','complaint','exemption','other')),
    program text NOT NULL,
    title text,
    lifecycle_status_raw text,
    lifecycle_status_normalized text NOT NULL DEFAULT 'unknown'
        CHECK (lifecycle_status_normalized IN ('pending','under_review','issued','active','expired','denied','withdrawn','suspended','revoked','closed','unknown')),
    source_url text NOT NULL,
    record_url text,
    retrieved_at timestamptz NOT NULL,
    source_updated_at timestamptz,
    source_vintage text,
    content_sha256 char(64) NOT NULL CHECK (content_sha256 ~ '^[a-fA-F0-9]{64}$'),
    rights_register_source_id text NOT NULL,
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    privacy_classification text NOT NULL DEFAULT 'unknown'
        CHECK (privacy_classification IN ('public','mixed','confidential','restricted','unknown')),
    redaction_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (redaction_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    sensitive_location_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (sensitive_location_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    mosaic_risk_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (mosaic_risk_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    attributes_raw jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(raw_attributes) = 'object'),
    attributes_normalized jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(normalized_attributes) = 'object'),
    UNIQUE (source_id, native_record_id, record_type)
);

CREATE TABLE IF NOT EXISTS observatory.regulatory_events (
    event_uid text PRIMARY KEY,
    record_uid text NOT NULL REFERENCES observatory.regulatory_records(record_uid),
    source_event_id text,
    event_type text NOT NULL CHECK (event_type IN ('submitted','received','accepted','completeness_determined','public_notice','comment_period_opened','comment_period_closed','issued','amended','transferred','renewed','expired','suspended','revoked','inspected','violation_recorded','enforcement_opened','enforcement_closed','withdrawn','denied','closed','reopened','other')),
    occurred_at timestamptz NOT NULL,
    effective_at timestamptz,
    sequence_no integer NOT NULL DEFAULT 0 CHECK (sequence_no >= 0),
    status_before text,
    status_after text,
    source_url text NOT NULL,
    retrieved_at timestamptz NOT NULL,
    content_sha256 char(64) NOT NULL CHECK (content_sha256 ~ '^[a-fA-F0-9]{64}$'),
    rights_register_source_id text NOT NULL,
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    details jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(details) = 'object'),
    UNIQUE (record_uid, event_type, occurred_at, sequence_no)
);

CREATE TABLE IF NOT EXISTS observatory.record_spatial_features (
    spatial_feature_uid text PRIMARY KEY,
    record_uid text REFERENCES observatory.regulatory_records(record_uid),
    case_uid text REFERENCES observatory.regulatory_cases(case_uid),
    geometry_role text NOT NULL CHECK (geometry_role IN ('applicant_site','project_boundary','review_area','impact_area','parcel_reference','facility_point','watershed_context','jurisdiction_boundary','unknown')),
    native_geom geometry(Geometry),
    native_srid integer,
    geom_4326 geometry(Geometry, 4326),
    geometry_quality text NOT NULL CHECK (geometry_quality IN ('agency_verified','applicant_supplied','digitized_reference','derived','unknown')),
    legal_boundary_assertion boolean NOT NULL DEFAULT false CHECK (legal_boundary_assertion = false),
    source_geometry_hash char(64),
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    CHECK (record_uid IS NOT NULL OR case_uid IS NOT NULL),
    CHECK ((native_geom IS NULL) = (native_srid IS NULL))
);
CREATE INDEX IF NOT EXISTS record_spatial_features_native_gix ON observatory.record_spatial_features USING gist (native_geom);
CREATE INDEX IF NOT EXISTS record_spatial_features_4326_gix ON observatory.record_spatial_features USING gist (geom_4326);

CREATE TABLE IF NOT EXISTS observatory.record_relationships (
    relationship_uid text PRIMARY KEY,
    from_record_uid text NOT NULL REFERENCES observatory.regulatory_records(record_uid),
    to_record_uid text NOT NULL REFERENCES observatory.regulatory_records(record_uid),
    relationship_type text NOT NULL CHECK (relationship_type IN ('same_project_candidate','amends','renews','supersedes','transfers','inspects','enforces','references','located_within','overlaps','co_permits','consults_on','delegated_to','issued_by')),
    assertion_method text NOT NULL CHECK (assertion_method IN ('explicit_native_reference','official_cross_reference','verified_manual','probabilistic_linkage','spatial_intersection_only','name_similarity','unknown')),
    confidence_score numeric(4,3) CHECK (confidence_score IS NULL OR confidence_score BETWEEN 0 AND 1),
    review_status text NOT NULL DEFAULT 'pending_review' CHECK (review_status IN ('verified','pending_review','rejected')),
    review_evidence jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(review_evidence) = 'array'),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (from_record_uid <> to_record_uid),
    CHECK (assertion_method <> 'spatial_intersection_only' OR review_status <> 'verified')
);

-- A source is eligible for a worker only when explicitly approved and every
-- required right is explicitly true. Null/unknown is a hard deny.
CREATE OR REPLACE VIEW observatory.source_ingestion_gate AS
SELECT
    source_id,
    authority_id,
    host_group,
    approval_status,
    COALESCE(
        approval_status = 'approved'
        AND rights_assessment #>> '{legal_review,status}' = 'approved'
        AND rights_assessment #>> '{operations,automated_capture}' = 'true'
        AND rights_assessment #>> '{operations,raw_storage}' = 'true'
        AND rights_assessment #>> '{operations,transformation}' = 'true',
        false
    ) AS ingestion_allowed
FROM observatory.sources;

-- Do not create a public projection from raw_attributes. Public release needs
-- an independent operation-rights decision plus record-level privacy review.
),
    native_geom geometry(Geometry),
    native_srid integer,
    geom_4326 geometry(Geometry, 4326),
    geometry_quality text NOT NULL DEFAULT 'unknown'
        CHECK (geometry_quality IN ('candidate','agency_published','independently_verified','derived','unknown')),
    legal_boundary_assertion boolean NOT NULL DEFAULT false CHECK (legal_boundary_assertion = false),
    attributes jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attributes) = 'object'),
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    CHECK ((native_geom IS NULL) = (native_srid IS NULL))
);
CREATE INDEX IF NOT EXISTS authority_jurisdiction_geometries_native_gix ON observatory.authority_jurisdiction_geometries USING gist (native_geom);
CREATE INDEX IF NOT EXISTS authority_jurisdiction_geometries_4326_gix ON observatory.authority_jurisdiction_geometries USING gist (geom_4326);

CREATE TABLE IF NOT EXISTS observatory.regulatory_cases (
    case_uid text PRIMARY KEY,
    authority_id text NOT NULL REFERENCES observatory.authorities(authority_id),
    native_case_id text NOT NULL,
    program text NOT NULL,
    project_label text,
    lifecycle_status_raw text,
    lifecycle_status_normalized text NOT NULL DEFAULT 'unknown'
        CHECK (lifecycle_status_normalized IN ('pending','under_review','issued','active','expired','denied','withdrawn','suspended','revoked','closed','unknown')),
    source_id text NOT NULL REFERENCES observatory.sources(source_id),
    source_url text NOT NULL,
    retrieved_at timestamptz NOT NULL,
    source_vintage text,
    content_sha256 char(64) NOT NULL CHECK (content_sha256 ~ '^[a-fA-F0-9]{64}$'),
    rights_register_source_id text NOT NULL,
    privacy_classification text NOT NULL DEFAULT 'unknown'
        CHECK (privacy_classification IN ('public','mixed','confidential','restricted','unknown')),
    redaction_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (redaction_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    sensitive_location_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (sensitive_location_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    mosaic_risk_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (mosaic_risk_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    attributes_raw jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attributes_raw) = 'object'),
    attributes_normalized jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attributes_normalized) = 'object'),
    UNIQUE (authority_id, native_case_id)
);

CREATE TABLE IF NOT EXISTS observatory.regulatory_records (
    record_uid text PRIMARY KEY,
    case_uid text REFERENCES observatory.regulatory_cases(case_uid),
    authority_id text NOT NULL REFERENCES observatory.authorities(authority_id),
    source_id text NOT NULL REFERENCES observatory.sources(source_id),
    native_record_id text NOT NULL,
    native_parent_id text,
    record_type text NOT NULL CHECK (record_type IN ('application','permit','authorization','verification','inspection','compliance','enforcement','notice','decision','staff_report','correspondence_metadata','attachment_metadata','complaint','exemption','other')),
    program text NOT NULL,
    title text,
    lifecycle_status_raw text,
    lifecycle_status_normalized text NOT NULL DEFAULT 'unknown'
        CHECK (lifecycle_status_normalized IN ('pending','under_review','issued','active','expired','denied','withdrawn','suspended','revoked','closed','unknown')),
    source_url text NOT NULL,
    record_url text,
    retrieved_at timestamptz NOT NULL,
    source_updated_at timestamptz,
    source_vintage text,
    content_sha256 char(64) NOT NULL CHECK (content_sha256 ~ '^[a-fA-F0-9]{64}$'),
    rights_register_source_id text NOT NULL,
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    privacy_classification text NOT NULL DEFAULT 'unknown'
        CHECK (privacy_classification IN ('public','mixed','confidential','restricted','unknown')),
    redaction_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (redaction_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    sensitive_location_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (sensitive_location_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    mosaic_risk_review_status text NOT NULL DEFAULT 'not_reviewed'
        CHECK (mosaic_risk_review_status IN ('not_reviewed','passed','quarantined','failed','not_applicable')),
    attributes_raw jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(raw_attributes) = 'object'),
    attributes_normalized jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(normalized_attributes) = 'object'),
    UNIQUE (source_id, native_record_id, record_type)
);

CREATE TABLE IF NOT EXISTS observatory.regulatory_events (
    event_uid text PRIMARY KEY,
    record_uid text NOT NULL REFERENCES observatory.regulatory_records(record_uid),
    source_event_id text,
    event_type text NOT NULL CHECK (event_type IN ('submitted','received','accepted','completeness_determined','public_notice','comment_period_opened','comment_period_closed','issued','amended','transferred','renewed','expired','suspended','revoked','inspected','violation_recorded','enforcement_opened','enforcement_closed','withdrawn','denied','closed','reopened','other')),
    occurred_at timestamptz NOT NULL,
    effective_at timestamptz,
    sequence_no integer NOT NULL DEFAULT 0 CHECK (sequence_no >= 0),
    status_before text,
    status_after text,
    source_url text NOT NULL,
    retrieved_at timestamptz NOT NULL,
    content_sha256 char(64) NOT NULL CHECK (content_sha256 ~ '^[a-fA-F0-9]{64}$'),
    rights_register_source_id text NOT NULL,
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    details jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(details) = 'object'),
    UNIQUE (record_uid, event_type, occurred_at, sequence_no)
);

CREATE TABLE IF NOT EXISTS observatory.record_spatial_features (
    spatial_feature_uid text PRIMARY KEY,
    record_uid text REFERENCES observatory.regulatory_records(record_uid),
    case_uid text REFERENCES observatory.regulatory_cases(case_uid),
    geometry_role text NOT NULL CHECK (geometry_role IN ('applicant_site','project_boundary','review_area','impact_area','parcel_reference','facility_point','watershed_context','jurisdiction_boundary','unknown')),
    native_geom geometry(Geometry),
    native_srid integer,
    geom_4326 geometry(Geometry, 4326),
    geometry_quality text NOT NULL CHECK (geometry_quality IN ('agency_verified','applicant_supplied','digitized_reference','derived','unknown')),
    legal_boundary_assertion boolean NOT NULL DEFAULT false CHECK (legal_boundary_assertion = false),
    source_geometry_hash char(64),
    transformation_lineage jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(transformation_lineage) = 'array'),
    CHECK (record_uid IS NOT NULL OR case_uid IS NOT NULL),
    CHECK ((native_geom IS NULL) = (native_srid IS NULL))
);
CREATE INDEX IF NOT EXISTS record_spatial_features_native_gix ON observatory.record_spatial_features USING gist (native_geom);
CREATE INDEX IF NOT EXISTS record_spatial_features_4326_gix ON observatory.record_spatial_features USING gist (geom_4326);

CREATE TABLE IF NOT EXISTS observatory.record_relationships (
    relationship_uid text PRIMARY KEY,
    from_record_uid text NOT NULL REFERENCES observatory.regulatory_records(record_uid),
    to_record_uid text NOT NULL REFERENCES observatory.regulatory_records(record_uid),
    relationship_type text NOT NULL CHECK (relationship_type IN ('same_project_candidate','amends','renews','supersedes','transfers','inspects','enforces','references','located_within','overlaps','co_permits','consults_on','delegated_to','issued_by')),
    assertion_method text NOT NULL CHECK (assertion_method IN ('explicit_native_reference','official_cross_reference','verified_manual','probabilistic_linkage','spatial_intersection_only','name_similarity','unknown')),
    confidence_score numeric(4,3) CHECK (confidence_score IS NULL OR confidence_score BETWEEN 0 AND 1),
    review_status text NOT NULL DEFAULT 'pending_review' CHECK (review_status IN ('verified','pending_review','rejected')),
    review_evidence jsonb NOT NULL DEFAULT '[]'::jsonb CHECK (jsonb_typeof(review_evidence) = 'array'),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (from_record_uid <> to_record_uid),
    CHECK (assertion_method <> 'spatial_intersection_only' OR review_status <> 'verified')
);

-- A source is eligible for a worker only when explicitly approved and every
-- required right is explicitly true. Null/unknown is a hard deny.
CREATE OR REPLACE VIEW observatory.source_ingestion_gate AS
SELECT
    source_id,
    authority_id,
    host_group,
    approval_status,
    COALESCE(
        approval_status = 'approved'
        AND rights_assessment #>> '{legal_review,status}' = 'approved'
        AND rights_assessment #>> '{operations,automated_capture}' = 'true'
        AND rights_assessment #>> '{operations,raw_storage}' = 'true'
        AND rights_assessment #>> '{operations,transformation}' = 'true',
        false
    ) AS ingestion_allowed
FROM observatory.sources;

-- Do not create a public projection from raw_attributes. Public release needs
-- an independent operation-rights decision plus record-level privacy review.
