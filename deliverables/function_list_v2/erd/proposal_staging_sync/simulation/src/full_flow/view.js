// ---------- view ----------
const H = 'h';
let cur = 1, filt = 'all';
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

const nz = (x) => (x == null || x === '' ? '<span class="nul">NULL</span>' : x);
function tK(s) {
  const cols = [['STG_ID', H], ['PERIOD', H], ['ACTION', H], ['PART_STATUS', H], ['OPERATOR_ID'], ['PART_NO'], ['PART_NAME'], ['SHIPPING_BOX_QTY'], ['MAX_SHIPPING_BOX_QTY'], ['MAX_ALLOWANCE_QTY'], ['OPERATION_TYPE', H], ['SOURCE', H], ['UPLOAD_ID', H], ['SYNC_STATUS', H], ['SYNC_DT', H], ['CREATED_BY', H], ['CREATED_DT', H], ['CHANGED_BY', H], ['CHANGED_DT', H]];
  const rs = shown(clone(s.K), 'K', s);
  return `<table><thead>${th(cols)}</thead><tbody>${rs.map((r) => `<tr class="${cls(r, s)}"><td>${r.id}</td><td>${r.per}</td><td>${pill(r.act)}</td><td>${r.ps}</td><td>P6</td><td>${r.p}</td><td>${NAME(r.p)}</td><td class="n">${r.pcs}</td><td class="n">${r.max}</td><td class="n">${r.pcs * r.max}</td><td>${r.op}</td><td>${r.src}</td><td>${nz(r.upl)}</td><td>${stTxt(r.st, r)}</td><td>${nz(r.run ? sdtOf(r.run) : '')}</td><td>${r.by}</td><td>${r.dt}</td><td>${nz(r.chb)}</td><td>${nz(r.chd)}</td></tr>`).join('') || `<tr><td colspan="${cols.length}">No row</td></tr>`}</tbody></table>`;
}
function tE(s) {
  const cols = [['STG_ID', H], ['PERIOD', H], ['NSP_PART_NO', H], ['DEST_CODE', H], ['ACTION', H], ['PART_NO'], ['BUYER_PD'], ['ORDER_TYPE'], ['TRANSPORT_CODE'], ['MAX_SHIPPING_BOX_RCS'], ['SOURCE', H], ['UPLOAD_ID', H], ['SYNC_STATUS', H], ['SYNC_DT', H], ['CREATED_BY', H], ['CREATED_DT', H], ['CHANGED_BY', H], ['CHANGED_DT', H]];
  const rs = shown(clone(s.E), 'E', s);
  return `<table><thead>${th(cols)}</thead><tbody>${rs.map((r) => `<tr class="${cls(r, s)}"><td>${r.id}</td><td>${r.per}</td><td>${r.p}</td><td>${DEST[r.d]}</td><td>${pill(r.act)}</td><td>${r.p.replace(/-/g, '')}</td><td>${DEST[r.d].slice(0, 5)}-${DEST[r.d].slice(5)}</td><td>${r.ot}</td><td>2</td><td class="n">${r.cd}</td><td>${r.src}</td><td>${nz(r.upl)}</td><td>${stTxt(r.st, r)}</td><td>${nz(r.run ? sdtOf(r.run) : '')}</td><td>${r.by}</td><td>${r.dt}</td><td>${nz(r.chb)}</td><td>${nz(r.chd)}</td></tr>`).join('') || `<tr><td colspan="${cols.length}">No row</td></tr>`}</tbody></table>`;
}
function tG(s) {
  const cols = [['STG_ID', H], ['PERIOD', H], ['ACTION', H], ['DEPOT_CODE'], ['P_NO'], ['DESTINATION_CODE'], ['MAKER_CODE'], ['DOMESTIC_OVERSEAS'], ['TOPAS_ORDER_TYPE'], ['ORDER_TRANSPORTATION_CODE'], ['SOURCE', H], ['UPLOAD_ID', H], ['SYNC_STATUS', H], ['SYNC_DT', H], ['CREATED_BY', H], ['CREATED_DT', H], ['CHANGED_BY', H], ['CHANGED_DT', H]];
  const rs = shown(clone(s.G), 'G', s);
  return `<table><thead>${th(cols)}</thead><tbody>${rs.map((r) => `<tr class="${cls(r, s)}"><td>${r.id}</td><td>${r.per}</td><td>${pill(r.act)}</td><td>01</td><td>${r.p}</td><td>${DEST[r.d]}</td><td>A</td><td>2</td><td>3</td><td>2</td><td>${r.src}</td><td>${nz(r.upl)}</td><td>${stTxt(r.st, r)}</td><td>${nz(r.run ? sdtOf(r.run) : '')}</td><td>${r.by}</td><td>${r.dt}</td><td>${nz(r.chb)}</td><td>${nz(r.chd)}</td></tr>`).join('') || `<tr><td colspan="${cols.length}">No row</td></tr>`}</tbody></table>`;
}
const mt = (s, tag) => (s.touched.includes(tag) ? ' r-touch' : '');
const keepRow = (s, tag) => filt !== 'step' || s.touched.includes(tag);
function tM(s) {
  const cols = ['PART_NO', 'PERIOD', 'PART_NAME', 'MIN_MAD', 'PCS_CASE', 'MAX_CASE_DAY', 'TOTAL_PCS_DAY', 'PART_STATUS', 'LAST_SOURCE', 'LAST_UPLOAD_ID', 'CREATED_BY', 'CREATED_DT', 'CHANGED_BY', 'CHANGED_DT'];
  const rows = [];
  Object.keys(s.M).sort().forEach((per) => Object.keys(s.M[per]).sort().forEach((p) => {
    const m = s.M[per][p], x = s.META[per + '|' + p] || {}, tag = 'M' + per + '|' + p;
    if (!keepRow(s, tag)) return;
    rows.push(`<tr class="${mt(s, tag)}"><td>${p}</td><td>${per}</td><td>${NAME(p)}</td><td class="n">${m.mad}</td><td class="n">${m.pcs}</td><td class="n">${m.max}</td><td class="n">${m.pcs * m.max}</td><td>${m.st}</td><td>${x.src}</td><td>${nz(x.upl)}</td><td>${x.cb}</td><td>${x.cdt}</td><td>${nz(x.chb)}</td><td>${nz(x.chd)}</td></tr>`);
  }));
  return `<table><thead><tr>${cols.map((c, i) => `<th${i < 2 ? ' class="pk"' : ''}>${c}</th>`).join('')}</tr></thead><tbody>${rows.join('') || `<tr><td colspan="${cols.length}">No row</td></tr>`}</tbody></table>`;
}
function tD(s) {
  const cols = ['PART_NO', 'PERIOD', 'DEST_CODE', 'ORDER_TYPE', 'CASE_DAY', 'CREATED_BY', 'CREATED_DT', 'CHANGED_BY', 'CHANGED_DT'];
  const rows = [];
  Object.keys(s.M).sort().forEach((per) => Object.keys(s.M[per]).sort().forEach((p) => Object.entries(s.M[per][p].d).forEach(([k, v]) => {
    const [d, ot] = k.split('|'), x = s.DMETA[per + '|' + p + '|' + k] || {}, tag = 'D' + per + '|' + p + '|' + k;
    if (!keepRow(s, tag)) return;
    rows.push(`<tr class="${mt(s, tag)}"><td>${p}</td><td>${per}</td><td>${DEST[d]} <span class="dn">${d}</span></td><td>${ot}</td><td class="n">${v}</td><td>${x.cb}</td><td>${x.cdt}</td><td>${nz(x.chb)}</td><td>${nz(x.chd)}</td></tr>`);
  })));
  s.delD.forEach((r) => { const [d, ot] = r.k.split('|'); rows.push(`<tr class="r-del r-touch"><td>${r.p}</td><td>${r.per}</td><td>${DEST[d]} <span class="dn">${d}</span></td><td>${ot}</td><td class="n">${r.v}</td><td>${r.meta ? r.meta.cb : ''}</td><td>${r.meta ? r.meta.cdt : ''}</td><td colspan="2">deleted in this step</td></tr>`); });
  return `<table><thead><tr>${cols.map((c, i) => `<th${i < 4 ? ' class="pk"' : ''}>${c}</th>`).join('')}</tr></thead><tbody>${rows.join('') || `<tr><td colspan="${cols.length}">No row</td></tr>`}</tbody></table>`;
}
function tH(s) {
  const cols = ['HIST_ID', 'PART_NO', 'PERIOD', 'EVENT_TYPE', 'SOURCE', 'UPLOAD_ID', 'DEST_CODE', 'ORDER_TYPE', 'FIELD_NAME', 'OLD_VALUE', 'NEW_VALUE', 'REMARK', 'CREATED_BY', 'CREATED_DT'];
  const rs = s.H.filter((r) => keepRow(s, 'H' + r.id));
  return `<table><thead><tr>${cols.map((c) => `<th>${c}</th>`).join('')}</tr></thead><tbody>${rs.map((r) => `<tr class="${mt(s, 'H' + r.id)}"><td>${r.id}</td><td>${r.p}</td><td>${r.per}</td><td>${r.ev}</td><td>${r.src}</td><td>${nz(r.upl)}</td><td>${r.d ? DEST[r.d] : nz(null)}</td><td>${nz(r.ot)}</td><td>${r.field}</td><td>${nz(r.ov)}</td><td>${nz(r.nv)}</td><td class="t">${nz(r.remark)}</td><td>${r.by}</td><td>${r.dt}</td></tr>`).join('') || `<tr><td colspan="${cols.length}">No row yet</td></tr>`}</tbody></table>`;
}
function inputBox(s) {
  const i = s.input; if (!i) return '';
  const who = USER[s.actor] || s.actor;
  if (i.kind === 'add' || i.kind === 'part') {
    const body = '<table><thead><tr><th>Field</th>' + (i.kind === 'part' ? '<th>Before</th>' : '') + '<th>Entered</th><th></th></tr></thead><tbody>' +
      i.rows.map(([l, o, n, f]) => `<tr class="${f === 'changed' ? 'r-chg' : ''}"><td class="lbl">${l}</td>${i.kind === 'part' ? `<td>${o ?? ''}</td>` : ''}<td>${n}</td><td class="flag">${f}</td></tr>`).join('') + '</tbody></table>';
    return `<div class="file nsp"><h4>NSP screen · ${i.title} · ${who}</h4><div class="tbl">${body}</div><p class="note">[Save] → master saved first, then <code>SP_STG_WRITE</code> per changed value (same transaction).</p></div>`;
  }
  if (i.kind === 'mapping') {
    const body = '<table><thead><tr><th>Destination</th><th>Order Type</th><th>Case/Day before</th><th>Case/Day entered</th><th></th></tr></thead><tbody>' +
      i.rows.map((r) => `<tr class="${r[4] ? 'r-chg' : ''}"><td>${r[0]}</td><td>${r[1]}</td><td class="n">${r[2]}</td><td class="n">${r[3]}</td><td class="flag">${r[4]}</td></tr>`).join('') +
      `<tr><td colspan="3" class="lbl">Total Case/Day (used / quota)</td><td class="n">${i.total} / ${i.max}</td><td class="flag">${i.total <= i.max ? 'OK' : 'over'}</td></tr></tbody></table>`;
    return `<div class="file nsp"><h4>NSP screen · Export Crossdock Master · ${i.title} · ${i.p} · ${mon(i.per)} · ${who}</h4><div class="tbl">${body}</div><p class="note">[Save] → TB_M_PART_CANDIDATE_DEST per destination (insert / update / delete), then <code>SP_STG_WRITE</code> per changed destination.</p></div>`;
  }
  if (i.kind === 'upload') {
    const body = '<table><thead><tr>' + i.cols.map((c) => `<th>${c}</th>`).join('') + '</tr></thead><tbody>' +
      i.rows.map((r) => { const hl = r[i.cols.length] || []; return '<tr>' + i.cols.map((c, j) => `<td class="${hl.includes(j) ? 'cell-chg' : ''}${typeof r[j] === 'number' ? ' n' : ''}">${r[j] === '' ? '' : r[j]}</td>`).join('') + '</tr>'; }).join('') + '</tbody></table>';
    return `<div class="file nsp"><h4>NSP screen · ${i.title} · ${who}</h4><p class="note">File <code>${i.file}</code>, sheet "Upload" → [Validate file] · Upload ID ${i.id}</p><div class="tbl">${body}</div><p class="note">${i.note}</p></div>`;
  }
  if (i.kind === 'batch') {
    const body = '<table><thead><tr>' + i.cols.map((c) => `<th>${c}</th>`).join('') + '</tr></thead><tbody>' + i.rows.map((r) => '<tr>' + r.map((x) => `<td${typeof x === 'number' ? ' class="n"' : ''}>${x}</td>`).join('') + '</tr>').join('') + '</tbody></table>';
    return `<div class="file nsp"><h4>${i.title}</h4><div class="tbl">${body}</div><p class="note">Avg MAD ≥ Min MAD → Active, else Inactive. Candidate parts registered for a later period are not calculated yet.</p></div>`;
  }
  if (i.kind === 'sync') return `<div class="file nsp"><h4>NSP screen · Export Crossdock Master · ${who}</h4><p><span class="btnlike">Sync (${i.n})</span> &nbsp; n = parts + periods with a staging row SYNC_STATUS 0, whatever the filter.</p></div>`;
  if (i.kind === 'resend') return `<div class="file nsp"><h4>NSP screen · Export Crossdock Master · ${who}</h4><p><span class="btnlike">Re-send last Sync</span> &nbsp; run ${i.run}: the same rows, nothing changes in the staging.</p></div>`;
  return '';
}
function render() {
  const s = STEPS[cur];
  document.querySelectorAll('#steps .chip').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.i) === cur)));
  document.getElementById('story').innerHTML = `<span class="eyebrow">Step ${cur} · ${s.t} · ${USER[s.actor] || s.actor} · ${s.label}</span><p>${s.story}</p>`;
  document.getElementById('inputBox').innerHTML = inputBox(s);
  document.getElementById('callsBox').innerHTML = `<div class="card"><div class="head"><h3>What NSP and the RPA do</h3><span class="pill p-none">${KIND[s.kind]}</span></div><pre class="calls">${s.calls.join('\n')}</pre></div>` + rpaBox(s);
  let f = '';
  if (s.gsent && s.gsent.length) f += `<div class="file"><h4>XD06 · GTOPAS WVJA5204</h4><div class="tbl"><table><thead><tr><th class="h">Action</th><th>Depot Code</th><th>P/No.</th><th>Destination Code</th><th>Maker Code</th><th>Domestic/Overseas</th><th>TOPAS Order Type</th><th>Order Transportation Code</th><th class="h">Result</th></tr></thead><tbody>${s.gsent.map((r) => `<tr><td>${r.act === 'DELETE' ? 'Delete (MT = DEL)' : 'Add'}</td><td>01</td><td>${r.p}</td><td>${DEST[r.d]}</td><td>A</td><td>2</td><td>3</td><td>2</td><td class="${r.res === 'FAILED' ? 'ngc' : 'okc'}">${r.res}</td></tr>`).join('')}</tbody></table></div></div>`;
  if (s.files) {
    const n = s.files.run;
    f += fileTable(`XD07 · 1 EXPORT_PRE · LLM9Q880_${n}_1_EXPORT_PRE.xls`, s.files.pre, 'e') + fileTable(`XD07 · 2 KANBAN · LLM9Q910_${n}_2_KANBAN.xls`, s.files.kan, 'k') + fileTable(`XD07 · 3 EXPORT_POST · LLM9Q880_${n}_3_EXPORT_POST.xls`, s.files.post, 'e');
  }
  document.getElementById('filesBox').innerHTML = f ? `<div class="files">${f}</div>` : '';
  document.getElementById('apole').innerHTML = apole(s);
  document.getElementById('gtopas').innerHTML = gtopas(s);
  ['tm', 'td', 'th2', 'tk', 'te', 'tg'].forEach((id, j) => (document.getElementById(id).innerHTML = [tM, tD, tH, tK, tE, tG][j](s)));
}
const PHASE = { 0: 'November 2026 · Current 202611', 9: 'Day D and December 2026', 21: 'Day D and January 2027' };
document.getElementById('steps').innerHTML = STEPS.map((s, i) => (PHASE[i] ? `<span class="phase">${PHASE[i]}</span>` : '') + `<button class="chip" type="button" id="step-${i}" data-i="${i}"><b>${s.t.slice(0, 6)} ${s.t.slice(12)}</b>${s.label}</button>`).join('');
document.querySelectorAll('#steps .chip').forEach((b) => b.addEventListener('click', () => { cur = Number(b.dataset.i); render(); }));
[['f-all', 'all'], ['f-step', 'step'], ['f-open', 'open']].forEach(([id, v]) => document.getElementById(id).addEventListener('click', () => {
  filt = v; ['f-all', 'f-step', 'f-open'].forEach((x) => document.getElementById(x).setAttribute('aria-pressed', String(x === id))); render();
}));
document.getElementById('learn').innerHTML = LEARN.map((t) => `<li>${t}</li>`).join('');
render();
