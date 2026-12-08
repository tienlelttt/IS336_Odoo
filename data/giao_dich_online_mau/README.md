# Dữ liệu giao dịch khách lẻ online

Bộ `retail_20261208_v1` dùng cho đồ án Odoo local, hoàn toàn giả lập. Tên, địa chỉ và số điện thoại là dữ liệu mô phỏng; email dùng miền `.example`. Không gửi email, SMS hoặc tạo tài khoản đăng nhập cho các khách mẫu.

## Quy mô

- 100 khách lẻ `KL001`–`KL100`, tham chiếu về `../khach_le.csv`; 120 địa chỉ giao hàng trong `../dia_chi_khach_le.csv`.
- 240 đơn `WEB-DEMO-0001`–`WEB-DEMO-0240`, ngày đặt từ 01/11 đến 08/12/2026: 180 đơn bán đã xác nhận, 30 giỏ/báo giá nháp, 15 báo giá chuẩn bị ở trạng thái `sent`, 15 đơn hủy. Trạng thái `sent` là dữ liệu mô phỏng, không phải bằng chứng đã gửi email.
- 180 phiếu giao: 24 hoàn tất ngày 08/12/2026 bằng tồn kho có sẵn còn hạn; 156 chờ phân bổ/soạn hàng. Không chỉnh tồn để làm đủ đơn, không giao lô hết hạn hoặc rút kệ. Ngày tạo hệ thống là thời điểm chạy, ngày đặt là lịch giả lập.
- 24 hóa đơn bán đã ghi sổ và 24 khoản thu tiền mặt/COD đối soát đủ. Các đơn chờ giao chưa tạo hóa đơn vì sản phẩm tính hóa đơn theo lượng đã giao.

Khách lẻ dùng **Giá bán lẻ online = Giá sỉ quán × 110%**, điều khoản thanh toán ngay và không cấp mua chịu. Bốn nhóm gia đình/văn phòng/quà tặng/mua định kỳ có 25 khách mỗi nhóm. Chỉ đưa sản phẩm đã công bố trên website vào đơn online; các SKU OEM chưa công bố vẫn ở bộ master gốc.

## Tệp và liên kết

`du_lieu_ban_le_online.xlsx`, JSON cùng tên và sáu CSV chứa đơn hàng, dòng hàng, phiếu giao, dòng giao theo lô, hóa đơn và khoản thu. `manifest.json` ghi số dòng và SHA-256 của từng CSV. Tiền tệ là VND. Các cột kết thúc `/id` liên kết bằng External ID với bộ master hoặc chứng từ trong cùng gói.

Đây là **bản xuất để tra cứu và đối chiếu**, không nhập các cột trạng thái trực tiếp vào Odoo. Master có manifest riêng ở thư mục cha và không chứa các giao dịch này.

## Tái lập và kiểm tra

Chạy `scripts/seed_retail_data.py` trong Odoo shell sau `configure_website_sales.py`, với `BH_RETAIL_DB` đúng tên database. Mặc định chỉ nạp master. Đặt rõ `BH_RETAIL_INCLUDE_ORDERS=1` để nạp cả giao dịch; phần giao dịch có chốt ngày 08/12/2026 và yêu cầu rà soát lại trước khi dùng ở ngày khác. Cần đủ tồn an toàn của FG08–FG12 cho 24 đơn hoàn tất. Chạy lại nhận biết External ID và giữ nguyên chứng từ đã có, không tạo trùng hoặc đưa chứng từ về trạng thái cũ.

`verify_retail_data.py` đối chiếu khách, địa chỉ, giá, trạng thái, lô, hóa đơn, thu tiền và báo cáo `sale.report`. `verify_retail_http.py` kiểm quyền xem thực tế của kinh doanh. `verify_retail_files.py` kiểm file Excel đã lưu, kiểu dữ liệu, hash và liên kết toàn gói bằng Python có openpyxl (chỉ đọc). `export_retail_transactions.py` xuất lại gói này từ Odoo. `export_master_workbook.mjs` xuất Excel từ cùng JSON và so sánh mọi ô sau khi lưu/mở lại.

Trong Odoo: **Website → Báo cáo → Bán hàng online**, giữ bộ lọc **Đơn hàng đã xác nhận**, tải lại trang và chọn khoảng ngày 01/11–08/12/2026. Có thể nhóm theo tháng/khách hàng/sản phẩm. Dùng **Bán hàng → Đơn hàng**, tìm `WEB-DEMO-` để xem toàn bộ trạng thái; Danh bạ tìm `KL` hoặc nhãn **Khách lẻ online** để xem master.
