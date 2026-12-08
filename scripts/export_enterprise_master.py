"""Xuất bộ import chuẩn hóa từ master data đã kiểm chứng, chạy trong Odoo shell.

Tạo JSON có kiểu dữ liệu để trình xuất CSV/XLSX dùng cùng một nguồn.
Không xuất mật khẩu, API token, số dư hoặc chứng từ giao dịch.
"""
import json
import os
from pathlib import Path

assert env.cr.dbname == "baohan" or env.cr.dbname.startswith("bh_enterprise_stage_")
bindings = env["ir.model.data"].search([("module", "=", "bh_enterprise")], order="name")
lookup = {(r.model, r.res_id): "bh_enterprise." + r.name for r in bindings}


def records(prefix, model):
    ids = [r.res_id for r in bindings if r.model == model and r.name.startswith(prefix)]
    return env[model].with_context(active_test=False, lang="vi_VN").browse(ids).exists()


def xid(rec):
    if not rec:
        return ""
    return lookup[(rec._name, rec.id)]


def rel(rec, field):
    target=rec[field]
    if target and target._name=='uom.uom':
        for key in ('uom.product_uom_unit','uom.product_uom_kgm','uom.product_uom_litre'):
            if target==env.ref(key):return key
    return xid(rec[field])


tables = []


def table(name, model, fields, rows):
    assert all(len(row) == len(fields) for row in rows), name
    ids = [row[0] for row in rows]
    assert len(set(ids)) == len(ids) and all(ids), name
    tables.append({"name": name, "model": model, "fields": fields, "rows": rows})


cats = records("category_", "product.category")
table("nhom_san_pham", "product.category", ["id", "name", "parent_id/id", "property_cost_method", "property_valuation", "removal_strategy_id"],
      [[xid(r), r.name, rel(r,"parent_id"), r.property_cost_method, r.property_valuation, r.removal_strategy_id.name or ""] for r in cats])
tags = records("route_", "res.partner.category") | records("cash_delivery_tag", "res.partner.category") | records("staff_tag", "res.partner.category") | records("retail_tag_", "res.partner.category")
table("tuyen_giao", "res.partner.category", ["id", "name"], [[xid(r),r.name] for r in tags])
pls = records("pricelist_", "product.pricelist")
online = "bh_wholesale_only" in env["product.pricelist"]._fields
pl_fields = ["id", "name", "currency_id"] + (["bh_wholesale_only", "selectable"] if online else [])
table("bang_gia", "product.pricelist", pl_fields,
      [[xid(r),r.name,r.currency_id.name] + ([r.bh_wholesale_only,r.selectable] if online else []) for r in pls])
items = records("pricelist_item_", "product.pricelist.item")
table("chi_tiet_bang_gia", "product.pricelist.item",
      ["id", "pricelist_id/id", "applied_on", "compute_price", "percent_price", "base", "base_pricelist_id/id", "price_discount", "min_quantity"],
      [[xid(r),rel(r,"pricelist_id"),r.applied_on,r.compute_price,r.percent_price,r.base,rel(r,"base_pricelist_id"),r.price_discount,r.min_quantity] for r in items])
vendors = records("vendor_", "res.partner")
table("nha_cung_cap", "res.partner", ["id","ref","name","is_company","supplier_rank","property_supplier_payment_term_id/id","phone","email","street","street2","city","zip","country_id/id"],
      [[xid(r),r.ref,r.name,r.is_company,r.supplier_rank,rel(r,"property_supplier_payment_term_id"),r.phone,r.email,r.street,r.street2,r.city,r.zip,"base.vn"] for r in vendors])
customers = records("customer_", "res.partner")
table("khach_hang", "res.partner", ["id","ref","name","is_company","customer_rank","city","property_product_pricelist/id",
      "property_payment_term_id/id","use_partner_credit_limit","credit_limit","category_id/id","phone","email","street","street2","zip","country_id/id"],
      [[xid(r),r.ref,r.name,r.is_company,max(r.customer_rank,1),r.city,rel(r,"property_product_pricelist"),rel(r,"property_payment_term_id"),
        r.use_partner_credit_limit,r.credit_limit,",".join(xid(t) for t in r.category_id),r.phone,r.email,r.street,r.street2,r.zip,"base.vn"] for r in customers])
contacts = records("contact_", "res.partner")
retail_customers = records("retail_customer_", "res.partner")
if retail_customers:
    customer_fields = next(t["fields"] for t in tables if t["name"] == "khach_hang")
    table("khach_le", "res.partner", customer_fields,
          [[xid(r),r.ref,r.name,r.is_company,max(r.customer_rank,1),r.city,rel(r,"property_product_pricelist"),rel(r,"property_payment_term_id"),
            r.use_partner_credit_limit,r.credit_limit,",".join(xid(t) for t in r.category_id),r.phone,r.email,r.street,r.street2,r.zip,"base.vn"] for r in retail_customers])
    addresses = records("retail_address_", "res.partner")
    table("dia_chi_khach_le", "res.partner", ["id","ref","name","parent_id/id","type","is_company","phone","email","street","street2","city","zip","country_id/id"],
          [[xid(r),r.ref,r.name,rel(r,"parent_id"),r.type,r.is_company,r.phone,r.email,r.street,r.street2,r.city,r.zip,"base.vn"] for r in addresses])
    websites = env["website"].search([("bh_retail_pricelist_id", "in", pls.ids), ("bh_online_sales_enabled", "=", True)])
    table("cau_hinh_web", "website", ["id","name","bh_online_sales_enabled","bh_retail_pricelist_id/id","account_on_checkout","ecommerce_access"],
          [[r.get_external_id()[r.id],r.name,r.bh_online_sales_enabled,rel(r,"bh_retail_pricelist_id"),r.account_on_checkout,r.ecommerce_access] for r in websites])
