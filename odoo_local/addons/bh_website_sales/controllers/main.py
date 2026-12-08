from odoo import http
from odoo.http import request
from odoo.exceptions import UserError
from odoo.addons.bh_api.controllers.main import api_route, _body, _json
from odoo.addons.website_sale.controllers.main import WebsiteSale


class WholesaleApi(http.Controller):
    @api_route("/wholesale-applications/health", "scope_lead", ["GET"])
    def intake_health(self, client, env, **kw):
        return _json({"ok": True, "service": "baohan-wholesale-intake"})

    @api_route("/wholesale-applications", "scope_lead", ["POST"])
    def create_application(self, client, env, **kw):
        if len(request.httprequest.get_data()) > 16384:
            return _json({"error": "payload_too_large"}, 413)
        lead, duplicate = env["crm.lead"]._bh_intake(_body(), client)
        return _json({"reference": lead.bh_intake_ref, "status": "received", "duplicate": duplicate},
                     200 if duplicate else 201)

    @http.route("/dang-ky-si", type="http", auth="public", website=True, sitemap=True)
    def registration(self, **kw):
        url = request.website.bh_wholesale_registration_url
        if url and url.startswith("https://docs.google.com/forms/"):
            return request.redirect(url, local=False)
        return request.render("bh_website_sales.registration_unavailable")


class WebsiteWholesaleSale(WebsiteSale):
    def _get_shop_payment_values(self, order, **kwargs):
        order._bh_prepare_online_order()
        values = super()._get_shop_payment_values(order, **kwargs)
        if order.website_id.bh_online_sales_enabled and order.partner_id.commercial_partner_id.bh_wholesale_approved:
            values["bh_wholesale_checkout"] = True
            values["hide_payment_button"] = True
        return values

    @http.route("/shop/wholesale/submit", type="http", auth="user", website=True, methods=["POST"])
    def wholesale_submit(self, **post):
        order = request.cart
        if not order or not order.website_id.bh_online_sales_enabled:
            return request.redirect("/shop/cart")
        if order.partner_id.commercial_partner_id != request.env.user.partner_id.commercial_partner_id:
            return request.not_found()
        if redirect := self._check_cart_and_addresses(order):
            return redirect
        try:
            order._bh_submit_wholesale_order(post.get("requested_date"))
        except (UserError, ValueError, TypeError):
            values = self._get_shop_payment_values(order)
            values.update(request.website._get_checkout_step_values())
            values["bh_submit_error"] = "Kiểm tra ngày giao (từ ngày mai), địa chỉ và quyền mua sỉ rồi gửi lại."
            return request.render("website_sale.payment", values, status=400)
        order_id = order.id
        request.website.sale_reset()
        return request.redirect("/my/orders/%s" % order_id)
