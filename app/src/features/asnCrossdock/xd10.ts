/* XD10 ASN Cross Dock Creation (DR rev 0.1, D7): the database side of the screen, pure (tables in, tables out).
   Search (Operation_Desc X21-X31), Hold Part / Hold Case (AE43-AQ60), Generate Case Label (AE81-AN89), Submit ASN
   (AE68-AE72 check, Data_Map AX10-CQ182 writes). Column names: ERD for TB_R_INSTRUCTION_*, DR for the NSP tables. */

import { caseNoOf, convertMonth, hKey, isHeld, lineKey, stamp, type AsnManifest, type AsnPart, type Db, type InstrD, type InstrH, type Login } from './data';
import { labelOwner } from './xd09';

/** Display_Message texts of XD10 (Param.* replaced by the caller). */
export const XD10_MSG = {
  noSelect: 'Please select at least 1 record data!',
  holdPart: (orderDt: string, partNo: string) => `Are you sure to hold Order Date ${orderDt} and Part No ${partNo}`,
  holdCase: (caseNo: string) => `Are you sure to hold Case No ${caseNo}`,
  createAsn: 'Are you sure to create ASN?',
  labelUsed: (caseNo: string, asnNo: string) => `Case Label ${caseNo} still used on ASN No ${asnNo}. Please Generate New Case Label!`,
  submit: (caseNos: string, poNos: string) => `Are you sure to submit ASN No from Case No ${caseNos} and PO No ${poNos}?`,
  noLabel: 'Case No not available for create ASN Please contact TMMIN team',
  labelOk: 'Case Lable Already update and available',
  noData: 'MNSPSTD006E : No Data Found',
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

/** [Search]: TB_R_INSTRUCTION_H rows of the criteria that still have rows not submitted (ALREADY_SUBMIT_STS <> '1'),
 * ordered by Order Date desc (Gen_Desc E17), then Part No. */
export function searchUnits(db: Db, q: Xd10Query, login: Login): InstrH[] {
  const like = (v: string, p: string) => v.toLowerCase().includes(p.trim().toLowerCase());
  return db.instrH
    .filter((h) => (!q.deliveryDate || h.DELIVERY_DATE === q.deliveryDate) && like(h.SUB_ROUTE_CD, q.route) && (!q.rits.length || q.rits.includes(h.SUB_ROUTE_SEQ)) &&
      like(h.SHIPPING_PART_NO, q.partNo) && (!q.submitSts.length || q.submitSts.includes(h.SUBMIT_ASN_STS)) && visibleTo(login, h) &&
      db.instrD.some((d) => hKey(d) === hKey(h) && d.ALREADY_SUBMIT_STS !== '1'))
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
  holdSts: string;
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
    poNo: rows[0].PO_NO, poSts: rows[0].PO_STS, holdSts: rows.some((d) => isHeld(db, d)) ? '1' : '0',
  }));
}

/** [Hold Part]: TB_R_INSTRUCTION_H.HOLD_STS = '1' (DR 'Y'; ERD varchar(1), shown '1 - Yes'). */
export function holdPart(db: Db, units: InstrH[], user: string): Db {
  const keys = new Set(units.map(hKey));
  const at = stamp();
  return { ...db, instrH: db.instrH.map((h) => (keys.has(hKey(h)) ? { ...h, HOLD_STS: '1', CHANGED_BY: user, CHANGED_DT: at } : h)) };
}

/** [Hold Case]: TB_R_INSTRUCTION_D.HOLD_STS = '1' by CASE_NO (unsubmitted rows). */
export function holdCase(db: Db, caseNos: string[], user: string): Db {
  const at = stamp();
  return { ...db, instrD: db.instrD.map((d) => (d.CASE_NO && caseNos.includes(d.CASE_NO) && d.ALREADY_SUBMIT_STS !== '1' ? { ...d, HOLD_STS: '1', CHANGED_BY: user, CHANGED_DT: at } : d)) };
}

