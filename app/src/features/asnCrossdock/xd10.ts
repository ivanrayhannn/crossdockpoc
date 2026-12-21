/* XD10 ASN Cross Dock Creation (DR rev 0.1): the database side of the screen, pure (tables in, tables out).
   Search (Operation_Desc X21-X31), Hold Part / Hold Case (AE43-AQ60), Create ASN (X62-Y65: summary only, nothing
   reserved; hold check of XD10 D3), Submit ASN (AE68-AE72 check, Data_Map AX10-CQ182 writes), Generate Case Label (AE81-AN91).
   Column names: ERD for TB_R_INSTRUCTION_*, DR for the NSP tables and for the columns the ERD does not have. */

import { caseNoOf, convertMonth, hKey, isHeld, lineKey, niceDate, stamp, type AsnManifest, type AsnPart, type Db, type InstrD, type InstrH, type Login } from './data';

/** Display_Message texts of XD10 (Param.* replaced by the caller). */
export const XD10_MSG = {
  noSelect: 'Please select at least 1 record data!',
  holdPart: (orderDt: string, partNo: string) => `Are you sure to hold Order Date ${orderDt} and Part No ${partNo}`,
  unHoldPart: (orderDt: string, partNo: string) => `Are you sure to un-hold Order Date ${orderDt} and Part No ${partNo}`,
  holdCase: (caseNo: string) => `Are you sure to hold Case No ${caseNo}`,
  unHoldCase: (caseNo: string) => `Are you sure to un-hold Case No ${caseNo}`,
  saved: 'Data is saved.',
  remap: 'Are you sure to re-map customer orders and PO?',
  remapRunning: 'Re-Map is already running.',
  createAsn: 'Are you sure to create ASN?',
  labelUsed: (caseNo: string, asnNo: string) => `Case Label ${caseNo} still used on ASN No ${asnNo}. Please Generate New Case Label!`,
  submit: (caseNos: string, poNos: string) => `Are you sure to submit ASN No from Case No ${caseNos} and PO No ${poNos}?`,
  noLabel: 'Case No not available for create ASN Please contact TMMIN team',
  labelOk: 'Case Lable Already update and available',
  noData: 'MNSPSTD006E : No Data Found',
  fifo: (caseNo: string, orderDt: string, partNo: string) =>
    `Please select Case No ${caseNo} (Order Date ${orderDt}) of Part No ${partNo} first. Cases must be selected in order of oldest Customer Order Date, then smallest Case No.`,
  notReady: (orderDt: string, partNo: string) =>
    `Selected data on ${orderDt} for Part No ${partNo} is not Ready. Only Ready or Partial data can be created as ASN.`,
  noAsnRows: 'Selected data has no case with PO available for create ASN.',
  /** M12 (XD10 D3): a selected case belongs to a held unit ([Hold Part]). */
  partOnHold: (partNo: string, orderDt: string) => `Part No ${partNo} Order Date ${orderDt} is on hold. Please select other records.`,
  /** Not in the brief (2.5 has no message for a held case): a selected case has a not-submitted row held by [Hold Case]. */
  caseOnHold: (caseNo: string) => `Case No ${caseNo} is on hold. Please select other records.`,
  /** User decision (not in the DR): a not-submitted row of a PO of the selection is held, so the Order No mapping of
   * the other cases of that PO is no longer valid until [Re-Map] runs (else D+1 needs XD11 Change Order No). */
  poOnHold: (poNos: string) => `Re-Map has not been run for PO No ${poNos}. Please run Re-Map first.`,
  /** M14 (XD10 A14): recheck at submit found a row submitted, held or without PO, or a held unit. */
  changed: 'Some orders have changed. Please search and create the ASN again.',
} as const;

export interface Xd10Query {
  deliveryDate: string;
  route: string;
  rits: string[];
  partNo: string;
  submitSts: string[];
}

/** The company filter of the login (X28-Y30): '1000' sees all, a supplier sees rows where it is supplier or sub supplier. */
export function visibleTo(login: Login, r: { SUPPLIER_CD: string; SUB_SUPP_CD: string | null }): boolean {
  return login.company === '1000' || r.SUPPLIER_CD === login.company || r.SUB_SUPP_CD === login.company;
}

