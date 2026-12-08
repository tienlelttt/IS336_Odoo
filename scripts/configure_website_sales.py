"""Run in Odoo shell after installing bh_website_sales. Never rebuild a database.

BH_ONLINE_TARGET_DB must name baohan or the dedicated rehearsal database.
BH_ONLINE_PRIVATE_DIR is an explicit private mount for the connector .env file.
Only config/master entitlements change; posted documents are left untouched.
"""
import json
import os
from pathlib import Path

from odoo.addons.bh_website_sales.models.policy import Partner

target = os.environ.get("BH_ONLINE_TARGET_DB", "baohan")
assert env.cr.dbname == target and (target == "baohan" or target.startswith("bh_online_stage_"))
website = env["website"].search([("company_id", "=", env.company.id)], limit=1)
assert website
wholesale = env["product.pricelist"].search([("name", "in", [
    "Giá sỉ quán", "Giá siêu thị - bếp ăn", "Giá OEM theo hợp đồng"])])
assert len(wholesale) == 3
wholesale.write({"bh_wholesale_only": True, "selectable": False, "website_id": website.id})
base_wholesale = wholesale.filtered(lambda p: p.name == "Giá sỉ quán")
assert len(base_wholesale) == 1
retail = env.ref("bh_website_sales.retail_online_pricelist", raise_if_not_found=False)
if not retail:
    retail = env["product.pricelist"].create({"name": "Giá bán lẻ online", "currency_id": env.company.currency_id.id,
        "website_id": website.id, "company_id": env.company.id, "sequence": 1, "selectable": False,
        "item_ids": [(0, 0, {"applied_on": "3_global", "compute_price": "formula", "base": "pricelist",
            "base_pricelist_id": base_wholesale.id, "price_discount": -10})]})
    env["ir.model.data"].create({"module": "bh_website_sales", "name": "retail_online_pricelist",
                                "model": "product.pricelist", "res_id": retail.id, "noupdate": True})
assert len(retail.item_ids) == 1 and retail.item_ids.base_pricelist_id == base_wholesale
# Odoo 19 stores formula discounts in percentage points, not fractional ratios.
if retail.item_ids.price_discount != -10:
    retail.item_ids.write({"price_discount": -10})
assert retail.item_ids.price_discount == -10
website.write({"bh_online_sales_enabled": True, "bh_retail_pricelist_id": retail.id,
               "account_on_checkout": "optional", "auth_signup_uninvited": "b2c", "ecommerce_access": "everyone"})
for pl in wholesale:
    website._bh_validate_price_gap(pl)
reviewers = env["res.users"].search([("login", "in", ["kinhdoanh1@baohan.local", "kinhdoanh2@baohan.local", "giamdoc@baohan.local"])])
assert len(reviewers) == 3
reviewers.write({"group_ids": [(4, env.ref("bh_website_sales.group_wholesale_reviewer").id)]})
reviewer = reviewers.filtered(lambda u: u.login == "giamdoc@baohan.local")
existing = env["res.partner"].search([("ref", "=like", "KH%"), ("is_company", "=", True)])
assert len(existing) == 60
marked = 0
immediate = env.ref("account.account_payment_term_immediate")
for partner in existing:
    assert partner.property_product_pricelist in wholesale
    if not partner.bh_wholesale_approved:
        # Existing trading customers retain their exact prices, terms and limits.
        # This is an explicit migration of the verified KH master, never of incoming leads.
        super(Partner, partner).write({"bh_wholesale_approved": True,
            "bh_wholesale_credit_allowed": bool(partner.property_payment_term_id != immediate
                and partner.use_partner_credit_limit and partner.credit_limit > 0),
            "bh_wholesale_approved_by": reviewer.id, "bh_wholesale_approved_at": __import__('odoo').fields.Datetime.now()})
        marked += 1
service = env["res.users"].with_context(no_reset_password=True).search([("login", "=", "intake.service@baohan.local")])
if not service:
    service = env["res.users"].with_context(no_reset_password=True, mail_create_nolog=True).create({
        "name": "Dịch vụ tiếp nhận Google Forms", "login": "intake.service@baohan.local",
        "company_id": env.company.id, "company_ids": [(6, 0, [env.company.id])],
        "group_ids": [(6, 0, [env.ref("sales_team.group_sale_salesman").id])]})
assert not service.has_group("bh_website_sales.group_wholesale_reviewer")
client = env.ref("bh_website_sales.forms_intake_client", raise_if_not_found=False)
if not client:
    client = env["bh.api.client"].create({"name": "Google Forms — Tiếp nhận khách sỉ", "user_id": service.id,
        "scope_stock": False, "scope_order": False, "scope_debt": False, "scope_lead": True, "rate_limit": 60})
    env["ir.model.data"].create({"module": "bh_website_sales", "name": "forms_intake_client",
                                "model": "bh.api.client", "res_id": client.id, "noupdate": True})
private_dir = os.environ.get("BH_ONLINE_PRIVATE_DIR")
if private_dir:
    destination = Path(private_dir) / ".env"
    if not destination.exists():
        token = env["bh.api.token.wizard"].browse(client.action_generate_token()["res_id"]).token
        destination.write_text("BH_ODOO_URL=http://127.0.0.1:8069\nBH_ODOO_TOKEN=" + token
            + "\nBH_GOOGLE_BRIDGE_URL=\nBH_FORMS_SECRET=\nBH_SYNC_PORT=8075\nBH_SYNC_SECONDS=30\n", encoding="utf-8")
        destination.chmod(0o600)
env.cr.commit()
print("ONLINE_CONFIG=" + json.dumps({"database": target, "retail": retail.id,
    "retail_markup_percent": 10, "wholesale_pricelists": wholesale.ids,
    "existing_customers_migrated": marked, "reviewers": reviewers.ids, "api_client": client.id,
    "api_service_user": service.id, "secrets_printed": False}))
