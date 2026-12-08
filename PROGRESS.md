# Tiến độ hoàn thiện đồ án ERP – Nhóm 06 (IS336.R12)

## Bổ sung khách lẻ và giao dịch online — 08/12/2026

- Đã sao lưu DB/filestore, phục hồi thử trên `bh_enterprise_stage_retail_20261208`, kiểm chứng rồi nạp trực tiếp vào `baohan`. Bổ sung 100 khách cá nhân `KL001`–`KL100`, 120 địa chỉ giao hàng, 5 nhãn và đưa bảng giá lẻ/công thức giá/cấu hình website vào gói master. Khách lẻ không được cấp quyền mua sỉ, mua chịu hoặc tài khoản đăng nhập.
- Theo lựa chọn của người dùng, đã tạo 240 đơn online giả lập `WEB-DEMO-0001`–`WEB-DEMO-0240` từ 01/11 đến 08/12/2026: 180 xác nhận, 30 nháp, 15 `sent` mô phỏng, 15 hủy. Có 180 phiếu giao, trong đó 24 hoàn tất bằng tồn FG08–FG12 còn hạn, 156 chờ giao; 24 hóa đơn đã ghi sổ/đã trả và 24 khoản thu COD, tổng 1.605.670 VND. Không chỉnh tồn, không gửi email/SMS hoặc gọi hệ thống ngoài để tạo dữ liệu này.
- Báo cáo online nhận 180 đơn đã xác nhận, 504 đơn vị hàng, giá trị trước thuế 19.201.600 VND. Đây là giá trị đơn xác nhận, bao gồm đơn chưa giao, không đồng nghĩa toàn bộ đã thành doanh thu hóa đơn. HTTP bằng `kinhdoanh2` thấy đủ 100 khách/180 đơn/336 dòng báo cáo và tải được pivot.
- Gói master `enterprise_20261208_v3`: 30 CSV UTF-8 BOM/30 sheet/1.661 dòng. Gói `data/giao_dich_online_mau/` riêng: 6 CSV/6 sheet/948 dòng, JSON và manifest; chỉ dùng tra cứu chứng từ, không import trực tiếp trạng thái. Đồng bộ từ Odoo, so sánh mọi ô và kiểu dữ liệu sau lưu, kiểm đủ hash và 6.524 liên kết.
- Kiểm chứng trên bản sao và DB chính: 14 kiểm tra khách/giá/địa chỉ/kho/hóa đơn/thanh toán/báo cáo đạt. Import gốc 6 bảng mới/thay đổi, 238 dòng/52 cột, tự ánh xạ và dry-run đạt. Chạy lại seed trên bản sao không tạo thêm bản ghi, không sửa chứng từ. Excel kiểm công thức/cấu hình tính toán, font và preview đạt.
- Hash chứng từ cũ và điều khoản 60 khách sỉ được đối chiếu trước/sau. Riêng 3 lô có `location_id` tính lại từ một vị trí thành nhiều vị trí sau giao hàng; đã kiểm đúng các lô giao và lượng theo quants, giữ riêng khác biệt này. Tồn giảm và bút toán mới là tác động của 24 giao dịch hoàn tất được yêu cầu.
- Mã tái lập/kiểm chứng: `seed_retail_data.py`, `verify_retail_data.py`, `verify_retail_http.py`, `verify_retail_files.py`, `export_retail_transactions.py`. Bộ dựng lại chỉ tự nạp master khách lẻ; tạo giao dịch phải bật riêng và có chốt ngày. Bằng chứng/sao lưu: `backups/baohan_retail_20261208/`. Word và `baocao/` giữ nguyên.

## Khách lẻ online và đăng ký khách sỉ Google Forms — 08/12/2026

- Đã cài `bh_website_sales` vào `baohan`: giá lẻ theo bảng giá sỉ quán cộng 10%, cửa hàng công khai và không dùng POS. Kiểm đủ 30 thành phẩm; giữ bảng giá, điều khoản và hạn mức của 60 khách cũ. Tài khoản mới/đầu mối mới không tự nhận quyền mua sỉ hoặc mua chịu.
- API nhận đăng ký vào CRM dùng token chỉ có phạm vi tiếp nhận, chạy dưới tài khoản dịch vụ không có quyền xét duyệt; có kiểm dữ liệu, mã phản hồi ổn định chống trùng, health endpoint và nhật ký. Kinh doanh liên hệ, xét duyệt, chọn/liên kết khách có sẵn hoặc tạo khách mới, cấp bảng giá và điều khoản riêng. Đơn sỉ từ checkout chờ kinh doanh xác nhận; hỗ trợ ngừng cấp quyền mua sỉ có lý do.
- Đã tạo Google Form sáu câu hỏi và bảng phản hồi riêng tư, triển khai Apps Script bridge phiên bản 1 dưới tài khoản trường. Người dùng đã đồng ý riêng quyền Forms/Sheets, endpoint bridge `Anyone` bảo vệ bằng khóa và quyền `Responder view: Anyone with the link`; quyền chỉnh sửa Form/bảng vẫn riêng tư.
- Bộ đồng bộ Node.js chạy local, tự đọc phản hồi Google rồi gọi API Odoo, dashboard loopback cổng 8075. Đã thấy health/info/poll thành công khi chưa có phản hồi. Phiên gửi Form qua giao diện bị người dùng dừng trước khi gửi: **chưa nghiệm thu toàn luồng Form → CRM bằng phản hồi thật**. Không coi 14 kiểm tra hàng đợi cô lập là bằng chứng Google thật; Telegram được hoãn, chưa xác nhận đủ ba hệ thống ngoài.
- Kiểm thử: 49 ca Odoo trên `bh_online_stage_20261208` đạt; 14 kiểm tra hàng đợi Google cô lập đạt. HTTP `baohan`: 5 vai trò, 9 biểu mẫu và 3 bundle asset đạt. Dấu đối chiếu 18 bảng giao dịch (1.070 dòng) và điều khoản 60 khách trước/sau triển khai trùng khớp, với các trường dẫn xuất/metadata được loại theo script audit đã lưu.
- Mã và tài liệu bàn giao: addon, `scripts/configure_website_sales.py`, `scripts/verify_website_sales.py`, `scripts/tests/test_google_forms_bridge.mjs`, `integrations/wholesale/` (Apps Script, schema/URL Form, dashboard, bộ đồng bộ, mẫu cấu hình). Khóa `.env`/`google.env`, runtime và backup không đưa lên GitHub. Word giữ thay đổi cục bộ, không thuộc commit code.
- Sao lưu và bằng chứng chi tiết: `backups/baohan_online_sales_20261208/`. Xem [hướng dẫn tái cấu hình](integrations/wholesale/README.md).

