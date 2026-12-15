# Scheduling design — daily monitor + digest

**Design only; nothing in this document enables, modifies, or removes
any scheduled job.** The proposed job definition below is ready for
Alex's approval and takes effect only if he approves it.

License note: snapshots/digests produced under this design carry the
dataset's **UNDECIDED** license stamp; scheduling does not publish
anything.

## Current state (verified 2026-12-13, read-only)

A daily monitor job **already exists and is enabled** under the
tracked goal `goal_edaaab3c2778`
(`~/workspace/goals/zqm-permit-intelligence-build/crons/daily/permit-intelligence-sjrwmd-monitor__daily@08:15:00.md`):

- `id: permit-intelligence-sjrwmd-monitor`, daily 08:15
  America/New_York, owner `goal:zqm-permit-intelligence-build`,
  timeout 1800 s, delivery to the originating chat.
- It runs `monitor --live --permit-no 15570 --sequences 92,97,104`,
  stays quiet on 0 new / 0 changed, and reports changes, a TSR
  appearing, count movement from the 80/23/97 baseline, or any
  failure/partial failure. Guardrails in the job text already encode
  robots-checked metadata-only collection and "failure is a gap, not
  no activity."

So the gap this design fills is **not** monitoring — it is the
**digest/snapshot half**: dated Observatory products
(`data/observatory/snapshots/<YYYY-MM-DD>/` with layers, catalog,
digest, change feed) regenerated on the same daily rhythm, with
collection health stated on the product. Recommendation: **amend the
existing job** rather than add a second one, so there is exactly one
daily collection pass, one report path, and no race between a monitor
run and a publish run reading the database.

One dependency, stated plainly: `permit_intel.publish.run_publish`
exists (Phase 2), but the CLI has no `publish` verb yet (coordinator
owns `cli.py` integration). The proposed job therefore specifies the
command in its intended form and an interim equivalent; the amendment
should land with or after the CLI verb, not before.

## Design

### Cadence and politeness

- **Once daily, 08:15 America/New_York** (unchanged from the existing
  job). Permit files move on agency business days; daily is already
  faster than the record changes, and a single morning pass keeps
  load trivial and reports readable. No weekend skip: the cost is
  three index GETs, and a uniform cadence makes gaps unambiguous
  (a missing day is a finding, not a schedule feature). If Alex
  prefers business-days-only, that is a one-line schedule change —
  flagged as a decision below.
- **Per run, the network footprint is:** one robots.txt check per
  host (cached within the run), then one `prmtDocs` GET per
  watchlisted sequence (3 today), paced ≥2 s apart per host with
  crawl-delay honored when larger, identifying user-agent, bounded
  retries on transient connection drops only, never on HTTP errors.
  Document files under the robots-disallowed `/apps` path are never
  fetched. Watchlist growth scales linearly and politely: even 50
  sequences is ~2 minutes of paced requests once a day.
- **No backfill storms:** a missed day is not "caught up" with extra
  requests; the next run diffs against the last snapshot and the
  change feed dates the observation honestly.

### Run sequence (single job, four steps)

1. **Monitor (live):** `monitor --live` over `config/watchlist.json`
   entries (today: SJRWMD 15570 sequences 92/97/104, named
   explicitly; sequences are never enumerated or guessed).
2. **Publish snapshot:** `run_publish(conn, watchlist, out_dir=data/observatory, live=False)`
   — offline publish over what step 1 just collected, so collection
   happens exactly once. (If the CLI verb wraps monitor+publish in
   one call, steps 1–2 collapse; the invariant is one collection
   pass.) Products land in:
   - `data/observatory/snapshots/<YYYY-MM-DD>/` — dated snapshot:
     `layers/*.geojson`, `stac-catalog.json`, `intel-digest.md`,
     `change-feed.json`, `change-feed.md`, `snapshot.json`
   - `data/observatory/` root — "latest" copies of the same products
   - `data/observatory/snapshots/manifest.json` — one history entry
     per date (same-date re-runs replace, never duplicate)
   Each product carries source, retrieval dates, method, generation
   time, collection status, demo flag, and license UNDECIDED. A
   failed collection still regenerates products from existing data
   **with the failure stated on them** — never a silently stale
   digest.
3. **Digest check:** read the change feed summary (new/changed
   documents, RAI status changes, collection failures). The digest's
   collection-health section is the human-facing record; the change
   feed is the machine-facing one.
4. **Report (only on signal):** quiet on a clean no-change day, per
   the existing job's rule. Report to chat on: new/changed documents,
   a TSR row appearing (headline change against the December 2026
   baseline: none in the December 2026 public portal corpus for
   92/97/104), RAI status movement, count movement from baseline, or
   any failed/partial collection. Log a timeline entry on tracked
   goal `goal_edaaab3c2778` for changes/failures only.

### Failure visibility (three layers, no silent path)

1. **`monitor_runs` table** — every attempt writes a row
   (`ok`/`failed`/`partial`, error text, docs seen/new/changed).
   Dashboard banner and `/api/monitor` surface it; "no runs" renders
   as monitoring status unknown.
2. **Digest/change-feed collection-health section** — failures named
   per watchlist entry with the error; overall status `partial` when
   some entries failed, `failed` when all live entries did.