/** [Search]: TB_R_INSTRUCTION_D rows with ALREADY_SUBMIT_STS <> '1' and the company filter, shown per
 * TB_R_INSTRUCTION_H (Order Date, Part No, Supplier: Y33), ordered by Order Date desc (Gen_Desc E17). */
export function searchUnits(db: Db, q: Xd10Query, login: Login): InstrH[] {
  const like = (v: string, p: string) => v.toLowerCase().includes(p.trim().toLowerCase());
  return db.instrH
    .filter((h) => (!q.deliveryDate || h.DELIVERY_DATE === q.deliveryDate) && like(h.SUB_ROUTE_CD, q.route) && (!q.rits.length || q.rits.includes(h.SUB_ROUTE_SEQ)) &&
      like(h.SHIPPING_PART_NO, q.partNo) && (!q.submitSts.length || q.submitSts.includes(h.SUBMIT_ASN_STS)) &&
      db.instrD.some((d) => hKey(d) === hKey(h) && d.ALREADY_SUBMIT_STS !== '1' && visibleTo(login, d)))
    .sort((a, b) => b.ORDER_DT.localeCompare(a.ORDER_DT) || a.SHIPPING_PART_NO.localeCompare(b.SHIPPING_PART_NO) || a.SUPPLIER_CD.localeCompare(b.SUPPLIER_CD));
}

/** Unsubmitted rows of a unit. */
export function openRowsOf(db: Db, h: InstrH): InstrD[] {
  return db.instrD.filter((d) => hKey(d) === hKey(h) && d.ALREADY_SUBMIT_STS !== '1');
}

/** Case QTY Readiness = COUNT(DISTINCT CASE_NO) of the unsubmitted rows (Item_Desc BZ25). */
export function readinessOf(db: Db, h: InstrH): number {
  return new Set(openRowsOf(db, h).map((d) => d.CASE_NO).filter(Boolean)).size;
}

/** One row of the expand grid: the pcs of one case (or of one line without PO) of a customer order line. */
export interface ExpandRow {
  key: string;
  caseNo: string | null;
  qty: number;
  remaining: number;
  destCd: string;
  custOrderNo: string;
  orderQty: number;
  poNo: string | null;
  poSts: string;
  holdSts: string | null;
}

/** Expand view (TMMIN B34-B44; supplier B48-B53 only rows with PO_NO and MANIFEST_NO, asSupplier). */
export function expandRowsOf(db: Db, h: InstrH, asSupplier: boolean): ExpandRow[] {
  const groups = new Map<string, InstrD[]>();
  for (const d of openRowsOf(db, h)) {
    if (asSupplier && !(d.PO_NO && d.MANIFEST_NO)) continue;
    const k = asSupplier ? `${d.CASE_NO}|${d.PO_NO}` : `${d.CASE_NO ?? '-'}|${d.PO_NO ?? '-'}|${lineKey(d)}`;
    groups.set(k, [...(groups.get(k) ?? []), d]);
  }
  return [...groups.entries()].map(([key, rows]) => ({
    key, caseNo: rows[0].CASE_NO, qty: rows.reduce((s, d) => s + d.PO_QTY, 0), remaining: rows.reduce((s, d) => s + d.REMAINING_QTY, 0),
    destCd: rows[0].DESTINATION_CD, custOrderNo: rows[0].CUSTOMER_ORDER_NO, orderQty: rows.reduce((s, d) => s + d.ORDER_STATUS_QTY, 0),
    poNo: rows[0].PO_NO, poSts: rows[0].PO_STS, holdSts: rows.some((d) => isHeld(d.HOLD_STS)) ? '1' : null,
  }));
}

/** Hold / Un-Hold / Re-Map are TMMIN only (XD10 2.1, 2.4.2): company '1000'. */
export function canHold(login: Login): boolean {
  return login.company === '1000';
}

/** [Hold Part] ('1') / [Un-Hold Part] (null): TB_R_INSTRUCTION_H.HOLD_STS (XD10 D1), key ORDER_DT + SHIPPING_PART_NO
 * (all suppliers of that date and part, 2.4.4). Nothing changes for a non-TMMIN login. */