table("nguoi_lien_he", "res.partner", ["id","ref","name","parent_id/id","type","function","is_company","phone","email","street","street2","city","zip","country_id/id"],
      [[xid(r),r.ref,r.name,rel(r,"parent_id"),r.type,r.function,r.is_company,r.phone,r.email,r.street,r.street2,r.city,r.zip,"base.vn"] for r in contacts])
staff = records("staff_", "res.partner")
table("nhan_su", "res.partner", ["id","ref","name","function","is_company","category_id/id"],
      [[xid(r),r.ref or "",r.name,r.function,r.is_company,",".join(xid(t) for t in r.category_id)] for r in staff])
users = records("user_", "res.users")
table("tai_khoan", "res.users", ["id","login","name","partner_id/id"],
      [[xid(r),r.login,r.name,rel(r,"partner_id")] for r in users])
products = records("product_variant_", "product.product")
uom_ids = {env.ref("uom.product_uom_unit").id:"uom.product_uom_unit",
           env.ref("uom.product_uom_kgm").id:"uom.product_uom_kgm",
           env.ref("uom.product_uom_litre").id:"uom.product_uom_litre"}
fields = ["id","default_code","name","categ_id/id","is_storable","uom_id/id","list_price","standard_price",
          "sale_ok","purchase_ok","invoice_policy","purchase_method","tracking","use_expiration_date","expiration_time","bh_qc_required",
          "route_ids/id","use_time","removal_time","alert_time","is_published","weight","volume","bh_material_kind","bh_unit_material_kg","bh_pieces_per_unit","bh_piece_weight_g","bh_profile_note","bh_qc_temperature_mode","uom_ids/id"]
route_ids={env.ref(key).id:key for key in ("purchase_stock.route_warehouse0_buy","mrp.route_warehouse0_manufacture","stock.route_warehouse0_mto")}
for name,prefixes in [("san_pham_thanh_pham",("FG",)),("nguyen_vat_lieu",("RM","PK")),("phu_pham",("BP",))]:
    group=products.filtered(lambda p:p.default_code.startswith(prefixes)).sorted("default_code")
    table(name,"product.product",fields,[[xid(r),r.default_code,r.name,rel(r,"categ_id"),r.is_storable,uom_ids[r.uom_id.id],
        r.list_price,r.standard_price,r.sale_ok,r.purchase_ok,r.invoice_policy,r.purchase_method,r.tracking,
        r.use_expiration_date,r.expiration_time,r.bh_qc_required,",".join(route_ids[route.id] for route in r.route_ids),
        r.use_time,r.removal_time,r.alert_time,r.is_published,r.weight,r.volume,r.bh_material_kind,r.bh_unit_material_kg,r.bh_pieces_per_unit,r.bh_piece_weight_g,r.bh_profile_note or "",r.bh_qc_temperature_mode or "",','.join(uom_ids.get(u.id,xid(u)) for u in r.uom_ids)] for r in group])
prices = records("supplier_price_", "product.supplierinfo")
table("gia_mua", "product.supplierinfo", ["id","product_tmpl_id","partner_id/id","price","delay","min_qty","currency_id"],
      [[xid(r),r.product_tmpl_id.name,rel(r,"partner_id"),r.price,r.delay,r.min_qty,r.currency_id.name] for r in prices])
centers = records("workcenter_", "mrp.workcenter")
table("trung_tam_san_xuat","mrp.workcenter",["id","code","name","costs_hour","time_efficiency"],
      [[xid(r),r.code,r.name,r.costs_hour,r.time_efficiency] for r in centers])
boms=records("bom_", "mrp.bom")
table("dinh_muc","mrp.bom",["id","product_tmpl_id","product_id/id","product_qty","type","consumption","active","bh_revision","bh_loss_min_pct","bh_loss_max_pct"],
      [[xid(r),r.product_tmpl_id.name,xid(r.product_tmpl_id.product_variant_id),r.product_qty,r.type,r.consumption,r.active,r.bh_revision or "",r.bh_loss_min_pct,r.bh_loss_max_pct] for r in boms])
lines=records("bom_line_", "mrp.bom.line")
table("chi_tiet_dinh_muc","mrp.bom.line",["id","bom_id/id","product_id/id","product_qty","product_uom_id/id"],
      [[xid(r),rel(r,"bom_id"),rel(r,"product_id"),r.product_qty,uom_ids[r.product_uom_id.id]] for r in lines])
