from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from scripts.validate_source_coverage_profile import validate_profile


ROOT = Path(__file__).resolve().parents[1]


class SourceCoverageProfileTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = json.loads(
            (ROOT / "config/source-coverage-profile.example.json").read_text(encoding="utf-8")
        )

    def test_unknown_denominator_never_emits_percentage(self) -> None:
        self.assertEqual(validate_profile(self.profile), [])

    def test_measured_denominator_requires_provenance_and_comparability(self) -> None:
        profile = copy.deepcopy(self.profile)
        profile["universe"].update({
            "denominator_status": "measured",
            "denominator_count": 100,
            "denominator_source": None,
            "denominator_method": None,
            "comparable": False
        })
        profile["observation"].update({
            "capture_status": "complete",
            "record_count": 50,
            "unique_record_count": 50
        })
        profile["coverage"].update({"status": "incomplete", "percentage": 50.0})
        errors = validate_profile(profile)
        self.assertTrue(any("denominator_source, denominator_method, and denominator_observed_at" in error for error in errors))
        self.assertTrue(any("explicitly be comparable" in error for error in errors))
        self.assertTrue(any("measured, comparable denominator" in error for error in errors))

    def test_valid_measured_coverage_reconciles(self) -> None:
        profile = copy.deepcopy(self.profile)
        profile["universe"].update({
            "denominator_status": "measured",
            "denominator_count": 100,
            "denominator_source": "agency published total",
            "denominator_method": "same layer, same filters, same date",
            "denominator_observed_at": "2026-12-28T00:00:00Z",
            "comparable": True
        })
        profile["observation"].update({
            "capture_id": "capture-001",
            "capture_status": "complete",
            "captured_at": "2026-12-28T00:00:00Z",
            "record_count": 40,
            "unique_record_count": 40,
            "lineage_reference": "capture-ledger:capture-001"
        })
        profile["coverage"].update({"status": "incomplete", "percentage": 40.0})
        self.assertEqual(validate_profile(profile), [])

    def test_percentage_must_reconcile_to_unique_records(self) -> None:
        profile = copy.deepcopy(self.profile)
        profile["universe"].update({
            "denominator_status": "measured",
            "denominator_count": 100,
            "denominator_source": "agency published total",
            "denominator_method": "same layer, same filters, same date",
            "denominator_observed_at": "2026-12-28T00:00:00Z",
            "comparable": True
        })
        profile["observation"].update({
            "capture_id": "capture-001",
            "capture_status": "complete",
            "captured_at": "2026-12-28T00:00:00Z",
            "record_count": 40,
            "unique_record_count": 40,
            "lineage_reference": "capture-ledger:capture-001"
        })
        profile["coverage"].update({"status": "incomplete", "percentage": 99.0})
        self.assertIn(
            "coverage percentage does not match unique_record_count / denominator_count",
            validate_profile(profile)
        )

    def test_partial_capture_cannot_claim_percent_or_complete(self) -> None:
        profile = copy.deepcopy(self.profile)
        profile["observation"]["capture_status"] = "incomplete"
        profile["coverage"].update({"status": "complete", "percentage": 100.0})
        errors = validate_profile(profile)
        self.assertTrue(any("cannot produce complete coverage" in error for error in errors))
        self.assertTrue(any("cannot claim a coverage percentage" in error for error in errors))

    def test_stale_and_inaccessible_states_are_preserved(self) -> None:
        for state in ("stale", "inaccessible"):
            profile = copy.deepcopy(self.profile)
            profile["observation"]["capture_status"] = state
            profile["coverage"]["status"] = state
            self.assertEqual(validate_profile(profile), [])

    def test_unique_count_cannot_exceed_total_count(self) -> None:
        profile = copy.deepcopy(self.profile)
        profile["observation"]["record_count"] = 2
        profile["observation"]["unique_record_count"] = 3
        self.assertIn("unique_record_count cannot exceed record_count", validate_profile(profile))


if __name__ == "__main__":
    unittest.main()
