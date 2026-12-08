"""Bổ sung khách lẻ và chứng từ mẫu bằng ORM, không dựng lại database.

BH_RETAIL_DB phải khớp đích; BH_RETAIL_INCLUDE_ORDERS=1 để tạo giao dịch.
Chạy lại giữ nguyên các chứng từ đã có External ID. Dữ liệu hoàn toàn giả lập.
"""
import hashlib
import json
import os
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

from odoo import Command, fields

target = os.environ["BH_RETAIL_DB"]
assert env.cr.dbname == target and (target == "baohan" or target.startswith("bh_enterprise_stage_"))
env = env(context={**env.context, "tracking_disable": True, "mail_create_nolog": True,
    "mail_notify_force_send": False, "mail_auto_subscribe_no_notify": True, "skip_sms": True})
include_orders = os.environ.get("BH_RETAIL_INCLUDE_ORDERS") == "1"
output = Path(os.environ.get("BH_RETAIL_RESULT", "/tmp/retail-result.json"))
created = Counter()
tables = ["sale_order", "sale_order_line", "purchase_order", "purchase_order_line", "stock_picking",
    "stock_move", "stock_move_line", "stock_lot", "mrp_production", "mrp_workorder", "account_move",
    "account_move_line", "account_payment", "stock_scrap", "qc_inspection", "bh_bank_txn", "bh_expiry_log"]
row_values = {}


def fingerprint(table, ids=None):
    # SQL table names are fixed above, never input from the caller.
    ignored = ["write_date", "write_uid"] + (["bh_days_left", "bh_remaining_pct"] if table == "stock_lot" else [])
    env.cr.execute("SELECT id,to_jsonb(t)-%s::text[] FROM " + table + " t WHERE (%s IS NULL OR id=ANY(%s)) ORDER BY id",
                   (ignored, ids, ids))
    rows = env.cr.fetchall()
    row_values[(table, "before" if ids is None else "after")] = dict(rows)
    return {"ids": [r[0] for r in rows], "count": len(rows),
        "sha256": hashlib.sha256(json.dumps([r[1] for r in rows], sort_keys=True, default=str).encode()).hexdigest()}


env.flush_all()
baseline = {t: fingerprint(t) for t in tables}
env.cr.execute("SELECT COALESCE(MAX(id),0) FROM mail_mail")
last_mail_id = env.cr.fetchone()[0]
old_customers = env["res.partner"].search([("ref", "=like", "KH%"), ("is_company", "=", True)])
profile_fields = ["ref", "property_product_pricelist", "property_payment_term_id", "credit_limit",
                  "use_partner_credit_limit", "bh_wholesale_approved", "bh_wholesale_credit_allowed"]
old_profiles = old_customers.read(profile_fields)
env.cr.execute("SELECT id,quantity,reserved_quantity FROM stock_quant ORDER BY id")
old_quants = env.cr.fetchall()
webhooks = env["base.automation"].search([("active", "=", True), ("action_server_ids.state", "=", "webhook")])
webhooks.write({"active": False})


def bind(key, rec):
    xid = "bh_enterprise." + key
    previous = env.ref(xid, raise_if_not_found=False)
    if previous:
        assert previous == rec, xid
    else:
        env["ir.model.data"].create({"module": "bh_enterprise", "name": key,
            "model": rec._name, "res_id": rec.id, "noupdate": True})
    return rec


def upsert(model, key, vals):
    rec = env.ref("bh_enterprise." + key, raise_if_not_found=False)
    if rec:
        assert rec._name == model
        if "customer_rank" in vals:
            vals["customer_rank"] = max(vals["customer_rank"], rec.customer_rank)
        updates = {}
        for name, value in vals.items():
            field = rec._fields[name]
            if field.type == "many2one":
                different = rec[name].id != (value or False)
            elif field.type == "many2many":
                assert len(value) == 1 and value[0][0] == Command.SET
                different = set(rec[name].ids) != set(value[0][2])
            else:
                different = rec[name] != value
            if different:
                updates[name] = value
        if updates:
            rec.write(updates)
    else:
        if vals.get("ref"):
            assert not env[model].with_context(active_test=False).search_count([("ref", "=", vals["ref"])])
        rec = env[model].create(vals)
        created[model] += 1
    return bind(key, rec)


