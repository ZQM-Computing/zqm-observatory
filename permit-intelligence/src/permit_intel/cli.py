"""Command-line interface: python -m permit_intel.cli {init,seed,...}.

serve/report delegate to the WS4 dashboard / WS3 reports modules when
present, and print a clear message otherwise. Nothing here sends,
posts, or publishes anything.
"""
from __future__ import annotations

import argparse
import json
import sys

from .collector import CollectorError
from .db import (DOCUMENT_FIELDS, PERMIT_FIELDS, add_document, connect,
                 init_db, upsert_permit)
from .ingest import default_fixture_dir, ingest_fixture_dir, seed_demo


def _open(args):
    conn = connect(args.db)
    init_db(conn)
    return conn


def cmd_init(args) -> int:
    conn = _open(args)
    print(f"initialized database: {args.db or 'default (data/permit_intel.db)'}")
    conn.close()
    return 0


def cmd_seed(args) -> int:
    conn = _open(args)
    stats = seed_demo(conn, args.fixtures)
    print("demo seed (labeled demo): " + json.dumps(stats, sort_keys=True))
    conn.close()
    return 0


def cmd_ingest(args) -> int:
    conn = _open(args)
    stats = ingest_fixture_dir(conn, args.directory)
    print("ingest: " + json.dumps(stats, sort_keys=True))
    conn.close()
    return 0


def cmd_monitor(args) -> int:
    """One monitoring pass. Offline fixture mode by default.

    A collector failure is recorded in monitor_runs and reported with
    a nonzero exit -- never presented as 'no activity'.
    """
    conn = _open(args)
    agency = (getattr(args, "agency", None) or "SJRWMD").upper()
    fixture_dir = None if args.live else (args.fixtures
                                          or default_fixture_dir())
    sequences = ([s.strip() for s in args.sequences.split(",")
                  if s.strip()] if getattr(args, "sequences", None)
                 else None)
    entry = {"agency": agency, "permit_no": args.permit_no,
             "sequences": sequences or [], "label": "cli monitor"}
    from .districts import fetch_entry, validate_entry
    if args.live:
        validation_error = validate_entry(entry)
        if validation_error:
            print(f"MONITOR FAILED: {validation_error}",
                  file=sys.stderr)
            conn.close()
            return 1
    elif agency != "SJRWMD":
        print(f"MONITOR FAILED: offline fixture mode exists only "
              f"for SJRWMD; {agency} collection is live-only "
              "(use --live)", file=sys.stderr)
        conn.close()
        return 1
    try:
        records = fetch_entry(entry, conn=conn,
                              fixture_dir=fixture_dir)
    except CollectorError as exc:
        print(f"MONITOR FAILED (recorded in monitor_runs): {exc}",
              file=sys.stderr)
        conn.close()
        return 1
    docs_new = 0
    for record in records:
        permit_fields = {k: record["permit"][k]
                         for k in PERMIT_FIELDS if k in record["permit"]}
        permit_fields.setdefault("is_demo", record.get("is_demo", 0))
        permit_id = upsert_permit(conn, **permit_fields)
        for doc in record.get("documents", []):
            doc_fields = {k: doc[k] for k in DOCUMENT_FIELDS if k in doc}
            doc_fields["permit_id"] = permit_id
            doc_fields.setdefault("is_demo", record.get("is_demo", 0))
            before = conn.execute(
                "SELECT COUNT(*) AS n FROM documents").fetchone()["n"]
            add_document(conn, **doc_fields)
            after = conn.execute(
                "SELECT COUNT(*) AS n FROM documents").fetchone()["n"]
            docs_new += after - before
    label = "demo fixtures" if fixture_dir else "live"
    print(f"monitor ok ({label}): {len(records)} permit record(s) for "
          f"{args.permit_no}, {docs_new} new document(s)")
    conn.close()
    return 0


