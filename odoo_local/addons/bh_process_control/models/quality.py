import hashlib
import json

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools.float_utils import float_compare


class ProductTemplate(models.Model):
    _inherit = "product.template"
    bh_qc_required = fields.Boolean("Bắt buộc QC trước nhập / hoàn tất sản xuất")

    def write(self, vals):
        if "bh_qc_required" in vals and not (self.env.su or self.env.user.has_group("bh_process_control.group_bh_approver")):
            raise AccessError("Chỉ người có thẩm quyền được thay đổi chính sách bắt buộc QC.")
        return super().write(vals)


class QcInspection(models.Model):
    _inherit = "qc.inspection"

    bh_picking_id = fields.Many2one("stock.picking", string="Phiếu nhập", index=True)
    bh_production_id = fields.Many2one("mrp.production", string="Lệnh sản xuất", index=True)
    bh_lot_id = fields.Many2one("stock.lot", string="Lô được kiểm")
    bh_accepted_qty = fields.Float("Số lượng đạt được nhận")
    bh_rejected_qty = fields.Float("Số lượng từ chối")
    bh_defect_scope = fields.Selection([("unit", "Lỗi riêng từng đơn vị"), ("batch", "Lỗi ảnh hưởng cả lô")],
                                       default="batch", required=True, string="Phạm vi lỗi")
    bh_disposition_note = fields.Text("Căn cứ xử lý")
    bh_released_by = fields.Many2one("res.users", readonly=True, copy=False, string="QC xác nhận")
    bh_released_at = fields.Datetime(readonly=True, copy=False)
    bh_release_hash = fields.Char(readonly=True, copy=False)
    bh_release_valid = fields.Boolean(compute="_compute_bh_release", string="Kết quả còn hiệu lực")
    _receipt_lot_unique = models.Constraint("UNIQUE(bh_picking_id, product_id, bh_lot_id)", "Mỗi lô chỉ có một kết quả QC trên phiếu nhập.")
    _production_lot_unique = models.Constraint("UNIQUE(bh_production_id, bh_lot_id)", "Mỗi lô chỉ có một kết quả QC trên lệnh sản xuất.")

    def _bh_result_hash(self):
        self.ensure_one()
        values = [self.state, self.qty, self.product_id.id, self.bh_picking_id.id, self.bh_production_id.id,
                  self.bh_lot_id.id, self.bh_accepted_qty, self.bh_rejected_qty, self.bh_defect_scope,
                  self.bh_disposition_note,
                  [(l.id, l.quantitative_value, l.qualitative_value.id) for l in self.inspection_lines]]
        return hashlib.sha256(json.dumps(values).encode()).hexdigest()

    @api.depends("state", "qty", "product_id", "bh_picking_id", "bh_production_id", "bh_lot_id",
                 "bh_accepted_qty", "bh_rejected_qty", "bh_defect_scope", "bh_disposition_note", "bh_release_hash",
                 "inspection_lines.quantitative_value", "inspection_lines.qualitative_value")
    def _compute_bh_release(self):
        for inspection in self:
            inspection.bh_release_valid = bool(inspection.bh_release_hash
                                               and inspection.bh_release_hash == inspection._bh_result_hash())

    @api.model_create_multi
    def create(self, vals_list):
        if any({"bh_released_by", "bh_released_at", "bh_release_hash"} & v.keys() for v in vals_list):
            raise AccessError("Phải xác nhận kết quả QC bằng nút Xác nhận lượng đạt.")
        return super().create(vals_list)

    def write(self, vals):
        if {"bh_released_by", "bh_released_at", "bh_release_hash"} & vals.keys():
            raise AccessError("Không được sửa trực tiếp bằng chứng xác nhận QC.")
        return super().write(vals)

    def action_bh_release(self):
        if not self.env.user.has_group("quality_control_oca.group_quality_control_user"):
            raise AccessError("Chỉ QC được xác nhận lượng đạt.")
        for inspection in self:
            rounding = inspection.product_id.uom_id.rounding
            if inspection.state not in ("success", "failed") or (
                    inspection.product_id.tracking != "none" and not inspection.bh_lot_id):
                raise UserError("Phải hoàn tất kiểm tra và chọn lô trước khi xác nhận lượng đạt.")
            if bool(inspection.bh_picking_id) == bool(inspection.bh_production_id):
                raise UserError("Chọn đúng một phiếu nhập hoặc một lệnh sản xuất.")
            if inspection.bh_lot_id and inspection.bh_lot_id.product_id != inspection.product_id:
                raise UserError("Lô không thuộc sản phẩm được kiểm.")
            if inspection.bh_picking_id and (inspection.bh_picking_id.picking_type_code not in ("incoming", "internal")
                    or inspection.product_id not in inspection.bh_picking_id.move_ids.product_id):
                raise UserError("Sản phẩm phải thuộc phiếu nhập được kiểm.")
            if inspection.bh_production_id and inspection.bh_production_id.product_id != inspection.product_id:
                raise UserError("Sản phẩm không thuộc lệnh sản xuất được kiểm.")
            if min(inspection.bh_accepted_qty, inspection.bh_rejected_qty) < 0 or float_compare(
                    inspection.bh_accepted_qty + inspection.bh_rejected_qty, inspection.qty,
                    precision_rounding=rounding):
                raise UserError("Lượng đạt và từ chối phải không âm, tổng bằng lượng đã kiểm.")
            if inspection.state == "failed" and inspection.bh_accepted_qty:
                if inspection.bh_defect_scope != "unit" or not inspection.bh_disposition_note:
                    raise UserError("Lỗi cả lô không được nhận một phần; lỗi từng đơn vị phải ghi căn cứ tách phần đạt.")
            super(QcInspection, inspection).write({"bh_released_by": self.env.user.id,
                                                    "bh_released_at": fields.Datetime.now(),
                                                    "bh_release_hash": inspection._bh_result_hash()})
        return True

    def init(self):
        self.env.cr.execute('''CREATE UNIQUE INDEX IF NOT EXISTS bh_qc_receipt_without_lot_unique
            ON qc_inspection (bh_picking_id, product_id)
            WHERE bh_picking_id IS NOT NULL AND bh_lot_id IS NULL''')