## Đồng bộ tài liệu Google Sheets — 08/12/2026

- Đã cập nhật README, hướng dẫn cài đặt/kiểm tra, ôn vấn đáp, kịch bản video, nguồn Markdown phần tóm tắt/Chương 1/7/9 và hướng dẫn script theo kết nối Google Sheets đã kiểm chứng.
- Ghi rõ phần đã đạt và còn thiếu: một nền tảng thật; ngân hàng/app khách mới mô phỏng, Telegram chưa cấu hình; bảng API cá nhân cần minh chứng riêng của Hải. Không đổi người phụ trách để che thiếu minh chứng.
- Theo yêu cầu mới nhất, không chỉnh hoặc commit Word. Đã hoàn nguyên chính xác phần Word của nhiệm vụ này về SHA-256 trước sửa `cbdad166fbe8566a1162188182bd60b1f727aaef9a3843c2bdf1b8e32cd4398b`; giữ các chỉnh sửa Word cục bộ có sẵn.
- Commit chỉ gồm tài liệu Markdown và bộ tích hợp Google Sheets; thay đổi checkout/seed ở công việc khác được giữ ngoài phạm vi.

## Kết nối Google Sheets thật — 07/12/2026

- Dùng tài khoản trường theo lựa chọn người dùng. Bảng riêng tư: `16ILCJW4CY4O3jZj6Rxxq5uqYWJrJQbtnwadasAX1CvE`, tab CanHan, My Drive/ChatGPT, múi giờ Asia/Bangkok, locale vi_VN.
- Apps Script đã triển khai phiên bản 2. Người dùng duyệt riêng quyền Google và endpoint Internet có khóa bảo vệ; không công khai bảng tính/máy Odoo. Khóa chỉ giữ trong Script properties/cấu hình Odoo.
- Đã bật riêng BH4 (rule 5, action 734), on_create của bh.expiry.log; việc mới tự gửi sau commit, không cần script nền. Bộ nhận kiểm tra dữ liệu, khóa ghi đồng thời và chống trùng ID. 19 kiểm tra cô lập đạt.
- Đã kiểm chứng trên Google thật: sai khóa/dữ liệu sai bị từ chối; việc tạm 47 tự gửi qua BH4; gửi lại việc 1 không tạo dòng trùng. Đã dọn đúng việc và dòng thử 47. Bảng cuối giữ bốn việc có sẵn 1, 44, 45, 46, số lượng/giá trị khớp nguồn và giữ kiểu số.
- Đây là nhật ký sự kiện lúc phát hiện, không phải tồn kho hiện tại. Webhook chuẩn Odoo timeout đọc 1 giây, không retry bền vững; cần đối chiếu bảng trước khi gửi lại. Không xác nhận toàn bộ giao dịch bất biến vì có hoạt động khác đồng thời trên database.
- Mã tái cấu hình: scripts/configure_google_sheets.py; kiểm tra: scripts/tests/test_google_sheets_webhook.mjs; hướng dẫn/biên bản: integrations/HUONG_DAN_TICH_HOP.md và integrations/evidence/google_sheets_20261207.json.
- Ngân hàng/app khách trước đó vẫn là mô phỏng; Telegram chưa cấu hình. Chưa đủ ba nền tảng thật. Word và nguồn baocao không sửa trong nhiệm vụ này.

Đọc file này trước khi làm tiếp. Hướng dẫn tự kiểm tra: HUONG_DAN_KIEM_TRA.md; cài đặt: HUONG_DAN_CAI_DAT.md; ôn vấn đáp: KIEN_THUC_VAN_DAP.md.

## Nhập CSV và kiểm chứng trước khi push — 07/12/2026