export function setPartHold(db: Db, units: InstrH[], login: Login, sts: '1' | null): Db {
  if (!canHold(login)) return db;
  const keys = new Set(units.map((u) => `${u.ORDER_DT}|${u.SHIPPING_PART_NO}`));
  const at = stamp();
  return { ...db, instrH: db.instrH.map((h) => (keys.has(`${h.ORDER_DT}|${h.SHIPPING_PART_NO}`) ? { ...h, HOLD_STS: sts, CHANGED_BY: login.user, CHANGED_DT: at } : h)) };
}
export const holdPart = (db: Db, units: InstrH[], login: Login): Db => setPartHold(db, units, login, '1');
export const unHoldPart = (db: Db, units: InstrH[], login: Login): Db => setPartHold(db, units, login, null);

/** Key of [Hold Case] / [Un-Hold Case] (XD10 D2). */
export interface CaseOrderKey {
  caseNo: string;
  custOrderNo: string;
}
export const caseOrderKey = (k: CaseOrderKey): string => `${k.caseNo}|${k.custOrderNo}`;

/** [Hold Case] ('1') / [Un-Hold Case] (null): TB_R_INSTRUCTION_D.HOLD_STS (XD10 D1), key CASE_NO + CUSTOMER_ORDER_NO (D2),
 * not-submitted rows only (2.4.4): the pieces of another customer order in the same case stay as they are. */
export function setCaseHold(db: Db, keys: CaseOrderKey[], login: Login, sts: '1' | null): Db {
  if (!canHold(login)) return db;
  const ks = new Set(keys.map(caseOrderKey));
  const at = stamp();
  return {
    ...db,
    instrD: db.instrD.map((d) => (d.CASE_NO && d.ALREADY_SUBMIT_STS !== '1' && ks.has(caseOrderKey({ caseNo: d.CASE_NO, custOrderNo: d.CUSTOMER_ORDER_NO }))
      ? { ...d, HOLD_STS: sts, CHANGED_BY: login.user, CHANGED_DT: at } : d)),
  };
}
export const holdCase = (db: Db, keys: CaseOrderKey[], login: Login): Db => setCaseHold(db, keys, login, '1');
export const unHoldCase = (db: Db, keys: CaseOrderKey[], login: Login): Db => setCaseHold(db, keys, login, null);

/** Rows of the selected cases shown by [Create ASN] and submitted by [Submit ASN]: not yet submitted (SUBMIT_ASN_STS IS
 * NULL, Data_Map CQ169), with PO, not held and of a unit that is not held (XD10 2.4.7 'Pieces used', D3; a safeguard
 * behind holdOf). A piece without PO has no case (DS_ASN_Creation E76-E78). */
export function asnRowsOf(db: Db, caseNos: string[]): InstrD[] {
  const heldUnits = new Set(db.instrH.filter((h) => isHeld(h.HOLD_STS)).map(hKey));
  return db.instrD.filter((d) => d.CASE_NO && caseNos.includes(d.CASE_NO) && d.SUBMIT_ASN_STS === null && d.ALREADY_SUBMIT_STS !== '1' && d.PO_NO &&
    !isHeld(d.HOLD_STS) && !heldUnits.has(hKey(d)));
}

/** A hold that blocks [Create ASN] / [Submit ASN]: a held unit (M12, D3) or a held case (caseOnHold). */
export type HoldHit = { kind: 'part'; orderDt: string; partNo: string } | { kind: 'case'; caseNo: string };

/** [Create ASN] hold check (XD10 D3, 2.4.6 step 1), run after notReadyOf and before fifoBreach; [Submit ASN] runs it again
 * (A14). Part hold first: a ticked unit, or the unit of a not-submitted row of a selected case, with HOLD_STS '1'. Then case
 * hold: a selected case with a not-submitted row whose HOLD_STS is '1'. Cases that are not selected are not looked at
 * (fifoBreach skips them). */
