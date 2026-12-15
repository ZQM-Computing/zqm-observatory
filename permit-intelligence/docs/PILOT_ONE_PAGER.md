# ZQM Permit Intelligence — Pilot One-Pager

> **DRAFT — NOT SENT.** This document is an internal draft for review. It
> has not been sent to any firm or individual, and no pilot offer is live.
> All pricing below is a **hypothesis, unvalidated** — no customer has
> agreed to, or been quoted, these numbers.
>
> ZQM is Alex Zelenski's portfolio pen name, not a registered LLC or other
> entity. Any pilot would be contracted with Alex Zelenski individually
> under the ZQM pen name, subject to review before signature.

## The problem

Permit files are where environmental and civil projects quietly stall.
An RAI (Request for Additional Information) letter lands, a "response" is
filed, and months later someone discovers the response was a fee receipt,
or answered items 1–3 and never touched item 4, or that a competing
project's engineer of record changed two sequences ago. The information is
public; assembling it is the tax. Staff burn billable-adjacent hours on
portal archaeology, and the failure mode is silent: nobody gets an alert
that says "this item is still open."

## The wedge: RAI intelligence

ZQM Permit Intelligence tracks a permit as a cited, confidence-scored
record instead of a pile of PDFs:

- **Every document classified** — RAI letter, substantive response,
  partial response, fee receipt, TSR, plans — with a confidence score.
  Fee receipts are flagged as fee receipts and **never** counted as
  substantive responses.
- **Every RAI item reconciled** — numbered items with discipline,
  deliverable, and deadline, matched against response documents with an
  explicit verdict: addresses / partially addresses / does not address /
  fee only. Open and unresolved items stay visibly open.
- **Consultant graph with honest uncertainty** — applicant, engineer,
  environmental consultant, agent, fee payer, landowner; anything
  low-confidence is flagged "uncertain — verify," never asserted.
- **Evidence-backed reports** — Markdown/HTML/JSON export where every
  item and claim cites its source document, with monitor health included
  so freshness is checkable. A failed monitoring run is shown as a
  failure, never as "no activity."
- **Geo overlay summary** — parcel/wetland/flood-zone/watershed context
  for the tracked permit (demo geometry in the current build; real
  source integration is pilot-scope dependent).

The demo runs on a real public record — SJRWMD permit 15570, sequences
92/97/104 — labeled demo data, so a reviewer can see exactly what the
system does and where its confidence comes from.

## Pilot scope (proposed, to be confirmed with each pilot firm)

- Track an agreed set of the firm's active permits (agency coverage
  confirmed up front; single-agency shape is what the demo exercises).
- Weekly (or better) monitoring with visible run health; new/revised
  document and status-change detection by content fingerprint.
- RAI item extraction + reconciliation for tracked permits, with
  human-verifiable citations for every verdict.
- Evidence report export for internal reviews and client updates.
- A feedback loop: misclassifications and missed items reported by the
  firm become labeled corrections (the claim lifecycle supports
  verified / corrected / retired, visibly).
- Explicitly **out of scope** for a pilot: engineering or legal advice,
  permit determinations, surveyed boundaries, and any guarantee of
  agency-portal completeness. The tool reports what the public record
  shows, with provenance; professional judgment stays with the firm.

## Pricing hypotheses — UNVALIDATED

These are starting hypotheses for validation conversations, **not**
validated prices, quotes, or offers:

| Segment | Hypothesis (per month) | Rationale to test |
| --- | --- | --- |
| Small environmental firms | $149–299 | A few tracked permits; replaces manual portal checks |
| Civil / mid-size firms | $399–799 | More permits, more RAI volume, report export for clients |
| Large firms | $1,500+ | Portfolio-wide tracking, API/integration, support |
| Developers / landowners | $299–999 | Per-project visibility without staff archaeology |

Open pricing questions: per-seat vs. per-tracked-permit vs. flat;
whether report export and the consultant graph are core or add-ons;
pilot-to-paid conversion terms; annual discounting. None of this is
settled until a firm says what it would actually pay and why.

## Validation questions (ask before building more)

1. How do you track RAI items today — spreadsheet, portal checks, memory?
   Who owns it, and what does a missed item cost when it happens?
2. Tell me about the last time a permit record surprised you. What would
   have caught it earlier?
3. Which permits would you put on this first — yours, competitors',
   acquisition targets? How many, across which agencies?
4. What would a report need to contain for you to forward it to a client
   without re-checking it yourself? What would make you distrust it?
5. Where does the fee-receipt-vs-response distinction bite in your
   workflow today? Is `fee_only` / `partially_addresses` the right
   vocabulary, or do you need different verdicts?
6. How valuable is the consultant graph (who's on which project) vs. the
   RAI tracking itself? What confidence threshold makes it usable?
7. What alert would you actually want — new document, status change,
   deadline approaching, monitor failure — and where (email, Slack,
   digest)?
8. What are you paying now, in hours or tools, for this visibility?
   Which pricing shape (above) feels obviously wrong, and why?
9. What would a 60–90 day pilot have to prove for you to pay for month
   four? Who else has to say yes?
10. What data or agency coverage gap would be a deal-breaker on day one?

## Honest status

Working demo on labeled demo data; heuristic, confidence-scored
extraction (LLM-assisted extraction is designed-in, not built); live
agency collector implemented behind a polite-fetch interface and pending
verification against the live source; no auth/tenancy/billing yet. The
pilot conversation is how those gaps get prioritized — not a claim that
they are already closed.

---

*DRAFT — NOT SENT. Prepared 2026-12-13. ZQM is a portfolio pen name for
Alex Zelenski, not an entity.*
