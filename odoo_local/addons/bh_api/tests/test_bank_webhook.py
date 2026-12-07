from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.tests import tagged
from odoo.exceptions import UserError


@tagged("post_install", "-at_install")
class TestBankWebhook(AccountTestInvoicingCommon):

    def _invoice(self, amount):
        inv = self.init_invoice("out_invoice", amounts=[amount], post=True)
        return inv

    def test_match_and_pay(self):
        inv = self._invoice(1000.0)
        payload = {"id": 9001, "transferAmount": inv.amount_total, "transferType": "in",
                   "content": f"THANH TOAN {inv.name.replace('/', '')} QUAN CA PHE"}
        txn = self.env["bh.bank.txn"]._process(payload)
        self.assertEqual(txn.state, "matched")
        self.assertEqual(txn.move_id, inv)
        self.assertIn(inv.payment_state, ("paid", "in_payment"))

    def test_duplicate_ignored(self):
        inv = self._invoice(500.0)
        payload = {"id": 9002, "transferAmount": 100.0, "content": inv.name}
        self.env["bh.bank.txn"]._process(payload)
        second = self.env["bh.bank.txn"]._process(payload)
        self.assertEqual(second.state, "duplicate")
        self.assertEqual(len(inv._get_reconciled_payments()), 1)

    def test_unmatched(self):
        txn = self.env["bh.bank.txn"]._process({"id": 9003, "transferAmount": 50.0, "content": "CHUYEN TIEN"})
        self.assertEqual(txn.state, "unmatched")
        self.assertFalse(txn.payment_id)

    def test_overpayment_preserves_full_money(self):
        invoice = self._invoice(1000.0)
        total = invoice.amount_total
        txn = self.env["bh.bank.txn"]._process({"id": 9004, "transferAmount": total + 50,
                                                "content": invoice.name})
        self.assertAlmostEqual(txn.payment_id.amount, total + 50)
        self.assertAlmostEqual(txn.allocated_amount, total)
        self.assertAlmostEqual(txn.unallocated_amount, 50)

    def test_invalid_money_is_rejected(self):
        for payload in ({"transferAmount": 10}, {"id": 9005, "transferAmount": -1},
                        {"id": 9006, "transferAmount": "nan"}):
            with self.assertRaises(UserError):
                self.env["bh.bank.txn"]._process(payload)

    def test_multiple_invoice_references_need_manual_allocation(self):
        first, second = self._invoice(100), self._invoice(200)
        txn = self.env["bh.bank.txn"]._process({"id": 9007, "transferAmount": 300,
            "content": first.name + " " + second.name})
        self.assertEqual(txn.state, "unmatched")
        self.assertEqual(txn.unallocated_amount, 300)
        self.assertFalse(txn.payment_id)
