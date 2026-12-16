# Trusted-attester registry and complete release-history verification

## Status

The version-1 offline verifier is implemented in `scripts/verify_release_history_trust.py`. Checkpoint issuance and acceptance require it. This is an implementation contract, not evidence that production trust roots, private keys, checkpoint distribution or independent anchoring have been deployed.

The registry schema is `schemas/trusted-attester-registry.schema.json`.

## Trust boundary

The trusted-attester registry and its public-key files are trust roots. Provision them through an administrative channel separate from the writable release-history and evidence directory. Do not accept or update trust roots from an attestation, manifest, checkpoint, repository artifact, or peer response being verified.

The verifier is offline. It does not fetch keys, rotate them, contact an identity provider, call a transparency log, or provision secrets. Public keys may be stored with the registry; private keys must never be stored in the registry or Observatory repository.

## Version-1 registry

The registry has exactly these top-level fields:

- `schema_version`: integer `1`.
- `registry_type`: `zqm_observatory_trusted_attesters`.
- `keys`: non-empty array of trusted signer records.

Each key record has exactly:

- `key_id`: `ed25519-sha256:<64 lowercase hex>`, computed from the DER SubjectPublicKeyInfo public-key bytes.
- `issuer`: exact issuer string expected in the signed attestation.
- `public_key_file`: basename of a PEM Ed25519 public key in the registry directory.
- `attestation_types`: explicit allowed attestation types; no wildcard.
- `history_ids`: explicit stable history IDs; no wildcard.
- `valid_from`, `valid_until`: timezone-aware ISO-8601 validity bounds; `valid_until` may be null for an unbounded active key.
- `status`: `active`, `retired`, or `revoked`.
- `revoked_at`: null unless revoked; required for revoked keys.

Retired keys require a `valid_until` value and may verify signatures created within their validity interval. Revoked keys are rejected for all history entries, including entries signed before the revocation timestamp. This conservative rule requires a separately reviewed re-attestation/recovery process rather than silently trusting a potentially compromised key. A key's issuer, attestation type and history scope must all match exactly.

Unknown fields, duplicate key IDs, unsafe key filenames (including Windows device names and alternate data-stream syntax), symlinks/reparse points, malformed timestamps, unsupported algorithms, fingerprint mismatches and invalid scopes fail closed.

## Verification procedure

`verify_release_history()`:

1. Reads the history file once without following a final-component symlink and validates a private snapshot of the complete JSONL chain.
2. Loads the explicit trust registry and verifies each registered public-key fingerprint.
3. Reads every attestation by its history basename without following symlinks and checks its recorded SHA-256.
4. Resolves the exact registered signer, issuer, attestation type, history scope and key-validity interval.
5. Reads the manifest and every artifact by safe basename from the configured evidence directory; rejects symlinks/reparse points, path traversal, non-regular files and filename collisions.
6. Copies the captured bytes into a private temporary snapshot and invokes the existing version-1 Ed25519 attestation and evidence-manifest verifier against that snapshot. History is capped at 128 MiB, registry at 4 MiB, each attestation at 4 MiB, each manifest at 16 MiB, each evidence artifact at 512 MiB, artifact count at 32 per manifest, and total evidence bytes at 1 GiB.
7. Returns the complete verified sequence and per-entry hashes for checkpoint binding. Any missing, malformed, untrusted or unverifiable entry blocks completion.

The configured attestation/evidence directory must contain the history-referenced attestation files, each attestation's manifest, and the manifest's artifact files. All manifest artifact references are basenames. This explicit layout prevents arbitrary path traversal and keeps the verifier's filesystem boundary reviewable.

The verifier does not assert that evidence is true, that upstream data reuse is lawful, or that a release is authorized. A valid signature only authenticates the signed payload and its referenced bytes.

## Checkpoint integration

Both `scripts/create_history_checkpoint.py` and `scripts/verify_history_checkpoint.py` now require:

- `--attestation-dir`
- `--trust-registry`
- `--history-id`

Checkpoint issuance refuses to sign a history unless every attestation, signer, manifest and artifact verifies. Checkpoint acceptance verifies the complete history and requires the checkpoint sequence/hash to equal the current fully verified history head. A checkpoint behind the local head leaves an unanchored tail and is rejected. The high-water state still requires independent protection and backup; a local file alone is not an external anchor.

Example verification:

```sh
python scripts/verify_history_checkpoint.py \
  --history data/release-history.jsonl \
  --checkpoint /securely-delivered/checkpoint.json \
  --public-key /etc/zqm/trust/anchor-ed25519-public.pem \
  --history-id zqm-observatory-production \
  --attestation-dir data/release-evidence \
  --trust-registry /etc/zqm/trust/trusted-attesters.json \
  --max-age-seconds 86400 \
  --state-file /var/lib/zqm/rollback-state.json
```

Example checkpoint issuance (only inside the separately controlled anchor trust domain):

