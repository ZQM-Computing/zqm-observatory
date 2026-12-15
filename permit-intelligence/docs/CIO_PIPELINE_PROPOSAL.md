# CIO pipeline proposal — permit monitor registration

**Proposal only.** Nothing in this document modifies the CIO repo
(`zqm-chief-of-information`) or any officer repo, registers a
pipeline, or enables a schedule. It proposes how ZQM Permit
Intelligence's collection should be registered with the Chief of
Information (CIO) so collection health is visible in the tri-chief
handshake, and it is written against the CIO's actual formats as read
on 2026-12-13: `CHARTER.md`, `knowledge/ETL.md`,
`knowledge/CRAWLING.md`, `examples/county-notices.json`,
`docs/CHIEF_LINK.md`, and `src/cio/etl.py` / `cli.py` / `sync.py`
(read-only).

License note: the underlying permit dataset's license is
**UNDECIDED** (pending owner decision; planned CC BY 4.0 DATA-LICENSE
with the first data product vs a commercial layer). Registration with
the CIO is internal collection accounting and does not publish or
license anything.

## Why register with the CIO at all

The CIO charter makes it the owner of external-data collection:
registered, repeatable pipelines (`source → extract → transform →
validate → sink`) with accounted runs — in/out/rejected counts,
reject reasons, schema-drift notes — provenance on every record,
robots enforcement before every fetch, and a handshake (heartbeat,
activity, flow checks, state file) so Chief can vouch for collection
health. Permit Intelligence already collects to that doctrine
(robots-checked, rate-limited, identifying user-agent, provenance,
failures recorded in `monitor_runs`), but it does so outside the
CIO's registry: Chief cannot see permit-collection health in its
Information briefing section, and a stalled permit monitor would be
silent at the officer layer. Registration closes that gap without
moving the collector.

## The honest format constraint

A CIO pipeline spec is a JSON document (see
`examples/county-notices.json`):

```json
{"source": {"type": "feed|urls|crawl|file", ...},
 "extract": {"fields": {"out_field": "source.dot.path"}},
 "transforms": [{"op": "rename|select|drop|coerce|clean_text|default|filter", ...}],
 "schema": {"key": "field", "required": ["fields"]},
 "sink": {"type": "store|jsonl", "path": "..."},
 "schedule_hours": 24}
```

The SJRWMD source is a JSON metadata API (`prmtDocs`, per-sequence).
None of the four current CIO source types can ingest it directly:
`feed` expects RSS/Atom, `urls`/`crawl` run the HTML page parser, and
`file` reads a local JSON/JSONL file. Pretending otherwise — e.g.
pointing a `urls` source at the prmtDocs endpoint — would register a
pipeline that produces garbage records or fails opaquely. So this
proposal is phased, and each phase is labeled with what it does and
does not do.

## Phase 1 (proposed now): health/change-feed registration, file source

Spec: `docs/cio-pipeline-permit-monitor.json` (this repo), in exact
CIO format, proposed pipeline name **`permit-monitor`**.

- **Source:** `file` → `~/workspace/zqm-permit-intelligence/data/observatory/change-feed.json`,
  the dated change feed written by `permit_intel.publish.run_publish`
  (snapshot date, collection status/note, license stamp, source,
  generation time, baseline flag, demo flag). The CIO file source
  wraps a JSON object as a single record, which is exactly the shape
  wanted: one accounted health record per snapshot date.
- **Extract:** dot-path map to `snapshot_date`, `collection_status`,
  `collection_note`, `license`, `source`, `generated_at`,
  `is_baseline`, `previous_snapshot`, `demo_records_present`.
- **Transforms:** `snapshot_date` coerced to date (failure → null,
  never a guess, per CIO doctrine); note/source cleaned; `license`
  defaulted to `UNDECIDED` if ever absent — the stamp must not
  silently disappear.
- **Schema:** key `snapshot_date`; required `snapshot_date`,
  `collection_status`, `license`. A change feed missing its
  collection status is a reject with a reason, not a partial write.
- **Sink:** `store` (CIO SQLite ledger). Identity = pipeline + key,
  so re-running over an unchanged snapshot yields `same`, per the
  CIO idempotence rule; a new snapshot date yields `new`; a
  re-published same-date feed with different status yields `changed`
  — which is itself a signal worth surfacing.
- **`schedule_hours`: 24.** `cio sync` runs due pipelines
  (`pipeline_due`: never run, or last finish ≥ `schedule_hours` ago),
  so the registration self-refreshes daily whenever the CIO syncs,
  without a second scheduler. 24 h matches the proposed daily
  monitor cadence (`docs/SCHEDULING_DESIGN.md`); a shorter interval
  would only re-read the same file.
- **Registration (when Alex approves):**
  `PYTHONPATH=src python3 -m cio.cli etl add permit-monitor <path-to-spec>`
  from the CIO repo, then `cio etl run permit-monitor` once manually
  and verify the accounted run (in 1 / out 1 / rejected 0) before
  relying on the schedule. Registration is an officer-repo/store
  action and is **not** done by this proposal.

What Phase 1 buys: permit-collection status (`ok` / `partial` /
`failed` / offline), snapshot freshness, and license stamp become
CIO records with run accounting and drift detection (a change-feed
field appearing/disappearing is recorded as schema drift on the run).
What it does not buy: per-document records in the CIO store, and it
does not move fetching into the CIO — the permit collector remains
the only network path to SJRWMD, which keeps exactly one polite
fetcher per host.

