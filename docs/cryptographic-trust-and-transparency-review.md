# Cryptographic trust and external transparency review

**Status:** Research findings and remediation contract; no external anchor integration deployed  
**Reviewed:** 2026-12-16  
**Scope:** Release-history integrity, signed evidence, trust roots, independent checkpoints, and transparency services

## 1. Executive finding

Observatory has useful local cryptographic building blocks: SHA-256 hash-linked release history, Ed25519 evidence attestations, an Ed25519 checkpoint issuer, an offline checkpoint verifier, and persisted local high-water state. These components are not yet an end-to-end independent trust system.

The principal gap is that the checkpoint issuer and checkpoint verifier validate the hash-linked JSONL chain through `load_entries`, but that function does not read the referenced attestation files, compare their bytes to `attestation_sha256`, verify their Ed25519 signatures, or independently verify their evidence manifests. The separate `scripts/release_history.py verify` command checks the referenced attestation-file hashes. The separate `scripts/sign_release_attestation.py verify` command verifies one attestation against an explicitly supplied public key and manifest. There is no integrated history-wide verifier that applies a configured trusted-key policy and validates every manifest before checkpoint issuance or acceptance.

Consequently, a valid checkpoint currently demonstrates that the checkpoint signer signed a particular chain head under the configured key. It does **not**, by itself, establish that every referenced attestation file is present and byte-valid, that every attestation signature is trusted, or that every evidence bundle is valid. The release gate already instructs reviewers to perform these checks separately; the tooling and the stronger architecture contract need to be reconciled.

## 2. Inspected implementation

| Component | Observed behavior | Boundary |
|---|---|---|
| `scripts/release_history.py` `load_entries` | Strict JSON parsing, sequence/previous-hash checks, entry-hash checks, safe attestation basename and hash-format checks | Does not read referenced attestation bytes |
| `scripts/release_history.py verify` | Reads each referenced attestation and checks its SHA-256 against the history entry | Does not verify Ed25519 signatures or manifests |
| `scripts/sign_release_attestation.py verify` | Verifies a supplied attestation against a supplied public key and manifest; checks signed fields and evidence manifest | One attestation at a time; no history-wide trust-key registry |
| `scripts/create_history_checkpoint.py` | Calls `load_entries`, then signs history ID, sequence, chain-head hash, timestamp, issuer and public-key fingerprint | Does not call the hash-aware history CLI verification or verify each attestation signature/manifest |
| `scripts/verify_history_checkpoint.py` | Verifies Ed25519 checkpoint signature, freshness, configured key fingerprint, history ID, sequence and local chain-head equality; optionally persists a local high-water mark | Calls `load_entries`; does not verify referenced attestation bytes/signatures/manifests |
| `docs/first-product-release-gate.md` | Explicitly tells reviewers to verify each attestation signature separately and verify all referenced attestation hashes | Manual procedure is not enforced by the checkpoint tools |

These are code-path observations from the current `main` branch. No production checkpoint, private key, live anchor, or release-history data was created or submitted during this review.

## 3. Required remediation

### P0 — align checkpoint operations with complete history validation

Introduce one reusable history-verification function and make both checkpoint creation and checkpoint verification call it. It must:

1. Validate the complete JSONL chain.
2. Resolve each attestation basename inside the configured attestation directory; reject symlinks, path traversal, missing files, non-regular files and paths escaping the directory.
3. Hash each referenced file and compare it with the entry's `attestation_sha256`.
4. Return a structured per-entry result and fail closed on any mismatch.
5. Hold a consistent read/lock boundary while the history and attestation set are checked, or verify from an immutable snapshot to avoid time-of-check/time-of-use races.

The existing `release_history.py verify` behavior is a useful starting point, but it must become a reusable function rather than a separate CLI-only loop.

### P0 — verify every attestation against an explicit trust policy

Define a versioned trusted-attester registry containing, at minimum:

- Stable key ID and issuer identity.
- Public-key fingerprint and allowed algorithm.
- Valid-from and valid-until times.
- Status: active, retired, revoked, or compromised.
- Permitted attestation types and repository/product scope.
- Rotation/revocation evidence and an out-of-band trust-root update path.

For every history entry, resolve the signed attestation, its manifest, and the key identity from that trusted registry. Verify the attestation signature, manifest digest, all artifact hashes, policy/review evidence, and expected release decision. A key named by an untrusted attestation must never become trusted merely because the attestation names it.

A missing, ambiguous, expired, revoked, or unknown key must block verification. Key rotation must not silently rewrite historical signatures; preserve historical trust decisions and record explicit compromise/revocation effective times.

### P1 — define canonicalization and signature versioning

The current `scripts/release_history.py canonical_json` is a repository-specific serialization: sorted keys, UTF-8, unescaped Unicode, compact separators, NaN rejection, and a final LF. It is **not RFC 8785 JSON Canonicalization Scheme (JCS)**. JCS specifies ECMAScript-compatible primitive serialization, I-JSON constraints and deterministic property ordering.

