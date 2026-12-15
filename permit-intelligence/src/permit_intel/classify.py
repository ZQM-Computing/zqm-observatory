"""Heuristic document classification for ZQM Permit Intelligence (WS2).

``classify_document(title, text) -> (classification, confidence, reasons)``

Classes (per CONTRACT.md): rai_letter, substantive_response,
partial_response, fee_receipt, extension_request, administrative,
permit_issued, tsr, plans, other, unknown.

Design notes / honesty
-----------------------
This is a transparent keyword/structure heuristic, NOT a learned model and
NOT an LLM.  Confidence values are calibrated judgement bands for triage,
not measured probabilities.  Every decision returns human-readable
``reasons`` naming the signals that fired so a reviewer can audit it.

The load-bearing rule: **a fee receipt must never classify as a
substantive or partial response.**  Receipt / payment / fee / amount-due
language *without substantive technical content* is ``fee_receipt`` even
when the title says "RAI Response".  The fee gate therefore runs before
any response logic and looks at the *body*: a cover letter that merely
mentions stormwater while transmitting a check ("revised calculations to
follow") carries fee language plus a promise, not technical content, and
is a fee receipt.  Conversely, a genuine response package that happens
to enclose a fee *and* contains real technical content (multiple
technical topics, quantitative results, structured numbered replies) is
classified as the response it is, with the enclosed fee noted in reasons.

Audit fix (fee-gate overreach): fee *mention* is not fee *receipt*.
Before the gate, three identities that merely mention money are carved
out, each guarded so a true receipt cannot slip through: an agency RAI
letter asking please-provide items that incidentally notes the fee was
paid (``rai_letter``); an invoice, which is a bill demanding payment,
not a receipt confirming it (``administrative``); and a notice /
acknowledgment of receipt of the *application* (``administrative``).
A response-framed document enclosing a check that also carries some
actual technical content below the substantive bar is a low-confidence
``partial_response``, never a fee receipt and never substantive.  The
guards: hard receipt-confirming markers (amount paid / paid in full /
confirmation number / receipt identity) block every carve-out, soft
mentions ("payment received", "fee has been paid") do not, and a pure
fee transmittal promising technical work later
("enclosed check, revised calculations to follow") stays
``fee_receipt`` -- a promise is not technical content.

Where an LLM extractor would slot in: as a second opinion behind this
same signature, consulted only for low-confidence / ``unknown`` results,
with its output still required to pass the fee gate above.
"""

from __future__ import annotations

import re

CLASSES = (
    "rai_letter", "substantive_response", "partial_response", "fee_receipt",
    "extension_request", "administrative", "permit_issued", "tsr",
    "plans", "other", "unknown",
)

# ---------------------------------------------------------------- signals

# Fee / payment language.  Weighted: strong phrases count double.
_FEE_STRONG = (
    "fee receipt", "payment receipt", "receipt of payment",
    "payment received", "fee received", "amount due", "balance due",
    "amount paid", "total paid", "payment confirmation",
    "transaction id", "confirmation number", "check no", "check number",
    "enclosed is a check", "enclosed check", "enclosing a check",
    "processing fee", "application fee", "permit fee", "fee of $",
    "paid in full", "invoice", "remittance", "credit card payment",
)
_FEE_WEAK = (
    "receipt", "payment", "fee", "paid", "payable", "check enclosed",
    "wire transfer", "ach payment",
)

# Technical substance: distinct-topic vocabulary of Florida ERP practice.
_TECH_TERMS = (
    "stormwater", "wetland", "umam", "mitigation", "icpr", "basin",
    "discharge", "peak rate", "attenuation", "stage-storage",
    "stage storage", "nutrient", "nitrogen", "phosphorus",
    "water quality", "tmdl", "bmap", "geotechnical", "boring",
    "karst", "sinkhole", "limestone", "species", "gopher tortoise",
    "wildlife", "habitat", "fwc", "floodplain", "flood zone",
    "compensatory storage", "base flood", "operations and maintenance",
    "o&m", "culvert", "runoff", "impervious", "delineation",
    "cross-section", "cross section", "treatment volume",
    "loading analysis", "survey", "elevation", "outfall", "pond",
    "buffer", "surface water", "dredge", "fill", "easement",
    "calculations", "modeling", "modelling", "hydrograph",
    "permeability", "infiltration", "groundwater", "soil",
)

