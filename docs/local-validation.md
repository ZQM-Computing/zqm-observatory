# Local validation — Observatory PR #154

This procedure validates the source-specific QA assessor, nine metadata-only profiles, and fail-closed source-rights references without GitHub Actions or source-service requests.

## Prerequisites

- Python 3.12 or newer with the standard library.
- Optional: `check-jsonschema` for formal JSON Schema validation.

The assessor and focused unit tests use the Python standard library. No new runtime dependency is required.

## Run

From the repository root in PowerShell:

```powershell
.\scripts\validate_pr_local.ps1
```

The script runs:
1. The environmental evidence matrix and rights-register semantic validator.
2. The source data quality assessor tests.
3. The source profile, geometry-class, and blocked-rights linkage tests.
4. JSON parsing for the matrix, rights register, template, and nine metadata profiles.
5. Formal schema validation when `check-jsonschema` is installed.

If the optional schema tool is absent, the script explicitly reports a skip. It does not label JSON parsing as schema validation.

## Manual equivalents

```powershell
python scripts/validate_florida_environmental_evidence_matrix.py
python -m unittest discover -s tests -p 'test_source_data_quality.py' -v
python -m unittest discover -s tests -p 'test_source_data_quality_profiles.py' -v
check-jsonschema --schemafile schemas/source-data-quality-profile.schema.json config/source-data-quality-profile.example.json config/source-data-quality/*.metadata-profile.json
check-jsonschema --schemafile schemas/florida-environmental-evidence-matrix.schema.json config/florida-environmental-evidence-matrix.json
```

## Safety and scope

- No feature queries, object-ID enumeration, downloads, record capture, or source authentication.
- No rights decision is changed. All nine ERP/companion rights records must remain `BLOCKED_PENDING_REVIEW`.
- No migrations, merge, deployment, or GitHub Actions invocation.
- Save terminal output with the exact checked-out commit SHA. A local result applies only to that exact checkout.
