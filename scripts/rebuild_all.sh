#!/usr/bin/env bash
# Dựng lại toàn bộ DB baohan từ đầu: module → theme → dữ liệu nền → tự động hóa → tuần go-live.
# Chạy trong Git Bash tại thư mục odoo_local:  bash ../scripts/rebuild_all.sh
# CẢNH BÁO: xóa DB baohan hiện tại (sao lưu trước nếu cần: docker compose exec -T db pg_dump -U odoo -Fc baohan > file.dump)
set -e
export MSYS_NO_PATHCONV=1
AP=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons,/mnt/oca/manufacture,/mnt/oca/account-financial-reporting,/mnt/oca/server-ux,/mnt/oca/reporting-engine,/mnt/oca/stock-logistics-barcode
SHELL_RUN="docker compose run --rm -T odoo -- shell -d baohan --no-http --addons-path=$AP"
docker compose stop odoo
docker compose exec -T db dropdb -U odoo --if-exists baohan
docker compose run --rm -T odoo -- --addons-path=$AP -d baohan --load-language=vi_VN --without-demo=all --stop-after-init \
  -i sale_management,purchase,purchase_requisition,stock,stock_picking_batch,mrp,account,l10n_vn,l10n_vn_edi_viettel,crm,website_sale,base_automation,product_expiry,quality_control_oca,account_financial_report,partner_statement,bh_near_expiry,bh_api,bh_process_control,bh_website_sales,theme_custom_website
printf '%s\n' "w = env['website'].search([], limit=1)" "m = env['ir.module.module'].search([('name','=','theme_custom_website')])" \
  "m.with_context(website_id=w.id)._theme_load(w)" "w.theme_id = m" "env.cr.commit()" | $SHELL_RUN
cat ../scripts/seed_data.py ../scripts/seed_odoo.py | $SHELL_RUN
$SHELL_RUN < ../scripts/automation_rules.py
cat ../scripts/seed_data.py ../scripts/demo_week.py | $SHELL_RUN
# Làm giàu master SAU kịch bản core để giữ tuần mô phỏng cũ tái lập được.
MASTER_DIR="$(cd ../scripts && pwd -W)"
printf '%s\n' 'from pathlib import Path; p=Path("/mnt/bh-scripts/seed_enterprise_master.py"); exec(compile(p.read_text(),str(p),"exec"),{"env":env,"__file__":str(p)})' | \
  docker compose run --rm -T -e BH_ENTERPRISE_DB=baohan -v "$MASTER_DIR:/mnt/bh-scripts:ro" odoo -- shell -d baohan --no-http --addons-path=$AP
printf '%s\n' 'from pathlib import Path; p=Path("/mnt/bh-scripts/configure_website_sales.py"); exec(compile(p.read_text(),str(p),"exec"),{"env":env,"__file__":str(p)})' | \
  docker compose run --rm -T -v "$MASTER_DIR:/mnt/bh-scripts:ro" odoo -- shell -d baohan --no-http --addons-path=$AP
# Master khách lẻ sau khi đã cấu hình website; không tự tạo lịch sử giao dịch.
printf '%s\n' 'from pathlib import Path; p=Path("/mnt/bh-scripts/seed_retail_data.py"); exec(compile(p.read_text(),str(p),"exec"),{"env":env,"__file__":str(p)})' | \
  docker compose run --rm -T -e BH_RETAIL_DB=baohan -e BH_RETAIL_INCLUDE_ORDERS=0 -v "$MASTER_DIR:/mnt/bh-scripts:ro" odoo -- shell -d baohan --no-http --addons-path=$AP
docker compose up -d odoo
