"""Section 6.2.6 infrastructure failure / recovery tests (2026-12-31).

Simulated faults only: temp dirs, monkeypatched I/O, synthetic signed
fixtures (imported from test_governance_activation).  No network, no
live infrastructure.  Every scenario asserts fail-closed behavior: no
tally reaches ``ok``/valid under fault, and authenticated human
authority is unaffected by AI-side or audit-store outages.

Live drills these tests deliberately do NOT claim: real orchestrator
crash reconciliation, real connector/CI outage handling, real
credential-compromise containment, and anchor custody.  Those remain
operational prerequisites recorded in docs/governance-activation.md.
"""
import copy
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from governance import (  # noqa: E402
    append_history, history_anchor, registry_hash, tally, verify_history,
)
from test_governance_activation import (  # noqa: E402
    HUMAN_ID, make_decision, make_registry, pos, reasons,
    verification_for,
)

NOW = datetime(2026, 12, 16, 13, 0, tzinfo=timezone.utc)
CHIEFS = ["zqm.chief.staff", "zqm.chief.operations",
          "zqm.chief.information"]
DISPOSITION = {"decision": "approve", "decided_at": "2026-12-16T12:30:00Z",
               "rationale": "Human decision."}


def quorum_positions():
    return [pos(cid) for cid in CHIEFS]


def entry(decision_id="decision-001", event_type="tally", **extra):
    record = {"decision_id": decision_id, "event_type": event_type}
    record.update(extra)
    return record


class FailureRecoveryBase(unittest.TestCase):
    def setUp(self):
        self.registry = make_registry()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.history = Path(self.tmp.name) / "history.jsonl"

    def assert_not_ok(self, result):
        self.assertNotEqual(result["status"], "ok")
        self.assertEqual(result["recommendation"], "none")

    def seed_history(self, count=3):
        for i in range(count):
            append_history(self.history,
                           entry(f"decision-{i:03d}", note=f"entry {i}"))
        return history_anchor(self.history)


class RegistryPolicyFailureTests(FailureRecoveryBase):
    def test_registry_policy_mismatch_and_stale_cache_fail_closed(self):
        decision = make_decision(quorum_positions())
        # Policy version drift between decision and registry.
        drifted = copy.deepcopy(self.registry)
        drifted["policy_version"] = "2026-12-17"
        result = tally(decision, drifted, now=NOW)
        self.assert_not_ok(result)
        # Stale-cache hash: decision pinned to another registry snapshot.
        stale = make_decision(quorum_positions(),
                              registry_hash="0" * 64)
        result = tally(stale, self.registry, now=NOW)
        self.assertEqual(result["status"], "stale_registry_cache")
        self.assert_not_ok(result)
        # Caller-supplied pin overrides a matching decision pin.
        result = tally(decision, self.registry,
                       expected_registry_hash="f" * 64, now=NOW)
        self.assert_not_ok(result)

    def test_restored_registry_rollback_rejects_newer_decision_pin(self):
        # Backup = current registry; live registry then changes (a
        # participant suspended).  Rolling back to the backup must not
        # let a decision opened against the newer snapshot tally.
        backup = copy.deepcopy(self.registry)
        newer = copy.deepcopy(self.registry)
        for participant in newer["participants"]:
            if participant["canonical_id"] == "zqm.chief.staff":
                participant.update(status="suspended",
                                   eligible_to_vote=False,
                                   weight_class="none", approval=None)
        decision = make_decision(quorum_positions(),
                                 registry_hash=registry_hash(newer))
        result = tally(decision, backup, now=NOW)
        self.assertEqual(result["status"], "stale_registry_cache")
        self.assert_not_ok(result)