ops=records("bom_operation_", "mrp.routing.workcenter")
table("cong_doan","mrp.routing.workcenter",["id","bom_id/id","name","workcenter_id/id","sequence","time_mode","time_cycle_manual"],
      [[xid(r),rel(r,"bom_id"),r.name,rel(r,"workcenter_id"),r.sequence,r.time_mode,r.time_cycle_manual] for r in ops])
byproducts=records("bom_byproduct_", "mrp.bom.byproduct")
table("phu_pham_dinh_muc","mrp.bom.byproduct",["id","bom_id/id","product_id/id","product_qty","product_uom_id/id"],
      [[xid(r),rel(r,"bom_id"),rel(r,"product_id"),r.product_qty,uom_ids[r.product_uom_id.id]] for r in byproducts])
rules=records("orderpoint_", "stock.warehouse.orderpoint")
table("bo_sung_hang","stock.warehouse.orderpoint",["id","product_id/id","warehouse_id/id","location_id/id","product_min_qty","product_max_qty","trigger"],
      [[xid(r),rel(r,"product_id"),rel(r,"warehouse_id"),rel(r,"location_id"),r.product_min_qty,r.product_max_qty,r.trigger] for r in rules])
table("dieu_khoan_thanh_toan","account.payment.term",["id","name"],
      [[xid(r),r.name] for r in records("payment_term_","account.payment.term")])
table("kho","stock.warehouse",["id","name","code"],
      [[xid(r),r.name,r.code] for r in records("warehouse_","stock.warehouse")])
locations=records("location_","stock.location")
table("vi_tri_kho","stock.location",["id","name","location_id/id","usage","bh_is_quarantine"],
      [[xid(r),r.name,rel(r,"location_id"),r.usage,r.bh_is_quarantine] for r in locations])
tests=records("qc_test_","qc.test")
table("bo_kiem_tra_qc","qc.test",["id","name","active"],[[xid(r),r.name,r.active] for r in tests])
questions=records("qc_question_","qc.test.question")
table("cau_hoi_qc","qc.test.question",["id","test/id","name","type","sequence","min_value","max_value","uom_id/id"],
      [[xid(r),rel(r,"test"),r.name,r.type,r.sequence,r.min_value,r.max_value,rel(r,"uom_id")] for r in questions])
answers=records("qc_answer_","qc.test.question.value")
table("dap_an_qc","qc.test.question.value",["id","test_line/id","name","ok"],
      [[xid(r),rel(r,"test_line"),r.name,r.ok] for r in answers])
expiry=records("expiry_rule_","bh.expiry.rule")
table("don_vi_tinh","uom.uom",["id","name","relative_factor","relative_uom_id/id","active"],
      [[xid(r),r.name,r.relative_factor,rel(r,'relative_uom_id'),r.active] for r in records('uom_celsius','uom.uom')|records('uom_case20','uom.uom')])
table("quy_tac_can_han","bh.expiry.rule",["id","name","categ_id/id","stage","max_remaining_pct","discount_pct","note"],
      [[xid(r),r.name,rel(r,"categ_id"),r.stage,r.max_remaining_pct,r.discount_pct,r.note or ""] for r in expiry])

# Sắp thứ tự phụ thuộc cho bảng và dòng cha/con; các ID chuẩn của Odoo là điều kiện có sẵn.
owner={row[0]:t["name"] for t in tables for row in t["rows"]}
dependencies={t["name"]:set() for t in tables}
for t in tables:
    local={row[0]:row for row in t["rows"]}
    local_deps={key:set() for key in local}
    for row in t["rows"]:
        for field,value in zip(t["fields"],row):
            if field.endswith("/id") and value:
                for ref in value.split(","):
                    if ref in owner and owner[ref]!=t["name"]:
                        dependencies[t["name"]].add(owner[ref])
                    elif ref in local and ref!=row[0]:
                        local_deps[row[0]].add(ref)
    ordered=[]
    done=set()
    while len(ordered)<len(local):
        ready=[key for key in local if key not in done and local_deps[key]<=done]
        assert ready,"Cyclic rows: "+t["name"]
        for key in ready:
            ordered.append(local[key]); done.add(key)
    t["rows"]=ordered
dependencies["gia_mua"].update(["san_pham_thanh_pham","nguyen_vat_lieu"])
ordered=[]
done=set()
while len(ordered)<len(tables):
    ready=[t for t in tables if t["name"] not in done and dependencies[t["name"]]<=done]
    assert ready,"Cyclic master tables"
    for t in ready:
        ordered.append(t);done.add(t["name"])
tables=ordered
payload={"database":env.cr.dbname,"version":"enterprise_20261208_v3" if retail_customers else "enterprise_20261206_v2","tables":tables}
out=Path(os.environ.get("BH_ENTERPRISE_EXPORT","/tmp/enterprise-master.json"))
out.write_text(json.dumps(payload,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
print("MASTER_EXPORT="+json.dumps({"file":str(out),"tables":len(tables),"rows":sum(len(t['rows']) for t in tables)}),flush=True)
env.cr.rollback()
