// ---------- view ----------
const LEG = [
  [1, 'Max down', 'EXPORT_PRE → KANBAN', 'The destinations come down first, so they fit the old Max still in AP POLE.'],
  [2, 'Max up', 'KANBAN → EXPORT_POST', 'The new Max goes first, then the destinations use it.'],
  [3, 'Max same', 'KANBAN → EXPORT_POST', 'Only Pcs/Case changed, or a new period with the same Max.'],
  [4, 'Never sent', 'KANBAN → EXPORT_POST', 'AP POLE needs the part before any destination.'],
  [5, 'Destinations only', 'EXPORT_POST only', 'Header row ACTION EDIT (OPERATION_TYPE 5) with the current Kanban values; not in the KANBAN file.'],
];
const FILES = [['pre', 1, 'EXPORT_PRE', 'LLM9Q880'], ['kan', 2, 'KANBAN', 'LLM9Q910'], ['post', 3, 'EXPORT_POST', 'LLM9Q880']];
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const bpd = (d) => DEST[d].slice(0, 5) + '-' + DEST[d].slice(5);
const th = (cols) => '<tr>' + cols.map(([c, h]) => `<th${h ? ' class="h"' : ''}>${c}</th>`).join('') + '</tr>';
const tbl = (cols, rows, empty) => `<div class="tbl"><table><thead>${th(cols)}</thead><tbody>${rows.join('') || `<tr><td class="t" colspan="${cols.length}">${empty}</td></tr>`}</tbody></table></div>`;
const fname = (n, nm, tpl) => `${tpl}_${RUN}_${n}_${nm}.xls`;
const H = 1;

document.getElementById('legend').innerHTML = LEG.map(([n, t, o, d]) => `<div class="lg"><span><span class="ot">${n}</span> <b>${t}</b></span><span class="mono">${o}</span><span class="note">${d}</span></div>`).join('');

