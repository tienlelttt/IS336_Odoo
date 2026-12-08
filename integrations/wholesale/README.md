# Google Forms → API Odoo → danh sách khách sỉ trong CRM

Khách gửi Google Form thật. Bộ đồng bộ Node.js trên máy local lấy phản hồi từ bridge Apps Script và gọi API Odoo bằng token có phạm vi tiếp nhận đầu mối. Google không cần truy cập `localhost` của máy chạy Odoo.

**Trạng thái bàn giao 08/12/2026:** đã tạo Form, liên kết bảng phản hồi riêng tư, triển khai bridge phiên bản 1, cài module lên `baohan` và cấu hình bộ đồng bộ. Kết nối health/info/poll đã thành công khi chưa có phản hồi. **Chưa hoàn tất gửi một Form qua giao diện để kiểm chứng toàn luồng tạo đầu mối CRM.** Không dùng kiểm thử cô lập để thay bằng chứng này. Telegram được người dùng hoãn; chưa xác nhận đủ ba hệ thống bên ngoài theo tiêu chí đồ án.

## Tệp và biểu mẫu

| Tệp | Mục đích |
|---|---|
| [google_forms_bridge.gs](google_forms_bridge.gs) | Mã Apps Script tạo Form, bảng phản hồi và API hàng đợi có khóa |
| [form.json](form.json) | Cấu trúc sáu câu hỏi, ánh xạ trường, URL của Form/bảng/bridge đã tạo và trạng thái kiểm chứng; không có dữ liệu khách hoặc khóa |
| [connector.mjs](connector.mjs) | Bộ đồng bộ Google → API Odoo; thử lại bằng mã phản hồi ổn định để tránh trùng CRM |
| [dashboard.html](dashboard.html), [dashboard.js](dashboard.js) | Dashboard localhost xem trạng thái và yêu cầu đồng bộ ngay |
| [start.cmd](start.cmd) | Chạy bộ đồng bộ trên Windows bằng Node.js |

[Mở Form để đăng ký](https://docs.google.com/forms/d/e/1FAIpQLSc_8E54wPL83NkVomJZqx3Dg0VmWW734dq00xIL_GagHrtsZQ/viewform). Quyền điền Form dành cho người có liên kết; quyền chỉnh sửa và bảng phản hồi chỉ dành cho người được chủ sở hữu cấp quyền. Có URL trong GitHub không đồng nghĩa có quyền đọc bảng phản hồi.

Git lưu mã tạo Form và cấu hình không bí mật; Form chạy trên Google không phải tệp thực thi nằm trong repository. Muốn tạo một bộ Form/bảng/bridge mới, dùng script ở trên với tài khoản Google có quyền phù hợp.

## Cấu hình trên máy chạy Odoo

1. Cài addon [`bh_website_sales`](../../odoo_local/addons/bh_website_sales/README.md) cùng các phụ thuộc. Chạy `scripts/configure_website_sales.py` trong Odoo shell theo hướng dẫn module; không chạy `rebuild_all.sh` trên database đang cần giữ vì lệnh đó dựng lại và xóa DB cũ.
2. Trong **Cài đặt → API đối tác**, dùng client có quyền **Tiếp nhận đăng ký sỉ (CRM)**, dưới tài khoản dịch vụ không có quyền xét duyệt. Không cấp quyền giá, đơn hàng hoặc công nợ cho client tiếp nhận. Sinh token và lưu riêng.
3. Sao chép `.env.example` thành `.env`, điền địa chỉ Odoo và token của client tiếp nhận.
4. Sao chép `google.env.example` thành `google.env`, điền URL `/exec` của bridge và `BRIDGE_SECRET` từ Script properties của đúng dự án. `google.env` ghi đè riêng hai khóa Google trong `.env` nếu có.
5. Dùng **Node.js 24**, chạy `node integrations/wholesale/connector.mjs` từ gốc repository hoặc mở `start.cmd`. Dashboard: `http://127.0.0.1:8075`.

Không commit `.env`, `google.env`, thư mục `runtime/`, token hoặc bản sao lưu. Các mẫu `*.env.example` không chứa khóa thật. Dashboard chỉ lắng nghe loopback trên máy chạy; không công khai cổng Odoo hoặc dashboard khi chỉ trình diễn local.

## Cấu hình Google khi tạo bộ mới

1. Tạo dự án Apps Script dưới tài khoản của nhóm, dán `google_forms_bridge.gs`, lưu rồi chạy `setupWholesaleForm`. Chủ tài khoản cần tự kiểm tra và cấp quyền Forms/Sheets; phạm vi Google có thể bao quát Forms/Sheets của tài khoản, mã này chỉ dùng bộ Form/bảng của luồng đăng ký.
2. Hàm thiết lập tạo Form và bảng phản hồi; chạy lại cùng dự án không tạo trùng. Lấy URL từ execution log; lấy khóa trong **Project settings → Script properties**, không chép khóa vào mã nguồn hoặc log.
3. Triển khai **Web app**, chạy dưới tài khoản chủ sở hữu. Để bộ đồng bộ gọi không cần phiên đăng nhập Google, endpoint cần quyền **Anyone**, chỉ thực hiện khi chủ tài khoản đồng ý. GET chỉ trả health; POST đọc/ghi hàng đợi bắt buộc đúng khóa.
4. Nếu cần khách ngoài tổ chức gửi đăng ký, cấp riêng **Responder view: Anyone with the link**. Giữ **Editor view: Restricted** và bảng phản hồi riêng tư. Tắt việc công bố tổng hợp phản hồi cho người gửi.
5. Trong website Odoo, điền trường **Google Form đăng ký mua sỉ** bằng URL `/viewform` thực tế. Nút `/dang-ky-si` chuyển đến Form này. URL Google trong `form.json` là bộ hiện có, không tự đổi chủ sở hữu khi clone repository.

## Vận hành và xác minh

Bộ đồng bộ kiểm tra health API Odoo, đọc tối đa 20 phản hồi chưa xác nhận mỗi lượt, gửi từng phản hồi vào `POST /api/bh/v1/wholesale-applications`, rồi ghi mã `BH-...` về tab **DongBo**. Chu kỳ mặc định 30 giây. Tắt máy không mất phản hồi Google; chạy lại sẽ xử lý tiếp. Nếu Odoo đã nhận nhưng xác nhận về Google thất bại, mã phản hồi ổn định giúp lần gửi lại trả cùng đầu mối.

Để nghiệm thu kết nối thật, gửi Form qua giao diện bằng dữ liệu thử được đánh dấu rõ; kiểm đầu mối trong **CRM → Đăng ký khách sỉ**, đối chiếu mã CRM với tab **DongBo** và dashboard. Gửi lại cùng phản hồi phải không tạo trùng. Gửi đăng ký không tạo khách hàng, tài khoản, quyền giá sỉ hoặc quyền mua chịu. Kinh doanh xét duyệt trên hồ sơ CRM; điều khoản mua chịu cần cấp riêng và có hạn mức.

Kiểm thử hàng đợi cô lập: `node scripts/tests/test_google_forms_bridge.mjs` (14 ca). Bộ kiểm thử Odoo đã đạt 49 ca trên database diễn tập riêng, gồm API cũ, kiểm soát công nợ và checkout portal. Không chạy `--test-enable` trên `baohan` có chứng từ.
