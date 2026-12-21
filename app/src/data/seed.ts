import { addHistRows, editHistRows, upsertHist } from '../features/crossdock/history';
import { num, roundUp } from '../lib/format';
import { PART_STATUS, SYNC_STATUS, type ActualDemandRow, type DestinationRow, type DestRow, type HistRow, type OrderControlRow, type Part, type PartStatus, type SurrSystemRow, type SyncStatus, type SystemMasterRow, type SystemRow } from '../types';

/** TB_M_SYSTEM rows used by the screen (XD01 / TB_M_SYSTEM). */
export const SYSTEM: SystemMasterRow[] = [
  ...PART_STATUS.map((r) => ({ SYSTEM_TYPE: 'XDOCK_PART_STATUS', SYSTEM_CD: r.cd, SYSTEM_VALUE: r.value })),
  ...SYNC_STATUS.map((r) => ({ SYSTEM_TYPE: 'XDOCK_SYNC_STATUS', SYSTEM_CD: r.cd, SYSTEM_VALUE: r.value })),
  { SYSTEM_TYPE: 'XDOCK_ORDER_TYPE', SYSTEM_CD: 'XDOCK_ORDER_TYPE', SYSTEM_VALUE: '9' },
  { SYSTEM_TYPE: 'XDOCK_ORDER_TYPE', SYSTEM_CD: 'XDOCK_ORDER_TYPE', SYSTEM_VALUE: '3' },
  { SYSTEM_TYPE: 'XDOCK_ORDER_TYPE', SYSTEM_CD: 'XDOCK_ORDER_TYPE', SYSTEM_VALUE: '**' },
  // XD10 / XD11 code lists as the DR has them: SUBMIT_ASN_STS (XD10 TB_M_SYSTEM A3-C5), HOLD_STS '1' written by Hold Part /
  // Hold Case (XD10 / XD11 D1; Un-Hold and not held = NULL, shown '2 - No'), CANCEL_MAPPED_FLAG (XD11 TB_M_SYSTEM A3-C4)
  { SYSTEM_TYPE: 'SUBMIT_ASN_STS', SYSTEM_CD: '0', SYSTEM_VALUE: 'Not Yet Ready', REMARK: 'SUBMIT_ASN_STS' },
  { SYSTEM_TYPE: 'SUBMIT_ASN_STS', SYSTEM_CD: '1', SYSTEM_VALUE: 'Ready', REMARK: 'SUBMIT_ASN_STS' },
  { SYSTEM_TYPE: 'SUBMIT_ASN_STS', SYSTEM_CD: '2', SYSTEM_VALUE: 'Partial Ready', REMARK: 'SUBMIT_ASN_STS' },
  { SYSTEM_TYPE: 'HOLD_STS', SYSTEM_CD: '1', SYSTEM_VALUE: 'Yes', REMARK: 'HOLD_STS' },
  { SYSTEM_TYPE: 'HOLD_STS', SYSTEM_CD: '2', SYSTEM_VALUE: 'No', REMARK: 'HOLD_STS' },
  { SYSTEM_TYPE: 'CANCEL_MAPPED_FLAG', SYSTEM_CD: '1', SYSTEM_VALUE: 'Already Change', REMARK: 'CANCEL_MAPPED_FLAG' },
  { SYSTEM_TYPE: 'CANCEL_MAPPED_FLAG', SYSTEM_CD: '0', SYSTEM_VALUE: 'Not yet Change', REMARK: 'CANCEL_MAPPED_FLAG' },
  // ASN_NO month letter (XD10 Data_Map AZ26): SYSTEM_CD = month 1..12
  ...'ABCDEFGHIJKL'.split('').map((l, i) => ({ SYSTEM_TYPE: 'CONVERT_MONTH', SYSTEM_CD: String(i + 1), SYSTEM_VALUE: l, REMARK: 'ASN No month letter' })),
  // XD05 parameters (XD05 TB_M_SYSTEM A2-C3)
  { SYSTEM_TYPE: 'DAD_CALCULATION', SYSTEM_CD: 'PERIOD_ACT_DEMAND', SYSTEM_VALUE: '6', REMARK: 'month' },
  { SYSTEM_TYPE: 'DAD_CALCULATION', SYSTEM_CD: 'ORDER_TYPE', SYSTEM_VALUE: 'N;S;', REMARK: 'order_type' },
  // RPA status of XD07 / XD06 by App ID (XD07 Data_Map 21, XD06 Data_Map 9; columns TBC): Start Time, End Time, Status, Message
  ...['XD07', 'XD06'].flatMap((app) => ['START_TIME', 'END_TIME', 'STATUS', 'MESSAGE'].map((cd) => ({ SYSTEM_TYPE: app, SYSTEM_CD: cd, SYSTEM_VALUE: '', REMARK: 'App ID (value TBD)' }))),
];

/**
 * TB_M_SYSTEM of the DB Surrounding (XD04 / XD08 TB_M_SYSTEM sheets, Data_Map 'SURR.TB_M_SYSTEM'): the watermarks
 * RUNNING_DT and the XD08 status list. Key names follow the Func_Flow (XD04 BT29 ACTUAL_DEMAND_RUNNING_DT, XD08 BT26 CD XD08);
 * VALUE in the DR format. XD13 has no TB_M_SYSTEM row (full load).
 */
export const SURR_SYSTEM: SurrSystemRow[] = [
  { CATEGORY: 'RUNNING_DT', SUB_CATEGORY: 'ACTUAL_DEMAND_RUNNING_DT', CD: 'XD04', VALUE: '01-AUG-26 05:00:15 AM', REMARK: 'NSP LOCAL SYSTEM', STATUS: 'Y' },
  { CATEGORY: 'RUNNING_DT', SUB_CATEGORY: 'ORD_CTRL_RUNNING_DT', CD: 'XD08', VALUE: '08-NOV-26 05:00:15 AM', REMARK: 'NSP LOCAL SYSTEM', STATUS: 'Y' },
  { CATEGORY: 'ORDER_STS', SUB_CATEGORY: 'ORDER_STS', CD: 'XD08', VALUE: '7;2;6;', REMARK: 'Order status', STATUS: 'Y' },
];

