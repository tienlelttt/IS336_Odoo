// Run: node scripts/tests/test_google_sheets_webhook.mjs
// Apps Script service mocks cover validation and retry handling. Live delivery is checked separately.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const source = fs.readFileSync(new URL('../../integrations/google_sheets_apps_script.gs',import.meta.url),'utf8');
function harness() {
  const rows = [];
  const props = {SPREADSHEET_ID:'test-spreadsheet',WEBHOOK_SECRET:'unit-test-secret'};
  let locked = false;
  const state = {busy:false,releases:0};
  const sh = {getLastRow:()=>rows.length,setFrozenRows:()=>{},getRange(r,c,n=1,m=1){
    const range = {
      getValues:()=>Array.from({length:n},(_,i)=>Array.from({length:m},(_,j)=>rows[r-1+i]?.[c-1+j]??'')),
      setValues(values){values.forEach((row,i)=>{rows[r-1+i]??=[];row.forEach((v,j)=>rows[r-1+i][c-1+j]=v);});return range;},
      setBackground:()=>range,setFontWeight:()=>range,setWrap:()=>range,setNumberFormat:()=>range,setFontFamily:()=>range,setFontSize:()=>range,
    };return range;
  }};
  const ctx=vm.createContext({console,PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k],setProperty:(k,v)=>props[k]=v})},Utilities:{getUuid:()=> 'random-test-uuid'},SpreadsheetApp:{openById:()=>({getSheetByName:()=>sh}),flush:()=>{}},LockService:{getScriptLock:()=>({tryLock:()=>{if(state.busy||locked)return false;locked=true;return true;},releaseLock:()=>{locked=false;state.releases++;}})},ContentService:{MimeType:{JSON:'application/json'},createTextOutput:text=>({text,setMimeType(){return this;}})}});
  vm.runInContext(source,ctx);
  const send=(body,key=props.WEBHOOK_SECRET)=>JSON.parse(ctx.doPost({parameter:{key},postData:{contents:JSON.stringify(body)}}).text);
  return {ctx,rows,props,state,send};
}
const payload={_model:'bh.expiry.log',_id:42,product_id:5,lot_id:8,stage:'expired',remaining_pct:-5,qty:10,value:250000,partner_id:false,expiration_date:'2026-12-01 08:00:00'};
let checks=0;
function test(name,run){run();checks++;console.log('PASS',name);}
test('valid Odoo payload creates typed row',()=>{const h=harness();const r=h.send(payload);assert.equal(r.ok,true);assert.equal(h.rows.length,2);assert.equal(h.rows[1][1],42);assert.equal(h.rows[1][5],-5);assert.equal(h.rows[1][8],'Kho công ty');});
test('retry does not append another row',()=>{const h=harness();h.send(payload);assert.equal(h.send(payload).duplicate,true);assert.equal(h.rows.length,2);assert.equal(h.state.releases,2);});
test('explicit id is accepted',()=>{const h=harness();assert.equal(h.send({...payload,id:99}).id,99);});
test('wrong secret writes nothing',()=>{const h=harness();assert.equal(h.send(payload,'wrong').error,'unauthorized');assert.equal(h.rows.length,0);});
test('missing configuration fails closed',()=>{const h=harness();delete h.props.WEBHOOK_SECRET;assert.equal(h.send(payload).error,'not_configured');});
test('missing event is rejected',()=>{const h=harness();assert.equal(JSON.parse(h.ctx.doPost(undefined).text).error,'unauthorized');});
for(const [label,bad] of [['array',[]],['null',null],['wrong model',{...payload,_model:'sale.order'}],['invalid stage',{...payload,stage:'toString'}],['bad quantity',{...payload,qty:'10'}],['negative quantity',{...payload,qty:-1}],['invalid relation',{...payload,product_id:[5,'Product']}],['invalid date',{...payload,expiration_date:'=IMPORTXML("bad")'}]]){
 test('reject '+label,()=>{const h=harness();assert.equal(h.send(bad).error,'invalid_request');assert.equal(h.rows.length,0);});
}
test('invalid JSON is rejected',()=>{const h=harness();assert.equal(JSON.parse(h.ctx.doPost({parameter:{key:h.props.WEBHOOK_SECRET},postData:{contents:'{bad'}}).text).error,'invalid_request');});
test('busy lock does not write',()=>{const h=harness();h.state.busy=true;assert.equal(h.send(payload).error,'busy');assert.equal(h.rows.length,0);});
test('unexpected header is preserved',()=>{const h=harness();h.rows.push(['User data']);assert.equal(h.send(payload).error,'write_failed');assert.equal(h.rows[0][0],'User data');assert.equal(h.state.releases,1);});
test('health response contains no configuration',()=>{const h=harness();assert.deepEqual(JSON.parse(h.ctx.doGet().text),{ok:true,service:'odoo-near-expiry',version:2});});
test('setup preserves an existing secret',()=>{const h=harness();h.ctx.setupSheet();assert.equal(h.props.WEBHOOK_SECRET,'unit-test-secret');});
console.log(`${checks} checks passed.`);
