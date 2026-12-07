from odoo import fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools.float_utils import float_compare


class StockLocation(models.Model):
    _inherit = "stock.location"
    bh_is_quarantine = fields.Boolean("Khu cách ly Bảo Hân")


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        Inspection = self.env["qc.inspection"].sudo()
        for picking in self:
            if picking.state in ("done", "cancel"):
                continue
            for move in picking.move_ids:
                customer_return = move.location_id.usage == "customer"
                quarantine_release = move.location_id.bh_is_quarantine and not move.location_dest_id.bh_is_quarantine
                if customer_return and move.product_id.bh_qc_required and not move.location_dest_id.bh_is_quarantine:
                    raise UserError("Hàng khách trả phải vào Khu cách ly trước khi kiểm lại; không nhập thẳng tồn bán được.")
                if quarantine_release and move.location_dest_id.usage != "internal":
                    raise UserError("Hàng cách ly phải được kiểm lại và giải phóng vào kho trước khi giao hoặc sản xuất.")
                needs_qc = (picking.picking_type_code == "incoming" and move.location_id.usage == "supplier") or quarantine_release
                if needs_qc and move.product_id.bh_qc_required:
                    for line in move.move_line_ids.filtered(lambda l: l.quantity > 0):
                        inspections = Inspection.search([("bh_picking_id", "=", picking.id),
                                                         ("product_id", "=", move.product_id.id),
                                                         ("bh_lot_id", "=", line.lot_id.id)])
                        # Count the whole lot on this receipt, not each move line separately.
                        requested = sum(l.product_uom_id._compute_quantity(l.quantity, move.product_id.uom_id)
                                        for l in picking.move_line_ids if l.product_id == move.product_id
                                        and l.lot_id == line.lot_id)
                        accepted = max((i.bh_accepted_qty for i in inspections if i.bh_release_valid), default=0)
                        if (move.product_id.tracking != "none" and not line.lot_id) or not inspections or float_compare(
                                requested, accepted, precision_rounding=move.product_id.uom_id.rounding) > 0:
                            raise UserError("Chưa có QC xác nhận đủ lượng đạt cho lô nhận: " + move.product_id.display_name)
                for line in move.move_line_ids.filtered(lambda l: l.quantity > 0 and l.lot_id):
                    if line.location_dest_id.usage not in ("customer", "production") and not quarantine_release:
                        continue
                    lot = line.lot_id
                    now = fields.Datetime.now()
                    if (lot.expiration_date and lot.expiration_date <= now) or (
                            lot.removal_date and lot.removal_date <= now) or lot.bh_stage in ("recall", "expired"):
                        raise UserError("Không được xuất giao / đưa vào sản xuất lô hết hạn, đến ngày rút kệ hoặc cần thu hồi: " + lot.name)
        return super().button_validate()


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    def button_mark_done(self):
        for production in self.filtered(lambda m: m.state not in ("done", "cancel")):
            if production.product_id.bh_material_kind=='finished' and not production.bom_id.active:
                raise UserError("Phiên bản định mức đã được lưu trữ. Cần rà soát kế hoạch và chọn phiên bản hiện hành trước khi sản xuất tiếp.")
            if production.bom_id.bh_revision and not production.bom_id.bh_mass_balance_ok:
                raise UserError("Định mức không phù hợp khối lượng / hao hụt; phải điều chỉnh trước khi hoàn tất sản xuất.")
            ratio = production.qty_producing / production.product_qty if production.product_qty else 0
            for move in production.move_raw_ids.filtered(lambda m: m.state != "cancel" and m.product_id.is_storable):
                required = move.product_uom_qty * ratio
                if float_compare(move.quantity, required, precision_rounding=move.product_uom.rounding) < 0:
                    raise UserError("Chưa đủ lượng nguyên liệu cho sản lượng thực tế; phải bổ sung hoặc điều chỉnh mẻ/định mức được duyệt: "
                                    + move.product_id.display_name)
            if production.product_id.bh_qc_required:
                for line in production.move_raw_ids.move_line_ids.filtered(lambda l: l.quantity > 0 and l.lot_id):
                    lot = line.lot_id
                    now = fields.Datetime.now()
                    if (lot.expiration_date and lot.expiration_date <= now) or (
                            lot.removal_date and lot.removal_date <= now) or lot.bh_stage in ("recall", "expired"):
                        raise UserError("Nguyên liệu không còn đủ điều kiện sử dụng: " + lot.name)
                lots = production.lot_producing_ids
                inspections = self.env["qc.inspection"].sudo().search([
                    ("bh_production_id", "=", production.id), ("product_id", "=", production.product_id.id),
                    ("bh_lot_id", "in", lots.ids)])
                accepted = sum(i.bh_accepted_qty for i in inspections if i.bh_release_valid)
                qty = production.product_uom_id._compute_quantity(production.qty_producing,
                                                                  production.product_id.uom_id)
                if len(lots) != 1 or qty <= 0 or float_compare(qty, accepted,
                        precision_rounding=production.product_id.uom_id.rounding) > 0:
                    raise UserError("Chưa có QC xác nhận đủ lượng thành phẩm đạt; phải cách ly / xử lý lô lỗi trước.")
        return super().button_mark_done()


class ExpiryLog(models.Model):
    _inherit = "bh.expiry.log"

    def action_scrap(self):
        if not self.env.user.has_group("bh_process_control.group_bh_approver"):
            raise AccessError("Cần người được giao quyền duyệt hủy hàng xác nhận.")
        return super().action_scrap()
