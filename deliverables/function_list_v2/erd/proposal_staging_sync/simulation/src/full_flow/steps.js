step('28-Oct-2026 10:00', XB, 'Start: 202611 sent', 'start',
  'Starting point. XD05 made 202611 on 27-Oct, [Sync] sent it to AP POLE on 28-Oct (run 20261028100000) and the Period Rollover sent it to GTOPAS on 01-Nov. DUMMY-004 is Candidate (never sent). Current = 202611, day D = 27-Nov.',
  () => {
    M['202611'] = {
      'DUMMY-001': { st: 'Active', pcs: 10, max: 30, mad: 300, d: { 'JAPAN|**': 20, 'KOREA|**': 10 } },
      'DUMMY-002': { st: 'Active', pcs: 12, max: 28, mad: 250, d: { 'TAIWAN|**': 28 } },
      'DUMMY-003': { st: 'Active', pcs: 8, max: 14, mad: 120, d: { 'USA|**': 8, 'THAILAND|**': 6 } },
      'DUMMY-004': { st: 'Candidate', pcs: 6, max: 20, mad: 100, d: {} },
    };
    now = '27-Oct-2026 02:00';
    ['DUMMY-001', 'DUMMY-002', 'DUMMY-003'].forEach((p) => { spKanban('ADD', '202611', p, 'XD05BATCH', 'BATCH'); Object.entries(M['202611'][p].d).forEach(([k, v]) => { const [d, ot] = k.split('|'); spExport('ADD', '202611', p, d, ot, v, 'XD05BATCH', 'BATCH'); }); });
    now = '28-Oct-2026 10:00'; seq = 1;
    [K, E].forEach((arr) => arr.forEach((r) => { r.st = 1; r.run = '20261028100000'; r.sdt = now; r.seq = 1; }));
    G.forEach((r) => { r.st = 1; r.run = '20261101001000'; r.sdt = '01-Nov-2026 00:10'; r.seq = 1; });
    K.forEach((r) => apRow('k', r)); E.forEach((r) => apRow('e', r)); G.forEach((r) => (GT[r.p + '|' + r.d] = true));
    [K, E].forEach((arr) => arr.forEach((r) => { r.chb = 'RSARI'; r.chd = '28-Oct-2026 10:00'; r.sdt = '28-Oct-2026 10:00'; r.dt = '27-Oct-2026 02:00'; }));
    G.forEach((r) => { r.chb = XB; r.chd = '01-Nov-2026 00:10'; r.sdt = '01-Nov-2026 00:10'; r.dt = '27-Oct-2026 02:00'; });
    now = '27-Oct-2026 02:00';
    calls = ['(state before the simulation: rows of 202611 made by XD05 on 27-Oct and already sent)']; touched = [];
  });

// ----- November: Current 202611 -----
step('03-Nov-2026 09:00', PR, 'Add Part · Next', 'add',
  'Procurement adds DUMMY-006 with Period = Dec 2026 (next). The row exists for 202612 only and is view only until 202612 becomes Current. The part is Candidate: no staging row.',
  () => { addPart('202612', 'DUMMY-006', { pcs: 4, max: 10 }, PR, { label: 'Add Part, Period Next' }); M['202612']['DUMMY-006'].mad = 100; },
  { input: { kind: 'add', title: 'Add Part Candidate Crossdock', p: 'DUMMY-006', per: '202612', perNote: 'next' } });
step('05-Nov-2026 09:00', DS, 'Edit mapping (down + up)',  'edit',
  'D/S moves capacity of DUMMY-001 inside 202611: JAPAN 20 → 14, KOREA 10 → 16. Max stays 30, so the Kanban does not change: header with OPERATION_TYPE 5. The destinations stay, so no GTOPAS row.',
  () => saveMapping('202611', 'DUMMY-001', { 'JAPAN|**': 14, 'KOREA|**': 16 }, DS),
  { input: { kind: 'mapping', title: 'Edit mapping', p: 'DUMMY-001', per: '202611' } });