```sh
python scripts/create_history_checkpoint.py \
  --history /trusted-ingest/release-history.jsonl \
  --private-key /secure/anchor/ed25519-private.pem \
  --output /checkpoint-export/checkpoint-000042.json \
  --history-id zqm-observatory-production \
  --issuer zqm-independent-anchor-01 \
  --attestation-dir /trusted-ingest/release-evidence \
  --trust-registry /secure/anchor/trusted-attesters.json
```

The checkpoint-signing key is a different trust role from release-attestation keys. The checkpoint issuer and verifier reject reuse of any release-attestation key as the checkpoint key. Its public key must be delivered out-of-band to verifiers. The example is documentation only; no production key or checkpoint was created.

## Versioning and canonicalization

Existing signatures use the repository's version-1 canonical JSON serializer, including a final LF. Do not silently replace it with RFC 8785/JCS or another serializer. A future canonicalization change requires a new explicit attestation schema/canonicalization identifier, cross-language golden vectors, and a migration policy that preserves verification of existing signatures.

## Required adversarial tests

The suite must cover valid multi-entry histories; missing/tampered attestations; unknown, wrong-issuer, wrong-scope, not-yet-valid, expired, retired and revoked keys; malformed or duplicate registry fields; key fingerprint mismatch; malformed manifests; changed artifact bytes; symlinked files; path traversal; duplicate/colliding artifact filenames; and a valid checkpoint whose history contains one invalid attestation.

## Remaining deployment work

- Establish who controls and approves the trusted-attester registry.
- Define key custody, backup, rotation, compromise response and revocation approvals.
- Provision registry and public keys through an independent channel on each verifier.
- Protect checkpoint signing key and high-water state separately from the history writer.
- Add an independent checkpoint publication/retrieval service or protected store with consistency/freshness monitoring.
- Perform clean-host restore and trust-root rotation exercises.
- Run exact-head CI and human security review before merge or deployment.

Until those deployment steps are separately approved and exercised, the verifier is offline tooling only.


## Long-lived signatures and algorithm agility

Version 1 remains Ed25519-only and uses the repository's existing canonical JSON bytes. This is an intentional compatibility boundary, not a claim that Ed25519 is the only suitable long-term algorithm.

- Freeze version-1 verification exactly. Do not reinterpret old signatures, key IDs, fingerprints or canonical bytes under a new algorithm.
- A future signature profile must carry an explicit immutable suite identifier, canonicalization identifier, key encoding, signature encoding and domain-separation context. Reject unknown suites; do not negotiate down to a weaker algorithm based on untrusted envelope input.
- NIST finalized FIPS 204 (ML-DSA) and FIPS 205 (SLH-DSA) in 2024 as post-quantum digital-signature standards. Record both as candidates for a separately versioned profile; select only after implementation maturity, library support, key custody, signature-size, performance, interoperability and recovery testing.
- For a transition period, evaluate a dual-signature/hybrid profile that requires both the existing classical signature and a post-quantum signature, rather than silently replacing one with the other. Define downgrade resistance and signer policy before implementation.
- Publish cross-language golden vectors for every version: canonical bytes, digest, public-key fingerprint, signature, malformed input and negative cases. Include Unicode, duplicate JSON keys, large integers, floating-point edge cases, negative zero, ordering and timestamp boundaries.

