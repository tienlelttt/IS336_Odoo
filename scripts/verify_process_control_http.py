"""Verify local baohan demo logins/forms without changing business documents.

Usage: python scripts/verify_process_control_http.py <repo-root> <receipt.json>
Uses the local demo password from seed_data.py; never prints it.
"""
import ast
from http.cookiejar import CookieJar
import json
from pathlib import Path
import re
import sys
import time
import urllib.request

root = Path(sys.argv[1])
receipt_path = Path(sys.argv[2])
tree = ast.parse((root/'scripts/seed_data.py').read_text(encoding='utf-8-sig'))
password = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == 'TEST_PASSWORD' for t in n.targets))
base = 'http://127.0.0.1:8069'
for attempt in range(30):
    try:
        with urllib.request.urlopen(base+'/web/login?db=baohan',timeout=5) as response:
            if response.status == 200:
                break
    except OSError:
        time.sleep(1)
else:
    raise RuntimeError('Odoo did not become ready after startup')
checks = []
forms = {'giamdoc':['sale.order','product.template','mrp.bom','res.partner'], 'kinhdoanh2':['sale.order'], 'qc':['qc.inspection'],
         'thukho':['stock.picking'], 'ketoan':['account.move','bh.bank.txn']}
for role, models in forms.items():
    client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    def rpc(path, params):
        body = json.dumps({'jsonrpc':'2.0','method':'call','params':params,'id':1}).encode()
        request = urllib.request.Request(base+path, data=body, headers={'Content-Type':'application/json'})
        with client.open(request,timeout=60) as response:
            payload = json.load(response)
        if payload.get('error'):
            raise RuntimeError(role+': '+str(payload['error'].get('data',{}).get('message', 'RPC error')))
        return payload['result']
    session = rpc('/web/session/authenticate', {'db':'baohan','login':role+'@baohan.local','password':password})
    assert session.get('uid'), role+': login failed'
    with client.open(base+'/odoo',timeout=60) as response:
        html = response.read().decode()
        assert response.status == 200
    for model in models:
        result = rpc('/web/dataset/call_kw/'+model+'/get_view',
                     {'model':model,'method':'get_view','args':[],
                      'kwargs':{'view_type':'form','context':session.get('user_context',{})}})
        assert result.get('arch'), (role,model)
        checks.append({'role':role,'form':model,'status':'ok'})
    if role == 'giamdoc':
        assets = list(dict.fromkeys(re.findall(r'(?:src|href)="(/web/assets/[^"<>]+)"',html)))[:4]
        assert assets, 'Odoo bootstrap did not expose asset bundles'
        for asset in assets:
            with client.open(base+asset.replace('&amp;','&'),timeout=90) as response:
                assert response.status == 200 and response.read(100), 'Empty asset bundle'
        checks.append({'asset_bundles':len(assets),'status':'ok'})

result = {'database':'baohan','authenticated_roles':len(forms),'forms_loaded':sum(len(v) for v in forms.values()),
          'checks':checks}
receipt_path.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
