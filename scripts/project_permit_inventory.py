#!/usr/bin/env python3
"""Project a complete ArcGIS inventory capture into Permit Intelligence."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "permit-intelligence" / "src"))

from permit_intel.db import connect, init_db  # noqa: E402
from permit_intel.history import connect_history  # noqa: E402
from permit_intel.inventory_events import project_inventory_run  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history-db", default="data/permit_history.db")
    parser.add_argument("--permit-db", default="permit-intelligence/data/permit_intel.db")
    parser.add_argument("--source", required=True)
    parser.add_argument("--run-id", type=int)
    args = parser.parse_args()
    history_path = Path(args.history_db).expanduser().resolve()
    permit_path = Path(args.permit_db).expanduser().resolve()
    if not history_path.is_file():
        parser.error(f"history database does not exist: {history_path}")
    if not permit_path.is_file():
        parser.error(f"permit database does not exist: {permit_path}")

    history_conn = connect_history(history_path)
    permit_conn = connect(permit_path)
    try:
        init_db(permit_conn)
        result = project_inventory_run(
            history_conn, permit_conn, args.source, args.run_id)
    finally:
        history_conn.close()
        permit_conn.close()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
