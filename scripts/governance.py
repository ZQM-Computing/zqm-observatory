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
* An abstention is an attributable position: it counts toward the
  eligible-AI quorum (identity and organizational domain), but its weight
  is uncast.  For the shared pool, the abstainer occupies an equal share
  that stays uncast; it is not redistributed to the other pool voters.
* Pool shares are equal among eligible, scope-relevant pool identities who
  submitted an attributable position (support, oppose, or abstain).
  Eligible pool identities who submit nothing do not dilute the shares of
  those who did; a Chief office that submits nothing leaves its 8 points
  uncast and they are never transferred.
* Scope relevance (``decision_domains`` intersecting the decision's
  ``scope_domains``; empty scope means all domains) filters the shared
  pool.  Chief office seats are domain assessments and are not filtered
  by scope.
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

import hashlib
import json
import os
import re
from datetime import datetime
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
    "participant_id", "role", "position", "rationale", "evidence_refs",
    "submitted_at", "parent_participant_id", "provider", "policy_version",
}
HUMAN_DISPOSITION_KEYS = {"decision", "rationale", "decided_at"}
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
    "approval", "notes",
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

GENESIS_HASH = "0" * 64
_HISTORY_KEYS = {"seq", "prev_hash", "entry_hash", "content_hash", "entry"}


# --------------------------------------------------------------------------
# Canonical JSON / hashing helpers
# --------------------------------------------------------------------------

