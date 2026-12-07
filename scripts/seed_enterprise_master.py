"""Đồng bộ master data mở rộng bằng ORM; giữ chứng từ, số dư và quyền hiện tại.

Chạy bằng Odoo shell với __file__ đúng và seed_data.py ở cùng thư mục.
BH_ENTERPRISE_DB phải trùng database đích; mặc định là bản diễn tập.
"""
import json
import os
from pathlib import Path

from odoo import Command

target = os.environ.get("BH_ENTERPRISE_DB", "bh_enterprise_stage_20261206")
assert target == "baohan" or target.startswith("bh_enterprise_stage_"), "Unexpected database"
assert env.cr.dbname == target, "Wrong database"
data = {"__file__": str(Path(__file__).with_name("seed_data.py"))}
os.environ["BH_MASTER_SCOPE"] = "enterprise"
exec(compile(Path(__file__).with_name("seed_data.py").read_text(encoding="utf-8"), "seed_data.py", "exec"), data)
env = env(context={**env.context, "tracking_disable": True, "mail_create_nolog": True,
                   "mail_notify_force_send": False, "mail_auto_subscribe_no_notify": True})
created = {}


def bind(key, rec):
    assert len(rec) == 1, key
    row = env["ir.model.data"].search([("module", "=", "bh_enterprise"), ("name", "=", key)])
    values = {"module": "bh_enterprise", "name": key, "model": rec._name, "res_id": rec.id, "noupdate": True}
    if row:
        assert row.model == rec._name and row.res_id == rec.id, "External ID conflict: " + key
    else:
        env["ir.model.data"].create(values)
    return rec


def upsert(model, key, domain, values, update=True):
    rec = env[model].with_context(active_test=False).search(domain)
    assert len(rec) <= 1, "Ambiguous master key: " + key
    if not rec:
        rec = env[model].create(values)
        created[model] = created.get(model, 0) + 1
    elif update:
        rec.write(values)
    return bind(key, rec)


company = env.company
# Bộ liên hệ mô phỏng local: không kích hoạt kênh gửi thông báo ra ngoài.
company.write({"stock_text_confirmation":False,"stock_move_email_validation":False})
wh = env["stock.warehouse"].search([("company_id", "=", company.id)])
assert len(wh) == 1
bind("warehouse_BH", wh)
bind("location_stock", wh.lot_stock_id)
bind("location_view", wh.view_location_id)
bind("location_production", wh.pbm_loc_id)
for i, name in enumerate(data["LOCATIONS"], 1):
    rec = env["stock.location"].search([("name", "=", name), ("usage", "=", "internal"),
                                       ("location_id", "in", [wh.view_location_id.id, wh.lot_stock_id.id])])
    assert len(rec) == 1
    bind("location_" + str(i), rec)
vn = env.ref("base.vn")
unit = env.ref("uom.product_uom_unit")
uoms = {"Đơn vị": unit, "kg": env.ref("uom.product_uom_kgm"), "L": env.ref("uom.product_uom_litre")}
precision=env['decimal.precision'].search([('name','=','Product Unit')])
assert len(precision)==1
precision.digits=6
env['decimal.precision'].search([('name','in',['Stock Weight','Volume'])]).write({'digits':6})
for name, rec in uoms.items():
    bind({"Đơn vị": "uom_unit", "kg": "uom_kg", "L": "uom_litre"}[name], rec)
celsius=upsert("uom.uom","uom_celsius",[("name","=","°C")],
    {"name":"°C","relative_factor":1,"active":True})
assert not celsius.relative_uom_id, "Celsius must have its own measurement family"
case20=upsert('uom.uom','uom_case20',[('name','=','Thùng 20')],
    {'name':'Thùng 20','relative_factor':20,'relative_uom_id':unit.id,'active':True})
categories = {}
for name, parent, location, fefo in data["CATEGORIES"]:
    rec = env["product.category"].search([("name", "=", name)])
    assert len(rec) == 1, "Base category missing/ambiguous: " + name
    categories[name] = bind("category_" + str(data["CATEGORIES"].index((name,parent,location,fefo)) + 1), rec)

for login, name, job, _groups in data["USERS"]:
    user = env["res.users"].with_context(active_test=False).search([("login", "=", login)])
    assert len(user) == 1 and user.active, login
    user.name = name
    user.partner_id.function = job
    bind("user_" + login.split("@")[0], user)
    bind("staff_" + login.split("@")[0], user.partner_id)
