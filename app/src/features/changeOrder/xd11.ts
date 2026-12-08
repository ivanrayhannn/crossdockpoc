/* XD11 Change Order Number (DR rev 0.1): the database side of the screen, pure.
   Search (Operation_Desc AC19-AC23): TB_R_INSTRUCTION_D (A) with A.ALREADY_SUBMIT_STS = '1' joined to
   TB_R_H0253_ORDER_CONTROL_PRE (B) with B.UPD_STATUS = '2', A.ASN_NO Like (Item_Desc BZ11). Expand (AC31-AC34): B lines
   with B.ORDER_STATUS = '6' OR B.UPD_STATUS = '6' whose A rows have HOLD_STS = 'Y' (XD10 value; the XD11 sheet says '1').
   [Change Order No] (Y40-Y62): checks c / d / e, then Data_Map: the six *_REPLACEMENT columns + CANCEL_MAPPED_FLAG '1'
   on the A rows of the selected grid rows, CANCEL_MAPPED_FLAG '1' on the B row of the cancelled line. No hold is
   released and no PO mapping is removed (no DR mapping does it). */

import { lineKey, stamp, type Db, type H0253Row, type InstrD } from '../asnCrossdock/data';

/** Display_Message texts of XD11 ({0} / {1} filled by the caller). */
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
  /** CANCEL_MAPPED_FLAG of the rows (Item_Desc B33). */
  sts: string | null;
  createdBy: string;
  createdDt: string;
  changedBy: string | null;
  changedDt: string | null;
}

/** [Search], ordered by Order Date (Cancel) ASC (Gen_Desc E17). */
export function searchCancelled(db: Db, asnNo: string): CancelRow[] {
  const cancelled = new Set(db.h0253.filter((b) => b.UPD_STATUS === '2').map(lineKey));
  const groups = new Map<string, InstrD[]>();
  for (const a of db.instrD) {
    if (a.ALREADY_SUBMIT_STS !== '1' || !a.ASN_NO || !cancelled.has(lineKey(a))) continue;
    if (asnNo.trim() && !a.ASN_NO.toLowerCase().includes(asnNo.trim().toLowerCase())) continue;
    const k = `${a.ASN_NO}|${a.PO_NO}|${lineKey(a)}`;
    groups.set(k, [...(groups.get(k) ?? []), a]);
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
        sts: d.CANCEL_MAPPED_FLAG, createdBy: d.CREATED_BY, createdDt: d.CREATED_DT, changedBy: last?.CHANGED_BY ?? null, changedDt: last?.CHANGED_DT ?? null,
      };
    })
    .sort((a, b) => a.orderDt.localeCompare(b.orderDt));
}

/** Expand: the H0253 lines received in GTOPAS (ORDER_STATUS or UPD_STATUS '6') whose instruction rows are held, in table order. */
export function candidatesOf(db: Db): H0253Row[] {
  return db.h0253.filter((b) => (b.ORDER_STATUS === '6' || b.UPD_STATUS === '6') && db.instrD.some((a) => lineKey(a) === lineKey(b) && a.HOLD_STS === 'Y'));
}

/** Data_Map CF30-CF35 key of the H0253 row of the cancelled line: part, order date, customer order, destination, item, serial. */
const sameCancelled = (b: H0253Row, r: CancelRow) =>
  b.SHIPPING_PART_NO === r.partNo && b.ORDER_DT === r.orderDt && b.CUSTOMER_ORDER_NO === r.custOrderNo && b.DESTINATION_CD === r.destCd && b.DETAILED_ITEM_NO === r.itemNo && b.SERIAL_NO === r.serialNo;

/** [Change Order No]: returns the error text, or the new tables. */
export function changeOrderNo(src: Db, rows: CancelRow[], cand: H0253Row, user: string): { error: string } | { db: Db } {
  // c: A.CANCEL_MAPPED_FLAG = '1'
  const done = rows.find((r) => r.sts === '1');
  if (done) return { error: XD11_MSG.already(done.rep.custOrderNo ?? '', done.rep.destCd ?? '') };
  // d: B.CANCEL_MAPPED_FLAG = '1' (the H0253 row of the cancelled line, Param.CustomerOrderNo / Param.DestinationCode)
  for (const r of rows) {
    if (src.h0253.some((b) => sameCancelled(b, r) && b.CANCEL_MAPPED_FLAG === '1')) return { error: XD11_MSG.used(r.custOrderNo, r.destCd) };
  }
  // e: SUM(A.ORDER_STATUS_QTY) <> B.ORDER_STATUS_QTY
  if (rows.reduce((s, r) => s + r.orderQty, 0) !== cand.ORDER_STATUS_QTY) return { error: XD11_MSG.qty };

  const at = stamp();
  const picked = new Set(rows.flatMap((r) => r.rows.map((d) => `${lineKey(d)}|${d.SEQ_NO}`)));
  const db: Db = structuredClone(src);
  for (const d of db.instrD) {
    if (picked.has(`${lineKey(d)}|${d.SEQ_NO}`)) {
      Object.assign(d, {
        ORDER_DT_REPLACEMENT: cand.ORDER_DT, CUSTOMER_ORDER_NO_REPLACEMENT: cand.CUSTOMER_ORDER_NO, DESTINATION_CD_REPLACEMENT: cand.DESTINATION_CD,
        DETAILED_ITEM_NO_REPLACEMENT: cand.DETAILED_ITEM_NO, SERIAL_NO_REPLACEMENT: cand.SERIAL_NO, ORDER_STATUS_QTY_REPLACEMENT: cand.ORDER_STATUS_QTY,
        CANCEL_MAPPED_FLAG: '1', CHANGED_BY: user, CHANGED_DT: at,
      });
    }
  }
  for (const b of db.h0253) if (rows.some((r) => sameCancelled(b, r))) Object.assign(b, { CANCEL_MAPPED_FLAG: '1', CHANGED_BY: user, CHANGED_DT: at });
  return { db };
}