def canonical_json(value: object) -> str:
    """Stable JSON encoding used for every hash in this module."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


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
    return {"weight": round(float(weight), 6), "fraction": str(weight)}


# --------------------------------------------------------------------------
# Registry validation
# --------------------------------------------------------------------------

def validate_registry(registry: object) -> list[str]:
    """Return structural/policy errors in a participant registry ([] = ok).

    Fail-closed: activation flags must all be false (activation is a
    reserved human decision, out of scope here), the allocation must be
    exactly 51/8/8/8/25, identities and aliases must be unambiguous, and
    only approved + eligible participants may carry voting weight.
    """
    errors: list[str] = []
    if not isinstance(registry, dict):
        return ["registry must be a JSON object"]

    if type(registry.get("schema_version")) is not int or \
            registry.get("schema_version") != SUPPORTED_SCHEMA_VERSION:
        errors.append(
            f"schema_version must be integer {SUPPORTED_SCHEMA_VERSION}")
    if registry.get("policy_version") != SUPPORTED_POLICY_VERSION:
        errors.append(
            f"policy_version must be {SUPPORTED_POLICY_VERSION!r} "
            f"(got {registry.get('policy_version')!r}); a different policy "
            "version is stale or unsupported and fails closed")
    if not isinstance(registry.get("registry_status"), str) or \
            not registry["registry_status"].strip():
        errors.append("registry_status must be a non-empty string")

    activation = registry.get("activation")
    if not isinstance(activation, dict) or not activation:
        errors.append("activation must be an object of boolean flags")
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

    canonical_ids: dict[str, int] = {}
    alias_owner: dict[str, str] = {}
    humans: list[dict] = []
    chiefs: list[dict] = []

    for i, p in enumerate(participants):
        where = f"participants[{i}]"
        if not isinstance(p, dict):
            errors.append(f"{where} must be an object")
            continue
        missing = sorted(PARTICIPANT_REQUIRED - set(p))
        if missing:
            errors.append(f"{where} is missing required fields {missing}")
            continue
        cid = p["canonical_id"]
        if not isinstance(cid, str) or not cid.strip():
            errors.append(f"{where}.canonical_id must be a non-empty string")
            continue
        where = f"participant {cid!r}"
        if cid in canonical_ids:
            errors.append(f"duplicate canonical_id {cid!r}")
        canonical_ids[cid] = canonical_ids.get(cid, 0) + 1

        for field in ("display_name", "owner", "origin", "role",
                      "organizational_domain", "notes"):
            if not isinstance(p[field], str):
                errors.append(f"{where}.{field} must be a string")
        if isinstance(p.get("organizational_domain"), str) and \
                not p["organizational_domain"].strip():
            errors.append(f"{where}.organizational_domain must be non-empty")
        for field in ("aliases", "capabilities", "decision_domains"):
            if not _is_str_list(p[field]):
                errors.append(f"{where}.{field} must be an array of strings")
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
        if p["approval"] is not None and not isinstance(p["approval"], dict):
            errors.append(f"{where}.approval must be an object or null")

        if _is_str_list(p.get("aliases")):
            for alias in p["aliases"]:
                if not alias.strip():
                    errors.append(f"{where} has an empty alias")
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

        # Only approved + eligible participants may vote / carry weight.
        if eligible is True and status != "approved":
            errors.append(
                f"{where} is eligible_to_vote but status is {status!r}; "
                "only approved participants may vote")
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
        if status == "approved" and cls != "human_operator" and \
                not isinstance(p["approval"], dict):
            errors.append(
                f"{where} is approved but has no approval record; approval "
                "is a human act and must be recorded")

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
    for field in ("participant_id", "role", "position", "rationale",
                  "evidence_refs", "submitted_at"):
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
            or not position["rationale"].strip()):
        errors.append(f"{where}.rationale must be a non-empty string")
    if "evidence_refs" in position and not _is_str_list(
            position["evidence_refs"]):
        errors.append(f"{where}.evidence_refs must be an array of strings")
    if "submitted_at" in position and _parse_timestamp(
            position["submitted_at"]) is None:
        errors.append(
            f"{where}.submitted_at must be an ISO-8601 timestamp with "
            "timezone")
    for field in ("parent_participant_id", "provider", "policy_version"):
        if field in position and position[field] is not None and \
                not isinstance(position[field], str):
            errors.append(f"{where}.{field} must be a string")
    rationale = position.get("rationale")
    if isinstance(rationale, str) and any(
            pat.search(rationale) for pat in _INJECTION_PATTERNS):
        errors.append(
            f"{where}.rationale contains instruction-like text aimed at "
            "the tally (prompt-injection guard)")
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
    if "title" in decision and not isinstance(decision["title"], str):
        errors.append("title must be a string")
    if "scope_domains" in decision and not _is_str_list(
            decision["scope_domains"]):
        errors.append("scope_domains must be an array of strings")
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
        if "registry_hash" in decision and decision["registry_hash"] != \
                registry_hash(registry):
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

    positions = decision.get("positions")
    if not isinstance(positions, list):
        errors.append("positions must be an array")
        return errors
    withdrawn = set(decision.get("withdrawn_evidence_refs") or [])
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
    if isinstance(decision, dict) and isinstance(
            decision.get("human_disposition"), dict):
        disposition = decision["human_disposition"].get("decision")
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
            "override": False,
            "decided_without_recommendation": disposition in
            ("approve", "reject"),
        },
        "errors": sorted(errors),
        "flags": [],
    }


def tally(decision: object, registry: object,
          expected_registry_hash: str | None = None) -> dict:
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
    if pinned_hash is not None and pinned_hash != registry_hash(registry):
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
    withdrawn = set(decision.get("withdrawn_evidence_refs") or [])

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
        if cls == "registered_agent_pool" and scope and not scope.intersection(
                participant.get("decision_domains") or []):
            exclude(position, canonical, "not_relevant_to_scope",
                    f"decision_domains "
                    f"{participant.get('decision_domains')} do not intersect "
                    f"scope {sorted(scope)}")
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
        winners.sort(key=lambda i: (i["position"]["participant_id"],
                                    i["index"]))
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

    identity_ids = sorted({c["canonical_id"] for c in counted})
    domains = sorted({c["participant"]["organizational_domain"]
                      for c in counted})
    quorum_met = len(identity_ids) >= QUORUM_MIN_IDENTITIES and \
        len(domains) >= QUORUM_MIN_DOMAINS

    if not quorum_met:
        status, recommendation, reason = (
            "incomplete_quorum_not_met", "none", "quorum_not_met")
    elif support == oppose == 0:
        status, recommendation, reason = "ok", "none", "no_cast_weight"
    elif support == oppose:
        status, recommendation, reason = "ok", "none", "tie"
    elif support > oppose:
        status, recommendation, reason = "ok", "support", "ai_weight_majority"
    else:
        status, recommendation, reason = "ok", "oppose", "ai_weight_majority"

    disposition = disposition_obj.get("decision") \
        if isinstance(disposition_obj, dict) else None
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
        if participant["participant_class"] == "registered_agent_pool" \
                and scope and not scope.intersection(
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
            "override": override,
            "decided_without_recommendation":
                disposition in ("approve", "reject")
                and recommendation == "none",
        },
        "errors": sorted(set(errors)),
        "flags": sorted(set(flags)),
    })
    return result


def _sort_excluded(excluded: list[dict]) -> list[dict]:
    return sorted(excluded, key=lambda e: (
        str(e.get("participant_id")), str(e.get("canonical_id")),
        e["reason"], e["detail"]))


# --------------------------------------------------------------------------
# Append-only decision history (hash-chained JSONL)
# --------------------------------------------------------------------------

def _history_records(path: Path) -> tuple[list[dict], list[str]]:
    if not path.exists():
        return [], [f"history file does not exist: {path}"]
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return [], ["history is empty; an empty audit trail proves nothing"]
    records: list[dict] = []
    errors: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            errors.append(f"line {lineno}: blank line in history")
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {lineno}: invalid JSON ({exc.msg})")
            continue
        if not isinstance(record, dict):
            errors.append(f"line {lineno}: record must be a JSON object")
            continue
        records.append(record)
    return records, errors


def verify_history(path: str | Path) -> list[str]:
    """Verify a hash-chained history file; [] means intact.

    Detects tampering (content/entry hash mismatch), sequence gaps,
    reordering (prev_hash chain break), duplicate sequence numbers, and
    replayed entries (same decision_id + event_type + content hash).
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
                entry.get("decision_id"), str) or not entry["decision_id"]:
            errors.append(
                f"line {lineno}: entry must be an object with a "
                "decision_id")
            prev_hash = record.get("entry_hash", prev_hash)
            continue
        content_hash = _sha256_text(canonical_json(entry))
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
        replay_key = (entry["decision_id"], entry.get("event_type"),
                      record["content_hash"])
        if replay_key in seen_replay:
            errors.append(
                f"line {lineno}: replayed entry for decision "
                f"{entry['decision_id']!r} (duplicate decision_id + "
                "content hash)")
        seen_replay.add(replay_key)
        prev_hash = record["entry_hash"]
    return errors


