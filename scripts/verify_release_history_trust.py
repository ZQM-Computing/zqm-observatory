#!/usr/bin/env python3
"""Verify every release-history attestation against an explicit trusted-key registry.

The registry and its public keys must be provisioned outside the writable
history/evidence directory. This verifier is offline and makes no network calls.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import stat
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
except ImportError:  # pragma: no cover - CLI reports a useful error
    serialization = None
    Ed25519PublicKey = None

try:
    from scripts.release_history import load_entries, sha256_bytes
    from scripts.sign_release_attestation import public_key_id, verify as verify_attestation
    from scripts.strict_json import loads_strict
except ModuleNotFoundError:
    from release_history import load_entries, sha256_bytes
    from sign_release_attestation import public_key_id, verify as verify_attestation
    from strict_json import loads_strict


REGISTRY_TYPE = "zqm_observatory_trusted_attesters"
REGISTRY_FIELDS = {"schema_version", "registry_type", "keys"}
KEY_FIELDS = {
    "key_id", "issuer", "public_key_file", "attestation_types",
    "history_ids", "valid_from", "valid_until", "status", "revoked_at",
}
ALLOWED_STATUSES = {"active", "retired", "revoked"}
ATTESTATION_TYPE = "zqm_observatory_release_evidence_signature"
MAX_ARTIFACT_COUNT = 32
MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MAX_TOTAL_ARTIFACT_BYTES = 1024 * 1024 * 1024


def _safe_basename(value: object) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", value):
        return False
    if value.endswith("."):
        return False
    reserved = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    return value.split(".", 1)[0].upper() not in reserved


def _parse_time(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _is_link_or_reparse(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    attributes = getattr(info, "st_file_attributes", 0)
    return bool(reparse_flag and attributes & reparse_flag)


def _open_directory(path: Path, label: str) -> tuple[int | Path | None, list[str]]:
    """Open a trusted root; use directory descriptors where the platform supports them."""
    try:
        if _is_link_or_reparse(path.lstat()):
            return None, [f"{label} directory must not be a symlink or reparse point"]
    except OSError as exc:
        return None, [f"{label} directory cannot be inspected safely: {exc}"]
    try:
        resolved = path.resolve(strict=True)
        if not resolved.is_dir():
            return None, [f"{label} path must be a directory"]
        if os.open in getattr(os, "supports_dir_fd", set()) and hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW"):
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            fd = os.open(resolved, flags)
            if not stat.S_ISDIR(os.fstat(fd).st_mode):
                os.close(fd)
                return None, [f"{label} path must be a directory"]
            return fd, []
        # Windows and other platforms without dir_fd/O_NOFOLLOW use the resolved
        # root path plus lstat/fstat identity checks in the child-file helpers.
        return resolved, []
    except (OSError, RuntimeError) as exc:
        return None, [f"{label} directory cannot be opened safely: {exc}"]


def _open_child(directory: int | Path, filename: str) -> int:
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW") and isinstance(directory, int):
        flags |= os.O_NOFOLLOW
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    if isinstance(directory, int):
        return os.open(filename, flags, dir_fd=directory)
    root = directory.resolve(strict=True)
    candidate = root / filename
    before_path = candidate.lstat()
    if _is_link_or_reparse(before_path):
        raise OSError("symlinked file is not permitted")
    fd = os.open(candidate, flags)
    try:
        opened = os.fstat(fd)
        after_path = candidate.lstat()
        if _is_link_or_reparse(after_path):
            raise OSError("file became a symlink while opening")
        if (opened.st_dev, opened.st_ino) != (after_path.st_dev, after_path.st_ino):
            raise OSError("file identity changed while opening")
        if candidate.resolve(strict=True).parent != root or directory.resolve(strict=True) != root:
            raise OSError("file path escaped its configured directory")
        return fd
    except Exception:
        os.close(fd)
        raise


def _close_directory(directory: int | Path) -> None:
    if isinstance(directory, int):
        os.close(directory)


def _read_at(directory_fd: int | Path, filename: object, label: str, *, max_bytes: int = 16 * 1024 * 1024) -> tuple[bytes | None, list[str]]:
    if not _safe_basename(filename):
        return None, [f"{label} filename is unsafe"]
    try:
        fd = _open_child(directory_fd, filename)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                return None, [f"{label} must be a regular file"]
            if info.st_size > max_bytes:
                return None, [f"{label} exceeds the {max_bytes}-byte read limit"]
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(fd, 1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    return None, [f"{label} exceeds the {max_bytes}-byte read limit"]
                chunks.append(chunk)
            after = os.fstat(fd)
            if (info.st_size, info.st_mtime_ns, info.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                return None, [f"{label} changed while being read"]
            return b"".join(chunks), []
        finally:
            os.close(fd)
    except (OSError, RuntimeError) as exc:
        return None, [f"{label} cannot be read safely: {exc}"]


def _copy_at(directory_fd: int | Path, filename: object, destination: Path, label: str, *, max_bytes: int = MAX_ARTIFACT_BYTES) -> list[str]:
    """Copy a potentially large evidence artifact from a checked file descriptor."""
    if not _safe_basename(filename):
        return [f"{label} filename is unsafe"]
    try:
        fd = _open_child(directory_fd, filename)
        try:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                return [f"{label} must be a regular file"]
            if before.st_size > max_bytes:
                return [f"{label} exceeds the {max_bytes}-byte snapshot limit"]
            with os.fdopen(fd, "rb", closefd=False) as source, destination.open("xb") as target:
                shutil.copyfileobj(source, target, length=1024 * 1024)
                target.flush()
                os.fsync(target.fileno())
            after = os.fstat(fd)
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                destination.unlink(missing_ok=True)
                return [f"{label} changed while being snapshotted"]
            if destination.stat().st_size != before.st_size:
                destination.unlink(missing_ok=True)
                return [f"{label} snapshot size does not match the opened file"]
            return []
        finally:
            os.close(fd)
    except FileExistsError:
        return [f"{label} snapshot destination already exists"]
    except (OSError, RuntimeError) as exc:
        try:
            destination.unlink(missing_ok=True)
        except OSError:
            pass
        return [f"{label} cannot be snapshotted safely: {exc}"]


def _parse_json_bytes(data: bytes, label: str) -> tuple[Any | None, list[str]]:
    try:
        return loads_strict(data.decode("utf-8")), []
    except (UnicodeError, ValueError) as exc:
        return None, [f"{label} is not valid strict UTF-8 JSON: {exc}"]


def _load_registry(registry_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, bytes], list[str]]:
    errors: list[str] = []
    root_fd, open_errors = _open_directory(registry_path.parent, "trust registry")
    errors.extend(open_errors)
    if root_fd is None:
        return {}, {}, errors
    try:
        raw, read_errors = _read_at(root_fd, registry_path.name, "trust registry", max_bytes=4 * 1024 * 1024)
        errors.extend(read_errors)
        if raw is None:
            return {}, {}, errors
        registry, parse_errors = _parse_json_bytes(raw, "trust registry")
        errors.extend(parse_errors)
        if not isinstance(registry, dict):
            errors.append("trust registry must be a JSON object")
            return {}, {}, errors
        if set(registry) != REGISTRY_FIELDS:
            errors.append("trust registry fields do not match the version-1 schema")
            return {}, {}, errors
        if type(registry.get("schema_version")) is not int or registry["schema_version"] != 1:
            errors.append("trust registry schema_version must be integer 1")
        if registry.get("registry_type") != REGISTRY_TYPE:
            errors.append("trust registry type is invalid")
        keys = registry.get("keys")
        if not isinstance(keys, list) or not keys:
            errors.append("trust registry keys must be a non-empty array")
            return {}, {}, errors
        records: dict[str, dict[str, Any]] = {}
        public_keys: dict[str, bytes] = {}
        for index, record in enumerate(keys, 1):
            label = f"trust registry key {index}"
            if not isinstance(record, dict) or set(record) != KEY_FIELDS:
                errors.append(f"{label} fields do not match the version-1 schema")
                continue
            key_id = record.get("key_id")
            if not isinstance(key_id, str) or not key_id.startswith("ed25519-sha256:") or len(key_id) != len("ed25519-sha256:") + 64 or any(ch not in "0123456789abcdef" for ch in key_id.split(":", 1)[1]):
                errors.append(f"{label} key_id is malformed")
                continue
            if key_id in records:
                errors.append(f"{label} duplicates key_id")
                continue
            issuer = record.get("issuer")
            if not isinstance(issuer, str) or not issuer.strip():
                errors.append(f"{label} issuer must be non-empty")
            if not _safe_basename(record.get("public_key_file")):
                errors.append(f"{label} public_key_file must be a single safe filename")
                continue
            attestation_types = record.get("attestation_types")
            history_ids = record.get("history_ids")
            if not isinstance(attestation_types, list) or not attestation_types or not all(isinstance(x, str) and x.strip() for x in attestation_types) or len(set(attestation_types)) != len(attestation_types) or any(x != ATTESTATION_TYPE for x in attestation_types):
                errors.append(f"{label} attestation_types must contain only supported version-1 attestation types")
            if not isinstance(history_ids, list) or not history_ids or not all(isinstance(x, str) and x.strip() for x in history_ids) or len(set(history_ids)) != len(history_ids):
                errors.append(f"{label} history_ids must be a non-empty unique string array")
            status = record.get("status")
            if not isinstance(status, str) or status not in ALLOWED_STATUSES:
                errors.append(f"{label} status must be active, retired, or revoked")
            valid_from = _parse_time(record.get("valid_from"))
            valid_until_value = record.get("valid_until")
            valid_until = None if valid_until_value is None else _parse_time(valid_until_value)
            if valid_from is None:
                errors.append(f"{label} valid_from must be timezone-aware ISO-8601")
            if valid_until_value is not None and valid_until is None:
                errors.append(f"{label} valid_until must be null or timezone-aware ISO-8601")
            if valid_from is not None and valid_until is not None and valid_until <= valid_from:
                errors.append(f"{label} valid_until must be later than valid_from")
            revoked_at_value = record.get("revoked_at")
            revoked_at = None if revoked_at_value is None else _parse_time(revoked_at_value)
            if status == "retired" and valid_until is None:
                errors.append(f"{label} valid_until is required for retired keys")
            if status == "revoked" and revoked_at is None:
                errors.append(f"{label} revoked_at is required for revoked keys")
            if revoked_at is not None and valid_from is not None and revoked_at < valid_from:
                errors.append(f"{label} revoked_at must not predate valid_from")
            if status != "revoked" and revoked_at_value is not None:
                errors.append(f"{label} revoked_at must be null unless status is revoked")
            public_bytes, key_errors = _read_at(root_fd, record.get("public_key_file"), f"{label} public key", max_bytes=64 * 1024)
            errors.extend(key_errors)
            if public_bytes is None:
                continue
            if Ed25519PublicKey is None or serialization is None:
                errors.append("cryptography is required; install requirements-security.txt")
                continue
            try:
                public_key = serialization.load_pem_public_key(public_bytes)
                if not isinstance(public_key, Ed25519PublicKey):
                    raise ValueError("not an Ed25519 public key")
                actual_key_id = public_key_id(public_key)
            except (ValueError, TypeError) as exc:
                errors.append(f"{label} public key is invalid: {exc}")
                continue
            if actual_key_id != key_id:
                errors.append(f"{label} key_id does not match public-key fingerprint")
                continue
            records[key_id] = record
            public_keys[key_id] = public_bytes
        if errors:
            return {}, {}, errors
        return records, public_keys, []
    finally:
        _close_directory(root_fd)


def verify_release_history(
    history_path: Path,
    attestation_dir: Path,
    trust_registry_path: Path,
    *,
    expected_history_id: str,
    now: datetime | None = None,
    max_future_seconds: int = 300,
) -> tuple[list[str], dict[str, Any]]:
    """Verify chain, every attestation, trusted signer, manifest and bundle.

    All referenced files are read through no-follow directory descriptors and
    copied into a private temporary snapshot before cryptographic verification.
    """
    errors: list[str] = []
    summary: dict[str, Any] = {"history_id": expected_history_id, "verified_entries": 0, "sequence": 0, "entry_sha256": None, "entry_hashes": [], "trusted_signer_key_ids": []}
    if Ed25519PublicKey is None or serialization is None:
        return ["cryptography is required; install requirements-security.txt"], summary
    if not isinstance(expected_history_id, str) or not expected_history_id.strip():
        return ["expected_history_id must be a non-empty configured identifier"], summary
    if type(max_future_seconds) is not int or max_future_seconds < 0:
        return ["max_future_seconds must be a non-negative integer"], summary
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        return ["verification clock must be timezone-aware"], summary
    current = current.astimezone(timezone.utc)

    # Snapshot the history bytes once; load_entries then validates the immutable
    # private copy rather than reopening a mutable source path.
    history_parent_fd, parent_errors = _open_directory(history_path.parent, "history")
    errors.extend(parent_errors)
    if history_parent_fd is None:
        return errors, summary
    try:
        history_bytes, read_errors = _read_at(history_parent_fd, history_path.name, "history file", max_bytes=128 * 1024 * 1024)
        errors.extend(read_errors)
    finally:
        _close_directory(history_parent_fd)
    if history_bytes is None:
        return errors, summary

    key_records, public_key_bytes, registry_errors = _load_registry(trust_registry_path)
    errors.extend(registry_errors)
    if errors:
        return errors, summary

    attestation_root_fd, root_errors = _open_directory(attestation_dir, "attestation/evidence")
    errors.extend(root_errors)
    if attestation_root_fd is None:
        return errors, summary

    try:
        with tempfile.TemporaryDirectory(prefix="zqm-history-verify-") as temporary:
            snapshot = Path(temporary)
            snapshot_history = snapshot / "history.jsonl"
            snapshot_history.write_bytes(history_bytes)
            entries, chain_errors = load_entries(snapshot_history)
            errors.extend("history: " + item for item in chain_errors)
            if chain_errors:
                return errors, summary
            if not entries:
                return ["history is empty; complete-history verification requires at least one entry"], summary
            summary["entry_hashes"] = [entry["entry_sha256"] for entry in entries]

            for entry in entries:
                sequence = entry["sequence"]
                attestation_name = entry["attestation_file"]
                attestation_bytes, file_errors = _read_at(attestation_root_fd, attestation_name, f"entry {sequence} attestation", max_bytes=4 * 1024 * 1024)
                errors.extend(file_errors)
                if attestation_bytes is None:
                    continue
                if sha256_bytes(attestation_bytes) != entry["attestation_sha256"]:
                    errors.append(f"entry {sequence}: attestation hash mismatch")
                    continue
                envelope, parse_errors = _parse_json_bytes(attestation_bytes, f"entry {sequence} attestation")
                errors.extend(parse_errors)
                if not isinstance(envelope, dict):
                    errors.append(f"entry {sequence}: attestation envelope must be an object")
                    continue
                payload = envelope.get("payload")
                if not isinstance(payload, dict):
                    errors.append(f"entry {sequence}: attestation payload must be an object")
                    continue
                key_id = payload.get("key_id")
                record = key_records.get(key_id) if isinstance(key_id, str) else None
                if record is None:
                    errors.append(f"entry {sequence}: signer key is not present in the trusted registry")
                    continue
                if record["status"] == "revoked":
                    errors.append(f"entry {sequence}: signer key is revoked")
                    continue
                if payload.get("issuer") != record["issuer"]:
                    errors.append(f"entry {sequence}: attestation issuer does not match trusted registry")
                if payload.get("attestation_type") not in record["attestation_types"]:
                    errors.append(f"entry {sequence}: attestation type is outside trusted key scope")
                if expected_history_id not in record["history_ids"]:
                    errors.append(f"entry {sequence}: history_id is outside trusted key scope")
                issued_at = _parse_time(payload.get("issued_at"))
                if issued_at is None:
                    errors.append(f"entry {sequence}: attestation issued_at must be timezone-aware ISO-8601")
                else:
                    if record["valid_from"] is not None:
                        valid_from = _parse_time(record["valid_from"])
                        if valid_from is not None and issued_at < valid_from:
                            errors.append(f"entry {sequence}: attestation predates trusted key validity")
                    if record["valid_until"] is not None:
                        valid_until = _parse_time(record["valid_until"])
                        if valid_until is not None and issued_at > valid_until:
                            errors.append(f"entry {sequence}: attestation postdates trusted key validity")
                    if (issued_at - current).total_seconds() > max_future_seconds:
                        errors.append(f"entry {sequence}: attestation issued_at is implausibly far in the future")
                if errors:
                    continue

                manifest_name = payload.get("manifest_file")
                reserved_names = {attestation_name.casefold(), "trusted-public-key.pem"}
                if not _safe_basename(manifest_name) or manifest_name.casefold() in reserved_names or attestation_name.casefold() == "trusted-public-key.pem":
                    errors.append(f"entry {sequence}: manifest_file or attestation filename is unsafe or reserved")
                    continue
                manifest_bytes, manifest_errors = _read_at(attestation_root_fd, manifest_name, f"entry {sequence} manifest", max_bytes=16 * 1024 * 1024)
                errors.extend(manifest_errors)
                if manifest_bytes is None:
                    continue
                manifest, manifest_parse_errors = _parse_json_bytes(manifest_bytes, f"entry {sequence} manifest")
                errors.extend(manifest_parse_errors)
                if not isinstance(manifest, dict):
                    errors.append(f"entry {sequence}: manifest must be an object")
                    continue
                artifacts = manifest.get("artifacts")
                if not isinstance(artifacts, dict):
                    errors.append(f"entry {sequence}: manifest artifacts must be an object")
                    continue
                if not artifacts or len(artifacts) > MAX_ARTIFACT_COUNT:
                    errors.append(f"entry {sequence}: manifest artifact count is outside the allowed bound")
                    continue

                snapshot_dir = snapshot / f"entry-{sequence}"
                snapshot_dir.mkdir()
                (snapshot_dir / attestation_name).write_bytes(attestation_bytes)
                (snapshot_dir / manifest_name).write_bytes(manifest_bytes)
                artifact_names: set[str] = set()
                reserved_names = {attestation_name.casefold(), manifest_name.casefold(), "trusted-public-key.pem"}
                artifact_read_failed = False
                total_artifact_bytes = 0
                for role, item in artifacts.items():
                    if not isinstance(item, dict):
                        errors.append(f"entry {sequence}: artifact {role} record is invalid")
                        artifact_read_failed = True
                        continue
                    filename = item.get("bundle_file")
                    if not _safe_basename(filename):
                        errors.append(f"entry {sequence}: artifact {role} filename is unsafe")
                        artifact_read_failed = True
                        continue
                    if filename.casefold() in artifact_names or filename.casefold() in reserved_names:
                        errors.append(f"entry {sequence}: duplicate/colliding evidence filename {filename!r}")
                        artifact_read_failed = True
                        continue
                    artifact_names.add(filename.casefold())
                    artifact_errors = _copy_at(
                        attestation_root_fd, filename, snapshot_dir / filename,
                        f"entry {sequence} artifact {role}",
                    )
                    errors.extend(artifact_errors)
                    if artifact_errors:
                        artifact_read_failed = True
                        continue
                    total_artifact_bytes += (snapshot_dir / filename).stat().st_size
                    if total_artifact_bytes > MAX_TOTAL_ARTIFACT_BYTES:
                        (snapshot_dir / filename).unlink(missing_ok=True)
                        errors.append(f"entry {sequence}: evidence bundle exceeds the total {MAX_TOTAL_ARTIFACT_BYTES}-byte snapshot limit")
                        artifact_read_failed = True
                        break
                if artifact_read_failed:
                    continue
                public_key_path = snapshot_dir / "trusted-public-key.pem"
                public_key_path.write_bytes(public_key_bytes[key_id])
                attestation_path = snapshot_dir / attestation_name
                manifest_path = snapshot_dir / manifest_name
                verification_errors = verify_attestation(attestation_path, public_key_path, manifest_path)
                errors.extend(f"entry {sequence}: {item}" for item in verification_errors)
                if not verification_errors:
                    summary["verified_entries"] += 1
                    if key_id not in summary["trusted_signer_key_ids"]:
                        summary["trusted_signer_key_ids"].append(key_id)
                    summary["sequence"] = sequence
                    summary["entry_sha256"] = entry["entry_sha256"]

            if not errors and summary["verified_entries"] == len(entries):
                summary["complete"] = True
            else:
                summary["complete"] = False
    finally:
        _close_directory(attestation_root_fd)
    return errors, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", required=True, type=Path)
    parser.add_argument("--attestation-dir", required=True, type=Path, help="directory containing attestation, manifest and bundle files")
    parser.add_argument("--trust-registry", required=True, type=Path, help="out-of-band trusted-attester registry JSON")
    parser.add_argument("--history-id", required=True, help="configured stable history identifier")
    args = parser.parse_args()
    errors, summary = verify_release_history(
        args.history, args.attestation_dir, args.trust_registry,
        expected_history_id=args.history_id,
    )
    if errors:
        print("COMPLETE HISTORY VERIFICATION FAILED", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(
        f"Complete release history verified: {summary['verified_entries']} attestations; "
        f"sequence {summary['sequence']}; head {summary['entry_sha256']}."
    )
    print("This verifies trusted signatures and evidence integrity; it does not authorize publication or prove an independent external anchor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
