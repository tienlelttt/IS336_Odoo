import json
import re
from datetime import timedelta
from urllib.parse import urlencode

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestOnlineSales(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.website = cls.env["website"].search([], limit=1)
        cls.product = cls.env["product.product"].create({"name": "Online sales test", "list_price": 100,
            "sale_ok": True, "bh_material_kind": "finished", "default_code": "BH-ONLINE-TEST"})
        cls.wholesale = cls.env["product.pricelist"].create({"name": "Wholesale test", "website_id": cls.website.id,
            "bh_wholesale_only": True})
        cls.retail = cls.env["product.pricelist"].create({"name": "Retail test", "website_id": cls.website.id,
            "item_ids": [(0, 0, {"applied_on": "3_global", "compute_price": "formula", "base": "pricelist",
                "base_pricelist_id": cls.wholesale.id, "price_discount": -10})]})
        cls.website.write({"bh_online_sales_enabled": True, "bh_retail_pricelist_id": cls.retail.id})
        cls.immediate = cls.env.ref("account.account_payment_term_immediate")
        cls.term30 = cls.env.ref("account.account_payment_term_30days")
        cls.reviewer = cls.env["res.users"].with_context(no_reset_password=True).create({"name": "Reviewer test",
            "login": "online-reviewer-test", "group_ids": [(6, 0, [cls.env.ref("bh_website_sales.group_wholesale_reviewer").id])]})
        cls.agent = cls.env["res.users"].with_context(no_reset_password=True).create({"name": "Intake test",
            "login": "online-intake-test", "group_ids": [(6, 0, [cls.env.ref("sales_team.group_sale_salesman").id])]})
        cls.client = cls.env["bh.api.client"].create({"name": "Forms test", "scope_stock": False,
            "scope_order": False, "scope_debt": False, "scope_lead": True, "user_id": cls.agent.id})
        wizard = cls.env["bh.api.token.wizard"].browse(cls.client.action_generate_token()["res_id"])
        cls.headers = {"Authorization": "Bearer " + wizard.token, "Content-Type": "application/json"}

    def payload(self, **kwargs):
        return {"request_id": "form-response-" + self._testMethodName, "company_name": "Quán kiểm thử",
            "contact_name": "Người kiểm thử", "email": self._testMethodName + "@example.test",
            "phone": "0900000000", "address": "Địa chỉ kiểm thử", "needs": "Bánh hằng ngày", **kwargs}

    def post(self, payload, headers=None):
        return self.url_open("/api/bh/v1/wholesale-applications", data=json.dumps(payload),
                             headers=self.headers if headers is None else headers)

    def lead(self):
        return self.env["crm.lead"].with_user(self.agent)._bh_intake(self.payload(), self.client)[0]

    def ready(self, lead, **kwargs):
        lead.with_user(self.reviewer).write({"bh_approved_pricelist_id": self.wholesale.id,
            "bh_approved_payment_term_id": self.immediate.id, "bh_review_note": "Đã liên hệ xác minh", **kwargs})

    def test_api_authentication_and_scope(self):
        self.assertEqual(self.post(self.payload(), {"Content-Type": "application/json"}).status_code, 401)
        self.client.scope_lead = False
        self.assertEqual(self.post(self.payload()).status_code, 403)

    def test_http_intake_and_idempotency_no_customer_created(self):
        before = self.env["res.partner"].search_count([])
        result = self.post(self.payload())
        self.assertEqual(result.status_code, 201, result.text)
        reference = result.json()["reference"]
        self.assertEqual(self.post(self.payload()).status_code, 200)
        self.assertEqual(self.env["crm.lead"].search_count([("bh_intake_ref", "=", reference)]), 1)
        self.assertEqual(self.env["res.partner"].search_count([]), before)
        self.assertEqual(self.post(self.payload(needs="changed")).status_code, 422)

    def test_api_rejects_privilege_injection(self):
        self.assertEqual(self.post(self.payload(bh_wholesale_state="approved")).status_code, 422)
        self.assertEqual(self.post(self.payload(email="bad")).status_code, 422)

    def test_intake_token_cannot_read_customer_data(self):
        health = self.url_open("/api/bh/v1/wholesale-applications/health", headers=self.headers)
        self.assertEqual(health.status_code, 200)
        self.assertTrue(health.json()["ok"])
        self.assertEqual(self.url_open("/api/bh/v1/products", headers=self.headers).status_code, 403)
        self.assertEqual(self.url_open("/api/bh/v1/debt", headers=self.headers).status_code, 403)

    def test_no_customer_scope_without_partner(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.client.scope_debt = True

    def test_no_direct_approval(self):
        lead = self.lead()
        with self.assertRaises(AccessError):
            lead.write({"bh_wholesale_state": "approved"})
        with self.assertRaises(AccessError):
            lead.with_user(self.agent).action_bh_approve()
        with self.assertRaises(AccessError):
            self.env["res.partner"].create({"name": "Bypass", "bh_wholesale_approved": True})

    def test_approval_does_not_automatically_grant_credit(self):
        lead = self.lead()
        self.ready(lead)
        lead.with_user(self.reviewer).action_bh_approve()
        self.assertTrue(lead.partner_id.bh_wholesale_approved)
        self.assertFalse(lead.partner_id.bh_wholesale_credit_allowed)
        self.assertEqual(lead.partner_id.property_payment_term_id, self.immediate)
        self.assertEqual(lead.partner_id.sudo().credit_limit, 0)

    def test_credit_requires_limit_and_explicit_approval(self):
        lead = self.lead()
        self.ready(lead, bh_approved_payment_term_id=self.term30.id)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            lead.with_user(self.reviewer).action_bh_approve()
        self.ready(lead, bh_approved_payment_term_id=self.term30.id, bh_allow_credit=True, bh_credit_limit=1000000)
        lead.with_user(self.reviewer).action_bh_approve()
        self.assertTrue(lead.partner_id.bh_wholesale_credit_allowed)

    def test_pending_and_rejected_leads_have_no_price_entitlement(self):
        partner = self.env["res.partner"].create({"name": "Retail", "property_product_pricelist": self.wholesale.id})
        self.assertEqual(self.website._bh_customer_pricelist(partner), self.retail)
        lead = self.lead()
        lead.with_user(self.reviewer).write({"partner_id": partner.id, "bh_review_note": "Không đủ thông tin"})
        lead.with_user(self.reviewer).action_bh_reject()
        self.assertFalse(partner.bh_wholesale_approved)

    def test_duplicate_email_requires_manual_matching(self):
        lead = self.lead()
        self.env["res.partner"].create({"name": "Existing", "email": lead.email_from})
        self.ready(lead)
        with self.assertRaises(UserError):
            lead.with_user(self.reviewer).action_bh_approve()

    def test_retail_is_ten_percent_above_base(self):
        self.assertAlmostEqual(self.retail._get_product_price(self.product, 1), 110)
        self.assertAlmostEqual(self.wholesale._get_product_price(self.product, 1), 100)
        self.product.list_price = 200
        self.assertAlmostEqual(self.retail._get_product_price(self.product, 1), 220)

    def test_price_rule_cannot_lower_retail_to_wholesale(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.retail.item_ids.write({"compute_price": "fixed", "fixed_price": 90})

    def test_retail_rule_cannot_be_deleted(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.retail.item_ids.unlink()

    def test_revocation_returns_customer_to_retail_without_rewriting_orders(self):
        lead = self.lead()
        self.ready(lead)
        lead.with_user(self.reviewer).action_bh_approve()
        partner = lead.partner_id
        self.assertEqual(self.website._bh_customer_pricelist(partner), self.wholesale)
        partner.with_user(self.reviewer).write({"bh_wholesale_change_reason": "Kiểm thử ngừng hợp tác"})
        partner.with_user(self.reviewer).action_bh_revoke_wholesale()
        self.assertEqual(self.website._bh_customer_pricelist(partner), self.retail)
        self.assertFalse(partner.bh_wholesale_credit_allowed)

    def test_wholesale_order_waits_for_sales_confirmation(self):
        lead = self.lead()
        self.ready(lead)
        lead.with_user(self.reviewer).action_bh_approve()
        order = self.env["sale.order"].create({"website_id": self.website.id, "partner_id": lead.partner_id.id,
            "order_line": [(0, 0, {"product_id": self.product.id, "product_uom_qty": 1})]})
        with self.assertRaises(UserError):
            order.action_confirm()
        order._bh_submit_wholesale_order(fields.Date.today() + timedelta(days=1))
        self.assertEqual(order.state, "sent")
        order.with_user(self.reviewer).action_confirm()
        self.assertEqual(order.state, "sale")

    def test_public_website_and_forms_compile(self):
        self.assertEqual(self.url_open("/shop").status_code, 200)
        self.assertEqual(self.url_open("/dang-ky-si").status_code, 200)
        for model in ("crm.lead", "res.partner", "bh.api.client", "website"):
            self.assertTrue(self.env[model].get_view(view_type="form")["arch"])

    def test_real_portal_checkout_submits_wholesale_without_payment(self):
        lead = self.lead()
        self.ready(lead)
        lead.with_user(self.reviewer).action_bh_approve()
        partner = lead.partner_id.sudo()
        partner.write({"street": "Địa chỉ kiểm thử", "city": "TP. Hồ Chí Minh", "zip": "700000",
                       "country_id": self.env.ref("base.vn").id})
        user = self.env["res.users"].with_context(no_reset_password=True).create({
            "name": "Portal checkout test", "login": "wholesale-web-test", "password": "temporary-http-test-only",
            "partner_id": partner.id, "group_ids": [(6, 0, [self.env.ref("base.group_portal").id])]})
        service = self.env["product.product"].create({"name": "Checkout test service", "type": "service", "list_price": 100})
        order = self.env["sale.order"].create({"website_id": self.website.id, "partner_id": partner.id,
            "order_line": [(0, 0, {"product_id": service.id, "product_uom_qty": 1})]})
        self.authenticate(user.login, "temporary-http-test-only", session_extra={"sale_order_id": order.id})
        page = self.url_open("/shop/payment")
        self.assertEqual(page.status_code, 200, page.text[:500])
        self.assertIn("Gửi đơn cho kinh doanh", page.text)
        csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', page.text).group(1)
        result = self.url_open("/shop/wholesale/submit", data=urlencode({"csrf_token": csrf,
            "requested_date": str(fields.Date.today() + timedelta(days=1))}),
            headers={"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(result.status_code, 200, result.text[:500])
        order.invalidate_recordset()
        self.assertEqual(order.state, "sent")
        self.assertTrue(order.bh_wholesale_submitted)
