"""Audit CSV thực tế qua schema, preview, export_data và importer gốc; luôn rollback."""
import copy
import csv
import hashlib
import io
import json
import os
from pathlib import Path

assert env.cr.dbname == "baohan" or env.cr.dbname.startswith("bh_enterprise_stage_")
root=Path(os.environ.get("BH_CSV_AUDIT_ROOT","/tmp/bh-csv-audit"))
manifest=json.loads((root/"master_data_manifest.json").read_text(encoding="utf-8"))
base_env=env
env=env(context={**env.context,"lang":"vi_VN","tracking_disable":True,"mail_create_nolog":True,
                 "mail_notify_force_send":False,"mail_auto_subscribe_no_notify":True})
report={"database":env.cr.dbname,"odoo_version":__import__('odoo').release.version,"tables":[],"bom":{},"rolled_back":False}
tree_cache={}


def field_path(model,path):
    parts=path.split("/"); result=[]
    for i,name in enumerate(parts):
        if name=="id":
            result.append({"model":model,"name":"id","type":"external_id"});break
        f=env[model]._fields.get(name)
        if not f:
            return None
        item={"model":model,"name":name,"type":f.type,"required":f.required,"readonly":f.readonly,
              "compute":bool(f.compute),"inverse":bool(f.inverse),"related":f.related,"relation":f.comodel_name if f.relational else None}
        result.append(item)
        if i<len(parts)-1:
            if not f.relational:return None
            model=f.comodel_name
    return result


def in_tree(tree,path):
    nodes=tree
    for name in path.split("/"):
        match=next((x for x in nodes if x["name"]==name),None)
        if match is None:return False
        nodes=match.get("fields",[])
    return True