staff_tag = upsert("res.partner.category", "staff_tag", [("name", "=", "Nhân sự Bảo Hân")], {"name": "Nhân sự Bảo Hân"})
for login, *_ in data["USERS"]:
    env["res.users"].search([("login", "=", login)]).partner_id.category_id |= staff_tag
for ref, name, job in data["STAFF_CONTACTS"]:
    upsert("res.partner", "staff_" + ref, [("ref", "=", ref)],
           {"name": name, "ref": ref, "is_company": False, "function": job,
            "category_id": [Command.link(staff_tag.id)], "country_id": vn.id})

pricelists = {}
for i, (name, discount) in enumerate(data["PRICELISTS"], 1):
    pl = env["product.pricelist"].search([("name", "=", name)])
    assert len(pl) == 1
    pricelists[name] = bind("pricelist_" + str(i), pl)
    for j, line in enumerate(pl.item_ids.sorted("id"), 1):
        bind("pricelist_item_" + str(i) + "_" + str(j), line)
route_tags = []
for i, name in enumerate(data["ROUTES"], 1):
    tag = env["res.partner.category"].search([("name", "=", name)])
    assert len(tag) == 1
    route_tags.append(bind("route_" + str(i), tag))
cash_tag = env["res.partner.category"].search([("name", "=", "Trả tiền mặt cho tài xế")])
bind("cash_delivery_tag", cash_tag)
terms = {"30": env.ref("account.account_payment_term_30days"), "immediate": env.ref("account.account_payment_term_immediate")}
for key, term in terms.items():
    bind("payment_term_" + key, term)

partners = {}
for code, name in data["VENDORS"]:
    old = env["res.partner"].search([("ref", "=", code)])
    vals = {"name": name, "ref": code, "is_company": True, "supplier_rank": max(old.supplier_rank, 1),
            "country_id": vn.id, "city": "TP. Hồ Chí Minh",
            "property_supplier_payment_term_id": terms["immediate" if code == "NCC04" else "30"].id}
    partners[code] = upsert("res.partner", "vendor_" + code, [("ref", "=", code)], vals)
for code, name, pl, term, limit, route, cash in data["CUSTOMERS"]:
    old = env["res.partner"].search([("ref", "=", code)])
    vals = {"name": name, "ref": code, "is_company": True, "customer_rank": max(old.customer_rank, 1),
            "country_id": vn.id, "city": "TP. Hồ Chí Minh", "property_product_pricelist": pricelists[pl].id,
            "property_payment_term_id": terms[term].id, "use_partner_credit_limit": bool(limit), "credit_limit": limit,
            "category_id": [Command.set([route_tags[route].id] + ([cash_tag.id] if cash else []))]}
    if not old:
        vals["user_id"] = env["res.users"].search([("login", "=", "kinhdoanh1@baohan.local" if pl == "Giá sỉ quán" else "kinhdoanh2@baohan.local")]).id
    partners[code] = upsert("res.partner", "customer_" + code, [("ref", "=", code)], vals)

