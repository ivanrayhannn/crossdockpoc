/* ASN Cross Dock chain (XD08 replicate -> XD09 mapping -> XD10 ASN Creation -> XD11 Change Order Number): the tables of the
   DR on the final ERD names, kept in the browser (asnStore.ts). Column names follow erd_final.json for TB_R_INSTRUCTION_H / _D
   and TB_R_H0253_ORDER_CONTROL_PRE; the existing NSP tables (PRA daily order, daily order, case label pool, driver data,
   TB_M_SYSTEM) use the DR column names. Dates are ISO 'YYYY-MM-DD'; audit stamps 'YYYY-MM-DD HH:MM:SS'. */

const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

function pad(n: number): string {
  return String(n).padStart(2, '0');
}
export function isoOf(d: Date): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}
/** System date of the prototype (the real date of the browser). */
export const TODAY = isoOf(new Date());
export function addDays(iso: string, n: number): string {
  const [y, m, d] = iso.split('-').map(Number);
  return isoOf(new Date(y, m - 1, d + n));
}
export function niceDate(iso: string | null): string {
  if (!iso) return '—';
  const [y, m, d] = iso.split('-');
  return `${d}-${MON[Number(m) - 1]}-${y}`;
}
/** SystemDate as stored in the audit columns. */
export function stamp(d = new Date()): string {
  return `${isoOf(d)} ${d.toTimeString().slice(0, 8)}`;
}

/** One TB_R_LOG_D line of a batch run (Message No of the DR Logging_Message). */
export interface BatchLine {
  type: 'Info' | 'Error';
  no: string;
  text: string;
}

/* ---- TB_M_SYSTEM rows of the chain (one structure, D2) ---- */

export interface SystemRow {
  SYSTEM_TYPE: string;
  SYSTEM_CD: string;
  SYSTEM_VALUE: string;
}
/** CONVERT_MONTH: the one-character month of the ASN No (Jan..Sep = 1..9, Oct = A, Nov = B, Dec = C; the DR leaves it undefined). */
const CONVERT_MONTH = ['1', '2', '3', '4', '5', '6', '7', '8', '9', 'A', 'B', 'C'];
export const SYSTEM: SystemRow[] = [
  // XD10 TB_M_SYSTEM!A3-C5 (SYSTEM_TYPE 'SUBMIT_ASN_STS', Item_Desc BZ15)
  { SYSTEM_TYPE: 'SUBMIT_ASN_STS', SYSTEM_CD: '0', SYSTEM_VALUE: 'Not Yet Ready' },
  { SYSTEM_TYPE: 'SUBMIT_ASN_STS', SYSTEM_CD: '1', SYSTEM_VALUE: 'Ready' },
  { SYSTEM_TYPE: 'SUBMIT_ASN_STS', SYSTEM_CD: '2', SYSTEM_VALUE: 'Partial Ready' },
  // HOLD_STS: Hold writes '1', Un-Hold / not held is Null (XD10 D1 / XD11 D1); shown as '1 - Yes' / '2 - No' (holdLabel)
  { SYSTEM_TYPE: 'HOLD_STS', SYSTEM_CD: '1', SYSTEM_VALUE: 'Yes' },
  { SYSTEM_TYPE: 'HOLD_STS', SYSTEM_CD: '2', SYSTEM_VALUE: 'No' },
  // PO Status of the expand (DS_ASN_Creation O73-O78 'Ready' / 'Not Ready'; the DR defines no code)
  { SYSTEM_TYPE: 'PO_STS', SYSTEM_CD: '0', SYSTEM_VALUE: 'Not Ready' },
  { SYSTEM_TYPE: 'PO_STS', SYSTEM_CD: '1', SYSTEM_VALUE: 'Ready' },
  // XD11 TB_M_SYSTEM!A3-C4 (SYSTEM_CD empty in the DR; '1' is the value XD11 Data_Map AZ19 writes)
  { SYSTEM_TYPE: 'CANCEL_MAPPED_FLAG', SYSTEM_CD: '1', SYSTEM_VALUE: 'Already Change' },
  { SYSTEM_TYPE: 'CANCEL_MAPPED_FLAG', SYSTEM_CD: '0', SYSTEM_VALUE: 'Not yet Change' },
  ...CONVERT_MONTH.map((v, i) => ({ SYSTEM_TYPE: 'CONVERT_MONTH', SYSTEM_CD: pad(i + 1), SYSTEM_VALUE: v })),
];
export function sysRows(type: string): SystemRow[] {
  return SYSTEM.filter((r) => r.SYSTEM_TYPE === type);
}
/** 'SYSTEM_CD - SYSTEM_VALUE' (TB_M_SYSTEM!J3); '-' for a null code. */
export function sysLabel(type: string, cd: string | null): string {
  if (cd === null || cd === '') return '-';
  const r = SYSTEM.find((x) => x.SYSTEM_TYPE === type && x.SYSTEM_CD === cd);
  return r ? `${r.SYSTEM_CD} - ${r.SYSTEM_VALUE}` : cd;
}
/** HOLD_STS of the stored row, '1' held. A legacy 'Y' (value used before XD10 D1) is read as '1'. */
export function isHeld(cd: string | null | undefined): boolean {
  return cd === '1' || cd === 'Y';
}
/** Hold display: '1 - Yes' when held, '2 - No' otherwise (Null in the table). */
export function holdLabel(cd: string | null | undefined): string {
  return sysLabel('HOLD_STS', isHeld(cd) ? '1' : '2');
}
/** SYSTEM_VALUE of a code ('' when unknown). */
export function sysValue(type: string, cd: string | null): string {
  return SYSTEM.find((x) => x.SYSTEM_TYPE === type && x.SYSTEM_CD === cd)?.SYSTEM_VALUE ?? '';
}
export function convertMonth(iso: string): string {
  return SYSTEM.find((r) => r.SYSTEM_TYPE === 'CONVERT_MONTH' && r.SYSTEM_CD === iso.slice(5, 7))?.SYSTEM_VALUE ?? '?';
}