- Đã nhập thực 27 CSV / 1.433 dòng vào `baohan` bằng importer gốc Odoo; commit thành công, chỉ cập nhật External ID đã có, không tăng số bản ghi.
- Theo yêu cầu mới, bỏ cột/ghi chú nguồn khỏi gói CSV/JSON/Excel, xóa ghi chú đối tác và tắt nhóm hiển thị nguồn trên form. Quy cách sản phẩm giữ thông tin kỹ thuật. Script seed/export đã đồng bộ để lần chạy sau cho cùng kết quả.
- Gói hiện có 243 cột trên 22 model; tự ánh xạ, External ID, export và native dry-run đều đạt. 17 kiểm tra master đạt; HTTP 5 vai trò / 9 biểu mẫu đạt. Bộ kiểm thử 36 ca và luồng 30 SKU của R2 vẫn áp dụng cho các kiểm soát nghiệp vụ không thay đổi.
- Đối chiếu 18 bảng / 1.065 dòng: số tiền, số lượng và liên kết chứng từ giữ nguyên. Import làm Odoo tính lại `shipping_weight` trên 30 phiếu và `is_outdated_bom` trên 1 lệnh dùng BoM cũ; đã phục hồi backup vào DB riêng để xác minh chính xác từng trường, không ghi đè các giá trị tính đúng này bằng số 0 cũ. Khác biệt chi tiết và hash nghiệp vụ nằm trong `backups/baohan_import_20261206/`.
- Đã fast-forward 3 commit BPMN mới trên GitHub đến `2471033`, giữ nguyên sơ đồ mới; bản BPMN và đặc tả dựng cục bộ trước đồng bộ đã lưu trong backup. Commit này tập trung vào addon, cấu hình, dữ liệu và công cụ import/kiểm chứng.
- Báo cáo Word và thay đổi cục bộ trong `baocao/` tiếp tục chờ duyệt, không đưa vào commit code. Backup và tệp tạm cũng không đưa lên GitHub.

## Master data R2 và sửa lỗi nghiệp vụ — 06/12/2026

- Đã nâng cấp `bh_process_control` 19.0.2.0.0 và đồng bộ `enterprise_20261206_v2` vào `baohan` sau khi kiểm chứng trên bản sao. Odoo đã khởi động lại và đăng nhập được.
- Có 91 mã nghiệp vụ (30 FG, 45 RM, 15 PK, 1 BP), cộng dịch vụ giao hàng thành 92 sản phẩm; 60 khách, 20 NCC, 80 người liên hệ, 11 nhân sự; 89 quy tắc bổ sung; 6 trung tâm sản xuất. Thêm nước sản xuất, gelatin, mascarpone, bánh sâm panh và bột lúa mạch đen.
- Cả 30 thành phẩm có quy cách, khối lượng tịnh/cả bì, thể tích và công thức riêng theo nhóm. 30 BoM R2: 324 thành phần, 118 công đoạn, 30 dòng phụ phẩm, đạt cân bằng khối lượng và giới hạn hao hụt. Giữ 30 BoM cũ ở trạng thái lưu trữ; lệnh chưa hoàn tất còn dùng bản cũ cần lập lại/chọn R2. Không ghi lại lịch sử sản xuất.
- Đã sửa QC nguyên liệu không theo lô theo phiếu/sản phẩm và tổng lượng nhận; QC theo lô giữ kiểm đúng lô. Thêm QC lạnh/cấp đông và đơn vị °C: 5 bộ, 16 câu hỏi, 22 đáp án. Đây là ngưỡng/công thức giả định cần xác nhận khi triển khai thật.
- Địa chỉ/điện thoại/email mô phỏng đã bổ sung cho 80 công ty + 80 liên hệ theo chấp thuận của người dùng, đánh dấu nguồn giả lập, email `.example`. Tắt xác nhận nhập qua SMS/email trong môi trường local. Không tạo MST hoặc tài khoản ngân hàng giả.
- Odoo 19 tính `uom.rounding` từ `Product Unit`; đã loại trường chỉ đọc này khỏi CSV, không ghi đè giá trị tính toán. Cấu hình số lượng/khối lượng/thể tích 6 chữ số và kiểm quy đổi thùng 20 ↔ đơn vị. Khối lượng tịnh là trường tính từ dữ liệu nguồn, không nhập ngược.
- Gói bàn giao: 27 CSV UTF-8 BOM, JSON/manifest và Excel 27 sheet, tổng 1.433 dòng. Import gốc Odoo trên cả bản sao và `baohan`: 249 cột/22 model tự ánh xạ chính xác, không lỗi, đủ External ID; export gốc có đúng cấu trúc. Thứ tự nhập theo manifest; gói yêu cầu database đã bootstrap.
- Kiểm thử: 36/36 ca addon đạt trên DB riêng; 17 kiểm tra master và 13 kiểm soát nghiệp vụ đạt trên `baohan` có rollback. Luồng vai trò thật cho đủ 30 SKU đạt mua từ 20 NCC → QC/nhập → sản xuất → giao → hóa đơn, thanh toán đủ/một phần và không âm kho; chứng từ thử rollback. HTTP 5 vai trò/9 biểu mẫu và asset đều đạt.
- Hash 18 bảng giao dịch, 1.065 dòng, trước/sau trùng khớp. Ngoại lệ đối chiếu chỉ gồm metadata ghi sửa, cache hạn dùng và nhãn tên đối tác hóa đơn; giữ số tiền/số lượng/khóa liên kết. Workbook lưu/mở lại so sánh mọi ô dữ liệu, kiểm font/công thức và preview đủ 27 sheet.
- Đã dọn DB/filestore diễn tập, container bảo trì, dump/thư mục tạm và 115 cache đã xác minh có mã nguồn; giữ bản sao lưu và bằng chứng.
- Sao lưu DB/filestore và bằng chứng: `backups/baohan_business_fix_20261206_165854/`. Chưa tạo lịch sử giao dịch 6 tháng; Word/nguồn `baocao/` giữ nguyên để chờ duyệt. Các mục bên dưới là nhật ký phiên bản trước.

## Làm giàu và số hóa master data — 06/12/2026