step('05-Nov-2026 10:00', DS, '[Sync] · scenario 2', 'sync',
  'No GTOPAS row in the run: scenario 2, XD07 at once. EXPORT_POST only, JAPAN 14 (down, ROW_ORDER 1) before KOREA 16 (up, 2). The other order would give 20 + 16 = 36 > 30 in AP POLE.',
  () => spSync('20261105100000', '202611', '202612', DS), { input: { kind: 'sync' } });
step('10-Nov-2026 08:30', PR, 'Edit · Candidate → Active', 'edit',
  'Procurement opens Edit on DUMMY-004 (Candidate); the status list offers Candidate and Active only. Active: the part was never sent, so the Kanban row is ADD with OPERATION_TYPE 4.',
  () => savePart('202611', 'DUMMY-004', { st: 'Active' }, PR),
  { input: { kind: 'part', title: 'Edit part data', p: 'DUMMY-004', per: '202611' } });
step('10-Nov-2026 09:00', DS, 'Map the new part', 'edit',
  'D/S maps DUMMY-004: KOREA 12, USA 8 (total 20 = Max). Two Export ADD rows; both destinations are new for the part, so GTOPAS gets two ADD rows.',
  () => saveMapping('202611', 'DUMMY-004', { 'KOREA|**': 12, 'USA|**': 8 }, DS),
  { input: { kind: 'mapping', title: 'Edit mapping', p: 'DUMMY-004', per: '202611' } });
step('10-Nov-2026 09:30', DS, 'Upload XD03 · lower the mapping', 'upload',
  'To lower DUMMY-002 Max from 28 to 20, D/S first lowers the mapping (NSP blocks a Max below the mapped total). D/S exports the Export Crossdock Master, changes TAIWAN 28 → 12, adds a THAILAND row (flag A) with 8 and uploads the sheet Upload. XD03 checks every row, then saves only the part that changed: Export EDIT and ADD, header 5, GTOPAS ADD for THAILAND. The other parts are the same as the mapping and are skipped.',
  () => { calls.push('XD03 file check: .xlsx, sheet Upload, 6 columns, 8 rows → OK; row check → OK (all-or-nothing)'); calls.push('DUMMY-001, DUMMY-003, DUMMY-004: same as the mapping of 202611 → skipped (LOG6)'); saveMapping('202611', 'DUMMY-002', { 'TAIWAN|**': 12, 'THAILAND|**': 8 }, DS, 'UPLOAD'); calls.push('Upload log COMPLETED, result report made'); },
  { src: 'UPLOAD', upl: 'UPL00001', input: { kind: 'upload', title: 'Upload Excel · Export Crossdock Master (XD03)', file: 'Export_Crossdock_Master_202611.xlsx', id: 'UPL00001',
    cols: ['Part Number', 'Destination Code', 'Dest Case/Day', 'Total Case/Day (used)', 'Max Case/Day (quota)', 'Upload (A/E)'],
    rows: [['DUMMY-001', '9722D10', 14, 30, 30, 'E'], ['DUMMY-001', '9715310', 16, 30, 30, 'E'], ['DUMMY-002', '9811110', 12, 28, 28, 'E', [2]], ['DUMMY-002', '9655510', 8, 28, 28, 'A', [1, 2, 5]],
           ['DUMMY-003', '9600110', 8, 14, 14, 'E'], ['DUMMY-003', '9655510', 6, 14, 14, 'E'], ['DUMMY-004', '9715310', 12, 20, 20, 'E'], ['DUMMY-004', '9600110', 8, 20, 20, 'E']],
    note: 'Total Case/Day (used) and Max Case/Day (quota) are the values at the export, for reference only (not read). Highlighted cells: changed by D/S.' } });
