"""Audit regression tests: defect 4 (fee-gate overreach) + defect 7
(collector parser robustness).

Defect 4: fee *mention* is not fee *receipt* -- a short agency RAI
letter noting the fee was paid is rai_letter, an invoice (a bill) and
a notice of receipt of the application are administrative, and a
response-framed check-enclosed document with some technical content
below the substantive bar is a low-confidence partial_response.  The
load-bearing rule is unchanged: fee receipts (including RAI-worded
ones and RAI-response titles over payment bodies) never classify
substantive/partial, a pure fee transmittal stays fee_receipt, and a
genuine response enclosing a fee with technical substance stays
substantive_response.

Defect 7: parse_prmtdocs_index isolates bad rows into an accounted
"rejects" list (good rows still parse, nothing silently dropped),
coerces/ignores non-string fields safely, and a fetch with rejects is
recorded as a partial monitor run.  No live network: the collector
test injects its opener.

Run: PYTHONPATH=src python3 -m unittest tests.test_audit_fixes_classify
"""

import json
import unittest

from permit_intel.classify import classify_document
from permit_intel.collector import (CollectorError, SJRWMDCollector,
                                   parse_prmtdocs_index)
from permit_intel.db import connect, init_db

RECEIPT_BODY = """\
Payment Receipt
Application Number 12345-7
Amount paid: $2,500.00
Payment received by credit card. Transaction ID 8841207.
Confirmation number: RCPT-5521. Balance due: $0.00.
Thank you for your payment.
"""

SUBSTANTIVE_WITH_FEE = """\
In response to the District's request for additional information dated
January 5, 2026, we submit the following. A check is enclosed for the
application fee of $500.00.

Response to Comment 1: Revised stormwater calculations are enclosed.
The ICPR model shows the post-development peak discharge rate of
14.2 cfs does not exceed the pre-development rate of 15.8 cfs for the
25-year storm event. The stage-storage table for Basin 2 is included
as Exhibit A, with attenuation provided in the detention pond. Basin
impervious area is 62 percent and treatment volume is 1.84 acres of
storage at elevation 42.5 ft.

Response to Comment 2: The treatment volume calculation has been
revised; impervious area for each basin now matches the plans, and the
runoff coefficients were updated accordingly. Discharge through the
outfall culvert is 9.6 cfs at the design storm.
"""


class TestDefect4CarveOuts(unittest.TestCase):
    def assertClass(self, expected, title, text):
        cls, conf, reasons = classify_document(title, text)
        self.assertEqual(cls, expected,
                         "%r -> %s (%s)" % (title, cls, reasons))
        self.assertTrue(reasons)
        return conf, reasons

    # (a) short agency RAI letter merely mentioning fee paid
    def test_short_rai_letter_fee_paid_is_rai_not_fee_receipt(self):
        self.assertClass(
            "rai_letter", "Request for Additional Information",
            "Dear applicant: your application fee of $2,500 has been "
            "paid and payment received. Additional information is "
            "needed to complete our review. Please provide revised "
            "stormwater calculations for Basin 2. Please provide a "
            "UMAM assessment for the wetland impact.")

    def test_rai_please_provide_items_fee_mention_is_rai(self):
        self.assertClass(
            "rai_letter", "District Letter",
            "The application is incomplete. The permit fee was paid. "
            "Please provide a nutrient loading analysis. Please "
            "submit revised basin calculations. Please clarify the "
            "wetland buffer width.")

    # (b) invoice -> administrative (a bill, not a receipt)
    def test_invoice_is_administrative(self):
        self.assertClass(
            "administrative", "Invoice",
            "Invoice Number 9917. Billed to Example Development "
            "Group. Application fee: $1,250.00. Amount due: "
            "$1,250.00. Due date: February 1, 2026. Please remit "
            "payment to the District.")

    def test_invoice_body_identity_neutral_title(self):
        self.assertClass(
            "administrative", "District Correspondence",
            "Invoice No. 9918. Invoice date: January 10, 2026. "
            "Billed to Example Development Group for the permit fee. "
            "Amount due: $750.00. Balance due: $750.00.")

    def test_invoice_title_only_is_administrative(self):
        self.assertClass("administrative", "Invoice - $1,250", "")

    def test_paid_invoice_stays_fee_receipt(self):
        # Hard confirming markers (amount paid + paid in full):
        # receipt-like, fee gate keeps it.
        self.assertClass(
            "fee_receipt", "Invoice",
            "Invoice Number 9917. Amount paid: $1,250.00. Paid in "
            "full; payment received January 12, 2026.")

    # (b) notice of receipt of application -> administrative
    def test_notice_of_receipt_of_application_is_administrative(self):
        self.assertClass(
            "administrative", "Notice of Receipt",
            "Notice of receipt: the District acknowledges receipt of "
            "application 12345-7. Application received January 5, "
            "2026. The application fee was received with the "
            "submittal.")

    def test_notice_of_receipt_title_only_is_administrative(self):
        self.assertClass("administrative", "Notice of Receipt", "")

    def test_notice_of_receipt_of_payment_is_fee_receipt(self):
        self.assertClass(
            "fee_receipt", "Notice of Receipt of Payment",
            "Notice of receipt of payment. Amount paid: $500.00. "
            "Payment received by check. Confirmation number: "
            "RCPT-99.")

    # (c) response-framed + check enclosed + thin technical content
    def test_thin_response_check_enclosed_is_partial_low_confidence(self):
        conf, _ = self.assertClass(
            "partial_response", "RAI Response",
            "In response to the request for additional information, "
            "check enclosed for the application fee of $500. Revised "
            "basin calculations show peak discharge of 12.4 cfs and "
            "treatment volume for the stormwater pond; the wetland "
            "buffer is maintained.")
        self.assertLess(conf, 0.65)

    def test_thin_qualitative_response_check_enclosed_is_partial(self):
        conf, _ = self.assertClass(
            "partial_response", "RAI Response",
            "In response to the request for additional information, "
            "we enclose a check for the application fee. The revised "
            "stormwater design routes basin runoff through the "
            "detention pond before discharge at the outfall, and the "
            "wetland buffer along the surface water is preserved "
            "with a conservation easement. The nutrient loading "
            "analysis addresses nitrogen and phosphorus from the "
            "impervious area, and the culvert sizing was checked "
            "against the floodplain elevation at the site boundary.")
        self.assertLess(conf, 0.65)

    def test_pure_fee_transmittal_stays_fee_receipt(self):
        # Promise of future work is not technical content.
        self.assertClass(
            "fee_receipt", "RAI Response",
            "Dear Reviewer: enclosed check for the application fee "
            "of $2,500.00. Revised stormwater calculations and "
            "wetland information to follow under separate cover. "
            "Please confirm receipt of payment. Check No. 1042.")

    def test_long_promise_transmittal_stays_fee_receipt(self):
        self.assertClass(
            "fee_receipt", "RAI Response",
            "In response to the request for additional information, "
            "enclosed is a check for the application fee of "
            "$2,500.00 for the Cypress Landing project. The revised "
            "stormwater calculations, basin discharge analysis, "
            "wetland delineation, and nutrient loading work will be "
            "submitted under separate cover once our engineer "
            "completes them later this month. Please confirm "
            "receipt of payment at your convenience.")