# Liên hệ B2B riêng với công ty; không dùng tên nhân sự làm khách đang nợ.
family = ["Trần", "Nguyễn", "Lê", "Phạm", "Võ", "Đặng", "Bùi", "Hồ", "Đỗ", "Hoàng"]
given = ["Minh Anh", "Thu Hà", "Quang Huy", "Ngọc Linh", "Thanh Sơn", "Bảo Châu", "Gia Huy", "Khánh Vy"]
for i, (code, parent) in enumerate(partners.items()):
    contact_ref = "LH-" + code
    name_index = (i * 37 + 11) % 80
    name = family[name_index % len(family)] + " " + given[name_index // len(family)]
    upsert("res.partner", "contact_" + code, [("ref", "=", contact_ref)],
           {"name": name, "ref": contact_ref, "parent_id": parent.id, "type": "contact", "is_company": False,
            "function": "Phụ trách cung ứng" if code.startswith("NCC") else "Phụ trách đặt hàng"})

import unicodedata
for i,(code,parent) in enumerate(partners.items(),1):
    label=unicodedata.normalize('NFKD',parent.name.replace('Đ','D').replace('đ','d')).encode('ascii','ignore').decode().lower()
    slug='-'.join(label.split())
    address={"street":f"{10+i*2} Đường số {1+i%18}","street2":f"Khu vực giao nhận tuyến {1+(i-1)%3}",
             "city":"TP. Hồ Chí Minh","zip":"70000","country_id":vn.id,
             "bh_is_simulated":False,"bh_data_provenance":False}
    parent.write({**address,"phone":f"+84287100{i:04d}","email":f"{code.lower()}@{slug}.example"})
    contact=env['res.partner'].search([('ref','=','LH-'+code)])
    contact.write({**address,"phone":f"+8491{i:07d}","email":f"dat-hang.{code.lower()}@{slug}.example"})

products = {}
manufacture = env.ref("mrp.route_warehouse0_manufacture")
buy = env.ref("purchase_stock.route_warehouse0_buy")
mto = env.ref("stock.route_warehouse0_mto")
(manufacture | buy | mto).write({"active": True, "product_selectable": True})
for code, name, cat, price, days, web in data["FINISHED"]:
    vals = {"name": name, "default_code": code, "categ_id": categories[cat].id, "type": "consu", "is_storable": True,
            "sale_ok": True, "purchase_ok": False, "list_price": price, "uom_id": unit.id, "invoice_policy": "delivery",
            "tracking": "lot", "use_expiration_date": True, "expiration_time": days,
            "use_time": max(round(days * .1),1), "removal_time": max(round(days * .1),1),
            "alert_time": max(round(days * .35),1), "route_ids": [Command.set([manufacture.id] + ([mto.id] if data["FG_PLANNING"][code][0]=="oem" else []))],
            "bh_qc_required": True, "is_published": web}
    p = upsert("product.product", "product_variant_" + code, [("default_code", "=", code)], vals, update=False)
    # Odoo 19 delegates this field to the template; apply explicitly after variant creation.
    p.product_tmpl_id.write({"route_ids": vals["route_ids"]})
    p.uom_ids=unit|case20
    products[code] = p
    bind("product_template_" + code, p.product_tmpl_id)
    profile=data['PRODUCT_PROFILES'][code]
    p.write({"weight":profile['gross_kg'],"volume":profile['volume'],"bh_material_kind":"finished",
        "bh_pieces_per_unit":profile['pieces'],
        "bh_piece_weight_g":profile['piece_grams'],"bh_profile_note":profile['note'],"bh_qc_temperature_mode":profile['qc']})
for code, name, cat, uom, cost, days, vendor, minimum, maximum in data["RAW"]:
    vals = {"name": name, "default_code": code, "categ_id": categories[cat].id, "type": "consu", "is_storable": True,
            "sale_ok": False, "purchase_ok": True, "purchase_method": "receive", "uom_id": uoms[uom].id,
            "standard_price": cost, "tracking": "lot" if days else "none", "use_expiration_date": bool(days),
            "expiration_time": days, "alert_time": max(round(days*.25),1) if days else 0,
            "removal_time": max(round(days*.1),1) if days else 0, "use_time": max(round(days*.1),1) if days else 0,
            "route_ids": [Command.set([buy.id])], "bh_qc_required": bool(days)}
    p = upsert("product.product", "product_variant_" + code, [("default_code", "=", code)], vals, update=False)
    p.product_tmpl_id.write({"route_ids": vals["route_ids"]})
    p.uom_ids=uoms[uom]
    products[code] = p
    bind("product_template_" + code, p.product_tmpl_id)
    ordinary = p.seller_ids.filtered(lambda s: s.partner_id == partners[vendor] and not s.purchase_requisition_line_id)
    p.list_price = 0  # Nguyên liệu/bao bì không bán; tránh giá bán mặc định 1 đồng.
    net=data['RAW_NET_KG'].get(code,0)
    p.write({"bh_material_kind":"packaging" if code.startswith('PK') else "ingredient",
        "bh_unit_material_kg":net,"weight":data['PACK_WEIGHT_KG'][code] if code.startswith('PK') else (.06 if code=='RM08' else net),
        "bh_profile_note":"Khối lượng sử dụng trên đơn vị kho: trứng 50 g phần dùng/quả; sữa 1,03 kg/L; dầu 0,92 kg/L; nước cam 1,05 kg/L; chất lỏng khác 1 kg/L."})
    assert len(ordinary) <= 1
    if not ordinary:
        ordinary = env["product.supplierinfo"].create({"product_tmpl_id": p.product_tmpl_id.id, "partner_id": partners[vendor].id,
            "price": cost, "delay": data["VENDOR_LEAD_DAYS"][vendor], "currency_id": company.currency_id.id})
    bind("supplier_price_" + code, ordinary)
code, name, cat, uom, cost = data["BYPRODUCT"]
p = env["product.product"].search([("default_code", "=", code)])
assert len(p)==1
products[code] = bind("product_variant_" + code, p)
bind("product_template_" + code, p.product_tmpl_id)
p.write({"bh_material_kind":"byproduct","bh_unit_material_kg":1,"weight":1})

workcenters = {}
for code, name, cost, cap in data["WORKCENTERS"]:
    wc = env["mrp.workcenter"].search([("code", "=", code)])
    if not wc:
        wc=env['mrp.workcenter'].create({'code':code,'name':name,'costs_hour':cost,'time_efficiency':100,'company_id':company.id})
    assert len(wc)==1
    workcenters[code] = bind("workcenter_" + code, wc)
for code, qty, components, operations, byproduct in data["BOMS"]:
    bom=env.ref('bh_enterprise.bom_'+code+'_r2',raise_if_not_found=False)
    if not bom:
        old=env['mrp.bom'].search([('product_tmpl_id','=',products[code].product_tmpl_id.id),('active','=',True)])
        old.write({'active':False})
        mn,mx=data['RECIPE_LOSS_LIMITS'][code]
        bom=env['mrp.bom'].create({'product_tmpl_id':products[code].product_tmpl_id.id,
            'product_id':products[code].id,'product_qty':qty,'type':'normal','consumption':'warning',
            'bh_revision':data['RECIPE_REVISION'],'bh_loss_min_pct':mn,'bh_loss_max_pct':mx,
            'bom_line_ids':[Command.create({'product_id':products[c].id,'product_qty':q}) for c,q in components],
            'operation_ids':[Command.create({'name':n,'workcenter_id':workcenters[w].id,'time_mode':'manual',
                'time_cycle_manual':minutes,'sequence':(i+1)*10}) for i,(n,w,minutes) in enumerate(operations)],
            'byproduct_ids':[Command.create({'product_id':products['BP01'].id,'product_qty':byproduct,'product_uom_id':uoms['kg'].id})]})
        created['mrp.bom']=created.get('mrp.bom',0)+1
    actual=[(l.product_id.default_code,l.product_qty) for l in bom.bom_line_ids.sorted('id')]
    if any(abs(aq-eq)>.0000001 for (ac,aq),(ec,eq) in zip(actual,components)):
        assert not env['mrp.production'].search_count([('bom_id','=',bom.id)]), 'Used revision must not be rewritten'
        assert len(actual)==len(components) and [a[0] for a in actual]==[a[0] for a in components]
        for line,(_c,q) in zip(bom.bom_line_ids.sorted('id'),components):line.product_qty=q
        bom.byproduct_ids.product_qty=byproduct
    assert bom.active and bom.bh_mass_balance_ok,(code,bom.bh_input_net_kg,bom.bh_output_net_kg,bom.bh_loss_pct)
    bind('bom_'+code+'_r2',bom)
    for i,line in enumerate(bom.bom_line_ids.sorted('id'),1): bind('bom_line_'+code+'_r2_'+str(i),line)
    for i,op in enumerate(bom.operation_ids.sorted('sequence'),1): bind('bom_operation_'+code+'_r2_'+str(i),op)
    for i,line in enumerate(bom.byproduct_ids.sorted('id'),1): bind('bom_byproduct_'+code+'_r2_'+str(i),line)

for i, (name, questions) in enumerate(data["QC_TESTS"], 1):
    test = env["qc.test"].search([("name", "=", name)])
    assert len(test) == 1
    bind("qc_test_" + str(i), test)
    for j, question in enumerate(test.test_lines.sorted("sequence"), 1):
        bind("qc_question_" + str(i) + "_" + str(j), question)
        for k,answer in enumerate(question.ql_values.sorted("id"), 1):
            bind("qc_answer_" + str(i) + "_" + str(j) + "_" + str(k), answer)
# Đơn vị nhiệt độ độc lập, không quy đổi nhiệt độ sang số lượng hàng hóa.
for question in env['qc.test.question'].search([('type','=','quantitative')]):
    if 'Nhiệt' in question.name:
        question.uom_id=celsius
        lines=env['qc.inspection.line'].search([('test_line','=',question.id)])
        for line in lines:
            if not line.inspection_id.bh_release_hash:
                line.write({'test_uom_id':celsius.id,'uom_id':celsius.id})
cold=upsert('qc.test','qc_test_cold', [('name','=','Kiểm thành phẩm lạnh theo lô')],{'name':'Kiểm thành phẩm lạnh theo lô'})
if not cold.test_lines:
    for i,(name,typ,mn,mx) in enumerate([('Nhiệt độ thành phẩm lạnh (°C)','quantitative',0,5),
        ('Bao bì, cảm quan đạt','qualitative',0,0),('Khối lượng và nhãn lô đúng quy cách','qualitative',0,0)]):
        q=env['qc.test.question'].create({'test':cold.id,'name':name,'type':typ,'sequence':i,
            'min_value':mn,'max_value':mx,'uom_id':celsius.id if typ=='quantitative' else False,
            'ql_values':[Command.create({'name':'Đạt','ok':True}),Command.create({'name':'Không đạt','ok':False})] if typ=='qualitative' else []})
for j,q in enumerate(cold.test_lines.sorted('sequence'),1):
    bind('qc_question_cold_'+str(j),q)
    for k,a in enumerate(q.ql_values.sorted('id'),1):bind('qc_answer_cold_'+str(j)+'_'+str(k),a)

frozen=upsert('qc.test','qc_test_frozen', [('name','=','Kiểm thành phẩm cấp đông theo lô')],{'name':'Kiểm thành phẩm cấp đông theo lô'})
if not frozen.test_lines:
    for i,(name,typ,mn,mx) in enumerate([
        ('Nhiệt độ tâm ghi nhận sau nướng (°C)','quantitative',92,99),
        ('Nhiệt độ tâm ghi nhận sau cấp đông (°C)','quantitative',-25,-18),
        ('Bao bì, cảm quan đạt','qualitative',0,0),
        ('Khối lượng và nhãn lô đúng quy cách','qualitative',0,0)]):
        env['qc.test.question'].create({'test':frozen.id,'name':name,'type':typ,'sequence':i,
            'min_value':mn,'max_value':mx,'uom_id':celsius.id if typ=='quantitative' else False,
            'ql_values':[Command.create({'name':'Đạt','ok':True}),Command.create({'name':'Không đạt','ok':False})] if typ=='qualitative' else []})
for j,q in enumerate(frozen.test_lines.sorted('sequence'),1):
    if q.type=='quantitative' and 'cấp đông' in q.name:
        q.write({'min_value':-25,'max_value':-18})
    bind('qc_question_frozen_'+str(j),q)
    for k,a in enumerate(q.ql_values.sorted('id'),1):bind('qc_answer_frozen_'+str(j)+'_'+str(k),a)

for i, rule in enumerate(env["bh.expiry.rule"].search([], order="id"), 1):
    bind("expiry_rule_" + str(i), rule)

# Quy tắc lâu dài phải có người sở hữu nghiệp vụ; Odoo dọn quy tắc manual do superuser tạo.
director = env["res.users"].search([("login", "=", "giamdoc@baohan.local")])
planning = [(r[0],r[-2],r[-1]) for r in data["RAW"]]
planning += [(c,mn,mx) for c,(kind,mn,mx) in data["FG_PLANNING"].items() if kind != "oem"]
for code,minimum,maximum in planning:
    op = env["stock.warehouse.orderpoint"].search([("product_id", "=", products[code].id), ("warehouse_id", "=", wh.id)])
    assert len(op)<=1
    if not op:
        op = env["stock.warehouse.orderpoint"].with_user(director).create({"product_id": products[code].id,
            "warehouse_id": wh.id, "location_id": wh.lot_stock_id.id, "product_min_qty": minimum,
            "product_max_qty": maximum, "trigger": "manual"})
    bind("orderpoint_" + code, op)

result = {"database": target, "version": data["DATASET_VERSION"], "created": created,
          "products": len(products), "customers": len(data["CUSTOMERS"]), "vendors": len(data["VENDORS"]),
          "staff": len(data["USERS"])+len(data["STAFF_CONTACTS"]), "business_contacts": len(partners),
          "boms": len(data["BOMS"]), "orderpoints": len(planning)}
env["ir.config_parameter"].sudo().set_param("bh_enterprise.master_version", data["DATASET_VERSION"])
provenance_view=env.ref('bh_process_control.partner_business_provenance',raise_if_not_found=False)
if provenance_view:
    provenance_view.active=False
env.cr.commit()
print("ENTERPRISE_MASTER=" + json.dumps(result, ensure_ascii=False), flush=True)