step('10-Nov-2026 10:00', PR, 'Max down', 'edit',
  'Procurement lowers DUMMY-002 Max 28 → 20. The unsent header 5 of 09:30 is updated into a Kanban EDIT with OPERATION_TYPE 1 (last sent Max 28): one unsent row per part + period.',
  () => savePart('202611', 'DUMMY-002', { max: 20 }, PR),
  { input: { kind: 'part', title: 'Edit part data', p: 'DUMMY-002', per: '202611' } });
step('10-Nov-2026 11:00', DS, '[Sync] · scenario 1', 'sync',
  'GTOPAS rows in the run (DUMMY-004 KOREA, USA; DUMMY-002 THAILAND): scenario 1. XD06 adds them, GTOPAS succeeds, then XD07: EXPORT_PRE (DUMMY-002, op 1, before its Max goes down), KANBAN (DUMMY-002, DUMMY-004), EXPORT_POST (DUMMY-004).',
  () => spSync('20261110110000', '202611', '202612', DS), { input: { kind: 'sync' } });

// ----- Day D and December -----
step('27-Nov-2026 02:00', XB, 'XD05 day D: 202612', 'calc',
  'XD05 makes 202612 for every part with a row in 202611, plus DUMMY-006 (registered for 202612 on 03-Nov: its row is kept, it stays Candidate). DUMMY-001 Max 30 → 26 (op 1). DUMMY-002 THAILAND not mapped any more → DELETE (0). DUMMY-003 becomes Inactive → DELETE (0) for USA and THAILAND; the Kanban row stays. DUMMY-004 Max 20 → 24 (op 2). GTOPAS rows only for destinations that disappear; they wait for the Period Rollover.',
  () => xd05('202611', '202612', {
    'DUMMY-001': { st: 'Active', pcs: 10, max: 26, d: { 'JAPAN|**': 12, 'KOREA|**': 14 } },
    'DUMMY-002': { st: 'Active', pcs: 12, max: 20, d: { 'TAIWAN|**': 20 } },
    'DUMMY-003': { st: 'Inactive', pcs: 8, max: 14, d: {} },
    'DUMMY-004': { st: 'Active', pcs: 6, max: 24, d: { 'KOREA|**': 14, 'USA|**': 10 } },
    'DUMMY-006': { st: 'Candidate', pcs: 4, max: 10, d: {} },
  }), { input: { kind: 'batch', title: 'XD05 DAD Volume Calculation · new period 202612 (MAD 202605 – 202610)',
    cols: ['Part', 'Avg MAD', 'Min MAD', 'Status 202611', 'Status 202612', 'Max Case/Day', 'Destinations (Case/Day)'],
    rows: [['DUMMY-001', 412.5, 300, 'Active', 'Active', 26, 'JAPAN 12, KOREA 14'], ['DUMMY-002', 260, 250, 'Active', 'Active', 20, 'TAIWAN 20'], ['DUMMY-003', 95, 120, 'Active', 'Inactive', 14, '-'],
           ['DUMMY-004', 180, 100, 'Active', 'Active', 24, 'KOREA 14, USA 10'], ['DUMMY-006', 0, 100, '(registered for 202612)', 'Candidate', 10, '-']] } });
step('27-Nov-2026 09:00', PR, 'Add Part · Current after day D', 'add',
  'Procurement adds DUMMY-007 with Period = Nov 2026 (ongoing). XD05 already made 202612, so NSP writes the 202612 row too; without it the part would miss the next calculation. Candidate: no staging row.',
  () => { addPart('202611', 'DUMMY-007', { pcs: 6, max: 12 }, PR, { next: '202612' }); M['202611']['DUMMY-007'].mad = 150; M['202612']['DUMMY-007'].mad = 150; },
  { input: { kind: 'add', title: 'Add Part Candidate Crossdock', p: 'DUMMY-007', per: '202611', perNote: 'ongoing' } });