try:
    # Do not invoke any outbound integration while testing imports.
    env["base.automation"].with_context(active_test=False).search([
        ("action_server_ids.state","=","webhook")]).write({"active":False})
    for spec in manifest["tables"]:
        raw=(root/spec["file"]).read_bytes()
        matrix=list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        headers,rows=matrix[0],matrix[1:]
        model=env[spec["model"]]
        wizard=env["base_import.import"].create({"res_model":model._name,"file":raw,
            "file_name":spec["file"],"file_type":"text/csv"})
        if model._name not in tree_cache:tree_cache[model._name]=wizard.get_fields_tree(model._name)
        tree=tree_cache[model._name]
        options={"encoding":"utf-8-sig","separator":",","quoting":'"',"has_headers":True,
                 "advanced":True,"keep_matches":False,"skip":0,"float_thousand_separator":",",
                 "float_decimal_separator":".","date_format":"%Y-%m-%d"}
        preview=wizard.parse_preview(copy.deepcopy(options),count=5)
        matches=preview.get("matches",{})
        cols=[]
        for index,header in enumerate(headers):
            path=field_path(model._name,header)
            match=matches.get(index,matches.get(str(index)))
            cols.append({"header":header,"path":path,"ui_importable":in_tree(tree,header),
                         "automapped_to":"/".join(match) if isinstance(match,list) else match})
        refs=[];bad_refs=[];plain_relations=[]
        for ci,header in enumerate(headers):
            path=field_path(model._name,header)
            if not path:continue
            if header.endswith("/id"):
                relation=path[-1]["model"]
                values={s for row in rows for s in row[ci].split(",") if s}
                for key in sorted(values):
                    record=env.ref(key,raise_if_not_found=False)
                    if not record or record._name!=relation:bad_refs.append({"field":header,"id":key,"expected_model":relation})
                refs.append({"field":header,"distinct_ids":len(values),"expected_model":relation})
            elif path[-1]["type"]=="many2one":
                relation=path[-1]["relation"]; name_field=env[relation]._rec_name
                values={row[ci] for row in rows if row[ci]}
                ambiguous=[]
                for value in sorted(values):
                    found=env[relation].with_context(active_test=False).search([(name_field,"=",value)])
                    if len(found)!=1:ambiguous.append({"value":value,"matches":len(found)})
                plain_relations.append({"field":header,"relation":relation,"values":len(values),"ambiguous":ambiguous})
        required=model.fields_get(attributes=["required","readonly","type"])
        required_names=[k for k,v in required.items() if v.get("required") and not v.get("readonly")]
        defaults=model.default_get(required_names)
        missing=[k for k in required_names if k not in {h.split('/')[0] for h in headers}
                 and not defaults.get(k) and not model._fields[k].compute and not model._fields[k].related]
        # Native Odoo export on the exact IDs; any generated export IDs are rolled back too.
        ids=[]
        for row in rows:
            rec=env.ref(row[0],raise_if_not_found=False)
            assert rec and rec._name==model._name,(spec["file"],row[0])
            ids.append(rec.id)
        exported=model.browse(ids).with_context(import_compat=True).export_data(headers)["datas"]
        field_schemas=model.fields_get(attributes=["string","type","readonly","required","relation","exportable","store","selection"])
        try:
            result=wizard.execute_import(headers,headers,copy.deepcopy(options),dryrun=True)
            messages=result.get("messages",[])
            errors=[m for m in messages if m.get("type")=="error"]
            imported_count=len(result.get("ids",[]))
        except Exception as exc:
            errors=[{"type":"exception","message":str(exc)}];messages=errors;imported_count=0
        entry={"file":spec["file"],"model":model._name,"rows":len(rows),"columns":cols,
               "hash_matches_manifest":hashlib.sha256(raw).hexdigest()==spec["sha256"],
               "bom_utf8":raw.startswith(b'\xef\xbb\xbf'),"rectangular":all(len(r)==len(headers) for r in rows),
               "duplicate_headers":len(set(headers))!=len(headers),"references":refs,"bad_references":bad_refs,
               "name_relations":plain_relations,"required_without_column_or_default":missing,
               "preview_error":preview.get("error"),"native_import_errors":errors,"native_import_messages":messages,
               "native_imported_rows":imported_count,"native_exported_rows":len(exported),
               "native_export_shape_matches":len(exported)==len(rows) and all(len(r)==len(headers) for r in exported),
               "model_schema":field_schemas}
        report["tables"].append(entry)
        print("CSV_AUDIT="+json.dumps({"file":spec["file"],"rows":len(rows),"columns":len(headers),
            "ui_unavailable":[c["header"] for c in cols if not c["ui_importable"]],
            "mapping_mismatches":[{"header":c["header"],"mapped":c["automapped_to"]} for c in cols if c["automapped_to"]!=c["header"]],
            "errors":errors,"loaded":imported_count},ensure_ascii=False),flush=True)

    products=env["product.product"].search([("default_code","=like","FG%")],order="default_code")
    recipes=[];used=set()
    for product in products:
        boms=env["mrp.bom"].search([("product_tmpl_id","=",product.product_tmpl_id.id),("active","=",True)])
        ingredients=[];package=[]
        for bom in boms:
            for line in bom.bom_line_ids:
                item={"code":line.product_id.default_code,"name":line.product_id.name,"qty":line.product_qty,
                      "uom":line.product_uom_id.name,"purchase_ok":line.product_id.purchase_ok,
                      "supplier_count":len(line.product_id.seller_ids),"active":line.product_id.active}
                used.add(line.product_id.default_code)
                (package if line.product_id.default_code.startswith('PK') else ingredients).append(item)
        recipes.append({"code":product.default_code,"name":product.name,"boms":len(boms),
            "mass_balance_ok":bool(boms) and all(boms.mapped('bh_mass_balance_ok')),
            "input_net_kg":boms[:1].bh_input_net_kg,"output_net_kg":boms[:1].bh_output_net_kg,
            "loss_pct":boms[:1].bh_loss_pct,
            "batch_qty":boms[:1].product_qty,"uom":product.uom_id.name,"ingredients":ingredients,"packaging":package,
            "operations":[{"name":o.name,"workcenter":o.workcenter_id.name,"minutes":o.time_cycle_manual} for o in boms.operation_ids],
            "tracking":product.tracking,"expiration_days":product.expiration_time})
    raw=env["product.product"].search([("default_code","=like","RM%")],order="default_code")
    packs=env["product.product"].search([("default_code","=like","PK%")],order="default_code")
    report["bom"]={"finished_count":len(products),"raw_count":len(raw),"packaging_count":len(packs),"recipes":recipes,
        "unused_raw_codes":[r.default_code for r in raw if r.default_code not in used],
        "unused_packaging_codes":[p.default_code for p in packs if p.default_code not in used],
        "raw_catalog":[{"code":r.default_code,"name":r.name,"uom":r.uom_id.name,"tracking":r.tracking,
                        "expiry":r.use_expiration_date,"qc_required":r.bh_qc_required,
                        "qc_scope":"receipt" if r.tracking=='none' else "lot","suppliers":len(r.seller_ids)} for r in raw]}
    contacts=env["res.partner"].search([("ref","=like","LH-%")])
    companies=env["res.partner"].search(["|",("ref","=like","KH%"),("ref","=like","NCC%")])
    report["business_field_completeness"]={
        "finished_weight_zero":products.filtered(lambda p:not p.weight).mapped("default_code"),
        "finished_volume_zero":products.filtered(lambda p:not p.volume).mapped("default_code"),
        "contacts_phone_empty":len(contacts.filtered(lambda p:not p.phone)),
        "contacts_email_empty":len(contacts.filtered(lambda p:not p.email)),
        "companies_street_empty":len(companies.filtered(lambda p:not p.street)),
        "qc_quantitative_units":[{"question":q.name,"unit":q.uom_id.name,"min":q.min_value,"max":q.max_value}
            for q in env["qc.test.question"].search([("type","=","quantitative")])]}
    mass_issues=[r for r in recipes if r['boms']!=1 or not r['mass_balance_ok']]
    report["bom"]["mass_balance_review"]=mass_issues
