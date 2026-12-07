# Hướng dẫn tích hợp Odoo (Bảo Hân) với hệ thống bên ngoài

Tiêu chí: giao tiếp với ít nhất 3 hệ thống khác qua API/Webhook. Odoo chạy local ở http://localhost:8069, DB `baohan`.

| # | Hệ thống ngoài | Chiều | Cơ chế | Trạng thái kiểm thử |
|---|---|---|---|---|
| 1 | Cổng biến động số dư ngân hàng (định dạng SePay) | Ngân hàng → Odoo | Webhook vào `POST /api/bh/v1/webhook/bank` (module bh_api) | Đã nhận dữ liệu chuyển khoản mô phỏng qua HTTP; chưa nối tài khoản SePay/ngân hàng thật |
| 2 | App đặt hàng của khách sỉ (chuỗi trà sữa) | App → Odoo | REST API có token (module bh_api) | Script Python đã gọi API; chưa có ứng dụng khách riêng hoàn chỉnh |
| 3 | Google Sheets | Odoo → Sheets | Automation Rule BH4 gửi webhook → Google Apps Script | **Đã kết nối thật 07/12/2026**: BH4 bật, việc mới tự gửi, gửi lại không sinh dòng trùng |
| 4 | Telegram | Odoo → Telegram | Module bh_near_expiry gọi Bot API khi có việc cận hạn | Code có sẵn, cần bot token (mục 3) |

## 1. Webhook ngân hàng

1. Trong Odoo: Thiết lập > Kỹ thuật > Tham số hệ thống, đặt `bh_api.bank_webhook_secret` (môi trường local đang là `bh-local-webhook-secret`).
2. Ở SePay (hoặc dịch vụ tương tự): khai báo webhook URL `https://<địa-chỉ-public>/api/bh/v1/webhook/bank`, kiểu xác thực "API Key", giá trị là secret trên. Máy local cần đường hầm (ví dụ ngrok) để có địa chỉ public.
3. Khách chuyển khoản với nội dung chứa số hóa đơn (có hoặc không có dấu `/`). Odoo tự ghi nhận thanh toán. Xem kết quả: Thiết lập > API & Tích hợp > Giao dịch ngân hàng.
4. Thử không cần ngân hàng: `BH_API_TOKEN=<token> python scripts/api_demo_calls.py INV/2026/00004 3845600`.

## 2. Google Sheets (Apps Script)

### Kết nối đang hoạt động

- [Bảng theo dõi cận hạn](https://docs.google.com/spreadsheets/d/16ILCJW4CY4O3jZj6Rxxq5uqYWJrJQbtnwadasAX1CvE/edit), tab `CanHan`, riêng tư trong tài khoản `24521769@gm.uit.edu.vn`, thư mục My Drive/ChatGPT. Múi giờ UTC+7, locale vi_VN.
- [Dự án Apps Script](https://script.google.com/u/3/home/projects/1CZ2hnq87rkj1Niu1go_MNEz4ZofN-_jItsqYpv6GOBaPdMgNC8win_il/edit), deployment phiên bản 2. Người dùng đã duyệt riêng quyền Google Sheets và endpoint Internet có khóa; bảng tính và máy Odoo không công khai.
- BH4: rule 5, server action 734, trigger `on_create` trên `bh.expiry.log`, đã bật. Tạo việc mới và commit trong Odoo sẽ tự gửi, không cần script chạy nền.
- Khóa giữ trong Script properties và cấu hình Odoo; không ghi trong mã hoặc biên bản. Không chụp giá trị tham số hay chia sẻ URL có `?key=...`. Nhật ký kỹ thuật webhook chuẩn Odoo có thể ghi URL này, nên chỉ admin được truy cập.

### Tái cấu hình

1. Bảng nhận phải có đúng tiêu đề `HEADERS` trong `google_sheets_apps_script.gs`, tab `CanHan`. Không tạo lại bảng đang hoạt động chỉ để kiểm tra.
2. Dán mã vào Apps Script. Project Settings > Script properties: đặt `SPREADSHEET_ID`. Chạy `setupSheet` để kiểm tra bảng và sinh `WEBHOOK_SECRET`; không hardcode khóa.
3. Deploy > Web app > Execute as: chủ sở hữu > Who has access: Anyone. Handler từ chối yêu cầu không có khóa. Khi sửa mã, cập nhật deployment hiện có, chọn New version để giữ URL.
4. Trong Odoo, đặt `bh_demo.sheets_webhook_url` = `<URL web app>/exec?key=<WEBHOOK_SECRET>`. Giữ giá trị này riêng tư. Nếu đổi khóa, cập nhật đồng thời cả hai bên.
5. Cập nhật riêng BH4 và kiểm tra bằng PowerShell tại gốc repo: `Get-Content -Raw scripts/configure_google_sheets.py | docker exec -i odoo_local-odoo-1 python3 -`. Script đọc cấu hình riêng, kiểm tra endpoint, bật BH4 và gửi lại một việc có sẵn; không dựng lại database.
6. Đọc lại dòng trên Google Sheets mới kết luận đã nhận. Bấm "Kiểm tra ngay" trên lô đã ở mức cuối có thể không tạo việc mới, nên không có dòng mới. Không sửa hạn dùng/tồn kho chỉ để diễn tập.

### Bằng chứng và giới hạn

- 19 kiểm tra cô lập đạt: `node scripts/tests/test_google_sheets_webhook.mjs`.
- Google thực trả health `ok`, từ chối sai khóa và JSON sai. Odoo server action đã gửi việc 1; gửi lại nhận `duplicate: true` và giữ số dòng.
- Việc thử 47 (số lượng/giá trị 0) tự kích hoạt BH4 và xuất hiện tại Google. Đã dọn đúng việc và dòng thử sau xác minh. Bảng bàn giao giữ các việc có sẵn **1, 44, 45, 46**, số lượng/giá trị dạng số khớp Odoo.
- Biên bản không chứa khóa: `integrations/evidence/google_sheets_20261207.json`.
- Đây là nhật ký mức cận hạn **lúc phát hiện**, không phải tồn kho hiện tại. Cùng lô có thể có nhiều sự kiện; không cộng các dòng để tính tồn. ID sản phẩm/lô/khách dùng để đối chiếu Odoo. Hạn dùng xuất theo UTC; thời điểm nhận theo UTC+7.
- Webhook chuẩn Odoo chạy sau commit, timeout đọc 1 giây, không có hàng đợi retry bền vững. Google có thể đã ghi dù Odoo báo timeout; đối chiếu bảng rồi mới gửi lại. Bộ nhận chống trùng theo ID hỗ trợ gửi lại an toàn.
- Google Sheets là một nền tảng kết nối thật; chưa tự đáp ứng yêu cầu đủ ba hệ thống ngoài.

## 3. Telegram

1. Trên Telegram, chat với @BotFather, lệnh `/newbot`, lấy token.
2. Thêm bot vào nhóm của quản lý, lấy `chat_id` (gửi tin trong nhóm rồi mở `https://api.telegram.org/bot<token>/getUpdates`).
3. Trong Odoo đặt tham số `bh_near_expiry.telegram_bot_token` và `bh_near_expiry.telegram_chat_id`.
4. Tác vụ "Bảo Hân: Kiểm tra hàng cận hạn hằng ngày" sẽ gửi tóm tắt mỗi khi có việc cận hạn mới.

Không đưa token, secret thật vào báo cáo hay mã nguồn nộp bài.