/* ---- login users of the prototype (Param.UserLogin / Param.CompanyCodeUserLogin) ---- */

export interface Login {
  company: string;
  user: string;
  label: string;
}
export const LOGINS: Login[] = [
  { company: '1000', user: 'Ali R', label: 'TMMIN (1000)' },
  { company: '5011', user: 'Supplier 5011', label: 'Supplier 5011-1' },
  { company: '5238', user: 'Supplier 5238', label: 'Sub Supplier 5238-3' },
];

/* ---- row types (column names of the ERD / DR) ---- */

/** TB_R_H0253_ORDER_CONTROL_PRE (replicated by XD08), the columns the chain uses. */
export interface H0253Row {
  CUSTOMER_CD: string;
  CUSTOMER_ORDER_NO: string;
  ORDER_DT: string;
  ORDER_TIME: string;
  DESTINATION_CD: string;
  DETAILED_ITEM_NO: string;
  SHIPPING_PART_NO: string;
  SERIAL_NO: string;
  ORDER_STATUS_QTY: number;
  ORDER_STATUS: string;
  HOLD_FLAG: string | null;
  PO_MAPPED_FLAG: string | null;
  UPD_STATUS: string | null;
  /** XD11 DB!G50 (not in the ERD): '1' when the cancelled line got its replacement (XD11 Data_Map AO30). */
  CANCEL_MAPPED_FLAG: string | null;
  CREATE_BY: string;
  CREATE_DT: string;
  CHANGED_BY: string | null;
  CHANGED_DT: string | null;
}

/** TB_R_PRA_DAILY_ORDER_MANIFEST (existing NSP), one PO manifest of the supplier; CROSS_DOCK_FLAG 'X' = cross-dock PO. */
export interface PraManifest {
  MANIFEST_NO: string;
  PO_NO: string;
  PO_DT: string;
  SUPPLIER_CD: string;
  SUPPLIER_PLANT: string;
  SUB_SUPP_CD: string | null;
  SUB_SUPP_PLANT: string | null;
  SUPPLIER_NAME: string;
  ORDER_TYPE: string;
  DOCK_CD: string;
  DEPOT_CD: string;
  DELIVERY_DT: string;
  SUB_ROUTE_CD: string;
  SUB_ROUTE_SEQ: string;
  CROSS_DOCK_FLAG: string;
  MANIFEST_LAST_SEQ: string;
  TOTAL_QTY: number;
  TOTAL_QTY_DELIVERY: number;
  TOTAL_QTY_REMAIN: number;
}

