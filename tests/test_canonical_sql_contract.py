import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL = (ROOT / "sql" / "canonical-regulatory-model.postgis.sql").read_text(encoding="utf-8")


class CanonicalSqlContractTests(unittest.TestCase):
    def test_five_core_entities_and_relationship_edges_exist(self):
        for table in ("authorities", "sources", "regulatory_cases", "regulatory_records", "regulatory_events", "record_relationships"):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS observatory.{table}", SQL)

    def test_native_and_derived_geometries_are_separate(self):
        self.assertIn("native_geom geometry(Geometry)", SQL)
        self.assertIn("native_srid integer", SQL)
        self.assertIn("geom_4326 geometry(Geometry, 4326)", SQL)
        self.assertIn("legal_boundary_assertion boolean NOT NULL DEFAULT false CHECK (legal_boundary_assertion = false)", SQL)

    def test_authority_footprints_and_watershed_context_are_versioned(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS observatory.authority_jurisdiction_geometries", SQL)
        self.assertIn("context_kind text NOT NULL", SQL)
        self.assertIn("vintage text NOT NULL", SQL)
        self.assertIn("authority_jurisdiction_geometries_4326_gix", SQL)
        self.assertIn("legal_boundary_assertion boolean NOT NULL DEFAULT false CHECK (legal_boundary_assertion = false)", SQL)

    def test_case_privacy_and_lineage_are_persisted(self):
        self.assertIn("redaction_review_status text NOT NULL DEFAULT 'not_reviewed'", SQL)
        self.assertIn("sensitive_location_review_status text NOT NULL DEFAULT 'not_reviewed'", SQL)
        self.assertIn("transformation_lineage jsonb", SQL)
        self.assertIn("jsonb_typeof(attributes_raw) = 'object'", SQL)
        self.assertIn("jsonb_typeof(attributes_normalized) = 'object'", SQL)

    def test_source_gate_fails_closed(self):
        self.assertIn("approval_status = 'approved'", SQL)
        self.assertIn("COALESCE(", SQL)
        self.assertIn("false\n    ) AS ingestion_allowed", SQL)
        self.assertIn("rights_assessment #>> '{operations,automated_capture}' = 'true'", SQL)
        self.assertIn("rights_assessment #>> '{operations,raw_storage}' = 'true'", SQL)
        self.assertIn("rights_assessment #>> '{operations,transformation}' = 'true'", SQL)

    def test_schema_ddl_is_structurally_complete(self):
        self.assertIn("CREATE TABLE IF NOT EXISTS observatory.regulatory_cases", SQL)
        self.assertIn("content_sha256 char(64) NOT NULL CHECK (content_sha256 ~ '^[a-fA-F0-9]{64}
        self.assertIn("UNIQUE (authority_id, native_case_id)", SQL)
        self.assertIn("UNIQUE (source_id, native_record_id, record_type)", SQL)
        self.assertIn("UNIQUE (record_uid, event_type, occurred_at, sequence_no)", SQL)
        self.assertNotIn("UNIQUE (native_geom", SQL)
        self.assertNotIn("UNIQUE (geom_4326", SQL)

    def test_spatial_overlap_cannot_verify_identity(self):
        self.assertIn("assertion_method <> 'spatial_intersection_only' OR review_status <> 'verified'", SQL)


if __name__ == "__main__":
    unittest.main()
)", SQL)
        self.assertIn("jsonb_typeof(attributes_raw) = 'object'", SQL)
        self.assertIn("jsonb_typeof(attributes_normalized) = 'object'", SQL)
        self.assertNotIn("jsonb_typeof(raw_attributes)", SQL)
        self.assertNotIn("jsonb_typeof(normalized_attributes)", SQL)
        self.assertNotIn("^[a-fA-F0-9]{64}\\n", SQL)

        # Check balanced parentheses while ignoring SQL comments and quoted strings.
        depth = 0
        in_string = False
        i = 0
        while i < len(SQL):
            char = SQL[i]
            if not in_string and char == "-" and i + 1 < len(SQL) and SQL[i + 1] == "-":
                newline = SQL.find("\\n", i)
                i = len(SQL) if newline < 0 else newline
                continue
            if char == "'":
                if in_string and i + 1 < len(SQL) and SQL[i + 1] == "'":
                    i += 2
                    continue
                in_string = not in_string
            elif not in_string and char == "(":
                depth += 1
            elif not in_string and char == ")":
                depth -= 1
                self.assertGreaterEqual(depth, 0, "closing parenthesis without opener")
            i += 1
        self.assertFalse(in_string, "unterminated SQL string")
        self.assertEqual(depth, 0, "unbalanced SQL parentheses")

    def test_identity_uses_native_unique_keys_not_geometry(self):
        self.assertIn("UNIQUE (authority_id, native_case_id)", SQL)
        self.assertIn("UNIQUE (source_id, native_record_id, record_type)", SQL)
        self.assertIn("UNIQUE (record_uid, event_type, occurred_at, sequence_no)", SQL)
        self.assertNotIn("UNIQUE (native_geom", SQL)
        self.assertNotIn("UNIQUE (geom_4326", SQL)

    def test_spatial_overlap_cannot_verify_identity(self):
        self.assertIn("assertion_method <> 'spatial_intersection_only' OR review_status <> 'verified'", SQL)


if __name__ == "__main__":
    unittest.main()
