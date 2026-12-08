/* XD09 Batch Mapping Customer Order PO (DR rev 0.1), pure: takes the tables, returns the new tables and the log.
   Func_Flow: 1-2 start log; 3 get customer orders (TB_R_H0253_ORDER_CONTROL_PRE ORDER_STATUS = '7' AND PO_MAPPED_FLAG IS
   NULL, BT21-BT22); 4 delete the not submitted TB_R_INSTRUCTION_D rows of lines cancelled in GTOPAS (UPD_STATUS '2',
   ALREADY_SUBMIT_STS <> '1', 6-column key BT43-CJ62); 5 get the cross-dock PO lines (CROSS_DOCK_FLAG 'X', PART_NO = the
   order part, used POs excluded, ORDER BY PO_DT ASC, REMAIN_QTY >= order qty: Data_Map K47-K48); 6 delete the not
   submitted rows and insert them again (Data_Map): one _D row per piece, CASE_NO from the TB_R_CASE_LABEL_LAST_SEQ pool,
   same CASE_NO until PCS_CASE pieces, HOLD_STS Null; one _H row per ORDER_DT + part + supplier / plant with
   SUBMIT_ASN_STS 0 / 1 / 2; then PO_MAPPED_FLAG = 'Y'; 7 / 8 end log. */

import { caseNoOf, hKey, lineKey, pcsCaseOf, stamp, type BatchLine, type CaseLabel, type Db, type H0253Row, type InstrD, type InstrH, type PraManifest, type PraPart } from './data';

export const XD09_FN = 'XD09_UISS_Batch_MappingCustomerOrderPO';

/** Logging_Message texts of the DR (message no -> text; {0} filled with the 'Exp' value of the sheet). */
const MSG = {
  start: (fn: string) => `${fn} is started.`,
  getOrder: 'Executing Get Data Customer Order process',
  orderOk: 'Executing Data order customer exist process',
  orderNg: 'Error found : Data order customer not exist',
  getPo: 'Executing Get data PO Supplier process',
  poOk: 'Executing Data PO Supplier exist process',
  poNg: 'Error found : Data PO Supplier not exist',
  insert: 'Executing Insert data into table temporary process',
  insertOk: 'Executing Succesfully Insert data into table temporary process',
  insertNg: 'Error found : Error Insert data into table temporary',
  endOk: (id: string) => `${id} is ended with success`,
  endNg: (id: string) => `${id} is ended with error`,
} as const;

export interface Xd09Result {
  ok: boolean;
  batchId: string;
  lines: BatchLine[];
  startAt: string;
  endAt: string;
  db: Db;
  /** Counts shown on the screen after the run. */
  stats: { orders: number; cancelledDeleted: number; deleted: number; inserted: number; withPo: number; withoutPo: number; mapped: number };
}

/** Batch ID of a run (TB_R_LOG_H PROCESS_ID): yyyymmddhhmmss. */
export function batchIdOf(d: Date): string {
  return stamp(d).replace(/[- :]/g, '');
}

/** Next two-character label sequence in base 36 ('EY' -> 'EZ'), used when the pool has no free label (Data_Map B78). */
function nextSeq(seqs: string[]): string {
  const max = seqs.reduce((m, s) => Math.max(m, parseInt(s, 36) || 0), 0);
  return (max + 1).toString(36).toUpperCase().padStart(2, '0');
}

/** Supplier / plant whose labels are used: the sub supplier when the manifest has one, else the supplier (Data_Map K73-K74). */
export function labelOwner(m: { SUPPLIER_CD: string; SUPPLIER_PLANT: string; SUB_SUPP_CD: string | null; SUB_SUPP_PLANT: string | null }): [string, string] {
  return m.SUB_SUPP_CD ? [m.SUB_SUPP_CD, m.SUB_SUPP_PLANT ?? ''] : [m.SUPPLIER_CD, m.SUPPLIER_PLANT];
}

/** Step 3 (Func_Flow BT19-BT22): ORDER_STATUS = '7' AND PO_MAPPED_FLAG IS NULL. */
export function orderLinesOf(db: Db): H0253Row[] {
  return db.h0253.filter((a) => a.ORDER_STATUS === '7' && a.PO_MAPPED_FLAG === null);
}

