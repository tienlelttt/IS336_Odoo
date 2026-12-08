/** Google Forms -> private response queue -> local connector -> Odoo REST API.
 * Deploy as owner. Only doGet health is public; doPost requires BRIDGE_SECRET.
 * Run setupWholesaleForm once. URLs are safe to log; never log BRIDGE_SECRET.
 */
function setupWholesaleForm() {
  const p = PropertiesService.getScriptProperties();
  if (!p.getProperty('BRIDGE_SECRET')) p.setProperty('BRIDGE_SECRET', Utilities.getUuid() + Utilities.getUuid());
  if (!p.getProperty('FORM_ID')) {
    const f = FormApp.create('Bảo Hân — Đăng ký mua sỉ');
    f.setDescription('Dành cho quán, cửa hàng và đơn vị có nhu cầu mua sỉ. Kinh doanh sẽ liên hệ xác minh. Gửi đăng ký chưa đồng nghĩa được cấp giá sỉ hoặc quyền mua chịu.');
    f.setConfirmationMessage('Đã nhận thông tin đăng ký. Kinh doanh sẽ liên hệ để xác minh nhu cầu và chính sách mua sỉ.');
    f.setCollectEmail(false);
    f.setLimitOneResponsePerUser(false);
    f.addTextItem().setTitle('Tên cửa hàng / đơn vị').setRequired(true);
    f.addTextItem().setTitle('Người liên hệ').setRequired(true);
    f.addTextItem().setTitle('Email').setRequired(true).setValidation(FormApp.createTextValidation().requireTextIsEmail().build());
    f.addTextItem().setTitle('Điện thoại').setRequired(true);
    f.addParagraphTextItem().setTitle('Địa chỉ nhận hàng');
    f.addParagraphTextItem().setTitle('Nhu cầu mua hàng (loại bánh, số lượng, tần suất)');
    const ss = SpreadsheetApp.create('Bảo Hân — Tiếp nhận đăng ký khách sỉ');
    f.setDestination(FormApp.DestinationType.SPREADSHEET, ss.getId());
    p.setProperties({ FORM_ID: f.getId(), RESPONSE_SHEET_ID: ss.getId() });
    const q = ss.insertSheet('DongBo');
    q.appendRow(['Mã phản hồi', 'Thời điểm gửi', 'Trạng thái', 'Mã CRM', 'Lỗi gần nhất', 'Đồng bộ lúc']);
    q.setFrozenRows(1);
    q.getRange(1, 1, 1, 6).setFontWeight('bold').setBackground('#e8f0fe');
  }
  const f = FormApp.openById(p.getProperty('FORM_ID'));
  console.log(JSON.stringify({ form_url: f.getPublishedUrl(), edit_url: f.getEditUrl(),
    spreadsheet_url: SpreadsheetApp.openById(p.getProperty('RESPONSE_SHEET_ID')).getUrl(),
    instruction: 'BRIDGE_SECRET is in Project settings > Script properties. Keep it private.' }));
}

function doGet() {
  return json_({ ok: true, service: 'baohan-wholesale-forms', version: 1 });
}

function doPost(e) {
  let data;
  try { data = JSON.parse(e.postData.contents); } catch (_) { return json_({ ok: false, error: 'invalid_json' }); }
  const props = PropertiesService.getScriptProperties();
  if (!props.getProperty('BRIDGE_SECRET') || data.key !== props.getProperty('BRIDGE_SECRET')) {
    return json_({ ok: false, error: 'unauthorized' });
  }
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) return json_({ ok: false, error: 'busy' });
  try {
    const f = FormApp.openById(props.getProperty('FORM_ID'));
    const ss = SpreadsheetApp.openById(props.getProperty('RESPONSE_SHEET_ID'));
    const q = ss.getSheetByName('DongBo');
    const rows = q.getDataRange().getValues().slice(1);
    if (data.action === 'info') return json_({ ok: true, form_url: f.getPublishedUrl(), sheet_url: ss.getUrl() });
    if (data.action === 'poll') {
      const byId = new Map(rows.map(r => [String(r[0]), r]));
      const pending = [];
      for (const response of f.getResponses()) {
        const id = response.getId();
        if (byId.has(id) && byId.get(id)[2] === 'Đã vào CRM') continue;
        if (!byId.has(id)) {
          const row = [id, response.getTimestamp(), 'Chờ đồng bộ', '', '', ''];
          q.appendRow(row); byId.set(id, row);
        }
        const values = new Map(response.getItemResponses().map(r => [r.getItem().getTitle(), String(r.getResponse() || '')]));
        pending.push({ request_id: id, company_name: values.get('Tên cửa hàng / đơn vị'),
          contact_name: values.get('Người liên hệ'), email: values.get('Email'), phone: values.get('Điện thoại'),
          address: values.get('Địa chỉ nhận hàng') || '',
          needs: values.get('Nhu cầu mua hàng (loại bánh, số lượng, tần suất)') || '' });
        if (pending.length >= 20) break;
      }
      SpreadsheetApp.flush();
      return json_({ ok: true, records: pending });
    }
    if (data.action === 'ack') {
      const index = rows.findIndex(r => String(r[0]) === String(data.request_id));
      if (index < 0) return json_({ ok: false, error: 'unknown_response' });
      const row = rows[index];
      if (row[2] === 'Đã vào CRM') return json_({ ok: true, duplicate: true });
      if (data.reference && /^BH-[A-F0-9]{16}$/.test(data.reference)) {
        q.getRange(index + 2, 3, 1, 4).setValues([['Đã vào CRM', data.reference, '', new Date()]]);
      } else {
        const error = String(data.error || 'Không gửi được vào Odoo').slice(0, 300);
        q.getRange(index + 2, 3, 1, 3).setValues([['Cần kiểm tra', '', safe_(error)]]);
      }
      SpreadsheetApp.flush(); return json_({ ok: true });
    }
    return json_({ ok: false, error: 'unknown_action' });
  } catch (_) {
    return json_({ ok: false, error: 'bridge_failed' });
  } finally { lock.releaseLock(); }
}

function safe_(value) { return /^[=+\-@]/.test(value) ? "'" + value : value; }
function json_(data) { return ContentService.createTextOutput(JSON.stringify(data)).setMimeType(ContentService.MimeType.JSON); }