website = env["website"].search([("bh_online_sales_enabled", "=", True), ("company_id", "=", env.company.id)])
assert len(website) == 1
retail = website.bh_retail_pricelist_id
assert retail and not retail.bh_wholesale_only and len(retail.item_ids) == 1
bind("pricelist_retail_online", retail)
bind("pricelist_item_retail_online", retail.item_ids)
assert retail.item_ids.base == "pricelist" and retail.item_ids.price_discount == -10
immediate = env.ref("account.account_payment_term_immediate")
bind("payment_term_immediate", immediate)
tags = {key: upsert("res.partner.category", "retail_tag_" + key, {"name": name}) for key, name in [
    ("online", "Khách lẻ online"), ("family", "Khách lẻ - Gia đình"), ("office", "Khách lẻ - Văn phòng"),
    ("gift", "Khách lẻ - Quà tặng"), ("regular", "Khách lẻ - Mua định kỳ")]}
families = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Võ", "Đặng", "Bùi", "Đỗ"]
names = ["Minh Châu", "Thanh Hà", "Quang Minh", "Ngọc Hân", "Gia Bảo", "Khánh Linh", "Tuấn Anh", "Thảo Vy", "Đức Huy", "Yến Nhi"]
areas = ["Linh Xuân", "Linh Trung", "Hiệp Bình Chánh", "Hiệp Bình Phước", "Tam Bình", "Tam Phú",
         "Bình Thọ", "Trường Thọ", "Linh Chiểu", "Thảo Điền"]