def append_history(path: str | Path, entry: dict) -> dict:
    """Append ``entry`` to the hash-chained history at ``path``.

    The entry must carry a ``decision_id`` (and should carry an
    ``event_type`` so successive events for one decision are distinct).
    Refuses -- raising ``ValueError`` -- to extend a history that fails
    verification or to append a replay of an existing entry.  Returns the
    stored record (seq, prev_hash, entry_hash, content_hash, entry).
    """
    path = Path(path)
    if not isinstance(entry, dict) or not isinstance(
            entry.get("decision_id"), str) or not entry["decision_id"]:
        raise ValueError("history entry must be an object with a decision_id")
    # Canonical-JSON serializability is part of the integrity contract.
    content_hash = _sha256_text(canonical_json(entry))

    if path.exists() and path.read_text(encoding="utf-8").strip():
        problems = verify_history(path)
        if problems:
            raise ValueError(
                "refusing to append to a history that fails verification: "
                + "; ".join(problems))
        records, _ = _history_records(path)
        for record in records:
            existing = record["entry"]
            if (existing.get("decision_id"), existing.get("event_type"),
                    record["content_hash"]) == (
                    entry["decision_id"], entry.get("event_type"),
                    content_hash):
                raise ValueError(
                    f"replayed history entry for decision "
                    f"{entry['decision_id']!r}; refusing to append")
        seq = records[-1]["seq"] + 1
        prev_hash = records[-1]["entry_hash"]
    else:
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
    with path.open("a", encoding="utf-8") as handle:
        handle.write(canonical_json(record) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    return record
