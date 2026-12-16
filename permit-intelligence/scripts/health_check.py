"""Read-only Observatory operations health check.

Probes the live doc-index sweep without disturbing it:
  * DB queue/index counts + integrity_check (busy_timeout, short reads)
  * sweep log freshness (mtime) and last batch lines
  * sweep process presence (Windows CIM, python.exe matching doc_index)

Ground truth is the DB: the sweep's stdout is block-buffered under
nohup, so doc_sweep.log can lag minutes behind actual progress.
Exit code 0 = healthy, 1 = attention needed, 2 = probe failure.

Usage (from permit-intelligence/):
    python scripts/health_check.py
    python scripts/health_check.py --db data/permit_history.db --log logs/doc_sweep.log
"""
from __future__ import annotations

import argparse
import sqlite3
import subprocess
import sys
from pathlib import Path


def probe_queue(db_path: str) -> tuple[int, list[str]]:
    lines: list[str] = []
    try:
        conn = sqlite3.connect(db_path, timeout=10)
        conn.execute("PRAGMA busy_timeout=5000")  # never block the writer
        rows = conn.execute(
            "SELECT district, status, COUNT(*) FROM doc_index_queue "
            "GROUP BY district, status ORDER BY district, status"
        ).fetchall()
        idx = conn.execute("SELECT COUNT(*) FROM document_index").fetchone()[0]
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        journal = conn.execute("PRAGMA journal_mode").fetchone()[0]
        conn.close()
    except Exception as exc:  # probe failure, not a sweep failure
        return 2, [f"DB PROBE FAILED: {exc}"]
    for district, status, n in rows:
        lines.append(f"queue {district:<8} {status:<8} {n}")
    lines.append(f"document_index rows: {idx}")
    lines.append(f"integrity_check: {integrity}  journal_mode: {journal}")
    if integrity != "ok":
        return 1, lines + ["!! integrity_check is not ok"]
    failed = sum(n for _, s, n in rows if s == "failed")
    pending = sum(n for _, s, n in rows if s == "pending")
    done = sum(n for _, s, n in rows if s == "done")
    lines.append(f"totals: done={done} pending={pending} failed={failed}")
    if failed > 0:
        lines.append("note: failed rows are retried up to 3 attempts by run_doc_index_batch")
    return 0, lines


def probe_log(log_path: str) -> tuple[int, list[str]]:
    path = Path(log_path)
    if not path.is_file():
        return 1, [f"log missing: {log_path}"]
    import time

    age_s = time.time() - path.stat().st_mtime
    try:
        tail = path.read_text(errors="replace").strip().splitlines()[-2:]
    except Exception as exc:
        return 2, [f"log unreadable: {exc}"]
    lines = [f"log mtime age: {age_s:.0f}s (buffered stdout lags; DB is ground truth)"]
    lines += [f"  | {line}" for line in tail]
    # A stale-looking log is expected (block buffering); only flag extreme age.
    return (1 if age_s > 3600 else 0), lines


def probe_process() -> tuple[int, list[str]]:
    if sys.platform != "win32":
        return 0, ["process probe: Windows-only, skipped"]
    ps = (
        "Get-CimInstance Win32_Process | "
        "Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*doc_index*' } | "
        "ForEach-Object { 'PID=' + $_.ProcessId + ' START=' + $_.CreationDate }"
    )
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, text=True, timeout=30,
        )
    except Exception as exc:
        return 2, [f"process probe failed: {exc}"]
    pids = [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]
    if not pids:
        return 1, ["sweep process: NOT RUNNING (no python.exe with doc_index)"]
    if len(pids) > 1:
        return 1, [f"sweep process: DUPLICATE RUNNERS ({len(pids)}):"] + pids
    return 0, [f"sweep process: sole runner {pids[0]}"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default="data/permit_history.db")
    ap.add_argument("--log", default="logs/doc_sweep.log")
    ap.add_argument("--no-process", action="store_true", help="skip Windows process probe")
    args = ap.parse_args()

    rc = 0
    for code, lines in (
        probe_queue(args.db),
        probe_log(args.log),
        (0, []) if args.no_process else probe_process(),
    ):
        for line in lines:
            print(line)
        rc = max(rc, code)
    print("HEALTH:", "OK" if rc == 0 else ("ATTENTION" if rc == 1 else "PROBE-FAILURE"))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