# Quantitative-result tokens: numbers carrying engineering units / values.
_QUANT_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:acres?|ac\b|ft\b|feet|cfs|mg/l|%|percent|"
    r"cf\b|cubic feet|inches|in/hr|credits?|ngvd|navd|ppm|kg/yr|"
    r"lbs/yr|gallons?|sf\b|sq\.?\s*ft)\b",
    re.IGNORECASE,
)
_MONEY_RE = re.compile(r"\$\s?\d[\d,]*(?:\.\d{2})?")

_RAI_LETTER_PHRASES = (
    "request for additional information",
    "additional information is needed",
    "additional information is required",
    "following technical information is needed",
    "following information is needed",
    "application is incomplete",
    "deemed incomplete",
    "please provide the following",
    "in order to complete our review",
    "to sufficiently review the application",
    "additional information request",
)
_RESPONSE_PHRASES = (
    "in response to", "response to the request for additional information",
    "response to rai", "rai response", "responses are provided",
    "response:", "responses to comments", "response to comments",
    "addressing the comments", "enclosed please find our response",
    "hereby submit", "resubmittal", "revised submittal",
)
_PARTIAL_PHRASES = (
    "partial response", "partial submittal", "partial submission",
    "deemed partial", "remaining items", "remaining information",
    "under separate cover", "will be submitted separately",
    "to be submitted at a later date", "forthcoming under separate",
    "items outstanding", "outstanding items", "still outstanding",
    "not yet available", "will follow", "to follow under separate",
)
_EXTENSION_PHRASES = (
    "request an extension", "requesting an extension",
    "extension of time", "extend the deadline", "additional time to respond",
    "request additional time", "extension request",
    "extend the response deadline", "waiver of the time",
)
_PERMIT_ISSUED_PHRASES = (
    "permit is hereby issued", "notice of issuance", "hereby issues",
    "permit has been issued", "issuance of the permit",
    "conditions of this permit", "permittee shall",
    "this permit authorizes", "final permit",
)
_TSR_PHRASES = (
    "technical staff report", "staff report", "tsr",
)
_PLANS_PHRASES = (
    "construction plans", "plan sheets", "sheet index", "drawing no",
    "drawing number", "grading plan", "paving and drainage plan",
    "plan set", "site plan sheet",
)
_ADMIN_PHRASES = (
    "public notice", "meeting notice", "agenda", "transfer of permit",
    "permit transfer", "change of address", "name change",
    "notice of intent", "acknowledgment of receipt of application",
    "acknowledgement of receipt", "application received",
    "pre-application meeting", "preapplication meeting",
    "site visit", "hearing notice",
)
# Receipt-*confirming* language: asserts money was received/paid.
# Hard markers (amount paid / paid in full / confirmation or
# transaction identifiers / receipt identity) are receipt-document
# evidence and block the pre-gate carve-outs below.  Soft mentions
# ("payment received", "fee has been paid") are exactly the incidental
# fee mention an RAI letter or acknowledgment makes, so they do not
# block -- but with no carve-out structure present they still fall
# into the fee gate.  Deliberately excludes amount/balance due (a
# bill/demand, not a confirmation), "check enclosed" (a transmittal),
# and generic fee mentions ("application fee", "fee of $").
_RECEIPT_CONFIRMING_HARD = (
    "fee receipt", "payment receipt", "receipt of payment",
    "amount paid", "total paid", "paid in full",
    "payment confirmation", "transaction id", "confirmation number",
)
_RECEIPT_CONFIRMING_SOFT = (
    "payment received", "fee received", "has been paid",
)
# Identities that mention money without being a receipt.
_INVOICE_SIGNALS = (
    "invoice number", "invoice no", "invoice date", "this invoice",
    "invoice for", "billed to", "bill to", "remit to", "amount due",
    "balance due", "due date",
)
_APPLICATION_RECEIPT_PHRASES = (
    "notice of receipt", "acknowledgment of receipt",
    "acknowledgement of receipt", "receipt of application",
    "receipt of your application", "application received",
    "acknowledgment of application", "acknowledgement of application",
)
# Applicant answer structure: blocks the agency-RAI carve-out.
_ANSWER_PHRASES = (
    "response to comment", "responses are provided",
    "enclosed please find our response", "response to comments",
)
# Promise of future technical work (not technical content itself).
_PROMISE_PHRASES = (
    "to follow", "will follow", "under separate cover",
    "will be submitted", "to be submitted", "forthcoming",
    "once our engineer", "at a later date",
)
_PLEASE_PROVIDE_RE = re.compile(r"\bplease\s+(?:provide|submit|revise|clarify|"
                                r"demonstrate|address|include)\b", re.I)