class AuditStoreOutageTests(FailureRecoveryBase):
    def test_missing_history_verify_and_anchor_fail_closed(self):
        self.assertTrue(verify_history(self.history))
        with self.assertRaises(ValueError):
            history_anchor(self.history)

    def test_unwritable_store_append_raises_and_records_nothing(self):
        anchor = self.seed_history(1)
        before = self.history.read_bytes()
        with mock.patch.object(Path, "open",
                               side_effect=OSError("read-only store")):
            with self.assertRaises(OSError):
                append_history(self.history, entry("decision-009"))
        self.assertEqual(self.history.read_bytes(), before)
        self.assertEqual(verify_history(
            self.history, expected_head_hash=anchor["head_hash"],
            expected_count=anchor["count"]), [])

    def test_full_disk_mid_write_rolls_back_partial_line(self):
        anchor = self.seed_history(2)
        before = self.history.read_bytes()
        real_open = Path.open

        class FullDisk:
            def __init__(self, handle):
                self._handle = handle

            def write(self, text):
                self._handle.write(text[:20])  # partial line lands
                self._handle.flush()
                raise OSError("No space left on device")

            def flush(self):
                self._handle.flush()

            def fileno(self):
                return self._handle.fileno()

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self._handle.close()
                return False

        def flaky_open(path_self, *args, **kwargs):
            handle = real_open(path_self, *args, **kwargs)
            if path_self == self.history and args and "a" in args[0]:
                return FullDisk(handle)
            return handle

        with mock.patch.object(Path, "open", flaky_open):
            with self.assertRaises(OSError):
                append_history(self.history, entry("decision-009"))
        # Partial write must be rolled back: store intact at anchor,
        # and a retry after the outage succeeds exactly once.
        self.assertEqual(self.history.read_bytes(), before)
        self.assertEqual(verify_history(
            self.history, expected_head_hash=anchor["head_hash"],
            expected_count=anchor["count"]), [])
        append_history(self.history, entry("decision-009"))
        self.assertEqual(verify_history(self.history), [])
        with self.assertRaises(ValueError):  # idempotent retry refused
            append_history(self.history, entry("decision-009"))

    def test_crash_mid_append_partial_line_detected_and_refused(self):
        anchor = self.seed_history(2)
        with self.history.open("a", encoding="utf-8") as handle:
            handle.write('{"seq": 3, "prev_ha')  # crash mid-append
        self.assertTrue(verify_history(self.history))
        with self.assertRaises(ValueError):
            append_history(self.history, entry("decision-009"))
        # Recovery: restore from backup taken at the anchor.
        lines = self.history.read_text(encoding="utf-8").splitlines()
        self.history.write_text("\n".join(lines[:anchor["count"]]) + "\n",
                                encoding="utf-8")
        self.assertEqual(verify_history(
            self.history, expected_head_hash=anchor["head_hash"],
            expected_count=anchor["count"]), [])
        append_history(self.history, entry("decision-009"),
                       expected_head_hash=anchor["head_hash"],
                       expected_count=anchor["count"])
        self.assertEqual(verify_history(self.history), [])


class HistoryIntegrityRecoveryTests(FailureRecoveryBase):
    def test_truncation_fork_rewrite_detected_against_anchor(self):
        anchor = self.seed_history(3)
        original = self.history.read_bytes()
        lines = original.decode().splitlines()
        # Tail truncation.
        self.history.write_text("\n".join(lines[:2]) + "\n")
        self.assertTrue(verify_history(
            self.history, expected_head_hash=anchor["head_hash"],
            expected_count=anchor["count"]))
        with self.assertRaises(ValueError):
            append_history(self.history, entry("decision-009"),
                           expected_head_hash=anchor["head_hash"],
                           expected_count=anchor["count"])
        # Fork: divergent history with same length, different content.
        fork = Path(self.tmp.name) / "fork.jsonl"
        for i in range(3):
            append_history(fork, entry(f"decision-{i:03d}",
                                       note=f"forked {i}"))
        self.assertTrue(verify_history(
            fork, expected_head_hash=anchor["head_hash"],
            expected_count=anchor["count"]))
        # Wholesale rewrite (self-consistent chain) still detected.
        self.assertEqual(verify_history(fork), [])  # chain alone passes
        # Backup restore returns to the anchored state.
        self.history.write_bytes(original)
        self.assertEqual(verify_history(
            self.history, expected_head_hash=anchor["head_hash"],
            expected_count=anchor["count"]), [])

    def test_backup_restore_registry_and_history_then_rollback(self):
        anchor = self.seed_history(2)
        backup_dir = Path(self.tmp.name) / "backup"
        backup_dir.mkdir()
        shutil.copyfile(self.history, backup_dir / "history.jsonl")
        (backup_dir / "registry.json").write_text(
            json.dumps(self.registry), encoding="utf-8")
        # Disaster: history corrupted, registry file lost.
        self.history.write_text("corrupted\n", encoding="utf-8")
        self.assertTrue(verify_history(self.history))
        # Restore both from backup; verify against the held anchor.
        shutil.copyfile(backup_dir / "history.jsonl", self.history)
        restored_registry = json.loads(
            (backup_dir / "registry.json").read_text(encoding="utf-8"))
        self.assertEqual(verify_history(
            self.history, expected_head_hash=anchor["head_hash"],
            expected_count=anchor["count"]), [])
        result = tally(make_decision(quorum_positions()),
                       restored_registry, now=NOW)
        self.assertEqual(result["status"], "ok")  # healthy again
        # Rollback to the prior anchor after a later append: the
        # anchored state is recoverable and later entries are visibly
        # absent (count mismatch against the newer anchor).
        append_history(self.history, entry("decision-100"))
        newer_anchor = history_anchor(self.history)
        shutil.copyfile(backup_dir / "history.jsonl", self.history)
        self.assertTrue(verify_history(
            self.history, expected_head_hash=newer_anchor["head_hash"],
            expected_count=newer_anchor["count"]))

    def test_concurrent_append_contention_no_fork_no_loss(self):
        self.seed_history(1)
        errors = []

        def worker(index):
            try:
                append_history(self.history,
                               entry(f"decision-c{index:02d}"))
            except Exception as exc:  # noqa: BLE001 - collected below
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,))
                   for i in range(8)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
        self.assertEqual(errors, [])
        self.assertEqual(verify_history(self.history), [])
        self.assertEqual(history_anchor(self.history)["count"], 9)


