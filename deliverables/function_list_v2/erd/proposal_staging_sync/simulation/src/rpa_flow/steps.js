// ---------- scenario: Add, Edit, Upload, XD05, [Sync], RPA ----------
const STEPS = [];
function step(t, actor, label, kind, story, fn) {
  calls = []; touched = []; files = null; gsent = null; rpa = null; now = t;
  fn();
  STEPS.push({ t, actor, label, kind, story, calls: calls.slice(), touched: touched.slice(), files: files && clone(files), gsent: gsent && clone(gsent), rpa: rpa && clone(rpa),
    M: clone(M), K: clone(K), E: clone(E), G: clone(G), AP: clone(AP), GT: clone(GT) });
}
const DS = 'R. Sari (D/S)', PR = 'D. Anggraini (Procurement)';

step('28-Oct-2026 10:00', 'Start', 'Start: 202611 sent', 'start',
  'Starting point. XD05 made 202611 on 27-Oct, [Sync] sent it to AP POLE on 28-Oct and the Period Rollover sent it to GTOPAS on 01-Nov. DUMMY-004 is Candidate (never sent). Current = 202611, day D = 27-Nov.',
  () => {
    M['202611'] = {
      'DUMMY-001': { st: 'Active', pcs: 10, max: 30, d: { 'JAPAN|**': 20, 'KOREA|**': 10 } },
      'DUMMY-002': { st: 'Active', pcs: 12, max: 28, d: { 'TAIWAN|**': 28 } },
      'DUMMY-003': { st: 'Active', pcs: 8, max: 14, d: { 'USA|**': 8, 'THAILAND|**': 6 } },
      'DUMMY-004': { st: 'Candidate', pcs: 6, max: 20, d: {} },
    };
    now = '27-Oct-2026 02:00';
    ['DUMMY-001', 'DUMMY-002', 'DUMMY-003'].forEach((p) => { spKanban('ADD', '202611', p, 'XD05BATCH', 'BATCH'); Object.entries(M['202611'][p].d).forEach(([k, v]) => { const [d, ot] = k.split('|'); spExport('ADD', '202611', p, d, ot, v, 'XD05BATCH', 'BATCH'); }); });
    now = '28-Oct-2026 10:00'; seq = 1;
    [K, E].forEach((arr) => arr.forEach((r) => { r.st = 1; r.run = '20261028100000'; r.sdt = now; r.seq = 1; }));
    G.forEach((r) => { r.st = 1; r.run = '20261101001000'; r.sdt = '01-Nov-2026 00:10'; r.seq = 1; });
    K.forEach((r) => apRow('k', r)); E.forEach((r) => apRow('e', r)); G.forEach((r) => (GT[r.p + '|' + r.d] = true));
    calls = ['(state before the simulation: rows of 202611 already sent)']; touched = [];
  });

step('03-Nov-2026 09:00', PR, 'Add Part · Current', 'add',
  'Procurement adds DUMMY-005 with Period = Nov 2026 (ongoing, the default). The part is Candidate, so nothing goes to AP POLE or GTOPAS yet.',
  () => addPart('202611', 'DUMMY-005', { pcs: 5, max: 15 }, PR));
step('03-Nov-2026 09:10', PR, 'Add Part · Next', 'add',
  'Procurement adds DUMMY-006 with Period = Dec 2026 (next). The row exists for 202612 only: the part is view only until 202612 becomes Current, and XD05 on day D calculates it in its first period.',
  () => addPart('202612', 'DUMMY-006', { pcs: 4, max: 10 }, PR, { label: 'Add Part, Period Next' }));
step('05-Nov-2026 08:30', PR, 'Edit · Candidate → Active', 'edit',
  'Procurement opens Edit on DUMMY-004 (Candidate). The status list offers Candidate and Active only. Active: the part was never sent, so the Kanban row is ADD with OPERATION_TYPE 4.',
  () => savePart('202611', 'DUMMY-004', { st: 'Active' }, PR));