class TestDefect4LoadBearingRule(unittest.TestCase):
    """Auditor adversarial cases: receipts never substantive/partial."""

    def assertFee(self, title, text):
        cls, conf, reasons = classify_document(title, text)
        self.assertEqual(cls, "fee_receipt",
                         "%r -> %s (%s)" % (title, cls, reasons))
        self.assertNotIn(cls, ("substantive_response",
                               "partial_response"))
        self.assertTrue(reasons)

    def test_fee_receipt_with_rai_wording(self):
        self.assertFee(
            "Request for Additional Information - Fee Receipt",
            "Regarding the request for additional information: "
            "payment received for the application fee. Amount paid: "
            "$2,500.00. Paid in full. Confirmation number: RCPT-1. "
            "Please provide the transaction id on future payments.")

    def test_rai_response_title_over_payment_body(self):
        self.assertFee("RAI Response", RECEIPT_BODY)
        self.assertFee("Response to Request for Additional "
                       "Information", RECEIPT_BODY)

    def test_short_fee_body(self):
        self.assertFee("Transmittal",
                       "Fee receipt. Amount paid $500. Payment "
                       "received. Thank you.")
        self.assertFee("Fee Receipt - $2,500", "")

    def test_receipt_sprinkled_with_technical_terms_stays_fee(self):
        # Hard confirming markers block the thin-response carve-out
        # even with quantitative technical terms sprinkled in.
        self.assertFee(
            "RAI Response",
            "In response to the RAI, payment received. Amount paid: "
            "$500.00, paid in full. Basin discharge is 12.4 cfs; "
            "stormwater pond treatment volume and wetland buffer "
            "noted. Confirmation number: RCPT-7.")

    def test_amount_due_fee_demand_notice_stays_fee(self):
        # Boundary pinned by the pre-existing suite: a fee-demand
        # notice citing an invoice number is not an invoice document.
        self.assertFee(
            "RAI Response",
            "Notice: an additional application fee is required. "
            "Amount due: $1,250.00. Please remit payment so review "
            "of your response can continue. Invoice 9917.")

    def test_genuine_response_enclosing_fee_stays_substantive(self):
        cls, conf, reasons = classify_document(
            "RAI Response", SUBSTANTIVE_WITH_FEE)
        self.assertEqual(cls, "substantive_response", reasons)
        self.assertTrue(any("fee" in r.lower() for r in reasons))


