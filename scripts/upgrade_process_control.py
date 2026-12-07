"""Cập nhật có chọn lọc sau khi cài bh_process_control; không dựng lại dữ liệu.

Chạy trong Odoo shell, với __file__ trỏ đúng script (exec(compile(...))).
Mặc định chỉ cho DB baohan; diễn tập phải đặt BH_UPGRADE_TARGET_DB rõ ràng.
Không cấp phê duyệt công nợ hoặc xác nhận lượng QC cho chứng từ lịch sử.
"""
import json
import os
from pathlib import Path
import re

target = os.environ.get("BH_UPGRADE_TARGET_DB", "baohan")
assert target == "baohan" or target.startswith("bh_baohan_rehearsal_"), "Unexpected upgrade target"
assert env.cr.dbname == target, "Database differs from the explicit upgrade target"
assert env["ir.module.module"].search([("name", "=", "bh_process_control"), ("state", "=", "installed")])
approval_count = env["sale.order"].search_count([("bh_credit_approval_hash", "!=", False)])
release_count = env["qc.inspection"].search_count([("bh_release_hash", "!=", False)])

director = env["res.users"].search([("login", "=", "giamdoc@baohan.local")], limit=1)
assert director, "Missing configured director; do not guess an approver"
director.group_ids |= env.ref("bh_process_control.group_bh_approver")

categories = ["NVL mát", "NVL khô", "Bánh mì tươi", "Bánh ngọt", "Bánh lạnh", "Bánh khô", "Cấp đông"]
products = env["product.template"].search([("categ_id.name", "in", categories)])
assert products, "No products match the configured quality-control policy"
products.write({"bh_qc_required": True})
quarantine = env["stock.location"].search([("name", "=", "Khu cách ly"), ("usage", "=", "internal")])
assert len(quarantine) == 1, "Quarantine location is missing or ambiguous"
quarantine.bh_is_quarantine = True

linked = 0
unresolved = []
for inspection in env["qc.inspection"].search([]):
    if inspection.bh_picking_id or inspection.bh_production_id:
        continue
    notes = inspection.internal_notes or ""
    picking_names = re.findall(r"\bBH/IN/\d+\b", notes)
    production_names = re.findall(r"\bWH/MO/\d+\b", notes)
    vals = {}
    if len(set(picking_names)) == 1 and not production_names:
        picking = env["stock.picking"].search([("name", "=", picking_names[0])])
        if len(picking) == 1 and inspection.product_id in picking.move_ids.product_id:
            vals["bh_picking_id"] = picking.id
            lots = picking.move_line_ids.filtered(lambda l: l.product_id == inspection.product_id).lot_id
            if len(lots) == 1:
                vals["bh_lot_id"] = lots.id
    elif len(set(production_names)) == 1 and not picking_names:
        production = env["mrp.production"].search([("name", "=", production_names[0]),
                                                 ("product_id", "=", inspection.product_id.id)])
        if len(production) == 1:
            vals["bh_production_id"] = production.id
            lots = production.lot_producing_ids
            if len(lots) == 1:
                vals["bh_lot_id"] = lots.id
    if vals:
        vals["bh_disposition_note"] = "Chứng từ trước nâng cấp: chỉ bổ sung liên kết truy vết; không tự xác nhận lượng đạt hoặc cấp bằng chứng QC mới."
        inspection.write(vals)
        linked += 1
    else:
        unresolved.append(inspection.name)

bank_migrated = 0
for txn in env["bh.bank.txn"].search([]):
    if txn.canonical_ref or txn.allocated_amount or txn.unallocated_amount:
        continue
    vals = {}
    if txn.state != "duplicate":
        assert txn.txn_ref, "Historical bank transaction missing its source reference"
        vals["canonical_ref"] = txn.txn_ref
        allocated = min(txn.amount, txn.payment_id.amount) if txn.payment_id else 0
        vals.update(allocated_amount=allocated, unallocated_amount=txn.amount - allocated)
    if vals:
        txn.write(vals)
        bank_migrated += 1

source_path = Path(__file__).with_name("automation_rules.py")
source = source_path.read_text(encoding="utf-8-sig")
assert source.count("env.cr.commit()") == 1
source = source.replace("env.cr.commit()", "# Transaction controlled by upgrade_process_control.py")
exec(compile(source, str(source_path), "exec"), {"env": env})
assert approval_count == env["sale.order"].search_count([("bh_credit_approval_hash", "!=", False)])
assert release_count == env["qc.inspection"].search_count([("bh_release_hash", "!=", False)])

result = {"database": target, "qc_products": len(products), "quarantine": quarantine.complete_name,
          "qc_linked": linked, "qc_unresolved": unresolved, "bank_backfilled": bank_migrated,
          "historical_approvals_created": 0}
env.cr.commit()
print("UPGRADE_CONFIGURATION=" + json.dumps(result, ensure_ascii=False))
