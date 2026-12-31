#!/usr/bin/env python3
"""Read-only report comparing complete permit-inventory captures."""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "permit-intelligence" / "src"))

from permit_intel.history import connect_history, snapshot_reconciliation  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="data/permit_history.db")
    parser.add_argument("--source", required=True,
                        help="registered inventory source_key")
    parser.add_argument("--run-id", type=int,
                        help="specific backfill run; defaults to latest")
    args = parser.parse_args()
    db_path = Path(args.db).expanduser().resolve()
    if not db_path.is_file():
        parser.error(f"database does not exist: {db_path}")
    # Additive schema initialization creates the per-run membership table
    # for an existing history database; the report query itself is read-only.
    initialized = connect_history(db_path)
    initialized.close()
    uri = db_path.as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        report = snapshot_reconciliation(conn, args.source, args.run_id)
    except sqlite3.Error as exc:
        parser.error(f"database schema/read error: {exc}")
    except Exception as exc:
        parser.error(str(exc))
    finally:
        conn.close()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["snapshot_eligible"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
