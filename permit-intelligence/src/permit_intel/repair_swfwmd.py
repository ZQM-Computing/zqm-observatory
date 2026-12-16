"""One-off repair: finish swfwmd-erp-regulatory-hu past corrupt OBJECTID 80841.

Background (2026-12-15): the standard backfill reached offset 80,840 of
108,677 and stopped -- every query touching that feature returns ArcGIS
code 400 (verified directly: OBJECTID=80841 filter, page-size 1..20, and
range queries all fail; OBJECTID 80840 and 80842+ succeed). The source
feature is corrupt server-side and cannot be retrieved through any query.

This script pages the remainder (offsets 80,841..end) at page-size 100
using the same client/upsert machinery, checkpointing onto the existing
backfill_runs row exactly like backfill_source, then marks the run
'complete' with the skipped OBJECTID recorded in `error`. The coverage
report will therefore show ingested = source_total - 1 for this source --
visible and honest, never silent.

ZQM is Alex Zelenski's portfolio pen name, not a registered entity.
"""
from __future__ import annotations

import json
import sys

from .history import (SOURCES, ArcGISInventoryClient, connect_history,
                      now_iso, upsert_record)

SKIP_NOTE = ("1 corrupt source feature skipped: OBJECTID=80841 "
             "(offset 80840) returns ArcGIS 400 on every query "
             "(verified 2026-12-15); remainder ingested via repair.")


def main() -> int:
    source = SOURCES["swfwmd-erp-regulatory-hu"]
    client = ArcGISInventoryClient()
    conn = connect_history("data/permit_history.db")
    run = conn.execute(
        "SELECT * FROM backfill_runs WHERE source_key=? ORDER BY id DESC "
        "LIMIT 1", (source["source_key"],)).fetchone()
    if run is None:
        print("no backfill run found", file=sys.stderr)
        return 1
    run_id = run["id"]
    offset = run["next_offset"] + 1  # step over the corrupt feature
    total = client.count(source["layer_url"])
    seen = run["records_seen"] + 1   # the skipped feature counts as seen
    new = run["records_new"]
    changed = run["records_changed"]
    pages = run["pages"]
    conn.execute(
        "UPDATE backfill_runs SET status='running', source_total=?, "
        "error=NULL WHERE id=?", (total, run_id))
    conn.commit()
    order_field = source["field_map"].get("order_field", "OBJECTID")
    while offset < total:
        data = client.page(source["layer_url"], offset, 100,
                           order_field=order_field)
        features = data.get("features") or []
        if not features:
            break
        retrieved = now_iso()
        for feature in features:
            result = upsert_record(conn, source, feature, retrieved)
            seen += 1
            if result == "new":
                new += 1
            elif result == "changed":
                changed += 1
        pages += 1
        offset += len(features)
        conn.execute(
            "UPDATE backfill_runs SET next_offset=?, pages=?, "
            "records_seen=?, records_new=?, records_changed=? WHERE id=?",
            (offset, pages, seen, new, changed, run_id))
        conn.commit()
        print(f"offset {offset}/{total} pages={pages}", flush=True)
    conn.execute(
        "UPDATE backfill_runs SET status='complete', finished_at=?, "
        "error=? WHERE id=?", (now_iso(), SKIP_NOTE, run_id))
    conn.commit()
    row = conn.execute("SELECT * FROM backfill_runs WHERE id=?",
                       (run_id,)).fetchone()
    ingested = conn.execute(
        "SELECT COUNT(*) FROM inventory_records WHERE source_key=?",
        (source["source_key"],)).fetchone()[0]
    print(json.dumps({**dict(row), "source_total_now": total,
                      "ingested_total": ingested,
                      "reconciled": ingested == total}, sort_keys=True))
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())