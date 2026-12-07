/**
 * Odoo Automation BH4 -> Google Sheets. Web app executes as the owner.
 * Script properties: SPREADSHEET_ID; setupSheet() generates WEBHOOK_SECRET.
 * Keep the spreadsheet private. Never put the secret in submitted source.
 */
const SHEET_NAME = 'CanHan';
const HEADERS = ['Thời điểm nhận', 'Mã việc Odoo', 'Sản phẩm (ID)', 'Lô (ID)',
  'Mức cận hạn', '% hạn còn lại', 'Số lượng', 'Giá trị (VND)', 'Khách hàng (ID)', 'Hạn sử dụng'];
const STAGES = { watch: 'Theo dõi', markdown: 'Giảm giá', recall: 'Thu hồi / cách ly', expired: 'Hết hạn' };

function setupSheet() {
  const props = PropertiesService.getScriptProperties();
  if (!props.getProperty('WEBHOOK_SECRET')) {
    props.setProperty('WEBHOOK_SECRET', Utilities.getUuid() + Utilities.getUuid());
  }
  const sheet = getSheet_();
  sheet.setFrozenRows(1);
  sheet.getRange(1, 1, 1, HEADERS.length).setBackground('#f2f2f2').setFontWeight('bold').setWrap(true);
  console.log('Đã chuẩn bị CanHan. Lấy WEBHOOK_SECRET trong Script properties, không ghi vào mã nguồn.');
}

function doGet() {
  // Health check only: no records, credentials or configuration.
  return json_({ ok: true, service: 'odoo-near-expiry', version: 2 });
}

function doPost(e) {
  const props = PropertiesService.getScriptProperties();
  const secret = props.getProperty('WEBHOOK_SECRET');
  if (!secret || !props.getProperty('SPREADSHEET_ID')) return json_({ ok: false, error: 'not_configured' });
  if (!e || !e.parameter || e.parameter.key !== secret) return json_({ ok: false, error: 'unauthorized' });
  let data;
  try {
    const body = e.postData && e.postData.contents;
    if (!body || body.length > 65536) throw new Error('invalid_request');
    data = validate_(JSON.parse(body));
  } catch (err) {
    return json_({ ok: false, error: 'invalid_request' });
  }
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(15000)) return json_({ ok: false, error: 'busy' });
  try {
    const sheet = getSheet_();
    const count = sheet.getLastRow() - 1;
    // Deduplicate retries by the Odoo record ID while holding a script-wide lock.
    const duplicate = count > 0 && sheet.getRange(2, 2, count, 1).getValues()
      .some(row => Number(row[0]) === data.id);
    if (duplicate) return json_({ ok: true, duplicate: true, id: data.id });
    const row = [new Date(), data.id, data.product_id, data.lot_id, STAGES[data.stage],
      data.remaining_pct, data.qty, data.value, data.partner_id || 'Kho công ty', safeText_(data.expiration_date)];
    const nextRow = sheet.getLastRow() + 1;
    sheet.getRange(nextRow, 1, 1, HEADERS.length).setValues([row]).setFontFamily('Arial').setFontSize(10);
    sheet.getRange(nextRow, 1).setNumberFormat('dd/MM/yyyy HH:mm:ss');
    sheet.getRange(nextRow, 6, 1, 2).setNumberFormat('#,##0.00');
    sheet.getRange(nextRow, 8).setNumberFormat('#,##0');
    SpreadsheetApp.flush();
    return json_({ ok: true, duplicate: false, id: data.id, row: nextRow });
  } catch (err) {
    return json_({ ok: false, error: 'write_failed' });
  } finally {
    lock.releaseLock();
  }
}

function validate_(d) {
  if (!d || typeof d !== 'object' || Array.isArray(d)) throw new Error('object_required');
  if (d._model && d._model !== 'bh.expiry.log') throw new Error('wrong_model');
  const id = d.id === undefined ? d._id : d.id;
  if (!Number.isInteger(id) || id <= 0 || !Object.prototype.hasOwnProperty.call(STAGES, d.stage)) throw new Error('invalid_record');
  ['product_id', 'lot_id'].forEach(key => {
    if (!Number.isInteger(d[key]) || d[key] <= 0) throw new Error('invalid_relation');
  });
  ['remaining_pct', 'qty', 'value'].forEach(key => {
    if (typeof d[key] !== 'number' || !Number.isFinite(d[key])) throw new Error('invalid_number');
  });
  if (d.qty < 0 || d.value < 0) throw new Error('negative_quantity_or_value');
  if (d.partner_id && (!Number.isInteger(d.partner_id) || d.partner_id <= 0)) throw new Error('invalid_partner');
  if (d.expiration_date !== false && d.expiration_date != null &&
      (typeof d.expiration_date !== 'string' || !/^\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}:\d{2})?$/.test(d.expiration_date))) throw new Error('invalid_date');
  return Object.assign({}, d, { id: id });
}

function getSheet_() {
  const id = PropertiesService.getScriptProperties().getProperty('SPREADSHEET_ID');
  if (!id) throw new Error('Set SPREADSHEET_ID in Script properties first.');
  const ss = SpreadsheetApp.openById(id);
  const sh = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
  if (sh.getLastRow() === 0) sh.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]);
  const actual = sh.getRange(1, 1, 1, HEADERS.length).getValues()[0];
  if (actual.some((value, i) => value !== HEADERS[i])) throw new Error('Unexpected header layout.');
  return sh;
}

function safeText_(value) {
  const text = value === false || value == null ? '' : String(value);
  return /^[=+\-@]/.test(text) ? "'" + text : text;
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}
