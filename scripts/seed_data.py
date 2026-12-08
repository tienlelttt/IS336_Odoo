# Master data của case Bảo Hân. Thông tin công ty là thông tin công khai; còn lại là GIẢ ĐỊNH phục vụ học tập.
# Tên nhân sự do người dùng cung cấp; vai trò, đối tác và giao dịch là bộ dữ liệu dự án giả lập.
# File được dùng bởi seed_odoo.py (nạp vào Odoo) và export_import_files.py (xuất CSV/XLSX cho phần Import).

COMPANY = {
    "name": "Công ty TNHH Bánh Bảo Hân",
    "vat": "0314345823",
    "street": "86 Đường 11, KP.5, P. Linh Xuân",
    "street2": "Xưởng: 71 Đường 20, KP.4, P. Hiệp Bình Chánh",
    "city": "TP. Thủ Đức, TP. Hồ Chí Minh",
    "phone": "(028) 6274 7929",
    "email": "kinhdoanh@baohan.local",
    "website": "http://localhost:8069",
}

# Mật khẩu thử nghiệm cho môi trường local (không dùng khi triển khai thật).
TEST_PASSWORD = "BaoHan#2026"

# login, tên, chức danh, danh sách xmlid nhóm quyền
USERS = [
    ("giamdoc@baohan.local", "Nguyễn Tuấn Vũ", "Giám đốc", [
        "sales_team.group_sale_manager", "purchase.group_purchase_manager", "stock.group_stock_manager",
        "mrp.group_mrp_manager", "account.group_account_manager", "quality_control_oca.group_quality_control_manager",
        "bh_process_control.group_bh_approver"]),
    ("kinhdoanh1@baohan.local", "Nguyễn Trần Thủy Tiên", "Nhân viên kinh doanh", ["sales_team.group_sale_salesman"]),
    ("kinhdoanh2@baohan.local", "Lê Thị Thanh Tiền", "Trưởng nhóm kinh doanh", ["sales_team.group_sale_salesman_all_leads"]),
    ("muahang@baohan.local", "Đoàn Thị Thùy Trang", "Nhân viên mua hàng", ["purchase.group_purchase_user", "stock.group_stock_user"]),
    ("quandoc@baohan.local", "Nguyễn Tuấn Hải", "Quản đốc sản xuất", ["mrp.group_mrp_manager", "stock.group_stock_user"]),
    ("qc@baohan.local", "Bùi Phan Giáng Trân", "Nhân viên QC", ["quality_control_oca.group_quality_control_user", "stock.group_stock_user"]),
    ("thukho@baohan.local", "Nguyễn Minh Tiến", "Thủ kho", ["stock.group_stock_user"]),
    ("ketoan@baohan.local", "Nguyễn Thị Thùy Trâm", "Kế toán", ["account.group_account_manager", "account.group_account_readonly", "sales_team.group_sale_salesman_all_leads",
                                                               "purchase.group_purchase_user"]),
]

# Vị trí kho con dưới WH/Stock
LOCATIONS = ["Kho khô", "Kho mát", "Kho bao bì", "TP nhiệt độ thường", "TP lạnh", "TP đông", "Khu cách ly"]

# tên nhóm, nhóm cha, vị trí cất (putaway), FEFO?
CATEGORIES = [
    ("Thành phẩm", None, None, True),
    ("Bánh mì tươi", "Thành phẩm", "TP nhiệt độ thường", True),
    ("Bánh ngọt", "Thành phẩm", "TP nhiệt độ thường", True),
    ("Bánh lạnh", "Thành phẩm", "TP lạnh", True),
    ("Bánh khô", "Thành phẩm", "TP nhiệt độ thường", True),
    ("Cấp đông", "Thành phẩm", "TP đông", True),
    ("Nguyên vật liệu", None, None, True),
    ("NVL khô", "Nguyên vật liệu", "Kho khô", True),
    ("NVL mát", "Nguyên vật liệu", "Kho mát", True),
    ("Bao bì", None, "Kho bao bì", False),
    ("Phụ phẩm", None, "Kho khô", False),
]