step('05-Nov-2026 09:00', DS, 'Edit mapping · new part', 'edit',
  'D/S maps DUMMY-004: KOREA 12, USA 8 (total 20 = Max). Two Export ADD rows. Both destinations are new for the part, so GTOPAS gets two ADD rows. The Kanban row of 08:30 is still unsent, so no header is needed.',
  () => saveMapping('202611', 'DUMMY-004', { 'KOREA|**': 12, 'USA|**': 8 }, DS));
step('05-Nov-2026 09:30', PR, 'Edit · Pcs/Case only', 'edit',
  'Procurement changes DUMMY-001 Pcs/Case 10 → 12; Max stays 30. Kanban EDIT with OPERATION_TYPE 3 (Max same).',
  () => savePart('202611', 'DUMMY-001', { pcs: 12 }, PR));
step('05-Nov-2026 10:00', DS, '[Sync] · scenario 1', 'sync',
  'The run has GTOPAS rows (DUMMY-004 KOREA and USA), so the parent flow runs scenario 1: XD06 adds them, GTOPAS succeeds, then XD07 uploads KANBAN (DUMMY-001 op 3, DUMMY-004 op 4) and EXPORT_POST (DUMMY-004).',
  () => spSync('20261105100000', '202611', '202612', DS));

step('10-Nov-2026 08:00', PR, 'Upload XD03 · lower mapping', 'upload',
  'To lower DUMMY-002 Max from 28 to 20 the mapping must come down first (NSP blocks a Max below the mapped total). Procurement uploads the Export file: TAIWAN 28 → 20. Export EDIT; the Kanban did not change, so the header K is written with OPERATION_TYPE 5.',
  () => saveMapping('202611', 'DUMMY-002', { 'TAIWAN|**': 20 }, PR, 'UPLOAD'));
step('10-Nov-2026 08:30', PR, 'Upload XD02 · Max down, Inactive', 'upload',
  'Procurement uploads the Kanban file: DUMMY-002 Max 28 → 20 and DUMMY-003 Active → Inactive. DUMMY-002: the unsent header 5 is updated into a Kanban EDIT with OPERATION_TYPE 1. DUMMY-003: the mapping of 202611 is removed, Export DELETE (0) per destination, GTOPAS DELETE, header 5.',
  () => { savePart('202611', 'DUMMY-002', { max: 20 }, PR, 'UPLOAD'); savePart('202611', 'DUMMY-003', { st: 'Inactive' }, PR, 'UPLOAD'); });
step('10-Nov-2026 11:00', DS, '[Sync] · GTOPAS fails', 'fail',
  'Scenario 1 (GTOPAS DELETE rows of DUMMY-003). XD06 deletes THAILAND but fails on USA (GTOPAS error message). GTOPAS FAILED, so AP POLE stops: XD07 does not start and nothing reaches AP POLE. The e-mail says FAILED.',
  () => spSync('20261110110000', '202611', '202612', DS, { failG: ['DUMMY-003|USA'] }));
step('10-Nov-2026 14:00', DS, 'Re-send last Sync', 'sync',
  'D/S clicks [Re-send last Sync]: the same run ID. XD06 again: THAILAND is already gone (counted OK), USA is deleted now. GTOPAS succeeded, so XD07 runs: EXPORT_PRE (DUMMY-002 op 1: TAIWAN 20 before the Max goes down), KANBAN (DUMMY-002 Max 20), EXPORT_POST (DUMMY-003 USA 0, THAILAND 0; header 5 not uploaded).',
  () => resend('20261110110000'));
step('12-Nov-2026 09:00', DS, 'Edit mapping · quantities only', 'edit',
  'D/S moves capacity of DUMMY-001: JAPAN 20 → 14, KOREA 10 → 16 (Max 30). The destinations stay, so no GTOPAS row; Kanban header 5.',
  () => saveMapping('202611', 'DUMMY-001', { 'JAPAN|**': 14, 'KOREA|**': 16 }, DS));