step('27-Nov-2026 10:00', DS, '[Sync] · Next period', 'sync',
  'The run carries 202612 (Next) for AP POLE. The GTOPAS rows of 202612 stay 0, so the run has no GTOPAS row: scenario 2. DUMMY-001 is 1 → EXPORT_PRE before KANBAN. In EXPORT_POST, DUMMY-002 THAILAND 0 (down) goes before TAIWAN 20 (up): AP POLE still counts THAILAND 8 from 202611 for 202612.',
  () => spSync('20261127100000', '202611', '202612', DS), { input: { kind: 'sync' } });
step('01-Dec-2026 00:10', XB, 'Period Rollover', 'sync',
  '202612 becomes Current. The parent flow runs XD06 only: it deletes DUMMY-002 THAILAND, DUMMY-003 USA and THAILAND in GTOPAS. DUMMY-006 and DUMMY-007 can now be edited.',
  () => rollover('20261201001000', '202612'));
step('03-Dec-2026 09:00', DS, 'Edit mapping', 'edit',
  'D/S changes DUMMY-001: KOREA 14 → 10, JAPAN 12 → 15 (total 25 ≤ 26). Header 5.',
  () => saveMapping('202612', 'DUMMY-001', { 'JAPAN|**': 15, 'KOREA|**': 10 }, DS),
  { input: { kind: 'mapping', title: 'Edit mapping', p: 'DUMMY-001', per: '202612' } });
step('03-Dec-2026 09:30', DS, 'Back to the sent value', 'edit',
  'D/S puts JAPAN back to 12 and adds USA 4 (total 26). JAPAN 12 is the value already sent: the unsent row (15) is deleted, nothing goes for JAPAN. USA is new for DUMMY-001 → GTOPAS ADD.',
  () => saveMapping('202612', 'DUMMY-001', { 'JAPAN|**': 12, 'KOREA|**': 10, 'USA|**': 4 }, DS),
  { input: { kind: 'mapping', title: 'Edit mapping', p: 'DUMMY-001', per: '202612' } });
step('03-Dec-2026 10:00', DS, 'Change Order Type', 'edit',
  'D/S changes DUMMY-004 KOREA from order type ** to C (14). For AP POLE: DELETE (0) of ** and ADD of C. GTOPAS keys on part + destination: KOREA stays, so no GTOPAS row.',
  () => saveMapping('202612', 'DUMMY-004', { 'KOREA|C': 14, 'USA|**': 10 }, DS),
  { input: { kind: 'mapping', title: 'Edit mapping', p: 'DUMMY-004', per: '202612' } });
step('03-Dec-2026 11:00', PR, 'Inactive → Active, Max up', 'edit',
  'Procurement sets DUMMY-003 Active again and raises Max 14 → 18. Kanban EDIT, OPERATION_TYPE 2 against the Max sent for 202612 (14).',
  () => savePart('202612', 'DUMMY-003', { st: 'Active', max: 18 }, PR),
  { input: { kind: 'part', title: 'Edit part data', p: 'DUMMY-003', per: '202612' } });
step('03-Dec-2026 11:30', DS, 'Map again', 'edit',
  'D/S maps DUMMY-003: THAILAND 10. THAILAND was deleted in GTOPAS on 01-Dec → GTOPAS ADD.',
  () => saveMapping('202612', 'DUMMY-003', { 'THAILAND|**': 10 }, DS),
  { input: { kind: 'mapping', title: 'Edit mapping', p: 'DUMMY-003', per: '202612' } });
step('04-Dec-2026 10:00', DS, '[Sync] · GTOPAS fails', 'fail',
  'Scenario 1 (GTOPAS ADD DUMMY-001 USA and DUMMY-003 THAILAND). XD06 adds DUMMY-001 USA but fails on DUMMY-003 THAILAND (GTOPAS error message). GTOPAS FAILED, so AP POLE stops: XD07 does not start. The e-mail says FAILED.',
  () => spSync('20261204100000', '202612', '202701', DS, { failG: ['DUMMY-003|THAILAND'] }), { input: { kind: 'sync' } });
