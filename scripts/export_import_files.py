"""Xuất CSV import từ snapshot master data đã kiểm chứng trên Odoo.

python scripts/export_import_files.py --input <JSON từ export_enterprise_master.py>
Workbook dùng cùng payload, xuất bằng export_master_workbook.mjs.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--input", type=Path)
parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "data")
args = parser.parse_args()
out = args.output.resolve()
source = args.input or out / "master_data_bao_han.json"
payload = json.loads(source.read_text(encoding="utf-8-sig"))
assert payload["version"] in ("enterprise_20261206_v1","enterprise_20261206_v2","enterprise_20261208_v3")
out.mkdir(parents=True, exist_ok=True)
ids = {row[0] for table in payload["tables"] for row in table["rows"]}
external_prerequisites = set()
for table in payload["tables"]:
    assert len({row[0] for row in table["rows"]}) == len(table["rows"]), table["name"]
    for row in table["rows"]:
        assert len(row) == len(table["fields"])
        for field, value in zip(table["fields"], row):
            if field.endswith("/id") and value:
                for key in value.split(","):
                    if key not in ids:
                        external_prerequisites.add(key)
                        assert not key.startswith("bh_enterprise."), (table["name"], field, key)
    path = out / (table["name"] + ".csv")
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(table["fields"])
        writer.writerows(table["rows"])
(out / "master_data_bao_han.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
manifest = {"version": payload["version"], "database": payload["database"],
            "external_prerequisites": sorted(external_prerequisites), "tables": [
                {"file": t["name"]+".csv", "model":t["model"], "rows":len(t["rows"]),
                 "sha256":hashlib.sha256((out/(t["name"]+".csv")).read_bytes()).hexdigest()} for t in payload["tables"]]}
(out / "master_data_manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps({"tables":len(payload["tables"]),"rows":sum(len(t["rows"]) for t in payload["tables"]),
                  "external_prerequisites": sorted(external_prerequisites)},ensure_ascii=True))
