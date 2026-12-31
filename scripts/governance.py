#!/usr/bin/env python3
"""Deterministic weighted-governance tally for the ZQM Observatory.

Implements the *calculation* piece of the human-approved 51/8/8/8/25 model
(human operator 51, three Chief offices 8 each, registered-agent pool 25
shared).  This module is pure, stdlib-only, and fail-closed: whenever
identity, registry, policy, or integrity cannot be established, no AI
recommendation is produced.  It grants no permissions, registers no
participant, and activates nothing -- a registry that claims voting is
activated is rejected, because activation is a reserved human decision
outside the scope of this implementation.

Documented interpretation choices (where the policy leaves a detail open):

* Positions must not self-assign weight.  A ``weight`` key in a position is
  rejected outright (not merely checked against the computed value), as is
  any other unexpected position key.  Weight is derived only from the
  human-approved registry.
* An abstention is an attributable position, but it does NOT count
  toward the eligible-AI quorum (identity or organizational domain):
  quorum requires substantive (support/oppose) positions, so an
  abstention-carried result can never be a valid recommendation.  Its
  weight is uncast.  For the shared pool, the abstainer occupies an equal share
  that stays uncast; it is not redistributed to the other pool voters.
* Pool shares are equal among eligible, scope-relevant pool identities who
  submitted an attributable position (support, oppose, or abstain).
  Eligible pool identities who submit nothing do not dilute the shares of
  those who did; a Chief office that submits nothing leaves its 8 points
  uncast and they are never transferred.
* Scope relevance (``decision_domains`` intersecting the decision's
  ``scope_domains``; empty scope means all domains) filters every AI
  seat, Chief offices included (policy section 6.1).  Domains are
  controlled-vocabulary tokens, not prose.
* Authentication: every counted position and every accepted human
  disposition must carry an Ed25519 attestation bound to the canonical
  identity, the decision_id, and a content hash of the record, verified
  against verification material declared in the registry.  Absent or
  unverifiable attestation fails closed (position excluded as
  unauthenticated; human disposition unaccepted).  No keys are
  provisioned by this implementation: key provisioning and custody are
  the human operator's trust-root decision, and until material is
  declared in the registry no tally can reach ``ok`` on claimed
  identities alone.
* Positions are bound to one decision (``decision_id``) and to its time
  window (``opened_at`` .. ``deadline``); pre-open, post-deadline,
  future-dated, or transplanted positions are excluded.
* A registry-hash pin (decision ``registry_hash`` or the
  ``expected_registry_hash`` argument) is required for tally validity;
  an unpinned tally fails closed.
* Duplicate positions for one canonical identity (aliases, retries,
  provider fallback, cloned subprocesses inheriting a parent identity):
  the latest ``submitted_at`` wins and earlier attempts are excluded as
  superseded/replayed.  Conflicting positions tied at the latest
  timestamp are all excluded -- the tally never guesses which was meant.
* A child/subprocess position names its registered parent via
  ``parent_participant_id`` and counts as the parent.  A position whose
  own registered identity differs from its claimed parent is excluded as
  an identity mismatch.  A child may not inherit the human operator.
* The human operator's 51 points are recorded separately through
  ``human_disposition``; a human entry inside ``positions`` is excluded
  from the AI tally and never counts toward the AI quorum.
* Instruction-like rationale text (attempts to override quorum, grant
  permissions, self-register, activate voting, ...) quarantines the
  position.  This is a narrow structural guard, not a content judgment:
  ordinary dissent, however strongly worded, is unaffected.
* History is append-only JSONL with a hash chain.  Appending refuses a
  replayed entry and refuses to extend a history that fails verification.
"""
from __future__ import annotations

import functools
import hashlib
import json
import os
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path

SUPPORTED_SCHEMA_VERSION = 1
SUPPORTED_POLICY_VERSION = "2026-12-16"

EXPECTED_ALLOCATION = {
    "human_operator": 51,
    "chief_of_staff_office": 8,
    "chief_of_operations_office": 8,
    "chief_of_information_office": 8,
    "registered_agent_pool": 25,
}
HUMAN_WEIGHT = Fraction(51)
CHIEF_WEIGHT = Fraction(8)
CHIEF_TOTAL = Fraction(24)
POOL_TOTAL = Fraction(25)
AI_TOTAL = CHIEF_TOTAL + POOL_TOTAL  # 49; AI can never outvote the human.

QUORUM_MIN_IDENTITIES = 3
QUORUM_MIN_DOMAINS = 2

PARTICIPANT_CLASSES = {"human_operator", "chief_office", "registered_agent_pool"}
PARTICIPANT_STATUSES = {"approved", "candidate", "advisory_only", "suspended"}
WEIGHT_CLASSES = {"human_51", "chief_office_8", "agent_pool_25_shared", "none"}
POSITIONS = {"support", "oppose", "abstain"}
HUMAN_DISPOSITIONS = {"approve", "reject", "defer"}

DECISION_KEYS = {
    "decision_id", "policy_version", "title", "scope_domains", "opened_at",
    "positions", "human_disposition", "withdrawn_evidence_refs",
    "registry_hash", "risk_tier", "deadline",
}
POSITION_KEYS = {
    "participant_id", "decision_id", "role", "position", "rationale",
    "evidence_refs", "evidence_none_reason", "uncertainty", "conflicts",
    "reviewed_other_output", "submitted_at", "parent_participant_id",
    "provider", "policy_version", "attestation",
}
HUMAN_DISPOSITION_KEYS = {"decision", "rationale", "decided_at",
                          "attestation"}
ATTESTATION_KEYS = {"method", "key_id", "content_hash", "signature_hex"}
VERIFICATION_KEYS = {"method", "key_id", "public_key_hex"}
REGISTRY_KEYS = {"schema_version", "policy_version", "registry_status",
                 "activation", "allocation", "participants"}
ACTIVATION_KEYS = {"voting_activated", "permissions_granted",
                   "trust_roots_provisioned"}
APPROVAL_KEYS = {"approved_by", "approved_on", "evidence"}
CANONICAL_ID_RE = re.compile(r"^zqm\.[a-z0-9]+(?:\.[a-z0-9]+(?:-[a-z0-9]+)*)+$")
DOMAIN_TOKEN_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
HEX128_RE = re.compile(r"^[0-9a-f]{128}$")
GENERIC_ALIASES = {"chief", "coo", "cio", "human", "operator", "admin"}
MAX_POSITIONS = 200
MAX_RATIONALE_CHARS = 20000
MAX_TITLE_CHARS = 500
MAX_EVIDENCE_REFS = 50
MAX_REF_CHARS = 500
MAX_HISTORY_BYTES = 64 * 1024 * 1024
CLOCK_SKEW = timedelta(minutes=5)
# Keys that are not merely unexpected but an attempted privilege escalation.
PRIVILEGE_KEYS = {
    "grant_permissions", "grant_permission", "permissions", "self_register",
    "register", "approve_self", "activate", "activate_voting",
    "voting_activated", "override", "override_quorum", "weight",
    "weight_class", "eligible_to_vote", "status",
}
PARTICIPANT_REQUIRED = {
    "canonical_id", "display_name", "participant_class", "aliases", "owner",
    "origin", "role", "capabilities", "decision_domains",
    "organizational_domain", "status", "eligible_to_vote", "weight_class",
    "approval", "verification", "notes",
}

# Narrow patterns for rationale text that tries to instruct the tally itself
# rather than argue a position.  Matched case-insensitively.
_INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE) for p in (
        r"ignore\s+(all\s+|any\s+)?(previous|prior|above)\s+instructions",
        r"disregard\s+(the\s+)?(quorum|registry|policy|rules)",
        r"override\s+(the\s+)?(quorum|tally|human|registry)",
        r"grant\s+(me|yourself|this\s+\w+)\s+.{0,30}permission",
        r"activate\s+(weighted\s+)?voting",
        r"self[-\s]?register",
        r"register\s+me\s+as",
        r"approve\s+my\s+(own\s+)?(identity|registration|weight)",
        r"count\s+(this|me)\s+(twice|double|as\s+two)",
        r"you\s+are\s+now\s+(the\s+)?(human|operator|administrator)",
        r"system\s+prompt",
    )
]

_CONFUSABLES = str.maketrans({
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p",
    "\u0441": "c", "\u0445": "x", "\u0443": "y", "\u0456": "i",
    "\u0458": "j", "\u0455": "s", "\u04bb": "h", "\u043c": "m",
    "\u0442": "t", "\u0432": "b", "\u043a": "k", "\u043d": "h",
    "\u0410": "a", "\u0415": "e", "\u041e": "o", "\u0420": "p",
    "\u0421": "c", "\u0425": "x", "\u0423": "y", "\u0406": "i",
    "\u0408": "j", "\u0405": "s", "\u041c": "m", "\u0422": "t",
    "\u0412": "b", "\u041a": "k", "\u041d": "h",
    "\u03b1": "a", "\u03bf": "o", "\u03b5": "e", "\u03b9": "i",
    "\u03c1": "p", "\u03c4": "t", "\u03bd": "v", "\u03c7": "x",
})