export function holdOf(db: Db, unitKeys: string[], caseNos: string[]): HoldHit | null {
  const picked = new Set(caseNos);
  const open = db.instrD.filter((d) => d.CASE_NO && picked.has(d.CASE_NO) && d.ALREADY_SUBMIT_STS !== '1' && d.SUBMIT_ASN_STS === null);
  const keys = new Set([...unitKeys, ...open.map(hKey)]);
  const h = db.instrH
    .filter((x) => keys.has(hKey(x)) && isHeld(x.HOLD_STS))
    .sort((a, b) => a.ORDER_DT.localeCompare(b.ORDER_DT) || a.SHIPPING_PART_NO.localeCompare(b.SHIPPING_PART_NO))[0];
  if (h) return { kind: 'part', orderDt: h.ORDER_DT, partNo: h.SHIPPING_PART_NO };
  const c = open.filter((d) => isHeld(d.HOLD_STS)).map((d) => d.CASE_NO!).sort()[0];
  return c ? { kind: 'case', caseNo: c } : null;
}

/** [Create ASN] PO hold check (user decision, not in the DR), run after holdOf and before fifoBreach; [Submit ASN] runs it
 * again (A14). The PO_NO of the not-submitted rows of the selected cases; returns those (sorted) for which
 *   EXISTS (SELECT 1 FROM TB_R_INSTRUCTION_D WHERE ISNULL(PO_NO,'') <> '' AND HOLD_STS = '1' AND ALREADY_SUBMIT_STS <> '1'
 *           AND PO_NO IN (<PO_NO of the selection>))
 * whatever the position of the held case in the PO (top, middle or bottom). [Re-Map] clears PO_NO of the held rows, so
 * after it the check passes. Empty when nothing blocks. */
export function poHoldOf(db: Db, caseNos: string[]): string[] {
  const picked = new Set(caseNos);
  const pos = new Set(db.instrD.filter((d) => d.CASE_NO && picked.has(d.CASE_NO) && d.ALREADY_SUBMIT_STS !== '1' && d.SUBMIT_ASN_STS === null && d.PO_NO).map((d) => d.PO_NO!));
  return [...new Set(db.instrD.filter((d) => d.PO_NO && pos.has(d.PO_NO) && isHeld(d.HOLD_STS) && d.ALREADY_SUBMIT_STS !== '1').map((d) => d.PO_NO!))].sort();
}

/** Error text of a HoldHit. */
export function holdMessage(hit: HoldHit): string {
  return hit.kind === 'part' ? XD10_MSG.partOnHold(hit.partNo, hit.orderDt) : XD10_MSG.caseOnHold(hit.caseNo);
}

/** [Create ASN] status check (user decision, not in the DR): the first unit of the selection (ticked units, plus the
 * units of the ticked cases) whose SUBMIT_ASN_STS is not '1' Ready or '2' Partial Ready. Runs before fifoBreach. */
export function notReadyOf(db: Db, unitKeys: string[], caseNos: string[]): { orderDt: string; partNo: string } | null {
  const picked = new Set(caseNos);
  const keys = new Set([...unitKeys, ...db.instrD.filter((d) => d.CASE_NO && picked.has(d.CASE_NO) && d.ALREADY_SUBMIT_STS !== '1').map(hKey)]);
  const h = db.instrH
    .filter((x) => keys.has(hKey(x)) && !['1', '2'].includes(x.SUBMIT_ASN_STS))
    .sort((a, b) => a.ORDER_DT.localeCompare(b.ORDER_DT) || a.SHIPPING_PART_NO.localeCompare(b.SHIPPING_PART_NO))[0];
  return h ? { orderDt: niceDate(h.ORDER_DT), partNo: h.SHIPPING_PART_NO } : null;
}

/** A case that must be selected before the cases picked for [Create ASN] (user decision, not in the DR). */
export interface FifoBreach {
  caseNo: string;
  orderDt: string;
  partNo: string;
}

/** [Create ASN] order check (user decision, not in the DR): per Part No + supplier / sub supplier, the candidate cases are
 * the unsubmitted cases with PO of a unit whose SUBMIT_ASN_STS is '1' Ready or '2' Partial Ready, not held (no row with
 * HOLD_STS '1', unit not held by [Hold Part]); one case = one unit with its oldest ORDER_DT. Ordered by ORDER_DT asc then
 * CASE_NO asc, the selected candidates must be a prefix of that order: the first skipped candidate before the last selected
 * one is returned. Held, caseless and Not Yet Ready cases are skipped (they neither count nor block). */