/** VALUE of a Surrounding TB_M_SYSTEM row; '' when the row does not exist. */
export function surrValue(category: string, subCategory: string, cd: string): string {
  return SURR_SYSTEM.find((r) => r.CATEGORY === category && r.SUB_CATEGORY === subCategory && r.CD === cd)?.VALUE ?? '';
}

/** 'DD-MON-YY HH:MI:SS AM' (DR VALUE format) <-> 'YYYY-MM-DD HH:mm:ss'. */
const MON = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
export function toOraDt(s: string): string {
  const [d, t = '00:00:00'] = s.split(' ');
  const [y, m, dd] = d.split('-');
  const [hh, mi, ss = '00'] = t.split(':');
  const h = Number(hh);
  return `${dd}-${MON[Number(m) - 1]}-${y.slice(2)} ${pad(h % 12 || 12)}:${mi}:${ss} ${h < 12 ? 'AM' : 'PM'}`;
}
export function fromOraDt(v: string): string {
  const m = /^(\d{2})-([A-Z]{3})-(\d{2}) (\d{2}):(\d{2}):(\d{2}) (AM|PM)$/.exec(v.trim());
  if (!m) return v;
  const h = (Number(m[4]) % 12) + (m[7] === 'PM' ? 12 : 0);
  return `20${m[3]}-${pad(MON.indexOf(m[2]) + 1)}-${m[1]} ${pad(h)}:${m[5]}:${m[6]}`;
}

/** SYSTEM_VALUE of a TB_M_SYSTEM row; '' when the row does not exist. */
export function sysValue(type: string, cd: string): string {
  return SYSTEM.find((r) => r.SYSTEM_TYPE === type && r.SYSTEM_CD === cd)?.SYSTEM_VALUE ?? '';
}

/** ORDER_TYPE values (TB_M_SYSTEM XDOCK_ORDER_TYPE). Default '**'. */
export const ORDER_TYPES = ['**', '9', '3'] as const;
export const ORDER_TYPE_ROWS: SystemRow[] = ORDER_TYPES.map((v) => ({ cd: v, value: v }));

/** Periods of the simulated data (YYYYMM): N = 202609, N+1 = 202610, past = 202608. */
export const CUR_PER = '202609';
export const NEXT_PER = '202610';
export const PAST_PER = '202608';
export const PERIODS = [PAST_PER, CUR_PER, NEXT_PER];

/** TB_M_H0125_DESTINATION (replicated from GTOPAS): DESTINATION_CD varchar(7) PK, DESTINATION_NAME_ENG varchar(50). */
export const DESTINATION_MASTER: { DESTINATION_CD: string; DESTINATION_NAME_ENG: string }[] = [
  { DESTINATION_CD: '9722D10', DESTINATION_NAME_ENG: 'TOYOTA MOTOR CORPORATION MOTOMACHI PLANT' },
  { DESTINATION_CD: '9811110', DESTINATION_NAME_ENG: 'KUOZUI MOTORS LTD. (TAIWAN)' },
  { DESTINATION_CD: '9715310', DESTINATION_NAME_ENG: 'TOYOTA MOTOR KOREA CO., LTD.' },
  { DESTINATION_CD: '9718264', DESTINATION_NAME_ENG: 'TOYOTA MOTOR ASIA (SINGAPORE) PTE.LTD.' },
  { DESTINATION_CD: '9716110', DESTINATION_NAME_ENG: 'TOYOTA MOTOR THAILAND CO., LTD.' },
  { DESTINATION_CD: '9724310', DESTINATION_NAME_ENG: 'TOYOTA MOTOR PHILIPPINES CORPORATION' },
];
const DEST_CODES = DESTINATION_MASTER.map((d) => d.DESTINATION_CD);

/** DESTINATION_NAME_ENG of a code; '' when the code is not in the master. */
export function destName(cd: string): string {
  return DESTINATION_MASTER.find((d) => d.DESTINATION_CD === cd)?.DESTINATION_NAME_ENG ?? '';
}

const EDITORS = ['Ali. R', 'A. Wibowo', 'R. Pratama', 'S. Hartono', 'D. Anggraini', 'L. Kusuma', 'M. Santoso', 'F. Rahman'];
/** User of the DAD calculation batch (XD05 Gen_Desc BK33 Username DADCalc) on CHANGED_BY / history rows. */
export const BATCH_USER = 'DADCalc';

