// Args: master.json, workbook hiện có, thư mục preview tạm.
import fs from 'node:fs/promises';
import {FileBlob, SpreadsheetFile, Workbook} from '@oai/artifact-tool';

const [source, destination, previews] = process.argv.slice(2);
const payload = JSON.parse((await fs.readFile(source, 'utf8')).replace(/^\uFEFF/, ''));
const present = await fs.access(destination).then(()=>true,()=>false);
const wb = present ? await SpreadsheetFile.importXlsx(await FileBlob.load(destination)) : Workbook.create();
const existing = new Set((await wb.inspect({kind:'sheet',include:'name',maxChars:10000})).ndjson.split('\n').filter(Boolean).map(line=>JSON.parse(line).name).filter(Boolean));
const normalize = matrix=>matrix.map(row=>row.map(value=>value===''||value===undefined?null:value));
await fs.mkdir(previews,{recursive:true});
if (process.argv.includes('--inspect')) {
  for (const name of ['khach_hang','bang_gia','chi_tiet_bang_gia','tuyen_giao']) {
    if (!existing.has(name)) continue;
    const blob=await wb.render({sheetName:name,range:'A1:E5',scale:1,format:'png'});
    await fs.writeFile(`${previews}/${name}-before.png`,new Uint8Array(await blob.arrayBuffer()));
  }
  console.log((await wb.inspect({kind:'sheet',include:'name',maxChars:6000})).ndjson);
  process.exit(0);
}
const check = [];
const changed=[];
for (const t of payload.tables) {
  const ws = existing.has(t.name) ? wb.worksheets.getItem(t.name) : wb.worksheets.add(t.name);
  const values = [t.fields, ...t.rows];
  if (existing.has(t.name) && JSON.stringify(normalize(ws.getUsedRange().values))===JSON.stringify(normalize(values))) {
    check.push({sheet:t.name,rows:t.rows.length,cols:t.fields.length,unchanged:true});
    continue;
  }
  changed.push(t.name);
  // Xóa vùng cũ để không còn cột/dòng dư khi template đổi cấu trúc.
  ws.getUsedRange()?.clear({applyTo:'all'});
  const range = ws.getRangeByIndexes(0, 0, values.length, t.fields.length);
  range.values = values;
  range.format.font = {name:'Calibri', size:11};
  range.format.rowHeight = 18;
  range.format.verticalAlignment = 'center';
  ws.getRangeByIndexes(0,0,1,t.fields.length).format = {
    fill:'#A84B16', font:{name:'Calibri',size:11,bold:true,color:'#FFFFFF'},
    wrapText:true, rowHeight:32, verticalAlignment:'center', horizontalAlignment:'left'
  };
  for (let c=0;c<t.fields.length;c++) {
    const longest = Math.max(t.fields[c].length,...t.rows.map(r=>String(r[c]??'').length));
    ws.getRangeByIndexes(0,c,values.length,1).format.columnWidth = Math.min(65, Math.max(14,longest+2));
  }
  ws.freezePanes.freezeRows(1);
  if (!existing.has(t.name)) ws.showGridLines=false;
  check.push({sheet:t.name,rows:t.rows.length,cols:t.fields.length,unchanged:false});
}
wb.recalculate();
for (const t of payload.tables) {
  if (!changed.includes(t.name)) continue;
  const blob=await wb.render({sheetName:t.name,range:`A1:D${Math.min(t.rows.length+1,5)}`,scale:1,format:'png'});
  await fs.writeFile(`${previews}/${t.name}-after.png`,new Uint8Array(await blob.arrayBuffer()));
}
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!',options:{useRegex:true,maxResults:20},maxChars:2000});
console.log(errors.ndjson);
await (await SpreadsheetFile.exportXlsx(wb)).save(destination);
const saved = await SpreadsheetFile.importXlsx(await FileBlob.load(destination));
for (const t of payload.tables) {
  const actual=saved.worksheets.getItem(t.name).getRangeByIndexes(0,0,t.rows.length+1,t.fields.length).values;
  if(JSON.stringify(normalize(actual))!==JSON.stringify(normalize([t.fields,...t.rows]))) {
    console.log(JSON.stringify({sheet:t.name,actual:actual.slice(0,2),expected:[t.fields,...t.rows].slice(0,2)}));
    throw Error('Saved values differ: '+t.name);
  }
}
await fs.writeFile(`${previews}/workbook-check.json`,JSON.stringify({tables:check.length,saved_values_equal:true,changed,sheets:check},null,2));
console.log(JSON.stringify({tables:check.length,saved_values_equal:true,changed}));