_NUMBERED_RE = re.compile(r"(?m)^\s*(?:comment|item|question)?\s*\(?\d{1,2}"
                          r"[.)]\s+\S")
_SHEET_RE = re.compile(r"\b(?:sheet\s+)?[A-Z]{1,2}-\d{1,3}\b")


def _hits(haystack: str, phrases) -> list[str]:
    return [p for p in phrases if p in haystack]


# Corpus-scale finding (Node-3 Surge scan, 2026-12-14): extracted
# texts reach 45 MB; signal scanning is presence/count based and
# saturates far below that, so cap the scanned body.  Thresholds in
# classify_document (words >= 150 etc.) are unaffected at this cap.
_SIGNAL_BODY_CAP = 1_000_000


def _signals(title: str, text: str) -> dict:
    t = (title or "").lower()
    b = (text or "")[:_SIGNAL_BODY_CAP].lower()
    text = (text or "")[:_SIGNAL_BODY_CAP]
    both = t + "\n" + b
    words = len(b.split())
    tech = _hits(b, _TECH_TERMS)
    quant = len(_QUANT_RE.findall(text or ""))
    numbered = len(_NUMBERED_RE.findall(text or ""))
    fee_strong = _hits(both, _FEE_STRONG)
    fee_weak = _hits(both, _FEE_WEAK)
    money = len(_MONEY_RE.findall(text or "")) + len(_MONEY_RE.findall(title or ""))
    fee_score = 2 * len(fee_strong) + len(fee_weak) + min(money, 3)

    # Substantive technical *content* (not mere mention): several distinct
    # technical topics, plus either real length, quantitative results, or
    # structured numbered replies.  A cover letter name-dropping one or
    # two topics in a paragraph does not clear this bar.
    substantive = (
        (len(tech) >= 4 and (words >= 150 or quant >= 3 or numbered >= 2))
        or (len(tech) >= 3 and quant >= 4 and words >= 80)
        or (len(tech) >= 6 and words >= 100)
    )
    return {
        "title": t, "body": b, "both": both, "words": words,
        "tech": tech, "quant": quant, "numbered": numbered,
        "fee_strong": fee_strong, "fee_weak": fee_weak, "money": money,
        "fee_score": fee_score, "substantive": substantive,
    }


