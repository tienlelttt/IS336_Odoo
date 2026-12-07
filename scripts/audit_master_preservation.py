"""Dấu đối chiếu chỉ đọc các bảng giao dịch khi mở rộng master data.

BH_MASTER_REFRESH_DERIVED=1 bỏ hai trường tính lại từ master (shipping_weight,
is_outdated_bom); chỉ dùng sau khi đã đối chiếu và lưu riêng khác biệt chi tiết.
"""
import hashlib
import json
import os
import sys
from pathlib import Path

import psycopg2
from psycopg2 import sql

tables = ["sale_order","sale_order_line","purchase_order","purchase_order_line","stock_picking","stock_move",
          "stock_move_line","stock_quant","stock_lot","mrp_production","mrp_workorder","account_move",
          "account_move_line","account_payment","stock_scrap","qc_inspection","bh_bank_txn","bh_expiry_log"]
database=sys.argv[1]
allow_master_refresh=os.environ.get('BH_MASTER_REFRESH_DERIVED')=='1'
assert database=="baohan" or database.startswith("bh_enterprise_stage_")
con=psycopg2.connect(host=os.environ["HOST"],user=os.environ["USER"],password=os.environ["PASSWORD"],dbname=database)
con.set_session(readonly=True)
result={}
with con.cursor() as cur:
    for table in tables:
        excluded=["write_date","write_uid"]+(["bh_days_left","bh_remaining_pct"] if table=="stock_lot" else [])
        # Chỉ nhãn tên đối tác trên hóa đơn thay theo tên master; không loại số tiền hoặc FK.
        if table=="account_move":
            excluded.append("invoice_partner_display_name")
        # Bật rõ ràng khi nhập lại master: hai giá trị được Odoo tính từ sản phẩm/BoM.
        # Chế độ mặc định vẫn đối chiếu cả hai trường để không che thay đổi ngoài ý muốn.
        if allow_master_refresh and table=='stock_picking':
            excluded.append('shipping_weight')
        if allow_master_refresh and table=='mrp_production':
            excluded.append('is_outdated_bom')
        cur.execute(sql.SQL("SELECT to_jsonb(t)-%s::text[] FROM {} t ORDER BY id").format(sql.Identifier(table)),(excluded,))
        rows=[r[0] for r in cur.fetchall()]
        digest=hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str).encode()).hexdigest()
        result[table]={"count":len(rows),"sha256":digest}
con.close()
Path(sys.argv[2]).write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps({"database":database,"tables":len(result),"rows":sum(r["count"] for r in result.values())}))