function changes(x) {
  const rows = [];
  Object.keys(x.after).forEach((p) => {
    const a = x.after[p], b = x.before[p];
    ['st', 'pcs', 'max'].forEach((k) => { if (a[k] !== b[k]) rows.push([p, { st: 'Status', pcs: 'Pcs/Case', max: 'Max Case/Day' }[k], b[k], a[k]]); });
    const keys = [...new Set([...Object.keys(b.d), ...Object.keys(a.d)])];
    keys.forEach((k) => { if (a.d[k] !== b.d[k]) { const [d, ot] = k.split('|'); rows.push([p, `Case/Day ${d} (${ot})`, b.d[k] ?? '–', a.d[k] ?? 'removed']); } });
  });
  return tbl([['Part'], ['Item'], ['Before (sent)'], ['After']], rows.map((r) => `<tr><td>${r[0]}</td><td class="t">${r[1]}</td><td>${r[2]}</td><td class="chg">${r[3]}</td></tr>`), 'No change');
}
// columns of the final ERD (2-Dec); PK columns marked "PK"; yellow header = not written to the file / screen
const PKC = (c) => [c + ' PK', H];
function staging(x) {
  const del = (tag) => x.deleted.filter((d) => d.tbl === tag).map((d) => ({ ...d.row, del: d.why }));
  const kr = [...x.K, ...del('K')].sort((a, b) => a.id - b.id), er = [...x.E, ...del('E')].sort((a, b) => a.id - b.id), gr = [...x.G, ...del('G')].sort((a, b) => a.id - b.id);
  const st = (r) => r.del ? `deleted (${r.del})` : '1';
  const sdt = (r) => r.del ? 'NULL' : sdtOf(RUN);
  const k = tbl([PKC('PART_NO'), PKC('PERIOD'), PKC('ACTION'), ['PART_STATUS', H], ['OPERATOR_ID'], ['PART_NAME'], ['SHIPPING_BOX_QTY'], ['MAX_SHIPPING_BOX_QTY'], ['MAX_ALLOWANCE_QTY', H], ['OPERATION_TYPE', H], ['SOURCE', H], ['SYNC_STATUS', H], ['SYNC_DT', H]],
    kr.map((r) => `<tr class="${r.del ? 'del' : ''}"><td>${r.p}</td><td>${r.per}</td><td>${r.act}</td><td>${r.ps}</td><td>P6</td><td>${NAME(r.p)}</td><td class="n">${r.pcs}</td><td class="n">${r.max}</td><td class="n">${r.pcs * r.max}</td><td><span class="ot">${r.op}</span></td><td>${r.src}</td><td>${st(r)}</td><td>${sdt(r)}</td></tr>`), 'No Kanban row in the run');
  const e = tbl([PKC('PERIOD'), PKC('PART_NO'), PKC('DEST_CODE'), PKC('BUYER_PD'), PKC('ORDER_TYPE'), PKC('ACTION'), ['NSP_PART_NO'], ['TRANSPORT_CODE'], ['MAX_SHIPPING_BOX_PCS'], ['SOURCE', H], ['SYNC_STATUS', H], ['SYNC_DT', H]],
    er.map((r) => `<tr class="${r.del ? 'del' : ''}"><td>${r.per}</td><td>${r.p}</td><td>${DEST[r.d]} <span class="note">${r.d}</span></td><td>${bpd(r.d)}</td><td>${r.ot}</td><td>${r.act}</td><td>${r.p.replace(/-/g, '')}</td><td>2</td><td class="n">${r.cd}</td><td>${r.src}</td><td>${st(r)}</td><td>${sdt(r)}</td></tr>`), 'No Export row in the run');
  const g = gr.length ? `<div class="stack"><h4>TB_H_STG_GTOPAS</h4>${tbl([PKC('PERIOD'), PKC('P_NO'), PKC('DESTINATION_CODE'), PKC('ACTION'), ['DEPOT_CODE'], ['MAKER_CODE'], ['DOMESTIC_OVERSEAS'], ['TOPAS_ORDER_TYPE'], ['ORDER_TRANSPORTATION_CODE'], ['SOURCE', H], ['SYNC_STATUS', H], ['SYNC_DT', H], ['TB_M_PART_CANDIDATE_DESTORDER_TYPE', H]],
    gr.map((r) => `<tr class="${r.del ? 'del' : ''}"><td>${r.per}</td><td>${r.p}</td><td>${DEST[r.d]} <span class="note">${r.d}</span></td><td>${r.act}</td><td>01</td><td>A</td><td>2</td><td>3</td><td>2</td><td>${r.src}</td><td>${st(r)}</td><td>${sdt(r)}</td><td>${r.ot || 'NULL'}</td></tr>`), '')}</div>` : '';
  return `<p class="note">Columns of the final ERD (2-Dec); PK = business key + ACTION, no STG_ID: a new change of a key writes the row of its PK again, also a sent row. Audit columns (CREATED_* / CHANGED_*) not shown. PART_NO keeps the "-", NSP_PART_NO is the part number of the file (assumption: the ERD does not say).</p>`
    + `<div class="stack"><h4>TB_H_STG_APPOLE_KANBAN</h4>${k}</div><div class="stack"><h4>TB_H_STG_APPOLE_EXPORT</h4>${e}</div>${g}`;
}
function viewRows(x) {
  const hdr = (p) => x.K.find((k) => k.p === p);
  const rows = [...x.f.pre.map((v) => [1, v]), ...x.f.post.map((v) => [3, v])].sort((a, b) => a[0] - b[0]);
  const e = tbl([['PART_NO', H], ['DEST_CODE', H], ['ACTION', H], ['FILE_NO', H], ['ROW_ORDER', H], ['BUYER_PD'], ['ORDER_TYPE'], ['MAX_SHIPPING_BOX_PCS'], ['Why', H]],
    rows.map(([n, v]) => { const h = hdr(v.r.p);
      return `<tr><td>${v.r.p}</td><td>${DEST[v.r.d]}</td><td>${v.r.act}</td><td><span class="fb f${n}">${n}</span></td><td>${v.ro}</td><td>${bpd(v.r.d)}</td><td>${v.r.ot}</td><td class="n">${v.r.cd}</td><td class="t">Kanban row ${h.act} of the part: OPERATION_TYPE ${h.op} → file ${n}; ACTION ${v.r.act} → ROW_ORDER ${v.ro} (DELETE 1, EDIT 2, ADD 3)</td></tr>`; }), 'No row');
  const kv = tbl([['PART_NO'], ['ACTION', H], ['OPERATION_TYPE', H], ['In file 2?', H]],
    x.K.map((r) => `<tr><td>${r.p}</td><td>${r.act}</td><td><span class="ot">${r.op}</span></td><td class="t">${r.op === 5 ? 'No: header only (ACTION EDIT, OPERATION_TYPE 5), Kanban unchanged' : 'Yes'}</td></tr>`), 'No row');
  return `<p class="note">Final ERD: the value sent before is not kept, so the view orders the Export rows of a part by ACTION (DELETE, then EDIT, then ADD) and then by DEST_CODE. A destination going down and another going up are both EDIT: their order follows DEST_CODE, not the direction.</p>`
    + `<div class="stack"><div class="stack"><h4>V_APPOLE_UPLOAD_EXPORT</h4><code>WHERE SYNC_DT = '${sdtOf(RUN)}'</code>${e}</div><div class="stack"><h4>V_APPOLE_UPLOAD_KANBAN</h4><code>WHERE SYNC_DT = '${sdtOf(RUN)}'</code>${kv}</div></div>`;
}
function orderStrip(x) {
  return `<div class="order">${FILES.map(([k, n, nm]) => { const l = x.f[k]; return `<div class="fstep f${n}${l.length ? '' : ' off'}"><span class="no">File ${n}</span><b>${nm}</b><span class="note">${l.length ? l.length + ' row(s)' : 'no row: file not made'}</span></div>`; }).join('')}</div>`;
}
function fileCards(x) {
  return `<div class="files">${FILES.filter(([k]) => x.f[k].length).map(([k, n, nm, tpl]) => {
    const l = x.f[k];
    const body = k === 'kan'
      ? tbl([['Effective Month'], ['Effective Year'], ['Operator ID'], ['Part No.'], ['Part Name'], ['Shipping Box Qty'], ['Max Shipping Box Qty'], ['Max Allowance Qty'], ['Packing/Pallet Type … Outer-Qty']],
          l.map((v) => `<tr><td>${v.r.per.slice(4)}</td><td>${v.r.per.slice(0, 4)}</td><td>P6</td><td>${v.r.p}</td><td>${NAME(v.r.p)}</td><td class="n">${v.r.pcs}</td><td class="n">${v.r.max}</td><td></td><td></td></tr>`), '')
      : tbl([['Effective Month'], ['Effective Year'], ['Part No.'], ['Shipping Box Qty'], ['Max Shipping Box by Part No.'], ['Buyer-PD'], ['Order Type'], ['Transport Code'], ['Max Shipping Box (RCS)'], ['Max Allowance Qty'], ['Packing/Pallet Type']],
          l.map((v) => `<tr><td>${v.r.per.slice(4)}</td><td>${v.r.per.slice(0, 4)}</td><td>${v.r.p.replace(/-/g, '')}</td><td></td><td></td><td>${bpd(v.r.d)}</td><td>${v.r.ot}</td><td>2</td><td class="n">${v.r.cd}</td><td></td><td></td></tr>`), '');
    return `<div class="file f${n}"><h4><span class="fb f${n}">${n}</span> ${nm} · template ${tpl}</h4><span class="fn">${fname(n, nm, tpl)} · header on row 3, data from row 4, empty columns left blank</span>${body}</div>`;
  }).join('') || '<p class="note">No file: nothing to upload to AP POLE in this run.</p>'}</div>`;
}
function rowName(kind, v) { return kind === 'k' ? `${v.r.p} Kanban Max ${v.r.max}` : `${v.r.p} ${v.r.d} ${bpd(v.r.d)} (${v.r.ot}) → ${v.r.cd}`; }
function checkTbl(rows) {
  return tbl([['#'], ['File'], ['Row'], ['Part total (RCS)'], ['Max in AP POLE'], ['Result']],
    rows.map((y, i) => {
      if (y.skip) return `<tr class="skip"><td>${i + 1}</td><td></td><td class="t">${rowName(y.kind, y.x)}</td><td></td><td></td><td class="t">not uploaded (the run stopped)</td></tr>`;
      const n = y.n || '';
      return `<tr class="${y.chk.ok ? '' : 'bad'}"><td>${i + 1}</td><td>${n ? `<span class="fb f${n}">${n}</span>` : (y.kind === 'k' ? 'KANBAN' : 'Export')}</td><td class="t">${rowName(y.kind, y.x)}</td><td class="n">${y.chk.t}</td><td class="n">${y.chk.mx ?? '– (part not in AP POLE)'}</td><td>${y.chk.ok ? '<span class="ok">OK</span>' : '<span class="ng">Rejected: total above Max</span>'}</td></tr>`;
    }), 'No row uploaded');
}
function gtopas(x) {
  const r = x.rpa;
  const sc = r.sc === '1' ? 'Scenario 1: GTOPAS rows in the run, XD06 first, XD07 only when XD06 succeeded' : 'Scenario 2: no GTOPAS row, XD07 at once';
  const g = x.gsent.length ? tbl([['ACTION'], ['P/No.'], ['Destination Code'], ['XD06 result']], x.gsent.map((y) => `<tr><td>${y.act}</td><td>${y.p}</td><td>${DEST[y.d]} <span class="note">${y.d}</span></td><td>${y.res}</td></tr>`), '') : '';
  return `<p><span class="pill ${r.sc === '1' ? 'p-ok' : 'p-off'}">${r.sc === '1' ? 'XD06 + XD07' : 'XD07 only'}</span> ${sc}. Result: XD06 ${r.g}, XD07 ${r.ap}.</p>${g}`;
}
function render(i) {
  const x = RES[i], s = x.s;
  document.querySelectorAll('.pick').forEach((b, j) => b.setAttribute('aria-pressed', String(j === i)));
  const okRows = x.ok.map(([kind, v, n]) => ({ kind, x: v, chk: v.chk, n }));
  document.getElementById('scen').innerHTML = `<article class="scen" aria-live="polite">
    <div class="story"><span class="eyebrow">Scenario ${i + 1} · OPERATION_TYPE ${s.ot.join(', ')}</span><h2>${esc(s.title)}</h2><p>${esc(s.story)}</p></div>
    <section><h3>1. What the users saved</h3>
      ${tbl([['Time'], ['User'], ['Save']], s.acts.map(([t, by, txt]) => `<tr><td>${t}</td><td>${by}</td><td class="t">${esc(txt)}</td></tr>`), '')}
      ${changes(x)}
      <details><summary>SP_STG_WRITE calls of these saves</summary><pre class="calls">${esc(x.log.join('\n'))}</pre></details></section>
    <section><h3>2. Staging rows of the run (after [Sync]: SYNC_STATUS 1, SYNC_DT ${sdtOf(RUN)})</h3>${staging(x)}</section>
    <section><h3>3. What the views give the robot</h3>${viewRows(x)}</section>
    <section><h3>4. Upload files, in the order of upload</h3>${orderStrip(x)}<div class="why">${esc(s.why)}</div>${fileCards(x)}</section>
    <section><h3>5. AP POLE check after each uploaded row</h3><p class="note">AP POLE checks that the Max Shipping Box (RCS) of all Buyer-PD of the part in the month stays ≤ Max Shipping Box Qty.</p>${checkTbl(okRows)}</section>
    ${x.wrong.map((w, j) => `<section><h3>5${'bcd'[j]}. If the robot used another order: ${esc(w.label)}</h3>${checkTbl(w.rows)}</section>`).join('')}
    <section><h3>6. RPA parent flow</h3>${gtopas(x)}
      <details><summary>[Sync] and robot log</summary><pre class="calls">${esc(x.sync.join('\n'))}</pre></details></section>
  </article>`;
}
document.getElementById('picker').innerHTML = SCEN.map((s, i) => `<button class="pick" type="button" id="pick-${s.id}" aria-pressed="false" data-i="${i}"><span class="ots">${s.ot.map((o) => `<span class="ot">${o}</span>`).join('')}</span>${esc(s.short)}</button>`).join('');
document.getElementById('picker').addEventListener('click', (e) => { const b = e.target.closest('.pick'); if (!b) return; const i = +b.dataset.i; render(i); try { history.replaceState(null, '', '#' + SCEN[i].id); } catch (_) {} });
const fromHash = () => Math.max(0, SCEN.findIndex((s) => '#' + s.id === location.hash));
window.addEventListener('hashchange', () => render(fromHash()));
render(fromHash());