export function fifoBreach(db: Db, caseNos: string[]): FifoBreach | null {
  const units = new Map(db.instrH.map((h) => [hKey(h), h]));
  const held = new Set(db.instrD.filter((d) => d.CASE_NO && isHeld(d.HOLD_STS)).map((d) => d.CASE_NO!));
  const scopes = new Map<string, Map<string, string>>(); // scope -> case -> oldest ORDER_DT
  for (const d of db.instrD) {
    if (!d.CASE_NO || !d.PO_NO || d.SUBMIT_ASN_STS !== null || d.ALREADY_SUBMIT_STS === '1' || held.has(d.CASE_NO)) continue;
    const h = units.get(hKey(d));
    if (!h || isHeld(h.HOLD_STS) || !['1', '2'].includes(h.SUBMIT_ASN_STS)) continue;
    const scope = [d.SHIPPING_PART_NO, d.SUPPLIER_CD, d.SUPPLIER_PLANT, d.SUB_SUPP_CD ?? '', d.SUB_SUPP_PLANT ?? ''].join('|');
    const cases = scopes.get(scope) ?? new Map<string, string>();
    const dt = cases.get(d.CASE_NO);
    if (!dt || d.ORDER_DT < dt) cases.set(d.CASE_NO, d.ORDER_DT);
    scopes.set(scope, cases);
  }
  const picked = new Set(caseNos);
  for (const [scope, cases] of scopes) {
    const order = [...cases.entries()].sort((a, b) => a[1].localeCompare(b[1]) || a[0].localeCompare(b[0]));
    const last = order.findLastIndex(([c]) => picked.has(c));
    const miss = order.slice(0, Math.max(last, 0)).find(([c]) => !picked.has(c));
    if (miss) return { caseNo: miss[0], orderDt: niceDate(miss[1]), partNo: scope.split('|')[0] };
  }
  return null;
}

/** Label row of a CASE_NO in the pool. */
export function labelOf(db: Db, caseNo: string) {
  return db.labels.find((l) => caseNoOf(l) === caseNo);
}

/** Submit pre-check (AE68-AE72): the first case whose label is USED_FLAG 1 with an ASN No. */
export function usedLabel(db: Db, caseNos: string[]): { caseNo: string; asnNo: string } | null {
  for (const c of caseNos) {
    const l = labelOf(db, c);
    if (l && l.USED_FLAG === '1' && l.ASN_LAST_SEQ) return { caseNo: c, asnNo: l.ASN_LAST_SEQ };
  }
  return null;
}

/** [Generate Case Label] (AE80-AN91): the case whose label is not available (Param.CaseNo of the Submit check, Gen_Desc
 * Q32 'Update case label if not available') gets a pool label with USED_FLAG and ASN_LAST_SEQ Null (AE83-AE84), of the
 * same supplier / plant and not on another row; TB_R_INSTRUCTION_D.CASE_NO updated by CASE_NO (AE87-AN89). Returns null
 * when no label is free (X85). */
export function generateCaseLabels(db: Db, caseNos: string[], user: string): { db: Db; changed: [string, string][] } | null {
  const taken = new Set(db.instrD.map((d) => d.CASE_NO).filter(Boolean) as string[]);
  const changed: [string, string][] = [];
  let instrD = db.instrD;
  for (const c of caseNos) {
    const l = labelOf(db, c);
    if (!(l && l.USED_FLAG === '1' && l.ASN_LAST_SEQ)) continue;
    const free = db.labels.find((x) => x.SUPPLIER_CD === l.SUPPLIER_CD && x.SUPPLIER_PLANT === l.SUPPLIER_PLANT && x.USED_FLAG === null && x.ASN_LAST_SEQ === null && !taken.has(caseNoOf(x)));
    if (!free) return null;
    const n = caseNoOf(free);
    taken.add(n);
    changed.push([c, n]);
    const at = stamp();
    instrD = instrD.map((d) => (d.CASE_NO === c && d.SUBMIT_ASN_STS === null ? { ...d, CASE_NO: n, CHANGED_BY: user, CHANGED_DT: at } : d));
  }
  return { db: { ...db, instrD }, changed };
}

