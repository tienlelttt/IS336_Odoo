from odoo import models
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_compare


class AccountMove(models.Model):
    _inherit = "account.move"

    def action_post(self):
        for bill in self.filtered(lambda m: m.move_type == "in_invoice" and m.state == "draft"):
            grouped = {}
            for line in bill.invoice_line_ids.filtered(lambda l: l.product_id and not l.display_type in ("line_section", "line_note")):
                product = line.product_id
                po_line = line.purchase_line_id
                if not po_line:
                    if product.is_storable and product.purchase_method == "receive":
                        raise UserError("Hóa đơn mua hàng kiểm soát theo số nhận phải liên kết dòng đơn mua.")
                    continue
                if po_line.order_id.state not in ("purchase", "done"):
                    raise UserError("Đơn mua chưa được phê duyệt / xác nhận.")
                if bill.partner_id.commercial_partner_id != po_line.order_id.partner_id.commercial_partner_id:
                    raise UserError("Nhà cung cấp hóa đơn khác nhà cung cấp đơn mua.")
                if not product.is_storable or product.purchase_method != "receive":
                    continue
                expected = po_line.product_uom_id._compute_price(po_line.price_unit * (1 - po_line.discount / 100),
                                                                 line.product_uom_id)
                expected = po_line.currency_id._convert(expected, bill.currency_id, bill.company_id,
                                                         bill.invoice_date or bill.date)
                actual = line.price_unit * (1 - line.discount / 100)
                if float_compare(actual, expected, precision_rounding=bill.currency_id.rounding):
                    raise UserError("Đơn giá hóa đơn lệch đơn mua: phải làm rõ với NCC trước khi ghi sổ.")
                grouped[po_line] = grouped.get(po_line, 0) + line.product_uom_id._compute_quantity(
                    line.quantity, po_line.product_uom_id)
            for po_line, qty in grouped.items():
                invoiced = 0
                for old in po_line.invoice_lines.filtered(lambda l: l.move_id.state == "posted" and l.move_id != bill):
                    sign = -1 if old.move_id.move_type == "in_refund" else 1
                    invoiced += sign * old.product_uom_id._compute_quantity(old.quantity, po_line.product_uom_id)
                if qty < 0 or float_compare(qty, po_line.qty_received - invoiced,
                                            precision_rounding=po_line.product_uom_id.rounding) > 0:
                    raise UserError("Số lượng hóa đơn vượt lượng thực nhận chưa lập hóa đơn.")
        return super().action_post()
