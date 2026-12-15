"""Coordinator integration regressions (found seeding the Surge demo)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from permit_intel import db as dbmod
from permit_intel.classify import classify_document
from permit_intel.rai import extract_rai_items, store_rai_items, reconcile

class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.conn = dbmod.connect(":memory:")
        dbmod.init_db(self.conn)
        dbmod.upsert_permit(self.conn, id="SJRWMD-1-1", agency="SJRWMD",
            permit_no="1", sequence="1", status="pending", is_demo=1)
        self.rai_id = dbmod.add_document(self.conn, permit_id="SJRWMD-1-1",
            title="Request for Additional Information",
            text=("1. Please provide revised stormwater calculations "
                  "demonstrating post-development discharge rates.\n"
                  "2. Please provide a wetland delineation and UMAM "
                  "assessment for impacts."),
            classification="rai_letter", is_demo=1)
        items = extract_rai_items(self.rai_id, "SJRWMD-1-1",
            self.conn.execute("SELECT text FROM documents WHERE id=?",
                              (self.rai_id,)).fetchone()[0])
        store_rai_items(self.conn, items)  # INTEGER PK schema (contract)
        self.conn.commit()

    def test_short_fee_body_never_substantive(self):
        cls, _, _ = classify_document(
            "Response to Request for Additional Information",
            "Payment receipt for application fee. Check received.")
        self.assertEqual(cls, "fee_receipt")

    def test_petition_other_does_not_close_items(self):
        dbmod.add_document(self.conn, permit_id="SJRWMD-1-1",
            title="Petition for Administrative Hearing",
            text=("Petitioner challenges the stormwater calculations, "
                  "discharge rates, wetland delineation and UMAM "
                  "assessment. " * 30),
            classification="other", is_demo=1)
        dbmod.add_document(self.conn, permit_id="SJRWMD-1-1",
            title="Fee Receipt", text="Amount received $1,500. Paid in full.",
            classification="fee_receipt", is_demo=1)
        self.conn.commit()
        reconcile(self.conn, "SJRWMD-1-1")
        statuses = [r[0] for r in self.conn.execute(
            "SELECT status FROM rai_items")]
        self.assertNotIn("responded", statuses)
        verdicts = [r[0] for r in self.conn.execute(
            "SELECT verdict FROM reconciliations")]
        self.assertNotIn("addresses", verdicts)
        self.assertIn("fee_only", verdicts)

if __name__ == "__main__":
    unittest.main()