segments = ["family", "office", "gift", "regular"]
salespeople = env["res.users"].search([("login", "in", ["kinhdoanh1@baohan.local", "kinhdoanh2@baohan.local"])], order="login")
assert len(salespeople) == 2
customers = []
addresses = {}
for i in range(1, 101):
    code = f"KL{i:03d}"
    common = {"phone": f"+8490001{i:04d}", "email": f"{code.lower()}@khachle.example",
        "street": f"{20 + i * 2} Đường số {1 + i % 20}", "street2": "Khu vực " + areas[(i - 1) % 10],
        "city": "TP. Hồ Chí Minh", "zip": "70000", "country_id": env.ref("base.vn").id,
        "property_product_pricelist": retail.id, "property_payment_term_id": immediate.id,
        "use_partner_credit_limit": False, "credit_limit": 0}
    customer = upsert("res.partner", "retail_customer_" + code, {**common, "ref": code,
        "name": families[(i - 1) % 10] + " " + names[(i - 1) // 10], "is_company": False,
        "type": "contact", "customer_rank": 1, "supplier_rank": 0, "lang": "vi_VN", "tz": "Asia/Bangkok",
        "user_id": salespeople[(i - 1) % 2].id,
        "category_id": [Command.set([tags["online"].id, tags[segments[(i - 1) % 4]].id])]})
    assert not customer.bh_wholesale_approved and not customer.bh_wholesale_credit_allowed
    customers.append(customer)
    addresses[code] = []
    for j in range(1, 3 if i <= 20 else 2):
        address = upsert("res.partner", f"retail_address_{code}_{j}", {**common,
            "ref": f"DC-{code}-{j}", "name": customer.name + (" - Nhà riêng" if j == 1 else " - Văn phòng"),
            "street": common["street"] if j == 1 else f"{110 + i} Đường số {1 + i % 12}",
            "parent_id": customer.id, "is_company": False, "type": "delivery", "customer_rank": 0})
        addresses[code].append(address)

if include_orders:
    # Current date belongs to the fixture, not the execution host's timezone.
    assert fields.Date.context_today(env.user).isoformat() == "2026-12-08", "Review the dated demo before reuse"
    published = env["product.product"].search([("bh_material_kind", "=", "finished"),
        ("sale_ok", "=", True), ("is_published", "=", True)], order="default_code")
    assert published
    stocked = env["product.product"].search([("default_code", "in", ["FG08", "FG09", "FG10", "FG11", "FG12"])], order="default_code")
    assert len(stocked) == 5 and all(p.is_published for p in stocked)
    accountant = env["res.users"].search([("login", "=", "ketoan@baohan.local")])
    keeper = env["res.users"].search([("login", "=", "thukho@baohan.local")])
    cash = env["account.journal"].search([("type", "=", "cash"), ("company_id", "=", env.company.id)], limit=1)
    assert cash
    for i in range(1, 241):
        key = f"retail_order_{i:04d}"
        existing = env.ref("bh_enterprise." + key, raise_if_not_found=False)
        if existing:
            assert existing.client_order_ref == f"WEB-DEMO-{i:04d}" and existing.website_id == website
            continue
        customer = customers[(i - 1) % 100]
        delivered = i <= 24
        selected = [stocked[(i - 1) % 5]] if delivered else [published[(i - 25 + j * 7) % len(published)] for j in range(1 + i % 3)]
        stamp = datetime(2026, 12, 8, 2, 0) + timedelta(minutes=i) if delivered else datetime(2026, 11, 1, 0, 0) + timedelta(days=(i - 25) % 38, minutes=i % 120)
        order = env["sale.order"].with_user(salespeople[(i - 1) % 2]).create({
            "partner_id": customer.id, "partner_invoice_id": customer.id,
            "partner_shipping_id": addresses[customer.ref][i % len(addresses[customer.ref])].id,
            "website_id": website.id, "pricelist_id": retail.id, "payment_term_id": immediate.id,
            "date_order": stamp, "validity_date": (stamp + timedelta(days=7)).date(),
            "client_order_ref": f"WEB-DEMO-{i:04d}", "origin": "Bộ dữ liệu khách lẻ 2026-12",
            "note": "Đơn online giả lập phục vụ đồ án. Thanh toán ngay/COD. Không gửi thông báo ra ngoài.",
            "order_line": [Command.create({"product_id": p.id, "product_uom_qty": 1 + (i + j) % 2,
                "product_uom_id": p.uom_id.id}) for j, p in enumerate(selected)]})
        order._bh_prepare_online_order()
        bind(key, order)
        created["sale.order"] += 1
        for j, line in enumerate(order.order_line, 1):
            bind(f"retail_order_line_{i:04d}_{j}", line)
        if i <= 180:
            order.action_confirm()
            # action_confirm stamps today's time; preserve the explicit demo order date.
            order.write({"date_order": stamp})
            for j, pick in enumerate(order.picking_ids.sorted("id"), 1):
                bind(f"retail_picking_{i:04d}_{j}", pick)
                if delivered:
                    assert pick.picking_type_code == "outgoing"
                    pick.do_unreserve()
                    for move in pick.move_ids:
                        need = move.product_uom_qty
                        quants = env["stock.quant"].search([("product_id", "=", move.product_id.id),
                            ("location_id", "child_of", move.location_id.id), ("location_id.bh_is_quarantine", "=", False),
                            ("quantity", ">", 0)], order="in_date,id")
                        for quant in quants:
                            lot = quant.lot_id
                            now = fields.Datetime.now()
                            if not lot or (lot.expiration_date and lot.expiration_date <= now) or (lot.removal_date and lot.removal_date <= now) or lot.bh_stage in ("recall", "expired"):
                                continue
                            available = max(quant.quantity - quant.reserved_quantity, 0)
                            qty = min(need, available)
                            if qty:
                                env["stock.move.line"].create({"move_id": move.id, "picking_id": pick.id,
                                    "product_id": move.product_id.id, "product_uom_id": move.product_uom.id,
                                    "location_id": quant.location_id.id, "location_dest_id": move.location_dest_id.id,
                                    "lot_id": lot.id, "quantity": qty})
                                need -= qty
                            if need < 1e-6:
                                break
                        assert need < 1e-6, (order.name, move.product_id.default_code, "Insufficient safe stock")
                        move.picked = True
                    answer = pick.with_user(keeper).button_validate()
                    assert pick.state == "done", (pick.name, answer)
                else:
                    # Queue for normal allocation; never consume expired or unavailable stock for a demo.
                    pick.do_unreserve()
            if delivered:
                invoice = order.with_user(accountant)._create_invoices()
                assert len(invoice) == 1
                invoice.invoice_date = fields.Date.to_date("2026-12-08")
                invoice.with_user(accountant).action_post()
                bind(f"retail_invoice_{i:04d}", invoice)
                wizard = env["account.payment.register"].with_user(accountant).with_context(
                    active_model="account.move", active_ids=invoice.ids).create({
                        "journal_id": cash.id, "payment_date": fields.Date.to_date("2026-12-08"), "amount": invoice.amount_total})
                payments = wizard._create_payments()
                assert len(payments) == 1 and invoice.amount_residual == 0
                bind(f"retail_payment_{i:04d}", payments)
        elif i > 225:
            order.with_context(disable_cancel_warning=True).action_cancel()
            assert order.state == "cancel"
        elif i > 210:
            # A prepared quotation state, without mailing a synthetic address.
            order.write({"state": "sent"})
        if i % 40 == 0:
            print("RETAIL_ORDERS_PROGRESS=" + str(i), flush=True)

webhooks.write({"active": True})
env.flush_all()
preservation = {t: {"before": baseline[t], "after_old_ids": fingerprint(t, baseline[t]["ids"])} for t in tables}
changed_old_rows = {t: [{"id": key, "fields": {f: [before.get(f), after.get(f)] for f in before.keys() | after.keys() if before.get(f) != after.get(f)}}
    for key, before in row_values[(t, "before")].items() if (after := row_values[(t, "after")][key]) != before]
    for t in tables if preservation[t]["before"] != preservation[t]["after_old_ids"]}
# A lot split between the warehouse and customers no longer has a single location.
# Odoo recomputes this stored hint from actual quants after each delivery.
lot_location_changes = changed_old_rows.pop("stock_lot", [])
fixture_picks = env["stock.picking"].browse(env["ir.model.data"].search([
    ("module", "=", "bh_enterprise"), ("name", "=like", "retail_picking_%"), ("model", "=", "stock.picking")]).mapped("res_id"))
delivered_lots = fixture_picks.filtered(lambda p: p.state == "done").move_line_ids.lot_id
for change in lot_location_changes:
    assert set(change["fields"]) == {"location_id"} and change["id"] in delivered_lots.ids, change
    lot = env["stock.lot"].browse(change["id"])
    locations = env["stock.quant"].search([("lot_id", "=", lot.id), ("quantity", ">", 0)]).location_id
    assert lot.location_id == (locations if len(locations) == 1 else env["stock.location"]), change
if changed_old_rows:
    output.with_name("retail-preservation-diff.json").write_text(json.dumps(changed_old_rows, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
assert not changed_old_rows, "Existing documents changed: " + str(list(changed_old_rows))
assert old_customers.read(profile_fields) == old_profiles, "Existing wholesale terms changed"
negative = env["stock.quant"].search([("quantity", "<", -0.000001), ("location_id.usage", "=", "internal")])
assert not negative, "Negative stock"
assert not env["mail.mail"].search_count([("id", ">", last_mail_id), ("state", "in", ["outgoing", "sent"])]), "Unexpected outbound email"
orders = env["sale.order"].browse(env["ir.model.data"].search([
    ("module", "=", "bh_enterprise"), ("name", "=like", "retail_order_%"), ("model", "=", "sale.order")]).mapped("res_id"))
states = dict(Counter(orders.mapped("state")))
if include_orders:
    assert len(orders) == 240 and states == {"sale": 180, "draft": 30, "sent": 15, "cancel": 15}, states
    assert len(orders.picking_ids.filtered(lambda p: p.state == "done")) == 24
    assert len(orders.invoice_ids) == 24 and all(i.amount_residual == 0 for i in orders.invoice_ids)
    assert env["sale.report"].search_count([("name", "in", orders.filtered(lambda o: o.state == "sale").mapped("name")), ("website_id", "=", website.id)]) > 0
env.cr.execute("SELECT id,quantity,reserved_quantity FROM stock_quant ORDER BY id")
new_quants = env.cr.fetchall()
result = {"database": target, "version": "retail_20261208_v1", "created": dict(created),
    "customers": 100, "delivery_addresses": 120, "orders": len(orders), "order_states": states,
    "delivered": len(orders.picking_ids.filtered(lambda p: p.state == "done")), "invoices": len(orders.invoice_ids),
    "invoice_total_vnd": sum(orders.invoice_ids.mapped("amount_total")),
    "confirmed_untaxed_vnd": sum(orders.filtered(lambda o: o.state == "sale").mapped("amount_untaxed")),
    "old_documents_unchanged": True, "old_wholesale_terms_unchanged": True, "no_negative_stock": True, "no_outbound_email": True,
    "preservation": preservation, "expected_lot_location_changes": lot_location_changes,
    "quantities_before": old_quants, "quantities_after": new_quants}
env["ir.config_parameter"].sudo().set_param("bh_enterprise.retail_version", "retail_20261208_v1")
env["ir.config_parameter"].sudo().set_param("bh_enterprise.master_version", "enterprise_20261208_v3")
env.cr.commit()
output.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print("RETAIL_DATA=" + json.dumps({k: v for k, v in result.items() if k not in ("preservation", "quantities_before", "quantities_after")}, ensure_ascii=False), flush=True)