step('12-Nov-2026 10:00', DS, '[Sync] · scenario 2', 'sync',
  'No GTOPAS row in the run: scenario 2, XD07 at once. EXPORT_POST only, JAPAN 14 (down) before KOREA 16 (up). The other order would give 20 + 16 = 36 > 30 in AP POLE.',
  () => spSync('20261112100000', '202611', '202612', DS));

step('27-Nov-2026 02:00', 'XD05 batch', 'XD05 calculation · day D', 'calc',
  'XD05 makes 202612 for every part with a row in 202611, plus DUMMY-006 (registered for 202612 on 03-Nov, its row is kept). DUMMY-005 becomes Active (MAD above Min MAD): Kanban ADD op 4, TAIWAN 15, GTOPAS ADD. DUMMY-001 Max 30 → 26: op 1. DUMMY-003 stays Inactive: Kanban ADD op 3, no Export row (its 0 is already in AP POLE). DUMMY-006 stays Candidate. GTOPAS rows of 202612 wait for the Period Rollover.',
  () => xd05('202611', '202612', {
    'DUMMY-001': { st: 'Active', pcs: 12, max: 26, d: { 'JAPAN|**': 12, 'KOREA|**': 14 } },
    'DUMMY-002': { st: 'Active', pcs: 12, max: 20, d: { 'TAIWAN|**': 20 } },
    'DUMMY-003': { st: 'Inactive', pcs: 8, max: 14, d: {} },
    'DUMMY-004': { st: 'Active', pcs: 6, max: 20, d: { 'KOREA|**': 12, 'USA|**': 8 } },
    'DUMMY-005': { st: 'Active', pcs: 5, max: 15, d: { 'TAIWAN|**': 15 } },
    'DUMMY-006': { st: 'Candidate', pcs: 4, max: 10, d: {} },
  }));
step('28-Nov-2026 09:00', PR, 'Add Part · Current after day D', 'add',
  'Procurement adds DUMMY-007 with Period = Nov 2026 (ongoing). XD05 already made 202612, so NSP writes the 202612 row too; without it the part would miss the next calculation.',
  () => addPart('202611', 'DUMMY-007', { pcs: 6, max: 12 }, PR, { next: '202612' }));
step('28-Nov-2026 10:00', DS, '[Sync] · Next period', 'sync',
  'The run carries the 202612 rows for AP POLE (Effective Month 12/2026). The GTOPAS rows of 202612 stay 0, so the run has no GTOPAS row: scenario 2. DUMMY-001 op 1 → EXPORT_PRE before KANBAN.',
  () => spSync('20261128100000', '202611', '202612', DS));
step('01-Dec-2026 00:10', 'XD05 batch', 'Period Rollover', 'sync',
  '202612 becomes Current. The parent flow runs XD06 only: DUMMY-005 TAIWAN is added in GTOPAS. DUMMY-006 and DUMMY-007 can now be edited (Current).',
  () => rollover('20261201001000', '202612'));

const LEARN = [
  'Add Part writes the master only: a Candidate part has no staging row and is never sent (03-Nov, 28-Nov). Add after day D writes the Next row too (28-Nov).',
  'Candidate → Active, by Procurement (05-Nov) or by XD05 (27-Nov), is a Kanban ADD with OPERATION_TYPE 4; its destinations bring GTOPAS ADD rows.',
  'The scenario follows the GTOPAS rows of the run: 05-Nov and 10-Nov scenario 1 (GTOPAS first), 12-Nov and 28-Nov scenario 2 (AP POLE only), 01-Dec rollover (GTOPAS only).',
  'When GTOPAS fails (10-Nov 11:00), AP POLE gets nothing. The re-send sends the same run; GTOPAS rows done before count as OK.',
  'Upload and screen write the same staging rows (SOURCE UPLOAD / SCREEN). A header 5 written by a mapping change is updated into a Kanban EDIT when the Kanban changes later (10-Nov 08:30): one unsent row per key.',
  'Every upload to AP POLE passes the check: EXPORT_PRE handles a Max going down (10-Nov, 28-Nov), ROW_ORDER handles a move inside a file (12-Nov).',
];
