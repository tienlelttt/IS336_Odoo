# Bộ master data vận hành Bảo Hân

Phiên bản `enterprise_20261208_v3`, ngày 08/12/2026, dùng cho Odoo 19 Community và database `baohan`.

Đã bổ sung danh mục khách lẻ và cấu hình giá online. Dữ liệu giao dịch nằm riêng trong [giao_dich_online_mau](giao_dich_online_mau/README.md): 240 đơn mẫu, trong đó 180 đơn website đã xác nhận; 24 đơn đã giao, ghi hóa đơn và thu đủ tiền. Đây là dữ liệu giả lập phục vụ đồ án.

## Quy mô đã đối chiếu

| Nhóm | Số lượng | Chi tiết |
|---|---:|---|
| Thành phẩm | 30 | FG01–FG30, quy cách số bánh/gói, khối lượng tịnh/cả bì, thể tích, lô/hạn dùng |
| Nguyên liệu | 45 | RM01–RM45, gồm nước sản xuất, gelatin, mascarpone, bánh sâm panh, bột lúa mạch đen |
| Bao bì | 15 | PK01–PK15, định lượng theo đơn vị bán |
| Phụ phẩm | 1 | BP01, theo kg |
| Khách sỉ / khách lẻ / nhà cung cấp | 60 / 100 / 20 | Khách sỉ giữ điều khoản, bảng giá và hạn mức; khách lẻ dùng giá online, thanh toán ngay |
| Địa chỉ giao khách lẻ | 120 | 100 địa chỉ nhà riêng, 20 địa chỉ văn phòng; gắn đúng khách cha |
| Nhóm khách lẻ | 5 nhãn | Nhãn online chung và 4 phân khúc, mỗi phân khúc 25 khách |
| Bảng giá | 4 | 3 bảng giá sỉ và 1 giá lẻ bằng Giá sỉ quán × 110% |
| Người liên hệ B2B | 80 | Gắn đúng công ty cha; công ty và người liên hệ có điện thoại/email/địa chỉ |
| Nhân sự | 11 | 8 tài khoản nghiệp vụ có sẵn + 3 liên hệ Danh bạ |
| BoM đang dùng | 30 | Revision `2026-12-R2`: 324 thành phần, 118 công đoạn, 30 dòng phụ phẩm |
| BoM lịch sử lưu trữ | 30 | 267 thành phần, 99 công đoạn, 24 dòng phụ phẩm; giữ liên kết chứng từ cũ |
| Trung tâm sản xuất | 6 | Thêm WC06 phòng lạnh định hình |
| Quy tắc bổ sung | 89 | 60 nguyên liệu/bao bì + 29 thành phẩm; OEM dùng MTO |
| Giá nhà cung cấp trong gói | 60 | Database có thêm 9 dòng thuộc thỏa thuận mua cũ |
| QC | 5 bộ | 16 câu hỏi, 22 đáp án; phân biệt sau nướng, lạnh và cấp đông |
| Quy tắc cận hạn | 7 | Chung và theo nhóm sản phẩm |

Tổng 91 mã hàng nghiệp vụ; cộng dịch vụ giao hàng hệ thống là 92 sản phẩm. Gói xuất giữ cả BoM đang dùng và BoM đã lưu trữ: 60 BoM, 591 thành phần, 217 công đoạn, 54 dòng phụ phẩm. Khách lẻ dùng mã `KL001`–`KL100`, tách khỏi 60 mã `KH` của khách sỉ; không tạo tài khoản đăng nhập, không tự cấp quyền mua sỉ/mua chịu.

Tên, địa chỉ và số điện thoại trong danh mục đối tác là dữ liệu giả lập; email dùng miền `.example`. Không dùng làm thông tin liên hệ thật. Không có MST hoặc tài khoản ngân hàng bịa đặt.

## Sửa ánh xạ và kiểm soát nghiệp vụ

