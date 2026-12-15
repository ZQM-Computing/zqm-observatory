# Method note — permit and RAI intelligence

<!-- DRAFT for the ZQM Observatory docs (methods) — NOT PUBLISHED.
     Approval-ready draft, 2026-12-13. Pending Alex's approval; do not
     publish, post, or copy into a public repo without it. -->

## Method note — permit & RAI intelligence

Regulatory project information is fragmented across agency portals,
PDFs, and correspondence. This method structures it as a living,
verifiable dataset. It is shared craft: the same care a practitioner
applies reading a permit file by hand, made explicit, repeatable, and
checkable.

1. **Ingest with provenance.** Each document (or, for live collection,
   each document-index row) is fingerprinted with SHA-256 and stored
   with its source and retrieval date. New and revised documents
   produce change events; status changes produce a traceable event
   history per permit. Collection respects robots.txt: at SJRWMD the
   `/restapi/` metadata index is allowed and was live-verified
   2026-12-13, while document files under the disallowed `/apps` path
   are never fetched. Full-text work therefore runs on text lawfully
   in hand (public-record excerpts, customer-supplied files), and the
   record says which is which.
2. **Classify conservatively.** Documents are classified as RAI
   letter, substantive response, partial response, fee receipt,
   extension request, administrative, permit issued, technical staff
   report, plans, or other — with a confidence value and auditable
   reasons. A fee gate runs first: fee/payment language without
   substantive technical content classifies as a fee receipt even if
   the title claims to be an RAI response. Fee receipts can never
   close an RAI item. The asymmetry is deliberate: mistaking a receipt
   for an answer is the expensive error.
3. **Extract RAI items.** Individual agency requests are extracted
   with discipline, requested deliverable, and deadline, each linked
   to its source document. Extraction is heuristic (numbering and
   keyword patterns) today. The confidence attached to an item is a
   **judgment band assigned by the extractor's rules, not a measured
   probability** — accuracy on unseen agency formats is unmeasured,
   and the number should be read as "how cleanly this matched the
   patterns," nothing more.
4. **Reconcile, don't assume.** Response documents are matched against
   open items with a stated rationale and one of four verdicts:
   `addresses`, `partially_addresses`, `does_not_address`, or
   `fee_only`. An item moves to "responded" on evidence, to
   `unresolved_gap` when the record shows no substantive answer, and
   to "resolved" only on agency or human acceptance — never on a
   heuristic match alone. Worked example (demo seed, SJRWMD 15570-92):
   20 RAI items extracted, all 20 standing as `unresolved_gap`, with
   the fee receipt reconciling `fee_only` × 20. That is the honest
   state of that record as read, stated so it can be checked.
5. **Flag uncertainty.** Consultant and party relationships
   (applicant, fee payer, engineer, environmental consultant, agent,
   landowner) carry confidence; anything below the 0.7 threshold is
   flagged uncertain rather than asserted. Uncertain relationships
   are a prompt to verify, not a finding.
6. **Verify before claim.** Extracted claims carry source, retrieval
   date, confidence, and correction history. Corrections annotate;
   retired claims stay visible as retired. Absence is phrased against
   the corpus actually read ("none in the December 2026 public portal
   corpus"), never as proof that a document does not exist.
   Monitoring failures are reported as failures — silence is unknown,
   not "no activity."

**Limits, on the record.** Live collection is metadata-index only
until a permitted full-text source exists; classification of
live-collected rows rests on index titles and comments. Extraction
and reconciliation are heuristic, with judgment-band confidence.
Demo records are labeled demo and must not be cited as live
monitoring. Data licensing is **UNDECIDED** pending an owner decision
(planned CC BY 4.0 DATA-LICENSE with the first data product, against
a possible commercial layer); this note grants no license.
