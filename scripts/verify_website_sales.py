"""Read-only model checks, run in Odoo shell on stage or baohan."""
import json

website = env["website"].search([("bh_online_sales_enabled", "=", True)], limit=1)
assert website and website.ecommerce_access == "everyone" and website.account_on_checkout == "optional"
retail = website.bh_retail_pricelist_id
wholesale = env["product.pricelist"].search([("name", "=", "Giá sỉ quán")])
assert len(wholesale) == 1
products = env["product.product"].search([("bh_material_kind", "=", "finished"), ("sale_ok", "=", True)])
assert len(products) == 30
for product in products:
    public_price = retail._get_product_price(product, 1)
    base_price = wholesale._get_product_price(product, 1)
    assert retail.currency_id.compare_amounts(public_price, base_price * 1.10) == 0
    for pl in env["product.pricelist"].search([("bh_wholesale_only", "=", True)]):
        assert retail.currency_id.compare_amounts(public_price, pl._get_product_price(product, 1)) > 0
assert website.with_user(website.user_id)._bh_customer_pricelist() == retail
customers = env["res.partner"].search([("ref", "=like", "KH%"), ("is_company", "=", True)])
assert len(customers) == 60 and all(customers.mapped("bh_wholesale_approved"))
client = env.ref("bh_website_sales.forms_intake_client")
assert client.scope_lead and not client.partner_id and not (client.scope_stock or client.scope_order or client.scope_debt)
assert not client.user_id.has_group("bh_website_sales.group_wholesale_reviewer")
result = {"database": env.cr.dbname, "products_checked": len(products), "retail_markup_percent": 10,
    "existing_customers_approved": len(customers), "public_gets_retail": True,
    "intake_scope_isolated": True, "service_cannot_approve": True,
    "registration_form_configured": bool(website.bh_wholesale_registration_url),
    "crm_action_id": env.ref("bh_website_sales.wholesale_leads_action").id}
env.cr.rollback()
print("ONLINE_VERIFIED=" + json.dumps(result))