/** Rows of the selected cases that can go into an ASN: unsubmitted, with PO, not held. */
export function asnRowsOf(db: Db, caseNos: string[]): InstrD[] {
  return db.instrD.filter((d) => d.CASE_NO && caseNos.includes(d.CASE_NO) && d.ALREADY_SUBMIT_STS !== '1' && d.PO_NO && !isHeld(db, d));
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

/** [Generate Case Label] (AE81-AN89): every case of the ASN whose label is already used gets a free label of the pool
 * (USED_FLAG and ASN_LAST_SEQ null, not on another draft row). Returns null when no free label is left. */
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
    instrD = instrD.map((d) => (d.CASE_NO === c && d.ALREADY_SUBMIT_STS !== '1' ? { ...d, CASE_NO: n, CHANGED_BY: user, CHANGED_DT: at } : d));
  }
  return { db: { ...db, instrD }, changed };
}

/** ASN_NO = LEFT(supplier, 4) + RIGHT(plant, 1) + DD + M + YY + SEQ(001) (Data_Map AZ21-AZ26); the sub supplier when it
 * exists; M = TB_M_SYSTEM CONVERT_MONTH; SEQ counts the ASNs of the same prefix (shared counter: open point). */
export function asnNoOf(db: Db, sup: string, plant: string, iso: string): string {
  const prefix = `${sup.slice(0, 4)}${plant.slice(-1)}${iso.slice(8, 10)}${convertMonth(iso)}${iso.slice(2, 4)}`;
  const n = new Set(db.asnManifest.filter((m) => m.ASN_NO.startsWith(prefix)).map((m) => m.ASN_NO)).size;
  return `${prefix}${String(n + 1).padStart(3, '0')}`;
}

/** MANIFEST_LAST_SEQ + 1 on a two-character alphanumeric ('A0' -> 'A1', 'A9' -> 'AA'). */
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

/** [Submit ASN] Yes (Data_Map): TB_R_DAILY_ORDER_MANIFEST / _PART inserted with STATUS '0', PRA part / manifest delivered
 * and remaining qty, labels USED_FLAG '1' + ASN_LAST_SEQ, TB_R_INSTRUCTION_D ALREADY_SUBMIT_STS '1' + ASN_NO +
 * SUB_MANIFEST_NO (DR writes SUBMIT_ASN_STS on _D: open point), _H ALREADY_SUBMIT_STS when the unit is complete, H0253
 * PO_MAPPED_FLAG '1' when every pc of the line is submitted. */