/** Step 4 key (BT43-BT48): ORDER_DT, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_(CARD_)NO. */
const sameCancelKey = (d: InstrD, a: H0253Row) =>
  d.ORDER_DT === a.ORDER_DT && d.SHIPPING_PART_NO === a.SHIPPING_PART_NO && d.CUSTOMER_ORDER_NO === a.CUSTOMER_ORDER_NO && d.DESTINATION_CD === a.DESTINATION_CD &&
  d.DETAILED_ITEM_NO === a.DETAILED_ITEM_NO && d.SERIAL_NO === a.SERIAL_NO;

export function runXd09(src: Db, user: string, now = new Date()): Xd09Result {
  const db: Db = structuredClone(src);
  const batchId = batchIdOf(now);
  const at = stamp(now);
  const lines: BatchLine[] = [];
  const info = (no: string, text: string) => lines.push({ type: 'Info', no, text });
  const error = (no: string, text: string) => lines.push({ type: 'Error', no, text });
  const stats = { orders: 0, cancelledDeleted: 0, deleted: 0, inserted: 0, withPo: 0, withoutPo: 0, mapped: 0 };
  const end = (ok: boolean): Xd09Result => {
    if (ok) info('6', MSG.endOk(batchId));
    else info('7', MSG.endNg(batchId));
    return { ok, batchId, lines, startAt: at, endAt: at, db: ok ? db : src, stats };
  };

  // 1-3: start, customer orders
  info('1', MSG.start(XD09_FN));
  info('2', MSG.getOrder);
  const orders = orderLinesOf(db);
  stats.orders = orders.length;
  if (!orders.length) {
    error('3.b', MSG.orderNg);
    return end(false);
  }
  info('3.a', MSG.orderOk);

  // 4: checking data cancel order (UPD_STATUS is on H0253, ALREADY_SUBMIT_STS on _D: the DR aliases are swapped)
  const cancelled = db.h0253.filter((a) => a.UPD_STATUS === '2');
  const isCancelled = (d: InstrD) => d.ALREADY_SUBMIT_STS !== '1' && cancelled.some((a) => sameCancelKey(d, a));
  const cancelUnits = db.instrD.filter(isCancelled).map(hKey);
  stats.cancelledDeleted = cancelUnits.length;
  db.instrD = db.instrD.filter((d) => !isCancelled(d));

  // 5: cross-dock PO lines of the ordered parts; a PO line already taken by not submitted rows counts as used (BT81-BT82)
  info('4', MSG.getPo);
  const readKeys = new Set(orders.map(lineKey));
  const isRead = (d: InstrD) => readKeys.has(lineKey(d)) && d.ALREADY_SUBMIT_STS !== '1';
  const manifestOf = (no: string) => db.praManifest.find((m) => m.MANIFEST_NO === no);
  const poKey = (c: { MANIFEST_NO: string | null; MANIFEST_ITEM: string | null }) => `${c.MANIFEST_NO}|${c.MANIFEST_ITEM}`;
  const parts = new Set(orders.map((a) => a.SHIPPING_PART_NO));
  const xdockLines = db.praPart
    .filter((c) => parts.has(c.PART_NO) && manifestOf(c.MANIFEST_NO)?.CROSS_DOCK_FLAG === 'X')
    .sort((x, y) => manifestOf(x.MANIFEST_NO)!.PO_DT.localeCompare(manifestOf(y.MANIFEST_NO)!.PO_DT) || x.PO_NO.localeCompare(y.PO_NO) || x.MANIFEST_ITEM.localeCompare(y.MANIFEST_ITEM));
  const open = new Map<string, number>();
  for (const c of xdockLines) open.set(poKey(c), c.REMAIN_QTY);
  // pieces of rows that stay (not re-read, not submitted) keep their PO
  for (const d of db.instrD) if (d.PO_NO && d.ALREADY_SUBMIT_STS !== '1' && !isRead(d)) open.set(poKey(d), (open.get(poKey(d)) ?? 0) - d.PO_QTY);
  const poLines = xdockLines.filter((c) => (open.get(poKey(c)) ?? 0) > 0);
  if (!poLines.length) {
    error('4.b', MSG.poNg);
    return end(false);
  }
  info('4.a', MSG.poOk);

  // 6: delete the not submitted rows of the lines read, insert them again (Data_Map)
  info('5', MSG.insert);
  const touchedUnits = new Set([...cancelUnits, ...db.instrD.filter(isRead).map(hKey)]);
  stats.deleted = db.instrD.filter(isRead).length;
  db.instrD = db.instrD.filter((d) => !isRead(d));

  // free label of the pool: USED_FLAG and ASN_LAST_SEQ Null (K75-K76), not already on another row (the DR does not mark it)
  const taken = new Set(db.instrD.map((d) => d.CASE_NO).filter(Boolean) as string[]);
  const freeLabel = (sup: string, plant: string): string => {
    const own = db.labels.filter((l) => l.SUPPLIER_CD === sup && l.SUPPLIER_PLANT === plant);
    let l: CaseLabel | undefined = own.find((x) => x.USED_FLAG === null && x.ASN_LAST_SEQ === null && !taken.has(caseNoOf(x)));
    if (!l) {
      // B78: no free label, a new sequence is generated into the pool
      l = { SUPPLIER_CD: sup, SUPPLIER_PLANT: plant, INITIAL_PALETIZE_CD: 'X', CASE_LABEL_LAST_SEQ: nextSeq(own.map((x) => x.CASE_LABEL_LAST_SEQ)), USED_FLAG: null, ASN_LAST_SEQ: null, CREATED_BY: user };
      db.labels.push(l);
    }
    taken.add(caseNoOf(l));
    return caseNoOf(l);
  };

  // order of the customer orders: Simulasi_v3 A2-A11 / A27-A28 (newest Customer Order Date first, then the table order)
  const sorted = orders.map((a, i) => ({ a, i })).sort((x, y) => y.a.ORDER_DT.localeCompare(x.a.ORDER_DT) || x.i - y.i).map((x) => x.a);
  /** Open case per unit: [CASE_NO, pieces in it]; same CASE_NO until MOD PCS_CASE (Data_Map AZ59-AZ60). */
  const openCase = new Map<string, [string, number]>();
  const added: InstrD[] = [];
  const mappedLines = new Set<string>();
  try {
    for (const a of sorted) {
      const partLines: PraPart[] = xdockLines.filter((c) => c.PART_NO === a.SHIPPING_PART_NO);
      if (!partLines.length) continue; // no cross-dock PO of the part: no supplier for the _H / _D key
      // REMAIN_QTY >= A.9: the whole line on one PO line, never split (K48)
      const c = partLines.find((x) => (open.get(poKey(x)) ?? 0) >= a.ORDER_STATUS_QTY);
      if (c) open.set(poKey(c), (open.get(poKey(c)) ?? 0) - a.ORDER_STATUS_QTY);
      const m: PraManifest = manifestOf((c ?? partLines[0]).MANIFEST_NO)!;
      const [lsup, lplant] = labelOwner(m);
      const unit = hKey({ ORDER_DT: a.ORDER_DT, SHIPPING_PART_NO: a.SHIPPING_PART_NO, SUPPLIER_CD: m.SUPPLIER_CD, SUPPLIER_PLANT: m.SUPPLIER_PLANT });
      touchedUnits.add(unit);
      const pcsCase = pcsCaseOf(db, a.SHIPPING_PART_NO);
      for (let seq = 1; seq <= a.ORDER_STATUS_QTY; seq += 1) {
        let caseNo: string | null = null;
        if (c) {
          const cur = openCase.get(unit);
          if (cur && cur[1] < pcsCase) {
            cur[1] += 1;
            caseNo = cur[0];
          } else {
            caseNo = freeLabel(lsup, lplant);
            openCase.set(unit, [caseNo, 1]);
          }
        }
        added.push({
          ORDER_DT: a.ORDER_DT, SHIPPING_PART_NO: a.SHIPPING_PART_NO, SUPPLIER_CD: m.SUPPLIER_CD, SUPPLIER_PLANT: m.SUPPLIER_PLANT,
          CUSTOMER_ORDER_NO: a.CUSTOMER_ORDER_NO, DESTINATION_CD: a.DESTINATION_CD, DETAILED_ITEM_NO: a.DETAILED_ITEM_NO, SERIAL_NO: a.SERIAL_NO,
          SEQ_NO: String(seq).padStart(4, '0'), CUSTOMER_CD: a.CUSTOMER_CD, ORDER_TIME: a.ORDER_TIME, SUB_SUPP_CD: m.SUB_SUPP_CD, SUB_SUPP_PLANT: m.SUB_SUPP_PLANT,
          ORDER_STATUS_QTY: 1, PO_NO: c?.PO_NO ?? null, PO_ITEM: c?.PO_ITEM ?? null, MANIFEST_NO: c?.MANIFEST_NO ?? null, MANIFEST_ITEM: c?.MANIFEST_ITEM ?? null,
          PO_QTY: c ? 1 : 0, REMAINING_QTY: c ? 0 : 1, CASE_NO: caseNo, PO_STS: c ? '1' : '0', HOLD_STS: null, SUBMIT_ASN_STS: null, ALREADY_SUBMIT_STS: null,
          ASN_NO: null, SUB_MANIFEST_NO: null,
          ORDER_DT_REPLACEMENT: null, CUSTOMER_ORDER_NO_REPLACEMENT: null, DESTINATION_CD_REPLACEMENT: null, DETAILED_ITEM_NO_REPLACEMENT: null, SERIAL_NO_REPLACEMENT: null,
          ORDER_STATUS_QTY_REPLACEMENT: null, CANCEL_MAPPED_FLAG: null, CREATED_BY: user, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null,
        });
      }
      if (c) mappedLines.add(lineKey(a));
    }
  } catch {
    error('5.b', MSG.insertNg);
    return end(false);
  }
  db.instrD = [...db.instrD, ...added];
  stats.inserted = added.length;
  stats.withPo = added.filter((d) => d.PO_NO).length;
  stats.withoutPo = added.length - stats.withPo;

  // TB_R_INSTRUCTION_H of the units of this run: deleted and inserted again (Data_Map AX10-AZ32; HOLD_STS is not mapped: Null)
  const kept = db.instrH.filter((h) => !touchedUnits.has(hKey(h)));
  const rebuilt: InstrH[] = [...touchedUnits].flatMap((k) => {
    const rows = db.instrD.filter((d) => hKey(d) === k);
    if (!rows.length) return [];
    const first = rows[0];
    const withPo = rows.filter((d) => d.PO_NO).length;
    const mapped = rows.find((d) => d.MANIFEST_NO);
    const m = mapped ? manifestOf(mapped.MANIFEST_NO!) : db.praManifest.find((x) => x.CROSS_DOCK_FLAG === 'X' && x.SUPPLIER_CD === first.SUPPLIER_CD && db.praPart.some((c) => c.MANIFEST_NO === x.MANIFEST_NO && c.PART_NO === first.SHIPPING_PART_NO));
    const qty = rows.reduce((s, d) => s + d.ORDER_STATUS_QTY, 0);
    return [{
      ORDER_DT: first.ORDER_DT, SHIPPING_PART_NO: first.SHIPPING_PART_NO, SUPPLIER_CD: first.SUPPLIER_CD, SUPPLIER_PLANT: first.SUPPLIER_PLANT,
      ORDER_STATUS_QTY: qty, SUB_SUPP_CD: first.SUB_SUPP_CD, SUB_SUPP_PLANT: first.SUB_SUPP_PLANT,
      // CASE = SUM(A.9) / PCS_CASE (AZ20), a started case counts
      CASE: Math.ceil(qty / pcsCaseOf(db, first.SHIPPING_PART_NO)),
      DELIVERY_DATE: m?.DELIVERY_DT ?? at.slice(0, 10), SUB_ROUTE_CD: m?.SUB_ROUTE_CD ?? '', SUB_ROUTE_SEQ: m?.SUB_ROUTE_SEQ ?? '',
      // AZ25-BA27: 0 PO_NO Null, 1 PO_NO not Null, 2 partially Null
      SUBMIT_ASN_STS: withPo === 0 ? '0' : withPo === rows.length ? '1' : '2',
      HOLD_STS: null, ALREADY_SUBMIT_STS: null, CREATED_BY: user, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null,
    }];
  });
  db.instrH = [...kept, ...rebuilt];

  // H0253: PO_MAPPED_FLAG 'Y' (AZ91) on the lines that got their PO; a line without PO stays Null and is read again next run
  db.h0253 = db.h0253.map((a) => (mappedLines.has(lineKey(a)) ? { ...a, PO_MAPPED_FLAG: 'Y', CHANGED_BY: user, CHANGED_DT: at } : a));
  stats.mapped = mappedLines.size;

  info('5.a', MSG.insertOk);
  return end(true);
}