- Khối lượng tịnh thành phẩm được tính từ số bánh/đơn vị bán × gram/bánh; trường tính toán không đưa vào CSV để ghi ngược. Nguyên liệu theo L/đơn vị có khối lượng thực phẩm quy đổi riêng, tách khối lượng bao bì.
- Cả 30 BoM R2 được kiểm cân bằng nguyên liệu → thành phẩm + phụ phẩm + hao hụt trong giới hạn khai báo. Tất cả 45 nguyên liệu và 15 bao bì có tham gia công thức. Ngưỡng hao hụt và nhiệt độ là giả định dự án cần doanh nghiệp xác nhận khi triển khai.
- Đơn vị nhiệt độ là °C độc lập. QC hàng lạnh và hàng cấp đông có bộ câu hỏi riêng; hàng cấp đông ghi cả nhiệt độ sau nướng và sau cấp đông.
- Đường/muối/dầu không theo dõi lô vẫn bắt buộc QC theo phiếu nhập và sản phẩm; kiểm tổng số lượng trên các dòng nhận. Hàng theo lô phải có QC đúng lô. Không tự cấp chứng nhận QC cho lịch sử.
- Lưu BoM cũ thay vì sửa công thức của chứng từ cũ. Lệnh sản xuất chưa hoàn tất còn trỏ BoM đã lưu trữ cần người phụ trách lập lại/chọn BoM R2 trước khi tiếp tục; hệ thống chặn hoàn tất bằng phiên bản đã lưu trữ.
- Độ chính xác số lượng, khối lượng và thể tích là 6 chữ số thập phân. Odoo 19 tính `uom.rounding` từ độ chính xác chung `Product Unit`, không ghi đè trường tính toán theo từng đơn vị hoặc đưa vào CSV. Đơn vị cơ sở và thùng 20 cùng được phép dùng cho thành phẩm; kiểm quy đổi hai chiều 1 thùng = 20 đơn vị.
- Xác nhận nhập hàng qua SMS và email tự động đang tắt trong môi trường local.

## File bàn giao và import

`master_data_bao_han.xlsx` có 30 sheet; `master_data_bao_han.json`, 30 CSV UTF-8 BOM và `master_data_manifest.json` cùng một nguồn, tổng **1.661 dòng dữ liệu** (không tính tiêu đề). Manifest ghi model, số dòng, hash và thứ tự phụ thuộc. Workbook giữ các sheet chính ở đầu cho việc tra cứu; thứ tự import phải theo manifest.

Ba bảng mới là `khach_le`, `dia_chi_khach_le`, `cau_hinh_web`. Các bảng nhãn và giá đã bổ sung phân khúc khách lẻ, bảng giá lẻ cùng công thức tham chiếu bảng giá sỉ. `chi_tiet_bang_gia` giữ cả `base`, `base_pricelist_id/id`, `price_discount` và `min_quantity` để nhập lại đúng công thức, không biến mức cộng 10% thành chiết khấu.

Cột `id` là External ID ổn định `bh_enterprise.*`, không phải ID số nội bộ. Cột `.../id` tham chiếu External ID. Giữ nguyên các ID khi nhập lại để cập nhật đúng bản ghi. Một số quan hệ template dùng tên sản phẩm đã kiểm duy nhất trong database.

Gói dành cho `baohan` hoặc bản sao đã bootstrap đúng addon/cấu hình; không phải bộ cài Odoo trắng. Cần `bh_process_control` 19.0.2.0.0, `bh_website_sales` đã cấu hình và các addon trong docker-compose, kế toán Việt Nam, kho, tuyến cung ứng và OCA QC. Các ID chuẩn cần có nằm trong manifest. Mật khẩu, token, tồn kho, công nợ và chứng từ không nằm trong gói master.

Vào danh sách đúng model → Nhập bản ghi → chọn CSV → kiểm tra ánh xạ → Kiểm tra → Nhập. Danh mục kỹ thuật không có menu import dùng importer/Odoo shell. Không xóa dữ liệu trước khi import. File tài khoản chỉ cập nhật tên/liên hệ của 8 tài khoản đã có, không đổi mật khẩu/quyền.

## Tái lập và kiểm chứng

