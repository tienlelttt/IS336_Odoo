from datetime import timedelta

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tests.common import new_test_user
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestProcessControl(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.group_ids |= cls.env.ref("bh_process_control.group_bh_approver") | cls.env.ref(
            "quality_control_oca.group_quality_control_manager") | cls.env.ref("sales_team.group_sale_manager")
        cls.salesperson = new_test_user(cls.env, login="bh_flow_sales",
                                        groups="sales_team.group_sale_salesman")
        cls.product = cls.env["product.product"].create({
            "name": "Nguyên liệu kiểm thử", "is_storable": True, "tracking": "lot",
            "purchase_ok": True, "purchase_method": "receive", "bh_qc_required": True,
            "use_expiration_date": True, "expiration_time": 10})

    def _order(self):
        partner = self.env["res.partner"].create({"name": "Khách giới hạn nợ", "use_partner_credit_limit": True,
                                                  "credit_limit": 1})
        return self.env["sale.order"].create({"partner_id": partner.id,
            "order_line": [Command.create({"product_id": self.product.id, "product_uom_qty": 2, "price_unit": 100})]})

    def _receipt(self, qty=6):
        po = self.env["purchase.order"].create({"partner_id": self.partner_a.id,
            "order_line": [Command.create({"product_id": self.product.id, "product_qty": 10, "price_unit": 100})]})
        po.button_confirm()
        picking = po.picking_ids
        lot = self.env["stock.lot"].create({"name": po.name + "-LOT", "product_id": self.product.id,
            "expiration_date": fields.Datetime.now() + timedelta(days=10),
            "removal_date": fields.Datetime.now() + timedelta(days=9)})
        picking.move_line_ids.unlink()
        self.env["stock.move.line"].create({"picking_id": picking.id, "move_id": picking.move_ids.id,
            "product_id": self.product.id, "product_uom_id": self.product.uom_id.id,
            "location_id": picking.location_id.id, "location_dest_id": picking.location_dest_id.id,
            "lot_id": lot.id, "quantity": qty})
        picking.move_ids.picked = True
        return po, picking, lot

    def _inspection(self, picking, lot, accepted=6, rejected=4, state="failed"):
        return self.env["qc.inspection"].create({
            "object_id": f"product.product,{self.product.id}", "qty": accepted + rejected, "state": state,
            "bh_picking_id": picking.id, "bh_lot_id": lot.id, "bh_accepted_qty": accepted,
            "bh_rejected_qty": rejected, "bh_defect_scope": "unit", "bh_disposition_note": "Tách các đơn vị rách bao bì"})

    def _finish_receipt(self, picking):
        result = picking.button_validate()
        if isinstance(result, dict) and result.get("res_model") == "stock.backorder.confirmation":
            self.env[result["res_model"]].with_context(result["context"]).create({}).process_cancel_backorder()
        self.assertEqual(picking.state, "done")

    def test_tag_cannot_bypass_credit(self):
        order = self._order()
        tag = self.env["crm.tag"].search([("name", "=", "Đã duyệt công nợ")], limit=1)
        if not tag:
            tag = self.env["crm.tag"].create({"name": "Đã duyệt công nợ"})
        order.tag_ids = tag
        with self.assertRaises(UserError):
            order.action_confirm()

    def _untracked_receipt(self, accepted):
        p=self.env['product.product'].create({'name':'Nguyên liệu bulk QC theo phiếu','is_storable':True,
            'tracking':'none','use_expiration_date':False,'purchase_ok':True,'purchase_method':'receive','bh_qc_required':True})
        po=self.env['purchase.order'].create({'partner_id':self.partner_a.id,
            'order_line':[Command.create({'product_id':p.id,'product_qty':10,'price_unit':100})]})
        po.button_confirm();picking=po.picking_ids;picking.move_line_ids.unlink()
        for qty in (3,3):
            self.env['stock.move.line'].create({'picking_id':picking.id,'move_id':picking.move_ids.id,
                'product_id':p.id,'product_uom_id':p.uom_id.id,'quantity':qty,
                'location_id':picking.location_id.id,'location_dest_id':picking.location_dest_id.id})
        picking.move_ids.picked=True
        inspection=self.env['qc.inspection'].create({'object_id':f'product.product,{p.id}',
            'qty':10,'state':'success','bh_picking_id':picking.id,'bh_accepted_qty':accepted,
            'bh_rejected_qty':10-accepted,'bh_disposition_note':'Kiểm từng phiếu cho nguyên liệu không theo lô'})
        return po,picking,inspection

    def test_untracked_receipt_qc_can_release_without_lot(self):
        po,picking,qc=self._untracked_receipt(6)
        with self.assertRaises(UserError):picking.button_validate()
        qc.action_bh_release();self._finish_receipt(picking)
        self.assertEqual(po.order_line.qty_received,6)

    def test_untracked_qc_caps_total_across_move_lines(self):
        po,picking,qc=self._untracked_receipt(5)
        qc.action_bh_release()
        with self.assertRaises(UserError):picking.button_validate()

    def test_mass_balance_blocks_invalid_recipe(self):
        raw=self.env['product.product'].create({'name':'Nguyên liệu cân bằng','bh_material_kind':'ingredient','bh_unit_material_kg':1})
        fg=self.env['product.product'].create({'name':'Thành phẩm cân bằng','is_storable':True})
        fg.product_tmpl_id.write({'bh_material_kind':'finished','bh_pieces_per_unit':1,'bh_piece_weight_g':1000})
        bom=self.env['mrp.bom'].create({'product_tmpl_id':fg.product_tmpl_id.id,'product_qty':1,
            'bh_revision':'TEST','bh_loss_min_pct':0,'bh_loss_max_pct':30,
            'bom_line_ids':[Command.create({'product_id':raw.id,'product_qty':.5})]})
        self.assertFalse(bom.bh_mass_balance_ok)
        mo=self.env['mrp.production'].create({'product_id':fg.id,'product_qty':1,'bom_id':bom.id})
        with self.assertRaisesRegex(UserError,'Định mức'):mo.button_mark_done()
        bom.bom_line_ids.product_qty=1.2
        self.assertTrue(bom.bh_mass_balance_ok)

    def test_only_approver_and_no_direct_forgery(self):
        order = self._order()
        order.user_id = self.salesperson
        order.bh_credit_approval_reason = "Có cam kết trả nợ"
        with self.assertRaises(AccessError):
            order.with_user(self.salesperson).action_bh_approve_credit()
        with self.assertRaises(AccessError):
            order.write({"bh_credit_approval_hash": order._bh_order_hash()})

    def test_credit_approval_invalidated_by_line_change(self):
        order = self._order()
        order.bh_credit_approval_reason = "Chấp thuận số lượng hiện tại"
        order.action_bh_approve_credit()
        self.assertTrue(order.bh_credit_approval_valid)
        order.order_line.product_uom_qty += 1
        self.assertFalse(order.bh_credit_approval_valid)
        with self.assertRaises(UserError):
            order.action_confirm()

    def test_approved_order_can_confirm(self):
        order = self._order()
        order.bh_credit_approval_reason = "Đã kiểm khả năng trả nợ"
        order.action_bh_approve_credit()
        order.action_confirm()
        self.assertEqual(order.state, "sale")
        with self.assertRaises(UserError):
            order.order_line.product_uom_qty += 1
        with self.assertRaises(UserError):
            order.write({"commitment_date": fields.Datetime.now()})

    def test_receipt_requires_qc_and_partial_acceptance(self):
        po, picking, lot = self._receipt()
        with self.assertRaises(UserError):
            picking.button_validate()
        inspection = self._inspection(picking, lot)
        inspection.action_bh_release()
        self._finish_receipt(picking)
        self.assertEqual(po.order_line.qty_received, 6)

    def test_batch_failure_cannot_release_partial(self):
        _, picking, lot = self._receipt()
        inspection = self._inspection(picking, lot)
        inspection.bh_defect_scope = "batch"
        with self.assertRaises(UserError):
            inspection.action_bh_release()

    def test_qc_edit_requires_new_release(self):
        _, picking, lot = self._receipt()
        inspection = self._inspection(picking, lot)
        inspection.action_bh_release()
        inspection.write({"bh_accepted_qty": 5, "bh_rejected_qty": 5})
        self.assertFalse(inspection.bh_release_valid)
        with self.assertRaises(UserError):
            picking.button_validate()

    def _bill(self, po, qty, price=100):
        return self.env["account.move"].create({"move_type": "in_invoice", "partner_id": po.partner_id.id,
            "invoice_date": fields.Date.today(), "invoice_line_ids": [Command.create({
                "product_id": self.product.id, "quantity": qty, "price_unit": price,
                "purchase_line_id": po.order_line.id, "tax_ids": [Command.clear()],
                "account_id": self.company_data["default_account_expense"].id})]})

    def test_three_way_match_rejects_quantity_and_price(self):
        po, picking, lot = self._receipt()
        self._inspection(picking, lot).action_bh_release()
        self._finish_receipt(picking)
        with self.assertRaises(UserError):
            self._bill(po, 7).action_post()
        with self.assertRaises(UserError):
            self._bill(po, 6, 101).action_post()
        bill = self._bill(po, 6)
        bill.action_post()
        self.assertEqual(bill.state, "posted")
        with self.assertRaises(UserError):
            self._bill(po, 1).action_post()

    def test_expired_lot_cannot_be_delivered(self):
        _, receipt, lot = self._receipt()
        self._inspection(receipt, lot).action_bh_release()
        self._finish_receipt(receipt)
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        outgoing = self.env["stock.picking"].create({"picking_type_id": warehouse.out_type_id.id,
            "location_id": receipt.location_dest_id.id, "location_dest_id": self.env.ref("stock.stock_location_customers").id,
            "move_ids": [Command.create({"product_id": self.product.id,
                "product_uom_qty": 1, "product_uom": self.product.uom_id.id,
                "location_id": receipt.location_dest_id.id,
                "location_dest_id": self.env.ref("stock.stock_location_customers").id})]})
        outgoing.action_confirm()
        outgoing.action_assign()
        outgoing.move_ids.picked = True
        lot.expiration_date = fields.Datetime.now() - timedelta(days=1)
        with self.assertRaises(UserError):
            outgoing.with_context(skip_expired=True).button_validate()

    def test_production_cannot_finish_without_qc(self):
        production = self.env["mrp.production"].create({"product_id": self.product.id, "product_qty": 2})
        production.action_confirm()
        production.qty_producing = 2
        with self.assertRaises(UserError):
            production.button_mark_done()

    def test_production_short_materials_cannot_finish(self):
        component = self.env["product.product"].create({"name": "Bột kiểm thử", "is_storable": True})
        production = self.env["mrp.production"].create({"product_id": self.product.id, "product_qty": 2})
        production.action_confirm()
        move = self.env["stock.move"].create({"product_id": component.id, "product_uom_qty": 4,
            "product_uom": component.uom_id.id, "raw_material_production_id": production.id,
            "location_id": production.location_src_id.id,
            "location_dest_id": production.move_finished_ids[:1].location_id.id})
        move.quantity = 2
        production.qty_producing = 2
        with self.assertRaisesRegex(UserError, "nguyên liệu"):
            production.button_mark_done()

    def test_customer_return_must_be_quarantined_and_rechecked(self):
        _, receipt, lot = self._receipt()
        self._inspection(receipt, lot).action_bh_release()
        self._finish_receipt(receipt)
        customer = self.env.ref("stock.stock_location_customers")
        picking = self.env["stock.picking"].create({"picking_type_id": receipt.picking_type_id.id,
            "location_id": customer.id, "location_dest_id": receipt.location_dest_id.id,
            "move_ids": [Command.create({"product_id": self.product.id, "product_uom_qty": 1,
                "product_uom": self.product.uom_id.id, "location_id": customer.id,
                "location_dest_id": receipt.location_dest_id.id})]})
        picking.action_confirm()
        picking.move_line_ids.unlink()
        line = self.env["stock.move.line"].create({"picking_id": picking.id, "move_id": picking.move_ids.id,
            "product_id": self.product.id, "product_uom_id": self.product.uom_id.id, "lot_id": lot.id,
            "quantity": 1, "location_id": customer.id, "location_dest_id": receipt.location_dest_id.id})
        picking.move_ids.picked = True
        with self.assertRaises(UserError):
            picking.button_validate()
        quarantine = self.env["stock.location"].create({"name": "Khu trả hàng test", "usage": "internal",
            "location_id": receipt.location_dest_id.location_id.id, "bh_is_quarantine": True})
        picking.location_dest_id = quarantine
        picking.move_ids.location_dest_id = quarantine
        line.location_dest_id = quarantine
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.env.company.id)], limit=1)
        release = self.env["stock.picking"].create({"picking_type_id": warehouse.int_type_id.id,
            "location_id": quarantine.id, "location_dest_id": receipt.location_dest_id.id,
            "move_ids": [Command.create({"product_id": self.product.id, "product_uom_qty": 1,
                "product_uom": self.product.uom_id.id, "location_id": quarantine.id,
                "location_dest_id": receipt.location_dest_id.id})]})
        release.action_confirm()
        release.action_assign()
        release.move_ids.picked = True
        with self.assertRaises(UserError):
            release.button_validate()
        self._inspection(release, lot, accepted=1, rejected=0, state="success").action_bh_release()
        release.button_validate()
        self.assertEqual(release.state, "done")

    def test_production_can_finish_with_released_lot(self):
        production = self.env["mrp.production"].create({"product_id": self.product.id, "product_qty": 2})
        production.action_confirm()
        lot = self.env["stock.lot"].create({"name": "TP-DAT", "product_id": self.product.id,
            "expiration_date": fields.Datetime.now() + timedelta(days=10)})
        production.write({"lot_producing_ids": [Command.set(lot.ids)], "qty_producing": 2})
        inspection = self.env["qc.inspection"].create({"object_id": f"product.product,{self.product.id}",
            "qty": 2, "state": "success", "bh_production_id": production.id, "bh_lot_id": lot.id,
            "bh_accepted_qty": 2})
        inspection.action_bh_release()
        production.button_mark_done()
        self.assertEqual(production.state, "done")

    def test_warehouse_user_cannot_scrap_without_approval(self):
        user = new_test_user(self.env, login="bh_flow_stock", groups="stock.group_stock_user")
        with self.assertRaises(AccessError):
            self.env["bh.expiry.log"].with_user(user).action_scrap()