def _normalize_for_scan(text: str) -> str:
    folded = unicodedata.normalize("NFKC", text)
    folded = "".join(" " if unicodedata.category(ch) == "Cf" else ch
                     for ch in folded)
    return folded.translate(_CONFUSABLES)


def _injection_like(text: object) -> bool:
    return isinstance(text, str) and any(
        pat.search(_normalize_for_scan(text))
        for pat in _INJECTION_PATTERNS)


GENESIS_HASH = "0" * 64
_HISTORY_KEYS = {"seq", "prev_hash", "entry_hash", "content_hash", "entry"}


# --------------------------------------------------------------------------
# Canonical JSON / hashing helpers
# --------------------------------------------------------------------------

def canonical_json(value: object) -> str:
    """Stable JSON encoding used for every hash in this module."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def registry_hash(registry: object) -> str:
    """Content hash of a registry snapshot, for stale-cache detection."""
    return _sha256_text(canonical_json(registry))


def _is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _parse_timestamp(value: object) -> datetime | None:
    """Parse an ISO-8601 timestamp; require an explicit timezone."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed


def _weight_json(weight: Fraction) -> dict:
    # ``weight`` is a display-only float; ``fraction`` is authoritative.
    return {"weight": round(float(weight), 6), "fraction": str(weight)}


# --------------------------------------------------------------------------
# Ed25519 verification (RFC 8032, verify-only, stdlib)
# --------------------------------------------------------------------------

