"""Smoke checks on an upgraded database; roll back all business operations.

Run in Odoo shell during maintenance, with cron stopped. Do not run the full
Odoo test suite against a database which contains business records.
"""
import json
from datetime import timedelta

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError

assert env.cr.dbname == "baohan" or env.cr.dbname.startswith(("bh_baohan_rehearsal_", "bh_enterprise_stage_")), "Unexpected verification database"


class RollBackVerification(Exception):
    pass


checks = []


def rejected(label, exception, operation):
    try:
        with env.cr.savepoint():
            operation()
    except exception:
        checks.append(label)
    else:
        raise AssertionError("Expected rejection: " + label)


base_env = env
try:
    with env.cr.savepoint():
        env = env(context={**env.context, "tracking_disable": True, "mail_create_nolog": True,
                           "mail_notify_force_send": False, "mail_auto_subscribe_no_notify": True})
        # Prevent outbound integrations in this uncommitted verification transaction.
        env["base.automation"].with_context(active_test=False).search([
            ("action_server_ids.state", "=", "webhook")]).write({"active": False})
        users = {name: env["res.users"].search([("login", "=", name + "@baohan.local")], limit=1)
                 for name in ("giamdoc", "kinhdoanh2", "qc", "thukho", "ketoan")}
        assert all(users.values()), "A required business role is missing"
        assert users["giamdoc"].has_group("bh_process_control.group_bh_approver")
        assert not users["kinhdoanh2"].has_group("bh_process_control.group_bh_approver")
        checks.append("business_roles_configured")

        # Compile the forms with each real role's access rights.
        for model, view, role in (
                ("sale.order", "sale.view_order_form", "giamdoc"),
                ("sale.order", "sale.view_order_form", "kinhdoanh2"),
                ("qc.inspection", "quality_control_oca.qc_inspection_form_view", "qc"),
                ("stock.picking", "stock.view_picking_form", "thukho"),
                ("account.move", "account.view_move_form", "ketoan"),
                ("bh.bank.txn", "bh_api.bh_bank_txn_view_form", "ketoan")):
            result = env[model].with_user(users[role]).get_view(view_id=env.ref(view).id, view_type="form")
            assert result.get("arch"), (model,role)
        checks.append("six_role_forms_compile")

        order = env["sale.order"].search([("partner_id.ref", "=", "KH03"),
                                          ("state", "in", ("draft", "sent"))], limit=1)
        assert order and order.bh_credit_risk_reasons(), "Missing real overdue-customer quotation"
        rejected("overdue_order_blocked", UserError, lambda: order.with_user(users["kinhdoanh2"]).action_confirm())
        rejected("salesperson_cannot_approve", AccessError,
                 lambda: order.with_user(users["kinhdoanh2"]).action_bh_approve_credit())
        order.bh_credit_approval_reason = "Kiểm chứng nâng cấp, giao dịch sẽ rollback"
        order.with_user(users["giamdoc"]).action_bh_approve_credit()
        assert order.bh_credit_approval_valid and order.bh_credit_approved_by == users["giamdoc"]
        order.order_line[:1].product_uom_qty += 1
        assert not order.bh_credit_approval_valid
        checks.append("approval_invalidated_after_change")

        product = env["product.product"].search([("default_code", "=", "RM08")], limit=1).copy({
            "name": "Kiểm chứng nâng cấp - không lưu", "default_code": "VERIFY-UPGRADE-RM",
            "bh_qc_required": True})
        supplier = env["res.partner"].search([("ref", "=", "NCC04")], limit=1)
        purchase = env["purchase.order"].create({"name": "VERIFY-UPGRADE-PO", "partner_id": supplier.id,
            "order_line": [Command.create({"product_id": product.id, "product_qty": 10, "price_unit": 100})]})
        purchase.button_confirm()
        picking = purchase.picking_ids
        lot = env["stock.lot"].create({"name": "VERIFY-UPGRADE-LOT", "product_id": product.id,
            "expiration_date": fields.Datetime.now() + timedelta(days=10),
            "removal_date": fields.Datetime.now() + timedelta(days=9)})
        picking.move_line_ids.unlink()
        line = env["stock.move.line"].create({"picking_id": picking.id, "move_id": picking.move_ids.id,
            "product_id": product.id, "product_uom_id": product.uom_id.id, "lot_id": lot.id, "quantity": 8,
            "location_id": picking.location_id.id, "location_dest_id": picking.location_dest_id.id})
        picking.move_ids.picked = True
        rejected("receipt_blocked_without_qc", UserError,
                 lambda: picking.with_user(users["thukho"]).button_validate())
        inspection = env["qc.inspection"].search([("bh_picking_id", "=", picking.id),
                                                   ("product_id", "=", product.id)], limit=1)
        assert inspection, "BH1 did not create linked QC automatically"
        for question in inspection.inspection_lines:
            if question.question_type == "quantitative":
                question.quantitative_value = (question.min_value + question.max_value) / 2
            else:
                answers = question.test_line.ql_values
                question.qualitative_value = (answers.filtered(lambda a: not a.ok)[:1]
                    if "Bao bì" in question.name else answers.filtered("ok")[:1])
        inspection.with_user(users["qc"]).action_confirm()
        if inspection.state == "waiting":
            inspection.with_user(users["giamdoc"]).action_approve()
        inspection.write({"bh_lot_id": lot.id, "bh_accepted_qty": 8, "bh_rejected_qty": 2,
            "bh_defect_scope": "unit", "bh_disposition_note": "Tách hai đơn vị rách bao bì; kiểm chứng rollback"})
        inspection.with_user(users["qc"]).action_bh_release()
        result = picking.with_user(users["thukho"]).button_validate()
        if isinstance(result,dict) and result.get("res_model") == "stock.backorder.confirmation":
            env[result["res_model"]].with_user(users["thukho"]).with_context(result["context"]).create({}).process_cancel_backorder()
        assert picking.state == "done" and purchase.order_line.qty_received == 8
        checks.append("partial_qc_receipt_by_real_roles")

        purchase.with_user(users["ketoan"]).action_create_invoice()
        bill = purchase.invoice_ids.filtered(lambda m: m.move_type == "in_invoice" and m.state == "draft")
        assert len(bill) == 1
        bill.invoice_date = fields.Date.context_today(bill)
        item = bill.invoice_line_ids.filtered(lambda l: l.product_id == product)
        assert len(item) == 1 and item.quantity == 8
        item.quantity = 9
        rejected("bill_quantity_mismatch_blocked", UserError, lambda: bill.with_user(users["ketoan"]).action_post())
        item.quantity = 8
        price = item.price_unit
        item.price_unit = price + 1
        rejected("bill_price_mismatch_blocked", UserError, lambda: bill.with_user(users["ketoan"]).action_post())
        item.price_unit = price
        bill.with_user(users["ketoan"]).action_post()
        assert bill.state == "posted"
        checks.append("matched_bill_posts")

        invoice = env["account.move"].search([("move_type", "=", "out_invoice"), ("state", "=", "posted"),
                                               ("amount_residual", ">", 0)], limit=1)
        assert invoice
        residual = invoice.amount_residual
        txn = env["bh.bank.txn"]._process({"id": "VERIFY-UPGRADE-BANK", "transferAmount": residual + 17,
                                           "content": invoice.name})
        assert txn.payment_id.amount == residual + 17 and txn.unallocated_amount == 17
        duplicate = env["bh.bank.txn"]._process({"id": "VERIFY-UPGRADE-BANK", "transferAmount": residual + 17,
                                                "content": invoice.name})
        assert duplicate.state == "duplicate" and not duplicate.payment_id
        checks.append("bank_overpayment_and_duplicate")

        pending = env["mrp.production"].search([("state", "not in", ("done", "cancel"))], limit=1)
        assert pending and pending.product_id.bh_qc_required
        rejected("pending_production_needs_valid_materials_and_qc", UserError,
                 lambda: pending.with_user(users["giamdoc"]).button_mark_done())
        rejected("warehouse_cannot_approve_scrap", AccessError,
                 lambda: env["bh.expiry.log"].with_user(users["thukho"]).action_scrap())
        raise RollBackVerification()
except RollBackVerification:
    pass
finally:
    env = base_env
    # Release the shell transaction, without committing any verification operations.
    env.cr.rollback()

print("UPGRADE_SMOKE=" + json.dumps({"database":env.cr.dbname,"checks":checks,
                                      "passed":len(checks),"business_operations_rolled_back":True},ensure_ascii=False))
