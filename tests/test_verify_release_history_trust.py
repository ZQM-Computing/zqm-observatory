from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
except ImportError:
    serialization = None
    Ed25519PrivateKey = None

from scripts.release_history import append_entry
from scripts.sign_release_attestation import public_key_id
from scripts.sign_release_attestation import sign
from scripts.verify_release_history_trust import (
    REGISTRY_TYPE,
    verify_release_history,
)


@unittest.skipIf(Ed25519PrivateKey is None, "optional cryptography dependency is not installed")
class CompleteHistoryTrustTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle = self.root / "bundle"
        self.bundle.mkdir()
        self.trust = self.root / "trust"
        self.trust.mkdir()
        self.history = self.bundle / "history.jsonl"
        self.manifest = self.bundle / "manifest.json"
        self.attestation = self.bundle / "attestation.json"
        self.private = Ed25519PrivateKey.generate()
        self.private_path = self.trust / "private.pem"
        self.private_path.write_bytes(self.private.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))
        self.public_path = self.trust / "trusted-key.pem"
        public = self.private.public_key()
        self.public_path.write_bytes(public.public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ))
        self.key_id = public_key_id(public)
        self.history_id = "test-history-01"
        self.now = datetime.now(timezone.utc)
        self._write_bundle_and_attestation()
        self._write_registry()

    def _write_bundle_and_attestation(self):
        policy_bytes = b'{"decision":"blocked"}\n'
        reviews_bytes = b'{"review_type":"synthetic"}\n'
        (self.bundle / "release-policy.json").write_bytes(policy_bytes)
        (self.bundle / "human-reviews.json").write_bytes(reviews_bytes)
        self.manifest.write_text(json.dumps({
            "schema_version": 1,
            "manifest_type": "zqm_observatory_release_evidence",
            "decision": "blocked",
            "publication_authorized_by_manifest": False,
            "artifacts": {
                "release_policy": {
                    "bundle_file": "release-policy.json",
                    "sha256": hashlib.sha256(policy_bytes).hexdigest(),
                },
                "human_reviews": {
                    "bundle_file": "human-reviews.json",
                    "sha256": hashlib.sha256(reviews_bytes).hexdigest(),
                },
            },
        }, sort_keys=True), encoding="utf-8")
        with patch("scripts.sign_release_attestation.verify_manifest", return_value=[]):
            sign(self.manifest, self.private_path, self.attestation, "test-issuer", None)
        self.assertEqual(append_entry(self.history, self.attestation), [])

    def _write_registry(self, *, key_id=None, issuer="test-issuer", status="active",
                        history_ids=None, valid_from="2026-01-01T00:00:00Z",
                        valid_until=None, revoked_at=None, key_file="trusted-key.pem"):
        record = {
            "key_id": key_id or self.key_id,
            "issuer": issuer,
            "public_key_file": key_file,
            "attestation_types": ["zqm_observatory_release_evidence_signature"],
            "history_ids": history_ids or [self.history_id],
            "valid_from": valid_from,
            "valid_until": valid_until,
            "status": status,
            "revoked_at": revoked_at,
        }
        (self.trust / "registry.json").write_text(json.dumps({
            "schema_version": 1,
            "registry_type": REGISTRY_TYPE,
            "keys": [record],
        }, sort_keys=True), encoding="utf-8")

    def _verify(self):
        with patch("scripts.sign_release_attestation.verify_manifest", return_value=[]):
            return verify_release_history(
                self.history, self.bundle, self.trust / "registry.json",
                expected_history_id=self.history_id, now=self.now,
            )

    def test_complete_history_verifies_all_trusted_attestations(self):
        errors, summary = self._verify()
        self.assertEqual(errors, [])
        self.assertTrue(summary["complete"])
        self.assertEqual(summary["verified_entries"], 1)
        self.assertEqual(summary["sequence"], 1)

    def test_unknown_signer_fails_closed(self):
        other = Ed25519PrivateKey.generate().public_key()
        other_id = public_key_id(other)
        other_path = self.trust / "other-key.pem"
        other_path.write_bytes(other.public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ))
        self._write_registry(key_id=other_id, key_file=other_path.name)
        errors, summary = self._verify()
        self.assertTrue(any("not present in the trusted registry" in item for item in errors), errors)
        self.assertFalse(summary.get("complete", False))

    def test_revoked_signer_fails_closed(self):
        self._write_registry(status="revoked", revoked_at="2026-12-14T00:00:00Z")
        errors, _ = self._verify()
        self.assertTrue(any("signer key is revoked" in item for item in errors), errors)

    def test_issuer_scope_mismatch_fails_closed(self):
        self._write_registry(issuer="different-issuer")
        errors, _ = self._verify()
        self.assertTrue(any("issuer does not match" in item for item in errors), errors)

    def test_history_scope_mismatch_fails_closed(self):
        self._write_registry(history_ids=["other-history"])
        errors, _ = self._verify()
        self.assertTrue(any("history_id is outside trusted key scope" in item for item in errors), errors)

    def test_attestation_predating_key_validity_fails_closed(self):
        self._write_registry(valid_from="2099-01-01T00:00:00Z")
        errors, _ = self._verify()
        self.assertTrue(any("predates trusted key validity" in item for item in errors), errors)

    def test_attestation_hash_tampering_fails_closed(self):
        self.attestation.write_text(self.attestation.read_text(encoding="utf-8") + " ", encoding="utf-8")
        errors, _ = self._verify()
        self.assertTrue(any("attestation hash mismatch" in item for item in errors), errors)

    def test_manifest_tampering_fails_signature_binding(self):
        self.manifest.write_text(self.manifest.read_text(encoding="utf-8") + " ", encoding="utf-8")
        errors, _ = self._verify()
        self.assertTrue(any("manifest SHA-256" in item for item in errors), errors)

    def test_symlinked_evidence_artifact_is_rejected(self):
        artifact = self.bundle / "release-policy.json"
        target = self.root / "outside-policy.json"
        target.write_bytes(artifact.read_bytes())
        artifact.unlink()
        try:
            artifact.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation is unavailable on this platform")
        errors, _ = self._verify()
        self.assertTrue(any("must be a regular file" in item or "cannot be snapshotted safely" in item for item in errors), errors)


if __name__ == "__main__":
    unittest.main()