# mã, tên, nhóm, giá bán sỉ (VND), hạn dùng (ngày), có bán web?
FINISHED = [
    ("FG01", "Bánh mì Hoppi (gói 6 cái)", "Bánh mì tươi", 22000, 5, True),
    ("FG02", "Bánh mì sandwich trắng 400g", "Bánh mì tươi", 25000, 5, True),
    ("FG03", "Bánh mì sandwich đen 400g", "Bánh mì tươi", 32000, 5, True),
    ("FG04", "Bánh mì nguyên cám 400g", "Bánh mì tươi", 35000, 5, True),
    ("FG05", "Bông lan cắt lát OEM (hộp 10 miếng)", "Bánh ngọt", 38000, 30, False),
    ("FG06", "Bánh tiệc trà (khay 20 cái)", "Bánh ngọt", 85000, 15, True),
    ("FG07", "Bánh lạnh mousse (hộp 6 cái)", "Bánh lạnh", 90000, 3, True),
    ("FG08", "Cookies bơ socola (túi 250g)", "Bánh khô", 45000, 180, True),
    ("FG09", "Đế pizza nhỏ 18cm (gói 5)", "Cấp đông", 20000, 180, True),
    ("FG10", "Đế pizza lớn 28cm (gói 3)", "Cấp đông", 28000, 180, True),
    ("FG11", "Pizza xúc xích 18cm", "Cấp đông", 39000, 180, True),
    ("FG12", "Vỏ bánh tart (khay 24)", "Cấp đông", 55000, 180, True),
]
FG_IMAGES = {"FG01": "hero_bakery.jpg", "FG03": "oven.jpg", "FG05": "cakes.jpg", "FG12": "cookies.jpg", "FG02": "bread_sliced.jpg", "FG04": "bread_sliced.jpg", "FG06": "cakes.jpg", "FG07": "cakes.jpg",
             "FG08": "cookies.jpg", "FG11": "pizza.jpg", "FG09": "pizza.jpg", "FG10": "pizza.jpg"}

# mã, tên, nhóm, đơn vị (kg/L/Đơn vị), giá mua, hạn dùng (0 = không theo lô), mã NCC, min, max
RAW = [
    ("RM01", "Bột mì số 11", "NVL khô", "kg", 18000, 180, "NCC01", 200, 600),
    ("RM02", "Bột mì số 8 (bánh ngọt)", "NVL khô", "kg", 20000, 180, "NCC01", 80, 250),
    ("RM03", "Đường cát trắng", "NVL khô", "kg", 22000, 0, "NCC01", 80, 250),
    ("RM04", "Muối tinh", "NVL khô", "kg", 8000, 0, "NCC01", 10, 40),
    ("RM05", "Men khô instant", "NVL khô", "kg", 120000, 365, "NCC02", 5, 20),
    ("RM06", "Bột nở", "NVL khô", "kg", 90000, 365, "NCC02", 3, 10),
    ("RM07", "Bơ lạt", "NVL mát", "kg", 210000, 120, "NCC03", 20, 60),
    ("RM08", "Trứng gà", "NVL mát", "Đơn vị", 3200, 21, "NCC04", 1000, 3000),
    ("RM09", "Sữa tươi không đường", "NVL mát", "L", 32000, 10, "NCC03", 30, 100),
    ("RM10", "Kem tươi whipping", "NVL mát", "L", 120000, 30, "NCC03", 10, 30),
    ("RM11", "Phô mai mozzarella", "NVL mát", "kg", 190000, 60, "NCC03", 10, 30),
    ("RM12", "Xúc xích", "NVL mát", "kg", 110000, 45, "NCC05", 10, 40),
    ("RM13", "Sốt cà chua pizza", "NVL khô", "kg", 60000, 180, "NCC05", 10, 30),
    ("RM14", "Dầu ăn", "NVL khô", "L", 45000, 0, "NCC01", 20, 60),
    ("RM15", "Socola chip", "NVL khô", "kg", 180000, 365, "NCC02", 5, 20),
    ("RM16", "Bột cacao", "NVL khô", "kg", 150000, 365, "NCC02", 5, 15),
    ("RM17", "Ngũ cốc nguyên cám", "NVL khô", "kg", 40000, 180, "NCC01", 20, 60),
    ("PK01", "Túi in nhãn bánh mì", "Bao bì", "Đơn vị", 600, 0, "NCC06", 2000, 8000),
    ("PK02", "Hộp nhựa bánh ngọt", "Bao bì", "Đơn vị", 2500, 0, "NCC06", 300, 1000),
    ("PK03", "Khay giấy", "Bao bì", "Đơn vị", 1500, 0, "NCC06", 300, 1000),
    ("PK04", "Túi zip cookies", "Bao bì", "Đơn vị", 1200, 0, "NCC06", 300, 1000),
    ("PK05", "Thùng carton", "Bao bì", "Đơn vị", 6000, 0, "NCC06", 100, 400),
    ("PK06", "Màng co đế pizza", "Bao bì", "Đơn vị", 400, 0, "NCC06", 500, 2000),
]
BYPRODUCT = ("BP01", "Vụn bánh (phụ phẩm)", "Phụ phẩm", "kg", 5000)