step('04-Dec-2026 14:00', DS, 'Re-send last Sync', 'sync',
  'D/S clicks [Re-send last Sync]: the same run ID. XD06 again: DUMMY-001 USA is already there (OK), DUMMY-003 THAILAND is added now. Then XD07: KANBAN (DUMMY-003 Max 18, op 2), EXPORT_POST per part down before up: DUMMY-001 KOREA 10 then USA 4; DUMMY-003 THAILAND 10; DUMMY-004 KOREA ** 0 then KOREA C 14.',
  () => resend('20261204100000'), { input: { kind: 'resend', run: '20261204100000' } });
step('10-Dec-2026 09:00', PR, 'Upload XD02', 'upload',
  'Procurement exports the Kanban Crossdock Master, changes DUMMY-002 Pcs/Case 12 → 15 (Max 20 unchanged), adds DUMMY-005 (flag A, Period 202612) and uploads the sheet Upload. XD02 checks every row, then saves: DUMMY-002 Kanban EDIT with OPERATION_TYPE 3; DUMMY-005 inserted as Candidate (no staging row). The other rows are the same as the master and are skipped.',
  () => { calls.push('XD02 file check: .xlsx, sheet Upload, 7 columns, 7 rows → OK; row check → OK (all-or-nothing)'); calls.push('DUMMY-001, 003, 004, 006, 007: no change → skipped (LOG6)');
    addPart('202612', 'DUMMY-005', { pcs: 5, max: 15 }, PR, { label: 'Upload XD02, flag A' }); M['202612']['DUMMY-005'].mad = 80; savePart('202612', 'DUMMY-002', { pcs: 15 }, PR, 'UPLOAD'); calls.push('Upload log COMPLETED, result report made'); },
  { src: 'UPLOAD', upl: 'UPL00002', input: { kind: 'upload', title: 'Upload Excel · Kanban Crossdock Master (XD02)', file: 'Kanban_Crossdock_Master_202612.xlsx', id: 'UPL00002',
    cols: ['Part Number', 'Min MAD', 'Pcs/Case', 'Max Case/Day', 'Status', 'Upload (A/E)', 'Period'],
    rows: [['DUMMY-001', 300, 10, 26, 'Active', 'E', '202612'], ['DUMMY-002', 250, 15, 20, 'Active', 'E', '202612', [2]], ['DUMMY-003', 120, 8, 18, 'Active', 'E', '202612'],
           ['DUMMY-004', 100, 6, 24, 'Active', 'E', '202612'], ['DUMMY-006', 100, 4, 10, 'Candidate', 'E', '202612'], ['DUMMY-007', 150, 6, 12, 'Candidate', 'E', '202612'],
           ['DUMMY-005', 80, 5, 15, '', 'A', '202612', [0, 1, 2, 3, 5, 6]]],
    note: 'Flag A: Status blank (always Candidate), Period = ongoing or next. Flag E: Period = ongoing. Highlighted cells: changed by Procurement.' } });

