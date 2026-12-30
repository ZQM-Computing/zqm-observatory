#!/usr/bin/env python3
"""Export site-ready Observatory map data (staging only, no publish).

Offline by default: reads the database plus cached verified public
GIS source layers in data/map_sources/. With --fetch, first refreshes
those caches politely (robots-checked, identifying user-agent, paced,
targeted queries only for permits already in the database).

Examples:
    PYTHONPATH=src python3 scripts/export_site_map.py \
        --out ../goals/zqm-permit-intelligence-build/hidden_files/observatory-map
    PYTHONPATH=src python3 scripts/export_site_map.py --fetch \
        --out /tmp/observatory-map

The 2026-12-14 site-map snapshot is authorized for public viewing only;
redistribution/commercial use of its derived product requires an
individual license. Other snapshot dates remain UNDECIDED. ZQM is
Alex Zelenski's portfolio pen name.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from permit_intel import db as dbmod  # noqa: E402
from permit_intel.site_map import (  # noqa: E402
    SiteMapError, export_site_map, fetch_sources)

PROJECT = Path(__file__).resolve().parent.parent


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=str(PROJECT / "data"
                                            / "permit_intel.db"))
    parser.add_argument("--cache-dir",
                        default=str(PROJECT / "data" / "map_sources"))
    parser.add_argument("--out", required=True,
                        help="staging output directory")
    parser.add_argument("--fetch", action="store_true",
                        help="refresh cached GIS sources first "
                             "(polite, robots-checked)")
    parser.add_argument("--snapshot-date", default=None,
                        help="YYYY-MM-DD (default: Observatory "
                             "snapshot.json date if present, else "
                             "today UTC)")
    parser.add_argument("--watchlist",
                        default=str(PROJECT / "config"
                                    / "watchlist.json"))
    args = parser.parse_args(argv)

    snapshot_date = args.snapshot_date
    if snapshot_date is None:
        snap = PROJECT / "data" / "observatory" / "snapshot.json"
        if snap.exists():
            snapshot_date = json.loads(
                snap.read_text(encoding="utf-8")).get("snapshot_date")
    watchlist = []
    if args.watchlist and Path(args.watchlist).exists():
        watchlist = json.loads(Path(args.watchlist).read_text(
            encoding="utf-8")).get("watchlist", [])

    conn = dbmod.connect(args.db)
    try:
        if args.fetch:
            sidecar = fetch_sources(conn, args.cache_dir)
            print(f"fetched {len(sidecar['sources'])} verified "
                  f"source layer(s) into {args.cache_dir}")
            for req in sidecar["request_log"]:
                print(f"  {req['status']} {req['bytes']}B {req['url']}")
        written = export_site_map(conn, args.out, args.cache_dir,
                                  snapshot_date=snapshot_date,
                                  watchlist=watchlist)
    except SiteMapError as exc:
        print(f"EXPORT FAILED: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()
    for name, path in written.items():
        print(f"wrote {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
