// ---------- view ----------
const H = 'h';
let cur = 0, filt = 'all';
const stTxt = (v, r) => (r && r.del ? (v === 0 ? '0' : '1') + ' · deleted' : v === 0 ? '0' : '1');
const cls = (r, s) => (r.del ? 'r-sup' : r.st === 0 ? 'r-new' : 'r-sent') + (s.touched.includes(r.tag) || r.del ? ' r-touch' : '');
const pill = (a) => `<span class="pill ${a === 'ADD' ? 'p-add' : a === 'EDIT' ? 'p-edit' : a === 'KEEP' ? 'p-none' : 'p-del'}">${a}</span>`;
const th = (cols) => '<tr>' + cols.map(([c, h]) => `<th${h ? ' class="h"' : ''}>${c}</th>`).join('') + '</tr>';
function shown(rows, tag, s) {
  rows.forEach((r) => (r.tag = tag + r.id));
  // rows deleted in this step stay visible, struck, where they were
  (s.deleted || []).filter((d) => d.tbl === tag).forEach((d) => rows.push({ ...d.row, tag: d.tag, del: true }));
  rows.sort((a, b) => a.id - b.id);
  return rows.filter((r) => r.del || filt === 'all' || (filt === 'step' ? s.touched.includes(r.tag) : r.st === 0));
}
function tK(s) {
  const cols = [['STG_ID', H], ['PERIOD', H], ['ACTION', H], ['PART_STATUS', H], ['OPERATOR ID'], ['PART NO.'], ['PART NAME'], ['SHIPPING BOX QTY'], ['MAX SHIPPING BOX QTY'], ['MAX ALLOWANCE QTY'], ['OPERATION_TYPE', H], ['SOURCE', H], ['SYNC_STATUS', H], ['SYNC_DT', H], ['CREATED_BY', H], ['CREATED_DT', H]];
  const rs = shown(clone(s.K), 'K', s);
  return `<table><thead>${th(cols)}</thead><tbody>${rs.map((r) => `<tr class="${cls(r, s)}"><td>K${r.id}</td><td>${r.per}</td><td>${pill(r.act)}</td><td>${r.ps}</td><td>P6</td><td>${r.p}</td><td>${NAME(r.p)}</td><td class="n">${r.pcs}</td><td class="n">${r.max}</td><td class="n">${r.pcs * r.max}</td><td>${r.op}</td><td>${r.src}</td><td>${stTxt(r.st, r)}</td><td>${r.run ? sdtOf(r.run) : ''}</td><td>${r.by}</td><td>${r.dt}</td></tr>`).join('') || '<tr><td colspan="16">No row</td></tr>'}</tbody></table>`;
}
function tE(s) {
  const cols = [['STG_ID', H], ['PERIOD', H], ['NSP_PART_NO', H], ['DEST_CODE', H], ['ACTION', H], ['PART NO.'], ['BUYER-PD'], ['ORDER TYPE'], ['TRANSPORT CODE'], ['MAX SHIPPING BOX (RCS)'], ['SOURCE', H], ['SYNC_STATUS', H], ['SYNC_DT', H], ['CREATED_BY', H], ['CREATED_DT', H]];
  const rs = shown(clone(s.E), 'E', s);
  return `<table><thead>${th(cols)}</thead><tbody>${rs.map((r) => `<tr class="${cls(r, s)}"><td>E${r.id}</td><td>${r.per}</td><td>${r.p}</td><td>${DEST[r.d]} ${r.d}</td><td>${pill(r.act)}</td><td>${r.p.replace(/-/g, '')}</td><td>${DEST[r.d].slice(0, 5)}-${DEST[r.d].slice(5)}</td><td>${r.ot}</td><td>2</td><td class="n">${r.cd}</td><td>${r.src}</td><td>${stTxt(r.st, r)}</td><td>${r.run ? sdtOf(r.run) : ''}</td><td>${r.by}</td><td>${r.dt}</td></tr>`).join('') || '<tr><td colspan="15">No row</td></tr>'}</tbody></table>`;
}
function tG(s) {
  const cols = [['STG_ID', H], ['PERIOD', H], ['ACTION', H], ['DEPOT CODE'], ['P/NO.'], ['DESTINATION CODE'], ['MAKER CODE'], ['DOMESTIC / OVERSEAS'], ['TOPAS ORDER TYPE'], ['ORDER TRANSPORTATION CODE'], ['SOURCE', H], ['SYNC_STATUS', H], ['SYNC_DT', H], ['CREATED_DT', H]];
  const rs = shown(clone(s.G), 'G', s);
  return `<table><thead>${th(cols)}</thead><tbody>${rs.map((r) => `<tr class="${cls(r, s)}"><td>G${r.id}</td><td>${r.per}</td><td>${pill(r.act)}</td><td>01</td><td>${r.p}</td><td>${DEST[r.d]} ${r.d}</td><td>A</td><td>2</td><td>3</td><td>2</td><td>${r.src}</td><td>${stTxt(r.st, r)}</td><td>${r.run ? sdtOf(r.run) : ''}</td><td>${r.dt}</td></tr>`).join('') || '<tr><td colspan="14">No row</td></tr>'}</tbody></table>`;
}
const chk = (c) => `<td class="${c.ok ? 'okc' : 'ngc'}">${c.ok ? 'OK' : 'Rejected'}: total ${c.t} ≤ Max ${c.mx}</td>`.replace('≤', c.ok ? '≤' : '&gt;');
function fileTable(title, list, kind) {
  if (!list.length) return '';
  const body = kind === 'k'
    ? '<table><thead><tr><th>Effective Month</th><th>Effective Year</th><th>Operator ID</th><th>Part No.</th><th>Part Name</th><th>Shipping Box Qty</th><th>Max Shipping Box Qty</th><th>Max Allowance Qty</th><th class="h">OPERATION_TYPE</th><th class="h">AP POLE check after the row</th></tr></thead><tbody>' +
      list.map((x) => `<tr><td>${x.r.per.slice(4)}</td><td>${x.r.per.slice(0, 4)}</td><td>P6</td><td>${x.r.p}</td><td>${NAME(x.r.p)}</td><td class="n">${x.r.pcs}</td><td class="n">${x.r.max}</td><td></td><td>${x.r.op}</td>${chk(x.chk)}</tr>`).join('') + '</tbody></table>'
    : '<table><thead><tr><th>Effective Month</th><th>Effective Year</th><th>Part No.</th><th>Shipping Box Qty</th><th>Max Shipping Box by Part No.</th><th>Buyer-PD</th><th>Order Type</th><th>Transport Code</th><th>Max Shipping Box (RCS)</th><th>Max Allowance Qty</th><th>Packing/Pallet Type</th><th class="h">ROW_ORDER (view)</th><th class="h">AP POLE check after the row</th></tr></thead><tbody>' +
      list.map((x) => `<tr><td>${x.r.per.slice(4)}</td><td>${x.r.per.slice(0, 4)}</td><td>${x.r.p.replace(/-/g, '')}</td><td></td><td></td><td>${DEST[x.r.d].slice(0, 5)}-${DEST[x.r.d].slice(5)} ${x.r.d}</td><td>${x.r.ot}</td><td>2</td><td class="n">${x.r.cd}</td><td></td><td></td><td>${x.ro} ${x.ro === 1 ? 'down' : 'up'}${x.prev != null ? ' (was ' + x.prev + ')' : ' (new)'}</td>${chk(x.chk)}</tr>`).join('') + '</tbody></table>';
  return `<div class="file"><h4>${title}</h4><div class="tbl">${body}</div></div>`;
}
function master(s) {
  const pers = Object.keys(s.M).sort();
  const rows = [];
  pers.forEach((per) => Object.entries(s.M[per]).forEach(([p, m]) => {
    const t = Object.values(m.d).reduce((a, b) => a + b, 0);
    rows.push(`<tr><td>${per}</td><td>${p}</td><td>${m.st}</td><td class="n">${m.pcs}</td><td class="n">${m.max}</td><td class="t">${Object.entries(m.d).map(([k, v]) => k.replace('|', ' ') + ' ' + v).join(', ') || '-'}</td><td class="n">${t}</td></tr>`);
  }));
  return `<table><thead><tr><th>Period</th><th>Part</th><th>Status</th><th>Pcs/Case</th><th>Max</th><th>Destinations (Case/Day)</th><th>Total</th></tr></thead><tbody>${rows.join('')}</tbody></table>`;
}
function apole(s) {
  const months = [...new Set(Object.values(s.AP.kan).flatMap((mp) => Object.keys(mp)))].sort();
  const rows = [];
  months.forEach((mo) => Object.keys(s.AP.kan).sort().forEach((p) => {
    const k = eff(s.AP.kan[p], mo); if (!k) return;
    const ds = Object.entries(s.AP.exp[p] || {}).map(([key, mp]) => [key, eff(mp, mo)]).filter(([, v]) => v != null);
    const t = ds.reduce((a, [, v]) => a + v, 0);
    rows.push(`<tr><td>${my(mo)}</td><td>${p}</td><td class="n">${k.pcs}</td><td class="n">${k.max}</td><td class="t">${ds.map(([key, v]) => key.replace('|', ' ') + ' ' + v).join(', ') || '-'}</td><td class="${t <= k.max ? 'okc' : 'ngc'}">${t}</td></tr>`);
  }));
  return `<table><thead><tr><th>Eff. month</th><th>Part</th><th>Shipping Box</th><th>Max</th><th>Buyer-PD active (RCS)</th><th>Total</th></tr></thead><tbody>${rows.join('')}</tbody></table>`;
}
function gtopas(s) {
  const ks = Object.keys(s.GT).sort();
  return `<table><thead><tr><th>P/No.</th><th>Destination Code</th></tr></thead><tbody>${ks.map((k) => { const [p, d] = k.split('|'); return `<tr><td>${p}</td><td>${DEST[d]} ${d}</td></tr>`; }).join('')}</tbody></table>`;
}
const KIND = { start: 'Start', add: 'Add', edit: 'Edit', upload: 'Upload', calc: 'Calculation', sync: 'Sync / RPA', fail: 'Sync / RPA' };
function rpaBox(s) {
  const r = s.rpa; if (!r) return '';
  const st = (v) => `<td class="${v === 'SUCCESS' ? 'okc' : v === 'FAILED' || v === 'not started' ? 'ngc' : 't'}">${v}</td>`;
  const mail = r.g === 'FAILED' || r.ap === 'FAILED' ? 'FAILED' : 'SUCCESS';
  return `<div class="card rpa"><div class="head"><h3>RPA parent flow · run ${r.run}</h3><span class="pill ${r.sc === '1' ? 'p-add' : r.sc === '2' ? 'p-ok' : 'p-none'}">${r.sc === 'Rollover' ? 'Rollover · XD06 only' : 'Scenario ' + r.sc}</span></div>
    <div class="tbl"><table><thead><tr><th>RUN_TYPE</th><th>GTOPAS rows in the run</th><th>XD06 GTOPAS</th><th>XD07 AP POLE</th><th>E-mail</th></tr></thead>
    <tbody><tr><td>${r.type}</td><td class="n">${r.gRows}</td>${st(r.g)}${st(r.ap)}<td class="${mail === 'SUCCESS' ? 'okc' : 'ngc'}">${mail}</td></tr></tbody></table></div>
    ${r.gFail.length ? `<p class="note">GTOPAS failed on ${r.gFail.join(', ')}: XD07 not started, nothing sent to AP POLE.</p>` : ''}</div>`;
}
function render() {
  const s = STEPS[cur];
  document.querySelectorAll('#steps .chip').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.i) === cur)));
  document.getElementById('story').innerHTML = `<span class="eyebrow">Step ${cur} · ${s.t} · ${s.actor} · ${s.label}</span><p>${s.story}</p>`;
  document.getElementById('callsBox').innerHTML = `<div class="card"><div class="head"><h3>What NSP and the RPA do</h3><span class="pill p-none">${KIND[s.kind]}</span></div><pre class="calls">${s.calls.join('\n')}</pre></div>` + rpaBox(s);
  let f = '';
  if (s.gsent && s.gsent.length) f += `<div class="file"><h4>XD06 · GTOPAS WVJA5204</h4><div class="tbl"><table><thead><tr><th class="h">Action</th><th>Depot Code</th><th>P/No.</th><th>Destination Code</th><th>Maker Code</th><th>Domestic/Overseas</th><th>TOPAS Order Type</th><th>Order Transportation Code</th><th class="h">Result</th></tr></thead><tbody>${s.gsent.map((r) => `<tr><td>${r.act === 'DELETE' ? 'Delete (MT = DEL)' : 'Add'}</td><td>01</td><td>${r.p}</td><td>${DEST[r.d]}</td><td>A</td><td>2</td><td>3</td><td>2</td><td class="${r.res === 'FAILED' ? 'ngc' : 'okc'}">${r.res}</td></tr>`).join('')}</tbody></table></div></div>`;
  if (s.files) {
    const n = s.files.run;
    f += fileTable(`XD07 · 1 EXPORT_PRE · LLM9Q880_${n}_1_EXPORT_PRE.xls`, s.files.pre, 'e') + fileTable(`XD07 · 2 KANBAN · LLM9Q910_${n}_2_KANBAN.xls`, s.files.kan, 'k') + fileTable(`XD07 · 3 EXPORT_POST · LLM9Q880_${n}_3_EXPORT_POST.xls`, s.files.post, 'e');
  }
  if (false) f += `<div class="file"><h4>GTOPAS WVJA5204 (XD06)</h4><div class="tbl"><table><thead><tr><th class="h">Action on WVJA5204</th><th>Depot Code</th><th>P/No.</th><th>Destination Code</th><th>Maker Code</th><th>Domestic/Overseas</th><th>TOPAS Order Type</th><th>Order Transportation Code</th></tr></thead><tbody>${s.gsent.map((r) => `<tr><td>${r.act === 'DELETE' ? 'Delete (MT = DEL)' : 'Add'}</td><td>01</td><td>${r.p}</td><td>${DEST[r.d]}</td><td>A</td><td>2</td><td>3</td><td>2</td></tr>`).join('')}</tbody></table></div></div>`;

  document.getElementById('filesBox').innerHTML = f ? `<div class="files">${f}</div>` : '';
  document.getElementById('master').innerHTML = master(s);
  document.getElementById('apole').innerHTML = apole(s);
  document.getElementById('gtopas').innerHTML = gtopas(s);
  document.getElementById('tk').innerHTML = tK(s);
  document.getElementById('te').innerHTML = tE(s);
  document.getElementById('tg').innerHTML = tG(s);
}

const PHASE = { 0: 'November 2026 · Current 202611', 13: 'Day D and December 2026' };
document.getElementById('steps').innerHTML = STEPS.map((s, i) => (PHASE[i] ? `<span class="phase">${PHASE[i]}</span>` : '') + `<button class="chip" type="button" id="step-${i}" data-i="${i}"><b>${s.t.slice(0, 6)} ${s.t.slice(12)}</b>${s.label}</button>`).join('');
document.querySelectorAll('#steps .chip').forEach((b) => b.addEventListener('click', () => { cur = Number(b.dataset.i); render(); }));
[['f-all', 'all'], ['f-step', 'step'], ['f-open', 'open']].forEach(([id, v]) => document.getElementById(id).addEventListener('click', () => {
  filt = v; ['f-all', 'f-step', 'f-open'].forEach((x) => document.getElementById(x).setAttribute('aria-pressed', String(x === id))); render();
}));
document.getElementById('learn').innerHTML = LEARN.map((t) => `<li>${t}</li>`).join('');
cur = 1;
render();
