import hashlib
import json
import re
import uuid

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class CrmLead(models.Model):
    _inherit = "crm.lead"

    bh_wholesale_state = fields.Selection([
        ("new", "Mới đăng ký"), ("contacted", "Đã liên hệ"),
        ("approved", "Đã duyệt mua sỉ"), ("rejected", "Từ chối")], copy=False, tracking=True)
    bh_intake_ref = fields.Char("Mã tiếp nhận", readonly=True, copy=False, index=True)
    bh_api_client_id = fields.Many2one("bh.api.client", readonly=True, copy=False, string="Nguồn API")
    bh_request_id = fields.Char("Mã phản hồi nguồn", readonly=True, copy=False, index=True)
    bh_payload_hash = fields.Char(readonly=True, copy=False)
    bh_approved_pricelist_id = fields.Many2one("product.pricelist", string="Bảng giá sỉ cấp",
                                             domain=[("bh_wholesale_only", "=", True)])
    bh_approved_payment_term_id = fields.Many2one("account.payment.term", string="Điều khoản cấp")
    bh_allow_credit = fields.Boolean("Cấp quyền mua chịu")
    bh_credit_limit = fields.Monetary("Hạn mức mua chịu", currency_field="company_currency")
    bh_review_note = fields.Text("Kết quả liên hệ / lý do xét duyệt")
    bh_reviewed_by = fields.Many2one("res.users", readonly=True, copy=False, string="Người xét duyệt")
    bh_reviewed_at = fields.Datetime(readonly=True, copy=False, string="Ngày xét duyệt")

    _bh_request_unique = models.Constraint("UNIQUE(bh_api_client_id, bh_request_id)", "Phản hồi đã được tiếp nhận.")
    _bh_ref_unique = models.Constraint("UNIQUE(bh_intake_ref)", "Mã tiếp nhận phải duy nhất.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("bh_wholesale_state") not in (None, False, "new") or vals.get("bh_reviewed_by") or vals.get("bh_reviewed_at"):
                raise AccessError("Không thể tự tạo hồ sơ đã được duyệt.")
        return super().create(vals_list)

    def write(self, vals):
        if {"bh_wholesale_state", "bh_reviewed_by", "bh_reviewed_at", "bh_api_client_id",
            "bh_request_id", "bh_payload_hash", "bh_intake_ref"} & vals.keys():
            raise AccessError("Sử dụng nút liên hệ / xét duyệt; không sửa trực tiếp bằng chứng tiếp nhận.")
        if any(l.bh_wholesale_state == "approved" for l in self) and {
                "partner_id", "bh_approved_pricelist_id", "bh_approved_payment_term_id", "bh_allow_credit", "bh_credit_limit"} & vals.keys():
            raise UserError("Hồ sơ đã duyệt được giữ để truy vết; không sửa lại điều kiện cấp quyền.")
        return super().write(vals)

    def _bh_check_reviewer(self):
        if not self.env.user.has_group("bh_website_sales.group_wholesale_reviewer"):
            raise AccessError("Bạn chưa được giao quyền xét duyệt khách sỉ.")

    def action_bh_contacted(self):
        self._bh_check_reviewer()
        for lead in self:
            if lead.bh_wholesale_state != "new":
                raise UserError("Chỉ đánh dấu liên hệ cho hồ sơ mới.")
        return super().write({"bh_wholesale_state": "contacted"})

    def action_bh_approve(self):
        self._bh_check_reviewer()
        for lead in self:
            if lead.bh_wholesale_state not in ("new", "contacted") or not lead.bh_review_note:
                raise UserError("Hồ sơ cần chờ xét duyệt và có kết quả liên hệ / lý do.")
            if not lead.bh_approved_pricelist_id or not lead.bh_approved_payment_term_id:
                raise UserError("Chọn rõ bảng giá và điều khoản trước khi duyệt.")
            partner = lead.partner_id.commercial_partner_id
            if not partner:
                matches = self.env["res.partner"].search([("email", "=ilike", lead.email_from or "")], limit=1)
                if matches:
                    raise UserError("Có liên hệ trùng email. Kiểm tra và chọn Khách hàng có sẵn; không tự liên kết theo email.")
                partner = self.env["res.partner"].create({
                    "name": lead.partner_name or lead.contact_name, "is_company": True,
                    "email": lead.email_from, "phone": lead.phone, "street": lead.street,
                    "customer_rank": 1, "company_id": lead.company_id.id,
                })
            partner._bh_grant_wholesale(lead.bh_approved_pricelist_id, lead.bh_approved_payment_term_id,
                                        lead.bh_credit_limit, lead.bh_allow_credit)
            super(CrmLead, lead).write({"partner_id": partner.id, "type": "opportunity",
                "bh_wholesale_state": "approved", "bh_reviewed_by": self.env.user.id,
                "bh_reviewed_at": fields.Datetime.now()})
            lead.message_post(body="Đã duyệt mua sỉ. Quyền mua chịu chỉ cấp khi được chọn và có hạn mức.")
        return True

    def action_bh_reject(self):
        self._bh_check_reviewer()
        for lead in self:
            if lead.bh_wholesale_state not in ("new", "contacted") or not lead.bh_review_note:
                raise UserError("Chỉ từ chối hồ sơ chờ duyệt và phải ghi lý do.")
        return super().write({"bh_wholesale_state": "rejected", "bh_reviewed_by": self.env.user.id,
                              "bh_reviewed_at": fields.Datetime.now()})

    @api.model
    def _bh_intake(self, payload, client):
        if not isinstance(payload, dict):
            raise ValidationError("Dữ liệu phải là một đối tượng JSON.")
        allowed = {"request_id", "company_name", "contact_name", "email", "phone", "address", "needs"}
        if set(payload) - allowed:
            raise ValidationError("Chỉ nhận thông tin đăng ký; không nhận giá, quyền hoặc điều khoản từ bên ngoài.")
        clean = {}
        for key in allowed:
            value = payload.get(key, "")
            if not isinstance(value, str) or len(value) > (2000 if key == "needs" else 250):
                raise ValidationError("Kiểu hoặc độ dài thông tin đăng ký không hợp lệ.")
            clean[key] = value.strip()
        if not all(clean[k] for k in ("request_id", "company_name", "contact_name", "email", "phone")):
            raise ValidationError("Thiếu mã phản hồi, tên đơn vị, người liên hệ, email hoặc điện thoại.")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", clean["email"]):
            raise ValidationError("Email không hợp lệ.")
        if not re.fullmatch(r"[+\d\s().-]{8,25}", clean["phone"]):
            raise ValidationError("Điện thoại không hợp lệ.")
        digest = hashlib.sha256(json.dumps(clean, sort_keys=True).encode()).hexdigest()
        lock = int.from_bytes(hashlib.sha256((str(client.id)+clean["request_id"]).encode()).digest()[:8], "big", signed=True)
        self.env.cr.execute("SELECT pg_advisory_xact_lock(%s)", [lock])
        existing = self.search([("bh_api_client_id", "=", client.id), ("bh_request_id", "=", clean["request_id"])], limit=1)
        if existing:
            if existing.bh_payload_hash != digest:
                raise ValidationError("Mã phản hồi đã dùng cho nội dung khác.")
            return existing, True
        lead = self.with_context(mail_create_nolog=True, mail_notify_force_send=False).create({
            "name": "Đăng ký sỉ — " + clean["company_name"], "type": "lead",
            "partner_name": clean["company_name"], "contact_name": clean["contact_name"],
            "email_from": clean["email"].lower(), "phone": clean["phone"], "street": clean["address"],
            "description": clean["needs"], "user_id": client.user_id.id, "company_id": client.user_id.company_id.id,
            "bh_wholesale_state": "new", "bh_intake_ref": "BH-" + uuid.uuid4().hex[:16].upper(),
            "bh_api_client_id": client.id, "bh_request_id": clean["request_id"], "bh_payload_hash": digest,
        })
        lead.activity_schedule("mail.mail_activity_data_todo", user_id=client.user_id.id,
                               summary="Liên hệ và đánh giá đăng ký mua sỉ")
        return lead, False