- `seed_data.py` mặc định core; `BH_MASTER_SCOPE=enterprise` nạp thêm `business_profiles.py`.
- `seed_enterprise_master.py`: chạy trong Odoo shell với `BH_ENTERPRISE_DB` đúng đích, `__file__` trỏ script và các file nguồn cùng thư mục. Nạp có chọn lọc, commit một lần; chạy lại không tạo trùng.
- Sau cấu hình website, `seed_retail_data.py` với `BH_RETAIL_DB` đúng đích nạp 100 khách lẻ, 120 địa chỉ và nhãn/giá. Mặc định chỉ nạp master; giao dịch phải bật riêng `BH_RETAIL_INCLUDE_ORDERS=1`, có chốt ngày và kiểm tồn an toàn. Không chạy rebuild để bổ sung vào DB cần giữ.
- `automation_rules.py`: đồng bộ BH1/BH5 theo QC nhập hàng, nướng/lạnh/cấp đông. Chạy sau master khi cập nhật môi trường đã có.
- `export_enterprise_master.py` → JSON; `export_import_files.py --input <snapshot.json>` → CSV/manifest; `export_master_workbook.mjs` → Excel bằng Artifact Tool và so sánh mọi giá trị sau lưu.
- `verify_enterprise_master.py`: đối chiếu master gốc và import lại toàn bộ 30 bảng không tăng bản ghi. `verify_retail_data.py` kiểm thêm khách lẻ, địa chỉ, quyền, giá, chứng từ và báo cáo online.
- `verify_odoo_csv_templates.py`: kiểm từng cột qua schema, tự ánh xạ, xuất gốc và `base_import.import.execute_import(dryrun=True)` của Odoo; rollback.
- `verify_business_workflows.py`: đủ 30 thành phẩm, mua từ 20 NCC → QC → nhập → sản xuất → giao → hóa đơn; thanh toán đủ/một phần, không âm kho; rollback toàn bộ chứng từ thử.
- `audit_master_preservation.py`: hash 18 bảng giao dịch trước/sau; loại metadata ghi sửa, cache hạn dùng và nhãn tên đối tác hóa đơn, giữ đối chiếu số tiền/số lượng/khóa liên kết. Khi bật rõ `BH_MASTER_REFRESH_DERIVED=1`, bỏ thêm `shipping_weight` và `is_outdated_bom` được Odoo tính lại từ master; phải đối chiếu và lưu riêng thay đổi hai trường này trước.

Bản sao lưu DB/filestore trước R2 nằm ở `backups/baohan_business_fix_20261206_165854/`; trước bổ sung khách lẻ và bằng chứng mới nằm ở `backups/baohan_retail_20261208/`. Bộ giao dịch online hiện mô phỏng từ 01/11 đến 08/12/2026, chưa phải lịch sử đủ 6 tháng. `rebuild_all.sh` xóa database để dựng lại, không dùng cập nhật database cần giữ. Báo cáo Word/nguồn `baocao/` vẫn chờ duyệt riêng.

## Tài khoản thử nghiệm (CHỈ dùng cho Odoo local)

- Quản trị: `admin` / `admin` (mặc định khi tạo DB bằng dòng lệnh). Đổi ngay nếu đưa lên máy chủ thật.
- 8 người dùng nghiệp vụ, mật khẩu chung `BaoHan#2026`:

| Login | Vai trò | Quyền chính |
|---|---|---|
| giamdoc@baohan.local | Giám đốc | Quản lý Bán, Mua, Kho, Sản xuất, Kế toán, QC |
| kinhdoanh1@baohan.local | NV kinh doanh | Bán hàng: chỉ chứng từ của mình |
| kinhdoanh2@baohan.local | Trưởng nhóm KD | Bán hàng: tất cả chứng từ |
| muahang@baohan.local | NV mua hàng | Mua hàng, Kho (người dùng) |
| quandoc@baohan.local | Quản đốc | Sản xuất (quản lý), Kho (người dùng) |
| qc@baohan.local | QC | Kiểm soát chất lượng (người dùng), Kho |
| thukho@baohan.local | Thủ kho | Kho (người dùng) |
| ketoan@baohan.local | Kế toán | Kế toán (quản lý), xem Bán và Mua |
