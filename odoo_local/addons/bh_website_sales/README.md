# Khách lẻ online, đăng ký khách sỉ và Odoo CRM

Module bổ sung `bh_api` và `bh_process_control`, không dùng POS. Website công khai áp bảng giá lẻ bằng bảng **Giá sỉ quán × 1,10**. Khách đã được xét duyệt mới dùng bảng giá sỉ được gán; đăng ký tài khoản hoặc gửi Google Form không cấp quyền này.

Luồng tiếp nhận thực tế: Google Forms → hàng đợi phản hồi trên Google → bộ đồng bộ Node.js chạy local → `POST /api/bh/v1/wholesale-applications` → **CRM / Đăng ký khách sỉ**. Google không cần truy cập máy local. Máy chạy bộ đồng bộ phải bật và kết nối Internet; khi tắt, phản hồi còn giữ ở Google.

## Xét duyệt

Người có nhóm **Bảo Hân: Xét duyệt khách sỉ** liên hệ khách, ghi kết quả, chọn liên hệ có sẵn sau xác minh hoặc tạo khách hàng khi duyệt, rồi chọn bảng giá và điều khoản. Không tự liên kết theo email. Không tự tạo người dùng hoặc gửi thư mời.

Mua sỉ và mua chịu là hai quyền riêng. Không chọn mua chịu thì chỉ được dùng điều khoản thanh toán ngay. Mua chịu phải được chọn rõ, có kỳ hạn trả sau và hạn mức lớn hơn 0. Duyệt khách sỉ không thay quyền duyệt ngoại lệ công nợ của giám đốc. Có thể ngừng cấp mua sỉ từ hồ sơ khách và phải ghi lý do; chứng từ cũ giữ nguyên.

Sau khi xác minh người sử dụng, kinh doanh cấp quyền cổng thông tin bằng chức năng chuẩn trên liên hệ. Khách đăng nhập cửa hàng nhận đúng bảng giá. Đơn sỉ gửi từ checkout ở trạng thái chờ kinh doanh xác nhận; ngày khách chọn là ngày mong muốn, chưa phải cam kết giao. Đơn lẻ dùng checkout/COD chuẩn.

## API

Endpoint yêu cầu Bearer token có quyền **Tiếp nhận đăng ký sỉ (CRM)**. Client chỉ có quyền này không cần gắn khách hàng; các quyền giá/đơn/công nợ vẫn bắt buộc gắn một khách cụ thể. Token được sinh, thu hồi, giới hạn tần suất, hết hạn và ghi nhật ký bằng cơ chế `bh_api` hiện có. Dịch vụ tiếp nhận chạy dưới một tài khoản chỉ có quyền bán hàng, không có quyền xét duyệt.

JSON chỉ nhận `request_id`, `company_name`, `contact_name`, `email`, `phone`, `address`, `needs`. Năm trường đầu bắt buộc. `request_id` là mã phản hồi Google Form và phải ổn định khi gửi lại. Cùng client/mã/nội dung trả lại cùng mã CRM; dùng lại mã với nội dung khác bị từ chối. Không nhận giá, bảng giá, quyền hoặc điều khoản từ payload. Lần đầu trả 201, gửi lại hợp lệ trả 200; sai token 401, sai quyền 403, dữ liệu sai 422, quá tần suất 429.

## Vận hành bộ đồng bộ

Mã nguồn và dashboard tại [`integrations/wholesale/`](../../../integrations/wholesale/README.md). Tệp `.env` riêng chứa `BH_ODOO_TOKEN`; `google.env` chứa `BH_GOOGLE_BRIDGE_URL`, `BH_FORMS_SECRET` và ghi đè riêng hai khóa Google nếu chúng cũng có trong `.env`. Không đưa các tệp khóa lên Git, không đặt token vào mã frontend. Apps Script chỉ công khai health; đọc phản hồi/ghi kết quả cần khóa. Dữ liệu phản hồi và spreadsheet giữ riêng tư.

Chạy bằng Node.js 24: `node integrations/wholesale/connector.mjs`. Dashboard chỉ lắng nghe `127.0.0.1:8075`, tự kiểm tra 30 giây/lần và có nút Đồng bộ ngay. Xác nhận về Google chỉ được ghi sau khi Odoo trả mã `BH-...`; nếu mất xác nhận, lần sau gửi lại vẫn không tạo trùng CRM. Dashboard không hiển thị dữ liệu liên hệ hoặc token.

`scripts/configure_website_sales.py` cấu hình có chọn lọc sau khi cài module, giữ giá/điều khoản/hạn mức cũ của đúng 60 KH trong master. Script không cấp quyền cho lead mới. `rebuild_all.sh` gọi cấu hình sau khi nạp master; không dùng rebuild để nâng cấp DB đang có dữ liệu.

## Kiểm chứng và giới hạn

Chạy test Odoo trên DB riêng, không chạy `--test-enable` trên `baohan`. Test hàng đợi Google: `node scripts/tests/test_google_forms_bridge.mjs`. Các test cô lập không chứng minh kết nối Google thật; cần gửi form qua giao diện, kiểm mã CRM và đối chiếu trạng thái Google.

Google Forms và Sheets thuộc hệ sinh thái Google; không mặc định chúng đáp ứng hai hệ thống độc lập trong tiêu chí ba hệ thống của đồ án. Telegram được người dùng hoãn, cần hoàn tất riêng. Odoo và dashboard hiện triển khai local, chưa phải website Internet.

Ngày 08/12/2026: đã tạo Form/bảng phản hồi, triển khai bridge có khóa và kiểm tra kết nối health/info/poll. Chưa hoàn tất gửi Form qua giao diện để nghiệm thu toàn luồng vào CRM. Cấu trúc Form và URL không bí mật được bàn giao trong `integrations/wholesale/form.json`.