References:
- [NIST Digital Signatures and approved post-quantum standards](https://csrc.nist.gov/Projects/Digital-Signatures)
- [FIPS 204 — ML-DSA](https://nvlpubs.nist.gov/nistpubs/fips/NIST.FIPS.204.pdf)
- [FIPS 205 — SLH-DSA](https://www.nist.gov/publications/stateless-hash-based-digital-signature-standard)
- [RFC 8785 — JSON Canonicalization Scheme](https://www.rfc-editor.org/rfc/rfc8785)

## External transparency architecture: SCITT

IETF RFC 9943 (June 2026) defines the Supply Chain Integrity, Transparency, and Trust (SCITT) architecture: issuers sign statements, a Transparency Service applies registration policy and records them in a verifiable data structure, and the service returns a COSE receipt proving inclusion. A statement may be registered with multiple independent services.

Potential Observatory application:
1. Define a minimal, versioned release-history checkpoint statement with stable history ID, sequence, chain-head digest, canonicalization/suite identifiers and issuer identity.
2. Keep the full evidence bundle private; do not submit source records, permit identifiers, personal information, sensitive locations, restricted URLs or private repository metadata.
3. Verify the signed statement, service identity, receipt and inclusion proof independently; where supported, verify consistency proofs from the previously accepted tree size.
4. Use more than one independently administered transparency service only if their trust roots and operating domains are genuinely independent.
5. Treat an unavailable, stale, inconsistent or unverifiable service as ANCHOR_PENDING / BLOCKED.

SCITT is a transparency architecture, not a backup service or a truth oracle. Inclusion proves that an issuer's statement was recorded under a service's rules; it does not prove the statement is true, complete, lawful or authorized. Issuers may selectively submit statements. A public log is append-only and may expose even predictable digests through correlation or guessing. No Observatory statement or digest may be registered without a separate explicit approval.

Reference: [RFC 9943 — An Architecture for Trustworthy and Transparent Digital Supply Chains](https://www.rfc-editor.org/rfc/rfc9943).

## Trust metadata distribution: TUF

TUF is complementary to the release-history verifier and a transparency log. Its Root, Targets, Snapshot and Timestamp roles provide threshold trust delegation, versioned metadata, expiry/freeze detection and rollback/mix-and-match protections. A future Observatory deployment could use TUF to distribute verifier software, trust-registry updates and signed checkpoint metadata. TUF does not replace the independently bootstrapped root of trust, complete-history signature verification, source provenance or external transparency receipts.

Do not introduce a new TUF service until the deployment model, root-key custody, threshold policy, metadata expiration, offline recovery and client update behavior are specified and tested.

Reference: [The Update Framework specification](https://theupdateframework.org/specification/latest/).


## Residual checkpoint and rollback-state filesystem review

The complete-history verifier uses no-follow/identity-checked reads for the history, trusted-attester registry, public attester keys, attestations, manifests and evidence artifacts. That protection does not automatically cover every file used by the checkpoint consumer/issuer.

Before production use, separately harden and test:

- Checkpoint envelope reads in `verify_history_checkpoint.py`.
- The out-of-band checkpoint public-key file read by the verifier.
- The anchor private-key file read by the issuer.
- The persisted rollback-state file and its sidecar lock, including Windows reparse-point handling and race-resistant identity checks.
- Atomic state replacement, parent-directory trust, permissions, backup/restore and behavior on network filesystems.

These paths currently use ordinary `Path.read_text()`/`read_bytes()` or path-level symlink checks in parts of the checkpoint flow. Signature verification still protects checkpoint contents, but the trust-root and rollback-state filesystem boundary deserves its own explicit no-follow/fstat/reparse-point controls and adversarial tests. Do not claim this residual hardening is complete because the evidence-bundle verifier is hardened.

Required tests: symlinked checkpoint/key/state paths; Windows reparse points; file replacement between lstat/open; non-regular files; state-lock substitution; interrupted atomic replacement; permission and ownership checks where supported; and clean-host rollback-state restore.


### NIST migration guidance update — NIST IR 8547 (October 2026)

NIST IR 8547 is now final and identifies EdDSA/ECDSA/RSA public-key signatures as quantum-vulnerable under Shor's algorithm, with ML-DSA and SLH-DSA as standardized quantum-resistant signature families. NIST distinguishes the signature migration from the "harvest now, decrypt later" confidentiality threat: digital signatures are not exposed to that specific passive-decryption scenario, but their migration is still urgent because ecosystem transitions take years and require verifier updates.

For Observatory, treat this as a cryptographic inventory and design requirement, not an immediate production algorithm swap:
- Inventory every signature, key, verifier, canonicalization rule, key distribution path, and evidence-retention horizon.
- Preserve Ed25519 v1 verification for historical attestations.
- Specify a versioned PQ signature suite and downgrade-resistant policy before enabling it.
- Benchmark ML-DSA and SLH-DSA implementation maturity, library support, key/signature sizes, verification performance, hardware support and operational recovery.
- Consider dual-signature migration only with an explicit policy and interoperable test vectors; do not claim it is automatically required or sufficient.
- NIST IR 8547's federal transition dates are planning references; they do not by themselves create a compliance mandate for Observatory.

Reference: [NIST IR 8547 — Transition to Post-Quantum Cryptography Standards](https://csrc.nist.gov/pubs/ir/8547/final).



## NIST IR 8547 transition dates and Observatory policy

NIST IR 8547 (October 2026) explicitly includes EdDSA among the quantum-vulnerable digital-signature families in FIPS 186. NIST's general transition table says these signature families are deprecated after 2030 and disallowed under NIST standards/guidelines after 2035. The report separately identifies accelerated federal milestones: high-value/high-impact systems must adopt post-quantum key establishment by 2030-12-31 and post-quantum digital signatures by 2031-12-31. These federal system deadlines are not automatically a mandate on this project or a private organization.

For Observatory:
- Treat Ed25519 v1 as a historical verification profile. Do not rewrite historical signatures.
- Establish a target to stop issuing new Ed25519 attestations before the general 2030 deprecation boundary, subject to a tested migration plan.
- Keep legacy Ed25519 verification available for retained historical records, with clear algorithm status and archival policy.
- Evaluate ML-DSA (FIPS 204) and SLH-DSA (FIPS 205) as primary post-quantum signature candidates. Include LMS/XMSS only if their stateful one-time-key operational requirements can be safely controlled; NIST notes their state management makes them unsuitable for general use.
- Do not conflate signature migration with key-establishment migration. Observatory's present Ed25519 signing/checkpoint flow does not itself establish a need for ML-KEM; assess TLS, API credentials and any encrypted transport separately.

NIST IR 8547 also says high-value/high-impact federal systems have an earlier 2031 signature deadline, and its overall federal migration goal remains 2035. Treat these as useful planning reference points, not Observatory compliance claims.

Reference: [NIST IR 8547, §§4.1.1–4.1.2](https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf).
