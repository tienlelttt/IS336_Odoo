"""Kiểm tra master data và thử import toàn bộ bảng trong transaction rollback."""
import json
import os
from pathlib import Path

assert env.cr.dbname == "baohan" or env.cr.dbname.startswith("bh_enterprise_stage_")
payload=json.loads(Path("/tmp/enterprise-master.json").read_text(encoding="utf-8"))
data={"__file__":str(Path(__file__).with_name("seed_data.py"))}
os.environ["BH_MASTER_SCOPE"]="enterprise"
exec(compile(Path(__file__).with_name("seed_data.py").read_text(encoding="utf-8"),"seed_data.py","exec"),data)
checks=[]
for prefix, expected in [("FG",30),("RM",45),("PK",15),("BP",1)]:
    records=env["product.product"].with_context(active_test=False).search([("default_code","=like",prefix+"%")])
    assert len(records)==expected and len(set(records.mapped("default_code")))==expected, prefix
    assert all(records.mapped("active"))
    checks.append(prefix+"_count_unique_active")
for prefix,expected in [("KH",60),("NCC",20)]:
    records=env["res.partner"].search([("ref","=like",prefix+"%")])
    assert len(records)==expected and len(set(records.mapped("ref")))==expected
    assert not any("mẫu" in n.lower() for n in records.mapped("name"))
    checks.append(prefix+"_count_unique_names")
for login,name,job,groups in data["USERS"]:
    user=env["res.users"].search([("login","=",login)])
    assert len(user)==1 and user.name==name
    assert all(user.has_group(g) for g in groups), login
checks.append("eight_users_names_and_roles")
assert env["res.partner"].search_count([("ref","=like","LH-%")])==80
contacts=env["res.partner"].search([("ref","=like","LH-%")])
assert len(set(contacts.mapped("name")))==80 and all(contacts.mapped("parent_id"))
checks.append("eighty_linked_business_contacts")
for code,qty,components,operations,byp in data["BOMS"]:
    product=env["product.product"].search([("default_code","=",code)])
    bom=env["mrp.bom"].search([("product_tmpl_id","=",product.product_tmpl_id.id),("active","=",True)])
    assert len(bom)==1 and bom.product_qty==qty, code
    actual=sorted((l.product_id.default_code,round(l.product_qty,6)) for l in bom.bom_line_ids)
    expected=sorted((c,round(q,6)) for c,q in components)
    assert actual==expected, (code,actual,expected)
    assert len(bom.operation_ids)==len(operations), code
checks.append("thirty_recipes_components_operations")
for code,profile in data['PRODUCT_PROFILES'].items():
    product=env['product.product'].search([('default_code','=',code)])
    bom=env['mrp.bom'].search([('product_tmpl_id','=',product.product_tmpl_id.id),('active','=',True)])
    assert bom.bh_revision==data['RECIPE_REVISION'] and bom.bh_mass_balance_ok,code
    assert abs(product.bh_net_weight_kg-profile['net_kg'])<.00001 and product.weight>=product.bh_net_weight_kg and product.volume>0,code
    assert product.bh_qc_temperature_mode==profile['qc'],code
checks.append('thirty_physical_profiles_and_mass_balances')
unit=env.ref('uom.product_uom_unit')
case=env.ref('bh_enterprise.uom_case20')
assert abs(case._compute_quantity(1,unit)-20)<.000001
assert abs(unit._compute_quantity(20,case)-1)<.000001
assert all(abs(u.rounding-.000001)<1e-12 for u in case|unit|env.ref('uom.product_uom_kgm')|env.ref('uom.product_uom_litre'))
for code in data['PRODUCT_PROFILES']:
    product=env['product.product'].search([('default_code','=',code)])
    assert product.uom_id==unit and set(product.uom_ids.ids)==set((unit|case).ids),code
