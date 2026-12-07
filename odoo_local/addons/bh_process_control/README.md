# Kiểm soát liên quy trình Bảo Hân

Module kiểm soát điểm bàn giao giữa Bán, Mua, Kho, QC, Sản xuất và Kế toán. Cài cùng `bh_api` và `bh_near_expiry`; `scripts/rebuild_all.sh` đã đưa module vào danh sách cài mới.

- Duyệt công nợ: cấp nhóm `bh_process_control.group_bh_approver` cho người có thẩm quyền. Nhập lý do và bấm **Duyệt công nợ**; thay khách, lượng, giá, thuế, điều khoản hoặc ngày giao làm duyệt mất hiệu lực. Nhãn cũ không mở chặn. Tính hạn mức gồm công nợ và đơn đã xác nhận chưa lập hóa đơn.
- Bật `bh_qc_required` trên nguyên liệu/thành phẩm cần QC. BH1/BH5 gắn phiếu kiểm trực tiếp với phiếu nhập/lệnh; QC chọn lô, lượng đạt/loại, phạm vi lỗi, căn cứ xử lý và bấm **Xác nhận lượng đạt**. Lỗi cả lô không nhận một phần. Đổi kết quả phải xác nhận lại. Hiện hỗ trợ một lô thành phẩm mỗi lệnh, nhiều lô nhận theo các phiếu QC riêng.
- Kho chỉ nhận lượng được QC chấp thuận. Không được xuất giao/cấp sản xuất lô hết hạn, đến ngày rút kệ hoặc đang cần thu hồi, kể cả khi client bỏ qua cảnh báo chuẩn.
- Thành phẩm cần QC không được hoàn tất nếu thiếu lượng đạt được xác nhận; nhánh lỗi phải cách ly, xử lý hao hụt và chốt lại kế hoạch. Module không tự quyết định làm lại, mua khẩn hoặc phân bổ thiếu hàng.
- Hóa đơn hàng mua theo lượng nhận phải gắn dòng PO, đúng NCC/giá và không vượt lượng nhận chưa lập hóa đơn. Khóa này được bổ sung tại `account.move.action_post`, không chỉ dựa vào cảnh báo 3-way matching chuẩn. Hóa đơn số dư đầu kỳ không có sản phẩm không bị xem như hóa đơn mua mới.
- Hủy qua module cận hạn cần nhóm duyệt; không phải cơ chế phê duyệt hai người bắt buộc cho mọi phiếu hủy chuẩn. Quy trình kiểm kê vẫn cần quy định và biên bản phê duyệt riêng.

## Nâng cấp dữ liệu cũ

Phiên bản 19.0.2.0.0 bổ sung quy cách vật lý và cân bằng khối lượng BoM. Khối lượng tịnh thành phẩm tính từ số bánh và gram/bánh; CSV chỉ nhập các trường đầu vào. BoM có revision phải đạt giới hạn hao hụt khai báo; không hoàn tất lệnh còn trỏ BoM đã lưu trữ. Dữ liệu R2 do `seed_enterprise_master.py` tạo có phiên bản mới, giữ BoM cũ cho lịch sử.

QC nguyên liệu không theo dõi lô được xác nhận theo phiếu nhập/sản phẩm, giới hạn tổng lượng nhận trên tất cả dòng; hàng theo lô vẫn cần QC đúng lô. BH5 chọn bộ kiểm sau nướng, thành phẩm lạnh hoặc cấp đông theo sản phẩm. Ngưỡng nhiệt độ và định mức trong gói là giả định dự án, cần xác nhận khi triển khai tại doanh nghiệp.

Sao lưu trước. Cài module mới và nâng cấp `bh_api,bh_near_expiry`; chạy phần cập nhật cấu hình/automation có chọn lọc. Không dùng `rebuild_all.sh` để nâng cấp DB cần giữ vì script đó xóa dữ liệu. Không tự chuyển nhãn cũ thành bằng chứng duyệt hoặc tự xác nhận QC lịch sử. Các phiếu đang chờ cần kiểm và duyệt theo giao diện mới.

Sau khi cài/nâng cấp module, `scripts/upgrade_process_control.py` cấp quyền cho giám đốc đã cấu hình, bật chính sách QC/khu cách ly, liên kết QC lịch sử với phiếu/lệnh/lô theo dữ liệu có sẵn và cập nhật automation. Script không cấp chứng nhận QC hoặc duyệt công nợ lịch sử. Chạy trong Odoo shell bảo trì, với `__file__` đúng đường dẫn script để tìm `automation_rules.py` cùng thư mục; chỉ nhận DB `baohan` hoặc DB diễn tập được chỉ định rõ bằng `BH_UPGRADE_TARGET_DB`.

`scripts/verify_process_control_upgrade.py` chạy 13 kiểm chứng với các vai trò thật trên DB đã nâng cấp, gồm tải biểu mẫu, duyệt công nợ, QC nhận một phần, hóa đơn mua khớp/lệch và chuyển khoản trả thừa/trùng. Mọi nghiệp vụ thử nằm trong savepoint và được rollback; không chạy bộ `--test-enable` trên DB có chứng từ. Khi xác minh tại nơi khác, giữ script này cùng log/biên bản sao lưu và so sánh số liệu trước/sau.

Sau khi Odoo hoạt động, `python scripts/verify_process_control_http.py <repo-root> <receipt.json>` kiểm đăng nhập demo qua HTTP localhost cho 5 vai trò, tải 6 biểu mẫu và asset JS/CSS; không ghi chứng từ nghiệp vụ. Kết quả nâng cấp `baohan` ngày 06/12/2026 và bản sao lưu được ghi ở đầu PROGRESS.md; nội dung báo cáo vẫn chờ duyệt riêng.

## Kiểm thử

Chạy trong Odoo có cấu hình kết nối DB và addons-path của dự án, trên DB kiểm thử riêng:

```text
odoo -d <database_kiem_thu> -i bh_process_control,bh_api --without-demo=True --test-enable --test-tags /bh_process_control,/bh_api,/bh_near_expiry --stop-after-init --no-http
```

Các test bao gồm chặn nhãn giả, từ chối người thiếu quyền, duyệt lại sau thay đổi dòng đơn, xác nhận đơn được duyệt, QC nhận một phần, lỗi cả lô, thay kết quả QC, hóa đơn vượt lượng/sai giá/lập trùng, khóa lô hết hạn, chặn/cho phép hoàn tất sản xuất theo QC và quyền hủy. Test ngân hàng kiểm số tiền không hợp lệ, trùng mã, trả thừa và nhiều hóa đơn. Không chạy trên database `baohan` đang dùng.

Ảnh và chứng từ tháng 11 trong báo cáo là snapshot cũ. Sau mỗi lần dựng lại, đối chiếu số liệu mới; không xem mã chứng từ trong ảnh là cam kết cố định.
