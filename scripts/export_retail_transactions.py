"""Xuất chứng từ online giả lập để đối chiếu; CSV này không dùng import trạng thái.

Tái lập chứng từ bằng seed_retail_data.py để đi qua xác nhận, kho và kế toán.
BH_RETAIL_EXPORT_DIR chỉ tới thư mục xuất; luôn rollback các thao tác đọc.
"""
import csv
import hashlib
import json
import os
from pathlib import Path

assert env.cr.dbname == "baohan" or env.cr.dbname.startswith("bh_enterprise_stage_")
root = Path(os.environ.get("BH_RETAIL_EXPORT_DIR", "/tmp/retail-transactions"))
root.mkdir(parents=True, exist_ok=True)
bindings = env["ir.model.data"].search([("module", "=", "bh_enterprise")])
lookup = {(r.model, r.res_id): "bh_enterprise." + r.name for r in bindings}


def xid(rec):
    return lookup[(rec._name, rec.id)] if rec else ""


orders = env["sale.order"].browse([r.res_id for r in bindings if r.model == "sale.order" and r.name.startswith("retail_order_")]).sorted("client_order_ref")
assert len(orders) == 240
tables = []


def table(name, model, headers, rows):
    assert all(len(row) == len(headers) for row in rows)
    tables.append({"name": name, "model": model, "fields": headers, "rows": rows})


table("don_hang_online", "sale.order", ["id", "name", "client_order_ref", "partner_id/id", "partner_shipping_id/id",
    "date_order", "state", "pricelist_id/id", "website", "currency", "amount_untaxed", "amount_tax", "amount_total", "invoice_status"],
    [[xid(r), r.name, r.client_order_ref, xid(r.partner_id), xid(r.partner_shipping_id), str(r.date_order), r.state,
      xid(r.pricelist_id), r.website_id.name, r.currency_id.name, r.amount_untaxed, r.amount_tax, r.amount_total, r.invoice_status] for r in orders])
table("chi_tiet_don_online", "sale.order.line", ["id", "order_id/id", "product_id/id", "default_code", "product_uom_qty",
    "price_unit", "discount", "price_subtotal", "price_tax", "price_total", "qty_delivered", "qty_invoiced"],
    [[xid(r), xid(r.order_id), xid(r.product_id), r.product_id.default_code, r.product_uom_qty, r.price_unit,
      r.discount, r.price_subtotal, r.price_tax, r.price_total, r.qty_delivered, r.qty_invoiced] for r in orders.order_line.sorted("id")])
picks = orders.picking_ids.sorted("id")
table("giao_hang_online", "stock.picking", ["id", "name", "origin", "sale_id/id", "partner_id/id", "state", "scheduled_date", "date_done"],
    [[xid(r), r.name, r.origin, xid(r.sale_id), xid(r.partner_id), r.state, str(r.scheduled_date or ""), str(r.date_done or "")] for r in picks])
done_lines = picks.filtered(lambda p: p.state == "done").move_line_ids.sorted("id")
table("chi_tiet_giao_online", "stock.move.line", ["picking_id/id", "default_code", "lot_name", "quantity", "uom", "expiration_date", "removal_date"],
    [[xid(r.picking_id), r.product_id.default_code, r.lot_id.name, r.quantity, r.product_uom_id.name,
      str(r.lot_id.expiration_date or ""), str(r.lot_id.removal_date or "")] for r in done_lines])
invoices = orders.invoice_ids.sorted("id")
table("hoa_don_online", "account.move", ["id", "name", "invoice_origin", "partner_id/id", "invoice_date", "invoice_date_due",
    "state", "payment_state", "currency", "amount_untaxed", "amount_tax", "amount_total", "amount_residual"],
    [[xid(r), r.name, r.invoice_origin, xid(r.partner_id), str(r.invoice_date), str(r.invoice_date_due), r.state,
      r.payment_state, r.currency_id.name, r.amount_untaxed, r.amount_tax, r.amount_total, r.amount_residual] for r in invoices])
payments = [(r.name.rsplit("_", 1)[1], env["account.payment"].browse(r.res_id)) for r in bindings
            if r.model == "account.payment" and r.name.startswith("retail_payment_")]
table("thu_tien_online", "account.payment", ["id", "invoice_id/id", "name", "partner_id/id", "date", "journal", "state", "currency", "amount"],
    [[xid(r), "bh_enterprise.retail_invoice_" + suffix, r.name, xid(r.partner_id), str(r.date), r.journal_id.name,
      r.state, r.currency_id.name, r.amount] for suffix, r in sorted(payments)])
payload = {"database": env.cr.dbname, "version": "retail_20261208_v1", "purpose": "snapshot_only_not_import",
           "currency": "VND", "simulated": True, "tables": tables}
(root / "du_lieu_ban_le_online.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
manifest = {k: v for k, v in payload.items() if k != "tables"}
manifest["tables"] = []
for t in tables:
    path = root / (t["name"] + ".csv")
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(t["fields"])
        writer.writerows(t["rows"])
    manifest["tables"].append({"file": path.name, "rows": len(t["rows"]), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
(root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
env.cr.rollback()
print("RETAIL_EXPORT=" + json.dumps({"tables": len(tables), "rows": sum(len(t["rows"]) for t in tables)}))