/** TB_R_PRA_DAILY_ORDER_PART (existing NSP), one part line of the PO manifest. */
export interface PraPart {
  MANIFEST_NO: string;
  MANIFEST_ITEM: string;
  PO_NO: string;
  PO_ITEM: string;
  PART_NO: string;
  PART_NAME: string;
  ORDER_QTY: number;
  DELIVERY_QTY: number;
  REMAIN_QTY: number;
  DELIVERY_DT: string;
  QTY_PER_CONTAINER: number;
  KANBAN_NO: string;
}

/** Part master of the chain: TB_M_PART_CANDIDATE.PCS_CASE (D.2 of XD09) and the CROSS_DOCK_FLAG of the part. */
export interface PartMaster {
  PART_NO: string;
  PART_NAME: string;
  PCS_CASE: number;
  CROSS_DOCK_FLAG: string;
}

/** TB_R_CASE_LABEL_LAST_SEQ as the DR uses it: a pool of labels, CASE_NO = SUPPLIER_CD + SUPPLIER_PLANT + INITIAL_PALETIZE_CD + CASE_LABEL_LAST_SEQ. */
export interface CaseLabel {
  SUPPLIER_CD: string;
  SUPPLIER_PLANT: string;
  INITIAL_PALETIZE_CD: string;
  CASE_LABEL_LAST_SEQ: string;
  USED_FLAG: string | null;
  /** The full ASN No that used the label (XD10 Submit). */
  ASN_LAST_SEQ: string | null;
  CREATED_BY: string;
}
export function caseNoOf(l: CaseLabel): string {
  return `${l.SUPPLIER_CD}${l.SUPPLIER_PLANT}${l.INITIAL_PALETIZE_CD}${l.CASE_LABEL_LAST_SEQ}`;
}

/** TB_R_INSTRUCTION_H (ERD): one row per Customer Order Date + Part + Supplier / Plant, written by XD09. */
export interface InstrH {
  ORDER_DT: string;
  SHIPPING_PART_NO: string;
  SUPPLIER_CD: string;
  SUPPLIER_PLANT: string;
  ORDER_STATUS_QTY: number;
  SUB_SUPP_CD: string | null;
  SUB_SUPP_PLANT: string | null;
  CASE: number;
  DELIVERY_DATE: string;
  SUB_ROUTE_CD: string;
  SUB_ROUTE_SEQ: string;
  SUBMIT_ASN_STS: string;
  /** '1' by [Hold Part], Null by Un-Hold (XD10 D1); Null when inserted by XD09. */
  HOLD_STS: string | null;
  /** In the DR table (XD09 Design_DB H17) but written by no DR function. */
  ALREADY_SUBMIT_STS: string | null;
  CREATED_BY: string;
  CREATED_DT: string;
  CHANGED_BY: string | null;
  CHANGED_DT: string | null;
}

/** TB_R_INSTRUCTION_D (ERD): one row per piece (SEQ_NO) of a customer order line; CUSTOMER_CD / ORDER_TIME are the ERD's
 * tool-added FK columns TB_R_H0253_ORDER_CONTROL_PRECUSTOMER_CD / ...PREORDER_TIME. */