Do not silently replace the current serialization: existing entry hashes and signatures depend on its exact bytes. Name the current format explicitly (for example, `zqm-json-c14n-v1`) and bind the format identifier to new signed payloads. If cross-language interoperability is required, introduce a separately versioned format using a conformant JCS implementation, published test vectors, duplicate-key rejection, numeric edge-case tests, Unicode tests, and a migration/dual-verification policy. Existing v1 records remain verifiable under their original byte rules.

Reference: [RFC 8785 — JSON Canonicalization Scheme](https://www.rfc-editor.org/rfc/rfc8785).

### P1 — external transparency and independent anchoring

Evaluate an append-only transparency service as a candidate external checkpoint witness. Sigstore Rekor provides a REST API, inclusion proofs, signed checkpoints/tree heads and consistency proofs. Its log can help prove that a specific digest/attestation was recorded and detect inconsistent log views when independently monitored.

Candidate design:

1. Produce a minimal, non-sensitive checkpoint statement containing the history ID, sequence, chain-head digest, format version and issuer identity.
2. Submit only the digest or a minimal signed attestation; do not upload source records, raw evidence bundles, personal information, credentials, private locations or restricted attachments.
3. Persist the returned log identity, entry UUID/index, integrated time, inclusion proof and signed checkpoint.
4. Verify the inclusion proof and checkpoint against a separately trusted log key/root-of-trust.
5. Obtain and verify consistency proofs from the last accepted tree size to the new tree size.
6. Monitor the log independently and retain a second independently controlled checkpoint copy.
7. If submission, inclusion verification, consistency verification or freshness checks fail, report `ANCHOR_PENDING / BLOCKED`.

Rekor is a candidate, not a selected production dependency. Public transparency entries are public and may be difficult or impossible to remove. Verify current service policy, data exposure, retention, operational dependency, key-distribution and availability before any live submission. Do not test by publishing Observatory hashes without explicit authorization.

Official references:
- [Sigstore Rekor overview](https://docs.sigstore.dev/logging/overview/)
- [Sigstore security model](https://docs.sigstore.dev/about/security/)
- [Rekor specification](https://github.com/sigstore/architecture-docs/blob/main/rekor-spec.md)
- [Sigstore public deployment and root-of-trust architecture](https://github.com/sigstore/architecture-docs/blob/main/sigstore-public-deployment-spec.md)

### P1 — trust-root distribution and recovery

Evaluate The Update Framework (TUF) for versioned, expiring trust-root metadata and delegated signing roles. TUF's root, targets, snapshot and timestamp roles support threshold signatures, key rotation, delegation, and defenses against rollback, freeze and mix-and-match attacks. This is more appropriate for distributing trust policy than embedding replacement keys in an attestation or mutable repository history.

TUF adoption is a design option, not a requirement to introduce a new service immediately. Keep initial trust roots out-of-band until a complete update and recovery design is approved.

References:
- [The Update Framework specification](https://theupdateframework.github.io/specification/latest/)
- [TUF roles and metadata](https://theupdateframework.org/docs/metadata/)

## 4. Cryptographic claims and non-claims

- SHA-256 detects byte changes only when the expected digest is itself trusted.
- A hash-linked history makes internal sequence edits detectable but does not prevent whole-history replacement, truncation, or fork creation without an independent checkpoint.
- Ed25519 authenticates signed bytes relative to a trusted public key. It does not encrypt data or establish confidentiality.
- A signature does not prove that the signer had authority to approve a source license or publication.
- A transparency-log inclusion proof establishes inclusion under a particular log checkpoint; consistency monitoring and trusted log keys are still required.
- A trusted checkpoint does not prove source accuracy, dataset completeness, legal authority, or scientific validity.
- CI success verifies the configured checks at a commit; it is not a source-rights grant or publication approval.

## 5. Acceptance tests before external anchoring is called operational

- [ ] Checkpoint creation refuses a missing or hash-mismatched attestation file.
- [ ] Checkpoint verification refuses a missing or hash-mismatched attestation file.
- [ ] Every referenced attestation is verified against a configured trusted key and its exact manifest.
- [ ] Revoked, expired, unknown, wrong-scope and rotated keys fail closed.
- [ ] Tampered, truncated, forked, stale, future-dated and ahead-of-history checkpoints fail closed.
- [ ] Canonicalization vectors pass across at least two independent implementations.
- [ ] Rekor inclusion and consistency proofs are independently verified.
- [ ] A second trust domain stores the accepted checkpoint/high-water state.
- [ ] Recovery from a clean host and key-compromise exercise is demonstrated.
- [ ] Supported Windows, POSIX and actual storage backends pass lock and atomic-write tests.
- [ ] Failure to reach the anchor leaves release state blocked and does not silently downgrade to local-only trust.

## 6. Current status

Local Ed25519 signing and offline checkpoint verification tools exist. The complete history-wide signature/trust-policy integration and external transparency connection are not verified as implemented. No independent anchor service, production key, trust-root distribution service, or live Rekor submission is deployed by this review. Release and publication gates remain unchanged.
