/* XD09 Batch Mapping Customer Order PO (DR rev 0.1), pure: takes the tables, returns the new tables and the log.
   Func_Flow: 1-2 start log; 3 get customer orders (TB_R_H0253_ORDER_CONTROL_PRE ORDER_STATUS = '7' AND PO_MAPPED_FLAG IS
   NULL, BT21-BT22); 4 delete the not submitted TB_R_INSTRUCTION_D rows of lines cancelled in GTOPAS (UPD_STATUS '2',
   ALREADY_SUBMIT_STS <> '1', 6-column key BT43-CJ62); 5 get the cross-dock PO lines (CROSS_DOCK_FLAG 'X', PART_NO = the
   order part, used POs excluded, ORDER BY PO_DT ASC, REMAIN_QTY >= order qty: Data_Map K47-K48); 6 delete the not
   submitted rows and insert them again (Data_Map): one _D row per piece, CASE_NO from the TB_R_CASE_LABEL_LAST_SEQ pool,
   same CASE_NO until PCS_CASE pieces, HOLD_STS Null; one _H row per ORDER_DT + part + supplier / plant with
   SUBMIT_ASN_STS 0 / 1 / 2; then PO_MAPPED_FLAG = 'Y'; 7 / 8 end log.
   Aligned with deliverables/dev_brief/XD09_Dev_Brief_NET48_MVC5.md: D1 held rows (HOLD_STS '1') kept, but (user decision,
   replaces D1 for held rows not submitted) Re-Map first releases their PO: PO_NO / PO_ITEM / MANIFEST_NO / MANIFEST_ITEM
   Null, PO_QTY 0, so the released qty is open again for the other lines (D5 / D4 / D3 / D2); HOLD_STS, CASE_NO, SEQ_NO
   kept, row not deleted, no new PO while held. Afterwards no row has PO_NO <> '' AND HOLD_STS '1' AND not submitted
   (the check of XD10 [Create ASN]). D2 label owner / new
   base-36 label / C80 error, D3 no split, open qty of 2.4.1, D5 order of the lines, A5 / A7 / A11, _H HOLD_STS kept. */

import { caseNoOf, hKey, isHeld, lineKey, pcsCaseOf, stamp, type BatchLine, type CaseLabel, type Db, type H0253Row, type InstrD, type InstrH, type PraManifest, type PraPart } from './data';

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
  stats: { orders: number; released: number; cancelledDeleted: number; deleted: number; inserted: number; withPo: number; withoutPo: number; mapped: number; newLabels: number };
}

/** Batch ID of a run (TB_R_LOG_H PROCESS_ID): yyyymmddhhmmss. */
export function batchIdOf(d: Date): string {
  return stamp(d).replace(/[- :]/g, '');
}

