/* XD11 Change Order Number (DR rev 0.1, D8): the database side of the screen, pure.
   Search (Operation_Desc AC21-AC23): submitted TB_R_INSTRUCTION_D rows (ALREADY_SUBMIT_STS '1') of lines cancelled in
   GTOPAS (TB_R_H0253_ORDER_CONTROL_PRE.UPD_STATUS '2'), ASN No Like; Expand (AC33-AC34): H0253 lines with ORDER_STATUS
   '6' or UPD_STATUS '6' whose instruction rows are on hold, same part; [Change Order No] (Y40-Y62, Data_Map): checks,
   then the six *_REPLACEMENT columns + REPLACEMENT_STS '1' (ERD; DR CANCEL_MAPPED_FLAG) on the same rows; per the user's
   notes (XD11_v1 Sheet8 AC26) the hold of the replacement line is released and its PO mapping removed. */

import { hKey, isHeld, lineKey, stamp, type Db, type H0253Row, type InstrD } from '../asnCrossdock/data';

export const XD11_MSG = {
  noSelect: 'Please select at least 1 record data!',
  already: (orderNo: string, dest: string) => `Data Already Replacement with Order No ${orderNo} and Destination ${dest}`,
  used: (orderNo: string, dest: string) => `Data Already Use Replacement for Order No ${orderNo} and Destination ${dest}`,
  qty: 'Cancellation quantity does not match the replacement quantity',
  noData: 'MNSPSTD006E : No Data Found',
} as const;

/** One grid row: the submitted rows of one cancelled customer order line in one ASN + PO (the cases stacked, as the DS). */
export interface CancelRow {
  key: string;
  rows: InstrD[];
  asnNo: string;
  poNo: string;
  partNo: string;
  caseNos: string[];
  caseQty: number;
  orderDt: string;
  custOrderNo: string;
  destCd: string;
  itemNo: string;
  serialNo: string;
  orderQty: number;
  rep: { orderDt: string | null; custOrderNo: string | null; destCd: string | null; itemNo: string | null; serialNo: string | null; qty: number | null };
  sts: string;
  createdBy: string;
  createdDt: string;
  changedBy: string | null;
  changedDt: string | null;
}

/** [Search], ordered by Order Date (Cancel) ASC (Gen_Desc E17). */
export function searchCancelled(db: Db, asnNo: string): CancelRow[] {
  const cancelled = new Set(db.h0253.filter((a) => a.UPD_STATUS === '2').map(lineKey));
  const groups = new Map<string, InstrD[]>();
  for (const d of db.instrD) {
    if (d.ALREADY_SUBMIT_STS !== '1' || !d.ASN_NO || !cancelled.has(lineKey(d))) continue;
    if (asnNo.trim() && !d.ASN_NO.toLowerCase().includes(asnNo.trim().toLowerCase())) continue;
    const k = `${d.ASN_NO}|${d.PO_NO}|${lineKey(d)}`;
    groups.set(k, [...(groups.get(k) ?? []), d]);
  }
  return [...groups.entries()]
    .map(([key, rows]) => {
      const d = rows[0];
      const last = rows.filter((x) => x.CHANGED_DT).sort((a, b) => (b.CHANGED_DT ?? '').localeCompare(a.CHANGED_DT ?? ''))[0];
      return {
        key, rows, asnNo: d.ASN_NO!, poNo: d.PO_NO ?? '', partNo: d.SHIPPING_PART_NO, caseNos: [...new Set(rows.map((x) => x.CASE_NO ?? ''))],
        caseQty: rows.reduce((s, x) => s + x.PO_QTY, 0), orderDt: d.ORDER_DT, custOrderNo: d.CUSTOMER_ORDER_NO, destCd: d.DESTINATION_CD, itemNo: d.DETAILED_ITEM_NO,
        serialNo: d.SERIAL_NO, orderQty: rows.reduce((s, x) => s + x.ORDER_STATUS_QTY, 0),
        rep: { orderDt: d.ORDER_DT_REPLACEMENT, custOrderNo: d.CUSTOMER_ORDER_NO_REPLACEMENT, destCd: d.DESTINATION_CD_REPLACEMENT, itemNo: d.DETAILED_ITEM_NO_REPLACEMENT, serialNo: d.SERIAL_NO_REPLACEMENT, qty: d.ORDER_STATUS_QTY_REPLACEMENT },
        sts: d.REPLACEMENT_STS ?? '0', createdBy: d.CREATED_BY, createdDt: d.CREATED_DT, changedBy: last?.CHANGED_BY ?? null, changedDt: last?.CHANGED_DT ?? null,
      };
    })
    .sort((a, b) => a.orderDt.localeCompare(b.orderDt) || a.asnNo.localeCompare(b.asnNo) || a.custOrderNo.localeCompare(b.custOrderNo));
}

const isLine = (d: InstrD, a: H0253Row) => lineKey(d) === lineKey(a);