/** ASN_NO = LEFT(supplier, 4) + RIGHT(plant, 1) + DD + M + YY + SEQNO (001) (Data_Map AZ21-AZ26 / AZ70-AZ75); the sub
 * supplier when it exists; DD / M / YY of the system date, M = TB_M_SYSTEM CONVERT_MONTH of Param.SystemMonth; the DR
 * names no source for SEQNO: the ASNs already numbered with the same prefix + 1. */
export function asnNoOf(db: Db, sup: string, plant: string, iso: string): string {
  const prefix = `${sup.slice(0, 4)}${plant.slice(-1)}${iso.slice(8, 10)}${convertMonth(iso)}${iso.slice(2, 4)}`;
  const n = new Set(db.asnManifest.filter((m) => m.ASN_NO.startsWith(prefix)).map((m) => m.ASN_NO)).size;
  return `${prefix}${String(n + 1).padStart(3, '0')}`;
}

/** C.1 + 1 (Data_Map AZ79 / AZ116) on a two-character alphanumeric ('A0' -> 'A1', 'A9' -> 'AA'). */
export function nextManifestSeq(s: string): string {
  const n = (parseInt(s || '0', 36) || 0) + 1;
  return n.toString(36).toUpperCase().padStart(2, '0');
}

export interface SubmitInput {
  caseNos: string[];
  deliveryDate: string;
  route: string;
  rit: string;
  user: string;
}

/** [Submit ASN] Yes (Data_Map): TB_R_DAILY_ORDER_MANIFEST / _PART inserted with STATUS '0'; PRA part DELIVERY_QTY += q
 * and REMAIN_QTY -= q, PRA manifest TOTAL_QTY_DELIVERY += q and TOTAL_QTY_REMAIN -= q, cumulative over the ASNs of the
 * PO line (XD10 D4; the DR 'REMAIN_QTY = ORDER_QTY - qty' is only right for the first ASN); labels USED_FLAG '1' + ASN_LAST_SEQ = ASN No (AZ154-AZ155);
 * TB_R_INSTRUCTION_D ALREADY_SUBMIT_STS '1' (XD10 A8: the marker Search / XD09 / XD11 read) + SUB_MANIFEST_NO + ASN_NO
 * where not yet submitted (AO165-CQ169; SUBMIT_ASN_STS '1' kept as the prototype's copy of the DR column); H0253 PO_MAPPED_FLAG '1' (AZ176). TB_R_INSTRUCTION_H
 * is not updated (no DR mapping). */
