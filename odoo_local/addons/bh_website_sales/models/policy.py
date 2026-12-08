from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class ApiClient(models.Model):
    _inherit = "bh.api.client"

    partner_id = fields.Many2one(required=False)
    scope_lead = fields.Boolean("Tiếp nhận đăng ký sỉ (CRM)")

    @api.constrains("partner_id", "scope_stock", "scope_order", "scope_debt")
    def _bh_check_customer_scopes(self):
        for client in self:
            if not client.partner_id and (client.scope_stock or client.scope_order or client.scope_debt):
                raise ValidationError("Quyền giá, đơn hàng và công nợ phải gắn một khách hàng cụ thể.")


class Pricelist(models.Model):
    _inherit = "product.pricelist"

    bh_wholesale_only = fields.Boolean("Chỉ dành cho khách sỉ đã duyệt")


class PricelistItem(models.Model):
    _inherit = "product.pricelist.item"

    @api.constrains("pricelist_id", "compute_price", "fixed_price", "percent_price", "price_discount",
                    "base", "base_pricelist_id", "min_quantity", "product_id", "product_tmpl_id", "categ_id")
    def _bh_check_price_policy(self):
        for website in self.env["website"].sudo().search([("bh_online_sales_enabled", "=", True)]):
            affected = self.pricelist_id
            wholesalers = self.env["product.pricelist"].sudo().search([
                ("bh_wholesale_only", "=", True), ("active", "=", True),
                ("website_id", "in", [False, website.id])])
            if website.bh_retail_pricelist_id in affected:
                for wholesale in wholesalers:
                    website._bh_validate_price_gap(wholesale)
            else:
                for wholesale in affected & wholesalers:
                    website._bh_validate_price_gap(wholesale)

    def unlink(self):
        pricelists = self.pricelist_id
        result = super().unlink()
        for website in self.env["website"].sudo().search([("bh_online_sales_enabled", "=", True)]):
            if website.bh_retail_pricelist_id in pricelists:
                for wholesale in self.env["product.pricelist"].sudo().search([("bh_wholesale_only", "=", True)]):
                    website._bh_validate_price_gap(wholesale)
        return result