export interface InstrD {
  ORDER_DT: string;
  SHIPPING_PART_NO: string;
  SUPPLIER_CD: string;
  SUPPLIER_PLANT: string;
  CUSTOMER_ORDER_NO: string;
  DESTINATION_CD: string;
  DETAILED_ITEM_NO: string;
  SERIAL_NO: string;
  SEQ_NO: string;
  CUSTOMER_CD: string;
  ORDER_TIME: string;
  SUB_SUPP_CD: string | null;
  SUB_SUPP_PLANT: string | null;
  ORDER_STATUS_QTY: number;
  PO_NO: string | null;
  PO_ITEM: string | null;
  MANIFEST_NO: string | null;
  MANIFEST_ITEM: string | null;
  PO_QTY: number;
  REMAINING_QTY: number;
  CASE_NO: string | null;
  PO_STS: string;
  /** '1' by [Hold Case], Null by Un-Hold (XD10 D1); Null when inserted by XD09. */
  HOLD_STS: string | null;
  /** '1' written by XD10 [Submit ASN] (XD10 Data_Map AO165; not in the ERD / DR DB of _D). */
  SUBMIT_ASN_STS: string | null;
  /** Read as the submitted marker by XD09 (BT50, BY99), XD10 Search (X31) and XD11 Search (AC21); set with SUBMIT_ASN_STS. */
  ALREADY_SUBMIT_STS: string | null;
  ASN_NO: string | null;
  SUB_MANIFEST_NO: string | null;
  ORDER_DT_REPLACEMENT: string | null;
  CUSTOMER_ORDER_NO_REPLACEMENT: string | null;
  DESTINATION_CD_REPLACEMENT: string | null;
  DETAILED_ITEM_NO_REPLACEMENT: string | null;
  SERIAL_NO_REPLACEMENT: string | null;
  ORDER_STATUS_QTY_REPLACEMENT: number | null;
  /** XD11 Status (Item_Desc B33, Data_Map AO19): '1' Already Change (DR name; the ERD has REPLACEMENT_STS). */
  CANCEL_MAPPED_FLAG: string | null;
  CREATED_BY: string;
  CREATED_DT: string;
  CHANGED_BY: string | null;
  CHANGED_DT: string | null;
}

/** TB_R_DAILY_ORDER_MANIFEST (existing ASN manifest), the columns XD10 Submit fills; one row per SUB_MANIFEST_NO. */
export interface AsnManifest {
  SUB_MANIFEST_NO: string;
  MANIFEST_NO: string;
  ASN_NO: string;
  INVOICE_NO: string;
  DEPOT_CD: string;
  SUPPLIER_CD: string;
  SUPPLIER_PLANT: string;
  SUB_SUPP_CD: string | null;
  SUB_SUPP_PLANT: string | null;
  SUPPLIER_NAME: string;
  PO_NO: string;
  PO_DATE: string;
  ASN_DATE: string;
  ORDER_TYPE: string;
  CROSS_DOCK_FLAG: string;
  DOCK_CD: string;
  TOTAL_ITEM: number;
  TOTAL_QTY: number;
  DELIVERY_DT_ORI: string;
  DELIVERY_DT_ADJUST: string;
  SHIPPING_DT: string;
  SUB_ROUTE_CD: string;
  SUB_ROUTE_SEQ: string;
  SUB_ROUTE_DT: string;
  FTP_FLAG: string;
  STATUS: string;
  SEND_ASN_FLAG: string;
  MANIFEST_LAST_SEQ: string;
  CASE_DELIVERED: number;
  ITEM_DELIVERED: number;
  QTY_DELIVERED: number;
  CREATED_BY: string;
  CREATED_DT: string;
}

/** TB_R_DAILY_ORDER_PART (existing ASN part), PK SUB_MANIFEST_NO + MANIFEST_NO + MANIFEST_ITEM + CASE_NO. */
export interface AsnPart {
  SUB_MANIFEST_NO: string;
  SUB_MANIFEST_ITEM: string;
  MANIFEST_NO: string;
  MANIFEST_ITEM: string;
  CASE_NO: string;
  PO_NO: string;
  PO_ITEM: string;
  ASN_NO: string;
  ASN_DATE: string;
  PART_NO: string;
  PART_NAME: string;
  PO_QTY: number;
  DELIVERY_QTY: number;
  QTY_PER_CONTAINER: number;
  DELIVERY_DT_ORI: string;
  DELIVERY_DT_ADJUST: string;
  KANBAN_NO: string;
  PART_BARCODE: string;
  RECEIVE_PLANT_NAME: string;
  MOD_DST_CD: string;
  STATUS: string;
  CREATED_BY: string;
  CREATED_DT: string;
}

/** TB_M_H0125_DESTINATION (XD13) with the customer of the destination. */
export interface Destination {
  DESTINATION_CD: string;
  CUSTOMER_CD: string;
  DESTINATION_NAME_ENG: string;
}

/** TB_R_DRIVER_DATA (existing): the rit cycles (RUN_SEQ) of a route (RTEGRPCD). */
export interface DriverData {
  RTEGRPCD: string;
  RUN_SEQ: number;
}

