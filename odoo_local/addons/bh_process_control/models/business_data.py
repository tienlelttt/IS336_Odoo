from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = 'product.template'
    bh_material_kind = fields.Selection([('finished','Thành phẩm'),('ingredient','Nguyên liệu'),
        ('packaging','Bao bì'),('byproduct','Phụ phẩm')], string='Loại dữ liệu Bảo Hân')
    bh_unit_material_kg = fields.Float('Khối lượng nguyên liệu sử dụng / đơn vị kho (kg)', digits=(16,6))
    bh_net_weight_kg = fields.Float('Khối lượng tịnh / đơn vị tồn kho (kg)', digits=(16,6), compute='_compute_bh_net', store=True)
    bh_pieces_per_unit = fields.Integer('Số bánh / đơn vị tồn kho')
    bh_piece_weight_g = fields.Float('Khối lượng tịnh mỗi bánh (g)', digits=(16,3))
    bh_profile_note = fields.Text('Căn cứ quy cách và khối lượng')
    bh_qc_temperature_mode = fields.Selection([('baked','Sau nướng'),('cold','Thành phẩm lạnh'),('frozen','Thành phẩm cấp đông')], string='Nhóm kiểm nhiệt độ QC')

    @api.depends('bh_material_kind','bh_unit_material_kg','bh_pieces_per_unit','bh_piece_weight_g')
    def _compute_bh_net(self):
        for p in self:
            p.bh_net_weight_kg=p.bh_pieces_per_unit*p.bh_piece_weight_g/1000 if p.bh_material_kind=='finished' else p.bh_unit_material_kg

    @api.constrains('bh_unit_material_kg','bh_pieces_per_unit','bh_piece_weight_g')
    def _check_bh_physical_profile(self):
        for p in self:
            if min(p.bh_unit_material_kg,p.bh_pieces_per_unit,p.bh_piece_weight_g)<0:
                raise ValidationError('Quy cách và khối lượng không được âm.')


class Partner(models.Model):
    _inherit = 'res.partner'
    bh_is_simulated = fields.Boolean('Thông tin dự án giả lập')
    bh_data_provenance = fields.Text('Nguồn thông tin liên hệ')


class Bom(models.Model):
    _inherit = 'mrp.bom'
    bh_revision = fields.Char('Phiên bản định mức Bảo Hân', copy=False)
    bh_loss_min_pct = fields.Float('Hao hụt dự kiến tối thiểu (%)')
    bh_loss_max_pct = fields.Float('Hao hụt dự kiến tối đa (%)')
    bh_input_net_kg = fields.Float('Khối lượng thực phẩm đầu vào (kg)', compute='_compute_bh_balance', digits=(16,6))
    bh_output_net_kg = fields.Float('Khối lượng thành phẩm (kg)', compute='_compute_bh_balance', digits=(16,6))
    bh_byproduct_net_kg = fields.Float('Khối lượng phụ phẩm (kg)', compute='_compute_bh_balance', digits=(16,6))
    bh_loss_pct = fields.Float('Hao hụt suy ra từ định mức (%)', compute='_compute_bh_balance')
    bh_mass_balance_ok = fields.Boolean('Định mức phù hợp khối lượng', compute='_compute_bh_balance')

    @api.depends('product_qty','product_uom_id','product_tmpl_id.bh_net_weight_kg','product_tmpl_id.uom_id',
        'bom_line_ids.product_qty','bom_line_ids.product_uom_id',
        'bom_line_ids.product_id.bh_net_weight_kg','bom_line_ids.product_id.bh_material_kind','bom_line_ids.product_id.uom_id',
        'byproduct_ids.product_qty','byproduct_ids.product_uom_id','byproduct_ids.product_id.bh_net_weight_kg','byproduct_ids.product_id.uom_id',
        'bh_loss_min_pct','bh_loss_max_pct','bh_revision')
    def _compute_bh_balance(self):
        for bom in self:
            incoming=0;complete=True
            for line in bom.bom_line_ids:
                p=line.product_id
                if p.bh_material_kind=='packaging':continue
                if p.bh_net_weight_kg<=0:complete=False
                incoming+=line.product_uom_id._compute_quantity(line.product_qty,p.uom_id)*p.bh_net_weight_kg
            product=bom.product_tmpl_id
            outgoing=bom.product_uom_id._compute_quantity(bom.product_qty,product.uom_id)*product.bh_net_weight_kg
            byproduct=sum(l.product_uom_id._compute_quantity(l.product_qty,l.product_id.uom_id)*l.product_id.bh_net_weight_kg
                          for l in bom.byproduct_ids)
            loss=100*(incoming-outgoing-byproduct)/incoming if incoming else -1
            bom.bh_input_net_kg=incoming; bom.bh_output_net_kg=outgoing; bom.bh_byproduct_net_kg=byproduct
            bom.bh_loss_pct=loss
            bom.bh_mass_balance_ok=bool(bom.bh_revision and complete and outgoing>0 and incoming>=outgoing+byproduct-.00001
                and bom.bh_loss_min_pct-.001<=loss<=bom.bh_loss_max_pct+.001)
