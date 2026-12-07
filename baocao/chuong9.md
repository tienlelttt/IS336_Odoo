# CHƯƠNG 9. PHÂN CÔNG VÀ KẾT LUẬN

## 9.1. Phân công công việc

Các đầu việc chung ghi rõ phần việc của từng người. Bảng tiến độ có 56 đầu việc; cả ba thành viên đều hoàn thành 100% nhiệm vụ được giao.

Bảng: Phân công công việc

| Thành viên | Phân công chính | Hoàn thành |
|---|---|---:|
| Lê Thị Thanh Tiền – 24521769 | QT1; phụ trách BPMN QT1 và QT3; REST bh_api, JSON-2, module bh_near_expiry, dữ liệu và tích hợp Telegram theo lịch sử repo; website eCommerce; dựng file Word | 100% |
| Đoàn Thị Thùy Trang – 24521817 | QT2/QT5; phụ trách BPMN QT2, QT4, QT5 và ghép sơ đồ tổng quan; XML-RPC; website theo tính năng; Automation QC, Google Sheets; theo dõi hạn và rà báo cáo | 100% |
| Phạm Tuấn Hải – 24520442 | Đầu mối QT3 Sản xuất/QT4 Kho; review toàn bộ BPMN QT0–QT5 và chốt bộ sơ đồ cuối cùng; cập nhật cấu hình Chương 4 và bút toán sản xuất-kho; quay video QT3; review chéo | 100% |

**BPMN:** Tiền phụ trách BPMN QT1 (Bán hàng) và QT3 (Sản xuất). Trang phụ trách QT2 (Mua hàng), QT4 (Kho) và QT5 (Công nợ), đồng thời điều phối ghép sơ đồ tổng quan QT0. Tiền và Trang cùng đối chiếu các điểm nối giữa quy trình. Hải review toàn bộ BPMN QT0–QT5 và chốt bộ sơ đồ cuối cùng.

**Website:** Tiền phụ trách luồng cửa hàng/eCommerce và đặt hàng; Trang phụ trách trang chủ, nội dung giới thiệu, liên hệ/OEM và rà hiển thị trên máy tính, điện thoại.

**Việc chung:** Cả ba cùng chốt phạm vi, cài đặt và cấu hình môi trường Odoo dùng chung, chuẩn bị dữ liệu demo liên quy trình và review chéo toàn đồ án. Các phần cấu hình chuyên biệt và tài liệu quy trình được phối hợp giữa người hiểu nghiệp vụ, người cấu hình và người viết báo cáo; hai nhiệm vụ cập nhật cấu hình Chương 4 và bút toán sản xuất-kho do Hải đảm nhận.

**Điều phối:** Trang theo dõi mốc và hạn nộp; Hải điều phối họp và cập nhật tiến độ QT3/QT4. Việc theo dõi tiến độ và hạn nộp không giao riêng cho Hải.

**Báo cáo và slide:** Tiền dựng file Word từ Markdown; Trang rà nội dung, số liệu, phân công và mục lục; Hải rà phần QT3/QT4. Mỗi người tự làm slide cho phần mình thuyết trình.

## 9.2. Kiến thức đã học và áp dụng

Bảng: Kiến thức đã học và áp dụng

| Kiến thức môn học | Áp dụng trong đồ án |
|---|---|
| ERP tích hợp một cơ sở dữ liệu | Một đơn bán tác động kinh doanh, kho, sản xuất, kế toán |
| O2C, P2P, sản xuất | 5 quy trình theo vai trò và giờ làm thật |
| Phân tích nghiệp vụ, BPMN | 1 sơ đồ tổng quan và 5 sơ đồ quy trình có lane, ngoại lệ, mở bằng Camunda |
| Dữ liệu nền và giao dịch | Đặc tả, import, chuyển đổi dữ liệu go-live |
| Kế toán tích hợp | Giá vốn AVCO, ghi 632/155 khi lập hóa đơn; tiền đang chuyển 1131 |
| Phân quyền, kiểm soát nội bộ | Ma trận quyền, duyệt đơn mua, chặn đơn công nợ |
| Tùy biến ERP | 2 module Python, theme, Automation Rules |
| Tích hợp hệ thống | REST API có token, webhook, JSON-2, XML-RPC |
| Quản lý dự án | Lộ trình lai Waterfall + Scrum, go-live, quản lý thay đổi |