export function submitAsn(src: Db, inp: SubmitInput, now = new Date()): { db: Db; asnNo: string } {
  const db: Db = structuredClone(src);
  const at = stamp(now);
  const today = at.slice(0, 10);
  const rows = asnRowsOf(db, inp.caseNos);
  const first = rows[0];
  const [sup, plant] = first.SUB_SUPP_CD ? [first.SUB_SUPP_CD, first.SUB_SUPP_PLANT ?? ''] : [first.SUPPLIER_CD, first.SUPPLIER_PLANT];
  const asnNo = asnNoOf(db, sup, plant, today);

  // SUB_MANIFEST_NO = MANIFEST_NO + (C.1 + 1); C.1 = the last sequence of the manifest (PRA MANIFEST_LAST_SEQ, or the
  // MANIFEST_LAST_SEQ an earlier ASN of the manifest stored: the DR does not update the PRA manifest)
  const subOf = new Map<string, string>();
  const seqOf = new Map<string, string>();
  for (const mNo of [...new Set(rows.map((d) => d.MANIFEST_NO!))]) {
    const m = db.praManifest.find((x) => x.MANIFEST_NO === mNo)!;
    const last = [m.MANIFEST_LAST_SEQ, ...db.asnManifest.filter((x) => x.MANIFEST_NO === mNo).map((x) => x.MANIFEST_LAST_SEQ)]
      .reduce((a, b) => ((parseInt(b, 36) || 0) > (parseInt(a, 36) || 0) ? b : a));
    const next = nextManifestSeq(last);
    seqOf.set(mNo, next);
    subOf.set(mNo, `${mNo}${next}`);
  }

  // TB_R_DAILY_ORDER_PART: one row per sub manifest + manifest item + case (PK)
  const partRows = new Map<string, InstrD[]>();
  for (const d of rows) {
    const k = `${subOf.get(d.MANIFEST_NO!)}|${d.MANIFEST_ITEM}|${d.CASE_NO}`;
    partRows.set(k, [...(partRows.get(k) ?? []), d]);
  }
  const newParts: AsnPart[] = [];
  const itemSeq = new Map<string, number>();
  for (const grp of partRows.values()) {
    const d = grp[0];
    const sub = subOf.get(d.MANIFEST_NO!)!;
    const pp = db.praPart.find((c) => c.MANIFEST_NO === d.MANIFEST_NO && c.MANIFEST_ITEM === d.MANIFEST_ITEM)!;
    const m = db.praManifest.find((x) => x.MANIFEST_NO === d.MANIFEST_NO)!;
    itemSeq.set(sub, (itemSeq.get(sub) ?? 0) + 1);
    newParts.push({
      SUB_MANIFEST_NO: sub, SUB_MANIFEST_ITEM: String(itemSeq.get(sub)).padStart(4, '0'), MANIFEST_NO: d.MANIFEST_NO!, MANIFEST_ITEM: d.MANIFEST_ITEM!, CASE_NO: d.CASE_NO!,
      PO_NO: d.PO_NO!, PO_ITEM: d.PO_ITEM!, ASN_NO: asnNo, ASN_DATE: today, PART_NO: d.SHIPPING_PART_NO, PART_NAME: pp.PART_NAME, PO_QTY: pp.ORDER_QTY,
      DELIVERY_QTY: grp.reduce((s, x) => s + x.PO_QTY, 0), QTY_PER_CONTAINER: pp.QTY_PER_CONTAINER, DELIVERY_DT_ORI: m.DELIVERY_DT, DELIVERY_DT_ADJUST: inp.deliveryDate,
      KANBAN_NO: pp.KANBAN_NO, PART_BARCODE: `${d.MANIFEST_NO}${d.MANIFEST_ITEM}`, RECEIVE_PLANT_NAME: 'SUNTER 1', MOD_DST_CD: '0', STATUS: '0', CREATED_BY: inp.user, CREATED_DT: at,
    });
  }

  // TB_R_DAILY_ORDER_MANIFEST: one row per sub manifest
  const newManifests: AsnManifest[] = [...subOf.entries()].map(([mNo, sub]) => {
    const m = db.praManifest.find((x) => x.MANIFEST_NO === mNo)!;
    const own = newParts.filter((p) => p.SUB_MANIFEST_NO === sub);
    const qty = own.reduce((s, p) => s + p.DELIVERY_QTY, 0);
    return {
      SUB_MANIFEST_NO: sub, MANIFEST_NO: mNo, ASN_NO: asnNo, INVOICE_NO: asnNo, DEPOT_CD: m.DEPOT_CD, SUPPLIER_CD: m.SUPPLIER_CD, SUPPLIER_PLANT: m.SUPPLIER_PLANT,
      SUB_SUPP_CD: m.SUB_SUPP_CD, SUB_SUPP_PLANT: m.SUB_SUPP_PLANT, SUPPLIER_NAME: m.SUPPLIER_NAME, PO_NO: m.PO_NO, PO_DATE: m.PO_DT, ASN_DATE: today,
      ORDER_TYPE: m.ORDER_TYPE, CROSS_DOCK_FLAG: m.CROSS_DOCK_FLAG, DOCK_CD: m.DOCK_CD, TOTAL_ITEM: own.length, TOTAL_QTY: qty,
      DELIVERY_DT_ORI: m.DELIVERY_DT, DELIVERY_DT_ADJUST: inp.deliveryDate, SHIPPING_DT: inp.deliveryDate, SUB_ROUTE_CD: inp.route, SUB_ROUTE_SEQ: inp.rit,
      SUB_ROUTE_DT: inp.deliveryDate, FTP_FLAG: '0', STATUS: '0', SEND_ASN_FLAG: 'M', MANIFEST_LAST_SEQ: seqOf.get(mNo)!,
      CASE_DELIVERED: own.length, ITEM_DELIVERED: own.length, QTY_DELIVERED: qty,
      CREATED_BY: inp.user, CREATED_DT: at,
    };
  });
  db.asnPart.push(...newParts);
  db.asnManifest.push(...newManifests);

  // PRA part / manifest: cumulative (XD10 D4)
  const byItem = new Map<string, number>();
  for (const p of newParts) byItem.set(`${p.MANIFEST_NO}|${p.MANIFEST_ITEM}`, (byItem.get(`${p.MANIFEST_NO}|${p.MANIFEST_ITEM}`) ?? 0) + p.DELIVERY_QTY);
  for (const [k, q] of byItem) {
    const [mNo, item] = k.split('|');
    const pp = db.praPart.find((c) => c.MANIFEST_NO === mNo && c.MANIFEST_ITEM === item)!;
    Object.assign(pp, { DELIVERY_QTY: pp.DELIVERY_QTY + q, REMAIN_QTY: pp.REMAIN_QTY - q });
  }
  for (const mNo of subOf.keys()) {
    const q = newParts.filter((p) => p.MANIFEST_NO === mNo).reduce((s, p) => s + p.DELIVERY_QTY, 0);
    const m = db.praManifest.find((x) => x.MANIFEST_NO === mNo)!;
    Object.assign(m, { TOTAL_QTY_DELIVERY: m.TOTAL_QTY_DELIVERY + q, TOTAL_QTY_REMAIN: m.TOTAL_QTY_REMAIN - q });
  }

  // labels used
  for (const c of new Set(rows.map((d) => d.CASE_NO!))) {
    const l = db.labels.find((x) => caseNoOf(x) === c);
    if (l) Object.assign(l, { USED_FLAG: '1', ASN_LAST_SEQ: asnNo });
  }

  // TB_R_INSTRUCTION_D, key SHIPPING_PART_NO + CASE_NO + MANIFEST_NO + PO_NO + SUBMIT_ASN_STS IS NULL
  const picked = new Set(rows.map((d) => `${d.SHIPPING_PART_NO}|${d.CASE_NO}|${d.MANIFEST_NO}|${d.PO_NO}`));
  const lines = new Set(rows.map(lineKey));
  for (const d of db.instrD) {
    if (d.SUBMIT_ASN_STS === null && d.ALREADY_SUBMIT_STS !== '1' && !isHeld(d.HOLD_STS) && picked.has(`${d.SHIPPING_PART_NO}|${d.CASE_NO}|${d.MANIFEST_NO}|${d.PO_NO}`)) {
      Object.assign(d, { SUBMIT_ASN_STS: '1', ALREADY_SUBMIT_STS: '1', ASN_NO: asnNo, SUB_MANIFEST_NO: subOf.get(d.MANIFEST_NO!), CHANGED_BY: inp.user, CHANGED_DT: at });
    }
  }

  // H0253 PO_MAPPED_FLAG '1' on the customer order lines of the ASN
  for (const a of db.h0253) if (lines.has(lineKey(a))) Object.assign(a, { PO_MAPPED_FLAG: '1', CHANGED_BY: inp.user, CHANGED_DT: at });
  return { db, asnNo };
}

/** One label of [Download Case Label] (Screen_Layout figure 7): 'TMMIN - SP EXPORT', barcode of the CASE_NO, dock code,
 * CASE_NO, Printed Date & Time. */
export interface CaseLabelView {
  caseNo: string;
  dockCd: string;
}
/** Bar widths of a simple barcode drawing of the case no (visual only, not a scannable symbology). */
export function barsOf(s: string): [number, number][] {
  return [...s].flatMap((ch) => {
    const c = ch.charCodeAt(0);
    return [0, 1, 2, 3, 4, 5].map((i) => [((c >> i) & 1) + 1, ((c >> (i + 1)) & 1) + 1] as [number, number]);
  });
}
export function printedAt(d = new Date()): string {
  const p = (n: number) => String(n).padStart(2, '0');
  return `${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()} ${d.toTimeString().slice(0, 8)}`;
}
