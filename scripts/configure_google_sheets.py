"""Enable only BH4 and send one existing expiry record to the real Google endpoint.

Run inside the Odoo container with its existing database environment variables.
Reads the secret URL from ir.config_parameter; never prints it. Re-running does
not rebuild business data. The receiver deduplicates the sample by its Odoo ID.
"""
import json
import logging
import os
from urllib.parse import parse_qs, urlsplit, urlunsplit

import requests
from odoo import api
from odoo.modules.registry import Registry
from odoo.tools import config

# Odoo's standard webhook log includes its URL. Keep credentials out of stdout.
logging.disable(logging.CRITICAL)
config.parse_config([
    '--addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons,/mnt/oca/manufacture,/mnt/oca/account-financial-reporting,/mnt/oca/server-ux,/mnt/oca/reporting-engine,/mnt/oca/stock-logistics-barcode',
    '--no-http', '-d', 'baohan', '--log-level=error',
])
config['db_host'] = 'db'
config['db_user'] = os.environ['USER']
config['db_password'] = os.environ['PASSWORD']


def request_json(method, url, **kwargs):
    """Do not expose the secret query string in a network-error traceback."""
    try:
        response = requests.request(method, url, timeout=30, **kwargs)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        raise RuntimeError('Google webhook request failed; check connectivity and configuration privately.') from None


with Registry('baohan').cursor() as cr:
    env = api.Environment(cr, 1, {'lang': 'vi_VN'})
    url = env['ir.config_parameter'].sudo().get_param('bh_demo.sheets_webhook_url')
    parsed = urlsplit(url or '')
    assert (parsed.scheme == 'https' and parsed.hostname == 'script.google.com'
            and parsed.path.endswith('/exec') and parse_qs(parsed.query).get('key')), 'Unexpected webhook configuration'
    public = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, '', ''))
    health = request_json('GET', public)
    assert health == {'ok': True, 'service': 'odoo-near-expiry', 'version': 2}, 'Health check failed'
    denied = request_json('POST', public + '?key=invalid-connection-check', json={})
    assert denied.get('error') == 'unauthorized', 'Wrong key was not rejected'
    invalid = request_json('POST', url, json=[])
    assert invalid.get('error') == 'invalid_request', 'Invalid payload was not rejected'
    rule = env['base.automation'].with_context(active_test=False).search([
        ('name', '=', 'BH4 - Việc cận hạn mới: gửi sang Google Sheets'),
    ])
    assert len(rule) == 1 and rule.model_id.model == 'bh.expiry.log' and rule.trigger == 'on_create'
    action = rule.action_server_ids.filtered(lambda a: a.state == 'webhook')
    assert len(action) == 1
    result = {'spreadsheet_id': '16ILCJW4CY4O3jZj6Rxxq5uqYWJrJQbtnwadasAX1CvE',
              'webhook_public_url': public, 'rule_id': rule.id, 'action_id': action.id,
              'previous_active': rule.active, 'health': health,
              'wrong_secret': denied, 'invalid_payload': invalid}
    result['counts_before'] = {m: env[m].search_count([]) for m in
                              ['sale.order', 'purchase.order', 'account.move', 'stock.move', 'bh.expiry.log']}
    action.write({'webhook_url': url})
    rule.write({'active': True})
    sample = env['bh.expiry.log'].search([('qty', '>=', 0), ('value', '>=', 0)], order='id', limit=1)
    assert sample
    result['sample_payload'] = sample.read(action.webhook_field_ids.mapped('name'), load=None)[0]
    action.with_context(active_id=sample.id, active_ids=sample.ids).run()
    cr.commit()  # The standard Odoo webhook runs after a successful commit.
    result.update(rule_active=True, sample_id=sample.id)
    print('GOOGLE_SHEETS_RESULT ' + json.dumps(result, ensure_ascii=True, default=str))
