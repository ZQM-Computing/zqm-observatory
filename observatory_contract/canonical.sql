-- SQLite-compatible DDL; the same shape is intended for PostGIS with JSONB
-- and geography/geometry columns instead of TEXT. JSON is stored as TEXT here
-- so the contract can be exercised without a spatial extension.

PRAGMA foreign_keys = ON;

CREATE TABLE authorities (
    authority_id TEXT PRIMARY KEY,
    legal_name TEXT NOT NULL,
    tier TEXT NOT NULL,
    statutory_mandates TEXT NOT NULL DEFAULT '[]',
    delegation_edges TEXT NOT NULL DEFAULT '[]',
    jurisdiction_geometry_ref TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE sources (
    source_id TEXT PRIMARY KEY,
    authority_id TEXT NOT NULL REFERENCES authorities(authority_id),
    protocol TEXT NOT NULL,
    endpoint_url TEXT NOT NULL,
    layer_ids TEXT NOT NULL DEFAULT '[]',
    native_srid INTEGER,
    approval_status TEXT NOT NULL
        CHECK (approval_status IN ('unapproved', 'under_review', 'approved', 'suspended')),
    upstream_license TEXT NOT NULL,
    permitted_uses TEXT NOT NULL DEFAULT '{}',
    redaction_profile TEXT,
    fee_schedule TEXT,
    availability_window TEXT,
    robots_policy TEXT,
    terms_version TEXT,
    required_attribution TEXT,
    terms_evidence TEXT NOT NULL DEFAULT '[]',
    reviewed_at TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    third_party_copyright INTEGER,
    third_party_copyright_cleared INTEGER,
    critical_infra_exclusion INTEGER NOT NULL DEFAULT 0,
    archaeological_exclusion INTEGER NOT NULL DEFAULT 0,
    unresolved_questions TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE cases (
    case_uid TEXT PRIMARY KEY,
    authority_id TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    native_case_id TEXT NOT NULL,
    project_title TEXT,
    facility_name TEXT,
    activity_tags TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (authority_id, source_id, native_case_id)
);

CREATE TABLE records (
    record_uid TEXT PRIMARY KEY,
    case_uid TEXT NOT NULL REFERENCES cases(case_uid),
    source_id TEXT NOT NULL REFERENCES sources(source_id),
    native_record_id TEXT NOT NULL,
    record_type TEXT NOT NULL,
    native_geom TEXT,
    native_srid INTEGER,
    geom_4326 TEXT,
    attributes_json TEXT NOT NULL,
    provenance_json TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (source_id, native_record_id, record_type)
);

CREATE TABLE events (
    event_uid TEXT PRIMARY KEY,
    record_uid TEXT NOT NULL REFERENCES records(record_uid),
    event_type TEXT NOT NULL,
    event_date TEXT NOT NULL,
    seq INTEGER NOT NULL,
    detail_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (record_uid, event_type, event_date, seq)
);

CREATE TABLE record_relationships (
    relationship_id TEXT PRIMARY KEY,
    source_record_uid TEXT NOT NULL REFERENCES records(record_uid),
    target_record_uid TEXT NOT NULL REFERENCES records(record_uid),
    relationship_type TEXT NOT NULL,
    assertion_method TEXT NOT NULL,
    confidence REAL NOT NULL CHECK (confidence >= 0.0 AND confidence <= 1.0),
    evidence_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    CHECK (source_record_uid <> target_record_uid)
);