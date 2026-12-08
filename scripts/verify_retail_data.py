"""Đối chiếu bộ khách lẻ, liên kết chứng từ và số liệu báo cáo Odoo; chỉ đọc."""
import json
from collections import Counter
from pathlib import Path

from odoo import fields

assert env.cr.dbname == "baohan" or env.cr.dbname.startswith("bh_enterprise_stage_")
checks = []
customers = env["res.partner"].search([("ref", "=like", "KL%")])
addresses = env["res.partner"].search([("ref", "=like", "DC-KL%")])
assert len(customers) == 100 and len(set(customers.mapped("ref"))) == 100
assert len(set(customers.mapped("name"))) == 100
assert all(not p.is_company and not p.parent_id and p.customer_rank > 0 and p.phone and p.email.endswith(".example")
           and p.street and p.country_id.code == "VN" for p in customers)
assert len(addresses) == 120 and all(p.type == "delivery" and p.parent_id in customers for p in addresses)
assert Counter(len(addresses.filtered(lambda a: a.parent_id == p)) for p in customers) == {1: 80, 2: 20}
checks += ["100_unique_complete_retail_customers", "120_delivery_addresses_linked_to_100_customers"]
website = env["website"].search([("bh_online_sales_enabled", "=", True)], limit=1)
retail = website.bh_retail_pricelist_id
immediate = env.ref("account.account_payment_term_immediate")
for p in customers | addresses:
    assert not p.bh_wholesale_approved and not p.bh_wholesale_credit_allowed and not p.use_partner_credit_limit and p.credit_limit == 0
    assert p.property_payment_term_id == immediate and p.property_product_pricelist == retail
assert not env["res.users"].with_context(active_test=False).search_count([("partner_id", "in", customers.ids + addresses.ids)])
checks += ["retail_price_immediate_payment_no_wholesale_or_credit", "no_automatic_logins_or_portal_invites"]
segments = [env.ref("bh_enterprise.retail_tag_" + key) for key in ("family", "office", "gift", "regular")]
assert all(sum(tag in p.category_id for p in customers) == 25 for tag in segments)
checks.append("four_retail_segments_25_each")
base = retail.item_ids.base_pricelist_id
for product in env["product.product"].search([("bh_material_kind", "=", "finished")]):
    for qty in (1, 10):
        assert retail.currency_id.compare_amounts(retail._get_product_price(product, qty), base._get_product_price(product, qty) * 1.1) == 0
checks.append("retail_formula_10_percent_above_base_wholesale_30_skus")
orders = env["sale.order"].search([("client_order_ref", "=like", "WEB-DEMO-%")])
assert len(orders) == 240 and len(set(orders.mapped("client_order_ref"))) == 240
assert dict(Counter(orders.mapped("state"))) == {"sale": 180, "draft": 30, "sent": 15, "cancel": 15}
assert set(orders.mapped("partner_id").ids) == set(customers.ids)
for order in orders:
    assert order.website_id == website and order.pricelist_id == retail and order.payment_term_id == immediate
    assert order.partner_shipping_id.parent_id == order.partner_id and order.partner_invoice_id == order.partner_id
    assert all(l.product_id.is_published and l.product_id.sale_ok for l in order.order_line)
    for line in order.order_line:
        assert order.currency_id.compare_amounts(line.price_unit, retail._get_product_price(line.product_id, line.product_uom_qty)) == 0
    assert order.date_order.date() <= fields.Date.context_today(env.user)
checks += ["240_orders_correct_states_dates_and_websites", "all_100_customers_have_orders", "order_prices_addresses_and_published_products_valid"]
done = orders.picking_ids.filtered(lambda p: p.state == "done")
assert len(done) == 24 and len(orders.picking_ids) == 180
for line in done.move_line_ids:
    assert line.lot_id and line.lot_id.bh_stage not in ("recall", "expired")
    assert line.lot_id.expiration_date > line.picking_id.date_done and line.lot_id.removal_date > line.picking_id.date_done
invoices = orders.invoice_ids
assert len(invoices) == 24 and all(i.state == "posted" and i.amount_residual == 0 and i.payment_state == "paid" for i in invoices)
assert all(l.qty_delivered == l.product_uom_qty and l.qty_invoiced == l.product_uom_qty for o in orders if o.invoice_ids for l in o.order_line)
payments = env["account.payment"].browse(env["ir.model.data"].search([("module", "=", "bh_enterprise"),
    ("name", "=like", "retail_payment_%"), ("model", "=", "account.payment")]).mapped("res_id"))
assert len(payments) == 24 and abs(sum(payments.mapped("amount")) - sum(invoices.mapped("amount_total"))) < 1
assert not env["stock.quant"].search_count([("quantity", "<", -0.000001), ("location_id.usage", "=", "internal")])
checks += ["24_deliveries_use_valid_lots", "24_posted_fully_paid_invoices_match_delivered_quantities", "24_cash_payments_reconciled", "no_negative_internal_stock"]
confirmed = orders.filtered(lambda o: o.state == "sale")
env.flush_all()
reports = env["sale.report"].search([("order_reference", "in", [f"sale.order,{key}" for key in confirmed.ids]), ("website_id", "=", website.id)])
report_count = len({r.order_reference.id for r in reports})
report_untaxed = sum(reports.mapped("price_subtotal"))
report_qty = sum(reports.mapped("product_uom_qty"))
assert report_count == 180 and abs(report_untaxed - sum(confirmed.mapped("amount_untaxed"))) < 1
assert abs(report_qty - sum(confirmed.order_line.mapped("product_uom_qty"))) < 0.000001
checks.append("native_online_sales_report_matches_180_confirmed_orders")
result = {"database": env.cr.dbname, "passed": len(checks), "checks": checks, "customers": len(customers),
    "addresses": len(addresses), "states": dict(Counter(orders.mapped("state"))), "deliveries_done": len(done),
    "deliveries_pending": len(orders.picking_ids - done), "paid_invoices": len(invoices), "payments": len(payments),
    "invoice_total_vnd": sum(invoices.mapped("amount_total")), "report_order_count": report_count,
    "report_untaxed_vnd": report_untaxed, "report_quantity": report_qty}
env.cr.rollback()
Path("/tmp/retail-verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
print("RETAIL_VERIFIED=" + json.dumps(result, ensure_ascii=False, default=str), flush=True)