/** All tables of the chain. */
export interface Db {
  h0253: H0253Row[];
  praManifest: PraManifest[];
  praPart: PraPart[];
  partMaster: PartMaster[];
  labels: CaseLabel[];
  instrH: InstrH[];
  instrD: InstrD[];
  asnManifest: AsnManifest[];
  asnPart: AsnPart[];
  destinations: Destination[];
  driverData: DriverData[];
}

/* ---- keys and small helpers ---- */

export function hKey(r: { ORDER_DT: string; SHIPPING_PART_NO: string; SUPPLIER_CD: string; SUPPLIER_PLANT: string }): string {
  return [r.ORDER_DT, r.SHIPPING_PART_NO, r.SUPPLIER_CD, r.SUPPLIER_PLANT].join('|');
}
/** Customer order line key = PK of TB_R_H0253_ORDER_CONTROL_PRE (8 columns). */
export function lineKey(r: { CUSTOMER_CD: string; CUSTOMER_ORDER_NO: string; ORDER_DT: string; ORDER_TIME: string; DESTINATION_CD: string; DETAILED_ITEM_NO: string; SHIPPING_PART_NO: string; SERIAL_NO: string }): string {
  return [r.CUSTOMER_CD, r.CUSTOMER_ORDER_NO, r.ORDER_DT, r.ORDER_TIME, r.DESTINATION_CD, r.DETAILED_ITEM_NO, r.SHIPPING_PART_NO, r.SERIAL_NO].join('|');
}
export function hOf(db: Db, d: InstrD): InstrH | undefined {
  return db.instrH.find((h) => hKey(h) === hKey(d));
}
export function supplierLabel(cd: string | null, plant: string | null): string {
  return cd ? `${cd}-${plant ?? ''}` : '-';
}
export function destName(db: Db, cd: string): string {
  return db.destinations.find((x) => x.DESTINATION_CD === cd)?.DESTINATION_NAME_ENG ?? '';
}
export function pcsCaseOf(db: Db, partNo: string): number {
  return db.partMaster.find((p) => p.PART_NO === partNo)?.PCS_CASE ?? 1;
}

/* ---- seed (relative to the system date so that the default Search finds rows) ---- */

const T = TODAY;
const D = (n: number) => addDays(T, -n);

const DESTS: Destination[] = [
  { DESTINATION_CD: '9790110', CUSTOMER_CD: '9790100', DESTINATION_NAME_ENG: 'TOYOTA MOTOR CORPORATION' },
  { DESTINATION_CD: '9104051', CUSTOMER_CD: '9104050', DESTINATION_NAME_ENG: 'TOYOTA MOTOR SALES USA' },
  { DESTINATION_CD: '9722D88', CUSTOMER_CD: '9722D80', DESTINATION_NAME_ENG: 'TOYOTA MOTOR ASIA PACIFIC' },
  { DESTINATION_CD: '9715310', CUSTOMER_CD: '9715300', DESTINATION_NAME_ENG: 'TOYOTA MOTOR KOREA' },
];
const custOf = (dest: string) => DESTS.find((d) => d.DESTINATION_CD === dest)?.CUSTOMER_CD ?? '';

type Raw = [orderDt: string, partNo: string, dest: string, orderNo: string, item: string, qty: number, serial?: string, upd?: string];
function h0253(rows: Raw[]): H0253Row[] {
  return rows.map(([ORDER_DT, SHIPPING_PART_NO, DESTINATION_CD, CUSTOMER_ORDER_NO, DETAILED_ITEM_NO, qty, serial, upd]) => ({
    CUSTOMER_CD: custOf(DESTINATION_CD), CUSTOMER_ORDER_NO, ORDER_DT, ORDER_TIME: '080000', DESTINATION_CD, DETAILED_ITEM_NO, SHIPPING_PART_NO,
    SERIAL_NO: serial ?? '0000001', ORDER_STATUS_QTY: qty, ORDER_STATUS: '7', HOLD_FLAG: null, PO_MAPPED_FLAG: null, UPD_STATUS: upd ?? null, CANCEL_MAPPED_FLAG: null,
    CREATE_BY: 'OrderCtrl.Sync', CREATE_DT: `${addDays(ORDER_DT, 1)} 03:30:00`, CHANGED_BY: null, CHANGED_DT: null,
  }));
}