/** Next two-character label sequence in base 36 ('EY' -> 'EZ', 'EZ' -> 'F0'); null past 'ZZ' (brief 2.4.3, A11). */
export function nextSeq(seq: string): string | null {
  const n = parseInt(seq, 36) + 1;
  return n > 35 * 36 + 35 ? null : n.toString(36).toUpperCase().padStart(2, '0');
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
  const stats = { orders: 0, released: 0, cancelledDeleted: 0, deleted: 0, inserted: 0, withPo: 0, withoutPo: 0, mapped: 0, newLabels: 0 };
  const end = (ok: boolean): Xd09Result => {
    if (ok) info('6', MSG.endOk(batchId));
    else info('7', MSG.endNg(batchId));
    // step 9: on an error every change of steps 3-8 is rolled back (the source tables are returned)
    return { ok, batchId, lines, startAt: at, endAt: at, db: ok ? db : src, stats };
  };
  const notSubmitted = (d: InstrD) => d.ALREADY_SUBMIT_STS !== '1';
  // brief 2.1: "not held" = ISNULL(HOLD_STS, '') <> '1' (D1); held rows are never deleted or mapped again
  const notHeld = (d: InstrD) => !isHeld(d.HOLD_STS);

  // 1-2: start, order lines
  info('1', MSG.start(XD09_FN));
  info('2', MSG.getOrder);
  // release the PO of the held, not submitted rows (user decision replacing D1 for these rows): the row keeps HOLD_STS '1',
  // CASE_NO and SEQ_NO and is not deleted; its PO qty is open again (2.4.1) and goes to the next lines in D5 order. Its
  // order line has a row without PO now, so PO_MAPPED_FLAG goes back to Null and the line is read (step 8 rule).
  const toRelease = (d: InstrD) => isHeld(d.HOLD_STS) && notSubmitted(d) && !!(d.PO_NO || d.PO_ITEM || d.MANIFEST_NO || d.MANIFEST_ITEM || d.PO_QTY);
  const releasedRows = db.instrD.filter(toRelease);
  const releasedUnits = releasedRows.map(hKey);
  const releasedLines = new Set(releasedRows.map(lineKey));
  stats.released = releasedRows.length;
  db.instrD = db.instrD.map((d) => (toRelease(d)
    ? { ...d, PO_NO: null, PO_ITEM: null, MANIFEST_NO: null, MANIFEST_ITEM: null, PO_QTY: 0, REMAINING_QTY: d.ORDER_STATUS_QTY, PO_STS: '0', CHANGED_BY: user, CHANGED_DT: at }
    : d));
  db.h0253 = db.h0253.map((a) => (releasedLines.has(lineKey(a)) && a.PO_MAPPED_FLAG !== null ? { ...a, PO_MAPPED_FLAG: null, CHANGED_BY: user, CHANGED_DT: at } : a));
  const orders = orderLinesOf(db);
  stats.orders = orders.length;
  if (!orders.length) {
    error('3.b', MSG.orderNg);
    return end(false);
  }
  info('3.a', MSG.orderOk);

  // 3: cancel check, not submitted and not held _D rows of lines cancelled in GTOPAS (A1)
  const cancelled = db.h0253.filter((a) => a.UPD_STATUS === '2');
  const isCancelled = (d: InstrD) => notSubmitted(d) && notHeld(d) && cancelled.some((a) => sameCancelKey(d, a));
  const cancelUnits = db.instrD.filter(isCancelled).map(hKey);
  stats.cancelledDeleted = cancelUnits.length;
  db.instrD = db.instrD.filter((d) => !isCancelled(d));

  // 4: cross-dock PO lines of the ordered parts, ORDER BY PO_DT, PO_NO, MANIFEST_ITEM
  info('4', MSG.getPo);
  const readKeys = new Set(orders.map(lineKey));
  const isRead = (d: InstrD) => readKeys.has(lineKey(d)) && notSubmitted(d) && notHeld(d);
  const manifestOf = (no: string) => db.praManifest.find((m) => m.MANIFEST_NO === no);
  const poKey = (c: { MANIFEST_NO: string | null; MANIFEST_ITEM: string | null }) => `${c.MANIFEST_NO}|${c.MANIFEST_ITEM}`;
  const poOrder = (x: { MANIFEST_NO: string; PO_NO: string; MANIFEST_ITEM: string }, y: { MANIFEST_NO: string; PO_NO: string; MANIFEST_ITEM: string }) =>
    manifestOf(x.MANIFEST_NO)!.PO_DT.localeCompare(manifestOf(y.MANIFEST_NO)!.PO_DT) || x.PO_NO.localeCompare(y.PO_NO) || x.MANIFEST_ITEM.localeCompare(y.MANIFEST_ITEM);
  const parts = new Set(orders.map((a) => a.SHIPPING_PART_NO));
  const xdockLines = db.praPart.filter((c) => parts.has(c.PART_NO) && manifestOf(c.MANIFEST_NO)?.CROSS_DOCK_FLAG === 'X').sort(poOrder);
  // 2.4.1 (D4): open qty = REMAIN_QTY - SUM(PO_QTY) of the not submitted rows that remain after step 5 (held rows and
  // rows of lines not read); submitted rows are already off REMAIN_QTY
  const open = new Map<string, number>();
  for (const c of xdockLines) open.set(poKey(c), c.REMAIN_QTY);
  for (const d of db.instrD) if (d.MANIFEST_NO && notSubmitted(d) && !isRead(d) && open.has(poKey(d))) open.set(poKey(d), open.get(poKey(d))! - d.PO_QTY);
  if (!xdockLines.some((c) => open.get(poKey(c))! > 0)) {
    error('4.b', MSG.poNg);
    return end(false);
  }
  info('4.a', MSG.poOk);

  // 5: delete the not submitted, not held rows of the lines read
  info('5', MSG.insert);
  const touchedUnits = new Set([...releasedUnits, ...cancelUnits, ...db.instrD.filter(isRead).map(hKey)]);
  stats.deleted = db.instrD.filter(isRead).length;
  db.instrD = db.instrD.filter((d) => !isRead(d));

  // D2: label of the owner (sub supplier, else supplier). (a) free label: USED_FLAG and ASN_LAST_SEQ Null and its CASE_NO
  // on no _D row, the lowest sequence; (b) owner has rows, none free: new label = highest sequence + 1 (2.4.3, A11);
  // (c) owner has no row: error 5.b (A10: palletize '-')
  const taken = new Set(db.instrD.map((d) => d.CASE_NO).filter(Boolean) as string[]);
  const takeLabel = (sup: string, plant: string): string => {
    const own = db.labels.filter((l) => l.SUPPLIER_CD === sup && l.SUPPLIER_PLANT === plant).sort((x, y) => x.CASE_LABEL_LAST_SEQ.localeCompare(y.CASE_LABEL_LAST_SEQ));
    if (!own.length) throw new Error(`No Data CaseLable Available for Supplier/Sub Code ${sup}, Supplier/Sub Plant ${plant}, Palletize Code -`);
    let l: CaseLabel | undefined = own.find((x) => x.USED_FLAG === null && x.ASN_LAST_SEQ === null && !taken.has(caseNoOf(x)));
    if (!l) {
      const top = own[own.length - 1];
      const seq = nextSeq(top.CASE_LABEL_LAST_SEQ);
      if (!seq) throw new Error(`Case label sequence is full for ${sup} / ${plant} / ${top.INITIAL_PALETIZE_CD}`);
      l = { SUPPLIER_CD: sup, SUPPLIER_PLANT: plant, INITIAL_PALETIZE_CD: top.INITIAL_PALETIZE_CD, CASE_LABEL_LAST_SEQ: seq, USED_FLAG: null, ASN_LAST_SEQ: null, CREATED_BY: user };
      db.labels.push(l);
      stats.newLabels += 1;
    }
    taken.add(caseNoOf(l));
    return caseNoOf(l);
  };

  // D5: ORDER_DT descending, then CUSTOMER_ORDER_NO, DETAILED_ITEM_NO, SERIAL_NO, DESTINATION_CD ascending
  const sorted = [...orders].sort((x, y) =>
    y.ORDER_DT.localeCompare(x.ORDER_DT) || x.CUSTOMER_ORDER_NO.localeCompare(y.CUSTOMER_ORDER_NO) || x.DETAILED_ITEM_NO.localeCompare(y.DETAILED_ITEM_NO) ||
    x.SERIAL_NO.localeCompare(y.SERIAL_NO) || x.DESTINATION_CD.localeCompare(y.DESTINATION_CD));
  /** Open case per unit: [CASE_NO, pieces in it]; a case runs on over the next order line of the same unit (2.4.2). */
  const openCase = new Map<string, [string, number]>();
  const added: InstrD[] = [];
  try {
    for (const a of sorted) {
      const partLines: PraPart[] = xdockLines.filter((c) => c.PART_NO === a.SHIPPING_PART_NO);
      if (!partLines.length) continue; // no cross-dock PO of the part: no supplier for the _H / _D key
      // A7: held rows of the line stay; only the rest is inserted, SEQ_NO after the highest kept one
      const held = db.instrD.filter((d) => lineKey(d) === lineKey(a) && isHeld(d.HOLD_STS));
      const need = a.ORDER_STATUS_QTY - held.length;
      if (need <= 0) continue;
      const startSeq = held.reduce((mx, d) => Math.max(mx, Number(d.SEQ_NO) || 0), 0);
      // D3: the whole need on the first PO line with open qty >= need, never split
      const c = partLines.find((x) => open.get(poKey(x))! >= need);
      if (c) open.set(poKey(c), open.get(poKey(c))! - need);
      const m: PraManifest = manifestOf((c ?? partLines[0]).MANIFEST_NO)!;
      const [lsup, lplant] = labelOwner(m);
      const unit = hKey({ ORDER_DT: a.ORDER_DT, SHIPPING_PART_NO: a.SHIPPING_PART_NO, SUPPLIER_CD: m.SUPPLIER_CD, SUPPLIER_PLANT: m.SUPPLIER_PLANT });
      touchedUnits.add(unit);
      const pcsCase = pcsCaseOf(db, a.SHIPPING_PART_NO);
      for (let i = 1; i <= need; i += 1) {
        let caseNo: string | null = null;
        if (c) {
          const cur = openCase.get(unit);
          if (cur && cur[1] < pcsCase) {
            cur[1] += 1;
            caseNo = cur[0];
          } else {
            caseNo = takeLabel(lsup, lplant);
            openCase.set(unit, [caseNo, 1]);
          }
        }
        added.push({
          ORDER_DT: a.ORDER_DT, SHIPPING_PART_NO: a.SHIPPING_PART_NO, SUPPLIER_CD: m.SUPPLIER_CD, SUPPLIER_PLANT: m.SUPPLIER_PLANT,
          CUSTOMER_ORDER_NO: a.CUSTOMER_ORDER_NO, DESTINATION_CD: a.DESTINATION_CD, DETAILED_ITEM_NO: a.DETAILED_ITEM_NO, SERIAL_NO: a.SERIAL_NO,
          SEQ_NO: String(startSeq + i).padStart(4, '0'), CUSTOMER_CD: a.CUSTOMER_CD, ORDER_TIME: a.ORDER_TIME, SUB_SUPP_CD: m.SUB_SUPP_CD, SUB_SUPP_PLANT: m.SUB_SUPP_PLANT,
          ORDER_STATUS_QTY: 1, PO_NO: c?.PO_NO ?? null, PO_ITEM: c?.PO_ITEM ?? null, MANIFEST_NO: c?.MANIFEST_NO ?? null, MANIFEST_ITEM: c?.MANIFEST_ITEM ?? null,
          PO_QTY: c ? 1 : 0, REMAINING_QTY: c ? 0 : 1, CASE_NO: caseNo, PO_STS: c ? '1' : '0', HOLD_STS: null, SUBMIT_ASN_STS: null, ALREADY_SUBMIT_STS: null,
          ASN_NO: null, SUB_MANIFEST_NO: null,
          ORDER_DT_REPLACEMENT: null, CUSTOMER_ORDER_NO_REPLACEMENT: null, DESTINATION_CD_REPLACEMENT: null, DETAILED_ITEM_NO_REPLACEMENT: null, SERIAL_NO_REPLACEMENT: null,
          ORDER_STATUS_QTY_REPLACEMENT: null, CANCEL_MAPPED_FLAG: null, CREATED_BY: user, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null,
        });
      }
    }
  } catch (e) {
    // A4: 5.b "Error found : {text}" (D2 c, A11 or the error of the insert)
    error('5.b', `Error found : ${e instanceof Error ? e.message : MSG.insertNg}`);
    return end(false);
  }
  db.instrD = [...db.instrD, ...added];
  stats.inserted = added.length;
  stats.withPo = added.filter((d) => d.PO_NO).length;
  stats.withoutPo = added.length - stats.withPo;

  // 7 (brief 2.5): rebuild _H of every unit touched in steps 3, 5, 6; HOLD_STS of the deleted row is kept (part hold)
  const oldH = new Map(db.instrH.map((h) => [hKey(h), h] as const));
  const kept = db.instrH.filter((h) => !touchedUnits.has(hKey(h)));
  const rebuilt: InstrH[] = [...touchedUnits].flatMap((k) => {
    const rows = db.instrD.filter((d) => hKey(d) === k);
    if (!rows.length) return [];
    const first = rows[0];
    const withPo = rows.filter((d) => d.PO_NO).length;
    // A5: manifest of the unit's row with a PO, lowest PO_DT, PO_NO, MANIFEST_ITEM; else the first PO line of the part and supplier
    const poRows = rows.filter((d) => d.MANIFEST_NO && manifestOf(d.MANIFEST_NO))
      .map((d) => ({ MANIFEST_NO: d.MANIFEST_NO!, PO_NO: d.PO_NO ?? '', MANIFEST_ITEM: d.MANIFEST_ITEM ?? '' })).sort(poOrder);
    const fallback = db.praPart.filter((c) => c.PART_NO === first.SHIPPING_PART_NO && manifestOf(c.MANIFEST_NO)?.CROSS_DOCK_FLAG === 'X' &&
      manifestOf(c.MANIFEST_NO)!.SUPPLIER_CD === first.SUPPLIER_CD && manifestOf(c.MANIFEST_NO)!.SUPPLIER_PLANT === first.SUPPLIER_PLANT).sort(poOrder);
    const src0 = poRows[0] ?? fallback[0];
    const m = src0 ? manifestOf(src0.MANIFEST_NO) : undefined;
    const qty = rows.reduce((s, d) => s + d.ORDER_STATUS_QTY, 0);
    return [{
      ORDER_DT: first.ORDER_DT, SHIPPING_PART_NO: first.SHIPPING_PART_NO, SUPPLIER_CD: first.SUPPLIER_CD, SUPPLIER_PLANT: first.SUPPLIER_PLANT,
      ORDER_STATUS_QTY: qty, SUB_SUPP_CD: first.SUB_SUPP_CD, SUB_SUPP_PLANT: first.SUB_SUPP_PLANT,
      // A3: CEILING(qty / PCS_CASE)
      CASE: Math.ceil(qty / pcsCaseOf(db, first.SHIPPING_PART_NO)),
      DELIVERY_DATE: m ? m.DELIVERY_DT.slice(0, 10) : at.slice(0, 10), SUB_ROUTE_CD: m?.SUB_ROUTE_CD ?? '', SUB_ROUTE_SEQ: m?.SUB_ROUTE_SEQ ?? '',
      // '0' no row with PO, '1' all, '2' some
      SUBMIT_ASN_STS: withPo === 0 ? '0' : withPo === rows.length ? '1' : '2',
      HOLD_STS: oldH.get(k)?.HOLD_STS ?? null, ALREADY_SUBMIT_STS: null, CREATED_BY: user, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null,
    }];
  });
  db.instrH = [...kept, ...rebuilt];

  // 8: PO_MAPPED_FLAG 'Y' on the lines read whose _D rows (at least one) all have a PO; the others stay Null and are read again
  // (a line with a held row has a row without PO, so it stays Null while held)
  const mappedLines = new Set(orders.map(lineKey).filter((k) => {
    const rows = db.instrD.filter((d) => lineKey(d) === k);
    return rows.length > 0 && rows.every((d) => d.PO_NO);
  }));
  db.h0253 = db.h0253.map((a) => (mappedLines.has(lineKey(a)) ? { ...a, PO_MAPPED_FLAG: 'Y', CHANGED_BY: user, CHANGED_DT: at } : a));
  stats.mapped = mappedLines.size;

  info('5.a', MSG.insertOk);
  return end(true);
}