# mã, tên, chi phí/giờ, công suất song song
WORKCENTERS = [
    ("WC01", "Khu trộn và nhào", 180000, 1),
    ("WC02", "Phòng ủ bột", 60000, 2),
    ("WC03", "Lò nướng đối lưu", 250000, 1),
    ("WC04", "Khu làm nguội và đóng gói", 150000, 1),
    ("WC05", "Tủ cấp đông nhanh", 120000, 1),
]

# BoM cho 1 mẻ (bản 2: định mức theo khối lượng thực tế, tối đa 4 công đoạn):
# mã TP, SL mẻ, [(mã NVL, SL)], [(tên công đoạn, mã WC, phút/mẻ)], phụ phẩm kg
# Ví dụ FG02: ổ 400 g cần ~230 g bột → 100 ổ ~23 kg bột (đúng 1 cối trộn 25 kg).
BOMS = [
    ("FG01", 100, [("RM01", 18), ("RM03", 2.2), ("RM04", .3), ("RM05", .25), ("RM07", 1.6), ("RM08", 30), ("RM09", 4),
                   ("PK01", 100), ("PK05", 5)],
     [("Chuẩn bị và trộn", "WC01", 40), ("Ủ bột", "WC02", 90), ("Nướng", "WC03", 30), ("Làm nguội, đóng gói", "WC04", 60)], 0),
    ("FG02", 100, [("RM01", 23), ("RM03", 1.5), ("RM04", .45), ("RM05", .3), ("RM07", 1.5), ("RM09", 5), ("PK01", 100), ("PK05", 5)],
     [("Chuẩn bị và trộn", "WC01", 40), ("Ủ bột", "WC02", 90), ("Nướng", "WC03", 40), ("Làm nguội, cắt lát, đóng gói", "WC04", 60)], 1),
    ("FG03", 100, [("RM01", 16), ("RM17", 6), ("RM16", .8), ("RM03", 1.8), ("RM04", .45), ("RM05", .3), ("RM07", 1.2),
                   ("PK01", 100), ("PK05", 5)],
     [("Chuẩn bị và trộn", "WC01", 40), ("Ủ bột", "WC02", 90), ("Nướng", "WC03", 40), ("Làm nguội, cắt lát, đóng gói", "WC04", 60)], 1),
    ("FG04", 100, [("RM01", 12), ("RM17", 11), ("RM03", 1.2), ("RM04", .45), ("RM05", .3), ("RM14", 1), ("PK01", 100), ("PK05", 5)],
     [("Chuẩn bị và trộn", "WC01", 40), ("Ủ bột", "WC02", 100), ("Nướng", "WC03", 45), ("Làm nguội, cắt lát, đóng gói", "WC04", 60)], 1),
    ("FG05", 100, [("RM02", 7), ("RM03", 7), ("RM08", 280), ("RM09", 4), ("RM14", 3), ("RM06", .2), ("PK02", 100), ("PK05", 5)],
     [("Chuẩn bị và trộn", "WC01", 40), ("Nướng", "WC03", 40), ("Làm nguội, cắt, đóng hộp", "WC04", 60)], .8),
    ("FG06", 50, [("RM02", 6), ("RM03", 4), ("RM07", 3), ("RM08", 100), ("RM10", 2), ("PK03", 50), ("PK05", 3)],
     [("Chuẩn bị và trộn", "WC01", 40), ("Nướng", "WC03", 40), ("Trang trí, đóng khay", "WC04", 60)], 0),
    ("FG07", 50, [("RM02", 1.5), ("RM03", 3), ("RM08", 50), ("RM10", 6), ("RM09", 3), ("RM16", .5), ("PK02", 50)],
     [("Chuẩn bị đế và kem", "WC01", 40), ("Làm lạnh định hình", "WC05", 180), ("Đóng hộp", "WC04", 30)], 0),
    ("FG08", 100, [("RM02", 10), ("RM07", 6), ("RM03", 6), ("RM08", 50), ("RM15", 3), ("PK04", 100), ("PK05", 5)],
     [("Chuẩn bị và trộn", "WC01", 30), ("Nướng", "WC03", 60), ("Làm nguội, đóng túi", "WC04", 45)], .3),
    ("FG09", 100, [("RM01", 25), ("RM05", .3), ("RM04", .4), ("RM14", 1.5), ("PK06", 100), ("PK05", 4)],
     [("Chuẩn bị, cán đế", "WC01", 30), ("Nướng sơ", "WC03", 40), ("Cấp đông", "WC05", 120), ("Đóng gói", "WC04", 45)], 0),
    ("FG10", 100, [("RM01", 36), ("RM05", .45), ("RM04", .6), ("RM14", 2.2), ("PK06", 100), ("PK05", 6)],
     [("Chuẩn bị, cán đế", "WC01", 35), ("Nướng sơ", "WC03", 45), ("Cấp đông", "WC05", 120), ("Đóng gói", "WC04", 45)], 0),
    ("FG11", 100, [("RM01", 9), ("RM05", .12), ("RM13", 4), ("RM11", 5), ("RM12", 5), ("PK06", 100), ("PK05", 5)],
     [("Làm đế", "WC01", 40), ("Phủ nhân", "WC04", 50), ("Nướng", "WC03", 30), ("Cấp đông", "WC05", 120)], 0),
    ("FG12", 50, [("RM02", 9), ("RM07", 4.5), ("RM03", 2), ("RM08", 40), ("PK03", 50), ("PK05", 3)],
     [("Chuẩn bị và trộn", "WC01", 30), ("Ép khuôn", "WC04", 60), ("Nướng", "WC03", 40), ("Cấp đông", "WC05", 120)], .2),
]

