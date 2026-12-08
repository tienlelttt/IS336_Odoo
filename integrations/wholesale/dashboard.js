const el = id => document.getElementById(id);
const date = value => value ? new Date(value).toLocaleString('vi-VN') : 'Chưa có';
async function refresh() {
  try {
    const state = await (await fetch('/status')).json();
    el('running').textContent = state.running ? 'Đang đồng bộ' : state.error ? 'Cần kiểm tra kết nối' : 'Sẵn sàng';
    el('last').textContent = date(state.last_success);
    el('interval').textContent = state.interval_seconds + ' giây / lần';
    el('error').hidden = !state.error; el('error').textContent = state.error || '';
    el('sync').disabled = state.running;
    for (const [id, url] of [['form', state.form_url], ['sheet', state.sheet_url]]) {
      el(id).hidden = !url; if (url) el(id).href = url;
    }
    el('crm').href = state.odoo_url + '/odoo';
    if (state.events.length) {
      el('events').replaceChildren(...state.events.map(event => {
        const row = document.createElement('tr');
        for (const text of [date(event.at), event.reference || 'Chưa tạo', event.status + (event.error ? ': ' + event.error : '')]) {
          const cell = document.createElement('td'); cell.textContent = text; row.append(cell);
        }
        return row;
      }));
    }
  } catch { el('error').hidden = false; el('error').textContent = 'Không kết nối được bộ đồng bộ trên máy này.'; }
}
el('sync').addEventListener('click', async () => { el('sync').disabled = true; await fetch('/sync', { method: 'POST' }); await refresh(); });
void refresh(); setInterval(refresh, 3000);
