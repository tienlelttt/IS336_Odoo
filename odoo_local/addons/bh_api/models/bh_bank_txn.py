import math
import re

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class BhBankTxn(models.Model):
    """Giao dịch nhận từ webhook ngân hàng (định dạng kiểu SePay). Lưu lại để không ghi nhận trùng."""
    _name = "bh.bank.txn"
    _description = "Giao dịch ngân hàng nhận qua webhook"
    _order = "id desc"

    txn_ref = fields.Char("Mã giao dịch", required=True, index=True)
    amount = fields.Monetary("Số tiền")
    currency_id = fields.Many2one("res.currency", default=lambda self: self.env.company.currency_id)
    content = fields.Char("Nội dung chuyển khoản")
    move_id = fields.Many2one("account.move", "Hóa đơn khớp")
    payment_id = fields.Many2one("account.payment", "Thanh toán đã tạo")
    canonical_ref = fields.Char(index=True, copy=False)
    allocated_amount = fields.Monetary("Đã phân bổ hóa đơn", readonly=True)
    unallocated_amount = fields.Monetary("Chưa phân bổ / tiền khách trả thừa", readonly=True)
    _canonical_unique = models.Constraint("UNIQUE(canonical_ref)", "Giao dịch đã được xử lý, không được thu tiền hai lần.")

    def write(self, vals):
        if not self.env.su and (set(vals) - {"move_id"} or any(t.payment_id or t.state == "duplicate" for t in self)):
            raise AccessError("Chỉ được chọn hóa đơn cho giao dịch chưa phân bổ; không sửa số tiền hoặc trạng thái nhận từ ngân hàng.")
        return super().write(vals)
    state = fields.Selection([("matched", "Đã ghi nhận"), ("unmatched", "Không khớp hóa đơn"), ("duplicate", "Trùng")],
                             required=True)

    @api.model
    def _process(self, payload):
        """Trả về bản ghi giao dịch. Chỉ xử lý tiền vào; tìm số hóa đơn trong nội dung chuyển khoản."""
        ref = str(payload.get("id") or payload.get("referenceCode") or "")
        try:
            amount = float(payload.get("transferAmount") or 0)
        except (ValueError, TypeError):
            raise UserError("Số tiền webhook không hợp lệ.")
        if not ref or not math.isfinite(amount) or amount <= 0:
            raise UserError("Webhook phải có mã giao dịch và số tiền dương.")
        content = payload.get("content") or ""
        if self.search([("txn_ref", "=", ref)], limit=1):
            return self.create({"txn_ref": ref, "amount": amount, "content": content, "state": "duplicate"})
        invoice = self._find_invoice(content)
        txn = self.create({"txn_ref": ref, "amount": amount, "content": content,
                           "canonical_ref": ref, "unallocated_amount": amount,
                           "move_id": invoice.id, "state": "unmatched"})
        if invoice and amount > 0:
            txn._register_payment()
        return txn

    def _register_payment(self):
        for txn in self:
            if txn.payment_id or txn.state == "duplicate":
                raise UserError("Giao dịch đã ghi thanh toán hoặc là bản trùng.")
            invoice = txn.move_id
            if not invoice or invoice.move_type != "out_invoice" or invoice.state != "posted" or invoice.amount_residual <= 0:
                raise UserError("Chọn hóa đơn bán đã ghi sổ và còn nợ để phân bổ.")
            if invoice.currency_id != txn.currency_id:
                raise UserError("Khác tiền tệ: kế toán phải đối chiếu tỷ giá trước khi phân bổ.")
            allocated = min(txn.amount, invoice.amount_residual)
            bank = self.env["account.journal"].search(
                [("type", "=", "bank"), ("company_id", "=", invoice.company_id.id)], limit=1)
            if not bank:
                raise UserError("Chưa cấu hình nhật ký ngân hàng.")
            wizard = self.env["account.payment.register"].with_context(
                active_model="account.move", active_ids=invoice.ids).create({
                    "amount": txn.amount,
                    "journal_id": bank.id,
                    "payment_difference_handling": "open",
                    "communication": f"CK {txn.txn_ref} - {invoice.name}",
                })
            payments = wizard._create_payments()
            super(BhBankTxn, txn).write({"payment_id": payments[:1].id, "state": "matched", "allocated_amount": allocated,
                                          "unallocated_amount": txn.amount - allocated})
        return True

    def action_allocate(self):
        if not self.env.user.has_group("account.group_account_user"):
            raise AccessError("Chỉ kế toán được phân bổ giao dịch ngân hàng.")
        return self.sudo()._register_payment()

    @api.model
    def _find_invoice(self, content):
        # Ngân hàng thường bỏ dấu '/', nên so khớp cả dạng INV/2026/00012 lẫn INV202600012.
        squashed = re.sub(r"[^A-Z0-9]", "", content.upper())
        invoices = self.env["account.move"].search([
            ("move_type", "=", "out_invoice"), ("state", "=", "posted"),
            ("payment_state", "in", ("not_paid", "partial"))])
        matches = invoices.filtered(lambda inv: re.sub(r"[^A-Z0-9]", "", inv.name.upper()) in squashed)
        # Multiple invoices in one transfer need an accountant's allocation decision.
        return matches if len(matches) == 1 else self.env["account.move"]