checks.append('unit_and_case_twenty_bidirectional_conversion')
parties=env['res.partner'].search(['|',('ref','=like','LH-%'),'|',('ref','=like','KH%'),('ref','=like','NCC%')])
assert len(parties)==160 and all(p.phone and p.email and p.street and p.country_id for p in parties)
assert not any(p.bh_is_simulated or p.bh_data_provenance for p in parties)
assert all(p.email.endswith('.example') for p in parties)
checks.append('one_hundred_sixty_contacts_complete')
celsius=env.ref('bh_enterprise.uom_celsius')
assert not celsius.relative_uom_id
assert all(q.uom_id==celsius for q in env['qc.test.question'].search([('type','=','quantitative')]) if 'Nhiệt' in q.name)
checks.append('temperature_measurement_family_correct')

manufacture=env.ref("mrp.route_warehouse0_manufacture")
buy=env.ref("purchase_stock.route_warehouse0_buy")
mto=env.ref("stock.route_warehouse0_mto")
assert all(r.active and r.product_selectable for r in manufacture|buy|mto)
for code,*_ in data["FINISHED"]:
    product=env["product.product"].search([("default_code","=",code)])
    assert manufacture in product.product_tmpl_id.route_ids,code
    if data["FG_PLANNING"][code][0]=="oem":
        assert mto in product.product_tmpl_id.route_ids,code
for code,*_ in data["RAW"]:
    product=env["product.product"].search([("default_code","=",code)])
    assert buy in product.product_tmpl_id.route_ids,code
checks.append("ninety_procurement_routes_and_oem_mto")
for row in data["RAW"]:
    code,name,cat,uom,price,days,vendor,mn,mx=row
    product=env["product.product"].search([("default_code","=",code)])
    assert product.list_price==0 and not product.sale_ok, code
    assert product.seller_ids.filtered(lambda s:s.partner_id.ref==vendor), code
    op=env["stock.warehouse.orderpoint"].search([("product_id","=",product.id)])
    assert len(op)==1 and op.product_min_qty==mn and op.product_max_qty==mx, code
    assert op.create_uid.login=="giamdoc@baohan.local", code
checks.append("sixty_supplier_and_permanent_replenishment_rules")
assert env["stock.warehouse.orderpoint"].search_count([])==89
checks.append("eighty_nine_replenishment_rules")
stats={model:env[model].with_context(active_test=False).search_count([]) for model in
       ("res.partner","res.users","product.product","product.template","mrp.bom","mrp.bom.line",
        "mrp.routing.workcenter","stock.warehouse.orderpoint","product.supplierinfo","account.move","stock.picking","sale.order")}
dry_run=[]
try:
    with env.cr.savepoint():
        for table in payload["tables"]:
            # Match csv.writer exactly, including literal True/False and numeric zero.
            rows=[["" if v is None else str(v) for v in row] for row in table["rows"]]
            result=env[table["model"]].with_context(import_file=True,tracking_disable=True,
                mail_create_nolog=True,mail_notify_force_send=False).load(table["fields"],rows)
            errors=[m for m in result.get("messages",[]) if m.get("type")=="error"]
            assert not errors,(table["name"],errors)
            dry_run.append({"table":table["name"],"rows":len(rows),"loaded":len(result.get("ids",[]))})
        after={model:env[model].with_context(active_test=False).search_count([]) for model in stats}
        assert stats==after,(stats,after)
        for code,*_ in data["FINISHED"]:
            assert manufacture in env["product.product"].search([("default_code","=",code)]).route_ids,code
        for code,*_ in data["RAW"]:
            product=env["product.product"].search([("default_code","=",code)])
            assert buy in product.route_ids and not product.sale_ok and product.list_price==0,code
        checks.append("all_imports_update_without_duplicates")
        class RollbackCheck(Exception):
            pass
        raise RollbackCheck()
except Exception as exc:
    if exc.__class__.__name__!="RollbackCheck":
        raise
result={"database":env.cr.dbname,"checks":checks,"passed":len(checks),"counts":stats,
        "import_tables":len(dry_run),"import_rows":sum(r["rows"] for r in dry_run),"imports":dry_run,
        "import_operations_rolled_back":True}
env.cr.rollback()
Path("/tmp/enterprise-verification.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print("ENTERPRISE_VERIFICATION="+json.dumps(result,ensure_ascii=False),flush=True)