finally:
    base_env.cr.rollback()
    report["rolled_back"]=True
    report["summary"]={"tables":len(report["tables"]),"expected_tables":len(manifest["tables"]),
        "unique_models":len({t["model"] for t in report["tables"]}),
        "column_occurrences":sum(len(t["columns"]) for t in report["tables"]),
        "rows":sum(t["rows"] for t in report["tables"]),"native_import_error_tables":[t["file"] for t in report["tables"] if t["native_import_errors"]],
        "all_field_paths_exist":all(c["path"] is not None for t in report["tables"] for c in t["columns"]),
        "all_auto_mappings_exact":all(c["header"]==c["automapped_to"] for t in report["tables"] for c in t["columns"]),
        "all_external_ids_resolve":not any(t["bad_references"] for t in report["tables"]),
        "native_exports_all_shape_valid":all(t["native_export_shape_matches"] for t in report["tables"]),
        "ui_unavailable_columns":[{"file":t["file"],"header":c["header"]} for t in report["tables"] for c in t["columns"] if not c["ui_importable"]]}
    (root/"audit-result.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
    print("CSV_AUDIT_SUMMARY="+json.dumps(report["summary"],ensure_ascii=False),flush=True)

assert report['summary']['tables']==report['summary']['expected_tables']
assert not report['summary']['native_import_error_tables']
assert not report['summary']['ui_unavailable_columns']
assert all(report['summary'][key] for key in ('all_field_paths_exist','all_auto_mappings_exact',
    'all_external_ids_resolve','native_exports_all_shape_valid'))
assert all(t['hash_matches_manifest'] and t['bom_utf8'] and t['rectangular'] and not t['duplicate_headers']
           and not t['preview_error'] and t['native_imported_rows']==t['rows']
           and not any(r['ambiguous'] for r in t['name_relations']) for t in report['tables'])
assert report['bom']['finished_count']==30 and report['bom']['raw_count']==45 and report['bom']['packaging_count']==15
assert not report['bom']['mass_balance_review']
assert not report['bom']['unused_raw_codes'] and not report['bom']['unused_packaging_codes']
completeness=report['business_field_completeness']
assert not any(completeness[key] for key in ('finished_weight_zero','finished_volume_zero',
    'contacts_phone_empty','contacts_email_empty','companies_street_empty'))