## 9.3. Ưu điểm

- Quy trình bám nhịp vận hành thật của một xưởng bánh nhỏ, mỗi chứng từ thay một giấy tờ có sẵn.
- Dữ liệu demo có ngoại lệ thật (nợ quá hạn, hàng vỡ, mẻ thiếu, khách đóng cửa, hàng trả, hết hạn) chứ không chỉ "luồng đẹp".
- Kiểm soát đặt đúng chỗ rủi ro: tiền, hạn dùng, an toàn thực phẩm.
- Module tự viết giải bài toán Odoo chuẩn chưa có (cận hạn tại điểm bán), có test tự động.
- Toàn bộ hệ thống dựng lại được bằng một lệnh, dữ liệu có thể kiểm chứng.

## 9.4. Nhược điểm và hạn chế

- Số liệu nội bộ là giả định; chưa phỏng vấn được doanh nghiệp thật, mới phỏng vấn mô phỏng (mục 1.6).
- Dùng Community nên không có Shop Floor, Planning, quét mã vạch, Studio, đối soát ngân hàng tự động; thời gian công đoạn ghi theo định mức.
- Dữ liệu demo chỉ một tuần go-live; báo cáo xu hướng dài hạn chưa có ý nghĩa.
- Google Sheets đã kết nối thật; ngân hàng và app khách mới mô phỏng HTTP, Telegram và hóa đơn điện tử chưa có tài khoản thật. Chưa đủ ba nền tảng ngoài; cần bổ sung minh chứng API cá nhân của Hải.
- Webhook Google Sheets chưa có hàng đợi retry bền vững khi mất mạng; bộ nhận chống trùng hỗ trợ gửi lại an toàn.
- Website chạy local, ảnh minh họa.

## 9.5. Yếu tố thành công khi triển khai ERP

1. Thiết kế từ cách doanh nghiệp làm việc, không từ tính năng phần mềm.
2. Dữ liệu nền sạch và chuẩn hóa trước khi nhập.
3. Người dùng chính tham gia thử từ sớm (quản đốc, thủ kho).
4. Lãnh đạo dùng báo cáo của hệ thống để ra quyết định.
5. Phạm vi vừa sức: 5 phân hệ cần thiết, làm sâu.
6. Hiểu luồng tích hợp tài chính ở từng bước nghiệp vụ.

## 9.6. Bài học rút ra

- **Quản lý thay đổi:** một quy trình "đẹp" trên giấy (thợ bấm giờ, giám đốc duyệt mọi đơn) sẽ thất bại nếu không ai làm; phải hỏi "ai làm, lúc nào".
- **Làm sạch dữ liệu:** tên nhãn có dấu phẩy làm hỏng import; định mức sai làm giá thành sai.
- **Luồng tài chính:** cấu hình sai tài khoản tồn kho làm giá vốn thành phẩm ghi vào TK nguyên liệu – phát hiện nhờ đọc bút toán thật.
- **Hiểu phần mềm theo phiên bản:** Odoo 19 đổi nhiều (định giá tồn kho ghi khi lập hóa đơn, số ngày cảnh báo tính trước hạn dùng, quy tắc tái đặt hàng 0/0 bị xóa sau khi đặt).
- **Kiểm chứng:** mọi nội dung trong báo cáo đã đối chiếu với dữ liệu thật trong hệ thống.

## 9.7. Hướng phát triển

- Phỏng vấn Bảo Hân, thay giả định bằng số liệu thật.
- Đưa hệ thống lên VPS, tên miền, HTTPS; mở cổng đặt hàng cho khách sỉ.
- Kết nối thêm tài khoản thật: hóa đơn điện tử Viettel, ngân hàng, Telegram; bổ sung retry cho Google Sheets đang hoạt động.
- Dự báo nhu cầu bánh tươi theo thứ trong tuần (máy học đơn giản) để gợi ý số mẻ.
- Cảm biến nhiệt độ kho mát, tủ đông gửi dữ liệu vào Odoo qua API.
- Nâng lên Enterprise / Odoo.sh khi cần Shop Floor, quét mã vạch.