# Kế hoạch sản xuất: bánh tươi làm theo nhu cầu đơn (min = max = 0, quản đốc chốt), hàng trữ theo min/max,
# OEM làm theo đơn (MTO). mã TP: (kiểu, min, max)
FG_PLANNING = {
    "FG01": ("tuoi", 0, 0), "FG02": ("tuoi", 0, 0), "FG03": ("tuoi", 0, 0), "FG04": ("tuoi", 0, 0),
    "FG07": ("tuoi", 0, 0), "FG06": ("tru", 10, 30), "FG05": ("oem", 0, 0),
    "FG08": ("tru", 100, 300), "FG09": ("tru", 100, 300), "FG10": ("tru", 100, 300),
    "FG11": ("tru", 100, 300), "FG12": ("tru", 50, 150),
}

# Tuyến giao (nhãn khách hàng)
ROUTES = ["Tuyến 1 - Linh Xuân - Linh Trung", "Tuyến 2 - Hiệp Bình - Tam Bình", "Tuyến 3 - Thủ Đức - Bình Thạnh"]

# Hợp đồng giá theo quý với NCC chính (thỏa thuận mua hàng): mã NCC, [(mã NVL, số lượng dự kiến quý, giá)]
BLANKET_ORDERS = [
    ("NCC01", [("RM01", 6000, 17500), ("RM02", 1500, 19500), ("RM03", 1500, 21500), ("RM14", 300, 44000), ("RM17", 800, 39000)]),
    ("NCC03", [("RM07", 500, 205000), ("RM09", 800, 31000), ("RM10", 200, 118000)]),
    ("NCC04", [("RM08", 40000, 3100)]),
]

# Quy tắc cận hạn riêng theo nhóm (bổ sung cho quy tắc chung 50/30/15 có sẵn trong module):
# nhóm, mức, ngưỡng % còn lại, % giảm giá, hướng dẫn
EXPIRY_RULES = [
    ("Bánh mì tươi", "recall", 40, 0, "Bánh mì còn ≤ 2 ngày: thu hồi ở chuyến giao sau, không bán tiếp."),
    ("Bánh lạnh", "recall", 34, 0, "Bánh lạnh còn ≤ 1 ngày: thu hồi, cách ly."),
    ("NVL mát", "watch", 50, 0, "Ưu tiên cấp lô này cho sản xuất trước."),
    ("NVL mát", "recall", 15, 0, "Không dùng cho sản xuất, chuyển Khu cách ly, báo NCC."),
]

# Bảng giá: tên, % giảm so với giá niêm yết
PRICELISTS = [("Giá sỉ quán", 0), ("Giá siêu thị - bếp ăn", 5), ("Giá OEM theo hợp đồng", 8)]