// ----- Day D and January -----
step('27-Dec-2026 02:00', XB, 'XD05 day D: 202701', 'calc',
  'XD05 makes 202701. DUMMY-004 becomes Inactive → DELETE (0) for KOREA C and USA. DUMMY-006 becomes Active (first calculation since its period): Kanban ADD op 4, TAIWAN 10, GTOPAS ADD. The other parts keep their values; NSP still adds their rows for the new Effective Month (op 3). DUMMY-005 and DUMMY-007 stay Candidate.',
  () => xd05('202612', '202701', {
    'DUMMY-001': { st: 'Active', pcs: 10, max: 26, d: { 'JAPAN|**': 12, 'KOREA|**': 10, 'USA|**': 4 } },
    'DUMMY-002': { st: 'Active', pcs: 15, max: 20, d: { 'TAIWAN|**': 20 } },
    'DUMMY-003': { st: 'Active', pcs: 8, max: 18, d: { 'THAILAND|**': 10 } },
    'DUMMY-004': { st: 'Inactive', pcs: 6, max: 24, d: {} },
    'DUMMY-005': { st: 'Candidate', pcs: 5, max: 15, d: {} },
    'DUMMY-006': { st: 'Active', pcs: 4, max: 10, d: { 'TAIWAN|**': 10 } },
    'DUMMY-007': { st: 'Candidate', pcs: 6, max: 12, d: {} },
  }), { input: { kind: 'batch', title: 'XD05 DAD Volume Calculation · new period 202701 (MAD 202606 – 202611)',
    cols: ['Part', 'Avg MAD', 'Min MAD', 'Status 202612', 'Status 202701', 'Max Case/Day', 'Destinations (Case/Day)'],
    rows: [['DUMMY-001', 398, 300, 'Active', 'Active', 26, 'JAPAN 12, KOREA 10, USA 4'], ['DUMMY-002', 271, 250, 'Active', 'Active', 20, 'TAIWAN 20'], ['DUMMY-003', 133, 120, 'Active', 'Active', 18, 'THAILAND 10'],
           ['DUMMY-004', 64, 100, 'Active', 'Inactive', 24, '-'], ['DUMMY-005', 40, 80, 'Candidate', 'Candidate', 15, '-'], ['DUMMY-006', 115, 100, 'Candidate', 'Active', 10, 'TAIWAN 10'], ['DUMMY-007', 90, 150, 'Candidate', 'Candidate', 12, '-']] } });
step('27-Dec-2026 10:00', DS, '[Sync] · Current + Next', 'sync',
  'One run with both periods: the KANBAN file has the 202612 row of DUMMY-002 (Pcs/Case 15) and the 202701 rows; Effective Month / Year tells them apart. EXPORT_POST holds the 202701 rows, DELETE before ADD per part. The GTOPAS rows of 202701 wait: scenario 2.',
  () => spSync('20261227100000', '202612', '202701', DS), { input: { kind: 'sync' } });
step('01-Jan-2027 00:10', XB, 'Period Rollover', 'sync',
  '202701 becomes Current. XD06 only: deletes DUMMY-004 KOREA and USA, adds DUMMY-006 TAIWAN in GTOPAS.',
  () => rollover('20270101001000', '202701'));

const LEARN = [
  'Add Part writes the master only. Period Next (03-Nov) gives a row of the next period only; Current after day D (27-Nov) gives the row of the next period too. A Candidate part has no staging row.',
  'Candidate → Active, by Procurement (10-Nov) or by XD05 (27-Dec, DUMMY-006), is a Kanban ADD with OPERATION_TYPE 4; its destinations bring GTOPAS ADD rows.',
  'The parent flow follows the GTOPAS rows of the run: scenario 1 on 10-Nov and 04-Dec (GTOPAS first), scenario 2 on 05-Nov, 27-Nov and 27-Dec (AP POLE only), rollovers XD06 only.',
  'When GTOPAS fails (04-Dec 10:00), AP POLE gets nothing. The re-send sends the same run; a GTOPAS row done before counts as OK.',
  'Every upload to AP POLE passes the check: EXPORT_PRE handles a Max going down (10-Nov, 27-Nov), ROW_ORDER handles a move inside a file (05-Nov, 27-Nov: TAIWAN before THAILAND would give 28 > 20).',
  'OPERATION_TYPE is set at the save against the last value AP POLE has: the same period, else the previous period. Header 5 marks a part whose Kanban did not change and is never uploaded.',
  'A value set back to the sent value sends nothing (03-Dec 09:30); an order type change is DELETE + ADD in AP POLE and nothing in GTOPAS (03-Dec 10:00).',
  'An Inactive part keeps its Kanban row in AP POLE; its destinations get DELETE (0) once, in the first period it is Inactive.',
];