3. **Chat report + goal timeline** — same-day human visibility for
   failures, per step 4. A job that itself fails to run (scheduler
   down, VM reboot) is visible as a missing snapshot date in
   `snapshots/manifest.json` and a stale `snapshot_date` in the
   change feed; the CIO registration proposed in
   `docs/CIO_PIPELINE_PROPOSAL.md` would add officer-layer visibility
   of exactly that staleness.

Alert path is deliberately boring: chat report to Alex (existing
delivery target) + goal timeline entry. No email/webhook alerting is
proposed at this scale; revisit when a customer depends on it.

### Cost / load notes

- Agency load: ~4 requests/day/host today (robots + 3 sequences),
  paced; negligible and identified.
- Local compute: seconds per run (index parse + product render);
  the 1800 s job timeout is headroom, not expectation.
- Storage: each snapshot is small JSON/GeoJSON/Markdown (layers +
  catalog + feeds); a year of daily snapshots is comfortably tens of
  MB. No pruning proposed until size is a measured problem; the
  manifest makes later pruning safe.
- Token/agent cost: the job is an agent task; quiet days should cost
  one short run with no report. Keeping the report-on-signal rule is
  what keeps this cheap.

## Proposed job definition (for approval — NOT enabled by this doc)

Amendment to the existing goal-owned job, in the same front-matter
convention as
`~/workspace/goals/zqm-permit-intelligence-build/crons/daily/`:

```yaml
---
id: permit-intelligence-sjrwmd-monitor
title: 'Permit Intelligence: daily SJRWMD monitor + Observatory digest'
enabled: true            # unchanged; amendment only, on Alex's approval
owner: goal:zqm-permit-intelligence-build
mode: task
schedule:
  kind: daily
  timezone: America/New_York
  time: 08:15:00
timeout_secs: 1800
delivery:
  - chat_id: <unchanged from existing job>
---
Run the ZQM Permit Intelligence daily monitor + digest for the
watchlist in ~/workspace/zqm-permit-intelligence/config/watchlist.json
(today: SJRWMD permit 15570, sequences 92, 97, 104) and report only
meaningful change or failure.

Commands (from ~/workspace/zqm-permit-intelligence):
1. PYTHONPATH=src python3 -m permit_intel.cli monitor --live --permit-no 15570 --sequences 92,97,104
2. Regenerate the Observatory snapshot/digest from the database
   (offline publish; collection happens once, in step 1):
   PYTHONPATH=src python3 -m permit_intel.cli publish --out data/observatory
   Interim equivalent until the publish CLI verb lands:
   PYTHONPATH=src python3 -c "from permit_intel import db, publish, permit_analytics; conn = db.connect(); print(publish.run_publish(conn, permit_analytics.load_watchlist(), 'data/observatory', live=False))"

Context and guardrails:
- Baseline verified 2026-12-13: seq 92 = 80 documents, seq 97 = 23,
  seq 104 = 97 (200 total); no Technical Staff Report row in the
  December 2026 public portal corpus for 92/97/104. A TSR appearing
  is a headline change. Label absence as "none in the live index /
  corpus," never "none exists."
- Polite collection only, as built into the collector: robots-checked
  (/restapi/ allowed, /apps disallowed), rate-limited, identifying
  user-agent, metadata index only. Never fetch document files, never
  work around a block, never enumerate or guess sequences. A failed
  or partial run is a monitoring gap to report, not "no activity."
- Snapshot/digest land in data/observatory/snapshots/<date>/ with
  latest copies at data/observatory/; every product carries source,
  retrieval dates, collection status, demo flag, license UNDECIDED.
  Nothing is sent, posted, published, or shared externally. No
  outreach, no repo changes.
- Surge demo truth must not regress: 20 RAI items, all
  unresolved_gap, fee receipt fee_only x20. If a run reports
  otherwise, treat it as a defect and report it as such.
- Quiet rule: clean run, 0 new / 0 changed, no RAI movement -> no
  chat report. The monitor_runs row + dated snapshot are the receipt.
- Report concisely in this chat on new/changed documents (sequence,
  type/title, date), TSR appearance, RAI status movement, counts vs
  baseline, or any failure/partial — including what it likely means.
  Log a timeline entry on goal_edaaab3c2778 for changes/failures only.
- Stop condition: Alex can disable this anytime; if he says stop
  monitoring, disable/remove the job. No fixed end date.
```

Notes on the definition: `enabled: true` reflects the existing job's
state — this design does not change it; the amendment (title, step 2,
digest reporting) is what needs approval. The delivery `chat_id` and
metadata tags carry over unchanged from the existing job file and are
not reproduced here. If Alex prefers a separate digest job instead of
amending, the fallback is a second daily job at 08:30 running only
step 2 + reporting — workable, but it introduces a monitor/publish
race on slow days and two quiet/report decisions; not recommended.

## Decisions for Alex

1. Approve amending the existing 08:15 job to add the
   snapshot/digest step (vs a separate 08:30 digest job, vs
   monitor-only status quo).
2. Land the amendment with the `publish` CLI verb, or approve the
   interim `python3 -c` form until the verb exists.
3. Daily including weekends (proposed) vs business-days-only.
4. Confirm report-on-signal (quiet no-change days) remains the rule
   once a digest exists — i.e. no daily "all quiet" digest message.