/** Expand: replacement candidates of a row (received in GTOPAS, instruction rows on hold, same part), oldest first. */
export function candidatesOf(db: Db, row: CancelRow): H0253Row[] {
  return db.h0253
    .filter((a) => (a.ORDER_STATUS === '6' || a.UPD_STATUS === '6') && a.SHIPPING_PART_NO === row.partNo && db.instrD.some((d) => isLine(d, a) && d.ALREADY_SUBMIT_STS !== '1' && isHeld(db, d)))
    .sort((a, b) => a.ORDER_DT.localeCompare(b.ORDER_DT) || lineKey(a).localeCompare(lineKey(b)));
}

/** True when an H0253 line is already the replacement of an ASN row (message 3; the ERD has no CANCEL_MAPPED_FLAG on H0253). */
function usedAsReplacement(db: Db, a: H0253Row): boolean {
  return db.instrD.some((d) => d.REPLACEMENT_STS === '1' && d.ORDER_DT_REPLACEMENT === a.ORDER_DT && d.CUSTOMER_ORDER_NO_REPLACEMENT === a.CUSTOMER_ORDER_NO &&
    d.DESTINATION_CD_REPLACEMENT === a.DESTINATION_CD && d.DETAILED_ITEM_NO_REPLACEMENT === a.DETAILED_ITEM_NO && d.SERIAL_NO_REPLACEMENT === a.SERIAL_NO && d.SHIPPING_PART_NO === a.SHIPPING_PART_NO);
}

/** [Change Order No]: returns the error text, or the new tables. */
export function changeOrderNo(src: Db, rows: CancelRow[], cand: H0253Row, user: string): { error: string } | { db: Db } {
  const done = rows.find((r) => r.sts === '1');
  if (done) return { error: XD11_MSG.already(done.rep.custOrderNo ?? '', done.rep.destCd ?? '') };
  if (usedAsReplacement(src, cand)) return { error: XD11_MSG.used(cand.CUSTOMER_ORDER_NO, cand.DESTINATION_CD) };
  if (rows.reduce((s, r) => s + r.orderQty, 0) !== cand.ORDER_STATUS_QTY) return { error: XD11_MSG.qty };

  const at = stamp();
  const picked = new Set(rows.flatMap((r) => r.rows.map((d) => `${lineKey(d)}|${d.SEQ_NO}`)));
  const db: Db = structuredClone(src);
  for (const d of db.instrD) {
    if (picked.has(`${lineKey(d)}|${d.SEQ_NO}`)) {
      Object.assign(d, {
        ORDER_DT_REPLACEMENT: cand.ORDER_DT, CUSTOMER_ORDER_NO_REPLACEMENT: cand.CUSTOMER_ORDER_NO, DESTINATION_CD_REPLACEMENT: cand.DESTINATION_CD,
        DETAILED_ITEM_NO_REPLACEMENT: cand.DETAILED_ITEM_NO, SERIAL_NO_REPLACEMENT: cand.SERIAL_NO, ORDER_STATUS_QTY_REPLACEMENT: cand.ORDER_STATUS_QTY,
        REPLACEMENT_STS: '1', CHANGED_BY: user, CHANGED_DT: at,
      });
    }
  }

  // Release the hold of the replacement line and remove its PO mapping (Sheet8 AC26); a part hold (on _H) is moved to the
  // other rows of the unit so that they stay held. The next [Generate Draft] gives the freed PO to the next orders.
  const repRows = db.instrD.filter((d) => isLine(d, cand) && d.ALREADY_SUBMIT_STS !== '1');
  for (const h of db.instrH.filter((x) => x.HOLD_STS === '1' && repRows.some((d) => hKey(d) === hKey(x)))) {
    for (const d of db.instrD) if (hKey(d) === hKey(h) && d.ALREADY_SUBMIT_STS !== '1' && !isLine(d, cand)) Object.assign(d, { HOLD_STS: '1', CHANGED_BY: user, CHANGED_DT: at });
    Object.assign(h, { HOLD_STS: '0', CHANGED_BY: user, CHANGED_DT: at });
  }
  for (const d of repRows) {
    Object.assign(d, { HOLD_STS: '0', PO_NO: null, PO_ITEM: null, MANIFEST_NO: null, MANIFEST_ITEM: null, PO_QTY: 0, REMAINING_QTY: d.ORDER_STATUS_QTY, CASE_NO: null, PO_STS: '0', CHANGED_BY: user, CHANGED_DT: at });
  }
  // the units of the replacement line: Submit ASN Status recomputed (Data_Map AZ25-BA27)
  for (const h of db.instrH.filter((x) => repRows.some((d) => hKey(d) === hKey(x)))) {
    const todo = db.instrD.filter((d) => hKey(d) === hKey(h) && d.ALREADY_SUBMIT_STS !== '1');
    const withPo = todo.filter((d) => d.PO_NO).length;
    h.SUBMIT_ASN_STS = withPo === 0 ? '0' : withPo === todo.length ? '1' : '2';
  }
  // the replacement line is covered by the shipped ASN: XD09 does not map it again
  for (const a of db.h0253) if (lineKey(a) === lineKey(cand)) Object.assign(a, { PO_MAPPED_FLAG: '1', CHANGED_BY: user, CHANGED_DT: at });
  return { db };
}
