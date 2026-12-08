"""Kiểm tra báo cáo online qua HTTP bằng vai trò kinh doanh, không sửa dữ liệu."""
import ast
from http.cookiejar import CookieJar
import json
from pathlib import Path
import sys
import urllib.request

repo = Path(__file__).resolve().parents[1]
tree = ast.parse((repo / "scripts/seed_data.py").read_text(encoding="utf-8-sig"))
password = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "TEST_PASSWORD" for t in n.targets))
client = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))


def rpc(path, params):
    request = urllib.request.Request("http://127.0.0.1:8069" + path,
        data=json.dumps({"jsonrpc": "2.0", "method": "call", "params": params, "id": 1}).encode(),
        headers={"Content-Type": "application/json"})
    with client.open(request, timeout=90) as response:
        payload = json.load(response)
    assert "error" not in payload, payload.get("error", {}).get("data", {}).get("message")
    return payload["result"]


session = rpc("/web/session/authenticate", {"db": "baohan", "login": "kinhdoanh2@baohan.local", "password": password})
assert session.get("uid")


def call(model, method, args, kwargs=None):
    return rpc(f"/web/dataset/call_kw/{model}/{method}", {"model": model, "method": method,
        "args": args, "kwargs": {"context": session.get("user_context", {}), **(kwargs or {})}})


domain = [("website_id", "!=", False), ("state", "=", "sale"), ("partner_id.ref", "=like", "KL%")]
orders = call("sale.order", "search_read", [domain], {"fields": ["name", "amount_untaxed"], "limit": 1000})
rows = call("sale.report", "search_read", [domain], {"fields": ["name", "date", "price_subtotal", "product_uom_qty"], "limit": 1000})
assert len(orders) == len({r["name"] for r in rows}) == 180
assert abs(sum(r["amount_untaxed"] for r in orders) - sum(r["price_subtotal"] for r in rows)) < 1
assert call("res.partner", "search_count", [[("ref", "=like", "KL%"), ("customer_rank", ">", 0)]]) == 100
view = call("sale.report", "get_view", [], {"view_type": "pivot"})
assert view.get("arch")
result = {"database": "baohan", "role": "kinhdoanh2", "http_authenticated": True,
    "retail_customers_visible": 100, "confirmed_online_orders_visible": len(orders), "report_rows": len(rows),
    "report_untaxed_vnd": sum(r["price_subtotal"] for r in rows), "pivot_view_loaded": True}
Path(sys.argv[1]).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
