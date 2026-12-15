# RAI taxonomy — what the code actually does

Phase 2, WS-B (2026-12-13). This documents the taxonomy **as implemented**
in `src/permit_intel/rai.py`, `src/permit_intel/classify.py`, and
`src/permit_intel/rai_analytics.py` — reality, not aspiration. Where the
implementation is weak, this says so. License: UNDECIDED. ZQM is a
portfolio pen name for Alex Zelenski, not an LLC or entity. Demo data is
labeled demo wherever it appears.

Extraction and reconciliation are transparent keyword/structure
heuristics. They are not a learned model, not an LLM, and not human
review. Every confidence value below is a heuristic judgement band for
triage, **not a measured probability** that the extraction or verdict is
correct.

## 1. Discipline taxonomy (rai.py `DISCIPLINE_KEYWORDS`)

There are exactly eight keyword-scored disciplines, plus the fallback
label `general`. An item gets **one** discipline: the one with the most
distinct keyword hits in the item text (substring match, lowercased).
A section heading hint (e.g. a `STORMWATER:` heading above the item)
adds +2 to that discipline's score. Ties break toward whichever
discipline comes first in the mapping order below. Zero hits and no
heading hint → `general`.

Consequences to keep in mind:

- Multi-discipline items carry only the single best-scoring label; the
  runner-up disciplines are discarded, not recorded.
- Generic keywords (`pond`, `fill`, `soil`, `fee`, `inspection`,
  `buffer`, `loading`) can pull an item into a discipline it only
  touches in passing. In the Surge demo (below), `operations &
  maintenance` takes 8 of 20 items — that is keyword gravity
  (`inspection`, `maintenance entity`, `operation phase` language is
  common in ERP correspondence), not a finding that 40% of the RAI was
  about O&M.
- Keyword presence is counted once per keyword, not per occurrence,
  and there is no negation handling ("no wetland impact" still scores
  for wetlands).

### The keyword mapping, verbatim in substance

| Discipline | Keywords scored |
| --- | --- |
| `stormwater` | stormwater, basin, discharge, peak rate, peak discharge, attenuation, icpr, stage-storage, stage storage, culvert, runoff, impervious, drainage, outfall, hydrograph, detention, retention pond, treatment volume, pond, pre-development, post-development, predevelopment, postdevelopment, tailwater, weir, orifice |
| `wetlands/environmental` | wetland, umam, mitigation, delineation, buffer, surface water, dredge, fill, environmental resource, secondary impact, cumulative impact, wetland impact, conservation easement, preservation area |
| `water quality/nutrients` | nutrient, nitrogen, phosphorus, water quality, tmdl, bmap, loading, impaired, pollutant, treatment train, denitrification, septic, ostds |
| `geotechnical/karst` | geotechnical, boring, karst, sinkhole, limestone, soil, permeability, infiltration test, groundwater, clay, bedrock, subsidence, depression |
| `species/wildlife` | species, gopher tortoise, wildlife, habitat, fwc, listed species, eagle, scrub-jay, scrub jay, manatee, burrow, nesting, protected species |
| `floodplain` | floodplain, flood zone, fema, base flood, compensatory storage, floodway, flood elevation, floodplain compensation, 100-year flood, flood insurance |
| `operations & maintenance` | operations and maintenance, operation and maintenance, o&m, maintenance entity, responsible entity, inspection, mowing, maintenance plan, operation phase |
| `legal/administrative` | authorization, authorized agent, agent authorization, signature, notarized, deed, ownership, legal description, application form, fee, applicant name, entity documents, articles of incorporation, section 62-, rule 62- |
| `general` | fallback: no keyword hits and no heading hint |

Heading hints recognised by the extractor (short ALL-CAPS or
colon-terminated lines): stormwater/drainage → `stormwater`;
wetland/environmental → `wetlands/environmental`; water
quality/nutrient → `water quality/nutrients`; geotechnical/karst →
`geotechnical/karst`; species/wildlife → `species/wildlife`;
floodplain/flood → `floodplain`; operations/maintenance →
`operations & maintenance`; administrative/legal →
`legal/administrative`; general → no hint.

## 2. Item extraction shape (rai.py `extract_rai_items`)

- Numbered items (`1.`, `2)`, `Comment 3:` …) with sequence sanity
  checks (first item, restart at 1, or last+1/last+2; body ≥ 15 chars),
  bulleted items (`-`, `*`, `•`, numbered `B1`, `B2`, …), and — only
  when no list structure exists at all — explicit "please
  provide/submit/revise/…" request sentences at reduced confidence.
  No structure and no request sentences → `[]`. Absence, not invention.