- Theo yêu cầu làm rõ của người dùng, bước này tập trung vào master data để import, giữ lịch sử giao dịch hiện có. Mốc 6 tháng đã thống nhất là phạm vi lịch sử dự kiến; chưa tạo thêm chứng từ của cả 6 tháng trong gói master này.
- Đã sao lưu DB/filestore, phục hồi và thử trên bh_enterprise_stage_20261206 trước khi đồng bộ có chọn lọc vào baohan. Bản sao lưu: backups/baohan_enterprise_20261206_133210/.
- Master hiện có 86 mã nghiệp vụ (30 FG, 40 RM, 15 PK, 1 BP), cộng 1 dịch vụ giao hàng hệ thống; 60 khách, 20 NCC, 80 liên hệ B2B, 11 nhân sự trong Danh bạ (8 tài khoản có sẵn + 3 liên hệ), 30 BoM với 267 dòng thành phần/99 công đoạn/24 dòng phụ phẩm; 84 quy tắc bổ sung; 64 dòng giá NCC gồm 55 thông thường và 9 từ thỏa thuận mua.
- Dùng đủ 11 tên người dùng cung cấp để phân vai trong dữ liệu dự án. Giữ login/quyền, mã KH/NCC/FG/RM/PK và chứng từ. Tên đối tác tự nhiên, bỏ nhãn KH/NCC mẫu. Không tự bịa MST, điện thoại hay tài khoản ngân hàng. Dữ liệu kinh doanh vẫn là giả lập, được ghi rõ nguồn gốc trong data/README.md.
- Đã chuẩn hóa External ID bh_enterprise.*, quan hệ cha/con và thứ tự nhập; xuất 26 CSV UTF-8 BOM, Excel 26 sheet và JSON có kiểu dữ liệu, tổng 896 dòng import. Sửa cờ product_selectable và ghi route trên template để tuyến Mua/Sản xuất/MTO hiển thị và xuất đúng. Nguyên liệu/bao bì không bán có giá bán 0 thay mặc định 1 đồng.
- Kiểm tra trực tiếp: 13 kiểm chứng master/import đạt; import thử đủ 26 bảng/896 dòng, rollback và không tăng số bản ghi. Kiểm soát nghiệp vụ hiện có 13/13 đạt với rollback; HTTP 5 vai trò/6 biểu mẫu/3 bundle đạt. Workbook lưu/mở lại có cùng toàn bộ giá trị, đã kiểm font/công thức và xem preview các sheet.
- Đối chiếu SHA-256 18 bảng giao dịch trước/sau trùng khớp, 1.065 dòng. Loại trừ write_date/write_uid, hai trường cache hạn dùng theo thời gian của stock_lot và invoice_partner_display_name (tên hiển thị tự đổi theo đối tác); không loại số tiền, số lượng hoặc khóa liên kết. Quy tắc bổ sung thuộc master nên không nằm trong 18 bảng giao dịch này.
- Script: seed_enterprise_master.py, export_enterprise_master.py, export_import_files.py, export_master_workbook.mjs, verify_enterprise_master.py, audit_master_preservation.py. seed_data.py mặc định core để giữ tuần mô phỏng cũ; master mở rộng đặt BH_MASTER_SCOPE=enterprise. Rebuild bổ sung master sau demo core; không chạy rebuild trên DB cần giữ.
- Báo cáo Word và nguồn baocao giữ nguyên bản đang chờ duyệt. Không dựng lại báo cáo trong lần làm giàu master.

## Đã nâng cấp và kiểm chứng baohan — 06/12/2026

