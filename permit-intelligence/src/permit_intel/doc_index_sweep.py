"""Long-running doc-index sweep: drain the queue for each district.

One batch per CLI call exists for resumable interactive use; this
driver loops batches until no sequences remain pending/failed-retryable
for a district, then moves to the next. Resumable by construction --
re-running picks up wherever the queue stands. Failures are recorded
per sequence in doc_index_queue (batch continues); this driver only
stops early on a hard crash, which is logged with a traceback.

Known scale: SJRWMD 109,286 + NWFWMD 15,599 + SRWMD 15,473 sequences at
~2.5s politeness pacing is roughly 4 days of wall clock. Run detached;
check progress with ``history-status``.

ZQM is Alex Zelenski's portfolio pen name, not a registered entity.
"""
from __future__ import annotations

import json
import sys
import traceback

from .history import (connect_history, make_doc_index_fetcher,
                      run_doc_index_batch, seed_doc_queue)

DISTRICTS = ["SJRWMD", "SRWMD", "NWFWMD"]
BATCH_SIZE = 500


def main() -> int:
    conn = connect_history("data/permit_history.db")
    rc = 0
    for district in DISTRICTS:
        queued = seed_doc_queue(conn, district)
        print(f"=== {district}: queued {queued} new sequences ===",
              flush=True)
        fetch = make_doc_index_fetcher(district)
        while True:
            remaining = conn.execute(
                "SELECT COUNT(*) FROM doc_index_queue WHERE district=? "
                "AND (status='pending' OR (status='failed' AND "
                "attempts < 3))", (district,)).fetchone()[0]
            if remaining == 0:
                exhausted = conn.execute(
                    "SELECT COUNT(*) FROM doc_index_queue WHERE "
                    "district=? AND status='failed'",
                    (district,)).fetchone()[0]
                print(f"=== {district}: queue drained "
                      f"({exhausted} sequence(s) exhausted retries, "
                      "see doc_index_queue.last_error) ===", flush=True)
                break
            result = run_doc_index_batch(conn, district, fetch,
                                         batch_size=BATCH_SIZE)
            print(json.dumps({**result, "remaining_before": remaining},
                             sort_keys=True), flush=True)
    conn.close()
    print("=== DOC-INDEX SWEEP COMPLETE ===", flush=True)
    return rc


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)