- Closing lines (sincerely, cc:, enclosures:, …) end the current item.
- Each item dict carries `permit_id`, `document_id` (source link,
  always set by extraction), `item_no`, `text`, `discipline`,
  `deliverable`, `deadline`, `status='open'`, `confidence`,
  `method='heuristic'`. `store_rai_items` is idempotent on
  (document_id, item_no, text).
- Known extraction weakness, visible in the demo: numbering restarts
  and cross-references can produce a stray item (the Surge demo's 20th
  item is a single `item 4` extracted from the District's
  partial-response determination letter, which is classified
  `rai_letter` because it requests further information). Item counts
  are extraction output, not a certified count of agency comments.

## 3. Deliverable types (rai.py `_DELIVERABLES`)

The deliverable is a single free-text string, chosen by (a) the first
match from a fixed noun-phrase list, longest/most specific first, or
(b) a verb-anchored capture after provide/submit/include/revise/
prepare/furnish/supply when that capture is materially longer, or
(c) the verb capture alone, or (d) empty string (stored as NULL).

Fixed phrases, in priority order: operations and maintenance plan,
operation and maintenance plan, floodplain compensation calculations,
compensatory storage calculations, nutrient loading analysis, water
quality calculations, stormwater calculations, revised stormwater
calculations, stage-storage table, stage storage table, umam
assessment, umam analysis, wetland delineation, mitigation plan,
geotechnical report, geotechnical investigation, listed species
survey, species survey, gopher tortoise survey, cross-sections, cross
sections, cross-section, revised plan sheets, plan sheets,
construction plans, authorization letter, agent authorization, legal
description, maintenance entity documents, inspection report,
hydrograph, calculations, survey, report, plan, table, exhibit,
narrative, analysis.

There is no controlled deliverable vocabulary beyond that list — the
verb capture is free text and can be wrong or truncated. Observed in
the Surge demo output: `dditional stormwater modelling`,
`n up-to-date environmental report`, `ccordingly`, `ssurances`,
`suggestions` (leading characters eaten by the verb regex, or a
non-deliverable captured). Deliverable *coverage* (a non-empty string
exists) therefore overstates deliverable *quality*; the quality report
labels it as coverage only. Fixing the capture regex is a `rai.py`
change, out of WS-B's file ownership — flagged here, not silently
patched.

## 4. Deadline extraction (rai.py `parse_deadline`)

A deadline is extracted only when the text actually cues one:

- An explicit date after a cue phrase (`no later than`, `respond by`,
  `response due`, `due on/by`, `submit by`, `deadline`): long form
  (`March 15, 2026`), ISO (`2026-04-01`), or slash (`04/01/2026`).
  Stored as an ISO date string.
- `within N (calendar) days`: anchored to the letter date (first
  plausible date in the opening 15 lines) when one is found, stored as
  the computed ISO date; when it cannot be anchored, stored as the
  literal phrase `within N days`.
- A bare date with no deadline cue is **not** a deadline.
- Per-item deadline wins; otherwise the letter-global deadline (same
  rules over the whole letter) is applied to every item.
- Otherwise `deadline` is NULL. In analytics that renders as
  **"no deadline extracted (absence of extraction, not absence of a
  deadline)"** — the letter may well impose one that extraction
  missed. An unanchored phrase is reported as unanchored and is never
  treated as a computable due date.

## 5. Item status semantics (`rai_items.status`)

| Status | Meaning | Set by |
| --- | --- | --- |
| `open` | Extracted; no response-phase documents seen yet for the permit, or reconciliation has not run. | extraction |
| `partially_responded` | Best response document matched at moderate overlap (score 0.30–<0.55) or is itself a partial response. Heuristic judgement, not agency acceptance. | `reconcile` |
| `responded` | Best response document matched at score ≥ 0.55 and is not a partial response. Means "a substantive-looking response addresses this item's keywords" — **not** that the agency accepted it. | `reconcile` |
| `unresolved_gap` | Response-phase documents exist (responses and/or fee receipts) but no substantive match for this item. The gap is reported, not smoothed over. | `reconcile` |
| `resolved` | Reserved for agency/human verification that the answer was accepted. **The heuristic never sets it** and never modifies an item already `resolved`. Nothing in the current code sets it at all; it would arrive via a future human/agency-verification path. | (none yet) |

