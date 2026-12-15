"""WS2 tests: classification (fee gate), RAI extraction, reconciliation.

Standalone: creates the tables it needs directly via sqlite3 DDL copied
from CONTRACT.md; does not import db.py (WS1, built in parallel).
Run: PYTHONPATH=src python3 -m unittest tests.test_rai -v
  or python3 -m unittest discover -s tests -v   (from project root)
"""

import os
import sqlite3
import sys
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), "..", "src"))

from permit_intel.classify import classify_document  # noqa: E402
from permit_intel.rai import (  # noqa: E402
    extract_rai_items, parse_deadline, reconcile, store_rai_items)

# ---------------------------------------------------------------- fixtures
# Original fixture text written in Florida ERP RAI style (not copied).

RAI_LETTER = """\
January 5, 2026

Jordan Ellis
Example Development Group
Sent via email

Re:   Cypress Landing Subdivision
      Application Number 12345-7
      (Please reference the application number on all correspondence.)

Dear Ms. Ellis:

The District has received your Individual Environmental Resource Permit
application. Upon review of the proposed project, the following technical
information is needed to sufficiently review the application. Please
respond within 90 days of the date of this letter.

STORMWATER:
1. Please provide revised stormwater calculations demonstrating that the
   post-development peak discharge rate does not exceed the
   pre-development rate for the 25-year storm event. Include a
   stage-storage table for Basin 2 and the ICPR node summary.
2. The treatment volume calculation appears to use an impervious area
   inconsistent with the plans. Please revise the calculations and
   clarify the impervious percentage used for each basin.

WETLANDS:
3. Please provide a UMAM assessment for the proposed 0.42 acres of
   wetland impact and identify the mitigation proposed to offset the
   functional loss, including any preservation area and buffer.
4. Please clarify the secondary impacts to the adjacent surface water
   and demonstrate that the 25-foot buffer will be maintained.

WATER QUALITY:
5. Please provide a nutrient loading analysis for nitrogen and
   phosphorus and demonstrate compliance with the applicable BMAP
   reduction requirements for the impaired receiving water.

GEOTECHNICAL:
6. The geotechnical report does not address karst features. Please
   provide additional soil borings in the pond area and discuss
   sinkhole risk and seasonal high groundwater elevation.

SPECIES:
7. Please provide a listed species survey, including gopher tortoise
   burrow locations, and coordinate with FWC regarding wildlife habitat
   on the site.

FLOODPLAIN:
8. Please provide floodplain compensation calculations showing that
   compensatory storage is provided between the base flood elevation
   and the seasonal high water table within the flood zone.

OPERATIONS:
9. Please provide an operations and maintenance plan identifying the
   maintenance entity responsible for inspection of the stormwater
   management system during the operation phase.

ADMINISTRATIVE:
10. Please provide a signed agent authorization letter and the legal
    description of the project parcel.

If you have any questions, please contact the reviewer.

Sincerely,
District Reviewer
"""

RECEIPT_BODY = """\
Payment Receipt
Application Number 12345-7
Amount paid: $2,500.00
Payment received by credit card. Transaction ID 8841207.
Confirmation number: RCPT-5521. Balance due: $0.00.
Thank you for your payment.
"""

RECEIPT_COVER_LETTER = """\
Dear District Reviewer:

Enclosed is a check in the amount of $2,500.00 for the application fee
for the Cypress Landing RAI response. The revised stormwater
calculations and wetland information will follow under separate cover
once our engineer completes them.

Please confirm receipt of payment. Amount due after this payment:
$0.00. Check No. 1042.

Sincerely,
Jordan Ellis
"""

SUBSTANTIVE_RESPONSE = """\
In response to the District's request for additional information dated
January 5, 2026, we submit the following.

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

PARTIAL_RESPONSE = """\
Partial response to the request for additional information. The
remaining items will be submitted under separate cover.

Response to Comment 3: A UMAM assessment for the 0.42 acres of wetland
impact is enclosed. Functional loss is 0.18 credits; mitigation is
proposed through preservation of 3.1 acres of wetland with a 25-foot
buffer and a conservation easement over the preservation area. The
wetland delineation was verified in the field and surface water
boundaries are shown on the exhibit. Secondary impacts were evaluated
and the buffer will be maintained along the adjacent surface water.
"""

EXTENSION_LETTER = """\
Dear District Reviewer:

We respectfully request an extension of time to respond to the request
for additional information dated January 5, 2026. Our engineer needs
additional time to complete the work. We request an extension of 60
days and ask that the response deadline be extended accordingly.

Sincerely,
Jordan Ellis
"""

DDL = """
CREATE TABLE permits (
  id TEXT PRIMARY KEY, agency TEXT, permit_no TEXT, sequence TEXT,
  title TEXT, applicant_name TEXT, status TEXT, county TEXT,
  lat REAL, lon REAL, source_url TEXT, first_seen TEXT, last_seen TEXT,
  is_demo INT);
