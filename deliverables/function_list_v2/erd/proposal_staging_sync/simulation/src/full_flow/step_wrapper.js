// ---------- full tables: audit columns, master meta and history are derived per step ----------
const USER = { RSARI: 'R. Sari (D/S)', DANGGRAINI: 'D. Anggraini (Procurement)', XD05BATCH: 'XD05 batch' };
const DS = 'RSARI', PR = 'DANGGRAINI', XB = 'XD05BATCH';
let META = {}, DMETA = {}, HIST = [], hid = 0, upn = 0;
const STEPS = [];
const pk = (per, p) => per + '|' + p;
function rowsOfM(mm) { const out = []; Object.keys(mm).sort().forEach((per) => Object.keys(mm[per]).sort().forEach((p) => out.push([per, p, mm[per][p]]))); return out; }
function hist(p, per, ev, src, upl, d, ot, field, ov, nv, by, remark) {
  HIST.push({ id: ++hid, p, per, ev, src, upl, d: d || null, ot: ot || null, field, ov: ov == null ? null : String(ov), nv: nv == null ? null : String(nv), remark: remark || null, by, dt: now });
  touched.push('H' + hid);
}
function step(t, actor, label, kind, story, fn, opt = {}) {
  calls = []; touched = []; deleted = []; files = null; gsent = null; rpa = null; now = t;
  const by = actor, src = opt.src || (kind === 'calc' || actor === XB ? 'BATCH' : 'SCREEN'), upl = opt.upl || null;
  const beforeM = clone(M), stBefore = {}, valBefore = {};
  const val = (r) => JSON.stringify([r.act, r.ps, r.pcs, r.max, r.op, r.cd, r.src]);
  [['K', K], ['E', E], ['G', G]].forEach(([tag, arr]) => arr.forEach((r) => { stBefore[tag + r.id] = r.st; valBefore[tag + r.id] = val(r); }));
  const nOpen = new Set([...K, ...E].filter((r) => r.st === 0).map((r) => r.per + '|' + r.p).concat(G.filter((r) => r.st === 0).map((r) => r.per + '|' + r.p))).size;
  fn();
  // staging audit columns
  [['K', K], ['E', E], ['G', G]].forEach(([tag, arr]) => arr.forEach((r) => {
    const k = tag + r.id;
    if (!(k in stBefore)) { r.upl = r.src === 'UPLOAD' ? upl : null; r.name = NAME(r.p); r.chb = r.chb || null; r.chd = r.chd || null; r.sdt = r.sdt || null; if (r.st === 1 && !r.sdt) r.sdt = now; }
    else if (stBefore[k] !== r.st) { r.chb = by; r.chd = now; if (r.st === 1) r.sdt = now; }
    else if (valBefore[k] !== val(r)) { r.chb = by; r.chd = now; r.upl = r.src === 'UPLOAD' ? upl : r.upl; }  // unsent row updated by a new change of the key
  }));
  // master: TB_M_PART_CANDIDATE, _DEST, history
  const delD = [];
  const lsrc = src === 'BATCH' ? 'CALC' : src;
  const ev = (f) => (kind === 'calc' ? 'CALC' : 'EDIT');
  rowsOfM(M).forEach(([per, p, m]) => {
    const key = pk(per, p), old = (beforeM[per] || {})[p];
    if (m.mad == null) { const prevPer = Object.keys(M).filter((x) => x < per && M[x][p]).sort().pop(); m.mad = old ? old.mad : prevPer ? M[prevPer][p].mad : 100; }
    if (!META[key]) {
      META[key] = { cb: by, cdt: now, chb: null, chd: null, src: lsrc, upl };
      if (kind === 'calc') {
        const prevPer = Object.keys(beforeM).filter((x) => x < per && beforeM[x][p]).sort().pop();
        const pv = prevPer ? beforeM[prevPer][p] : null;
        if (pv && pv.st !== m.st) hist(p, per, 'CALC', 'BATCH', null, null, null, 'PART_STATUS', pv.st, m.st, by, 'Status of the new period by the average MAD');
        const pd = pv ? pv.d : {};
        new Set([...Object.keys(pd), ...Object.keys(m.d)]).forEach((k) => { const [d, ot] = k.split('|'); if (pd[k] !== m.d[k]) hist(p, per, 'MAPPING', 'BATCH', null, d, ot, 'CASE_DAY', pd[k], m.d[k], by, 'Mapping of the new period'); });
      } else if (kind !== 'start') hist(p, per, 'ADD', src, upl, null, null, 'PART_STATUS', null, m.st, by, `Pcs/Case ${m.pcs}, Max Case/Day ${m.max}, Min MAD ${m.mad}`);
      touched.push('M' + key);
    } else if (old) {
      const ch = [['PCS_CASE', 'pcs'], ['MAX_CASE_DAY', 'max'], ['MIN_MAD', 'mad'], ['PART_STATUS', 'st']].filter(([, f]) => old[f] !== m[f]);
      ch.forEach(([fname, f]) => hist(p, per, ev(), src, upl, null, null, fname, old[f], m[f], by));
      if (ch.length) { Object.assign(META[key], { chb: by, chd: now, src: lsrc, upl: src === 'UPLOAD' ? upl : META[key].upl }); touched.push('M' + key); }
      new Set([...Object.keys(old.d), ...Object.keys(m.d)]).forEach((k) => { const [d, ot] = k.split('|'); if (old.d[k] !== m.d[k]) hist(p, per, 'MAPPING', src, upl, d, ot, 'CASE_DAY', old.d[k], m.d[k], by); });
    }
    Object.entries(m.d).forEach(([k, v]) => {
      const dk = key + '|' + k;
      if (!DMETA[dk] || (old && !(k in old.d))) { DMETA[dk] = { cb: by, cdt: now, chb: null, chd: null }; touched.push('D' + dk); }
      else if (old && old.d[k] !== v) { DMETA[dk].chb = by; DMETA[dk].chd = now; touched.push('D' + dk); }
    });
    if (old) Object.entries(old.d).filter(([k]) => !(k in m.d)).forEach(([k, v]) => { delD.push({ per, p, k, v, meta: clone(DMETA[key + '|' + k]) }); delete DMETA[key + '|' + k]; });
  });
  if (kind === 'start') { HIST = []; hid = 0; touched = []; }
  let input = opt.input || null;
  if (input && input.kind === 'mapping') {
    const o = beforeM[input.per][input.p].d, n = M[input.per][input.p].d;
    input.rows = [...new Set([...Object.keys(o), ...Object.keys(n)])].map((k) => { const [d, ot] = k.split('|'); return [DEST[d] + ' ' + d, ot, o[k] ?? '-', n[k] ?? 'removed', o[k] === n[k] ? '' : k in o ? (k in n ? 'changed' : 'removed') : 'added']; });
    input.max = M[input.per][input.p].max; input.total = Object.values(n).reduce((a, b) => a + b, 0);
  }
  if (input && (input.kind === 'part' || input.kind === 'add')) {
    const o = input.kind === 'add' ? null : beforeM[input.per][input.p], n = M[input.per][input.p];
    const f = (lbl, ov, nv, lock) => [lbl, o ? ov : '', nv, lock ? 'locked' : o && ov !== nv ? 'changed' : ''];
    input.rows = [f('Status', o && o.st, n.st, input.kind === 'add'), f('Part No', input.p, input.p, true), f('Part Name', NAME(input.p), NAME(input.p), true),
      f('Period', mon(input.per), mon(input.per) + (input.perNote ? ' (' + input.perNote + ')' : ''), input.kind === 'part'), f('Min MAD', o && o.mad, n.mad), f('Pcs/Case', o && o.pcs, n.pcs), f('Max Case/Day', o && o.max, n.max),
      f('Total Pcs/Day', o && o.pcs * o.max, n.pcs * n.max, true)];
  }
  if (input && input.kind === 'sync') input.n = nOpen;
  STEPS.push({ t, actor, label, kind, story, input, calls: calls.slice(), touched: touched.slice(), files: files && clone(files), gsent: gsent && clone(gsent), rpa: rpa && clone(rpa),
    M: clone(M), K: clone(K), E: clone(E), G: clone(G), deleted: clone(deleted), AP: clone(AP), GT: clone(GT), META: clone(META), DMETA: clone(DMETA), H: clone(HIST), delD });
}
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const mon = (per) => MON[Number(per.slice(4)) - 1] + ' ' + per.slice(0, 4);
const UPL = () => 'UPL' + String(++upn).padStart(5, '0');