## Phase 2 (proposed, needs a small export): per-document records

Add a `documents.jsonl` export to the publish output (one JSON object
per document/index row: permit id, district document ID, doc type,
title, classification + confidence, published/retrieved dates,
SHA-256 fingerprint, source URL, `is_demo`), written beside
`change-feed.json` in each snapshot. The CIO spec then changes only
its source/extract/schema:

```json
{"schedule_hours": 24,
 "source": {"type": "file",
            "path": "~/workspace/zqm-permit-intelligence/data/observatory/documents.jsonl"},
 "extract": {"fields": {"document_key": "document_key",
                        "permit_id": "permit_id",
                        "classification": "classification",
                        "sha256": "sha256",
                        "retrieved_at": "retrieved_at",
                        "source_url": "source_url",
                        "is_demo": "is_demo"}},
 "transforms": [{"op": "filter", "field": "document_key", "mode": "exists"}],
 "schema": {"key": "document_key",
            "required": ["document_key", "permit_id", "sha256", "retrieved_at"]},
 "sink": {"type": "store"}}
```

(`document_key` = `SJRWMD:{permit_no}-{sequence}:{regDocId}` for live
rows, so identity survives title edits; a changed fingerprint under
the same key lands as `changed`, mirroring `change_events`.)
This export does not exist yet; building it is a permit-intel change
for the coordinator, not a CIO change. Until it exists, Phase 2 is a
spec sketch, not a runnable pipeline, and should not be registered.

## Phase 3 (only if wanted): a CIO `json_api` source type

The end-state some might want — CIO fetching `prmtDocs` itself —
requires a new source type in `cio/etl.py` (JSON GET through the CIO
fetcher, so robots/rate-limit/conditional-request discipline is
inherited, plus a records dot-path for the row array). That is an
officer-repo code change: branch → PR → merge, tests, and Alex's
approval, and it would duplicate the permit collector's parsing,
classification, and change detection or force a merge of the two
codebases. **Recommendation: do not do Phase 3.** One collector, one
polite fetcher, CIO as registrar/accountant (Phases 1–2) gets the
handshake visibility without a second collection path to keep polite
and correct. Revisit only if a second JSON-API agency source makes a
generic CIO capability pay for itself.

## Provenance expectations

Per the CIO charter ("a record without a source URL, fetch timestamp,
and pipeline run attached is a defect"): Phase 1 records carry
`source`, `generated_at`, and the CIO run identity; Phase 2 records
add per-document `source_url`, `retrieved_at`, and `sha256`. The
permit side already stores source + retrieved_at + fingerprint on
every row and a `monitor_runs` row per attempt; the export must not
strip those fields, and `is_demo` must travel so demo rows are never
read as live collection in the CIO store either.

## Failure visibility

- Permit-side failures already surface three ways: `monitor_runs`
  (failed/partial with error), the change feed's
  `collection_status` + failure list, and the digest's
  collection-health section. Phase 1 adds the fourth: the CIO run
  record and state file.
- A missing/unreadable `change-feed.json` fails the CIO run loudly
  (source failure → failed run with the exception in the detail),
  which is the correct semantics: stale publish output must look like
  a finding, not like health. Note the asymmetry to watch: if the
  permit monitor stops running but an old change feed remains, CIO
  runs keep succeeding on a stale file — freshness must be judged by
  `snapshot_date`/`generated_at` in the record, and the Phase 1
  acceptance check should confirm Chief's briefing surfaces snapshot
  age, not just pipeline-run age.
- Blocked-party rule: the CIO's `config/blocked.json` applies to
  collection; the permit watchlist contains agency permit sequences,
  not blocked parties, and any future watchlist addition should be
  checked against the blocklist before collection, same as outreach.

## Handshake expectations (per `docs/CHIEF_LINK.md`)

On registration and first run, expect — and verify, don't assume:

- Heartbeat component `cio` and activity actor `CIO` continue as
  today; no new component is proposed.
- A flow check `cio-pipeline:permit-monitor` appears alongside
  `cio-information` (SLA 30 h), status from the run outcome.
- The schema-2 state file (`~/.local/share/cio/state.json`) gains a
  `pipelines` entry for `permit-monitor` with record count and last
  run in/out/rejected/drift (plus new/changed counts), feeding
  Chief's Information briefing section and verify checks; silence
  past 30 h alerts as it does for other CIO flows.
- No write-backs are expected or requested: as of CIO v1.5.0 the
  bridge write-backs are defined but not called in production, and
  this proposal does not ask to change that. The CIO never creates
  manual tasks; permit findings reach Alex through the digest/chat
  path in `docs/SCHEDULING_DESIGN.md`, not through CIO task creation.
- Evidence packets (`cio packet permit-monitor`) become available
  after a successful run if Chief ever wants a checksum-backed
  handoff; optional, approval-gated, not part of this proposal's ask.

## Decisions for Alex

1. Approve Phase 1 registration (`permit-monitor`, `schedule_hours`
   24, file source over `change-feed.json`) — registration itself is
   a CIO store action to run in-session, not done here.
2. Approve building the Phase 2 `documents.jsonl` export in
   permit-intel, or keep CIO registration at health-record level.
3. Confirm Phase 3 (CIO `json_api` source) stays unbuilt, per the
   recommendation above.