`reconcile` never downgrades a `responded` item. Match scoring is
keyword coverage of item terms in the response document, +0.35 for an
explicit item reference ("Response to Comment 3"), up to +0.20 for
discipline vocabulary, +0.15 for naming the requested deliverable,
capped at 1.0; below 0.30 the verdict is `does_not_address` (when a
response document exists at all).

## 6. Reconciliation verdict semantics (`reconciliations.verdict`)

| Verdict | Meaning |
| --- | --- |
| `addresses` | Substantive response document, match score ≥ 0.55. Item → `responded` (never `resolved`). |
| `partially_addresses` | Match score 0.30–<0.55, or the document is a partial response. Item → `partially_responded`. |
| `does_not_address` | Response documents exist but the best overlap is below 0.30. Item stays/goes `unresolved_gap`. |
| `fee_only` | The matched response-phase document is a fee receipt. Payment does not address the technical item and **cannot advance its status**. Written for every unaddressed item when a fee receipt is present. Confidence 0.90 (the fee gate is the most reliable rule in the system, still a judgement band). |

Every reconciliation row records `verified_by =
'heuristic:permit_intel.rai.reconcile'` — the word "verified" in the
column name is schema inheritance; no human verified these rows, and
the value says so.

## 7. The fee-gate rule (classify.py + rai.py, defense in depth)

**A fee receipt must never classify as a substantive or partial
response, and must never advance an RAI item.** Two layers enforce it:

1. **Classification gate** (`classify_document`, runs before any
   response logic): fee/payment language (weighted strong phrases —
   "fee receipt", "amount due", "payment received", "enclosed is a
   check", "invoice", … — plus weak terms and money amounts) **without
   substantive technical content** → `fee_receipt`, whatever the title
   claims. "Substantive technical content" requires several distinct
   technical topics plus real length, quantitative results, or
   structured numbered replies; a cover letter name-dropping
   "stormwater" while transmitting a check and promising calculations
   later does not clear the bar. A genuine response package that also
   encloses a fee *and* contains real technical content classifies as
   the response it is, with the fee noted in `reasons`. A document
   claiming to be a response with no substantive content and no fee
   language is demoted to `administrative`, not promoted on its title.
2. **Reconciliation gate** (`reconcile` re-runs the classifier on the
   body): a document stored as `substantive_response` whose body
   re-classifies as `fee_receipt` is treated as a fee receipt
   (`fee_only` verdicts only). Conversely, a deliberate stored label
   (`other`, `administrative`, …) wins over heuristic reclassification
   promotion, so e.g. a hearing petition mentioning every RAI topic
   cannot close items as a "response". Only truly unclassified
   documents (`NULL`/empty/`unknown`) can be promoted by
   reclassification.

## 8. Confidence meaning

Extraction confidence (`rai.py`): base 0.55; +0.15 numbered / +0.05
bulleted / −0.10 sentence-fallback; +0.08 for ≥2 discipline keyword
hits, +0.04 for 1; +0.05 deliverable found; +0.04 body ≥ 120 chars;
+0.04 request verb present; **capped at 0.92**. It measures how much
*structure* the extractor saw, not whether the item, discipline, or
deliverable is right — a confidently structured item can still carry a
truncated deliverable (see §3).

Analytics bands (`rai_analytics.CONFIDENCE_BANDS`), used in the quality
report: `low (<0.60)`, `moderate (0.60-<0.75)`, `higher (0.75-<0.90)`,
`highest heuristic band (>=0.90)`, plus `missing`. These are triage
labels over the score above. A band is not a probability, not a
calibrated error rate, and not comparable across extractors.

Classification confidence (`classify.py`) and reconciliation confidence
are likewise judgement bands (fee_only 0.90; addresses ≤ 0.85;
partially_addresses ≤ 0.80; does_not_address ≤ 0.75), each returned
with human-readable `reasons`/`rationale` naming the signals that
fired, so a reviewer can audit the call.

## 9. Aging and deadline analytics (rai_analytics.py)

- `rai_aging(conn, permit_id=None, as_of=None)`: per-item `days_open`
  measured from the **source RAI document's `published_at`** when
  present, else its **`retrieved_at`**, else unknown (`days_open`
  NULL). The basis is reported per item as `source_date_basis`.
  `published_at` is the stored document/manifest date, not
  independently verified as the letter's signing date; `retrieved_at`
  is ingestion time and understates true age. There is no per-item
  opened/closed timestamp in the schema, so `days_open` is "days since
  the source letter as of `as_of`", never a time-to-response.
- Buckets: `0-30`, `31-60`, `61-90`, `90+` (strictly more than 90
  days, so buckets never overlap), plus `unknown` (no usable source
  date) and `future_dated` (source date after `as_of` — a data
  problem, surfaced rather than bucketed as young). Grouped by
  discipline and by status, with overdue / no-deadline counts.
- **Overdue** = parseable deadline date strictly before `as_of` while
  status is `open`/`partially_responded`/`unresolved_gap`. A
  `responded`/`resolved` item past its deadline is flagged
  `deadline_passed_status_responded`: no response date is stored, so
  timeliness cannot be verified either way.
- `deadline_report(...)`: same items sorted by urgency — overdue
  (most past-due first), due-today/upcoming unresolved (soonest
  first), unanchored-phrase unresolved, no-deadline-extracted
  unresolved (oldest first; not assumed safe), responded/resolved
  last.
- `render_rai_timeline(conn, permit_id)`: self-contained HTML
  fragment (inline styles, no external assets, all stored text
  escaped) — source RAI letter date(s) with basis, items grouped by
  discipline with status/aging/deadline badges, reconciliation
  verdicts with `fee_only` visible, demo badge when `is_demo`.
- `extraction_quality_report(conn, permit_id)` (+ Markdown rendering):
  item count, discipline/status distributions, confidence bands,
  deadline/deliverable coverage %, source-linkage check (orphan items
  whose `document_id` does not resolve), reconciliation verdict
  counts, source documents, caveats.

## 10. Surge demo snapshot (demo data, labeled demo)

Seeded from `data/fixtures/` and analyzed the way `cli.cmd_analyze`
does it, permit `SJRWMD-15570-92` currently produces — and a test in
`tests/test_rai_analytics.py` asserts it does not regress:

- **20 RAI items, all `unresolved_gap`; 20 reconciliation verdicts, all
  `fee_only`.** No item is responded, partially responded, or resolved.
  The only response-phase document matched is the fee receipt; payment
  advanced nothing. That is the truth the analytics must surface, not
  a defect to smooth over.
- Source documents: 19 items from the RAI letter excerpt
  (`published_at` 2025-09-17) and 1 item from the District
  partial-response determination excerpt (`published_at` 2026-01-08).
- Discipline distribution: operations & maintenance 8,
  wetlands/environmental 5, stormwater 4, legal/administrative 1,
  species/wildlife 1, water quality/nutrients 1 (keyword gravity —
  see §1; not a substantive finding about the RAI's composition).
- Deadline coverage 0/20: no deadline date and no unanchored phrase
  was extracted from either excerpt. Read as "no deadline extracted",
  never as "no deadline existed".
- Deliverable coverage 18/20 (90%) — coverage only; several captured
  deliverables are truncated fragments (see §3).
- Confidence 0.86–0.91 (17 in the highest heuristic band, 3 in
  `higher`) — structure was clear; that says nothing about whether
  discipline/deliverable labels are right.
- Source linkage: 20 linked, 0 orphans.

## 11. LLM slot-in points (stubs — not implemented)

Two documented stub functions exist in `rai_analytics.py` and raise
`NotImplementedError`; nothing calls them:

- `llm_extract_rai_items_stub(document_id, permit_id, text)` — slot-in
  behind `rai.extract_rai_items`' signature/shape.
- `llm_reconcile_scoring_stub(item, doc_title, doc_text)` — slot-in
  behind `rai._match_score`'s shape. A third natural slot, noted in
  `classify.py`, is an LLM second opinion for low-confidence/`unknown`
  classifications behind `classify_document`'s signature.

Any future implementation must still pass the fee gate (§7), carry its
own honestly labeled confidence, never set `resolved` (agency/human
acceptance only), and be validated against the heuristic output plus
human review before its results are trusted or displayed without a
heuristic/LLM provenance label.

**Reachability check (2026-12-13, single check):** a local Ollama
endpoint at `127.0.0.1:11434` answered `GET /api/tags` with HTTP 200
and listed models including `qwen2.5:3b` and `nomic-embed-text`.
Generation was **not** exercised and no code path calls the endpoint,
so the stubs stay stubs: a reachable model list is not a verified
extractor, and nothing in this phase depends on it.