class Partner(models.Model):
    _inherit = "res.partner"

    bh_wholesale_approved = fields.Boolean("Đã duyệt mua sỉ", readonly=True, copy=False)
    bh_wholesale_credit_allowed = fields.Boolean("Đã cấp mua chịu", readonly=True, copy=False)
    bh_wholesale_approved_by = fields.Many2one("res.users", readonly=True, copy=False, string="Người duyệt mua sỉ")
    bh_wholesale_approved_at = fields.Datetime(readonly=True, copy=False, string="Ngày duyệt mua sỉ")
    bh_wholesale_change_reason = fields.Text("Lý do ngừng cấp mua sỉ", copy=False)

    def _bh_check_protected(self, vals):
        if any(k.startswith("bh_wholesale_") and k != "bh_wholesale_change_reason" for k in vals):
            raise AccessError("Chỉ cấp quyền mua sỉ qua hồ sơ CRM được xét duyệt.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._bh_check_protected(vals)
        return super().create(vals_list)

    def write(self, vals):
        self._bh_check_protected(vals)
        return super().write(vals)

    def _bh_grant_wholesale(self, pricelist, term, credit_limit=0, allow_credit=False):
        self.ensure_one()
        if not self.env.user.has_group("bh_website_sales.group_wholesale_reviewer"):
            raise AccessError("Bạn chưa được giao quyền xét duyệt khách sỉ.")
        if not pricelist.active or not pricelist.bh_wholesale_only:
            raise ValidationError("Phải chọn bảng giá sỉ đang hoạt động.")
        immediate = self.env.ref("account.account_payment_term_immediate")
        if not allow_credit and term != immediate:
            raise ValidationError("Chưa cấp mua chịu: phải dùng điều khoản thanh toán ngay.")
        if allow_credit and (term == immediate or credit_limit <= 0):
            raise ValidationError("Mua chịu cần kỳ hạn trả sau và hạn mức lớn hơn 0.")
        for website in self.env["website"].sudo().search([("bh_online_sales_enabled", "=", True)]):
            website._bh_validate_price_gap(pricelist)
        # Escalate only these whitelisted fields after the reviewer check. Sales
        # reviewers do not otherwise receive broad accounting access.
        super(Partner, self.sudo()).write({
            "property_product_pricelist": pricelist.id,
            "property_payment_term_id": term.id,
            "use_partner_credit_limit": bool(allow_credit), "credit_limit": credit_limit if allow_credit else 0,
            "bh_wholesale_approved": True, "bh_wholesale_credit_allowed": bool(allow_credit),
            "bh_wholesale_approved_by": self.env.user.id, "bh_wholesale_approved_at": fields.Datetime.now(),
        })

    def action_bh_revoke_wholesale(self):
        if not self.env.user.has_group("bh_website_sales.group_wholesale_reviewer"):
            raise AccessError("Bạn chưa được giao quyền xét duyệt khách sỉ.")
        for partner in self:
            if not partner.bh_wholesale_approved or not partner.bh_wholesale_change_reason:
                raise UserError("Chỉ ngừng cấp quyền cho khách sỉ đã duyệt và phải ghi lý do.")
            website = self.env["website"].sudo().search([("bh_online_sales_enabled", "=", True)], limit=1)
            super(Partner, partner.sudo()).write({"bh_wholesale_approved": False,
                "bh_wholesale_credit_allowed": False, "property_product_pricelist": website.bh_retail_pricelist_id.id,
                "property_payment_term_id": self.env.ref("account.account_payment_term_immediate").id,
                "use_partner_credit_limit": False, "credit_limit": 0})
            partner.message_post(body="Ngừng cấp quyền mua sỉ: " + partner.bh_wholesale_change_reason)
        return True

    def _get_frontend_writable_fields(self):
        return super()._get_frontend_writable_fields() - {
            "bh_wholesale_approved", "bh_wholesale_credit_allowed", "bh_wholesale_approved_by",
            "bh_wholesale_approved_at", "property_product_pricelist", "specific_property_product_pricelist",
            "property_payment_term_id", "use_partner_credit_limit", "credit_limit", "parent_id", "bh_wholesale_change_reason",
        }


class Website(models.Model):
    _inherit = "website"

    bh_online_sales_enabled = fields.Boolean("Bảo Hân: phân biệt khách lẻ và sỉ")
    bh_retail_pricelist_id = fields.Many2one("product.pricelist", string="Bảng giá lẻ công khai")
    bh_wholesale_registration_url = fields.Char("Google Form đăng ký mua sỉ")

    def _bh_customer_pricelist(self, partner=None):
        self.ensure_one()
        partner = (partner or self.env.user.partner_id).sudo().commercial_partner_id.with_company(self.company_id)
        assigned = partner.property_product_pricelist
        if partner.bh_wholesale_approved and assigned.active and assigned.bh_wholesale_only:
            return assigned
        return self.bh_retail_pricelist_id.sudo()

    def _bh_validate_price_gap(self, wholesale):
        self.ensure_one()
        retail = self.bh_retail_pricelist_id
        if not retail or retail.bh_wholesale_only:
            raise ValidationError("Chưa cấu hình bảng giá lẻ công khai hợp lệ.")
        if retail.currency_id != wholesale.currency_id:
            raise ValidationError("Bảng giá lẻ và sỉ phải cùng đơn vị tiền tệ để đối chiếu chính sách giá.")
        products = self.env["product.product"].sudo().search([
            ("sale_ok", "=", True), ("product_tmpl_id.bh_material_kind", "=", "finished")])
        quantities = {1, *(max(i.min_quantity, 1) for i in retail.item_ids | wholesale.item_ids)}
        for product in products:
            for quantity in quantities:
                if retail.currency_id.compare_amounts(retail._get_product_price(product, quantity),
                                                     wholesale._get_product_price(product, quantity)) <= 0:
                    raise ValidationError("Giá lẻ phải cao hơn giá sỉ: " + product.display_name)

    def _get_and_cache_current_pricelist(self):
        if self.bh_online_sales_enabled:
            # Determine entitlement afresh, including after login/logout/approval.
            # A stale session or a guessed pricelist URL never grants wholesale pricing.
            return self._bh_customer_pricelist()
        return super()._get_and_cache_current_pricelist()

    def get_pricelist_available(self, show_visible=False):
        if self.bh_online_sales_enabled:
            return self._bh_customer_pricelist()
        return super().get_pricelist_available(show_visible=show_visible)


class SaleOrder(models.Model):
    _inherit = "sale.order"

    bh_wholesale_submitted = fields.Boolean("Đơn sỉ đã gửi chờ xác nhận", readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        if any(vals.get("bh_wholesale_submitted") for vals in vals_list):
            raise AccessError("Không thể tự tạo đơn sỉ đã gửi.")
        return super().create(vals_list)

    def _compute_pricelist_id(self):
        super()._compute_pricelist_id()
        for order in self.filtered(lambda o: o.website_id.bh_online_sales_enabled and o.state == "draft"):
            order.pricelist_id = order.website_id._bh_customer_pricelist(order.partner_id)

    def _compute_payment_term_id(self):
        super()._compute_payment_term_id()
        for order in self.filtered(lambda o: o.website_id.bh_online_sales_enabled and o.state == "draft"):
            root = order.partner_id.commercial_partner_id.with_company(order.company_id)
            order.payment_term_id = (root.property_payment_term_id if root.bh_wholesale_approved
                                     and root.bh_wholesale_credit_allowed else
                                     self.env.ref("account.account_payment_term_immediate"))

    def _bh_prepare_online_order(self):
        self.ensure_one()
        if self.state != "draft" or not self.website_id.bh_online_sales_enabled:
            return
        chosen = self.website_id._bh_customer_pricelist(self.partner_id)
        if self.pricelist_id != chosen:
            self.pricelist_id = chosen
        self._recompute_prices()
        self._compute_payment_term_id()

    def action_confirm(self):
        for order in self.filtered(lambda o: o.website_id.bh_online_sales_enabled):
            root = order.partner_id.commercial_partner_id
            expected = order.website_id._bh_customer_pricelist(root)
            if order.pricelist_id != expected:
                raise UserError("Quyền bảng giá đã thay đổi. Vui lòng cập nhật đơn trước khi xác nhận.")
            if root.bh_wholesale_approved and not order.bh_wholesale_submitted:
                raise UserError("Đơn sỉ trên website cần gửi cho kinh doanh kiểm ngày giao và xác nhận.")
            if order.env.user.share and root.bh_wholesale_approved:
                raise AccessError("Kinh doanh xác nhận đơn sỉ sau khi kiểm tra.")
        return super().action_confirm()

    def write(self, vals):
        if "bh_wholesale_submitted" in vals:
            raise AccessError("Chỉ gửi đơn sỉ bằng nút trên website.")
        return super().write(vals)

    def _bh_submit_wholesale_order(self, requested_date):
        self.ensure_one()
        if self.state != "draft" or not self.partner_id.commercial_partner_id.bh_wholesale_approved:
            raise UserError("Đơn không đủ điều kiện gửi mua sỉ.")
        self._bh_prepare_online_order()
        date = fields.Date.to_date(requested_date)
        if not date or date <= fields.Date.context_today(self):
            raise UserError("Ngày giao mong muốn phải từ ngày mai; kinh doanh sẽ xác nhận lịch giao.")
        super(SaleOrder, self).write({"bh_wholesale_submitted": True, "state": "sent"})
        self.message_post(body="Khách gửi đơn sỉ trên website, ngày giao mong muốn: " + str(date))
        self.activity_schedule("mail.mail_activity_data_todo", user_id=self.user_id.id or self.env.user.id,
                               summary="Kiểm tra đơn sỉ: giá, công nợ và ngày giao " + str(date))