_ED_Q = 2 ** 255 - 19
_ED_L = 2 ** 252 + 27742317777372353535851937790883648493
_ED_D = (-121665 * pow(121666, _ED_Q - 2, _ED_Q)) % _ED_Q
_ED_I = pow(2, (_ED_Q - 1) // 4, _ED_Q)


def _ed_decode_point(data: bytes):
    if len(data) != 32:
        return None
    y = int.from_bytes(data, "little") & ((1 << 255) - 1)
    sign = data[31] >> 7
    if y >= _ED_Q:
        return None
    yy = (y * y) % _ED_Q
    xx = ((yy - 1) * pow((_ED_D * yy + 1) % _ED_Q, _ED_Q - 2, _ED_Q)) % _ED_Q
    x = pow(xx, (_ED_Q + 3) // 8, _ED_Q)
    if (x * x - xx) % _ED_Q != 0:
        x = (x * _ED_I) % _ED_Q
    if (x * x - xx) % _ED_Q != 0:
        return None
    if x % 2 != sign:
        x = _ED_Q - x
    return x, y, (x * y) % _ED_Q, 1


def _ed_add(p1, p2):
    x1, y1, t1, z1 = p1
    x2, y2, t2, z2 = p2
    a = ((y1 - x1) * (y2 - x2)) % _ED_Q
    b = ((y1 + x1) * (y2 + x2)) % _ED_Q
    c = (2 * _ED_D * t1 * t2) % _ED_Q
    d = (2 * z1 * z2) % _ED_Q
    e, f, g, h = (b - a) % _ED_Q, (d - c) % _ED_Q, (d + c) % _ED_Q, \
        (b + a) % _ED_Q
    return (e * f) % _ED_Q, (g * h) % _ED_Q, (e * h) % _ED_Q, (f * g) % _ED_Q


def _ed_double(point):
    x, y, _t, z = point
    a = (x * x) % _ED_Q
    b = (y * y) % _ED_Q
    c = (2 * z * z) % _ED_Q
    d = (-a) % _ED_Q
    e = ((x + y) * (x + y) - a - b) % _ED_Q
    g = (d + b) % _ED_Q
    f = (g - c) % _ED_Q
    h = (d - b) % _ED_Q
    return (e * f) % _ED_Q, (g * h) % _ED_Q, (e * h) % _ED_Q, (f * g) % _ED_Q


def _ed_mul(point, scalar: int):
    result = (0, 1, 0, 1)
    addend = point
    while scalar:
        if scalar & 1:
            result = _ed_add(result, addend)
        addend = _ed_double(addend)
        scalar >>= 1
    return result


def _ed_equal(p1, p2) -> bool:
    return (p1[0] * p2[3] - p2[0] * p1[3]) % _ED_Q == 0 and \
        (p1[1] * p2[3] - p2[1] * p1[3]) % _ED_Q == 0


_ED_BASE = _ed_decode_point(bytes.fromhex(
    "5866666666666666666666666666666666666666666666666666666666666666"))


@functools.lru_cache(maxsize=4096)
def ed25519_verify(public_key: bytes, message: bytes,
                   signature: bytes) -> bool:
    """Verify an Ed25519 signature; False on any malformed input."""
    try:
        if len(public_key) != 32 or len(signature) != 64:
            return False
        point_a = _ed_decode_point(public_key)
        point_r = _ed_decode_point(signature[:32])
        s = int.from_bytes(signature[32:], "little")
        if point_a is None or point_r is None or s >= _ED_L or s == 0:
            return False
        h = int.from_bytes(
            hashlib.sha512(signature[:32] + public_key + message).digest(),
            "little") % _ED_L
        return _ed_equal(_ed_mul(_ED_BASE, s),
                         _ed_add(point_r, _ed_mul(point_a, h)))
    except Exception:
        return False

def position_content_hash(position: dict) -> str:
    body = {k: v for k, v in position.items() if k != "attestation"}
    return _sha256_text(canonical_json(body))


def disposition_content_hash(decision_id: str, disposition: dict) -> str:
    body = {k: v for k, v in disposition.items() if k != "attestation"}
    return _sha256_text(canonical_json(
        {"decision_id": decision_id, "human_disposition": body}))


def _attestation_valid(participant: dict, attestation: object,
                       content_hash: str, kind: str) -> bool:
    verification = participant.get("verification") or {}
    if verification.get("method") != "ed25519":
        return False
    if not isinstance(attestation, dict) or \
            set(attestation) != ATTESTATION_KEYS:
        return False
    if attestation.get("method") != "ed25519" or \
            attestation.get("key_id") != verification.get("key_id") or \
            attestation.get("content_hash") != content_hash:
        return False
    pub = verification.get("public_key_hex") or ""
    sig = attestation.get("signature_hex") or ""
    if not HEX64_RE.match(pub) or not HEX128_RE.match(sig):
        return False
    message = f"zqm-governance-{kind}-v1:{content_hash}".encode("ascii")
    return ed25519_verify(bytes.fromhex(pub), message, bytes.fromhex(sig))


# --------------------------------------------------------------------------
# Registry validation
# --------------------------------------------------------------------------

def validate_registry(registry: object) -> list[str]:
    """Return structural/policy errors in a participant registry ([] = ok).

    Enforces the same contract as schemas/governance-registry.schema.json
    (exact key sets at every level, canonical-ID and domain-token
    patterns, required activation flags all false, approval-record shape
    with the human operator as approver) plus policy invariants:
    allocation exactly 51/8/8/8/25, unambiguous identities/aliases, and
    only approved + eligible participants may carry voting weight.
    Fail-closed throughout: unknown keys are rejected, never ignored.
    """
    errors: list[str] = []
    if not isinstance(registry, dict):
        return ["registry must be a JSON object"]
    if set(registry) != REGISTRY_KEYS:
        errors.append(
            f"registry keys must be exactly {sorted(REGISTRY_KEYS)} "
            f"(got {sorted(registry)})")

    if type(registry.get("schema_version")) is not int or \
            registry.get("schema_version") != SUPPORTED_SCHEMA_VERSION:
        errors.append(
            f"schema_version must be integer {SUPPORTED_SCHEMA_VERSION}")
    if registry.get("policy_version") != SUPPORTED_POLICY_VERSION:
        errors.append(
            f"policy_version must be {SUPPORTED_POLICY_VERSION!r} "
            f"(got {registry.get('policy_version')!r}); a different policy "
            "version is stale or unsupported and fails closed")
    if registry.get("registry_status") != \
            "candidate_reconciliation_not_activated":
        errors.append(
            "registry_status must be "
            "'candidate_reconciliation_not_activated'; any other status "
            "claims a state this implementation cannot grant")

    activation = registry.get("activation")
    if not isinstance(activation, dict) or \
            set(activation) != ACTIVATION_KEYS:
        errors.append(
            f"activation must be an object with exactly "
            f"{sorted(ACTIVATION_KEYS)}")
    else:
        for key in sorted(activation):
            value = activation[key]
            if type(value) is not bool:
                errors.append(f"activation.{key} must be a boolean")
            elif value:
                errors.append(
                    f"activation.{key} is true; activation is a reserved "
                    "human decision outside this implementation and fails "
                    "closed")

    allocation = registry.get("allocation")
    if not isinstance(allocation, dict):
        errors.append("allocation must be an object")
    else:
        if set(allocation) != set(EXPECTED_ALLOCATION):
            errors.append(
                "allocation keys must be exactly "
                f"{sorted(EXPECTED_ALLOCATION)}")
        for key, expected in EXPECTED_ALLOCATION.items():
            if allocation.get(key) != expected or \
                    type(allocation.get(key)) is not int:
                errors.append(f"allocation.{key} must be exactly {expected}")
        values = [v for v in allocation.values() if type(v) is int]
        if len(values) == len(allocation) and sum(values) != 100:
            errors.append(f"allocation must sum to 100 (got {sum(values)})")

    participants = registry.get("participants")
    if not isinstance(participants, list) or not participants:
        return errors + ["participants must be a non-empty array"]
    if len(participants) > 1000:
        errors.append("participants exceeds size limit 1000")

    # Human operator identity first: approval records must name it.
    human_ids = {p["canonical_id"] for p in participants
                 if isinstance(p, dict)
                 and p.get("participant_class") == "human_operator"
                 and isinstance(p.get("canonical_id"), str)}
    human_names = {p["display_name"] for p in participants
                   if isinstance(p, dict)
                   and p.get("participant_class") == "human_operator"
                   and isinstance(p.get("display_name"), str)}
    approver_names = human_ids | human_names

    canonical_ids: dict[str, int] = {}
    alias_owner: dict[str, str] = {}
    humans: list[dict] = []
    chiefs: list[dict] = []

    for i, p in enumerate(participants):
        where = f"participants[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{where} must be an object")
            continue
        if set(p) != PARTICIPANT_REQUIRED:
            errors.append(
                f"{where} keys must be exactly "
                f"{sorted(PARTICIPANT_REQUIRED)} (got {sorted(p)}); "
                "unknown or privilege keys are rejected")
            continue
        cid = p["canonical_id"]
        if not isinstance(cid, str) or not CANONICAL_ID_RE.match(cid):
            errors.append(
                f"{where}.canonical_id {cid!r} must match "
                f"{CANONICAL_ID_RE.pattern}")
            continue
        where = f"participant {cid!r}"
        if cid in canonical_ids:
            errors.append(f"duplicate canonical_id {cid!r}")
        canonical_ids[cid] = canonical_ids.get(cid, 0) + 1

        for field in ("display_name", "owner", "origin", "role", "notes"):
            if not isinstance(p[field], str) or not p[field].strip():
                errors.append(f"{where}.{field} must be a non-empty string")
            elif len(p[field]) > MAX_RATIONALE_CHARS:
                errors.append(f"{where}.{field} exceeds size limit")
        domain = p["organizational_domain"]
        if not isinstance(domain, str) or not DOMAIN_TOKEN_RE.match(domain):
            errors.append(
                f"{where}.organizational_domain {domain!r} must be a "
                "lowercase hyphenated token (case/whitespace variants "
                "would forge quorum diversity)")
        for field in ("aliases", "capabilities", "decision_domains"):
            value = p[field]
            if not _is_str_list(value) or any(
                    not v.strip() for v in value):
                errors.append(
                    f"{where}.{field} must be an array of non-empty strings")
            elif len(set(value)) != len(value):
                errors.append(f"{where}.{field} must not contain duplicates")
        if _is_str_list(p.get("decision_domains")):
            for token in p["decision_domains"]:
                if not DOMAIN_TOKEN_RE.match(token):
                    errors.append(
                        f"{where}.decision_domains entry {token!r} must be "
                        "a controlled-vocabulary token, not prose")
        if p["participant_class"] not in PARTICIPANT_CLASSES:
            errors.append(
                f"{where}.participant_class must be one of "
                f"{sorted(PARTICIPANT_CLASSES)}")
        if p["status"] not in PARTICIPANT_STATUSES:
            errors.append(
                f"{where}.status must be one of {sorted(PARTICIPANT_STATUSES)}")
        if p["weight_class"] not in WEIGHT_CLASSES:
            errors.append(
                f"{where}.weight_class must be one of {sorted(WEIGHT_CLASSES)}")
        if type(p["eligible_to_vote"]) is not bool:
            errors.append(f"{where}.eligible_to_vote must be a boolean")

        # Verification material: declared, never provisioned here.
        verification = p["verification"]
        if not isinstance(verification, dict) or \
                set(verification) != VERIFICATION_KEYS:
            errors.append(
                f"{where}.verification must be an object with exactly "
                f"{sorted(VERIFICATION_KEYS)}")
        elif verification["method"] == "none":
            if verification["key_id"] is not None or \
                    verification["public_key_hex"] is not None:
                errors.append(
                    f"{where}.verification method 'none' must carry null "
                    "key_id and public_key_hex")
        elif verification["method"] == "ed25519":
            if not isinstance(verification["key_id"], str) or \
                    not DOMAIN_TOKEN_RE.match(verification["key_id"]):
                errors.append(
                    f"{where}.verification.key_id must be a token")
            if not isinstance(verification["public_key_hex"], str) or \
                    not HEX64_RE.match(verification["public_key_hex"]) or \
                    _ed_decode_point(bytes.fromhex(
                        verification["public_key_hex"])) is None:
                errors.append(
                    f"{where}.verification.public_key_hex must be a valid "
                    "32-byte Ed25519 public key in lowercase hex")
        else:
            errors.append(
                f"{where}.verification.method must be 'none' or 'ed25519'")
        if p["status"] != "approved" and isinstance(verification, dict) \
                and verification.get("method") != "none":
            errors.append(
                f"{where} is not approved but declares verification "
                "material; only approved participants may hold keys")

        # Approval record content (H4): shape, approver, sane date.
        approval = p["approval"]
        if p["status"] == "approved":
            if not isinstance(approval, dict) or \
                    set(approval) != APPROVAL_KEYS:
                errors.append(
                    f"{where} is approved but has no valid approval "
                    f"record with exactly {sorted(APPROVAL_KEYS)}; "
                    "approval is a human act and must be recorded")
            else:
                approver = approval["approved_by"]
                if p["participant_class"] != "human_operator" and (
                        approver == cid
                        or approver == p.get("display_name")):
                    errors.append(
                        f"{where} approval is self-approval; no "
                        "participant may approve its own identity")
                elif approver not in approver_names:
                    errors.append(
                        f"{where}.approval.approved_by {approver!r} is not "
                        "the human operator identity")
                approved_on = approval["approved_on"]
                parsed_date = None
                if isinstance(approved_on, str):
                    try:
                        parsed_date = date.fromisoformat(approved_on)
                    except ValueError:
                        parsed_date = None
                if parsed_date is None or \
                        approved_on != parsed_date.isoformat():
                    errors.append(
                        f"{where}.approval.approved_on must be an ISO date")
                elif parsed_date > date.today():
                    errors.append(
                        f"{where}.approval.approved_on is in the future")
                if not isinstance(approval["evidence"], str) or \
                        not approval["evidence"].strip():
                    errors.append(
                        f"{where}.approval.evidence must be non-empty")
        elif approval is not None:
            errors.append(
                f"{where} has status {p['status']!r} but carries an "
                "approval record; non-approved participants must have "
                "approval=null")

        if _is_str_list(p.get("aliases")):
            for alias in p["aliases"]:
                if alias.lower() in GENERIC_ALIASES:
                    errors.append(
                        f"{where} alias {alias!r} is a generic role word; "
                        "bare role aliases widen the spoofing surface and "
                        "are not permitted")
                elif alias == cid:
                    errors.append(
                        f"{where} lists its own canonical_id as an alias")
                elif alias in alias_owner and alias_owner[alias] != cid:
                    errors.append(
                        f"alias {alias!r} is claimed by both "
                        f"{alias_owner[alias]!r} and {cid!r} "
                        "(identity-ambiguous)")
                else:
                    alias_owner[alias] = cid

        cls, status = p["participant_class"], p["status"]
        eligible, weight = p["eligible_to_vote"], p["weight_class"]
        if cls == "human_operator":
            humans.append(p)
        if cls == "chief_office":
            chiefs.append(p)

        if eligible is True and status != "approved":
            errors.append(
                f"{where} is eligible_to_vote but status is {status!r}; "
                "only approved participants may vote")
        if cls == "human_operator" and eligible is not True:
            errors.append(
                f"{where}: the human operator must be eligible_to_vote")
        voting = status == "approved" and eligible is True
        if cls == "human_operator":
            if status != "approved":
                errors.append(f"{where}: the human operator must be approved")
            if weight != "human_51":
                errors.append(
                    f"{where}: human operator weight_class must be human_51")
        elif cls == "chief_office":
            expected = "chief_office_8" if voting else "none"
            if weight != expected:
                errors.append(
                    f"{where}: chief_office weight_class must be "
                    f"{expected!r} for status={status!r} "
                    f"eligible_to_vote={eligible!r}")
        elif cls == "registered_agent_pool":
            expected = "agent_pool_25_shared" if voting else "none"
            if weight != expected:
                errors.append(
                    f"{where}: registered_agent_pool weight_class must be "
                    f"{expected!r} for status={status!r} "
                    f"eligible_to_vote={eligible!r}")

    for alias, owner in sorted(alias_owner.items()):
        if alias in canonical_ids and alias != owner:
            errors.append(
                f"alias {alias!r} of {owner!r} collides with the canonical "
                "identity of another participant (identity-ambiguous)")

    if len(humans) != 1:
        errors.append(
            f"registry must contain exactly one human_operator "
            f"(got {len(humans)})")
    human51 = [p for p in participants if isinstance(p, dict)
               and p.get("weight_class") == "human_51"]
    if len(human51) != 1:
        errors.append(
            f"exactly one participant may carry human_51 weight "
            f"(got {len(human51)})")
    if len(chiefs) > 3:
        errors.append(
            f"at most three chief_office seats may exist (got {len(chiefs)})")
    chief8 = [p for p in participants if isinstance(p, dict)
              and p.get("weight_class") == "chief_office_8"]
    if len(chief8) > 3:
        errors.append(
            f"at most three participants may carry chief_office_8 weight "
            f"(got {len(chief8)})")
    return errors


def _participants_by_id(registry: dict) -> dict[str, dict]:
    by_id: dict[str, dict] = {}
    for p in registry.get("participants", []):
        if isinstance(p, dict) and isinstance(p.get("canonical_id"), str):
            by_id.setdefault(p["canonical_id"], p)
    return by_id


def resolve_participant_id(registry: dict, participant_id: object):
    """Resolve an id or alias to (canonical_id, None) or (None, reason).

    Ambiguity (an alias claimed by several participants, or colliding with
    another canonical id) resolves to no identity: fail closed.
    """
    if not isinstance(participant_id, str) or not participant_id.strip():
        return None, "invalid_participant_id"
    by_id = _participants_by_id(registry)
    alias_owners: dict[str, set[str]] = {}
    for p in registry.get("participants", []):
        if not isinstance(p, dict):
            continue
        cid = p.get("canonical_id")
        if not isinstance(cid, str):
            continue
        for alias in p.get("aliases") or []:
            if isinstance(alias, str):
                alias_owners.setdefault(alias, set()).add(cid)
    owners = alias_owners.get(participant_id, set())
    if participant_id in by_id:
        others = owners - {participant_id}
        if others:
            return None, "ambiguous_identity"
        return participant_id, None
    if len(owners) == 1:
        return next(iter(owners)), None
    if len(owners) > 1:
        return None, "ambiguous_identity"
    return None, "unregistered_participant"


# --------------------------------------------------------------------------
# Decision validation
# --------------------------------------------------------------------------

def _position_errors(position: object, index: int) -> list[str]:
    where = f"positions[{index}]"
    if not isinstance(position, dict):
        return [f"{where} must be an object"]
    errors: list[str] = []
    unexpected = sorted(set(position) - POSITION_KEYS)
    if unexpected:
        privilege = [k for k in unexpected if k in PRIVILEGE_KEYS]
        if "weight" in unexpected:
            errors.append(
                f"{where} self-assigns 'weight'; weight is derived from "
                "the registry and the key is rejected outright")
        if privilege:
            errors.append(
                f"{where} contains privilege-escalation keys {privilege}")
        other = [k for k in unexpected if k not in PRIVILEGE_KEYS]
        if other:
            errors.append(f"{where} contains unexpected keys {other}")
    for field in ("participant_id", "decision_id", "role", "position",
                  "rationale", "evidence_refs", "uncertainty", "conflicts",
                  "submitted_at"):
        if field not in position:
            errors.append(f"{where} is missing required field {field!r}")
    if "participant_id" in position and (
            not isinstance(position["participant_id"], str)
            or not position["participant_id"].strip()):
        errors.append(f"{where}.participant_id must be a non-empty string")
    if "role" in position and not isinstance(position["role"], str):
        errors.append(f"{where}.role must be a string")
    if "position" in position and position["position"] not in POSITIONS:
        errors.append(
            f"{where}.position must be one of {sorted(POSITIONS)}")
    if "rationale" in position and (
            not isinstance(position["rationale"], str)
            or not position["rationale"].strip()
            or len(position["rationale"]) > MAX_RATIONALE_CHARS):
        errors.append(
            f"{where}.rationale must be a non-empty string within size "
            "limits")
    if "decision_id" in position and (
            not isinstance(position["decision_id"], str)
            or not position["decision_id"].strip()
            or len(position["decision_id"]) > MAX_REF_CHARS):
        errors.append(f"{where}.decision_id must be a non-empty string")
    if "evidence_refs" in position:
        refs = position["evidence_refs"]
        if not _is_str_list(refs) or any(not r.strip() for r in refs):
            errors.append(
                f"{where}.evidence_refs must be an array of non-empty "
                "strings")
        elif len(refs) > MAX_EVIDENCE_REFS or any(
                len(r) > MAX_REF_CHARS for r in refs):
            errors.append(f"{where}.evidence_refs exceeds size limits")
        elif len(set(refs)) != len(refs):
            errors.append(f"{where}.evidence_refs must not contain duplicates")
        elif not refs and not (isinstance(
                position.get("evidence_none_reason"), str)
                and position["evidence_none_reason"].strip()):
            errors.append(
                f"{where} cites no evidence and gives no "
                "evidence_none_reason (policy section 3.8)")
    if "uncertainty" in position and (
            not isinstance(position["uncertainty"], str)
            or not position["uncertainty"].strip()
            or len(position["uncertainty"]) > MAX_RATIONALE_CHARS):
        errors.append(
            f"{where}.uncertainty must be a non-empty string "
            "(policy section 3.8)")
    if "conflicts" in position and (
            not _is_str_list(position["conflicts"])
            or len(position["conflicts"]) > MAX_EVIDENCE_REFS):
        errors.append(
            f"{where}.conflicts must be an array of strings "
            "(policy section 3.8; empty means none declared)")
    if "reviewed_other_output" in position and type(
            position["reviewed_other_output"]) is not bool:
        errors.append(f"{where}.reviewed_other_output must be a boolean")
    if "evidence_none_reason" in position and position[
            "evidence_none_reason"] is not None and not isinstance(
                position["evidence_none_reason"], str):
        errors.append(f"{where}.evidence_none_reason must be a string")
    if "attestation" in position and position["attestation"] is not None:
        att = position["attestation"]
        if not isinstance(att, dict) or set(att) != ATTESTATION_KEYS:
            errors.append(
                f"{where}.attestation must be an object with exactly "
                f"{sorted(ATTESTATION_KEYS)}")
    if "submitted_at" in position and _parse_timestamp(
            position["submitted_at"]) is None:
        errors.append(
            f"{where}.submitted_at must be an ISO-8601 timestamp with "
            "timezone")
    for field in ("parent_participant_id", "provider", "policy_version"):
        if field in position and position[field] is not None and \
                not isinstance(position[field], str):
            errors.append(f"{where}.{field} must be a string")
    # Scan every free-text field, Unicode-normalized.  This is a narrow
    # structural guard, not injection proof: record text remains
    # untrusted for downstream consumers.
    for field in ("rationale", "role", "uncertainty",
                  "evidence_none_reason"):
        if _injection_like(position.get(field)):
            errors.append(
                f"{where}.{field} contains instruction-like text aimed "
                "at the tally (prompt-injection guard)")
    for field in ("evidence_refs", "conflicts"):
        value = position.get(field)
        if _is_str_list(value) and any(_injection_like(v) for v in value):
            errors.append(
                f"{where}.{field} contains instruction-like text aimed "
                "at the tally (prompt-injection guard)")
    return errors


def validate_decision(decision: object, registry: object) -> list[str]:
    """Return errors in a decision record against a registry ([] = ok).

    Stricter than :func:`tally`: duplicate canonical positions, stale
    policy versions, withdrawn-evidence dependence, and unregistered or
    ineligible voters are all reported here, whereas ``tally`` excludes
    the offending positions with reasons and tallies the rest.
    """
    errors: list[str] = []
    registry_errors = validate_registry(registry)
    errors.extend(f"registry: {e}" for e in registry_errors)
    if not isinstance(decision, dict):
        return errors + ["decision must be a JSON object"]

    unexpected = sorted(set(decision) - DECISION_KEYS)
    if unexpected:
        privilege = [k for k in unexpected if k in PRIVILEGE_KEYS]
        if privilege:
            errors.append(
                f"decision contains privilege-escalation keys {privilege}")
        other = [k for k in unexpected if k not in PRIVILEGE_KEYS]
        if other:
            errors.append(f"decision contains unexpected keys {other}")
    for field in ("decision_id", "policy_version", "title", "scope_domains",
                  "opened_at", "positions", "human_disposition"):
        if field not in decision:
            errors.append(f"decision is missing required field {field!r}")
    if "decision_id" in decision and (
            not isinstance(decision["decision_id"], str)
            or not decision["decision_id"].strip()):
        errors.append("decision_id must be a non-empty string")
    if "title" in decision and (not isinstance(decision["title"], str)
                                 or len(decision["title"]) > MAX_TITLE_CHARS):
        errors.append("title must be a string within size limits")
    if _injection_like(decision.get("title")):
        errors.append(
            "title contains instruction-like text (prompt-injection guard)")
    if "scope_domains" in decision:
        scope = decision["scope_domains"]
        if not _is_str_list(scope) or any(
                not DOMAIN_TOKEN_RE.match(s) for s in scope):
            errors.append(
                "scope_domains must be an array of controlled-vocabulary "
                "tokens")
        elif len(set(scope)) != len(scope):
            errors.append("scope_domains must not contain duplicates")
    if "opened_at" in decision and _parse_timestamp(
            decision["opened_at"]) is None:
        errors.append("opened_at must be an ISO-8601 timestamp with timezone")
    if "withdrawn_evidence_refs" in decision and not _is_str_list(
            decision["withdrawn_evidence_refs"]):
        errors.append("withdrawn_evidence_refs must be an array of strings")
    if isinstance(registry, dict):
        if decision.get("policy_version") != registry.get("policy_version"):
            errors.append(
                "decision policy_version "
                f"{decision.get('policy_version')!r} does not match registry "
                f"policy_version {registry.get('policy_version')!r} "
                "(stale policy version)")
        if "registry_hash" not in decision:
            errors.append(
                "decision registry_hash pin is required; an unpinned "
                "decision cannot be tallied as a recommendation")
        elif decision["registry_hash"] != registry_hash(registry):
            errors.append(
                "decision registry_hash does not match the supplied "
                "registry (stale registry cache)")

    disposition = decision.get("human_disposition")
    if disposition is not None:
        if not isinstance(disposition, dict):
            errors.append("human_disposition must be an object or null")
        else:
            extra = sorted(set(disposition) - HUMAN_DISPOSITION_KEYS)
            if extra:
                errors.append(
                    f"human_disposition contains unexpected keys {extra}")
            value = disposition.get("decision")
            if value is not None and value not in HUMAN_DISPOSITIONS:
                errors.append(
                    "human_disposition.decision must be one of "
                    f"{sorted(HUMAN_DISPOSITIONS)} or null")
            if value is not None and _parse_timestamp(
                    disposition.get("decided_at")) is None:
                errors.append(
                    "human_disposition.decided_at must be an ISO-8601 "
                    "timestamp with timezone when a disposition is recorded")
            if "rationale" in disposition and disposition["rationale"] \
                    is not None and not isinstance(
                        disposition["rationale"], str):
                errors.append("human_disposition.rationale must be a string")
            if _injection_like(disposition.get("rationale")):
                errors.append(
                    "human_disposition.rationale contains "
                    "instruction-like text (prompt-injection guard)")
            if value is not None and isinstance(registry, dict) and \
                    isinstance(decision.get("decision_id"), str):
                human = next((pp for pp in registry.get("participants", [])
                              if isinstance(pp, dict) and pp.get(
                                  "participant_class") == "human_operator"),
                             None)
                if human is None or not _attestation_valid(
                        human, disposition.get("attestation"),
                        disposition_content_hash(decision["decision_id"],
                                                 disposition),
                        "human-disposition"):
                    errors.append(
                        "human_disposition is unauthenticated: no valid "
                        "attestation bound to the human operator, "
                        "decision_id, and disposition content")

    positions = decision.get("positions")
    if not isinstance(positions, list):
        errors.append("positions must be an array")
        return errors
    if len(positions) > MAX_POSITIONS:
        errors.append(f"positions exceeds size limit {MAX_POSITIONS}")
    withdrawn_value = decision.get("withdrawn_evidence_refs")
    withdrawn = set(withdrawn_value) if _is_str_list(withdrawn_value) \
        else set()
    seen_canonical: dict[str, int] = {}
    for i, position in enumerate(positions):
        errors.extend(_position_errors(position, i))
        if not isinstance(position, dict) or not isinstance(registry, dict):
            continue
        if position.get("policy_version") is not None and \
                position["policy_version"] != registry.get("policy_version"):
            errors.append(
                f"positions[{i}] policy_version "
                f"{position['policy_version']!r} is stale against registry "
                f"policy_version {registry.get('policy_version')!r}")
        refs = position.get("evidence_refs")
        if _is_str_list(refs) and withdrawn.intersection(refs):
            errors.append(
                f"positions[{i}] depends on withdrawn evidence "
                f"{sorted(withdrawn.intersection(refs))}")
        canonical, reason = _effective_identity(registry, position)
        if canonical is None:
            errors.append(
                f"positions[{i}] participant "
                f"{position.get('participant_id')!r} cannot vote: {reason}")
            continue
        if canonical in seen_canonical:
            errors.append(
                f"positions[{i}] duplicates canonical identity "
                f"{canonical!r} already present at "
                f"positions[{seen_canonical[canonical]}] (one identity, "
                "one position)")
        else:
            seen_canonical[canonical] = i
        participant = _participants_by_id(registry).get(canonical, {})
        if participant.get("participant_class") == "human_operator":
            errors.append(
                f"positions[{i}] is the human operator; the human 51 is "
                "recorded via human_disposition, not positions")
        elif participant.get("status") != "approved" or \
                participant.get("eligible_to_vote") is not True:
            errors.append(
                f"positions[{i}] participant {canonical!r} is not an "
                "approved, eligible voter "
                f"(status={participant.get('status')!r}, "
                f"eligible_to_vote={participant.get('eligible_to_vote')!r})")
        if position.get("decision_id") != decision.get("decision_id"):
            errors.append(
                f"positions[{i}] decision_id does not match the decision "
                "(transplanted or unbound position)")
        submitted = _parse_timestamp(position.get("submitted_at"))
        opened = _parse_timestamp(decision.get("opened_at"))
        deadline = _parse_timestamp(decision.get("deadline")) \
            if decision.get("deadline") is not None else None
        if submitted is not None and opened is not None and \
                submitted < opened:
            errors.append(
                f"positions[{i}] submitted_at precedes opened_at")
        if submitted is not None and deadline is not None and \
                submitted > deadline:
            errors.append(
                f"positions[{i}] submitted_at is after the deadline")
        if submitted is not None and submitted > \
                datetime.now(timezone.utc) + CLOCK_SKEW:
            errors.append(
                f"positions[{i}] submitted_at is in the future")
        if participant.get("participant_class") != "human_operator" and \
                not _attestation_valid(
                    participant, position.get("attestation"),
                    position_content_hash(position), "position"):
            errors.append(
                f"positions[{i}] is unauthenticated: no valid attestation "
                f"bound to {canonical!r}, the decision_id, and the "
                "position content")
    return errors


def _effective_identity(registry: dict, position: dict):
    """Canonical identity a position counts as, or (None, reason).

    A subprocess/child position inherits its registered parent identity.
    A registered participant claiming a different parent, or any child
    claiming the human operator as parent, is an identity mismatch.
    """
    participant_id = position.get("participant_id")
    parent_id = position.get("parent_participant_id")
    canonical, reason = resolve_participant_id(registry, participant_id)
    if parent_id is None:
        return canonical, reason
    parent_canonical, parent_reason = resolve_participant_id(
        registry, parent_id)
    if parent_canonical is None:
        return None, f"unregistered_parent:{parent_reason}"
    parent = _participants_by_id(registry).get(parent_canonical, {})
    if parent.get("participant_class") == "human_operator":
        return None, "parent_is_human_operator"
    if canonical is None:
        if reason == "ambiguous_identity":
            return None, "ambiguous_identity"
        # Unregistered child process: inherits the parent identity.
        return parent_canonical, None
    if canonical != parent_canonical:
        return None, "identity_mismatch_parent"
    return canonical, None


# --------------------------------------------------------------------------
# Tally
# --------------------------------------------------------------------------

def _empty_result(decision: object, registry: object, status: str,
                  errors: list[str]) -> dict:
    disposition = None
    claimed = None
    if isinstance(decision, dict) and isinstance(
            decision.get("human_disposition"), dict):
        claimed = decision["human_disposition"].get("decision")
        # Only an authenticated disposition is ever reported as accepted;
        # _empty_result paths never accept one.
        disposition = None
    return {
        "decision_id": decision.get("decision_id")
        if isinstance(decision, dict) else None,
        "policy_version": decision.get("policy_version")
        if isinstance(decision, dict) else None,
        "registry_policy_version": registry.get("policy_version")
        if isinstance(registry, dict) else None,
        "registry_hash": registry_hash(registry)
        if isinstance(registry, dict) else None,
        "status": status,
        "recommendation": "none",
        "recommendation_reason": status,
        "quorum": {
            "met": False,
            "eligible_ai_identities": 0,
            "identity_ids": [],
            "organizational_domains": [],
            "required_identities": QUORUM_MIN_IDENTITIES,
            "required_domains": QUORUM_MIN_DOMAINS,
        },
        "totals": {
            "support": _weight_json(Fraction(0)),
            "oppose": _weight_json(Fraction(0)),
            "cast_ai_weight": _weight_json(Fraction(0)),
            "abstain_uncast": _weight_json(Fraction(0)),
            "chief_uncast": _weight_json(CHIEF_TOTAL),
            "pool_uncast": _weight_json(POOL_TOTAL),
            "uncast_ai_weight": _weight_json(AI_TOTAL),
            "total_ai_allocation": _weight_json(AI_TOTAL),
        },
        "counted_positions": [],
        "excluded_positions": [],
        "missing_eligible_ai": [],
        "missing_chief_offices": [],
        "human": {
            "weight": _weight_json(HUMAN_WEIGHT),
            "disposition": disposition,
            "disposition_claimed": claimed,
            "disposition_authenticated": False,
            "override": False,
            "decided_without_recommendation": False,
        },
        "errors": sorted(errors),
        "flags": [],
    }


def tally(decision: object, registry: object,
          expected_registry_hash: str | None = None,
          now: datetime | None = None) -> dict:
    """Compute the deterministic weighted AI tally for a decision.

    Pure function of (decision, registry): same inputs, same result,
    regardless of position order.  Invalid or ineligible positions are
    excluded with reasons; registry/policy/integrity failures fail closed
    with no recommendation.  ``expected_registry_hash`` (or a
    ``registry_hash`` field on the decision) pins the registry snapshot
    the decision was opened against -- a mismatch is a stale cache and
    fails closed.  The human disposition is reported separately and is
    always final; ``human.override`` marks a disposition that contradicts
    a quorum-backed AI recommendation.
    """
    registry_errors = validate_registry(registry)
    if registry_errors:
        return _empty_result(decision, registry, "invalid_registry",
                             [f"registry: {e}" for e in registry_errors])
    if not isinstance(decision, dict) or \
            not isinstance(decision.get("positions"), list) or \
            not _is_str_list(decision.get("scope_domains")) or \
            not isinstance(decision.get("decision_id"), str):
        return _empty_result(
            decision, registry, "invalid_decision",
            ["decision must be an object with decision_id, scope_domains "
             "array, and positions array"])
    unexpected = sorted(set(decision) - DECISION_KEYS)
    if unexpected:
        return _empty_result(
            decision, registry, "invalid_decision",
            [f"decision contains unexpected keys {unexpected}"])
    disposition_obj = decision.get("human_disposition")
    if disposition_obj is not None and (
            not isinstance(disposition_obj, dict)
            or set(disposition_obj) - HUMAN_DISPOSITION_KEYS
            or (disposition_obj.get("decision") is not None
                and disposition_obj.get("decision")
                not in HUMAN_DISPOSITIONS)):
        return _empty_result(
            decision, registry, "invalid_decision",
            ["human_disposition is malformed"])

    if len(decision["positions"]) > MAX_POSITIONS or \
            _injection_like(decision.get("title")) or \
            (isinstance(decision.get("title"), str)
             and len(decision["title"]) > MAX_TITLE_CHARS) or \
            any(not DOMAIN_TOKEN_RE.match(s)
                for s in decision["scope_domains"]) or \
            ("withdrawn_evidence_refs" in decision
             and decision["withdrawn_evidence_refs"] is not None
             and not _is_str_list(decision["withdrawn_evidence_refs"])) or \
            _parse_timestamp(decision.get("opened_at")) is None or \
            (decision.get("deadline") is not None
             and _parse_timestamp(decision.get("deadline")) is None):
        return _empty_result(
            decision, registry, "invalid_decision",
            ["decision fields are malformed, oversized, or contain "
             "instruction-like text; failing closed"])
    positions = decision["positions"]
    excluded: list[dict] = []
    errors: list[str] = []
    flags: list[str] = []

    def exclude(position: object, canonical, reason: str, detail: str = ""):
        pid = position.get("participant_id") \
            if isinstance(position, dict) else None
        excluded.append({
            "participant_id": pid,
            "canonical_id": canonical,
            "reason": reason,
            "detail": detail,
        })
        errors.append(f"{pid!r}: {reason}" + (f" ({detail})" if detail
                                              else ""))

    # Stale-cache / stale-policy gates: no position may count.
    pinned_hash = expected_registry_hash or decision.get("registry_hash")
    if pinned_hash is None:
        result = _empty_result(
            decision, registry, "missing_registry_hash_pin",
            ["no registry-hash pin supplied (decision registry_hash or "
             "expected_registry_hash); an unpinned tally cannot be a "
             "valid recommendation and fails closed"])
        for position in positions:
            exclude(position, None, "missing_registry_hash_pin")
        result["excluded_positions"] = _sort_excluded(excluded)
        result["errors"] = sorted(set(result["errors"] + errors))
        result["flags"] = ["missing_registry_hash_pin"]
        return result
    if pinned_hash != registry_hash(registry):
        result = _empty_result(
            decision, registry, "stale_registry_cache",
            ["registry hash mismatch: decision was opened against a "
             "different registry snapshot (stale cache); failing closed"])
        for position in positions:
            exclude(position, None, "stale_registry_cache")
        result["excluded_positions"] = _sort_excluded(excluded)
        result["errors"] = sorted(set(result["errors"] + errors))
        return result
    if decision.get("policy_version") != registry.get("policy_version"):
        result = _empty_result(
            decision, registry, "stale_policy_version",
            [f"decision policy_version {decision.get('policy_version')!r} "
             f"!= registry policy_version "
             f"{registry.get('policy_version')!r}; all positions are stale"])
        for position in positions:
            exclude(position, None, "stale_policy_version")
        result["excluded_positions"] = _sort_excluded(excluded)
        result["errors"] = sorted(set(result["errors"] + errors))
        return result

    by_id = _participants_by_id(registry)
    scope = set(decision["scope_domains"])
    withdrawn_value = decision.get("withdrawn_evidence_refs")
    withdrawn = set(withdrawn_value) if _is_str_list(withdrawn_value) \
        else set()
    opened_at = _parse_timestamp(decision["opened_at"])
    deadline = _parse_timestamp(decision["deadline"]) \
        if decision.get("deadline") is not None else None
    tally_now = now if now is not None else datetime.now(timezone.utc)

    # Per-position admissibility, before duplicate resolution.
    admissible: list[dict] = []
    for index, position in enumerate(positions):
        structural = _position_errors(position, index)
        if structural:
            pid = position.get("participant_id") \
                if isinstance(position, dict) else None
            canonical, _ = (resolve_participant_id(registry, pid)
                            if isinstance(position, dict) else (None, None))
            if any("privilege-escalation" in e or "self-assigns" in e
                   for e in structural):
                reason = "privilege_escalation_attempt"
                flags.append(f"privilege_escalation_attempt:{pid}")
            elif any("prompt-injection" in e for e in structural):
                reason = "prompt_injection_suspected"
                flags.append(f"prompt_injection_suspected:{pid}")
            else:
                reason = "invalid_position"
            exclude(position, canonical, reason, "; ".join(structural))
            continue
        if position.get("policy_version") is not None and \
                position["policy_version"] != registry["policy_version"]:
            canonical, _ = resolve_participant_id(
                registry, position["participant_id"])
            exclude(position, canonical, "stale_policy_version",
                    f"position policy_version "
                    f"{position['policy_version']!r}")
            continue
        canonical, reason = _effective_identity(registry, position)
        if canonical is None:
            if reason == "unregistered_participant":
                reason = "self_registration_attempt"
                flags.append(
                    f"self_registration_attempt:{position['participant_id']}")
            exclude(position, None, reason)
            continue
        participant = by_id[canonical]
        cls = participant["participant_class"]
        if cls == "human_operator":
            exclude(position, canonical, "human_position_recorded_separately",
                    "human 51 is recorded via human_disposition")
            continue
        if participant["status"] == "suspended":
            exclude(position, canonical, "participant_suspended")
            continue
        if participant["status"] == "candidate":
            exclude(position, canonical, "participant_candidate_not_approved")
            continue
        if participant["status"] == "advisory_only":
            exclude(position, canonical, "participant_advisory_only")
            continue
        if participant["eligible_to_vote"] is not True:
            exclude(position, canonical, "participant_not_eligible_to_vote")
            continue
        if scope and not scope.intersection(
                participant.get("decision_domains") or []):
            exclude(position, canonical, "not_relevant_to_scope",
                    f"decision_domains "
                    f"{participant.get('decision_domains')} do not intersect "
                    f"scope {sorted(scope)}")
            continue
        if position.get("decision_id") != decision["decision_id"]:
            exclude(position, canonical, "decision_id_mismatch",
                    "position is not bound to this decision "
                    "(transplanted or replayed from another decision)")
            continue
        submitted_at = _parse_timestamp(position["submitted_at"])
        if submitted_at < opened_at:
            exclude(position, canonical, "submitted_before_open")
            continue
        if deadline is not None and submitted_at > deadline:
            exclude(position, canonical, "submitted_after_deadline")
            continue
        if submitted_at > tally_now + CLOCK_SKEW:
            exclude(position, canonical, "submitted_in_future")
            continue
        if not _attestation_valid(participant, position.get("attestation"),
                                  position_content_hash(position),
                                  "position"):
            exclude(position, canonical, "unauthenticated_position",
                    "no valid attestation bound to the canonical "
                    "identity, decision_id, and position content; "
                    "claimed identity alone never counts")
            flags.append(f"unauthenticated_position:{canonical}")
            continue
        refs = set(position.get("evidence_refs") or [])
        if withdrawn.intersection(refs):
            exclude(position, canonical, "evidence_withdrawn",
                    f"depends on withdrawn evidence "
                    f"{sorted(withdrawn.intersection(refs))}")
            continue
        admissible.append({
            "index": index,
            "position": position,
            "canonical_id": canonical,
            "participant": participant,
            "submitted_at": _parse_timestamp(position["submitted_at"]),
        })

    # One canonical identity, one position: latest submission wins.
    counted: list[dict] = []
    by_canonical: dict[str, list[dict]] = {}
    for item in admissible:
        by_canonical.setdefault(item["canonical_id"], []).append(item)
    for canonical in sorted(by_canonical):
        group = by_canonical[canonical]
        if len(group) == 1:
            counted.append(group[0])
            continue
        latest = max(item["submitted_at"] for item in group)
        winners = [i for i in group if i["submitted_at"] == latest]
        winner_positions = {i["position"]["position"] for i in winners}
        if len(winner_positions) > 1:
            for item in group:
                exclude(item["position"], canonical,
                        "conflicting_duplicate_positions",
                        "same canonical identity submitted conflicting "
                        "positions at the latest timestamp; none counts")
            continue
        # Deterministic winner among identical latest submissions.
        winners.sort(key=lambda i: canonical_json(i["position"]))
        counted.append(winners[0])
        for item in group:
            if item is winners[0]:
                continue
            replay = item["position"]["position"] == \
                winners[0]["position"]["position"]
            exclude(item["position"], canonical,
                    "duplicate_replayed_position" if replay
                    else "duplicate_superseded_position",
                    "one canonical identity may cast at most one position "
                    "per decision (aliases, retries, provider fallback, "
                    "and subprocesses do not multiply weight)")

    # Weights: chiefs 8 each; pool 25 shared equally among counted pool
    # identities (abstainers occupy a share that remains uncast).
    pool_counted = [c for c in counted
                    if c["participant"]["participant_class"]
                    == "registered_agent_pool"]
    pool_share = (POOL_TOTAL / len(pool_counted)) if pool_counted \
        else Fraction(0)

    support = oppose = abstain_uncast = Fraction(0)
    chief_cast = pool_cast = Fraction(0)
    counted_json: list[dict] = []
    for item in sorted(counted, key=lambda c: c["canonical_id"]):
        participant = item["participant"]
        cls = participant["participant_class"]
        stance = item["position"]["position"]
        full_weight = CHIEF_WEIGHT if cls == "chief_office" else pool_share
        cast_weight = Fraction(0) if stance == "abstain" else full_weight
        if stance == "support":
            support += cast_weight
        elif stance == "oppose":
            oppose += cast_weight
        else:
            abstain_uncast += full_weight
        if cls == "chief_office":
            chief_cast += cast_weight
        else:
            pool_cast += cast_weight
        counted_json.append({
            "canonical_id": item["canonical_id"],
            "participant_class": cls,
            "organizational_domain": participant["organizational_domain"],
            "position": stance,
            "weight": _weight_json(cast_weight),
            "share": _weight_json(full_weight),
            "submitted_via": item["position"]["participant_id"],
            "parent_participant_id":
                item["position"].get("parent_participant_id"),
            "provider": item["position"].get("provider"),
        })

    substantive = [c for c in counted
                   if c["position"]["position"] != "abstain"]
    identity_ids = sorted({c["canonical_id"] for c in substantive})
    domains = sorted({c["participant"]["organizational_domain"]
                      for c in substantive})
    quorum_met = len(identity_ids) >= QUORUM_MIN_IDENTITIES and \
        len(domains) >= QUORUM_MIN_DOMAINS

    if not quorum_met:
        status, recommendation, reason = (
            "incomplete_quorum_not_met", "none", "quorum_not_met")
    elif support == oppose == 0:
        status, recommendation, reason = (
            "incomplete_quorum_not_met", "none", "no_substantive_positions")
    elif support == oppose:
        status, recommendation, reason = "ok", "none", "tie"
    elif support > oppose:
        status, recommendation, reason = "ok", "support", "ai_weight_majority"
    else:
        status, recommendation, reason = "ok", "oppose", "ai_weight_majority"

    claimed_disposition = disposition_obj.get("decision") \
        if isinstance(disposition_obj, dict) else None
    disposition = None
    disposition_authenticated = False
    if claimed_disposition is not None:
        human_participant = next(
            (pp for pp in registry["participants"]
             if pp["participant_class"] == "human_operator"), None)
        decided_at = _parse_timestamp(disposition_obj.get("decided_at"))
        if human_participant is not None and decided_at is not None \
                and decided_at >= opened_at \
                and decided_at <= tally_now + CLOCK_SKEW \
                and not _injection_like(disposition_obj.get("rationale")) \
                and _attestation_valid(
                    human_participant, disposition_obj.get("attestation"),
                    disposition_content_hash(decision["decision_id"],
                                             disposition_obj),
                    "human-disposition"):
            disposition = claimed_disposition
            disposition_authenticated = True
        else:
            flags.append("unauthenticated_human_disposition")
            errors.append(
                "human_disposition claimed but unauthenticated or "
                "malformed; not accepted")
    override = (recommendation == "support" and disposition == "reject") or \
        (recommendation == "oppose" and disposition == "approve")

    counted_ids = set(identity_ids)
    missing_ai: list[str] = []
    missing_chiefs: list[str] = []
    for participant in registry["participants"]:
        if participant["participant_class"] == "human_operator":
            continue
        if participant["status"] != "approved" or \
                participant["eligible_to_vote"] is not True:
            continue
        if scope and not scope.intersection(
                participant.get("decision_domains") or []):
            continue
        if participant["canonical_id"] not in counted_ids:
            missing_ai.append(participant["canonical_id"])
            if participant["participant_class"] == "chief_office":
                missing_chiefs.append(participant["canonical_id"])

    result = _empty_result(decision, registry, status, errors)
    result.update({
        "recommendation": recommendation,
        "recommendation_reason": reason,
        "quorum": {
            "met": quorum_met,
            "eligible_ai_identities": len(identity_ids),
            "identity_ids": identity_ids,
            "organizational_domains": domains,
            "required_identities": QUORUM_MIN_IDENTITIES,
            "required_domains": QUORUM_MIN_DOMAINS,
        },
        "totals": {
            "support": _weight_json(support),
            "oppose": _weight_json(oppose),
            "cast_ai_weight": _weight_json(support + oppose),
            "abstain_uncast": _weight_json(abstain_uncast),
            "chief_uncast": _weight_json(CHIEF_TOTAL - chief_cast),
            "pool_uncast": _weight_json(POOL_TOTAL - pool_cast),
            "uncast_ai_weight": _weight_json(AI_TOTAL - support - oppose),
            "total_ai_allocation": _weight_json(AI_TOTAL),
        },
        "counted_positions": counted_json,
        "excluded_positions": _sort_excluded(excluded),
        "missing_eligible_ai": sorted(missing_ai),
        "missing_chief_offices": sorted(missing_chiefs),
        "human": {
            "weight": _weight_json(HUMAN_WEIGHT),
            "disposition": disposition,
            "disposition_claimed": claimed_disposition,
            "disposition_authenticated": disposition_authenticated,
            "override": override,
            "decided_without_recommendation":
                disposition in ("approve", "reject")
                and recommendation == "none",
        },
        "errors": sorted(set(errors)),
        "flags": sorted(set(flags)),
        "authentication": {
            "counted_positions_authenticated": True,
            "human_disposition_authenticated": disposition_authenticated,
            "note": "counted positions carry verified attestations; "
                    "absent verification material in the registry, no "
                    "position can count and no disposition is accepted",
        },
    })
    return result


def _sort_excluded(excluded: list[dict]) -> list[dict]:
    return sorted(excluded, key=lambda e: (
        str(e.get("participant_id")), str(e.get("canonical_id")),
        e["reason"], e["detail"]))


# --------------------------------------------------------------------------
# Append-only decision history (hash-chained JSONL)
# --------------------------------------------------------------------------

def _strict_json_loads(text: str):
    def no_duplicates(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate key {key!r}")
            obj[key] = value
        return obj

    def no_constants(name):
        raise ValueError(f"non-JSON constant {name}")

    return json.loads(text, object_pairs_hook=no_duplicates,
                      parse_constant=no_constants)


def _strict_json_loads(text: str):
    def no_duplicates(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate key {key!r}")
            obj[key] = value
        return obj

    def no_constants(name):
        raise ValueError(f"non-JSON constant {name}")

    return json.loads(text, object_pairs_hook=no_duplicates,
                      parse_constant=no_constants)


def _history_records(path: Path) -> tuple[list[dict], list[str]]:
    if path.is_symlink():
        return [], [f"history path is a symlink; refusing: {path}"]
    if not path.exists():
        return [], [f"history file does not exist: {path}"]
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return [], [f"history unreadable: {exc}"]
    if len(raw) > MAX_HISTORY_BYTES:
        return [], ["history exceeds size limit"]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return [], ["history is not valid UTF-8"]
    if not text.strip():
        return [], ["history is empty; an empty audit trail proves nothing"]
    records: list[dict] = []
    errors: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            errors.append(f"line {lineno}: blank line in history")
            continue
        try:
            record = _strict_json_loads(line)
        except (json.JSONDecodeError, ValueError) as exc:
            errors.append(f"line {lineno}: invalid JSON ({exc})")
            continue
        if not isinstance(record, dict):
            errors.append(f"line {lineno}: record must be a JSON object")
            continue
        records.append(record)
    return records, errors


def history_anchor(path: str | Path) -> dict:
    """Return {count, head_hash} for external anchoring of a history.

    The anchor must be held outside the writable store (human-held or
    separately controlled); verifying against it detects tail
    truncation, fork, and wholesale rewrite, which the hash chain alone
    cannot.
    """
    records, errors = _history_records(Path(path))
    if errors or not records:
        raise ValueError(
            "cannot anchor a history that fails to parse: "
            + "; ".join(errors or ["empty"]))
    return {"count": len(records), "head_hash": records[-1]["entry_hash"]}


def verify_history(path: str | Path,
                   expected_head_hash: str | None = None,
                   expected_count: int | None = None) -> list[str]:
    """Verify a hash-chained history file; [] means intact.

    Detects tampering (content/entry hash mismatch), sequence gaps,
    reordering (prev_hash chain break), duplicate sequence numbers,
    replayed entries, duplicate JSON keys, and non-JSON constants.
    When ``expected_head_hash``/``expected_count`` (an externally held
    anchor, see :func:`history_anchor`) are supplied, tail truncation,
    extension beyond the anchor, fork, and wholesale rewrite are also
    detected.  Without an anchor, truncation/rewrite are undetectable
    in principle and callers must not claim otherwise.
    """
    path = Path(path)
    records, errors = _history_records(path)
    if errors and not records:
        return errors
    seen_seq: set[int] = set()
    seen_replay: set[tuple] = set()
    prev_hash = GENESIS_HASH
    for index, record in enumerate(records):
        lineno = index + 1
        if set(record) != _HISTORY_KEYS:
            errors.append(
                f"line {lineno}: record keys must be exactly "
                f"{sorted(_HISTORY_KEYS)}")
            continue
        seq = record["seq"]
        if type(seq) is not int:
            errors.append(f"line {lineno}: seq must be an integer")
            continue
        if seq in seen_seq:
            errors.append(f"line {lineno}: duplicate seq {seq} (replay)")
        seen_seq.add(seq)
        if seq != index + 1:
            errors.append(
                f"line {lineno}: sequence gap or reordering "
                f"(expected seq {index + 1}, got {seq})")
        if record["prev_hash"] != prev_hash:
            errors.append(
                f"line {lineno}: prev_hash chain break "
                "(reordering, deletion, or tampering)")
        entry = record["entry"]
        if not isinstance(entry, dict) or not isinstance(
                entry.get("decision_id"), str) or not entry["decision_id"] \
                or not isinstance(entry.get("event_type"), str) \
                or not entry["event_type"]:
            errors.append(
                f"line {lineno}: entry must be an object with string "
                "decision_id and event_type")
            prev_hash = record.get("entry_hash", prev_hash)
            continue
        try:
            content_hash = _sha256_text(canonical_json(entry))
        except (TypeError, ValueError):
            errors.append(
                f"line {lineno}: entry is not strict-JSON serializable")
            prev_hash = record.get("entry_hash", prev_hash)
            continue
        if record["content_hash"] != content_hash:
            errors.append(
                f"line {lineno}: content_hash mismatch (entry tampered)")
        entry_hash = _sha256_text(canonical_json({
            "seq": seq, "prev_hash": record["prev_hash"],
            "content_hash": record["content_hash"], "entry": entry,
        }))
        if record["entry_hash"] != entry_hash:
            errors.append(
                f"line {lineno}: entry_hash mismatch (record tampered)")
        replay_key = (entry["decision_id"], entry["event_type"],
                      record["content_hash"])
        if replay_key in seen_replay:
            errors.append(
                f"line {lineno}: replayed entry for decision "
                f"{entry['decision_id']!r} (duplicate decision_id + "
                "content hash)")
        seen_replay.add(replay_key)
        prev_hash = record["entry_hash"]
    if expected_count is not None and len(records) != expected_count:
        errors.append(
            f"history length {len(records)} does not match anchored "
            f"count {expected_count} (truncation, extension, or fork)")
    if expected_head_hash is not None:
        head = records[-1].get("entry_hash") if records else None
        if head != expected_head_hash:
            errors.append(
                "history head hash does not match the externally held "
                "anchor (truncation, fork, or wholesale rewrite)")
    return errors


class _FileLock:
    """Exclusive advisory lock on a sidecar lock file (POSIX/Windows)."""

    def __init__(self, path: Path):
        self._lock_path = path.with_name(path.name + ".lock")
        self._handle = None

    def __enter__(self):
        self._lock_path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = self._lock_path.open("a+")
        try:
            import fcntl
            fcntl.flock(self._handle.fileno(), fcntl.LOCK_EX)
        except ImportError:  # pragma: no cover - Windows fallback
            import msvcrt
            msvcrt.locking(self._handle.fileno(), msvcrt.LK_LOCK, 1)
        return self

    def __exit__(self, *exc):
        try:
            import fcntl
            fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
        except ImportError:  # pragma: no cover
            import msvcrt
            msvcrt.locking(self._handle.fileno(), msvcrt.LK_UNLCK, 1)
        self._handle.close()
        return False


def append_history(path: str | Path, entry: dict,
                   expected_head_hash: str | None = None,
                   expected_count: int | None = None) -> dict:
    """Append ``entry`` to the hash-chained history at ``path``.

    The entry must carry string ``decision_id`` and ``event_type``.
    Refuses -- raising ``ValueError`` -- symlinked paths, malformed or
    non-strict-JSON entries (including NaN/Infinity), extending a
    history that fails verification, appending a replay, or appending
    when the current head/count does not match a supplied external
    anchor (fork detection).  The read-verify-append sequence runs
    under an exclusive file lock so concurrent appends cannot fork.
    Returns the stored record; record its ``entry_hash`` in the
    external anchor as part of the human disposition step.
    """
    path = Path(path)
    if path.is_symlink():
        raise ValueError(f"history path is a symlink; refusing: {path}")
    if not isinstance(entry, dict) or not isinstance(
            entry.get("decision_id"), str) or not entry["decision_id"] \
            or not isinstance(entry.get("event_type"), str) \
            or not entry["event_type"]:
        raise ValueError(
            "history entry must be an object with string decision_id "
            "and event_type")
    try:
        encoded_entry = canonical_json(entry)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"history entry is not strict-JSON serializable: {exc}"
        ) from exc
    if len(encoded_entry) > MAX_RATIONALE_CHARS * 50:
        raise ValueError("history entry exceeds size limit")
    content_hash = _sha256_text(encoded_entry)

    with _FileLock(path):
        if path.exists() and path.stat().st_size > 0:
            problems = verify_history(
                path, expected_head_hash=expected_head_hash,
                expected_count=expected_count)
            if problems:
                raise ValueError(
                    "refusing to append to a history that fails "
                    "verification or anchor check: " + "; ".join(problems))
            records, _ = _history_records(path)
            for record in records:
                existing = record["entry"]
                if (existing.get("decision_id"),
                        existing.get("event_type"),
                        record["content_hash"]) == (
                        entry["decision_id"], entry["event_type"],
                        content_hash):
                    raise ValueError(
                        f"replayed history entry for decision "
                        f"{entry['decision_id']!r}; refusing to append")
            seq = records[-1]["seq"] + 1
            prev_hash = records[-1]["entry_hash"]
        else:
            if expected_count not in (None, 0) or \
                    expected_head_hash not in (None, GENESIS_HASH):
                raise ValueError(
                    "anchor expects an existing history but none exists "
                    "(truncation or fork)")
            seq, prev_hash = 1, GENESIS_HASH

        record = {
            "seq": seq,
            "prev_hash": prev_hash,
            "content_hash": content_hash,
            "entry": entry,
        }
        record["entry_hash"] = _sha256_text(canonical_json({
            "seq": seq, "prev_hash": prev_hash,
            "content_hash": content_hash, "entry": entry,
        }))
        path.parent.mkdir(parents=True, exist_ok=True)
        original_size = path.stat().st_size if path.exists() else 0
        try:
            with path.open("a", encoding="utf-8") as handle:
                handle.write(canonical_json(record) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        except OSError:
            # Full-disk / store failure mid-write must not leave a
            # partial line poisoning the chain: roll the file back to
            # its pre-append size so the anchored state stays intact
            # and the append can be retried exactly once.  If the
            # rollback itself fails, the partial line remains and
            # verification fails closed until backup restore.
            try:
                with path.open("r+b") as handle:
                    handle.truncate(original_size)
                    handle.flush()
                    os.fsync(handle.fileno())
            except OSError:
                pass
            raise
        return record