def good_row(reg_doc_id, **overrides):
    row = {
        "regDocId": reg_doc_id,
        "docType": "Correspondence",
        "docName": "EREG_%s" % reg_doc_id,
        "docDt": 1758000000000,
        "uploadDt": 1758000000000,
        "docSize": 1234,
        "webCmmnts": "RAI Letter",
        "docUrl": "https://example.invalid/apps/idcplg?x=1",
    }
    row.update(overrides)
    return row


def parse(rows):
    return parse_prmtdocs_index(
        rows, "15570", 92, "https://example.invalid/prmtDocs",
        "2026-12-13T23:30:00+00:00")


class TestDefect7ParserRobustness(unittest.TestCase):
    def test_non_string_web_cmmnts_ignored_with_fallback(self):
        rows = [
            good_row(1, webCmmnts=12345),
            good_row(2, webCmmnts=["RAI", "Letter"]),
            good_row(3, webCmmnts={"text": "RAI Letter"}),
            good_row(4, webCmmnts=None, letterCmmnts=999,
                     docDsc="Fee Receipt"),
            good_row(5, webCmmnts="  RAI Letter  "),
        ]
        record = parse(rows)  # must not raise AttributeError
        self.assertEqual(len(record["documents"]), 5)
        self.assertEqual(record["rejects"], [])
        titles = {d["source_document_id"]: d["title"]
                  for d in record["documents"]}
        self.assertIn("EREG_1", titles["1"])  # fell back to docName
        self.assertIn("EREG_2", titles["2"])
        self.assertIn("EREG_3", titles["3"])
        self.assertIn("Fee Receipt", titles["4"])  # fell to docDsc
        self.assertIn("RAI Letter", titles["5"])

    def test_missing_reg_doc_id_is_reject_not_batch_failure(self):
        rows = [good_row(1), {"docType": "Permit"}, good_row(3)]
        record = parse(rows)
        self.assertEqual(
            [d["source_document_id"] for d in record["documents"]],
            ["1", "3"])
        self.assertEqual(len(record["rejects"]), 1)
        reject = record["rejects"][0]
        self.assertEqual(reject["row_index"], 1)
        self.assertIn("regDocId", reject["reason"])
        self.assertIn("Permit", reject["row_repr"])
        # Accounted: nothing silently dropped.
        self.assertEqual(
            len(record["documents"]) + len(record["rejects"]),
            len(rows))

    def test_various_bad_rows_isolated(self):
        rows = [
            good_row(1),
            "not a dict",
            None,
            good_row(""),
            good_row(["list-id"]),
            good_row(True),
            good_row(7),
        ]
        record = parse(rows)
        self.assertEqual(
            [d["source_document_id"] for d in record["documents"]],
            ["1", "7"])
        self.assertEqual(len(record["rejects"]), 5)
        self.assertEqual(
            [r["row_index"] for r in record["rejects"]],
            [1, 2, 3, 4, 5])
        self.assertEqual(
            len(record["documents"]) + len(record["rejects"]),
            len(rows))

    def test_non_string_label_and_url_fields_coerced_safely(self):
        record = parse([good_row(
            9, webCmmnts=1.5, docName=["x"], docType=42,
            docUrl={"href": "x"}, docDt="not-a-date")])
        doc = record["documents"][0]
        self.assertIn("document", doc["title"])
        self.assertEqual(doc["doc_type"], "42")
        self.assertIsNone(doc["source_url"])
        self.assertIsNone(doc["published_at"])
        self.assertEqual(len(doc["sha256"]), 64)

    def test_all_rows_bad_raises_visible_failure(self):
        with self.assertRaises(CollectorError) as ctx:
            parse([{"docType": "Permit"}, "junk"])
        self.assertIn("rejected", str(ctx.exception))

    def test_non_list_still_raises(self):
        with self.assertRaises(CollectorError):
            parse({"not": "a list"})

    def test_fetch_with_rejects_records_partial_monitor_run(self):
        conn = connect(":memory:")
        init_db(conn)
        rows = [good_row(1), {"docType": "Permit"}, good_row(3)]

        def opener(url, headers, timeout):
            if url.endswith("/robots.txt"):
                return b"User-agent: *\nAllow: /\n"
            return json.dumps(rows).encode()

        collector = SJRWMDCollector(conn=conn, opener=opener,
                                    min_interval=0)
        records = collector.fetch_permit_index("15570", sequences=[92])
        self.assertEqual(len(records[0]["documents"]), 2)
        self.assertEqual(len(records[0]["rejects"]), 1)
        row = conn.execute(
            "SELECT * FROM monitor_runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        self.assertEqual(row["status"], "partial")
        self.assertEqual(row["docs_seen"], 2)
        self.assertIn("rejected", row["error"])
        self.assertIn("regDocId", row["error"])


if __name__ == "__main__":
    unittest.main()