CREATE TABLE documents (
  id TEXT PRIMARY KEY, permit_id TEXT, title TEXT, doc_type TEXT,
  source_url TEXT, local_path TEXT, sha256 TEXT, retrieved_at TEXT,
  published_at TEXT, text TEXT, classification TEXT,
  classification_confidence REAL, is_demo INT);
CREATE TABLE rai_items (
  id TEXT PRIMARY KEY, permit_id TEXT, document_id TEXT, item_no TEXT,
  text TEXT, discipline TEXT, deliverable TEXT, deadline TEXT,
  status TEXT, confidence REAL);
CREATE TABLE reconciliations (
  id TEXT PRIMARY KEY, rai_item_id TEXT, document_id TEXT, verdict TEXT,
  rationale TEXT, confidence REAL, verified_by TEXT, verified_at TEXT);
"""


def make_conn():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(DDL)
    return conn


def add_permit(conn, pid="TEST-12345-7"):
    conn.execute(
        "INSERT INTO permits (id, agency, permit_no, sequence, title,"
        " status, is_demo) VALUES (?, 'SJRWMD', '12345', '7',"
        " 'Cypress Landing', 'under review', 1)", (pid,))
    conn.commit()
    return pid


def add_doc(conn, doc_id, permit_id, title, text, classification=None):
    if classification is None:
        classification, conf, _ = classify_document(title, text)
    else:
        conf = 0.9
    conn.execute(
        "INSERT INTO documents (id, permit_id, title, text, classification,"
        " classification_confidence, is_demo) VALUES (?, ?, ?, ?, ?, ?, 1)",
        (doc_id, permit_id, title, text, classification, conf))
    conn.commit()
    return classification


# ------------------------------------------------------------ classify

class TestFeeGate(unittest.TestCase):
    """Fee receipts must NEVER classify as substantive/partial response."""

    def assertFee(self, title, text):
        cls, conf, reasons = classify_document(title, text)
        self.assertEqual(cls, "fee_receipt",
                         "%r -> %s (%s)" % (title, cls, reasons))
        self.assertNotIn(cls, ("substantive_response", "partial_response"))
        self.assertGreaterEqual(conf, 0.7)
        self.assertTrue(reasons)

    def test_plain_receipt(self):
        self.assertFee("Fee Receipt", RECEIPT_BODY)

    def test_rai_response_title_receipt_body(self):
        # Adversarial: title claims a response, body is a receipt.
        self.assertFee("RAI Response", RECEIPT_BODY)
        self.assertFee("Response to Request for Additional Information",
                       RECEIPT_BODY)
        self.assertFee("Substantive RAI Response - Complete Submittal",
                       RECEIPT_BODY)

    def test_receipt_plus_cover_letter(self):
        # Adversarial: cover letter transmitting a check, promising
        # technical work later, name-dropping technical topics.
        self.assertFee("RAI Response", RECEIPT_COVER_LETTER)
        self.assertFee("Transmittal", RECEIPT_COVER_LETTER)

    def test_amount_due_notice(self):
        self.assertFee(
            "RAI Response",
            "Notice: an additional application fee is required. Amount "
            "due: $1,250.00. Please remit payment so review of your "
            "response can continue. Invoice 9917.")

    def test_fee_receipt_title_only(self):
        cls, conf, _ = classify_document("Fee Receipt - $2,500", "")
        self.assertEqual(cls, "fee_receipt")

    def test_response_package_enclosing_fee_stays_response(self):
        # Genuine technical content + a fee mention is a response, with
        # the fee noted -- the gate is about absence of substance.
        text = SUBSTANTIVE_RESPONSE + (
            "\nThe application fee of $2,500.00 was paid by check; "
            "payment receipt is enclosed for reference.\n")
        cls, conf, reasons = classify_document("RAI Response", text)
        self.assertEqual(cls, "substantive_response", reasons)
        self.assertTrue(any("fee" in r.lower() for r in reasons))

    def test_empty_response_claim_not_promoted(self):
        cls, conf, reasons = classify_document(
            "RAI Response",
            "Dear Reviewer: enclosed please find our response to the "
            "RAI. Please let us know if you need anything else. "
            "Sincerely, Jordan Ellis")
        self.assertNotIn(cls, ("substantive_response", "partial_response"))


class TestClassifyOther(unittest.TestCase):
    def test_rai_letter(self):
        cls, conf, reasons = classify_document(
            "Request for Additional Information", RAI_LETTER)
        self.assertEqual(cls, "rai_letter", reasons)
        self.assertGreaterEqual(conf, 0.75)

    def test_substantive_response(self):
        cls, conf, reasons = classify_document(
            "RAI Response", SUBSTANTIVE_RESPONSE)
        self.assertEqual(cls, "substantive_response", reasons)

    def test_partial_response(self):
        cls, conf, reasons = classify_document(
            "Partial RAI Response", PARTIAL_RESPONSE)
        self.assertEqual(cls, "partial_response", reasons)

    def test_extension(self):
        cls, conf, reasons = classify_document(
            "Extension Request", EXTENSION_LETTER)
        self.assertEqual(cls, "extension_request", reasons)

    def test_tsr(self):
        text = ("Technical Staff Report\nApplication 12345-7\n"
                "Staff recommends approval subject to conditions. " * 12)
        cls, _, reasons = classify_document("Technical Staff Report", text)
        self.assertEqual(cls, "tsr", reasons)

    def test_permit_issued(self):
        text = ("Notice of Issuance. The permit is hereby issued. "
                "This permit authorizes construction as described. "
                "The permittee shall comply with the conditions of this "
                "permit at all times.")
        cls, _, reasons = classify_document("Notice of Issuance", text)
        self.assertEqual(cls, "permit_issued", reasons)

    def test_plans(self):
        text = ("Construction plans sheet index: C-1 cover, C-2 grading "
                "plan, C-3 paving and drainage plan, C-4 details. "
                "Drawing no. 22041.")
        cls, _, reasons = classify_document("Construction Plans", text)
        self.assertEqual(cls, "plans", reasons)

    def test_unknown_empty(self):
        cls, conf, _ = classify_document("", "")
        self.assertEqual(cls, "unknown")
        self.assertLess(conf, 0.5)


# ------------------------------------------------------------ extraction

class TestExtraction(unittest.TestCase):
    def setUp(self):
        self.items = extract_rai_items("doc-rai", "TEST-12345-7", RAI_LETTER)

    def test_item_count_and_numbering(self):
        self.assertEqual(len(self.items), 10,
                         [i["item_no"] for i in self.items])
        self.assertEqual([i["item_no"] for i in self.items],
                         [str(n) for n in range(1, 11)])

    def test_every_item_links_source_document(self):
        for item in self.items:
            self.assertEqual(item["document_id"], "doc-rai")
            self.assertEqual(item["permit_id"], "TEST-12345-7")
            self.assertEqual(item["status"], "open")
            self.assertGreater(item["confidence"], 0.5)
            self.assertLessEqual(item["confidence"], 0.92)

    def test_discipline_mapping(self):
        by_no = {i["item_no"]: i for i in self.items}
        self.assertEqual(by_no["1"]["discipline"], "stormwater")
        self.assertEqual(by_no["3"]["discipline"], "wetlands/environmental")
        self.assertEqual(by_no["5"]["discipline"],
                         "water quality/nutrients")
        self.assertEqual(by_no["6"]["discipline"], "geotechnical/karst")
        self.assertEqual(by_no["7"]["discipline"], "species/wildlife")
        self.assertEqual(by_no["8"]["discipline"], "floodplain")
        self.assertEqual(by_no["9"]["discipline"],
                         "operations & maintenance")
        self.assertEqual(by_no["10"]["discipline"], "legal/administrative")

    def test_deliverable_extraction(self):
        by_no = {i["item_no"]: i for i in self.items}
        self.assertIn("calculations", by_no["1"]["deliverable"])
        self.assertIn("umam", by_no["3"]["deliverable"].lower())
        self.assertIn("nutrient", by_no["5"]["deliverable"].lower())
        self.assertIn("operations and maintenance plan",
                      by_no["9"]["deliverable"].lower())

    def test_deadline_from_within_days_anchored_to_letter(self):
        # Jan 5, 2026 + 90 days = Apr 5, 2026.
        for item in self.items:
            self.assertEqual(item["deadline"], "2026-04-05")

    def test_bulleted_items(self):
        text = ("Please address the following:\n"
                "- Provide a wetland delineation signed by a qualified "
                "environmental scientist for the eastern parcel.\n"
                "- Provide revised stormwater calculations for Basin 1 "
                "showing peak discharge attenuation.\n")
        items = extract_rai_items("d", "p", text)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["discipline"], "wetlands/environmental")

    def test_no_items_no_invention(self):
        self.assertEqual(extract_rai_items("d", "p", ""), [])
        self.assertEqual(
            extract_rai_items("d", "p", "Meeting notes. Lunch was good."),
            [])


class TestDeadlineParsing(unittest.TestCase):
    def test_explicit_cued_date(self):
        self.assertEqual(
            parse_deadline("Please respond no later than March 15, 2026."),
            "2026-03-15")
        self.assertEqual(
            parse_deadline("Response due: 2026-04-01."), "2026-04-01")
        self.assertEqual(
            parse_deadline("Submit by 04/01/2026 the revised plans."),
            "2026-04-01")

    def test_within_days_unanchored(self):
        self.assertEqual(
            parse_deadline("Please respond within 90 days."),
            "within 90 days")

    def test_within_days_anchored(self):
        self.assertEqual(
            parse_deadline("January 5, 2026\nDear Ms. Ellis:\n"
                           "Please respond within 90 days."),
            "2026-04-05")

    def test_bare_date_is_not_deadline(self):
        self.assertIsNone(parse_deadline(
            "The survey was completed on March 15, 2025 by the crew."))

    def test_no_deadline(self):
        self.assertIsNone(parse_deadline("Please provide the report."))


# ------------------------------------------------------------ reconcile

class TestReconcile(unittest.TestCase):
    def setUp(self):
        self.conn = make_conn()
        self.pid = add_permit(self.conn)
        add_doc(self.conn, "doc-rai", self.pid,
                "Request for Additional Information", RAI_LETTER)
        items = extract_rai_items("doc-rai", self.pid, RAI_LETTER)
        self.item_ids = store_rai_items(self.conn, items)

    def statuses(self):
        return {r["item_no"]: r["status"] for r in self.conn.execute(
            "SELECT item_no, status FROM rai_items WHERE permit_id = ?",
            (self.pid,))}

    def test_store_idempotent(self):
        items = extract_rai_items("doc-rai", self.pid, RAI_LETTER)
        again = store_rai_items(self.conn, items)
        self.assertEqual(again, self.item_ids)
        count = self.conn.execute(
            "SELECT COUNT(*) FROM rai_items").fetchone()[0]
        self.assertEqual(count, 10)

    def test_no_response_docs_items_stay_open(self):
        results = reconcile(self.conn, self.pid)
        self.assertEqual(results, [])
        self.assertTrue(all(s == "open" for s in self.statuses().values()))

    def test_fee_only_never_advances_items(self):
        add_doc(self.conn, "doc-fee", self.pid, "RAI Response",
                RECEIPT_COVER_LETTER)
        results = reconcile(self.conn, self.pid)
        self.assertTrue(results)
        self.assertTrue(all(r["verdict"] == "fee_only" for r in results))
        for status in self.statuses().values():
            self.assertEqual(status, "unresolved_gap")
            self.assertNotIn(status, ("responded", "resolved"))

    def test_mislabeled_fee_doc_still_fee_only(self):
        # Stored classification lies; body is a receipt.  Reconcile must
        # re-run the fee gate and refuse to advance any item.
        add_doc(self.conn, "doc-lie", self.pid, "RAI Response",
                RECEIPT_BODY, classification="substantive_response")
        results = reconcile(self.conn, self.pid)
        self.assertTrue(all(r["verdict"] == "fee_only" for r in results))
        self.assertNotIn("responded", self.statuses().values())
        self.assertNotIn("resolved", self.statuses().values())

    def test_substantive_partial_and_gap(self):
        add_doc(self.conn, "doc-resp", self.pid, "RAI Response",
                SUBSTANTIVE_RESPONSE)
        add_doc(self.conn, "doc-partial", self.pid, "Partial RAI Response",
                PARTIAL_RESPONSE)
        add_doc(self.conn, "doc-fee", self.pid, "Fee Receipt", RECEIPT_BODY)
        results = reconcile(self.conn, self.pid)
        statuses = self.statuses()
        # Stormwater items answered substantively -> responded (never
        # resolved by heuristic).
        self.assertEqual(statuses["1"], "responded", statuses)
        # Wetland item answered by a partial response -> partial.
        self.assertEqual(statuses["3"], "partially_responded", statuses)
        # Species item: no substantive response -> gap, reported.
        self.assertEqual(statuses["7"], "unresolved_gap", statuses)
        self.assertNotIn("resolved", statuses.values())
        verdicts = {r["verdict"] for r in results}
        self.assertIn("addresses", verdicts)
        self.assertIn("partially_addresses", verdicts)
        self.assertIn("fee_only", verdicts)
        # Every reconciliation row is in the DB with heuristic provenance.
        rows = self.conn.execute(
            "SELECT verdict, verified_by, confidence FROM reconciliations"
        ).fetchall()
        self.assertEqual(len(rows), len(results))
        for row in rows:
            self.assertIn("heuristic", row["verified_by"])
            self.assertLessEqual(row["confidence"], 0.90)

    def test_reconcile_idempotent(self):
        add_doc(self.conn, "doc-resp", self.pid, "RAI Response",
                SUBSTANTIVE_RESPONSE)
        first = reconcile(self.conn, self.pid)
        second = reconcile(self.conn, self.pid)
        count = self.conn.execute(
            "SELECT COUNT(*) FROM reconciliations").fetchone()[0]
        self.assertEqual(count, len(first))
        self.assertEqual(len(second), len(first))


if __name__ == "__main__":
    unittest.main()