export function submitAsn(src: Db, inp: SubmitInput, now = new Date()): { db: Db; asnNo: string } {
  const db: Db = structuredClone(src);
  const at = stamp(now);
  const today = at.slice(0, 10);
  const rows = asnRowsOf(db, inp.caseNos);
  const first = rows[0];
  const [sup, plant] = labelOwner(first);
  const asnNo = asnNoOf(db, sup, plant, today);

  // one sub manifest per manifest of the ASN
  const subOf = new Map<string, string>();
  for (const mNo of [...new Set(rows.map((d) => d.MANIFEST_NO!))]) {
    const m = db.praManifest.find((x) => x.MANIFEST_NO === mNo)!;
    m.MANIFEST_LAST_SEQ = nextManifestSeq(m.MANIFEST_LAST_SEQ);
    subOf.set(mNo, `${mNo}${m.MANIFEST_LAST_SEQ}`);
  }

  // TB_R_DAILY_ORDER_PART: one row per sub manifest + manifest item + case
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
      ORDER_TYPE: m.ORDER_TYPE, CROSS_DOCK_FLAG: m.CROSS_DOCK_FLAG, DOCK_CD: m.DOCK_CD, TOTAL_ITEM: new Set(own.map((p) => p.MANIFEST_ITEM)).size, TOTAL_QTY: qty,
      DELIVERY_DT_ORI: m.DELIVERY_DT, DELIVERY_DT_ADJUST: inp.deliveryDate, SHIPPING_DT: inp.deliveryDate, SUB_ROUTE_CD: inp.route, SUB_ROUTE_SEQ: inp.rit,
      SUB_ROUTE_DT: inp.deliveryDate, FTP_FLAG: '0', STATUS: '0', SEND_ASN_FLAG: 'M', MANIFEST_LAST_SEQ: m.MANIFEST_LAST_SEQ,
      CASE_DELIVERED: new Set(own.map((p) => p.CASE_NO)).size, ITEM_DELIVERED: new Set(own.map((p) => p.MANIFEST_ITEM)).size, QTY_DELIVERED: qty,
      CREATED_BY: inp.user, CREATED_DT: at,
    };
  });
  db.asnPart.push(...newParts);
  db.asnManifest.push(...newManifests);

  // PRA part / manifest (cumulative; DR AZ135 / AZ145 subtract this submit only: open point)
  for (const p of newParts) {
    const pp = db.praPart.find((c) => c.MANIFEST_NO === p.MANIFEST_NO && c.MANIFEST_ITEM === p.MANIFEST_ITEM)!;
    pp.DELIVERY_QTY += p.DELIVERY_QTY;
    pp.REMAIN_QTY = pp.ORDER_QTY - pp.DELIVERY_QTY;
    const m = db.praManifest.find((x) => x.MANIFEST_NO === p.MANIFEST_NO)!;
    m.TOTAL_QTY_DELIVERY += p.DELIVERY_QTY;
    m.TOTAL_QTY_REMAIN = m.TOTAL_QTY - m.TOTAL_QTY_DELIVERY;
  }

  // labels used
  for (const c of new Set(rows.map((d) => d.CASE_NO!))) {
    const l = db.labels.find((x) => caseNoOf(x) === c);
    if (l) Object.assign(l, { USED_FLAG: '1', ASN_LAST_SEQ: asnNo });
  }

  // instruction rows and headers
  const picked = new Set(rows.map((d) => `${lineKey(d)}|${d.SEQ_NO}`));
  for (const d of db.instrD) {
    if (picked.has(`${lineKey(d)}|${d.SEQ_NO}`)) Object.assign(d, { ALREADY_SUBMIT_STS: '1', ASN_NO: asnNo, SUB_MANIFEST_NO: subOf.get(d.MANIFEST_NO!), CHANGED_BY: inp.user, CHANGED_DT: at });
  }
  for (const h of db.instrH) {
    const own = db.instrD.filter((d) => hKey(d) === hKey(h));
    if (own.length && own.every((d) => d.ALREADY_SUBMIT_STS === '1')) Object.assign(h, { ALREADY_SUBMIT_STS: '1', CHANGED_BY: inp.user, CHANGED_DT: at });
  }

  // H0253: PO_MAPPED_FLAG '1' when every pc of the line is in a submitted ASN
  for (const a of db.h0253) {
    const own = db.instrD.filter((d) => lineKey(d) === lineKey(a));
    const done = own.filter((d) => d.ALREADY_SUBMIT_STS === '1').reduce((s, d) => s + d.ORDER_STATUS_QTY, 0);
    if (own.length && done >= a.ORDER_STATUS_QTY && a.PO_MAPPED_FLAG !== '1') Object.assign(a, { PO_MAPPED_FLAG: '1', CHANGED_BY: inp.user, CHANGED_DT: at });
  }
  return { db, asnNo };
}

/** [Download Case Label] (Y95, figure 7): one label per distinct CASE_NO, as a printable HTML file (PDF simulated). */
export function caseLabelHtml(caseNos: string[], dockCd: string): string {
  const printed = new Date();
  const p = (n: number) => String(n).padStart(2, '0');
  const ts = `${p(printed.getDate())}/${p(printed.getMonth() + 1)}/${printed.getFullYear()} ${printed.toTimeString().slice(0, 8)}`;
  const bars = (s: string) =>
    [...s].flatMap((ch) => {
      const c = ch.charCodeAt(0);
      return [0, 1, 2, 3, 4, 5].map((i) => `<span style="width:${((c >> i) & 1) + 1}px;margin-right:${((c >> (i + 1)) & 1) + 1}px"></span>`);
    }).join('');
  const label = (c: string) => `<div class="lbl"><div class="t">TMMIN - SP EXPORT</div><div class="r"><div class="bc">${bars(c)}</div><div class="dock">${dockCd}</div></div><div class="no">${c}</div><div class="pt">Printed Date &amp; Time:</div><div>${ts}</div></div>`;
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><title>Case Label</title><style>
body{font-family:Arial,sans-serif;margin:20px}.lbl{border:2px solid #000;width:520px;padding:28px 26px;margin:0 0 18px;page-break-after:always}
.t{font-size:28px;margin-bottom:14px}.r{display:flex;align-items:center;gap:28px}.bc{display:flex;height:78px}.bc span{display:block;background:#000;height:100%}
.dock{font-size:64px;font-weight:700}.no{font-size:22px;margin:16px 0 18px}.pt{font-weight:700;font-size:13px;margin-bottom:6px}
</style></head><body>${caseNos.map(label).join('')}</body></html>`;
}
