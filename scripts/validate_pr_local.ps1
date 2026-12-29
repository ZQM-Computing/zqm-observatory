$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Failures = 0

function Invoke-Check([string]$Name, [scriptblock]$Action) {
    Write-Host "`n== $Name ==" -ForegroundColor Cyan
    & $Action
    if ($LASTEXITCODE -ne 0) {
        $script:Failures++
        Write-Host "FAILED: $Name (exit $LASTEXITCODE)" -ForegroundColor Red
    } else {
        Write-Host "PASSED: $Name" -ForegroundColor Green
    }
}

Push-Location $Root
try {
    Invoke-Check "Florida evidence matrix and rights validation" {
        python scripts/validate_florida_environmental_evidence_matrix.py
    }
    Invoke-Check "Source data quality assessor tests" {
        python -m unittest discover -s tests -p "test_source_data_quality.py" -v
    }
    Invoke-Check "Source data quality profile and rights tests" {
        python -m unittest discover -s tests -p "test_source_data_quality_profiles.py" -v
    }

    $JsonFiles = @(
        "config/florida-environmental-evidence-matrix.json",
        "config/source-rights.json",
        "config/source-data-quality-profile.example.json"
    ) + @(Get-ChildItem "config/source-data-quality" -Filter "*.json" -File | ForEach-Object { $_.FullName })

    Invoke-Check "Changed source QA JSON parses" {
        foreach ($File in $JsonFiles) {
            python -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" $File
            if ($LASTEXITCODE -ne 0) { return }
        }
    }

    if (Get-Command check-jsonschema -ErrorAction SilentlyContinue) {
        Invoke-Check "Source QA profile JSON Schema" {
            check-jsonschema --schemafile schemas/source-data-quality-profile.schema.json config/source-data-quality-profile.example.json config/source-data-quality/*.metadata-profile.json
        }
        Invoke-Check "Environmental evidence matrix JSON Schema" {
            check-jsonschema --schemafile schemas/florida-environmental-evidence-matrix.schema.json config/florida-environmental-evidence-matrix.json
        }
    } else {
        Write-Host "SKIPPED: check-jsonschema is not installed; schema validation is optional and not represented as passed." -ForegroundColor Yellow
    }
} finally {
    Pop-Location
}

if ($Failures -gt 0) {
    Write-Error "$Failures local validation check(s) failed."
    exit 1
}
Write-Host "`nLocal focused validation completed successfully." -ForegroundColor Green