# Nhà cung cấp: mã, tên, nhóm hàng
VENDORS = [
    ("NCC01", "Nguyên liệu An Phú"),
    ("NCC02", "Phụ gia Tân Thành"),
    ("NCC03", "Bơ sữa Thanh Bình"),
    ("NCC04", "Trứng gia cầm Phú An"),
    ("NCC05", "Thực phẩm Minh Phát"),
    ("NCC06", "Bao bì An Khang"),
]
VENDOR_LEAD_DAYS = {"NCC01": 2, "NCC02": 3, "NCC03": 1, "NCC04": 1, "NCC05": 2, "NCC06": 5}

# Khách hàng: mã, tên, bảng giá, điều khoản (immediate/30), hạn mức nợ, tuyến (0-2), trả tiền mặt cho tài xế?
CUSTOMERS = [
    ("KH01", "Quán cà phê Mộc", "Giá sỉ quán", "immediate", 0, 0, True),
    ("KH02", "Chuỗi trà sữa Lá Xanh", "Giá sỉ quán", "immediate", 10000000, 0, False),
    ("KH03", "Siêu thị mini Hiệp Bình", "Giá siêu thị - bếp ăn", "30", 30000000, 1, False),
    ("KH04", "Suất ăn công nghiệp An Phúc", "Giá siêu thị - bếp ăn", "30", 80000000, 1, False),
    ("KH05", "Bếp ăn học đường Linh Trung", "Giá siêu thị - bếp ăn", "30", 30000000, 2, False),
    ("KH06", "Thương hiệu bánh OEM Sao Mai", "Giá OEM theo hợp đồng", "30", 120000000, 2, False),
    ("KH07", "Tạp hóa Bà Sáu", "Giá sỉ quán", "immediate", 0, 0, True),
    ("KH08", "Quán cà phê Sân Thượng", "Giá sỉ quán", "immediate", 0, 2, True),
]

# Đơn cố định hằng ngày (thứ 2 = 0 … thứ 6 = 4): mã KH: {thứ: [(mã SP, SL)]}; None = mọi ngày làm việc
STANDING_ORDERS = {
    "KH01": {None: [("FG01", 10), ("FG02", 6)]},
    "KH02": {0: [("FG06", 2), ("FG08", 10)], 3: [("FG06", 2), ("FG08", 10)]},
    "KH03": {0: [("FG02", 30), ("FG03", 20), ("FG08", 20), ("FG11", 20)], 3: [("FG02", 30), ("FG03", 20), ("FG08", 20)]},
    "KH04": {None: [("FG01", 120), ("FG02", 60)]},
    "KH05": {None: [("FG01", 80)]},
    "KH07": {None: [("FG01", 10), ("FG04", 5)]},
    "KH08": {None: [("FG07", 2), ("FG02", 4)]},
}

# Phiếu kiểm tra chất lượng (OCA quality_control): tên, [(câu hỏi, loại, min, max, đơn vị)]
QC_TESTS = [
    ("Kiểm nguyên liệu mát đầu vào", [
        ("Nhiệt độ hàng khi nhận (°C)", "quantitative", 0, 5, None),
        ("Bao bì nguyên vẹn, không rò rỉ", "qualitative", None, None, None),
        ("Hạn dùng còn ít nhất 2/3", "qualitative", None, None, None)]),
    ("Kiểm nguyên liệu khô đầu vào", [
        ("Bao bì khô, không ẩm mốc, không côn trùng", "qualitative", None, None, None),
        ("Có số lô và hạn dùng trên bao", "qualitative", None, None, None)]),
    ("Kiểm mẫu thành phẩm theo lô", [
        ("Nhiệt độ lõi bánh sau nướng (°C, que đo)", "quantitative", 92, 99, None),
        ("Cảm quan: màu vỏ, mùi, ruột bánh đạt", "qualitative", None, None, None),
        ("Khối lượng mẫu trong dung sai ±3%", "qualitative", None, None, None),
        ("Nhãn đủ ngày sản xuất, hạn dùng, số lô", "qualitative", None, None, None)]),
]