/** Small deterministic PRNG so the simulated dataset is stable across reloads. */
function mulberry32(seed: number) {
  let s = seed;
  return function rnd() {
    s |= 0;
    s = (s + 0x6d2b79f5) | 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeRng(seed: number) {
  const rnd = mulberry32(seed);
  return {
    int(min: number, max: number) {
      return Math.floor(rnd() * (max - min + 1)) + min;
    },
    pick<T>(arr: readonly T[]): T {
      return arr[Math.floor(rnd() * arr.length)];
    },
    chance(p: number) {
      return rnd() < p;
    },
  };
}

const pad = (n: number) => String(n).padStart(2, '0');
/** 'YYYY-MM-DD HH:mm' of a local date. */
function fmtDate(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/* ---------------------------------------------------------------- TB_M_PART_MASTER */

export interface MasterPart {
  PART_NO: string;
  PART_NAME: string;
  VALID_FROM: string;
  VALID_TO: string;
}

const NAME_A = ['BRACKET', 'GASKET', 'SENSOR', 'BEARING', 'VALVE', 'HOSE', 'RELAY', 'SPRING', 'COVER', 'FILTER', 'CLAMP', 'NOZZLE', 'PANEL', 'PUMP', 'MOUNT'];
const NAME_B = ['SUB-ASSY', 'ASSY', 'KIT', 'SET', 'SA'];
const NAME_C = ['ENGINE MOUNTING RH', 'WATER BY-PASS', 'FR DOOR GLASS', 'REAR AXLE LH', 'FUEL INJECTOR', 'AIR CLEANER', 'STARTER', 'DISC BRAKE FR', 'RADIATOR UPPER', 'OIL COOLER'];

/** Hand-written master parts (UISS mock-up part numbers, DS_Part_List E22-F26) + the bulk PART-009..PART-050 +
 * parts that are not candidates yet (one expired, so the VALID_FROM / VALID_TO filter has an effect). */
function buildPartMaster(): MasterPart[] {
  const valid = { VALID_FROM: '2024-01-01', VALID_TO: '9999-12-31' };
  const named: [string, string][] = [
    ['04000081B0', 'SETFUEL PUMP SA GASKET CLAMP'],
    ['04009111B0', 'COMPUTER ASSY AIR BAG SET'],
    ['04003082BZ', 'MOUNTING DISC BRAKE 1 CYLINDER RH KIT'],
    ['04003064BZ', 'WEATHERSTRIP KIT FR DOOR GLASS'],
    ['04111B1A00', 'GASKET KIT ENGINE OVERHAUL'],
    ['0400111AB0', 'BRACKET SUB-ASSY ENGINE MOUNTING RH'],
    ['0400207CB0', 'HOSE ASSY WATER BY-PASS'],
    ['0400312DB0', 'SENSOR ASSY OXYGEN'],
    ['0400415EB0', 'BEARING ASSY FRONT WHEEL HUB'],
    ['0400519FB0', 'VALVE ASSY FUEL INJECTOR'],
    ['0400622GB0', 'RELAY ASSY STARTER'],
    ['0400738HB0', 'PUMP ASSY WATER'],
    // not candidates yet: listed by the Add form
    ['0400801JB0', 'FILTER SUB-ASSY FUEL'],
    ['0400902KB0', 'COVER SUB-ASSY TIMING CHAIN'],
    ['0401003LB0', 'CLAMP HOSE RADIATOR UPPER'],
    ['0401104MB0', 'NOZZLE ASSY WASHER FR'],
    ['0401205NB0', 'PANEL SUB-ASSY QUARTER WHEEL HOUSE RH'],
    ['0401306PB0', 'SPRING COIL FR SUSPENSION'],
    ['0401407QB0', 'MOUNT ASSY TRANSMISSION'],
    ['0401508RB0', 'BEARING SUB-ASSY CRANKSHAFT'],
    ['0401609SB0', 'CABLE ASSY PARKING BRAKE NO.2'],
    ['0401710TB0', 'LAMP ASSY FOG RH'],
  ];
  const out: MasterPart[] = named.map(([PART_NO, PART_NAME]) => ({ PART_NO, PART_NAME, ...valid }));
  // 0401710TB0 is no longer valid: not listed by the Part No dropdowns.
  out[out.length - 1].VALID_TO = '2026-06-30';
  const rng = makeRng(20260101);
  for (let i = 9; i <= 50; i++) {
    const id = String(i).padStart(3, '0');
    out.push({ PART_NO: `PART-${id}`, PART_NAME: `${rng.pick(NAME_A)} ${rng.pick(NAME_B)} ${rng.pick(NAME_C)}`, ...valid });
  }
  return out;
}

export const PART_MASTER: MasterPart[] = buildPartMaster();

/** Part No / Part Name of the master; '' when unknown. */
export function masterName(partNo: string): string {
  return PART_MASTER.find((m) => m.PART_NO === partNo)?.PART_NAME ?? '';
}

/** DISTINCT PART_NO FROM TB_M_PART_MASTER WHERE GETDATE() BETWEEN VALID_FROM AND VALID_TO (Item_Desc BZ11). */
export function validMasterParts(today: Date = new Date()): MasterPart[] {
  const d = `${today.getFullYear()}-${pad(today.getMonth() + 1)}-${pad(today.getDate())}`;
  return PART_MASTER.filter((m) => m.VALID_FROM <= d && d <= m.VALID_TO);
}

/* ---------------------------------------------------------------- TB_M_PART_CANDIDATE seed */

interface SeedDest {
  destCode: string;
  orderType?: string;
  caseDay: number;
  changedBy?: string;
  changedDt?: string;
}

interface SeedPart {
  p: string;
  per: string;
  minMad: number;
  pc: number;
  mc: number;
  st: PartStatus;
  syncStatus: SyncStatus;
  syncDt?: string | null;
  syncMessage?: string | null;
  lastSource?: 'SCREEN' | 'UPLOAD';
  lastUploadId?: number | null;
  calcDt?: string | null;
  createdBy: string;
  createdDt: string;
  changedBy?: string | null;
  changedDt?: string | null;
  dests: SeedDest[];
}

/** Last DAD calculation (XD05) per period. */
const CALC_DT: Record<string, string | null> = { [PAST_PER]: '2026-08-01 02:00', [CUR_PER]: '2026-09-01 02:00', [NEXT_PER]: null };
/** Last [Sync] per sync status (the robots answered on the 28th; Waiting rows were sent on the 30th). */
const SYNC_DT: Record<SyncStatus, string | null> = { '0': null, '1': '2026-09-30 08:40', '2': '2026-09-28 10:15', '3': '2026-09-28 10:15' };
const SYNC_DT_PAST: Record<SyncStatus, string | null> = { '0': null, '1': '2026-08-30 08:40', '2': '2026-08-28 10:05', '3': '2026-08-28 10:05' };

const SEED: SeedPart[] = [
  // ---- N = 202609: every part status and every sync status
  {
    p: '04000081B0', per: CUR_PER, minMad: 600, pc: 30, mc: 20, st: '2', syncStatus: '0',
    createdBy: 'Ali. R', createdDt: '2026-09-24 09:12', changedBy: 'Ali. R', changedDt: '2026-10-31 14:05',
    dests: [{ destCode: '9718264', caseDay: 20 }],
  },
  {
    p: '04009111B0', per: CUR_PER, minMad: 395, pc: 18, mc: 39, st: '2', syncStatus: '3',
    syncMessage: 'GTOPAS: destination 9811110 is not registered for P_NO 04009111B0',
    createdBy: 'Ali. R', createdDt: '2026-08-24 09:15', changedBy: BATCH_USER, changedDt: CALC_DT[CUR_PER],
    dests: [{ destCode: '9811110', caseDay: 25 }, { destCode: '9715310', orderType: '9', caseDay: 14 }],
  },
  {
    p: '04003082BZ', per: CUR_PER, minMad: 308, pc: 29, mc: 44, st: '1', syncStatus: '2',
    createdBy: 'Ali. R', createdDt: '2026-08-24 09:18', changedBy: BATCH_USER, changedDt: CALC_DT[CUR_PER],
    dests: [{ destCode: '9722D10', caseDay: 44 }],
  },
  {
    p: '04003064BZ', per: CUR_PER, minMad: 449, pc: 40, mc: 41, st: '2', syncStatus: '1',
    createdBy: 'Ali. R', createdDt: '2026-08-24 09:20', changedBy: 'S. Hartono', changedDt: '2026-09-29 16:41',
    dests: [{ destCode: '9722D10', caseDay: 20 }, { destCode: '9811110', caseDay: 21, changedBy: 'S. Hartono', changedDt: '2026-09-29 16:41' }],
  },
  {
    p: '04111B1A00', per: CUR_PER, minMad: 244, pc: 20, mc: 25, st: '2', syncStatus: '2',
    createdBy: 'Ali. R', createdDt: '2026-08-24 09:22',
    dests: [{ destCode: '9715310', caseDay: 10 }, { destCode: '9715310', orderType: '9', caseDay: 5 }, { destCode: '9718264', caseDay: 10 }],
  },
  {
    p: '0400111AB0', per: CUR_PER, minMad: 300, pc: 15, mc: 20, st: '0', syncStatus: '0',
    createdBy: 'D. Anggraini', createdDt: '2026-08-20 10:05', dests: [],
  },
  {
    p: '0400207CB0', per: CUR_PER, minMad: 180, pc: 12, mc: 16, st: '0', syncStatus: '0',
    lastSource: 'UPLOAD', lastUploadId: 20260825093012, createdBy: 'R. Pratama', createdDt: '2026-08-25 09:30', dests: [],
  },
  {
    p: '0400312DB0', per: CUR_PER, minMad: 200, pc: 10, mc: 30, st: '2', syncStatus: '0',
    createdBy: 'R. Pratama', createdDt: '2026-08-12 08:05', dests: [{ destCode: '9715310', caseDay: 18 }, { destCode: '9715310', orderType: '3', caseDay: 6 }],
  },
  // ---- past = 202608: synced history (Success / Failed); 04000081B0 and 04003082BZ exist in both periods
  {
    p: '04000081B0', per: PAST_PER, minMad: 546, pc: 21, mc: 17, st: '2', syncStatus: '2',
    createdBy: 'Ali. R', createdDt: '2026-07-24 09:12', dests: [{ destCode: '9718264', caseDay: 17 }],
  },
  {
    p: '04003082BZ', per: PAST_PER, minMad: 308, pc: 29, mc: 44, st: '2', syncStatus: '2',
    createdBy: 'Ali. R', createdDt: '2026-07-24 09:18', dests: [{ destCode: '9722D10', caseDay: 44 }],
  },
  {
    p: '0400415EB0', per: PAST_PER, minMad: 420, pc: 12, mc: 20, st: '2', syncStatus: '3',
    syncMessage: 'AP POLE: timeout while sending the Kanban row',
    createdBy: 'A. Wibowo', createdDt: '2026-07-05 09:12', dests: [{ destCode: '9811110', caseDay: 12 }, { destCode: '9722D10', caseDay: 8 }],
  },
  {
    p: '0400519FB0', per: PAST_PER, minMad: 150, pc: 50, mc: 22, st: '1', syncStatus: '2',
    createdBy: 'R. Pratama', createdDt: '2026-07-12 08:11', changedBy: BATCH_USER, changedDt: CALC_DT[PAST_PER], dests: [],
  },
  // ---- N+1 = 202610: candidates registered for the next period, no destination yet
  {
    p: '0400622GB0', per: NEXT_PER, minMad: 250, pc: 8, mc: 18, st: '0', syncStatus: '0',
    createdBy: 'L. Kusuma', createdDt: '2026-09-24 14:22', dests: [],
  },
  {
    p: '0400738HB0', per: NEXT_PER, minMad: 320, pc: 24, mc: 36, st: '0', syncStatus: '0',
    lastSource: 'UPLOAD', lastUploadId: 20260926101500, createdBy: 'D. Anggraini', createdDt: '2026-09-26 10:15', dests: [],
  },
];

/** Parts of the upload templates (Tamplate_Part_List / Tamplate_Mapping_Destination): Active / Inactive in period N,
 * with fixed MIN_MAD, PCS_CASE, MAX_CASE_DAY (the Part List template values) so that the shipped Mapping Destination
 * template passes the business validation of XD03 (SUM(CASE_DAY) <= MAX_CASE_DAY: PART-009 19, PART-011 28,
 * PART-012 40, PART-014 44, PART-016 33, PART-018 26, PART-020 38). The seeded destination rows use the template
 * DEST codes with CASE_DAY <= the template value (the upload updates them); the other template parts have no row. */
const TEMPLATE_PARTS = new Map<number, { minMad: number; pc: number; mc: number; st: PartStatus; dests: SeedDest[] }>([
  [9, { minMad: 691, pc: 5, mc: 19, st: '2', dests: [{ destCode: '9722D10', caseDay: 5 }] }],
  [10, { minMad: 162, pc: 28, mc: 28, st: '1', dests: [] }],
  [11, { minMad: 122, pc: 50, mc: 38, st: '2', dests: [] }],
  [12, { minMad: 112, pc: 54, mc: 40, st: '2', dests: [] }],
  [13, { minMad: 873, pc: 56, mc: 47, st: '2', dests: [] }],
  [14, { minMad: 308, pc: 29, mc: 44, st: '2', dests: [{ destCode: '9811110', caseDay: 20 }] }],
  [15, { minMad: 841, pc: 27, mc: 45, st: '2', dests: [] }],
  [16, { minMad: 626, pc: 39, mc: 33, st: '2', dests: [] }],
  [17, { minMad: 359, pc: 24, mc: 23, st: '1', dests: [] }],
  [18, { minMad: 410, pc: 12, mc: 30, st: '2', dests: [] }],
  [20, { minMad: 275, pc: 16, mc: 40, st: '2', dests: [] }],
]);

/** PART-009..PART-050 over the three periods and the four sync codes, deterministically. */
function generateBulkParts(): SeedPart[] {
  const rng = makeRng(20260901);
  const out: SeedPart[] = [];
  for (let i = 9; i <= 50; i++) {
    const id = String(i).padStart(3, '0');
    const per = TEMPLATE_PARTS.has(i) ? CUR_PER : i % 10 <= 2 ? PAST_PER : i % 10 === 9 ? NEXT_PER : CUR_PER;
    const tpl = TEMPLATE_PARTS.get(i);
    // the rng is consumed the same way for every part so the non-template rows stay as they are
    const st: PartStatus = per === NEXT_PER ? '0' : tpl ? tpl.st : rng.chance(0.08) ? '0' : rng.chance(0.85) ? '2' : '1';
    const rndPc = rng.int(4, 60), rndMc = rng.int(15, 50), rndMinMad = rng.int(100, 900);
    const pc = tpl?.pc ?? rndPc;
    const mc = tpl?.mc ?? rndMc;
    const minMad = tpl?.minMad ?? rndMinMad;
    const syncStatus: SyncStatus = st === '0' ? '0' : per === PAST_PER ? (i % 3 === 0 ? '3' : '2') : (String(i % 4) as SyncStatus);
    const createdBy = rng.pick(EDITORS);
    const month = per === PAST_PER ? 6 : per === CUR_PER ? 7 : 8; // created the month before the period
    const createdDt = fmtDate(new Date(2026, month, rng.int(1, 27), rng.int(8, 17), rng.int(0, 59)));
    // the DAD calculation moved most Active / Inactive parts out of Candidate
    const byBatch = st !== '0' && rng.chance(0.7);

    const destCount = st === '0' ? 0 : rng.pick([0, 1, 1, 2, 2, 2, 3]);
    const chosen = [...DEST_CODES].sort(() => rng.int(0, 1) - 0.5).slice(0, destCount);
    const mode = rng.pick(['match', 'under', 'over']);
    // The mapped total never exceeds Max Case/Day ('over' kept only so the random sequence stays the same).
    const target = Math.min(mc, mode === 'match' ? mc : mode === 'under' ? Math.max(0, mc - rng.int(2, 10)) : mc + rng.int(2, 10));
    const dests: SeedDest[] = [];
    let remaining = target;
    chosen.forEach((destCode, idx) => {
      const isLast = idx === chosen.length - 1;
      const caseDay = isLast ? Math.max(0, remaining) : Math.min(remaining, Math.max(0, Math.round(remaining / (chosen.length - idx) + rng.int(-3, 3))));
      remaining -= caseDay;
      if (caseDay > 0) dests.push({ destCode, caseDay });
    });
    if (tpl) dests.splice(0, dests.length, ...tpl.dests.map((d) => ({ ...d })));

    out.push({
      p: `PART-${id}`, per, minMad, pc, mc, st, syncStatus,
      syncMessage: syncStatus === '3' ? `GTOPAS: P_NO PART-${id} rejected (destination not active)` : null,
      createdBy, createdDt,
      changedBy: byBatch ? BATCH_USER : null, changedDt: byBatch ? CALC_DT[per] : null,
      dests,
    });
  }
  return out;
}

const ALL_SEED: SeedPart[] = [...SEED, ...generateBulkParts()];

function toPart(s: SeedPart): Part {
  const pcsDayOf = (d: SeedDest) => s.pc * d.caseDay;
  const total = s.pc * s.mc;
  const dests: DestRow[] = s.dests.map((d) => ({
    destCode: d.destCode,
    orderType: d.orderType ?? '**',
    caseDay: d.caseDay,
    pcsDay: pcsDayOf(d),
    percentage: total ? roundUp((pcsDayOf(d) / total) * 100) : 0,
    createdBy: s.createdBy,
    createdDt: s.createdDt,
    changedBy: d.changedBy ?? null,
    changedDt: d.changedDt ?? null,
  }));
  const past = s.per === PAST_PER;
  return {
    p: s.p,
    n: masterName(s.p).slice(0, 40),
    per: s.per,
    minMad: s.minMad,
    pc: s.pc,
    mc: s.mc,
    totalPcsDay: total,
    st: s.st,
    syncStatus: s.syncStatus,
    syncDt: s.syncDt !== undefined ? s.syncDt : (past ? SYNC_DT_PAST : SYNC_DT)[s.syncStatus],
    syncMessage: s.syncMessage ?? null,
    lastSource: s.lastSource ?? 'SCREEN',
    lastUploadId: s.lastUploadId ?? null,
    calcDt: s.calcDt !== undefined ? s.calcDt : CALC_DT[s.per],
    createdBy: s.createdBy,
    createdDt: s.createdDt,
    changedBy: s.changedBy ?? null,
    changedDt: s.changedDt ?? null,
    dests,
  };
}

/** Fresh copy of the seed data (TB_M_PART_CANDIDATE + TB_M_PART_CANDIDATE_DEST). */
export function cloneSeedParts(): Part[] {
  return ALL_SEED.map(toPart);
}

/** TB_H_PART_CANDIDATE seed, one row per part and field: an Add event per part (6 fields), the batch status changes, the DS_Part_List edit of
 * 04000081B0 (Min MAD 546 -> 600, PCS/Case 21 -> 30, Max Case/Day 17 -> 20, Total PCS/Day 357 -> 600). */
export function seedHistory(): HistRow[] {
  let rows: HistRow[] = [];
  for (const s of ALL_SEED) {
    const p = toPart(s);
    const upload = s.lastSource === 'UPLOAD';
    const before: Part = s.p === '04000081B0' && s.per === CUR_PER ? { ...p, minMad: 546, pc: 21, mc: 17 } : { ...p };
    // every part was registered as Candidate
    rows = upsertHist(rows, addHistRows({ ...before, st: '0' }, { source: upload ? 'Upload' : 'Screen', uploadId: s.lastUploadId ?? null, by: s.createdBy, at: s.createdDt }));
    if (s.changedBy === BATCH_USER && s.changedDt) {
      rows = upsertHist(rows, editHistRows({ ...before, st: '0' }, before, { source: 'Batch', uploadId: null, by: BATCH_USER, at: s.changedDt }));
    }
    if (s.p === '04000081B0' && s.per === CUR_PER) {
      rows = upsertHist(rows, editHistRows(before, p, { source: 'Screen', uploadId: null, by: 'Ali. R', at: '2026-10-31 14:05' }));
    }
  }
  return rows;
}

/** New part of the Add form: period N+1, status 0 - Candidate; audit columns are stamped by the save. */
export function blankPart(): Part {
  return {
    p: '', n: '', per: NEXT_PER, minMad: '', pc: '', mc: '', totalPcsDay: 0, st: '0',
    syncStatus: '0', syncDt: null, syncMessage: null, lastSource: 'SCREEN', lastUploadId: null, calcDt: null,
    createdBy: null, createdDt: null, changedBy: null, changedDt: null, dests: [],
  };
}

/** New destination row of the Mapping Destination Add form. */
export function blankDest(): DestRow {
  return { destCode: '', orderType: '**', caseDay: '', pcsDay: 0, percentage: 0, createdBy: '', createdDt: '', changedBy: null, changedDt: null };
}

/** SUM(CASE_DAY) of a part's destination rows. */
export const sumCaseDay = (dests: DestRow[]): number => dests.reduce((a, d) => a + num(d.caseDay), 0);

/* ---------------------------------------------------------------- GTOPAS Surrounding DB and NSP copies (System Integration) */

/** Attributes of the destinations (CUSTOMER_CD = first 5 digits + '00'). */
const DEST_ATTR: Record<string, [region: string, country: string]> = {
  '9722D10': ['JP', 'JAPAN'], '9811110': ['TW', 'TAIWAN'], '9715310': ['KR', 'KOREA'], '9718264': ['SG', 'SINGAPORE'],
  '9716110': ['TH', 'THAILAND'], '9724310': ['PH', 'PHILIPPINES'], '9719510': ['VN', 'VIETNAM'], '9733110': ['AR', 'ARGENTINA'],
};

function destRow(cd: string, name: string, by: string, dt: string): DestinationRow {
  const [region, country] = DEST_ATTR[cd] ?? ['', ''];
  return {
    DESTINATION_CD: cd, CUSTOMER_CD: `${cd.slice(0, 5)}00`, ORDER_TRANSPORTATION_CD: '2', BO_INSTRUCTION_CD: '1', DESTINATION_NAME_ENG: name,
    REGION_CD: region, COUNTRY_NAME_ENG: country, CREATED_BY: by, CREATED_DT: dt, CHANGED_BY: null, CHANGED_DT: null,
  };
}

/** NSP.TB_M_H0125_DESTINATION as XD13 left it on its last run (the rows of DESTINATION_MASTER). */
export function seedNspDestinations(): DestinationRow[] {
  return DESTINATION_MASTER.map((d) => destRow(d.DESTINATION_CD, d.DESTINATION_NAME_ENG, 'Dest.Sync', '2026-11-08 05:00:15'));
}

/** Surrounding TB_M_H0125_DESTINATION: the NSP rows, one renamed in GTOPAS and two destinations not yet in NSP. */
export function seedSurrDestinations(): DestinationRow[] {
  const rows = DESTINATION_MASTER.map((d) => destRow(d.DESTINATION_CD, d.DESTINATION_NAME_ENG, 'GTOPAS', '2024-06-14 10:13:18'));
  const ph = rows.find((r) => r.DESTINATION_CD === '9724310');
  if (ph) Object.assign(ph, { DESTINATION_NAME_ENG: 'TOYOTA MOTOR PHILIPPINES CORP. (STA. ROSA)', CHANGED_BY: 'GTOPAS', CHANGED_DT: '2026-11-20 21:10:00' });
  rows.push(destRow('9719510', 'TOYOTA MOTOR VIETNAM CO., LTD.', 'GTOPAS', '2026-11-18 21:05:00'));
  rows.push(destRow('9733110', 'TOYOTA ARGENTINA S.A.', 'GTOPAS', '2026-11-25 21:05:00'));
  return rows;
}

/** The demand months XD05 reads for the current period N (system month): MONTH_FROM = N - PERIOD_ACT_DEMAND (6) to
 * MONTH_TO = N (XD05 Data_Map AZ15-AZ17; Simulation C45-D45 202605-202611): 202603..202609. */
export const DEMAND_MONTHS = [6, 5, 4, 3, 2, 1, 0].map((n) => {
  const d = new Date(Number(CUR_PER.slice(0, 4)), Number(CUR_PER.slice(4)) - 1 - n, 1);
  return `${d.getFullYear()}${pad(d.getMonth() + 1)}`;
});

/** Creation time of a demand month in GTOPAS: month end 02:32, the running month N on its 10th (Simulation I9-I39). */
function monthEnd(ym: string): string {
  const y = Number(ym.slice(0, 4)), m = Number(ym.slice(4));
  if (ym === CUR_PER) return `${ym.slice(0, 4)}-${ym.slice(4)}-10 02:32:46`;
  return `${ym.slice(0, 4)}-${ym.slice(4)}-${pad(new Date(y, m, 0).getDate())} 02:32:00`;
}

/** AVG_MAD / MIN_MAD factor per part of period N: >= 1 gives Active, < 1 Inactive (deterministic mix). */
const MAD_FACTORS = [1.35, 0.62, 1.12, 0.86, 1.8, 0.45, 1.06, 0.93, 1.5, 1.2, 0.7];
const DEST_WEIGHTS = [[1], [0.7, 0.3], [0.55, 0.3, 0.15]];

/**
 * TB_R_ACTUAL_DEMAND_SUMMARY: per part of period N and destination, ORDER_TYPE_GROUP N (85 %) and S (15 %), the months
 * N-6..N. Row MAD values are scaled so that AVG(MAD) of the rows of a part (XD05 Data_Map AZ21) is MIN_MAD x factor.
 * GTOPAS creates the rows at each month end; the 202608 rows (31-Aug), the 202609 rows (10-Sep) and a correction of three
 * 202607 rows are newer than the XD04 watermark (01-AUG-26), so the NSP copy does not have them yet.
 */
export function seedActualDemand(): { surr: ActualDemandRow[]; nsp: ActualDemandRow[] } {
  const surr: ActualDemandRow[] = [];
  const nsp: ActualDemandRow[] = [];
  const watermark = fromOraDt(surrValue('RUNNING_DT', 'ACTUAL_DEMAND_RUNNING_DT', 'XD04'));
  const parts = ALL_SEED.filter((s) => s.per === CUR_PER);
  const r2 = (v: number) => Math.round(v * 100) / 100;
  let corrected = 0;
  parts.forEach((s, i) => {
    const own = [...new Set(s.dests.map((d) => d.destCode))];
    const codes = own.length ? own.slice(0, 3) : [DEST_CODES[i % DEST_CODES.length], ...(i % 2 ? [DEST_CODES[(i + 2) % DEST_CODES.length]] : [])];
    const weights = DEST_WEIGHTS[codes.length - 1];
    const rowAvg = s.minMad * MAD_FACTORS[i % MAD_FACTORS.length];
    DEMAND_MONTHS.forEach((ym, mi) => {
      // small month-to-month wave that cancels out over the seven months
      const wave = [0.04, -0.03, 0.02, -0.04, 0.03, -0.02, 0][mi];
      codes.forEach((cd, di) => {
        for (const [grp, share] of [['N', 0.85], ['S', 0.15]] as const) {
          const mad = r2(rowAvg * (1 + wave) * weights[di] * codes.length * share * 2);
          const row: ActualDemandRow = {
            GROUPING_BUYER_CD: cd.slice(0, 5), GROUPING_PD_CD: cd.slice(5), ORDER_TYPE_GROUP: grp, DEMAND_MONTH_YEAR: ym, PART_NO: s.p,
            MAD: mad, DAD: r2(mad / 20), EM_MS_FLAG: 'M', CREATED_BY: 'SYSTEM', CREATED_DT: monthEnd(ym), CHANGED_BY: null, CHANGED_DT: null,
          };
          surr.push(row);
          if (row.CREATED_DT <= watermark) nsp.push({ ...row, CREATED_BY: 'ActDemand.Sync', CREATED_DT: `${row.CREATED_DT.slice(0, 10)} 05:00:15` });
        }
      });
    });
  });
  // GTOPAS re-created three 202607 rows after the watermark (MAD corrected): XD04 updates them
  for (const row of surr) {
    if (corrected >= 3 || row.DEMAND_MONTH_YEAR !== DEMAND_MONTHS[4] || row.ORDER_TYPE_GROUP !== 'N') continue;
    if (!['04000081B0', '04009111B0', 'PART-011'].includes(row.PART_NO)) continue;
    const old = nsp.find((n) => n.PART_NO === row.PART_NO && n.DEMAND_MONTH_YEAR === row.DEMAND_MONTH_YEAR && n.ORDER_TYPE_GROUP === 'N' && n.GROUPING_BUYER_CD === row.GROUPING_BUYER_CD && n.GROUPING_PD_CD === row.GROUPING_PD_CD);
    if (old) old.MAD = r2(row.MAD * 0.9);
    row.CREATED_DT = '2026-08-31 02:40:00';
    corrected += 1;
  }
  return { surr, nsp };
}

const h0253 = (o: Partial<OrderControlRow> & Pick<OrderControlRow, 'CUSTOMER_ORDER_NO' | 'ORDER_DT' | 'DESTINATION_CD' | 'SHIPPING_PART_NO' | 'ORIGINAL_SHIPPING_QTY' | 'ORDER_STATUS' | 'INTF_UPDATE_DT'>): OrderControlRow => ({
  CUSTOMER_CD: `${o.DESTINATION_CD.slice(0, 5)}00`, ORDER_TIME: '083000', DETAILED_ITEM_NO: '0001', SERIAL_NO: '0000001',
  ORDER_STATUS_QTY: o.ORIGINAL_SHIPPING_QTY, HOLD_FLAG: null, PO_MAPPED_FLAG: null, UPD_STATUS: null,
  CREATE_DT: o.INTF_UPDATE_DT, CREATE_BY: 'GTOPAS', CHANGED_DT: null, CHANGED_BY: null, ...o,
});

/**
 * TB_R_H0253_ORDER_CONTROL_PRE: Surrounding (GTOPAS I/F H02-53) and NSP copies. Six lines were replicated by the last XD08
 * run (before the watermark 08-NOV-26 05:00:15 AM); after it GTOPAS sent new status-7 lines, a cancel (2) and a receipt (6)
 * of replicated lines, a replicated line re-sent with status 7, a cancel of a line NSP never saw, and a status-4 line that
 * the status list filters out.
 */
export function seedOrderControl(): { surr: OrderControlRow[]; nsp: OrderControlRow[] } {
  const old: OrderControlRow[] = [
    h0253({ CUSTOMER_ORDER_NO: 'A7501272', ORDER_DT: '2026-11-04', DESTINATION_CD: '9718264', SHIPPING_PART_NO: '04000081B0', ORIGINAL_SHIPPING_QTY: 60, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-05 22:10:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501275', ORDER_DT: '2026-11-05', DESTINATION_CD: '9718264', SHIPPING_PART_NO: '04000081B0', ORIGINAL_SHIPPING_QTY: 30, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-06 22:10:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501286', ORDER_DT: '2026-11-04', DESTINATION_CD: '9811110', SHIPPING_PART_NO: '04009111B0', ORIGINAL_SHIPPING_QTY: 36, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-05 22:12:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501290', ORDER_DT: '2026-11-06', DESTINATION_CD: '9715310', SHIPPING_PART_NO: '0400312DB0', ORIGINAL_SHIPPING_QTY: 20, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-07 22:15:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501291', ORDER_DT: '2026-11-06', DESTINATION_CD: '9722D10', SHIPPING_PART_NO: '04003064BZ', ORIGINAL_SHIPPING_QTY: 80, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-07 22:15:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501293', ORDER_DT: '2026-11-07', DESTINATION_CD: '9715310', SHIPPING_PART_NO: '04111B1A00', ORIGINAL_SHIPPING_QTY: 40, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-07 22:20:00' }),
  ];
  const nsp = old.map((r) => ({ ...r, CREATE_DT: '2026-11-08 05:00:15', CREATE_BY: 'OrderCtrl.Sync', CHANGED_DT: '2026-11-08 05:00:15', CHANGED_BY: 'OrderCtrl.Sync' }));
  nsp[0].PO_MAPPED_FLAG = 'Y';
  const changed = (r: OrderControlRow, status: string, at: string): OrderControlRow => ({ ...r, ORDER_STATUS: status, ORDER_STATUS_QTY: status === '2' ? 0 : r.ORIGINAL_SHIPPING_QTY, INTF_UPDATE_DT: at });
  const surr: OrderControlRow[] = [
    ...old.slice(0, 1),
    changed(old[1], '2', '2026-11-09 22:05:00'),
    changed(old[2], '6', '2026-11-09 22:06:00'),
    // re-sent with status 7 (quantity corrected): the key exists, the DR inserts it (status not 2 / 6)
    { ...old[3], ORIGINAL_SHIPPING_QTY: 25, ORDER_STATUS_QTY: 25, INTF_UPDATE_DT: '2026-11-10 22:20:00' },
    ...old.slice(4),
    h0253({ CUSTOMER_ORDER_NO: 'A7501301', ORDER_DT: '2026-11-09', DESTINATION_CD: '9718264', SHIPPING_PART_NO: '04000081B0', ORIGINAL_SHIPPING_QTY: 90, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-09 22:10:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501302', ORDER_DT: '2026-11-09', DESTINATION_CD: '9811110', SHIPPING_PART_NO: '04009111B0', ORIGINAL_SHIPPING_QTY: 18, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-09 22:10:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501302', ORDER_DT: '2026-11-09', DESTINATION_CD: '9811110', SHIPPING_PART_NO: '04009111B0', DETAILED_ITEM_NO: '0002', SERIAL_NO: '0000002', ORIGINAL_SHIPPING_QTY: 18, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-09 22:10:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501305', ORDER_DT: '2026-11-10', DESTINATION_CD: '9715310', SHIPPING_PART_NO: '0400312DB0', ORIGINAL_SHIPPING_QTY: 30, ORDER_STATUS: '7', INTF_UPDATE_DT: '2026-11-10 22:12:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501306', ORDER_DT: '2026-11-10', DESTINATION_CD: '9722D10', SHIPPING_PART_NO: '04003064BZ', ORIGINAL_SHIPPING_QTY: 40, ORDER_STATUS: '2', ORDER_STATUS_QTY: 0, INTF_UPDATE_DT: '2026-11-10 22:14:00' }),
    h0253({ CUSTOMER_ORDER_NO: 'A7501308', ORDER_DT: '2026-11-10', DESTINATION_CD: '9715310', SHIPPING_PART_NO: '04111B1A00', ORIGINAL_SHIPPING_QTY: 20, ORDER_STATUS: '4', INTF_UPDATE_DT: '2026-11-10 22:15:00' }),
  ];
  return { surr, nsp };
}