def cmd_serve(args) -> int:
    try:
        from .dashboard import make_server
    except ImportError:
        print("dashboard module (WS4) not present yet; "
              "serve is unavailable in this build.", file=sys.stderr)
        return 1
    conn = _open(args)
    db_path = conn.execute("PRAGMA database_list").fetchone()[2]
    conn.close()
    server = make_server(db_path, args.host, args.port)
    print(f"serving dashboard on http://{args.host}:{args.port}/ "
          f"(Ctrl-C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def cmd_report(args) -> int:
    try:
        from .reports import export_report
    except ImportError:
        print("reports module (WS3) not present yet; "
              "report is unavailable in this build.", file=sys.stderr)
        return 1
    conn = _open(args)
    try:
        print(export_report(conn, args.permit_id, fmt=args.fmt))
    except ValueError as exc:
        print(f"report failed: {exc}", file=sys.stderr)
        conn.close()
        return 2
    conn.close()
    return 0


def cmd_analyze(args) -> int:
    """Run the intelligence layers over stored documents: classify
    unclassified docs, extract RAI items, reconcile, extract graph,
    seed demo geo/opportunities. Idempotent."""
    from .classify import classify_document
    from .rai import extract_rai_items, store_rai_items, reconcile
    from .graph import extract_relationships
    from .permit_analytics import enrich_graph_from_fixtures
    from .geo import seed_demo_geo
    from .opportunities import seed_demo_opportunities
    conn = _open(args)
    classified = 0
    for row in conn.execute(
            "SELECT id, title, text FROM documents WHERE classification "
            "IS NULL OR classification='unknown'").fetchall():
        cls, conf, _ = classify_document(row["title"] or "", row["text"] or "")
        conn.execute("UPDATE documents SET classification=?, "
                     "classification_confidence=? WHERE id=?",
                     (cls, conf, row["id"]))
        classified += 1
    items = 0
    for row in conn.execute(
            "SELECT id, permit_id, text FROM documents WHERE "
            "classification='rai_letter'").fetchall():
        items += len(store_rai_items(
            conn, extract_rai_items(row["id"], row["permit_id"],
                                    row["text"] or "")))
    from .evidence import populate_claims
    permits = [r[0] for r in conn.execute("SELECT id FROM permits")]
    claims = 0
    for pid in permits:
        reconcile(conn, pid)
        extract_relationships(conn, pid)
        enrich_graph_from_fixtures(conn, pid)
        seed_demo_geo(conn, pid)
        claims += populate_claims(conn, pid)
    seed_demo_opportunities(conn)
    conn.commit()
    print(f"analyze: classified {classified}, RAI items {items}, "
          f"permits {len(permits)} reconciled + graph + demo geo, "
          f"evidence claims +{claims}")
    conn.close()
    return 0


def cmd_publish(args) -> int:
    """Observatory publishing pipeline: (optionally live) watchlist
    monitor, then dated snapshot + change feed. Failures are recorded
    and visible; exit nonzero unless status is ok."""
    from .permit_analytics import load_watchlist
    from .publish import run_publish
    conn = _open(args)
    try:
        watchlist = load_watchlist(args.watchlist)
    except (OSError, ValueError) as exc:
        print(f"publish failed: watchlist: {exc}", file=sys.stderr)
        conn.close()
        return 1
    summary = run_publish(conn, watchlist, args.out, live=args.live)
    conn.commit()
    print(json.dumps(summary, indent=2, sort_keys=True, default=str))
    conn.close()
    return 0 if summary.get("status") == "ok" else 1


def cmd_export_observatory(args) -> int:
    from .observatory import write_observatory_products
    conn = _open(args)
    for path in write_observatory_products(conn, args.out):
        print(path)
    conn.close()
    return 0


def cmd_history_backfill(args) -> int:
    from .history import (SOURCES, ArcGISInventoryClient, backfill_source,
                          connect_history)
    conn = connect_history(args.history_db)
    keys = [args.source] if args.source else sorted(SOURCES)
    client = ArcGISInventoryClient()
    rc = 0
    for key in keys:
        source = SOURCES.get(key)
        if source is None:
            print(f"unknown source {key!r}; registered: "
                  f"{sorted(SOURCES)}", file=sys.stderr)
            rc = 1
            continue
        if args.district and source["district"] != args.district.upper():
            continue
        from .history import window_open
        if not source.get("enabled", True):
            print(f"{key}: SKIPPED (disabled) {source.get('notes','')}")
            continue
        if not window_open(source):
            print(f"{key}: QUEUED (outside service window "
                  f"{source.get('window_et')} ET; rerun in-hours)")
            continue
        try:
            summary = backfill_source(
                conn, source, client, page_size=args.page_size,
                max_pages=args.max_pages)
            print(json.dumps(summary, sort_keys=True, default=str))
            if not summary["reconciled"]:
                rc = 1
        except Exception as exc:  # recorded in backfill_runs
            print(f"{key}: FAILED {type(exc).__name__}: {exc}",
                  file=sys.stderr)
            rc = 1
    conn.close()
    return rc


def cmd_history_status(args) -> int:
    from .history import connect_history, coverage_report, doc_queue_status
    conn = connect_history(args.history_db)
    print(json.dumps({"sources": coverage_report(conn),
                      "doc_index_queue": doc_queue_status(conn)},
                     indent=2, sort_keys=True, default=str))
    conn.close()
    return 0


def cmd_history_doc_index(args) -> int:
    from .history import (connect_history, make_doc_index_fetcher,
                          run_doc_index_batch, seed_doc_queue)
    conn = connect_history(args.history_db)
    district = args.district.upper()
    queued = seed_doc_queue(conn, district)
    print(f"queued {queued} new sequences for {district}")
    if args.seed_only:
        conn.close()
        return 0
    try:
        fetch = make_doc_index_fetcher(district)
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        conn.close()
        return 1
    result = run_doc_index_batch(conn, district, fetch,
                                 batch_size=args.batch_size)
    print(json.dumps(result, sort_keys=True))
    conn.close()
    return 0 if result["failed"] == 0 else 1


def cmd_harvest(args) -> int:
    """Harvest every enabled watchlist entry into the monitor DB."""
    import json as _json

    from .harvest import run_harvest

    summary = run_harvest(
        db_path=args.db,
        watchlist_path=args.watchlist,
        live=args.live,
        fixtures=args.fixtures,
    )
    print(_json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["totals"]["entries_failed"] == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="permit_intel",
        description="ZQM Permit Intelligence (demo data is labeled demo)")
    parser.add_argument("--db", default=None,
                        help="SQLite path (default: data/permit_intel.db "
                             "or $PERMIT_INTEL_DB)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create tables").set_defaults(fn=cmd_init)

    p = sub.add_parser("seed", help="seed labeled demo permits/documents")
    p.add_argument("--fixtures", default=None)
    p.set_defaults(fn=cmd_seed)

    p = sub.add_parser("ingest", help="ingest a fixture directory")
    p.add_argument("directory")
    p.set_defaults(fn=cmd_ingest)

    p = sub.add_parser("monitor", help="one monitoring pass")
    p.add_argument("--agency", default="SJRWMD",
                   choices=("SJRWMD", "SRWMD", "NWFWMD", "SFWMD",
                            "SWFWMD"),
                   help="water management district (default SJRWMD); "
                        "SWFWMD is built dark/fail-closed until "
                        "robots verification")
    p.add_argument("--permit-no", default="15570",
                   help="district-native identifier: SJRWMD/NWFWMD "
                        "official id, SRWMD full reference "
                        "(ERP-075-255794-1) or official id, SFWMD "
                        "permit number (49-116453-P), SWFWMD ERP "
                        "application ID (plain integer)")
    p.add_argument("--fixtures", default=None,
                   help="fixture dir for offline mode (SJRWMD only; "
                        "default: data/fixtures)")
    p.add_argument("--live", action="store_true",
                   help="live collection from the district's verified "
                        "public metadata surface (robots-checked, "
                        "rate-limited; failure is recorded, not "
                        "silent)")
    p.add_argument("--sequences", default=None,
                   help="comma-separated sequences for live mode, "
                        "e.g. 92,97,104 (required with --live for "
                        "SJRWMD/NWFWMD; SRWMD full references embed "
                        "theirs; SFWMD/SWFWMD take none)")
    p.set_defaults(fn=cmd_monitor)

    p = sub.add_parser("serve", help="serve the dashboard (WS4)")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.set_defaults(fn=cmd_serve)

    p = sub.add_parser("report", help="export a permit report (WS3)")
    p.add_argument("permit_id")
    p.add_argument("--fmt", choices=("md", "html", "json"), default="md")
    p.set_defaults(fn=cmd_report)

    p = sub.add_parser("analyze", help="classify + RAI extract/reconcile "
                                       "+ graph + demo geo/opportunities")
    p.set_defaults(fn=cmd_analyze)

    p = sub.add_parser("publish",
                       help="Observatory snapshot publish (watchlist "
                            "monitor + dated products + change feed)")
    p.add_argument("--watchlist", default=None,
                   help="watchlist JSON (default: config/watchlist.json)")
    p.add_argument("--out", default="data/observatory")
    p.add_argument("--live", action="store_true",
                   help="live WMD permit-metadata collection (all "
                        "watchlist districts; disabled entries "
                        "skipped loudly) "
                        "(robots-checked, rate-limited); default is "
                        "offline snapshot regeneration, stated on "
                        "every product")
    p.set_defaults(fn=cmd_publish)

    p = sub.add_parser("history-backfill",
                       help="full permit-history inventory backfill "
                            "(public GIS layers, paginated, resumable; "
                            "internal store data/permit_history.db)")
    p.add_argument("--source", default=None,
                   help="source key (default: all registered)")
    p.add_argument("--district", default=None)
    p.add_argument("--page-size", type=int, default=1000)
    p.add_argument("--max-pages", type=int, default=None)
    p.add_argument("--history-db", default=None)
    p.set_defaults(fn=cmd_history_backfill)

    p = sub.add_parser("history-status",
                       help="full-history coverage: source totals vs "
                            "ingested, doc-index queue")
    p.add_argument("--history-db", default=None)
    p.set_defaults(fn=cmd_history_status)

    p = sub.add_parser("history-doc-index",
                       help="document-index history batch for one "
                            "district (SJRWMD/SRWMD/NWFWMD metadata "
                            "index; resumable queue)")
    p.add_argument("--district", required=True)
    p.add_argument("--batch-size", type=int, default=100)
    p.add_argument("--seed-only", action="store_true")
    p.add_argument("--history-db", default=None)
    p.set_defaults(fn=cmd_history_doc_index)

    p = sub.add_parser("export-observatory",
                       help="write Observatory layers/catalog/digest")
    p.add_argument("--out", default="data/observatory")
    p.set_defaults(fn=cmd_export_observatory)

    p = sub.add_parser("harvest",
                       help="harvest every enabled watchlist entry into "
                            "the monitor DB (offline by default; use "
                            "--live for polite live collection)")
    p.add_argument("--db", default=None,
                   help="SQLite path (default: data/permit_intel.db)")
    p.add_argument("--watchlist", default=None,
                   help="Path to watchlist JSON (default: config/watchlist.json)")
    p.add_argument("--live", action="store_true", default=False,
                   help="Attempt polite live collection from the "
                        "districts' verified public surfaces")
    p.add_argument("--fixtures", default=None,
                   help="Fixture directory for offline mode (SJRWMD only; "
                        "default: data/fixtures)")
    p.set_defaults(fn=cmd_harvest)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