export type RawPo = [manifest: string, po: string, poDt: string, supplier: string, sub: string | null, part: string, qty: number, deliveryDt: string, xdock: string, route: string, rit: string];
/** PRA manifest + part rows of cross-dock / regular POs (one part line per manifest). */
export function pra(rows: RawPo[]): { m: PraManifest[]; p: PraPart[] } {
  const m: PraManifest[] = [];
  const p: PraPart[] = [];
  rows.forEach(([MANIFEST_NO, PO_NO, PO_DT, sup, sub, PART_NO, qty, DELIVERY_DT, CROSS_DOCK_FLAG, SUB_ROUTE_CD, SUB_ROUTE_SEQ]) => {
    const [SUPPLIER_CD, SUPPLIER_PLANT] = sup.split('-');
    const [SUB_SUPP_CD, SUB_SUPP_PLANT] = sub ? sub.split('-') : [null, null];
    m.push({
      MANIFEST_NO, PO_NO, PO_DT, SUPPLIER_CD, SUPPLIER_PLANT, SUB_SUPP_CD, SUB_SUPP_PLANT, SUPPLIER_NAME: SUPPLIER_NAMES[sup] ?? sup, ORDER_TYPE: 'N',
      DOCK_CD: 'E1', DEPOT_CD: 'SP1', DELIVERY_DT, SUB_ROUTE_CD, SUB_ROUTE_SEQ, CROSS_DOCK_FLAG, MANIFEST_LAST_SEQ: 'A0',
      TOTAL_QTY: qty, TOTAL_QTY_DELIVERY: 0, TOTAL_QTY_REMAIN: qty,
    });
    const part = PART_MASTER.find((x) => x.PART_NO === PART_NO);
    p.push({
      MANIFEST_NO, MANIFEST_ITEM: '0001', PO_NO, PO_ITEM: '0010', PART_NO, PART_NAME: part?.PART_NAME ?? PART_NO, ORDER_QTY: qty, DELIVERY_QTY: 0, REMAIN_QTY: qty,
      DELIVERY_DT, QTY_PER_CONTAINER: part?.PCS_CASE ?? 1, KANBAN_NO: `K${PART_NO.slice(0, 6)}`,
    });
  });
  return { m, p };
}

const SUPPLIER_NAMES: Record<string, string> = { '5011-1': 'PT SINAR KOMPONEN INDONESIA', '0005-X': 'PT TOYOTA AUTO BODY', '5238-3': 'PT MITRA LOGAM PRESISI' };

const PART_MASTER: PartMaster[] = [
  { PART_NO: '312500K205', PART_NAME: 'CLUTCH DISC ASSY', PCS_CASE: 2, CROSS_DOCK_FLAG: 'X' },
  { PART_NO: '52119BZV60', PART_NAME: 'COVER, FRONT BUMPER', PCS_CASE: 2, CROSS_DOCK_FLAG: 'X' },
  { PART_NO: '90915YZZD4', PART_NAME: 'FILTER SUB-ASSY, OIL', PCS_CASE: 4, CROSS_DOCK_FLAG: 'X' },
  { PART_NO: '17177B0030', PART_NAME: 'GASKET, INTAKE MANIFOLD', PCS_CASE: 10, CROSS_DOCK_FLAG: '' },
];

/** Pre-generated label pool per supplier + plant (INITIAL_PALETIZE_CD 'X'), two-character sequences like the DR samples (2N, B9, DZ, EA ...). */
function labelPool(sup: string, seqs: string[]): CaseLabel[] {
  const [SUPPLIER_CD, SUPPLIER_PLANT] = sup.split('-');
  return seqs.map((s) => ({ SUPPLIER_CD, SUPPLIER_PLANT, INITIAL_PALETIZE_CD: 'X', CASE_LABEL_LAST_SEQ: s, USED_FLAG: null, ASN_LAST_SEQ: null, CREATED_BY: 'nsp.admin' }));
}
const SEQS_5011 = ['EY', 'F2', 'F4', 'F6', 'F8', 'FA', 'FC', 'FE', 'FG', 'FJ', 'FK', 'FM', 'FP', 'FR', 'FT', 'FV', 'FX', 'FZ', 'G1', 'G3', 'G5', 'G7', 'G9', 'GB'];
const SEQS_5238 = ['2N', 'B9', 'DZ', 'EA', 'EB', 'EJ', 'EK', 'EL', 'EM', 'EN', 'EP', 'ER', 'ES', 'ET', 'EU', 'EV', 'EW', 'EX'];