- Đã sao lưu DB bằng pg_dump định dạng custom và filestore 522 tệp; phục hồi bản dump thành DB diễn tập để xác minh bản sao lưu dùng được, thử nâng cấp/cấu hình/kiểm chứng trước khi áp dụng DB chính.
- Đã cài bh_process_control 19.0.1.0.0; nâng cấp bh_api và bh_near_expiry lên 19.0.1.1.0 trực tiếp trên baohan. Đã cấp quyền duyệt cho giám đốc, bật QC cho 29 sản phẩm, đánh dấu Khu cách ly, gắn 12 QC với phiếu/lệnh/lô theo chứng từ có sẵn, cập nhật 6 automation. Không cấp phê duyệt công nợ hoặc chứng nhận QC lịch sử.
- Đã chạy 13 kiểm chứng trực tiếp trên baohan bằng vai trò thật, toàn bộ thao tác nghiệp vụ thử rollback: kiểm quyền, 6 biểu mẫu, chặn đơn nợ quá hạn, cấm người thiếu quyền duyệt, duyệt mất hiệu lực sau sửa đơn, chặn nhập thiếu QC, nhận một phần, chặn hóa đơn sai lượng/giá, ghi sổ hóa đơn khớp, chuyển khoản trả thừa/trùng, chặn hoàn tất lệnh chưa đủ điều kiện, cấm thủ kho tự duyệt hủy.
- Đăng nhập HTTP thành công 5 vai trò (giám đốc, kinh doanh, QC, thủ kho, kế toán); tải 6 form và 3 bundle JS/CSS thành công. Dịch vụ odoo_local-odoo-1 đã hoạt động lại tại http://localhost:8069 cùng PostgreSQL.
- Đối chiếu SHA-256 dữ liệu các cột nghiệp vụ cũ của 19 bảng trước/sau nâng cấp và sau kiểm chứng: trùng khớp; loại trừ write_date/write_uid và các cột mới để cập nhật metadata. Vẫn có 26 đơn bán, 3 đơn mua, 11 lệnh sản xuất, 16 hóa đơn/điều chỉnh; không lưu chứng từ thử. Thay đổi cấu hình, liên kết truy vết mới và nhật ký đăng nhập là kết quả nâng cấp/xác minh dự kiến.
- Sau khi khởi động, cron tính lại bh_days_left và bh_remaining_pct cho 19 lô theo ngày hiện tại. Đã đối chiếu lại đủ 19 bảng với bản phục hồi từ backup: dữ liệu nghiệp vụ trùng khớp khi loại thêm hai trường thời gian tính sẵn này; hạn dùng gốc, số lượng tồn và chứng từ không đổi. Bằng chứng: business-verified.json và derived-changes.json.
- Đã thêm -d baohan vào lệnh dịch vụ để cron chỉ dùng DB chính; đã xóa DB/filestore diễn tập và container bảo trì sau xác minh.
- Bản sao lưu và biên bản: backups/baohan_process_control_20261206_124011/manifest.json (dump, filestore, dấu trước/sau, verification.json, http-verification.json, upgrade.log). Giữ bộ này để phục hồi và đối chiếu; không coi là tệp tạm.
- Script tái lập: scripts/upgrade_process_control.py, scripts/verify_process_control_upgrade.py và scripts/verify_process_control_http.py. Không dùng rebuild_all.sh để nâng cấp DB cần giữ; không chạy bộ --test-enable trên baohan.
- Báo cáo Word giữ nguyên SHA-256 cbdad166fbe8566a1162188182bd60b1f727aaef9a3843c2bdf1b8e32cd4398b; baocao/*.md chưa chỉnh tiếp, vẫn chờ người dùng duyệt.

## Kiểm soát liên quy trình — 06/12/2026 (trước nâng cấp DB)

- Đã bổ sung addon bh_process_control: duyệt công nợ theo quyền và nội dung đơn; chặn sửa cam kết trực tiếp sau xác nhận; QC gắn phiếu/lệnh/lô và lượng đạt/loại; khóa nhận/hoàn tất khi thiếu QC hoặc NVL; khóa lô hết hạn/rút kệ/thu hồi; hàng trả phải vào cách ly và kiểm lại trước giải phóng; khóa ghi sổ hóa đơn mua theo lượng nhận khi lệch NCC/giá/lượng.
- bh_api ghi đủ khoản chuyển, giữ phần trả thừa/chưa phân bổ, chặn dữ liệu tiền sai và tránh tự khớp giao dịch có nhiều số hóa đơn. bh_near_expiry ghi lượng khách đã giao chưa trả là ước lượng; hủy theo từng vị trí, chống hủy trùng; đóng việc thu hồi cần chứng từ.
- Đã đồng bộ 6 BPMN và PNG với nguồn tools/bpmn_specs.py. QT0 dùng các giai đoạn; nhánh hóa đơn NCC độc lập, thiếu NVL quay lại kiểm đủ, QC không đạt không đi tiếp vào thành phẩm bán được.
- Kiểm thử trên DB riêng bh_flow_test_20261206: 33 test đạt, 0 lỗi (bh_api: 15, bh_near_expiry: 4, bh_process_control: 14). Đã chạy đủ 9 phần seed/demo: PO P00016 đặt 2.157 quả trứng, nhận đạt 2.097, hóa đơn 2.097, BILL/2026/12/0001 giá trị 7.150.770 đã trả; QC liên kết 12 phiếu/lệnh; hàng trả giữ lô gốc, có giấy báo có; cận hạn có phiếu cách ly. Đây là số liệu kiểm thử mới, không thay số snapshot tháng 11 trong báo cáo.
- Chỉ thực thi trên DB kiểm thử, chưa cài/nâng cấp vào baohan. Khi áp dụng DB cũ phải sao lưu và nâng cấp bh_api,bh_near_expiry, cài bh_process_control rồi cập nhật quyền/flag QC/khu cách ly và automation có chọn lọc. Không chạy rebuild_all.sh trên DB cần giữ; không tự cấp bằng chứng duyệt/QC lịch sử.
- Người dùng yêu cầu duyệt trước khi sửa báo cáo: đã khôi phục Word khớp SHA-256 bản trước lần sửa, giữ nguyên các sửa cục bộ ban đầu trong baocao/*.md. Chưa áp dụng đề xuất mục tích hợp, ngoại lệ và tối ưu vào báo cáo. Chỉ sửa nội dung báo cáo sau khi người dùng duyệt.

## Đồng bộ và dọn tệp — 04/12/2026

- Đã fetch/prune và pull `main` theo `--ff-only`: HEAD trùng `origin/main` tại `279a201`; không có commit mới cần áp dụng. Đồng bộ cấu hình và checkout 5 submodule OCA đúng commit ghim; cả 5 sạch.
- Giữ nguyên 10 tệp đã sửa cục bộ trước nhiệm vụ, gồm báo cáo Word; giữ ghi chú cá nhân `PROMPT_PHIEN_MOI.md` và tài liệu/dữ liệu nguồn. Mục tiến độ này được bổ sung trong đợt dọn.
- Rà soát cấu hình Docker, manifest addon, script tái dựng DB/báo cáo và tham chiếu tài liệu; giữ toàn bộ thư mục mã nguồn theo cấu trúc repository. Đã xóa 14 tệp bytecode Python trong addon tự viết (7 thư mục `__pycache__`); mã nguồn tương ứng đều còn đủ. `.gitignore` đã chặn bytecode và các tệp tạm thường gặp.
- Đợt dọn toàn workspace và cấu trúc tổng thể được ghi tại `../../HANDOFF.md`. Không dựng lại DB, không chạy demo hoặc ghi lại báo cáo trong lần này.

## Quyết định đã chốt (18/11/2026)
- Case: Công ty TNHH Bánh Bảo Hân (cơ sở thật, MST 0314345823, TP Thủ Đức). Thông tin công khai có trích nguồn; số liệu nội bộ ghi "(giả định)". KHÔNG viết biên bản phỏng vấn giả. Bộ câu hỏi: baocao/phuluc_A_phong_van.md.
- Nhóm 3 người: 24521769 (Lê Thị Thanh Tiền), 24521817 (Đoàn Thị Thùy Trang), 24520442 (Phạm Tuấn Hải).
- Nền tảng: CHỈ Odoo 19 Community local bằng Docker (người dùng quyết định, không dùng edu online). Quality/Planning/Barcode/Studio không có trong Community.
- Không đưa website lên Internet dưới tên Bảo Hân khi chưa được doanh nghiệp đồng ý.

- Phạm vi chốt lại (18/11, bản 2 "sát thực tế"): 5 phân hệ Bán, Mua, Sản xuất, Kho, Kế toán; thiết kế theo nhịp một ngày vận hành, Odoo sản xuất dành cho QUẢN ĐỐC (thợ không dùng Odoo). Chi tiết, bảng "bỏ/sửa vì sao", chấm điểm độ khó và phân công A/B/C: RA_SOAT_QUY_TRINH.md. BPMN QT1–QT5 đã vẽ lại theo bản 2.
- ĐÃ áp dụng bản 2 lên Odoo (18/11): DB baohan dựng lại từ đầu bằng scripts/rebuild_all.sh (bản 1 sao lưu ở backups/). Dữ liệu = tuần đầu go-live 14–18/11 (scripts/README.md). Hướng dẫn kiểm tra: HUONG_DAN_KIEM_TRA.md (bản 2).
- Kỹ thuật: Odoo kiểm ngày rút khỏi kệ theo giờ thật → không giả lập lùi nhiều tuần; quy tắc bổ sung 0/0 bị Odoo xóa sau khi đặt → dùng _get_orderpoint_action như màn hình Bổ sung hàng; xác nhận PO làm Odoo tính lại ngày giao → đặt lại scheduled_date; admin tự duyệt PO → tạo bằng user muahang; OCA qc.inspection.line phải điền question_type, min/max, possible_ql_values.
- Đã kiểm trong Odoo 19 Community: không có Shop Floor (mrp_workorder) và Production Analysis (mrp.report); có Gộp lệnh, đóng lệnh không backorder, 3 mức tiêu hao; tồn dự báo trừ đơn bán; có sẵn stock_picking_batch, purchase_requisition, l10n_vn_edi_viettel (chưa cài).

## Môi trường
- odoo_local/docker-compose.yml: Postgres 16 + odoo:19.0, cổng 8069, mount ./addons và ./oca.
- DB chính: `baohan` (đã cài sale_management, purchase, stock, mrp, account, l10n_vn, crm, website_sale, base_automation, product_expiry, bh_near_expiry, bh_api, bh_process_control, theme_custom_website; tiếng Việt). Theme đã áp lên website.
- Chỉ còn DB `baohan` (DB thử bh_test, np_test đã xóa 19/11). Server chạy với `--db-filter=^baohan$ -d baohan` để API/webhook không bị hỏi chọn DB và cron chỉ chạy DB chính.
- Odoo 19: định giá kho 'Perpetual (at invoicing)' ghi bút toán kho lúc lập hóa đơn. use/removal/alert_time là số ngày TRƯỚC hạn dùng.
- Lệnh chạy từ Git Bash phải có `MSYS_NO_PATHCONV=1`. Cài/test module: `docker compose run --rm -T odoo -- -d <db> -i <module> --test-tags /<module> --stop-after-init` (cách truyền mật khẩu DB trên dòng lệnh bị bộ phân loại quyền chặn).
- Đổi SCSS mà trang vẫn báo lỗi cũ: `docker compose restart odoo` rồi xóa ir_attachment có url '/web/assets/%'. libsass của Odoo không tính được clamp() trộn rem+vw → bọc unquote("clamp(...)").
- OCA 19.0 clone ở odoo_local/oca. Người dùng đã cho phép; đã cài vào `baohan`: quality_control_oca, account_financial_report, partner_statement (+ date_range, report_xlsx, report_xlsx_helper). Bỏ mrp_multi_level vì cần stock_warehouse_calendar (repo OCA khác). Khi chạy `docker compose run ... -u/-i` trên `baohan` PHẢI kèm --addons-path có /mnt/oca/..., nếu không Odoo báo thiếu module.

## Trạng thái
| Hạng mục | Trạng thái | Vị trí |
|---|---|---|
| Chương 1 + Phụ lục A | Xong (đã sửa phạm vi kỹ thuật sang local) | baocao/chuong1.md (nằm trong Report - Nhóm 06.docx) |
| Module cận hạn | Xong, 3 test đạt | odoo_local/addons/bh_near_expiry |
| Module API + webhook ngân hàng | Xong, 12 test đạt | odoo_local/addons/bh_api |
| Theme website | Xong, làm lại bản ấm hơn với 7 ảnh bánh giấy phép Pexels/Unsplash (nguồn: static/src/img/CREDITS.md); đã kiểm desktop 1280px và mobile 375px | odoo_local/addons/theme_custom_website |
| Master data + cấu hình cơ bản | Xong: scripts/seed_data.py + seed_odoo.py (chạy lại không trùng), file import ở data/ (dry-run đạt), tài khoản thử ở data/README.md | data/, scripts/ |
| Kịch bản demo | Bản 2: scripts/demo_week.py (tuần go-live). bản 1 đã xóa | scripts/ |
| Automation Rules | BH1, BH2a/BH2b, BH3, BH5; BH4 đã bật cho Google Sheets thật từ 07/12/2026 | scripts/automation_rules.py |
| Tích hợp hệ thống ngoài | Google Sheets đã kết nối thật và kiểm chứng tự gửi/chống trùng; ngân hàng/app khách mới mô phỏng HTTP; Telegram có code, chưa cấu hình | integrations/ |
| BPMN 5 quy trình | Xong (QT3 vẽ lại theo mẻ hằng ngày, thêm QT5 kế toán công nợ): bpmn/QT1–QT4 .bpmn + .png xem trước (tools/bpmn_gen.py, tools/bpmn_specs.py); bpmn-js nạp 0 cảnh báo. Ảnh nộp bài nên xuất lại từ Camunda Modeler desktop | bpmn/ |
| Báo cáo đầy đủ | Xong bản 1: baocao/00_mo_dau … chuong9, tham khảo, phụ lục → Report - Nhóm 06.docx (tools/md2docx.py, mục lục tự động). Ảnh: tools/chup_man_hinh.py → baocao/hinh | baocao/, Report - Nhóm 06.docx |
| Hướng dẫn cài đặt, làm lại, quay video | Xong: HUONG_DAN_CAI_DAT.md | |
| Tài liệu ôn vấn đáp | Xong: KIEN_THUC_VAN_DAP.md | |
| API cá nhân 3 bạn | Xong, chạy thật: bh_api (api_demo_calls.py), JSON-2 và XML-RPC (scripts/api_ca_nhan/). API key thử: tham số bh_demo.api_key_admin | scripts/ |
| Ảnh chụp màn hình | 46 ảnh tự động (Playwright + Edge), admin/admin local | baocao/hinh |

Công cụ: tools/md2docx.py dựng docx từ markdown theo style file Chương 1 gốc.

Lưu ý kỹ thuật thêm:
- Server action của Automation chạy trong sandbox: không gán thuộc tính (`rec.x = ...`), dùng `rec.write({...})`; không gọi hàm bắt đầu bằng `_`.
- OCA quality_control 19.0: `unlink`/`action_cancel` chỉ chạy từng bản ghi; product_id của phiếu QC tính từ `object_id` ('product.product,<id>').
- Trạng thái 'done' của phiếu kho được ghi 2 lần nên quy tắc on_state_set có thể chạy 2 lần: code BH1 đã chống trùng.

- 18/11 tối: kiểm tra lại toàn hệ thống (33 màn hình), sửa Khu cách ly ra ngoài Tồn kho + bước cách ly lô; gán nhân viên kinh doanh, mua hàng; TK tồn kho thành phẩm 155 (trước đó giá vốn ghi Có 152). Đã dựng lại DB bằng rebuild_all.sh sau các sửa này.
- 19/11: dọn thư mục – đã chuyển vào Thùng rác: file khóa Word, __pycache__, bpmn/kiem_tra_bpmn.html, Chuong1_BaoHan.docx, scripts/demo_transactions.py, KIEM_TRA_YEU_CAU.md, ../DANH_GIA_DE_TAI_va_DE_XUAT.md, backups/baohan_ban1 (dump bản 1). Đã drop DB bh_test, np_test.

- 19/11: repo git tại DoAn_HoanChinh (remote tienlelttt/IS336_Odoo, OCA là submodule, đã push nhánh main 19/11). Đã điền tên Đoàn Thị Thùy Trang (24521817), Phạm Tuấn Hải (24520442) vào bìa, chương 9, README; dựng lại docx. Còn thiếu: gán quy trình/vai trò và % đóng góp ở chương 9. Phụ lục B đã viết thành phỏng vấn mô phỏng 32 câu (ghi rõ là mô phỏng, không phải lời doanh nghiệp), số liệu khớp Chương 1 và seed_data; sửa ví dụ BoM Chương 1 thành 23 kg bột/100 ổ cho khớp DB.

- 19/11 (phiên sau): đã điền phân công chương 9 theo lựa chọn của nhóm: A – Đoàn Thị Thùy Trang (QT1, phải thu, bh_api, website), B – Lê Thị Thanh Tiền (QT3, cận hạn, JSON-2), C – Phạm Tuấn Hải (QT2, kho/kiểm kê, phải trả, Automation, XML-RPC); đóng góp Tiền 34%, Trang 33%, Hải 33%. Ghi tên vào bảng API 7.4.2, README, RA_SOAT mục 6.2 (Website chuyển sang A). Đã dựng lại docx. Việc tiếp: mở Word cập nhật mục lục, soát trang, xuất PDF.
- 19/11: đổi định dạng báo cáo theo mẫu IS201 người dùng chỉ định (Drive, file 57 MB ở DoAn_Nhom6/, ngoài repo): tools/tao_mau_bao_cao.py tạo tools/mau_bao_cao.docx (bìa có khung, logo; lề 3,5/2/3/3,5 cm; số trang từ chương 1). Bỏ baocao/00_bia.md (bìa nằm trong mẫu, có thêm dòng GV hướng dẫn). Phần đầu theo mẫu: Lời cảm ơn → Nhận xét GV → Bảng phân công, đánh giá → Mục lục → Danh mục hình (52 hình, style Caption) → Tóm tắt. Không có danh mục bảng vì bảng chưa có chú thích. Người dùng yêu cầu chỉ làm Word, KHÔNG xuất PDF. Chưa soát hiển thị trong Word.
- 19/11: sửa định dạng theo phản hồi: danh sách thụt treo 0,9 cm giãn 1,5 (bỏ List Paragraph của mẫu); bảng vừa khổ 15,5 cm, cột theo độ dài chữ, lặp dòng tiêu đề, chữ trong ô giãn 1,15; ảnh rộng 15,5 cm. Chú thích 'Hình x.y:' và 'Bảng x.y:' đánh số bằng trường SEQ (
 1 đầu mỗi chương); 58 bảng có chú thích (dòng 'Bảng: ...' trong md; bảng phân công ở trang đầu không đánh số như mẫu); Danh mục hình, Danh mục bảng là TOC \c. Logo mờ nền trang là của header mẫu, giữ nguyên.
- 19/11: theo phản hồi: chữ trong bảng 13 (bằng thân bài), dòng tiêu đề bảng canh giữa; ô có nhiều ý ngăn bằng '; ' tự tách mỗi ý một dòng có '-'; gạch đầu dòng thân bài đổi '•' thành '-'. Commit không kèm dòng Co-Authored-By (quy tắc CLAUDE.md của người dùng); đã viết lại 4 commit chưa push để bỏ dòng này.
- 19/11: so với báo cáo Nhóm 10 (../Report - Nhóm 10.pdf), đã bổ sung: danh mục từ viết tắt; mục 1.11 các bên liên quan và nhân sự dự án; mục 1.12 sản phẩm chuyển giao và tiêu chí thành công; mục 2.2.5 ưu, nhược điểm Odoo; mục 3.8 BPMN tổng quan hệ thống (bpmn/QT0_tong_quan.bpmn + .png, phần tử callActivity cho 5 quy trình con) kèm bảng đặc tả. Phỏng vấn mô phỏng chuyển từ Phụ lục B lên mục 1.6 (trước quy trình hiện tại 1.7 và bài toán 1.8), Phụ lục B chỉ còn mẫu biên bản; mục 1.6-1.10 cũ đánh lại thành 1.7-1.11, căn cứ pháp lý thành 1.13. Sửa mục tiêu kiểm kê bỏ 'quét mã vạch' (Barcode ngoài phạm vi). BPMN QT0 chưa mở thử bằng Camunda desktop.
- 19/11: BPMN vẽ lại kiểu sơ đồ mẫu người dùng đưa (../Quy trình bán hàng.bpmn): ảnh trắng đen; khách hàng, nhà cung cấp, ngân hàng là pool riêng nối bằng message flow (nét đứt); công ty có message start event 'Nhận đơn'; biểu tượng user/service/send như Camunda thay cho chữ; bộ sinh tự chọn đường tránh hộp, nhánh cổng ra từ đỉnh riêng, nhãn cổng tránh đường. QT4 sắp lại lane (kiểm kê ở lane dưới), nhánh giảm giá có kết thúc riêng. Trong Word mỗi sơ đồ BPMN nằm trên trang ngang riêng (section ngang, số trang chạy tiếp). Chưa mở thử bằng Camunda desktop.
- 19/11: nhóm chốt lại phân công (thay bản A/B/C trước): Tiền – QT1 Bán hàng, bh_api REST tạo đơn bán, kiểm luồng app đặt hàng, chốt BPMN, gom Word, ZIP bh_api; Hải – QT3 Sản xuất + QT4 Kho (video Sản xuất), JSON-2, dữ liệu demo, đóng gói bh_near_expiry, Telegram; Trang – QT2 Mua hàng + QT5 Công nợ (video Mua hàng), XML-RPC tạo RFQ, Automation QC, Google Sheets, website. Ranh giới QT1/QT5: QT1 dừng ở hóa đơn + tiền mặt; QT5 gồm trả sau, webhook, nhắc nợ, chặn đơn, trả NCC. Đóng góp 34/33/33. Đã sửa trang đầu, 1.11, 7.4.2, 9.1, README, RA_SOAT, docstring script API.
- 19/11: viết KICH_BAN_VIDEO.md (kịch bản bấm và lời nói từng bước cho Tiền QT1, Trang QT2, Hải QT3), đã chạy thử trọn 3 luồng bằng tài khoản vai trò có rollback. Phát hiện và sửa: quản đốc không bấm được 'Đơn hàng' ở Bổ sung hàng (thiếu quyền ghi/xóa stock.warehouse.orderpoint) → thêm ir.model.access bh_orderpoint_mrp_manager trong seed_odoo.py và áp vào DB. kinhdoanh1 chỉ thấy khách của mình (KH03 thuộc kinhdoanh2) nên video dùng kinhdoanh2. Bảng phân công ghi rõ phần xây dựng hệ thống của Tiền; giữ 34/33/33 theo quyết định của nhóm.
- 19/11 (chiều): đổi trưởng nhóm sang Phạm Tuấn Hải, chia lại: Tiền – QT1, REST bh_api, kiểm luồng app đặt hàng, chốt dữ liệu demo chung, chốt mẫu BPMN trắng đen, gom tài liệu/dựng Word, ZIP bh_api; Hải – QT3+QT4 (video SX), JSON-2, kiểm thử+đóng gói bh_near_expiry, Telegram, điều phối; Trang – QT2+QT5 (video MH), XML-RPC tạo RFQ, Automation QC, Google Sheets, website, hoàn thiện báo cáo. Xây dựng/cấu hình hệ thống ghi là phần chung. Đóng góp Hải 34, Tiền 33, Trang 33. Đã sửa 9.1, trang đầu, 1.11, README, RA_SOAT 6.2. Đã dựng lại docx.
