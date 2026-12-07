import hashlib
import json

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    bh_credit_approved_by = fields.Many2one("res.users", readonly=True, copy=False, string="Người duyệt công nợ")
    bh_credit_approved_at = fields.Datetime(readonly=True, copy=False, string="Thời điểm duyệt")
    bh_credit_approval_hash = fields.Char(readonly=True, copy=False)
    bh_credit_approval_reason = fields.Text(string="Lý do duyệt công nợ", copy=False)
    bh_credit_approval_valid = fields.Boolean(compute="_compute_bh_approval", string="Duyệt còn hiệu lực")

    def _bh_order_hash(self):
        self.ensure_one()
        values = [self.partner_id.id, self.pricelist_id.id, self.payment_term_id.id,
                  str(self.commitment_date), self.currency_id.id,
                  [(l.product_id.id, l.product_uom_qty, l.price_unit, l.discount, sorted(l.tax_ids.ids))
                   for l in self.order_line if not l.display_type]]
        return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()

    @api.depends("bh_credit_approval_hash", "partner_id", "pricelist_id", "payment_term_id", "commitment_date",
                 "currency_id", "order_line.product_id", "order_line.product_uom_qty", "order_line.price_unit",
                 "order_line.discount", "order_line.tax_ids")
    def _compute_bh_approval(self):
        for order in self:
            order.bh_credit_approval_valid = bool(order.bh_credit_approval_hash
                                                  and order.bh_credit_approval_hash == order._bh_order_hash())

    @api.model_create_multi
    def create(self, vals_list):
        if any({"bh_credit_approved_by", "bh_credit_approved_at", "bh_credit_approval_hash"} & v.keys()
               for v in vals_list):
            raise AccessError("Phải duyệt công nợ bằng nút Duyệt công nợ.")
        return super().create(vals_list)

    def write(self, vals):
        if {"bh_credit_approved_by", "bh_credit_approved_at", "bh_credit_approval_hash"} & vals.keys():
            raise AccessError("Không được sửa trực tiếp bằng chứng duyệt công nợ.")
        if {"partner_id", "pricelist_id", "payment_term_id", "commitment_date", "currency_id"} & vals.keys():
            if any(o.state == "sale" for o in self):
                raise UserError("Đơn đã xác nhận: phải lập điều chỉnh hoặc đưa lại báo giá và duyệt trước khi đổi cam kết.")
        return super().write(vals)

    def bh_credit_risk_reasons(self):
        self.ensure_one()
        partner = self.partner_id.commercial_partner_id.sudo().with_company(self.company_id)
        reasons = []
        overdue = self.env["account.move"].sudo().search_count([
            ("company_id", "=", self.company_id.id), ("partner_id", "child_of", partner.id),
            ("move_type", "=", "out_invoice"), ("state", "=", "posted"),
            ("amount_residual", ">", 0), ("invoice_date_due", "<", fields.Date.context_today(self))])
        if overdue:
            reasons.append(f"có {overdue} hóa đơn quá hạn")
        # Include confirmed commitments which have not yet become receivables.
        committed = self.sudo().search([("company_id", "=", self.company_id.id),
                                 ("partner_id", "child_of", partner.id), ("state", "=", "sale")])
        exposure = partner.credit
        for order in committed | (self.sudo() if self.state in ("draft", "sent") else self.browse()):
            amount = max(order.amount_total - order.amount_invoiced, 0)
            exposure += order.currency_id._convert(amount, self.company_id.currency_id, self.company_id,
                                                    fields.Date.context_today(self))
        if partner.use_partner_credit_limit and exposure > partner.credit_limit:
            reasons.append("vượt hạn mức gồm công nợ và đơn đã cam kết")
        return reasons

    def action_bh_approve_credit(self):
        if not self.env.user.has_group("bh_process_control.group_bh_approver"):
            raise AccessError("Chỉ người được giao quyền duyệt công nợ mới được phê duyệt.")
        for order in self:
            if order.state not in ("draft", "sent") or not order.bh_credit_approval_reason:
                raise UserError("Chỉ duyệt báo giá và phải ghi lý do phê duyệt.")
            super(SaleOrder, order).write({"bh_credit_approved_by": self.env.user.id,
                                           "bh_credit_approved_at": fields.Datetime.now(),
                                           "bh_credit_approval_hash": order._bh_order_hash()})
            order.message_post(body="Duyệt công nợ: " + order.bh_credit_approval_reason)
        return True

    def action_confirm(self):
        for order in self:
            reasons = order.bh_credit_risk_reasons()
            if reasons and not order.bh_credit_approval_valid:
                raise UserError("Không thể xác nhận đơn: " + ", ".join(reasons)
                                + ". Cần người có thẩm quyền duyệt đúng nội dung đơn hiện tại.")
        return super().action_confirm()


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            order = self.env["sale.order"].browse(vals.get("order_id"))
            if order.state == "sale" and not vals.get("display_type"):
                raise UserError("Không thêm hàng trực tiếp vào đơn đã xác nhận; cần điều chỉnh và duyệt lại cam kết.")
        return super().create(vals_list)

    def write(self, vals):
        if {"product_id", "product_uom_qty", "price_unit", "discount", "tax_ids", "order_id"} & vals.keys():
            if any(line.order_id.state == "sale" and not line.display_type for line in self):
                raise UserError("Không sửa hàng/giá trực tiếp trên đơn đã xác nhận; cần điều chỉnh và duyệt lại.")
        return super().write(vals)

    def unlink(self):
        if any(line.order_id.state == "sale" and not line.display_type for line in self):
            raise UserError("Không xóa hàng trực tiếp trên đơn đã xác nhận; cần điều chỉnh và duyệt lại.")
        return super().unlink()
