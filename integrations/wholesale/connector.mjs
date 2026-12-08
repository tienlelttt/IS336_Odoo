import http from 'node:http';
import { readFile, writeFile, rename } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { parseEnv } from 'node:util';

const root = path.dirname(fileURLToPath(import.meta.url));
try { process.loadEnvFile(path.join(root, '.env')); } catch (e) { if (e.code !== 'ENOENT') throw e; }
try {
  const google = parseEnv(await readFile(path.join(root, 'google.env'), 'utf8'));
  for (const key of ['BH_GOOGLE_BRIDGE_URL', 'BH_FORMS_SECRET']) {
    if (google[key]) process.env[key] = google[key];
  }
} catch (e) { if (e.code !== 'ENOENT') throw e; }
const port = Number(process.env.BH_SYNC_PORT || 8075);
const origin = `http://127.0.0.1:${port}`;
const interval = Math.max(15, Number(process.env.BH_SYNC_SECONDS || 30));
const base = (process.env.BH_ODOO_URL || 'http://127.0.0.1:8069').replace(/\/$/, '');
const stateFile = path.join(root, 'runtime', 'status.json');
let state = { running: false, last_run: null, last_success: null, form_url: null, sheet_url: null, error: null, events: [] };
let busy = false;

function validateConfig() {
  const endpoint = new URL(process.env.BH_GOOGLE_BRIDGE_URL || 'http://invalid');
  if (endpoint.protocol !== 'https:' || endpoint.hostname !== 'script.google.com' || !endpoint.pathname.endsWith('/exec')) {
    throw new Error('Chưa cấu hình địa chỉ Apps Script đã triển khai.');
  }
  if (!process.env.BH_FORMS_SECRET || !process.env.BH_ODOO_TOKEN) throw new Error('Thiếu khóa Forms hoặc token Odoo.');
}

async function bridge(payload) {
  const response = await fetch(process.env.BH_GOOGLE_BRIDGE_URL, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...payload, key: process.env.BH_FORMS_SECRET }), signal: AbortSignal.timeout(45000),
  });
  if (!response.ok) throw new Error('Google bridge HTTP ' + response.status);
  const result = await response.json();
  if (!result.ok) throw new Error('Google bridge: ' + (result.error || 'unknown'));
  return result;
}

async function persist() {
  const { mkdir } = await import('node:fs/promises');
  await mkdir(path.dirname(stateFile), { recursive: true });
  await writeFile(stateFile + '.tmp', JSON.stringify(state, null, 2), { mode: 0o600 });
  await rename(stateFile + '.tmp', stateFile);
}

async function sync() {
  if (busy) return;
  busy = true; state.running = true; state.last_run = new Date().toISOString(); state.error = null;
  try {
    validateConfig();
    const health = await fetch(base + '/api/bh/v1/wholesale-applications/health', {
      headers: { Authorization: 'Bearer ' + process.env.BH_ODOO_TOKEN }, signal: AbortSignal.timeout(15000),
    });
    if (!health.ok || !(await health.json()).ok) throw new Error('Odoo intake unavailable');
    const info = await bridge({ action: 'info' });
    state.form_url = info.form_url; state.sheet_url = info.sheet_url;
    const batch = await bridge({ action: 'poll' });
    for (const record of batch.records || []) {
      let reference, error;
      try {
        const response = await fetch(base + '/api/bh/v1/wholesale-applications', {
          method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + process.env.BH_ODOO_TOKEN },
          body: JSON.stringify(record), signal: AbortSignal.timeout(30000),
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.message || result.error || 'Odoo HTTP ' + response.status);
        reference = result.reference;
        if (!/^BH-[A-F0-9]{16}$/.test(reference || '')) throw new Error('Odoo trả về mã tiếp nhận không hợp lệ.');
      } catch (e) { error = e.message; }
      await bridge({ action: 'ack', request_id: record.request_id, reference, error });
      state.events.unshift({ at: new Date().toISOString(), reference: reference || null,
        status: reference ? 'Đã vào CRM' : 'Cần kiểm tra', error: error || null });
      state.events = state.events.slice(0, 30);
    }
    state.last_success = new Date().toISOString();
  } catch (e) {
    // Never log URLs, response bodies, authorization headers or submitted contact data.
    state.error = /^(Google bridge|Chưa cấu hình|Thiếu khóa)/.test(e.message) ? e.message : 'Không kết nối được Google hoặc Odoo. Kiểm tra dịch vụ và cấu hình riêng.';
  } finally {
    state.running = false; busy = false; await persist();
  }
}

try { state = { ...state, ...JSON.parse(await readFile(stateFile, 'utf8')), running: false }; } catch {}
const server = http.createServer(async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'");
  if (req.headers.host !== `127.0.0.1:${port}` && req.headers.host !== `localhost:${port}`) {
    res.writeHead(403); return res.end('Forbidden host');
  }
  if (req.url === '/status' && req.method === 'GET') {
    res.setHeader('Content-Type', 'application/json; charset=utf-8');
    return res.end(JSON.stringify({ ...state, interval_seconds: interval, odoo_url: base }));
  }
  if (req.url === '/sync' && req.method === 'POST') {
    if (req.headers.origin !== origin && req.headers.origin !== `http://localhost:${port}`) {
      res.writeHead(403); return res.end('Forbidden origin');
    }
    if (!busy) void sync();
    res.writeHead(202); return res.end('Accepted');
  }
  const files = { '/': ['dashboard.html', 'text/html; charset=utf-8'], '/dashboard.js': ['dashboard.js', 'text/javascript; charset=utf-8'] };
  if (req.method === 'GET' && files[req.url]) {
    const [name, type] = files[req.url]; res.setHeader('Content-Type', type);
    return res.end(await readFile(path.join(root, name)));
  }
  res.writeHead(404); res.end('Not found');
});
server.listen(port, '127.0.0.1', () => console.log('Google Forms connector: ' + origin));
void sync();
const timer = setInterval(() => void sync(), interval * 1000);
process.on('SIGINT', () => { clearInterval(timer); server.close(); });
process.on('SIGTERM', () => { clearInterval(timer); server.close(); });