class PartialOutageHumanAuthorityTests(FailureRecoveryBase):
    def test_human_override_under_partial_outage(self):
        # Two of three Chief offices unavailable: no quorum, no valid
        # recommendation -- but the authenticated human disposition is
        # still accepted and recorded as deciding without one.
        decision = make_decision([pos(CHIEFS[0])],
                                 disposition=dict(DISPOSITION))
        result = tally(decision, self.registry, now=NOW)
        self.assert_not_ok(result)
        self.assertTrue(result["human"]["disposition_authenticated"])
        self.assertEqual(result["human"]["disposition"], "approve")
        self.assertTrue(result["human"]["decided_without_recommendation"])
        self.assertEqual(sorted(result["missing_chief_offices"]),
                         sorted(CHIEFS[1:]))

    def test_human_authority_unaffected_by_audit_store_outage(self):
        # Tally/disposition validity does not depend on the store; a
        # store outage blocks recording, never the human decision,
        # and must surface as an error rather than a silent record.
        decision = make_decision(quorum_positions(),
                                 disposition=dict(DISPOSITION))
        result = tally(decision, self.registry, now=NOW)
        self.assertEqual(result["status"], "ok")
        self.assertTrue(result["human"]["disposition_authenticated"])
        with mock.patch.object(Path, "open",
                               side_effect=OSError("store down")):
            with self.assertRaises(OSError):
                append_history(self.history,
                               entry(event_type="human_disposition"))

    def test_participant_faults_mid_decision(self):
        # Duplicated + stale + suspended + unavailable in one decision:
        # only the clean substantive positions count; quorum fails
        # closed rather than borrowing weight.
        positions = [
            pos(CHIEFS[0]),
            pos(CHIEFS[0]),  # duplicate retry
            pos(CHIEFS[1], policy_version="2026-01-01"),  # stale
            pos("zqm.agent.suspended"),
            # CHIEFS[2] unavailable: absent entirely.
        ]
        result = tally(make_decision(positions), self.registry, now=NOW)
        self.assert_not_ok(result)
        self.assertEqual(result["quorum"]["eligible_ai_identities"], 1)
        self.assertIn("zqm.chief.information",
                      result["missing_chief_offices"])


class ConnectorOrchestratorOutageTests(FailureRecoveryBase):
    def test_evidence_source_outage_invalidates_dependents(self):
        # Connector outage withdraws the evidence packet every
        # position depends on: no partial tally presented as valid.
        decision = make_decision(quorum_positions(),
                                 withdrawn_evidence_refs=["evidence-1"])
        result = tally(decision, self.registry, now=NOW)
        self.assert_not_ok(result)
        self.assertEqual(reasons(result), ["evidence_withdrawn"] * 3)

    def test_attestation_source_outage_fails_closed(self):
        # Identity/attestation service down: positions arrive
        # unattested and must not count on claimed identity alone.
        positions = [pos(cid, sign=False) for cid in CHIEFS]
        result = tally(make_decision(positions), self.registry, now=NOW)
        self.assert_not_ok(result)
        self.assertEqual(reasons(result),
                         ["unauthenticated_position"] * 3)

    def test_schema_drift_and_rate_limit_flood_fail_closed(self):
        drifted = quorum_positions()
        drifted[0] = pos(CHIEFS[0], connector_schema_v2={"x": 1})
        result = tally(make_decision(drifted), self.registry, now=NOW)
        self.assert_not_ok(result)  # drifted position excluded, no quorum
        flood = [pos(CHIEFS[0]) for _ in range(201)]
        result = tally(make_decision(flood), self.registry, now=NOW)
        self.assertEqual(result["status"], "invalid_decision")
        self.assert_not_ok(result)

    def test_orchestrator_crash_idempotent_retry(self):
        # Crash after tally, before recording: recomputation is
        # bit-identical, and recording the same event twice is
        # refused as a replay instead of double-recording.
        decision = make_decision(quorum_positions(),
                                 disposition=dict(DISPOSITION))
        first = tally(decision, self.registry, now=NOW)
        second = tally(copy.deepcopy(decision), self.registry, now=NOW)
        self.assertEqual(first, second)
        append_history(self.history, entry(event_type="tally_recorded",
                                           status=first["status"]))
        with self.assertRaises(ValueError):
            append_history(self.history,
                           entry(event_type="tally_recorded",
                                 status=first["status"]))
        self.assertEqual(history_anchor(self.history)["count"], 1)


