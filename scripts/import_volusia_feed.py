#!/usr/bin/env python3
"""Import a Project Volusia indicator feed (internal consumer contract v1).

The feed is produced by ZQM-Computing/project-volusia
(``Tools/volusia_data/export_feed.py``; contract:
``docs/consumer-contract.md`` in that repo). Boundary: the feed is
INTERNAL ONLY. This importer validates provenance and counts and writes
the imported records to an operator-chosen output path. Do not commit a
real feed or imported output to this public repository; the committed
fixture is synthetic.

Validation is fail-closed: wrong feed name/version, count mismatch,
missing/empty provenance (source, vintage, fetched_at), unparseable
timestamps, or category drift all raise ``ValueError``.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

FEED_NAME = "project-volusia-indicators"
FEED_VERSION = 1
REQUIRED_FIELDS = (
    "name", "value", "unit", "category", "source", "source_url",
    "vintage", "fetched_at", "description", "checksum",
)
PROVENANCE_FIELDS = ("source", "vintage", "fetched_at")


def _parse_ts(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} must be a non-empty ISO-8601 string")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} is not parseable ISO-8601: {value!r}") from exc


def import_feed(feed: dict[str, Any]) -> dict[str, Any]:
    """Validate a feed dict and return the imported record set + summary."""
    if not isinstance(feed, dict):
        raise ValueError("feed must be a JSON object")
    if feed.get("feed") != FEED_NAME:
        raise ValueError(f"unexpected feed name: {feed.get('feed')!r}")
    if feed.get("version") != FEED_VERSION:
        raise ValueError(f"unsupported feed version: {feed.get('version')!r}")
    _parse_ts(feed.get("generated_at"), "generated_at")
    indicators = feed.get("indicators")
    if not isinstance(indicators, list) or not indicators:
        raise ValueError("indicators must be a non-empty list")
    if feed.get("indicator_count") != len(indicators):
        raise ValueError(
            f"indicator_count {feed.get('indicator_count')!r} != {len(indicators)} records"
        )
    seen: set[str] = set()
    imported = []
    for record in indicators:
        if not isinstance(record, dict):
            raise ValueError("each indicator must be an object")
        missing = [f for f in REQUIRED_FIELDS if f not in record]
        if missing:
            raise ValueError(f"indicator {record.get('name')!r} missing {missing}")
        for field in PROVENANCE_FIELDS:
            if not str(record[field]).strip():
                raise ValueError(
                    f"indicator {record.get('name')!r} has empty provenance field {field}"
                )
        _parse_ts(record["fetched_at"], f"fetched_at[{record['name']}]")
        if record["name"] in seen:
            raise ValueError(f"duplicate indicator name: {record['name']!r}")
        seen.add(record["name"])
        imported.append({f: record[f] for f in REQUIRED_FIELDS})
    categories = sorted({r["category"] for r in imported})
    if feed.get("categories") != categories:
        raise ValueError(
            f"categories {feed.get('categories')!r} != derived {categories!r}"
        )
    return {
        "feed": FEED_NAME,
        "version": FEED_VERSION,
        "source_repo": feed.get("source_repo"),
        "generated_at": feed["generated_at"],
        "indicator_count": len(imported),
        "categories": categories,
        "sources": sorted({r["source"] for r in imported}),
        "fetched_at_min": min(r["fetched_at"] for r in imported),
        "fetched_at_max": max(r["fetched_at"] for r in imported),
        "indicators": imported,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="feed JSON path (operator-local)")
    parser.add_argument("--output", help="write imported records JSON here")
    args = parser.parse_args(argv)
    feed = json.loads(Path(args.input).read_text(encoding="utf-8"))
    result = import_feed(feed)
    if args.output:
        Path(args.output).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    summary = {k: v for k, v in result.items() if k != "indicators"}
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