def classify_document(title, text):
    """Classify one permit document.

    Returns ``(classification, confidence, reasons)`` where confidence is
    a heuristic band in [0, 1] and reasons is a list of audit strings.
    """
    title = title or ""
    text = text or ""
    s = _signals(title, text)
    t, b, both = s["title"], s["body"], s["both"]
    reasons: list[str] = []

    def done(cls, conf, *why):
        reasons.extend(why)
        return cls, round(max(0.05, min(0.97, conf)), 2), reasons

    # --- nothing to go on -------------------------------------------------
    if s["words"] < 8 and not t.strip():
        return done("unknown", 0.30,
                    "no title and negligible body text; cannot classify")
    if s["words"] < 8:
        # Title-only classification: allowed, but confidence stays modest
        # and the fee gate still applies to the title itself.  Explicit
        # non-receipt identities win over generic fee words: an invoice
        # is a bill (administrative), a notice of receipt acknowledges
        # the application (administrative), and an RAI title is the
        # agency's request even if it notes the fee was paid.  An
        # explicit fee/payment-receipt title still wins over all three.
        if _hits(t, ("fee receipt", "payment receipt",
                     "receipt of payment", "notice of receipt of payment")):
            return done("fee_receipt", 0.70,
                        "title identifies a fee/payment receipt; fee gate "
                        "overrides any response claim in the title")
        if "invoice" in t:
            return done("administrative", 0.68,
                        "title identifies an invoice (a bill demanding "
                        "payment, not a receipt confirming it); "
                        "administrative, not fee_receipt")
        if _hits(t, _APPLICATION_RECEIPT_PHRASES):
            return done("administrative", 0.68,
                        "title is a notice/acknowledgment of receipt of "
                        "the application, not a fee receipt; "
                        "administrative")
        if ("request for additional information" in t
                or "rai" in t) and "response" not in t:
            return done("rai_letter", 0.62,
                        "title indicates an RAI letter; any fee mention "
                        "is incidental to the agency request; no body text")
        if _hits(both, _FEE_STRONG) or "receipt" in both:
            return done("fee_receipt", 0.70,
                        "fee/receipt language present and body too short "
                        "to show any substantive technical content; fee "
                        "gate overrides any response claim in the title")
        if "technical staff report" in t or t.strip() == "tsr":
            return done("tsr", 0.70, "title indicates a technical staff report")
        if "extension" in t:
            return done("extension_request", 0.65,
                        "title indicates an extension request; no body text")
        if "plans" in t or "plan set" in t:
            return done("plans", 0.65, "title indicates plans; no body text")
        if "rai" in t and "response" not in t:
            return done("rai_letter", 0.60,
                        "title indicates an RAI letter; no body text")
        if "response" in t:
            return done("unknown", 0.35,
                        "title claims a response but there is no body text "
                        "to verify substantive content; not assumed")
        return done("unknown", 0.30,
                    "title alone is insufficient to classify confidently")

    # --- FEE GATE (before any response logic) -----------------------------
    # Fee/payment language without substantive technical content is a fee
    # receipt, whatever the title claims.
    fee_present = s["fee_score"] >= 3 or (
        s["fee_score"] >= 2 and s["words"] < 250)

    # --- pre-gate carve-outs: fee mention is not fee receipt --------------
    # Each requires the absence of hard receipt-confirming markers, so
    # a true receipt (amount paid + paid in full + confirmation ...)
    # can never use them to escape the fee gate -- including a receipt
    # dressed in RAI wording or sprinkled with technical terms.  Soft
    # mentions ("payment received", "has been paid") are the incidental
    # fee mention being carved out and do not block.
    confirming_hard = _hits(both, _RECEIPT_CONFIRMING_HARD)
    confirming_soft = _hits(both, _RECEIPT_CONFIRMING_SOFT)
    receipt_identity = _hits(both, ("fee receipt", "payment receipt",
                                    "receipt of payment"))
    if not s["substantive"]:
        # (b2) Notice/acknowledgment of receipt of the *application*:
        # administrative even when it notes the fee was received.  A
        # receipt-of-payment identity is a fee receipt, not this.
        ack_hits = _hits(both, _APPLICATION_RECEIPT_PHRASES)
        if ack_hits and not receipt_identity \
                and "receipt of payment" not in both:
            return done("administrative", 0.80,
                        "acknowledgment of receipt of the application "
                        "(%s); an application-receipt notice is "
                        "administrative, not a fee receipt, even when "
                        "it mentions the fee" % ", ".join(ack_hits[:3]))
        # (b1) Invoice: a bill demanding payment, not a receipt
        # confirming it -> administrative (audit ruling; the alternative,
        # fee_receipt, conflates owing with paid).  Identity requires
        # "invoice" in the title or >= 2 billing signals in the body, so
        # a fee-demand notice that merely cites an invoice number stays
        # in the fee gate below.  A paid invoice (hard confirming
        # markers) is receipt-like and also stays in the gate.
        invoice_signals = _hits(b, _INVOICE_SIGNALS)
        if ("invoice" in t or len(invoice_signals) >= 2) \
                and "invoice" in both and not confirming_hard:
            return done("administrative", 0.80,
                        "invoice identity (%s): a bill demanding "
                        "payment, not a receipt confirming payment; "
                        "administrative, not fee_receipt"
                        % (", ".join(invoice_signals[:4])
                           or "invoice in title"))
        if fee_present and not confirming_hard:
            rai_hits_pre = _hits(both, _RAI_LETTER_PHRASES)
            please_pre = len(_PLEASE_PROVIDE_RE.findall(text))
            # (a) Agency RAI letter that merely mentions the fee was
            # paid: request language + please-provide items, no answers.
            if ((rai_hits_pre and please_pre >= 1) or please_pre >= 2) \
                    and not _hits(both, _ANSWER_PHRASES):
                conf = 0.86 if rai_hits_pre and please_pre >= 2 else 0.78
                return done("rai_letter", conf,
                            "agency request structure (%s; %d "
                            "'please provide/submit/revise' item(s)) "
                            "with no substantive answers; the fee "
                            "mention (%s) is incidental, not a receipt"
                            % (", ".join(rai_hits_pre[:3])
                               or "please-provide items", please_pre,
                               ", ".join(confirming_soft
                                         or s["fee_strong"][:2]
                                         or s["fee_weak"][:2])))
            # (c) Response-framed, check/fee enclosed, with some actual
            # technical content below the substantive bar: a thin
            # partial response at low confidence -- not a fee receipt,
            # and not promoted to substantive.  A pure transmittal
            # promising work later has no quantitative/numbered
            # content and stays in the fee gate.
            resp_pre = _hits(both, _RESPONSE_PHRASES)
            promise = _hits(both, _PROMISE_PHRASES)
            actual_technical = (
                (len(s["tech"]) >= 2 and s["quant"] >= 1)
                or (len(s["tech"]) >= 3 and s["numbered"] >= 1)
                or (len(s["tech"]) >= 3 and s["words"] >= 60
                    and not promise))
            if (resp_pre or "response" in t) and actual_technical \
                    and not _hits(both, _EXTENSION_PHRASES) \
                    and "technical staff report" not in both:
                conf = 0.58 if s["quant"] >= 2 else 0.52
                return done("partial_response", conf,
                            "response framing (%s) with a check/fee "
                            "enclosed, but also actual technical "
                            "content below the substantive bar (%d "
                            "topics, %d quantitative result(s), %d "
                            "words); thin partial response at low "
                            "confidence, needs human review -- not a "
                            "fee receipt, not substantive"
                            % (", ".join(resp_pre[:2]) or "title",
                               len(s["tech"]), s["quant"], s["words"]))

    if fee_present and not s["substantive"]:
        why = [
            "fee/payment language present (%s)"
            % ", ".join((s["fee_strong"] + s["fee_weak"])[:5]),
            "no substantive technical content: %d distinct technical "
            "topic(s), %d quantitative result(s), %d words"
            % (len(s["tech"]), s["quant"], s["words"]),
        ]
        if "response" in t:
            why.append("title claims a response, but the body is a "
                       "receipt/transmittal only; fee gate overrides title")
        conf = 0.92 if s["fee_score"] >= 5 else 0.82
        return done("fee_receipt", conf, *why)
    if fee_present and s["substantive"]:
        reasons.append("fee/payment language present, but the body also "
                       "contains substantive technical content; classified "
                       "on the technical content, fee noted as enclosed")

    # --- technical staff report -------------------------------------------
    tsr_hits = _hits(both, _TSR_PHRASES)
    if "technical staff report" in t or (
            "technical staff report" in b[:600] and s["words"] > 200):
        return done("tsr", 0.90,
                    "identifies itself as a technical staff report")

    # --- permit issued ------------------------------------------------------
    issued_hits = _hits(both, _PERMIT_ISSUED_PHRASES)
    if len(issued_hits) >= 2 or "notice of issuance" in both:
        return done("permit_issued", 0.88,
                    "issuance language: " + ", ".join(issued_hits[:4]))

    # --- extension request --------------------------------------------------
    ext_hits = _hits(both, _EXTENSION_PHRASES)
    if ext_hits and not (s["substantive"] and s["words"] > 600):
        return done("extension_request", 0.86,
                    "extension language: " + ", ".join(ext_hits[:3]),
                    "no substantive technical response content accompanies "
                    "the request" if not s["substantive"] else
                    "extension request is the document's purpose")

    # --- RAI letter vs response ---------------------------------------------
    rai_hits = _hits(both, _RAI_LETTER_PHRASES)
    resp_hits = _hits(both, _RESPONSE_PHRASES)
    please_provide = len(_PLEASE_PROVIDE_RE.findall(text))
    asks_questions = please_provide >= 2 or (
        rai_hits and please_provide >= 1)
    answers = bool(resp_hits) and s["substantive"]

    if rai_hits and asks_questions and not answers:
        conf = 0.90 if len(rai_hits) >= 2 else 0.80
        return done("rai_letter", conf,
                    "agency request language: " + ", ".join(rai_hits[:3]),
                    "%d 'please provide/submit/revise' item(s); no "
                    "substantive answers present" % please_provide)
    if "request for additional information" in t and "response" not in t \
            and not answers:
        return done("rai_letter", 0.78,
                    "title is a request for additional information and the "
                    "body contains no substantive answers")

    # --- responses (substantive content required) ---------------------------
    partial_hits = _hits(both, _PARTIAL_PHRASES)
    if s["substantive"] and (resp_hits or "response" in t
                              or "resubmittal" in t):
        if partial_hits:
            return done("partial_response", 0.84,
                        "substantive technical content (%d topics, %d "
                        "quantitative results)" % (len(s["tech"]), s["quant"]),
                        "explicit partial/incomplete markers: "
                        + ", ".join(partial_hits[:3]))
        return done("substantive_response", 0.86,
                    "response framing (%s) with substantive technical "
                    "content: %d topics, %d quantitative results, %d words"
                    % (", ".join(resp_hits[:3]) or "title",
                       len(s["tech"]), s["quant"], s["words"]))
    if partial_hits and s["substantive"]:
        return done("partial_response", 0.78,
                    "partial/incomplete markers (%s) with some substantive "
                    "technical content" % ", ".join(partial_hits[:3]))

    # A document that *claims* to be a response but shows no substantive
    # technical content must not be promoted on its title.  (Fee cases are
    # already caught above; this covers empty cover letters etc.)
    if ("response" in t or resp_hits) and not s["substantive"]:
        if partial_hits:
            return done("partial_response", 0.45,
                        "claims a partial response but substantive "
                        "technical content is thin (%d topics, %d words); "
                        "low confidence, needs human review"
                        % (len(s["tech"]), s["words"]))
        return done("administrative", 0.50,
                    "claims to be a response but contains no substantive "
                    "technical content (%d topics, %d quantitative results, "
                    "%d words); treated as transmittal/administrative, "
                    "NOT a substantive response"
                    % (len(s["tech"]), s["quant"], s["words"]))

    # Substantive technical document with no response framing: could be a
    # report/plans package.  Plans if sheet/drawing structure dominates.
    plan_hits = _hits(both, _PLANS_PHRASES)
    sheets = len(_SHEET_RE.findall(text))
    if plan_hits and (sheets >= 2 or "plans" in t):
        return done("plans", 0.80,
                    "plan/drawing language (%s), %d sheet references"
                    % (", ".join(plan_hits[:3]), sheets))
    if "plans" in t and s["words"] < 400:
        return done("plans", 0.68, "title indicates plans")

    # --- administrative -------------------------------------------------------
    admin_hits = _hits(both, _ADMIN_PHRASES)
    if admin_hits:
        return done("administrative", 0.76,
                    "administrative language: " + ", ".join(admin_hits[:3]))

    if rai_hits:
        return done("rai_letter", 0.62,
                    "some RAI-request language (%s) but structure is "
                    "ambiguous; low confidence" % ", ".join(rai_hits[:2]))
    if s["substantive"]:
        return done("other", 0.55,
                    "substantive technical content (%d topics) but no "
                    "response/RAI/issuance framing matched; left as other "
                    "rather than guessed" % len(s["tech"]))
    if s["words"] >= 40:
        return done("other", 0.45,
                    "readable document (%d words) matching no known class; "
                    "left as other rather than guessed" % s["words"])
    return done("unknown", 0.35,
                "insufficient signal (%d words) to classify" % s["words"])
