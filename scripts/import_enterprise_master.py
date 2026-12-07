"""Nhập lại bộ CSV master vào DB đã bootstrap, theo External ID; commit một lần.

Chạy trong Odoo shell, đặt BH_CSV_IMPORT_ROOT tới thư mục CSV/manifest.
Chỉ cập nhật bản ghi đã có; sai hash/model hoặc một bảng lỗi sẽ rollback toàn bộ.
"""
import csv
import hashlib
import io
import json
import os
from pathlib import Path

assert env.cr.dbname=='baohan' or env.cr.dbname.startswith('bh_enterprise_stage_')
root=Path(os.environ['BH_CSV_IMPORT_ROOT'])
manifest=json.loads((root/'master_data_manifest.json').read_text(encoding='utf-8'))
assert manifest['database']==env.cr.dbname, 'Manifest database mismatch'
report={'database':env.cr.dbname,'tables':[],'committed':False}
try:
    for table in manifest['tables']:
        path=root/table['file']
        assert path.resolve().parent==root.resolve(), 'CSV outside import directory'
        raw=path.read_bytes()
        assert hashlib.sha256(raw).hexdigest()==table['sha256'],table['file']
        headers,*rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
        assert headers[0]=='id' and len(rows)==table['rows']
        assert len({row[0] for row in rows})==len(rows)
        for row in rows:
            rec=env.ref(row[0],raise_if_not_found=False)
            assert rec and rec._name==table['model'],(table['file'],row[0])
        before=env[table['model']].with_context(active_test=False).search_count([])
        wizard=env['base_import.import'].create({'res_model':table['model'],'file':raw,
            'file_name':table['file'],'file_type':'text/csv'})
        result=wizard.with_context(tracking_disable=True,mail_create_nolog=True,
            mail_notify_force_send=False,skip_sms=True).execute_import(headers,headers,
            {'encoding':'utf-8-sig','separator':',','quoting':'"','has_headers':True,
             'advanced':True,'keep_matches':False,'skip':0,'float_thousand_separator':',',
             'float_decimal_separator':'.','date_format':'%Y-%m-%d'},dryrun=False)
        errors=[m for m in result.get('messages',[]) if m.get('type')=='error']
        assert not errors,(table['file'],errors)
        assert len(result.get('ids',[]))==len(rows),table['file']
        assert before==env[table['model']].with_context(active_test=False).search_count([]),table['file']
        wizard.unlink()
        report['tables'].append({'file':table['file'],'rows':len(rows)})
    report['rows']=sum(t['rows'] for t in report['tables'])
    env.cr.commit()
    report['committed']=True
except Exception:
    env.cr.rollback()
    raise
(root/'import-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('MASTER_IMPORT='+json.dumps({'database':env.cr.dbname,'tables':len(report['tables']),
    'rows':report['rows'],'committed':report['committed']}),flush=True)
