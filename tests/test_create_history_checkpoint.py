from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
except ImportError:
    serialization = None
    Ed25519PrivateKey = None

from unittest.mock import patch

from scripts.create_history_checkpoint import create_checkpoint as _create_checkpoint
from scripts.release_history import append_entry, load_entries
from scripts.sign_release_attestation import public_key_id
from scripts.verify_history_checkpoint import verify_checkpoint as _verify_checkpoint


def _mock_history_result(history_path):
    entries, errors = load_entries(history_path)
    hashes = [entry["entry_sha256"] for entry in entries]
    if not entries and not errors:
        errors = ["history is empty; complete-history verification requires at least one entry"]
    return errors, {
        "complete": not errors and bool(entries),
        "sequence": len(entries),
        "entry_sha256": hashes[-1] if hashes else None,
        "entry_hashes": hashes,
        "trusted_signer_key_ids": ["ed25519-sha256:" + "f" * 64],
    }


def create_checkpoint(history_path, private_key_path, output_path, **kwargs):
    errors, summary = _mock_history_result(history_path)
    with patch("scripts.create_history_checkpoint.verify_release_history", return_value=(errors, summary)):
        return _create_checkpoint(
            history_path, private_key_path, output_path,
            attestation_dir=history_path.parent,
            trust_registry_path=history_path.parent / "synthetic-trust-registry.json",
            **kwargs,
        )


def verify_checkpoint(history_path, checkpoint_path, public_key_path, **kwargs):
    errors, summary = _mock_history_result(history_path)
    with patch("scripts.verify_history_checkpoint.verify_release_history", return_value=(errors, summary)):
        return _verify_checkpoint(
            history_path, checkpoint_path, public_key_path,
            attestation_dir=history_path.parent,
            trust_registry_path=history_path.parent / "synthetic-trust-registry.json",
            **kwargs,
        )


@unittest.skipIf(Ed25519PrivateKey is None, "optional cryptography dependency is not installed")
class CreateHistoryCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.history = self.root / "history.jsonl"
        self.attestation = self.root / "attestation.json"
        self.attestation.write_text('{"synthetic":true}\n', encoding="utf-8")
        self.private = Ed25519PrivateKey.generate()
        self.private_path = self.root / "anchor-private.pem"
        self.private_path.write_bytes(self.private.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))
        self.public_path = self.root / "anchor-public.pem"
        self.public_path.write_bytes(self.private.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ))
        self.output = self.root / "checkpoint.json"
        self.now = datetime(2026, 10, 26, 12, 0, tzinfo=timezone.utc)

    def test_create_and_verify_checkpoint(self):
        self.assertEqual(append_entry(self.history, self.attestation), [])
        self.assertEqual(create_checkpoint(
            self.history, self.private_path, self.output,
            history_id="test-history", issuer="test-anchor", issued_at=self.now,
        ), [])
        self.assertEqual(verify_checkpoint(
            self.history, self.output, self.public_path,
            now=self.now, expected_history_id="test-history",
        ), [])

    def test_checkpoint_creation_blocks_when_any_attestation_is_untrusted(self):
        self.assertEqual(append_entry(self.history, self.attestation), [])
        with patch("scripts.create_history_checkpoint.verify_release_history", return_value=(
            ["entry 1: signer key is revoked"],
            {"complete": False, "sequence": 0, "entry_sha256": None, "entry_hashes": []},
        )):
            errors = _create_checkpoint(
                self.history, self.private_path, self.output,
                history_id="test-history", issuer="test-anchor",
                attestation_dir=self.root,
                trust_registry_path=self.root / "trust-registry.json",
                issued_at=self.now,
            )
        self.assertTrue(any("complete trusted history verification failed" in error for error in errors))
        self.assertFalse(self.output.exists())

    def test_checkpoint_signer_must_differ_from_release_attestation_signer(self):
        self.assertEqual(append_entry(self.history, self.attestation), [])
        entries, errors = load_entries(self.history)
        self.assertEqual(errors, [])
        signer_id = public_key_id(self.private.public_key())
        with patch("scripts.create_history_checkpoint.verify_release_history", return_value=(
            [],
            {
                "complete": True,
                "sequence": len(entries),
                "entry_sha256": entries[-1]["entry_sha256"],
                "entry_hashes": [entry["entry_sha256"] for entry in entries],
                "trusted_signer_key_ids": [signer_id],
            },
        )):
            errors = _create_checkpoint(
                self.history, self.private_path, self.output,
                history_id="test-history", issuer="test-anchor",
                attestation_dir=self.root,
                trust_registry_path=self.root / "trust-registry.json",
                issued_at=self.now,
            )
        self.assertTrue(any("must be separate" in error for error in errors), errors)
        self.assertFalse(self.output.exists())

    def test_empty_history_is_rejected(self):
        errors = create_checkpoint(
            self.history, self.private_path, self.output,
            history_id="test-history", issuer="test-anchor", issued_at=self.now,
        )
        self.assertTrue(any("complete trusted history verification failed" in error for error in errors))
        self.assertFalse(self.output.exists())

    def test_existing_checkpoint_is_never_overwritten(self):
        self.assertEqual(append_entry(self.history, self.attestation), [])
        self.output.write_text('{"existing":true}\n', encoding="utf-8")
        errors = create_checkpoint(
            self.history, self.private_path, self.output,
            history_id="test-history", issuer="test-anchor", issued_at=self.now,
        )
        self.assertTrue(any("refusing to overwrite" in error for error in errors))
        self.assertEqual(self.output.read_text(encoding="utf-8"), '{"existing":true}\n')

    def test_invalid_history_is_rejected(self):
        self.assertEqual(append_entry(self.history, self.attestation), [])
        self.history.write_text('{"broken":true}\n', encoding="utf-8")
        errors = create_checkpoint(
            self.history, self.private_path, self.output,
            history_id="test-history", issuer="test-anchor", issued_at=self.now,
        )
        self.assertTrue(any("complete trusted history verification failed" in error for error in errors))
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
