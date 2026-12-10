// ---------- scenarios: each starts from the same sent state, changes the master, then one [Sync] ----------
const RUN = '20261210110000', PER = '202612', NEXT = '202701', DS = 'RSARI', PR = 'DANGGRAINI';
const BASE = {
  'DUMMY-001': { st: 'Active', pcs: 12, max: 20, d: { 'JAPAN|**': 12, 'KOREA|**': 8 } },
  'DUMMY-002': { st: 'Active', pcs: 10, max: 16, d: { 'TAIWAN|**': 10, 'USA|**': 6 } },
  'DUMMY-003': { st: 'Active', pcs: 8, max: 10, d: { 'THAILAND|**': 10 } },
  'DUMMY-004': { st: 'Candidate', pcs: 6, max: 20, d: {} },
};
function base() {
  M = { [PER]: clone(BASE), [NEXT]: {} }; K = []; E = []; G = []; AP = { kan: {}, exp: {} }; GT = {}; ids = { k: 0, e: 0, g: 0 }; seq = 1;
  now = '30-Nov-2026 02:00';
  ['DUMMY-001', 'DUMMY-002', 'DUMMY-003'].forEach((p) => {
    spKanban('ADD', PER, p, 'XD05BATCH', 'BATCH');
    Object.entries(M[PER][p].d).forEach(([k, v]) => { const [d, ot] = k.split('|'); spExport('ADD', PER, p, d, ot, v, 'XD05BATCH', 'BATCH'); });
  });
  [K, E, G].forEach((arr) => arr.forEach((r) => { r.st = 1; r.run = '20261201090000'; r.seq = 1; }));
  K.forEach((r) => apRow('k', r)); E.forEach((r) => apRow('e', r)); G.forEach((r) => (GT[r.p + '|' + r.d] = true));
  calls = []; touched = []; deleted = []; files = null; gsent = null; rpa = null;
}
// upload orders used to show why the order matters
const ORDER = {
  kanFirst: { label: 'KANBAN before the Export rows', rows: (f) => [...f.kan.map((x) => ['k', x]), ...f.pre.map((x) => ['e', x]), ...f.post.map((x) => ['e', x])] },
  expFirst: { label: 'Export rows before KANBAN', rows: (f) => [...f.pre.map((x) => ['e', x]), ...f.post.map((x) => ['e', x]), ...f.kan.map((x) => ['k', x])] },
  upFirst: { label: 'ADD rows before DELETE / EDIT rows (ROW_ORDER reversed)', rows: (f) => {
    const flip = (l) => [...l].sort((a, b) => b.ro - a.ro);
    return [...flip(f.pre).map((x) => ['e', x]), ...f.kan.map((x) => ['k', x]), ...flip(f.post).map((x) => ['e', x])];
  } },
};
const SCEN = [
  { id: 'max-down', ot: [1], title: 'Max goes down', short: 'Max down',
    story: 'Procurement lowers DUMMY-001 Max Case/Day 20 → 16. The destinations have to fit first, so D/S changes the mapping before: JAPAN 12 → 6, KOREA 8 → 10 (total 16, still ≤ 20 when saved).',
    acts: [['10-Dec 09:00', DS, 'Export Crossdock Master: DUMMY-001 JAPAN 12 → 6, KOREA 8 → 10', () => saveMapping(PER, 'DUMMY-001', { 'JAPAN|**': 6, 'KOREA|**': 10 }, DS)],
           ['10-Dec 09:30', PR, 'Kanban Crossdock Master: DUMMY-001 Max 20 → 16', () => savePart(PER, 'DUMMY-001', { max: 16 }, PR)]],
    why: 'OPERATION_TYPE 1: AP POLE still has Max 20 until the KANBAN file, so the Export rows go first (EXPORT_PRE). Final ERD: JAPAN (down) and KOREA (up) are both EDIT and go by DEST_CODE, so KOREA 10 is uploaded first: 12 + 10 = 22 > 20, AP POLE rejects file 1 and the run stops. The value sent before is not kept, so the view cannot put the down row first.',
    wrong: ['kanFirst'] },
  { id: 'max-up', ot: [2], title: 'Max goes up', short: 'Max up',
    story: 'Procurement raises DUMMY-002 Max 16 → 24, then D/S uses the room: TAIWAN 10 → 14, USA 6 → 10 (total 24).',
    acts: [['10-Dec 09:00', PR, 'Kanban Crossdock Master: DUMMY-002 Max 16 → 24', () => savePart(PER, 'DUMMY-002', { max: 24 }, PR)],
           ['10-Dec 09:20', DS, 'Export Crossdock Master: DUMMY-002 TAIWAN 10 → 14, USA 6 → 10', () => saveMapping(PER, 'DUMMY-002', { 'TAIWAN|**': 14, 'USA|**': 10 }, DS)]],
    why: 'OPERATION_TYPE 2: the new Max goes first (KANBAN), then the destinations (EXPORT_POST). Sent the other way, TAIWAN 14 + USA 6 = 20 is above the old Max 16.',
    wrong: ['expFirst'] },
  { id: 'pcs-only', ot: [3], title: 'Only Pcs/Case changes', short: 'Max same',
    story: 'Procurement changes DUMMY-003 Pcs/Case 8 → 10. Max stays 10, the mapping does not change.',
    acts: [['10-Dec 09:00', PR, 'Kanban Crossdock Master: DUMMY-003 Pcs/Case 8 → 10', () => savePart(PER, 'DUMMY-003', { pcs: 10 }, PR)]],
    why: 'OPERATION_TYPE 3: Max is the same, so the order does not matter for the check. The part has no Export row in the run: only file 2 KANBAN is made.',
    wrong: [] },
  { id: 'new-part', ot: [4], title: 'New part, never sent', short: 'New part',
    story: 'Procurement makes DUMMY-004 Active (was Candidate, never sent), then D/S maps it: KOREA 12, USA 8.',
    acts: [['10-Dec 09:00', PR, 'Kanban Crossdock Master: DUMMY-004 Candidate → Active', () => savePart(PER, 'DUMMY-004', { st: 'Active' }, PR)],
           ['10-Dec 09:15', DS, 'Export Crossdock Master: DUMMY-004 KOREA 12, USA 8', () => saveMapping(PER, 'DUMMY-004', { 'KOREA|**': 12, 'USA|**': 8 }, DS)]],
    why: 'OPERATION_TYPE 4: AP POLE does not know the part yet, so KANBAN goes first, then EXPORT_POST. The run has GTOPAS rows (two new destinations): scenario 1, XD06 runs before XD07.',
    wrong: ['expFirst'] },
  { id: 'dest-only', ot: [5], title: 'Only the destinations change', short: 'Destinations only',
    story: 'D/S changes DUMMY-002 only: USA 6 → 4 and adds THAILAND 2 (total 16 = Max). Pcs/Case and Max do not change.',
    acts: [['10-Dec 09:00', DS, 'Export Crossdock Master: DUMMY-002 USA 6 → 4, THAILAND new 2', () => saveMapping(PER, 'DUMMY-002', { 'TAIWAN|**': 10, 'USA|**': 4, 'THAILAND|**': 2 }, DS)]],
    why: 'OPERATION_TYPE 5: SP_STG_WRITE writes a header row with the current Kanban values: ACTION EDIT (the Kanban of the period was sent before; ACTION is only ADD / EDIT / DELETE), OPERATION_TYPE 5. The header is not uploaded: only EXPORT_POST, USA (EDIT, ROW_ORDER 2) before THAILAND (ADD, 3). THAILAND is a new destination: GTOPAS ADD, scenario 1.',
    wrong: ['upFirst'] },
  { id: 'order-type', ot: [5], title: 'Order Type changes', short: 'Order Type',
    story: 'D/S changes DUMMY-001 JAPAN from order type ** to C, same 12.',
    acts: [['10-Dec 09:00', DS, 'Export Crossdock Master: DUMMY-001 JAPAN order type ** → C', () => saveMapping(PER, 'DUMMY-001', { 'JAPAN|C': 12, 'KOREA|**': 8 }, DS)]],
    why: 'Order type is part of the AP POLE key: DELETE (0) of JAPAN ** first, then ADD of JAPAN C, in the same file. GTOPAS keys on part + destination only: JAPAN stays, no GTOPAS row, scenario 2.',
    wrong: ['upFirst'] },
  { id: 'inactive', ot: [5], title: 'Active → Inactive', short: 'Inactive',
    story: 'Procurement sets DUMMY-003 Inactive. NSP removes its mapping (THAILAND).',
    acts: [['10-Dec 09:00', PR, 'Kanban Crossdock Master: DUMMY-003 Active → Inactive', () => savePart(PER, 'DUMMY-003', { st: 'Inactive' }, PR)]],
    why: 'The Kanban stays in AP POLE (header 5, not uploaded); every destination is sent as 0 in EXPORT_POST. GTOPAS DELETE of THAILAND: scenario 1.',
    wrong: [] },
  { id: 'twice', ot: [5], title: 'Same key edited twice before [Sync]', short: 'Edited twice',
    story: 'D/S changes DUMMY-002 USA 6 → 4, then 4 → 5 before [Sync]. D/S also changes TAIWAN 10 → 8 and then back to 10.',
    acts: [['10-Dec 09:00', DS, 'DUMMY-002 USA 6 → 4, TAIWAN 10 → 8', () => saveMapping(PER, 'DUMMY-002', { 'TAIWAN|**': 8, 'USA|**': 4 }, DS)],
           ['10-Dec 09:40', DS, 'DUMMY-002 USA 4 → 5, TAIWAN 8 → 10 (back to the value sent)', () => saveMapping(PER, 'DUMMY-002', { 'TAIWAN|**': 10, 'USA|**': 5 }, DS)]],
    why: 'One unsent row per key: the USA row is updated to 5, not added. TAIWAN is back to the value sent (10), so its unsent row is deleted. The run sends one row: USA 5.',
    wrong: [] },
  { id: 'mixed', ot: [1, 2, 3, 4], title: 'One [Sync] with several parts', short: 'Mixed run',
    story: 'The changes of the first four scenarios saved on the same day and sent by one [Sync]: DUMMY-001 Max down, DUMMY-002 Max up, DUMMY-003 Pcs/Case only, DUMMY-004 new part.',
    acts: [['10-Dec 09:00', DS, 'DUMMY-001 JAPAN 12 → 6, KOREA 8 → 10', () => saveMapping(PER, 'DUMMY-001', { 'JAPAN|**': 6, 'KOREA|**': 10 }, DS)],
           ['10-Dec 09:30', PR, 'DUMMY-001 Max 20 → 16', () => savePart(PER, 'DUMMY-001', { max: 16 }, PR)],
           ['10-Dec 09:40', PR, 'DUMMY-002 Max 16 → 24', () => savePart(PER, 'DUMMY-002', { max: 24 }, PR)],
           ['10-Dec 09:50', DS, 'DUMMY-002 TAIWAN 10 → 14, USA 6 → 10', () => saveMapping(PER, 'DUMMY-002', { 'TAIWAN|**': 14, 'USA|**': 10 }, DS)],
           ['10-Dec 10:00', PR, 'DUMMY-003 Pcs/Case 8 → 10', () => savePart(PER, 'DUMMY-003', { pcs: 10 }, PR)],
           ['10-Dec 10:10', PR, 'DUMMY-004 Candidate → Active', () => savePart(PER, 'DUMMY-004', { st: 'Active' }, PR)],
           ['10-Dec 10:20', DS, 'DUMMY-004 KOREA 12, USA 8', () => saveMapping(PER, 'DUMMY-004', { 'KOREA|**': 12, 'USA|**': 8 }, DS)]],
    why: 'The file of an Export row follows the OPERATION_TYPE of its own part: DUMMY-001 (1) in EXPORT_PRE, DUMMY-002 (2) and DUMMY-004 (4) in EXPORT_POST. KANBAN holds all four parts. Each file is sorted by part, then ROW_ORDER (ACTION). As in the first scenario, DUMMY-001 KOREA (up) goes before JAPAN (down) and AP POLE rejects file 1.',
    wrong: ['kanFirst', 'expFirst'] },
];
function runScen(s) {
  base();
  const before = clone(M[PER]);
  s.acts.forEach(([t, by, , fn]) => { now = t; fn(); });
  const log = calls.slice(); calls = [];
  const apBefore = clone(AP);
  now = '10-Dec 11:00';
  spSync(RUN, PER, NEXT, DS);
  const f = files || { pre: [], kan: [], post: [] };
  const ok = [...f.pre.map((x) => ['e', x, 1]), ...f.kan.map((x) => ['k', x, 2]), ...f.post.map((x) => ['e', x, 3])];
  const apAfter = AP;
  const wrong = s.wrong.map((w) => {
    AP = clone(apBefore);
    const rows = []; let stop = false;
    ORDER[w].rows(f).forEach(([kind, x]) => { if (stop) { rows.push({ kind, x, skip: true }); return; } const chk = apRow(kind, x.r); rows.push({ kind, x, chk }); if (!chk.ok) stop = true; });
    return { label: ORDER[w].label, rows };
  });
  AP = apAfter;
  return { s, before, after: clone(M[PER]), apBefore, log, sync: calls.slice(), f, ok, wrong, rpa: clone(rpa), gsent: clone(gsent || []),
    K: K.filter((r) => r.run === RUN), E: E.filter((r) => r.run === RUN), G: G.filter((r) => r.run === RUN), deleted: clone(deleted) };
}
const RES = SCEN.map(runScen);