/** The base tables before any XD09 run: customer orders of the last days, the cross-dock POs of the suppliers, the label pool. */
export function seedBase(): Db {
  const { m, p } = pra([
    // part 312500K205 of supplier 5011-1: 18 pcs of PO against 34 pcs ordered (Ready / Partial Ready / Not Yet Ready units;
    // REMAIN_QTY >= order qty, a line is never split over two POs)
    ['3X26W495', 'A7501272', D(2), '5011-1', null, '312500K205', 12, T, 'X', 'SD01', '1'],
    ['3X26W638', 'A7501275', D(1), '5011-1', null, '312500K205', 6, T, 'X', 'SD01', '1'],
    // part 52119BZV60 of supplier 0005-X with sub supplier 5238-3 (labels of the sub supplier, K73)
    ['3X26WA67', 'A7501286', D(5), '0005-X', '5238-3', '52119BZV60', 6, D(4), 'X', 'SD03', '1'],
    ['3X26WA70', 'A7501290', D(2), '0005-X', '5238-3', '52119BZV60', 20, T, 'X', 'SD03', '2'],
    // part 90915YZZD4: PO delivered tomorrow (Delivery Date criterion)
    ['3X26WB10', 'A7501301', D(1), '5011-1', null, '90915YZZD4', 4, addDays(T, 1), 'X', 'SD01', '2'],
    // regular (non cross-dock) PO: never mapped by XD09
    ['3X26WB01', 'A7501299', D(1), '5011-1', null, '17177B0030', 20, T, '', 'SD01', '1'],
  ]);
  return {
    h0253: h0253([
      // 52119BZV60: the unit of D-5 is submitted on D-4 (start ASN); S1036011 is cancelled afterwards (UPD_STATUS 2 by XD08)
      [D(5), '52119BZV60', '9790110', 'S1036011', '0001', 4],
      [D(5), '52119BZV60', '9790110', 'S1036012', '0001', 2],
      // candidates of XD11: received in GTOPAS (UPD_STATUS 6), mapped, their cases held by TMMIN (HOLD_STS '1')
      [D(2), '52119BZV60', '9790110', 'S1036097', '0001', 4],
      [D(2), '52119BZV60', '9790110', 'S1036098', '0001', 2, '5000001'],
      [D(2), '52119BZV60', '9790110', 'S1036026', '0001', 8],
      [D(1), '52119BZV60', '9104051', 'OS633359', '0001', 2],
      [D(1), '52119BZV60', '9722D88', 'ID1H6180', '0002', 4],
      // 312500K205
      [D(3), '312500K205', '9790110', 'S1036021', '0001', 2],
      [D(3), '312500K205', '9790110', 'S1036022', '0001', 4],
      [D(3), '312500K205', '9722D88', 'ID1H6144', '0006', 1],
      [D(3), '312500K205', '9722D88', 'ID1H6171', '0010', 3],
      [D(2), '312500K205', '9790110', 'S1036023', '0001', 4],
      [D(2), '312500K205', '9104051', 'OS633334', '0001', 6],
      [D(1), '312500K205', '9790110', 'S1036030', '0001', 8],
      [D(1), '312500K205', '9790110', 'S1036031', '0001', 4],
      [D(1), '312500K205', '9790110', 'S1036032', '0001', 2, '5000001'],
      // 90915YZZD4 and the regular part
      [D(1), '90915YZZD4', '9715310', 'S2036001', '0001', 4],
      [D(1), '17177B0030', '9715310', 'S2036002', '0001', 10],
    ]),
    praManifest: m,
    praPart: p,
    partMaster: PART_MASTER,
    labels: [...labelPool('5011-1', SEQS_5011), ...labelPool('5238-3', SEQS_5238)],
    instrH: [],
    instrD: [],
    asnManifest: [],
    asnPart: [],
    destinations: DESTS,
    driverData: [{ RTEGRPCD: 'SD01', RUN_SEQ: 1 }, { RTEGRPCD: 'SD01', RUN_SEQ: 2 }, { RTEGRPCD: 'SD03', RUN_SEQ: 1 }, { RTEGRPCD: 'SD03', RUN_SEQ: 2 }],
  };
}