# Bản core giữ kịch bản tuần cũ tái lập được; bản enterprise nạp bằng seed_enterprise_master.py.
import os as _master_os
if _master_os.environ.get("BH_MASTER_SCOPE", "core") == "enterprise":
    # Danh mục vận hành mở rộng, phiên bản 2026-12. Không phải hồ sơ giao dịch của doanh nghiệp thật.
    # Giữ mã FG/RM/PK/KH/NCC cũ để bảo toàn liên kết chứng từ đã có.
    STAFF_CONTACTS = [
        ("NS09", "Hồ Thị Phương Thùy", "Điều phối giao hàng"),
        ("NS10", "Nguyễn Tiến An", "Tài xế tuyến 1"),
        ("NS11", "Hồ Thanh Tùng", "Tài xế tuyến 2 và 3"),
    ]
    VENDORS = [
        ("NCC01", "Nguyên liệu An Phú"), ("NCC02", "Phụ gia Tân Thành"),
        ("NCC03", "Bơ sữa Thanh Bình"), ("NCC04", "Trứng gia cầm Phú An"),
        ("NCC05", "Thực phẩm Minh Phát"), ("NCC06", "Bao bì An Khang"),
        ("NCC07", "Hạt và ngũ cốc Bình Minh"), ("NCC08", "Chocolate Thiên Hương"),
        ("NCC09", "Trái cây chế biến An Nhiên"), ("NCC10", "Nguyên liệu bánh Hưng Thịnh"),
        ("NCC11", "Sữa và kem Ngọc Hà"), ("NCC12", "Thực phẩm đông lạnh Việt An"),
        ("NCC13", "Bao bì giấy Phúc Lộc"), ("NCC14", "Bao bì thực phẩm Thành Đạt"),
        ("NCC15", "Gia vị Ánh Dương"), ("NCC16", "Bột và tinh bột Đại Phát"),
        ("NCC17", "Thực phẩm xanh Vườn Việt"), ("NCC18", "Nguyên liệu Nhật Minh"),
        ("NCC19", "Dụng cụ và bao gói Hoàng Gia"), ("NCC20", "Nông sản Hòa Phú"),
    ]
    VENDOR_LEAD_DAYS.update({f"NCC{i:02}": 1 + i % 4 for i in range(7, 21)})
    CUSTOMERS = [(c, n.replace(" (KH mẫu)", "").replace("Bếp ăn công nghiệp KCN", "Suất ăn công nghiệp An Phúc")
                  .replace("Trường THPT Linh Trung", "Bếp ăn học đường Linh Trung"), *rest)
                 for c, n, *rest in CUSTOMERS]
    CUSTOMER_NAMES = [
        "Cà phê Tháng Sáu", "Cà phê An Nhiên", "Cà phê Góc Nhỏ", "Cà phê Bình Minh",
        "Cà phê Mây Trắng", "Cà phê Phố Vườn", "Cà phê Lộc Vừng", "Cà phê Hiên Nhà",
        "Trà sữa An Hòa", "Trà sữa Mộc Trà", "Trà sữa Nhà Lá", "Trà sữa Hạ Vàng",
        "Tạp hóa Minh Châu", "Tạp hóa Thanh Hà", "Tạp hóa Phúc An", "Tạp hóa Hồng Phát",
        "Tạp hóa Ngọc Mai", "Tạp hóa Gia Hân", "Tạp hóa Tuấn Phong", "Tạp hóa Bảo Ngọc",
        "Siêu thị mini An Khang", "Siêu thị mini Phú Thịnh", "Siêu thị mini Bình An", "Siêu thị mini Đông Hòa",
        "Siêu thị mini Tân Lộc", "Siêu thị mini Gia Phúc", "Bếp ăn Thành Công", "Bếp ăn Hòa Bình",
        "Bếp ăn Phúc Thịnh", "Bếp ăn Đại An", "Bếp ăn Minh Tâm", "Bếp ăn Tân Phát",
        "Bếp ăn học đường Hoa Mai", "Bếp ăn học đường Tuổi Xanh", "Bếp ăn học đường Mặt Trời", "Bếp ăn học đường An Bình",
        "Bánh và cà phê Hương Quê", "Bánh và cà phê Nắng Mai", "Bánh và cà phê Mộc An", "Bánh và cà phê Trúc Xanh",
        "Bánh và cà phê Cỏ Thơm", "Bánh và cà phê Vườn Nhỏ", "Tiệm bánh Lam Anh", "Tiệm bánh Khánh Linh",
        "Tiệm bánh Minh Khang", "Tiệm bánh Hương Giang", "Tiệm bánh Phương Nam", "Tiệm bánh An Lạc",
        "Suất ăn văn phòng Vạn Phúc", "Suất ăn văn phòng An Tâm", "Suất ăn văn phòng Minh Đức", "Suất ăn văn phòng Thiên Phúc",
    ]
    for i, name in enumerate(CUSTOMER_NAMES, 9):
        business = "Bếp ăn" in name or "Suất ăn" in name or "Siêu thị" in name
        CUSTOMERS.append((f"KH{i:02}", name, "Giá siêu thị - bếp ăn" if business else "Giá sỉ quán",
                          "30" if business else "immediate", 60000000 if business else 15000000,
                          (i - 1) % 3, not business and i % 2 == 0))

    RAW += [
        ("RM18", "Hạnh nhân lát", "NVL khô", "kg", 190000, 180, "NCC07", 5, 20),
        ("RM19", "Hạt óc chó", "NVL khô", "kg", 230000, 180, "NCC07", 3, 12),
        ("RM20", "Yến mạch cán dẹt", "NVL khô", "kg", 55000, 180, "NCC20", 10, 40),
        ("RM21", "Chocolate đen 55%", "NVL khô", "kg", 165000, 365, "NCC08", 8, 30),
        ("RM22", "Chocolate trắng", "NVL khô", "kg", 145000, 365, "NCC08", 5, 20),
        ("RM23", "Nho khô", "NVL khô", "kg", 95000, 180, "NCC09", 5, 20),
        ("RM24", "Mứt việt quất", "NVL khô", "kg", 125000, 180, "NCC09", 5, 20),
        ("RM25", "Mứt dâu", "NVL khô", "kg", 85000, 180, "NCC09", 5, 20),
        ("RM26", "Bột quế", "NVL khô", "kg", 180000, 365, "NCC15", 1, 5),
        ("RM27", "Tinh chất vani", "NVL khô", "L", 160000, 365, "NCC15", 1, 5),
        ("RM28", "Bột bắp", "NVL khô", "kg", 28000, 180, "NCC16", 10, 40),
        ("RM29", "Bột custard", "NVL khô", "kg", 65000, 180, "NCC10", 5, 20),
        ("RM30", "Bột phô mai", "NVL khô", "kg", 135000, 180, "NCC10", 3, 12),
        ("RM31", "Kem phô mai", "NVL mát", "kg", 145000, 120, "NCC11", 10, 40),
        ("RM32", "Sữa đặc", "NVL khô", "kg", 55000, 180, "NCC11", 10, 40),
        ("RM33", "Chà bông heo", "NVL khô", "kg", 180000, 90, "NCC12", 5, 20),
        ("RM34", "Thịt nguội", "NVL mát", "kg", 120000, 30, "NCC12", 5, 20),
        ("RM35", "Dừa sấy", "NVL khô", "kg", 65000, 180, "NCC20", 5, 20),
        ("RM36", "Bột trà xanh", "NVL khô", "kg", 320000, 365, "NCC18", 1, 5),
        ("RM37", "Cà phê hòa tan làm bánh", "NVL khô", "kg", 210000, 365, "NCC18", 1, 5),
        ("RM38", "Nước cam cô đặc", "NVL mát", "L", 65000, 60, "NCC17", 3, 12),
        ("RM39", "Mè trắng", "NVL khô", "kg", 70000, 180, "NCC20", 5, 20),
        ("RM40", "Men bánh ngọt chịu đường", "NVL khô", "kg", 135000, 365, "NCC02", 2, 8),
        ("PK07", "Túi giấy croissant", "Bao bì", "Đơn vị", 450, 0, "NCC13", 1000, 4000),
        ("PK08", "Cốc giấy muffin", "Bao bì", "Đơn vị", 350, 0, "NCC13", 1000, 4000),
        ("PK09", "Hộp giấy brownie", "Bao bì", "Đơn vị", 2800, 0, "NCC13", 300, 1200),
        ("PK10", "Hộp cookies 200g", "Bao bì", "Đơn vị", 2200, 0, "NCC14", 500, 2000),
        ("PK11", "Hộp bánh lạnh 6 ngăn", "Bao bì", "Đơn vị", 4500, 0, "NCC14", 300, 1200),
        ("PK12", "Tem niêm phong", "Bao bì", "Đơn vị", 120, 0, "NCC14", 2000, 8000),
        ("PK13", "Túi hút chân không", "Bao bì", "Đơn vị", 700, 0, "NCC19", 1000, 4000),
        ("PK14", "Khay nhôm tart", "Bao bì", "Đơn vị", 300, 0, "NCC19", 2000, 8000),
        ("PK15", "Túi giấy burger", "Bao bì", "Đơn vị", 500, 0, "NCC19", 1000, 4000),
    ]

    # mã, tên, nhóm, giá bán, hạn dùng, xuất website, SL mẻ, thành phần thêm, bao bì
    EXTRA_FINISHED = [
        ("FG13", "Croissant bơ 70g", "Bánh mì tươi", 12000, 3, True, 100, [("RM18", .4)], "PK07"),
        ("FG14", "Danish nho 90g", "Bánh ngọt", 14000, 3, True, 100, [("RM23", 1), ("RM29", .4)], "PK07"),
        ("FG15", "Bánh cuộn quế 90g", "Bánh ngọt", 13000, 3, True, 100, [("RM26", .08), ("RM22", .5)], "PK07"),
        ("FG16", "Bánh mì phô mai 100g", "Bánh mì tươi", 15000, 3, True, 100, [("RM30", .3), ("RM31", 1)], "PK01"),
        ("FG17", "Bánh mì chà bông 100g", "Bánh mì tươi", 15000, 3, True, 100, [("RM33", 1), ("RM34", .5)], "PK01"),
        ("FG18", "Bánh mì xúc xích 110g", "Bánh mì tươi", 16000, 3, True, 100, [("RM12", 1.5), ("RM39", .1)], "PK01"),
        ("FG19", "Bông lan cam 250g", "Bánh ngọt", 25000, 5, True, 40, [("RM38", 1), ("RM27", .03)], "PK02"),
        ("FG20", "Bông lan socola 250g", "Bánh ngọt", 28000, 5, True, 40, [("RM21", .8), ("RM16", .3)], "PK02"),
        ("FG21", "Muffin việt quất 90g", "Bánh ngọt", 14000, 5, True, 100, [("RM24", 1), ("RM28", .4)], "PK08"),
        ("FG22", "Muffin socola 90g", "Bánh ngọt", 14000, 5, True, 100, [("RM15", .8), ("RM21", .4)], "PK08"),
        ("FG23", "Brownie (hộp 6 miếng)", "Bánh ngọt", 48000, 7, True, 20, [("RM21", 1.5), ("RM19", .5)], "PK09"),
        ("FG24", "Cookies hạnh nhân (hộp 200g)", "Bánh khô", 35000, 90, True, 40, [("RM18", 1), ("RM35", .5)], "PK10"),
        ("FG25", "Cookies yến mạch (hộp 200g)", "Bánh khô", 32000, 90, True, 40, [("RM20", 1.5), ("RM23", .5)], "PK10"),
        ("FG26", "Tart trứng (hộp 6 cái)", "Bánh lạnh", 45000, 3, True, 20, [("RM29", .6), ("RM32", 1)], "PK14"),
        ("FG27", "Cheesecake trà xanh (hộp 6 miếng)", "Bánh lạnh", 65000, 4, True, 20, [("RM31", 2), ("RM36", .1)], "PK11"),
        ("FG28", "Tiramisu (hộp 6 miếng)", "Bánh lạnh", 68000, 3, True, 20, [("RM31", 1.5), ("RM37", .1)], "PK11"),
        ("FG29", "Đế tart mini (khay 24)", "Cấp đông", 55000, 180, False, 20, [("RM28", .5), ("RM27", .03)], "PK13"),
        ("FG30", "Bánh mì burger (túi 6 cái)", "Bánh mì tươi", 28000, 5, True, 20, [("RM39", .2), ("RM40", .1)], "PK15"),
    ]
    for code, name, cat, price, days, web, batch, extra, pack in EXTRA_FINISHED:
        FINISHED.append((code, name, cat, price, days, web))
        bread = cat == "Bánh mì tươi"
        # Khoảng 8–11 kg nguyên liệu mỗi mẻ; quy cách đầu ra đã thể hiện trên tên sản phẩm.
        components = [("RM01" if bread else "RM02", 4.5), ("RM03", .8), ("RM07", 1.2),
                      ("RM08", 20), ("RM09", 1), ("RM05" if bread else "RM06", .08),
                      *extra, (pack, batch), ("PK12", batch)]
        operations = [("Cân và trộn", "WC01", 25), ("Nướng", "WC03", 30), ("Làm nguội và đóng gói", "WC04", 25)]
        if cat == "Cấp đông":
            operations.append(("Cấp đông", "WC05", 60))
        BOMS.append((code, batch, components, operations, .1))
        FG_PLANNING[code] = ("tuoi", 0, 0) if days <= 7 else ("tru", batch, batch * 3)

    DATASET_VERSION = "enterprise_20261206_v1"
    DATASET_START = "2026-06-01"
    DATASET_END = "2026-12-06"
    from pathlib import Path as _BusinessPath
    _profile_path = _BusinessPath(__file__).with_name("business_profiles.py")
    exec(compile(_profile_path.read_text(encoding="utf-8"), str(_profile_path), "exec"), globals())
    apply_business_profiles(globals())
