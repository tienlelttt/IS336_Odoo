"""Đối chiếu CSV/JSON/Excel đã lưu, hash và liên kết master → giao dịch.

Chạy bằng Python có openpyxl (chỉ đọc), không cần kết nối Odoo.
Đối số tùy chọn là đường dẫn JSON lưu biên bản kiểm tra.
"""
import csv
import hashlib
import json
from pathlib import Path
import sys

from openpyxl import load_workbook

root = Path(__file__).resolve().parents[1] / "data"
books = [(root / "master_data_bao_han.json", root / "master_data_bao_han.xlsx"),
         (root / "giao_dich_online_mau/du_lieu_ban_le_online.json", root / "giao_dich_online_mau/du_lieu_ban_le_online.xlsx")]
payloads = [json.loads(p.read_text(encoding="utf-8-sig")) for p, _ in books]
all_ids = {row[0] for d in payloads for t in d["tables"] if t["fields"][0] == "id" for row in t["rows"]}
prerequisites = set(json.loads((root / "master_data_manifest.json").read_text(encoding="utf-8"))["external_prerequisites"])
report = []
references = 0


def normalize(value):
    return None if value == "" else value


for (_, book), payload in zip(books, payloads):
    workbook = load_workbook(book, data_only=True)
    assert len(workbook.sheetnames) == len(payload["tables"])
    for table in payload["tables"]:
        expected = [table["fields"], *table["rows"]]
        actual = list(workbook[table["name"]].iter_rows(min_row=1, max_row=len(expected),
            max_col=len(table["fields"]), values_only=True))
        assert [[normalize(v) for v in row] for row in actual] == [[normalize(v) for v in row] for row in expected], table["name"]
        for source, saved in zip(expected, actual):
            assert all(isinstance(b, bool) for a, b in zip(source, saved) if isinstance(a, bool)), table["name"]
            assert all(isinstance(b, str) for a, b in zip(source, saved) if isinstance(a, str) and a), table["name"]
        for row in table["rows"]:
            for field, value in zip(table["fields"], row):
                if field.endswith("/id") and value:
                    for key in value.split(","):
                        assert key in all_ids | prerequisites, (table["name"], field, key)
                        references += 1
    report.append({"workbook": str(book.relative_to(root)), "tables": len(payload["tables"]),
        "rows": sum(len(t["rows"]) for t in payload["tables"]), "all_saved_values_and_types_equal": True})
    workbook.close()

for folder, filename in [(root, "master_data_manifest.json"), (root / "giao_dich_online_mau", "manifest.json")]:
    manifest = json.loads((folder / filename).read_text(encoding="utf-8"))
    for table in manifest["tables"]:
        path = folder / table["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == table["sha256"], path
        assert path.read_bytes().startswith(b"\xef\xbb\xbf"), path
        with path.open(encoding="utf-8-sig", newline="") as stream:
            matrix = list(csv.reader(stream))
        assert len(matrix) - 1 == table["rows"] and len(set(matrix[0])) == len(matrix[0]), path
        assert all(len(row) == len(matrix[0]) for row in matrix), path

tables = {t["name"]: t for t in payloads[1]["tables"]}
invoices = tables["hoa_don_online"]
payments = tables["thu_tien_online"]
invoice_total = sum(r[invoices["fields"].index("amount_total")] for r in invoices["rows"])
payment_total = sum(r[payments["fields"].index("amount")] for r in payments["rows"])
assert invoice_total == payment_total == 1605670
result = {"books": report, "manifest_hashes_valid": True, "cross_references_checked": references,
    "invoice_total_vnd": invoice_total, "payment_total_vnd": payment_total}
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
