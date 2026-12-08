import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const source = readFileSync(new URL('../../integrations/wholesale/google_forms_bridge.gs', import.meta.url), 'utf8');
let rows = [], responses = [];
let held = false;
const queue = {
  getDataRange: () => ({ getValues: () => [['header'], ...rows.map(r => [...r])] }),
  appendRow: row => rows.push([...row]),
  getRange: (r, c) => ({ setValues: values => values.forEach((row, i) => row.forEach((value, j) => { rows[r - 2 + i][c - 1 + j] = value; })) }),
};
const props = new Map([['BRIDGE_SECRET', 'unit-test-key'], ['FORM_ID', 'form'], ['RESPONSE_SHEET_ID', 'sheet']]);
const sandbox = {
  PropertiesService: { getScriptProperties: () => ({ getProperty: k => props.get(k) }) },
  LockService: { getScriptLock: () => ({ tryLock: () => { if (held) return false; held = true; return true; }, releaseLock: () => { held = false; } }) },
  FormApp: { openById: () => ({ getPublishedUrl: () => 'https://docs.google.com/forms/d/e/test/viewform', getResponses: () => responses }) },
  SpreadsheetApp: { openById: () => ({ getSheetByName: () => queue, getUrl: () => 'https://docs.google.com/spreadsheets/d/test' }), flush() {} },
  ContentService: { MimeType: { JSON: 'json' }, createTextOutput: text => ({ text, setMimeType() { return this; } }) },
};
vm.createContext(sandbox); vm.runInContext(source, sandbox);
const post = value => JSON.parse(sandbox.doPost({ postData: { contents: JSON.stringify(value) } }).text);
let checks = 0;
function check(condition) { assert.ok(condition); checks++; }
check(JSON.parse(sandbox.doGet().text).service === 'baohan-wholesale-forms');
check(post({ action: 'poll', key: 'wrong' }).error === 'unauthorized');
check(post({ action: 'info', key: 'unit-test-key' }).form_url.startsWith('https://docs.google.com/forms/'));
check(post({ action: 'poll', key: 'unit-test-key' }).records.length === 0);
const values = new Map([['Tên cửa hàng / đơn vị', 'Quán kiểm thử'], ['Người liên hệ', 'Liên hệ'], ['Email', 'test@example.test'], ['Điện thoại', '0900000000']]);
responses = [{ getId: () => 'response-1', getTimestamp: () => new Date('2026-12-08T00:00:00Z'),
  getItemResponses: () => [...values].map(([title, value]) => ({ getItem: () => ({ getTitle: () => title }), getResponse: () => value })) }];
let batch = post({ action: 'poll', key: 'unit-test-key' });
check(batch.records.length === 1 && rows.length === 1);
check(batch.records[0].email === 'test@example.test' && batch.records[0].address === '');
post({ action: 'poll', key: 'unit-test-key' }); check(rows.length === 1);
post({ action: 'ack', key: 'unit-test-key', request_id: 'response-1', error: '=formula' });
check(rows[0][2] === 'Cần kiểm tra' && rows[0][4] === "'=formula");
check(post({ action: 'poll', key: 'unit-test-key' }).records.length === 1);
check(post({ action: 'ack', key: 'unit-test-key', request_id: 'missing', reference: 'BH-0123456789ABCDEF' }).error === 'unknown_response');
post({ action: 'ack', key: 'unit-test-key', request_id: 'response-1', reference: 'BH-0123456789ABCDEF' });
check(rows[0][2] === 'Đã vào CRM' && rows[0][3] === 'BH-0123456789ABCDEF');
check(post({ action: 'poll', key: 'unit-test-key' }).records.length === 0);
check(post({ action: 'ack', key: 'unit-test-key', request_id: 'response-1', reference: 'BH-0123456789ABCDEF' }).duplicate);
check(!held);
console.log(JSON.stringify({ checks, passed: true, scope: 'isolated queue checks; not proof of live Google connectivity' }));
