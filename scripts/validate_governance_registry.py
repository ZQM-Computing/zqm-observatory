#!/usr/bin/env python3
"""Thin CLI over governance.py: validate a registry (and optionally a
decision, or print its tally).  Exit 0 = valid / tally produced,
1 = validation errors, 2 = usage or unreadable input.

Usage:
    validate_governance_registry.py REGISTRY.json
    validate_governance_registry.py REGISTRY.json --decision DECISION.json
    validate_governance_registry.py REGISTRY.json --tally DECISION.json
    validate_governance_registry.py --verify-history HISTORY.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from governance import history_anchor, tally, validate_decision, validate_registry, verify_history  # noqa: E402


def _load_strict(path: str):
    """Load JSON, rejecting duplicate object keys."""
    def no_duplicates(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate key {key!r}")
            obj[key] = value
        return obj
    def no_constants(name):
        raise ValueError(f"non-JSON constant {name}")
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      object_pairs_hook=no_duplicates,
                      parse_constant=no_constants)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", nargs="?", help="participant registry JSON")
    parser.add_argument("--decision", help="decision JSON to validate")
    parser.add_argument("--tally", help="decision JSON to tally (prints JSON)")
    parser.add_argument("--verify-history", help="history JSONL to verify")
    parser.add_argument("--expected-head",
                        help="externally anchored history head hash")
    parser.add_argument("--expected-count", type=int,
                        help="externally anchored history entry count")
    parser.add_argument("--history-anchor",
                        help="print count/head_hash anchor for a history")
    args = parser.parse_args(argv)

    try:
        if args.history_anchor:
            print(json.dumps(history_anchor(args.history_anchor),
                             sort_keys=True))
            return 0
        if args.verify_history:
            errors = verify_history(
                args.verify_history,
                expected_head_hash=args.expected_head,
                expected_count=args.expected_count)
            for error in errors:
                print(f"ERROR: {error}")
            if not errors:
                print("history intact")
            return 1 if errors else 0
        if not args.registry:
            parser.error("a registry path is required")
        registry = _load_strict(args.registry)
        if args.tally:
            result = tally(_load_strict(args.tally), registry)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0 if result["status"] in (
                "ok", "incomplete_quorum_not_met") else 1
        errors = validate_registry(registry)
        if args.decision:
            errors = validate_decision(_load_strict(args.decision), registry)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    for error in errors:
        print(f"ERROR: {error}")
    if not errors:
        print("valid")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