class CompromiseContainmentTests(FailureRecoveryBase):
    def _registry_with(self, canonical_id, **changes):
        registry = copy.deepcopy(self.registry)
        for participant in registry["participants"]:
            if participant["canonical_id"] == canonical_id:
                participant.update(changes)
        return registry

    def test_suspended_identity_contained_others_unaffected(self):
        # Containment = suspend AND revoke verification material;
        # a non-approved participant still declaring keys makes the
        # whole registry invalid (fail-closed).
        registry = self._registry_with(
            CHIEFS[0], status="suspended", eligible_to_vote=False,
            weight_class="none", approval=None,
            verification={"method": "none", "key_id": None,
                          "public_key_hex": None})
        decision = make_decision(
            quorum_positions() + [pos("zqm.agent.alpha")],
            registry_hash=registry_hash(registry))
        result = tally(decision, registry, now=NOW)
        self.assertIn("participant_suspended", reasons(result))
        counted = {c["canonical_id"]
                   for c in result["counted_positions"]}
        self.assertNotIn(CHIEFS[0], counted)
        self.assertEqual(result["status"], "ok")  # remaining quorum

    def test_rotated_verification_material_rejects_old_key(self):
        # Rotation: registry now declares different material for the
        # office; attestations from the compromised/old key fail.
        rotated = self._registry_with(
            CHIEFS[0],
            verification=verification_for("zqm.agent.beta"))
        decision = make_decision(quorum_positions(),
                                 registry_hash=registry_hash(rotated))
        result = tally(decision, rotated, now=NOW)
        self.assert_not_ok(result)
        self.assertIn("unauthenticated_position", reasons(result))

    def test_revoked_verification_material_rejects_forgery(self):
        revoked = self._registry_with(
            CHIEFS[0],
            verification={"method": "none", "key_id": None,
                          "public_key_hex": None})
        decision = make_decision(quorum_positions(),
                                 registry_hash=registry_hash(revoked))
        result = tally(decision, revoked, now=NOW)
        self.assert_not_ok(result)
        self.assertIn("unauthenticated_position", reasons(result))

    def test_forged_human_disposition_after_revocation_rejected(self):
        revoked = self._registry_with(
            HUMAN_ID,
            verification={"method": "none", "key_id": None,
                          "public_key_hex": None})
        decision = make_decision(quorum_positions(),
                                 disposition=dict(DISPOSITION),
                                 registry_hash=registry_hash(revoked))
        result = tally(decision, revoked, now=NOW)
        self.assertFalse(result["human"]["disposition_authenticated"])
        self.assertIsNone(result["human"]["disposition"])
        self.assertIn("unauthenticated_human_disposition",
                      result["flags"])


class ClockSkewTests(FailureRecoveryBase):
    def test_future_timestamps_beyond_skew_excluded(self):
        positions = quorum_positions()
        positions[0] = pos(CHIEFS[0], at="2026-12-16T13:06:00Z")
        result = tally(make_decision(positions), self.registry, now=NOW)
        self.assert_not_ok(result)
        self.assertIn("submitted_in_future", reasons(result))

    def test_within_skew_window_accepted(self):
        positions = quorum_positions()
        positions[0] = pos(CHIEFS[0], at="2026-12-16T13:04:00Z")
        result = tally(make_decision(positions), self.registry, now=NOW)
        self.assertEqual(result["status"], "ok")

    def test_future_human_disposition_not_accepted(self):
        disposition = dict(DISPOSITION,
                           decided_at="2026-12-16T14:00:00Z")
        decision = make_decision(quorum_positions(),
                                 disposition=disposition)
        result = tally(decision, self.registry, now=NOW)
        self.assertFalse(result["human"]["disposition_authenticated"])
        self.assertIsNone(result["human"]["disposition"])


if __name__ == "__main__":
    unittest.main()
