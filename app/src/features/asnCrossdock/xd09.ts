/* XD09 Batch Mapping Customer Order PO (DR rev 0.1, D6), pure: takes the tables, returns the new tables and the log.
   Steps (Func_Flow): 1 start log; 2-3 get customer orders (TB_R_H0253_ORDER_CONTROL_PRE ORDER_STATUS '7', not mapped to
   a submitted ASN, not on HOLD_FLAG, not cancelled); cancel clean-up (unsubmitted _D rows of lines with UPD_STATUS '2');
   4 get the cross-dock POs (TB_R_PRA_DAILY_ORDER_MANIFEST CROSS_DOCK_FLAG 'X' + _PART, open qty); 5 delete the
   unsubmitted, not held instruction rows and insert them again (FIFO: oldest Customer Order Date first, PO_DT ASC),
   one TB_R_INSTRUCTION_D row per piece (SEQ_NO), CASE_NO from the TB_R_CASE_LABEL_LAST_SEQ pool, one
   TB_R_INSTRUCTION_H row per Customer Order Date + Part + Supplier / Plant with SUBMIT_ASN_STS 0 / 1 / 2; then
   PO_MAPPED_FLAG 'Y'; 6 / 7 end log. Held rows (HOLD_STS '1' on _D or on its _H) and submitted rows are kept as they are. */

import { caseNoOf, hKey, isHeld, lineKey, pcsCaseOf, stamp, type BatchLine, type CaseLabel, type Db, type H0253Row, type InstrD, type InstrH, type PraManifest, type PraPart } from './data';

export const XD09_FN = 'XD09_UISS_Batch_MappingCustomerOrderPO';

/** Logging_Message texts of the DR (message no -> text; {0} filled by the caller). */
const MSG = {
  start: (fn: string) => `${fn} is started.`,
  getOrder: 'Executing Get Data Customer Order process',
  orderOk: 'Data order customer exist',
  orderNg: 'Error found : Data order customer not exist',
  getPo: 'Executing Get data PO Supplier process',
  poOk: 'Data PO Supplier exist',
  poNg: 'Error found : Data PO Supplier not exist',
  insert: 'Executing Insert data into table temporary process',
  insertOk: 'Succesfully Insert data into table temporary',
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
  stats: { orders: number; cancelledDeleted: number; deleted: number; kept: number; inserted: number; withPo: number; withoutPo: number; units: number };
}

/** Batch ID of a run (TB_R_LOG_H PROCESS_ID): yyyymmddhhmmss. */
export function batchIdOf(d: Date): string {
  return stamp(d).replace(/[- :]/g, '');
}

/** Next two-character label sequence in base 36 ('EY' -> 'EZ'), used when the pool has no free label (B78). */
function nextSeq(seqs: string[]): string {
  const max = seqs.reduce((m, s) => Math.max(m, parseInt(s, 36) || 0), 0);
  return (max + 1).toString(36).toUpperCase().padStart(2, '0');
}

/** Supplier / plant whose labels are used: the sub supplier when the manifest has one, else the supplier (Data_Map K73-K74). */
export function labelOwner(m: { SUPPLIER_CD: string; SUPPLIER_PLANT: string; SUB_SUPP_CD: string | null; SUB_SUPP_PLANT: string | null }): [string, string] {
  return m.SUB_SUPP_CD ? [m.SUB_SUPP_CD, m.SUB_SUPP_PLANT ?? ''] : [m.SUPPLIER_CD, m.SUPPLIER_PLANT];
}

/** Customer order lines XD09 maps (step 3): status 7, PO_MAPPED_FLAG Null or 'Y' (draft, re-mapped at each run; '1' = in a
 * submitted ASN or covered by a Change Order), HOLD_FLAG not 'Y', not cancelled (UPD_STATUS '2'). */
export function orderLinesOf(db: Db): H0253Row[] {
  return db.h0253.filter((a) => a.ORDER_STATUS === '7' && (a.PO_MAPPED_FLAG === null || a.PO_MAPPED_FLAG === 'Y') && a.HOLD_FLAG !== 'Y' && a.UPD_STATUS !== '2');
}

const sameLine = (d: InstrD, a: H0253Row) =>
  d.ORDER_DT === a.ORDER_DT && d.SHIPPING_PART_NO === a.SHIPPING_PART_NO && d.CUSTOMER_ORDER_NO === a.CUSTOMER_ORDER_NO && d.DESTINATION_CD === a.DESTINATION_CD &&
  d.DETAILED_ITEM_NO === a.DETAILED_ITEM_NO && d.SERIAL_NO === a.SERIAL_NO && d.CUSTOMER_CD === a.CUSTOMER_CD && d.ORDER_TIME === a.ORDER_TIME;

export function runXd09(src: Db, user: string, now = new Date()): Xd09Result {
  const db: Db = structuredClone(src);
  const batchId = batchIdOf(now);
  const at = stamp(now);
  const lines: BatchLine[] = [];
  const info = (no: string, text: string) => lines.push({ type: 'Info', no, text });
  const error = (no: string, text: string) => lines.push({ type: 'Error', no, text });
  const stats = { orders: 0, cancelledDeleted: 0, deleted: 0, kept: 0, inserted: 0, withPo: 0, withoutPo: 0, units: 0 };
  const end = (ok: boolean): Xd09Result => {
    if (ok) info('6', MSG.endOk(batchId));
    else info('7', MSG.endNg(batchId));
    return { ok, batchId, lines, startAt: at, endAt: stamp(), db: ok ? db : src, stats };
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

  // cancel clean-up (Func_Flow BS37-BT64): unsubmitted rows of lines cancelled in GTOPAS
  const cancelled = db.h0253.filter((a) => a.UPD_STATUS === '2');
  const before = db.instrD.length;
  db.instrD = db.instrD.filter((d) => d.ALREADY_SUBMIT_STS === '1' || !cancelled.some((a) => sameLine(d, a)));
  stats.cancelledDeleted = before - db.instrD.length;

  // 4: cross-dock POs of the ordered parts
  info('4', MSG.getPo);
  const parts = new Set(orders.map((a) => a.SHIPPING_PART_NO));
  const manifestOf = (no: string) => db.praManifest.find((m) => m.MANIFEST_NO === no);
  const poLines = db.praPart
    .filter((c) => parts.has(c.PART_NO) && manifestOf(c.MANIFEST_NO)?.CROSS_DOCK_FLAG === 'X')
    .sort((x, y) => (manifestOf(x.MANIFEST_NO)!.PO_DT.localeCompare(manifestOf(y.MANIFEST_NO)!.PO_DT)) || x.PO_NO.localeCompare(y.PO_NO) || x.MANIFEST_ITEM.localeCompare(y.MANIFEST_ITEM));
  if (!poLines.length) {
    error('4.b', MSG.poNg);
    return end(false);
  }
  info('4.a', MSG.poOk);

  // 5: delete the unsubmitted, not held rows; keep submitted and held rows
  info('5', MSG.insert);
  const kept = db.instrD.filter((d) => d.ALREADY_SUBMIT_STS === '1' || isHeld(db, d));
  stats.deleted = db.instrD.length - kept.length;
  stats.kept = kept.filter((d) => d.ALREADY_SUBMIT_STS !== '1').length;
  db.instrD = kept;

  // open qty of a PO line = REMAIN_QTY minus the pcs of kept unsubmitted rows (submitted pcs are already out of REMAIN_QTY)
  const open = new Map<string, number>();
  const poKey = (c: { MANIFEST_NO: string | null; MANIFEST_ITEM: string | null }) => `${c.MANIFEST_NO}|${c.MANIFEST_ITEM}`;
  for (const c of poLines) open.set(poKey(c), c.REMAIN_QTY);
  for (const d of kept) if (d.ALREADY_SUBMIT_STS !== '1' && d.PO_NO) open.set(poKey(d), (open.get(poKey(d)) ?? 0) - d.PO_QTY);

  // labels already on a row of the draft are not free (XD09 does not mark the pool, Data_Map K75-K76)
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

  // FIFO: oldest Customer Order Date first, then the H0253 key order
  const sorted = [...orders].sort((x, y) => x.ORDER_DT.localeCompare(y.ORDER_DT) || lineKey(x).localeCompare(lineKey(y)));
  /** Open case per unit + destination: [CASE_NO, pcs in it] (a case never mixes destinations). */
  const openCase = new Map<string, [string, number]>();
  const added: InstrD[] = [];
  try {
    for (const a of sorted) {
      const partPos = poLines.filter((c) => c.PART_NO === a.SHIPPING_PART_NO);
      if (!partPos.length) continue; // no cross-dock PO of the part: no supplier, the line cannot be inserted (R5)
      const lineRows = db.instrD.filter((d) => sameLine(d, a));
      let need = a.ORDER_STATUS_QTY - lineRows.reduce((s, d) => s + d.ORDER_STATUS_QTY, 0);
      let seq = lineRows.reduce((m, d) => Math.max(m, Number(d.SEQ_NO)), 0);
      const pcsCase = pcsCaseOf(db, a.SHIPPING_PART_NO);
      while (need > 0) {
        const c: PraPart | undefined = partPos.find((x) => (open.get(poKey(x)) ?? 0) > 0);
        const m: PraManifest = manifestOf((c ?? partPos[0]).MANIFEST_NO)!;
        const [lsup, lplant] = labelOwner(m);
        let caseNo: string | null = null;
        if (c) {
          open.set(poKey(c), (open.get(poKey(c)) ?? 0) - 1);
          const ck = `${hKey({ ORDER_DT: a.ORDER_DT, SHIPPING_PART_NO: a.SHIPPING_PART_NO, SUPPLIER_CD: m.SUPPLIER_CD, SUPPLIER_PLANT: m.SUPPLIER_PLANT })}|${a.DESTINATION_CD}`;
          const cur = openCase.get(ck);
          // same CASE_NO until PCS_CASE pcs (Data_Map AZ60)
          if (cur && cur[1] < pcsCase) {
            cur[1] += 1;
            caseNo = cur[0];
          } else {
            caseNo = freeLabel(lsup, lplant);
            openCase.set(ck, [caseNo, 1]);
          }
        }
        seq += 1;
        added.push({
          ORDER_DT: a.ORDER_DT, SHIPPING_PART_NO: a.SHIPPING_PART_NO, SUPPLIER_CD: m.SUPPLIER_CD, SUPPLIER_PLANT: m.SUPPLIER_PLANT,
          CUSTOMER_ORDER_NO: a.CUSTOMER_ORDER_NO, DESTINATION_CD: a.DESTINATION_CD, DETAILED_ITEM_NO: a.DETAILED_ITEM_NO, SERIAL_NO: a.SERIAL_NO,
          SEQ_NO: String(seq).padStart(4, '0'), CUSTOMER_CD: a.CUSTOMER_CD, ORDER_TIME: a.ORDER_TIME, SUB_SUPP_CD: m.SUB_SUPP_CD, SUB_SUPP_PLANT: m.SUB_SUPP_PLANT,
          ORDER_STATUS_QTY: 1, PO_NO: c?.PO_NO ?? null, PO_ITEM: c?.PO_ITEM ?? null, MANIFEST_NO: c?.MANIFEST_NO ?? null, MANIFEST_ITEM: c?.MANIFEST_ITEM ?? null,
          PO_QTY: c ? 1 : 0, REMAINING_QTY: c ? 0 : 1, CASE_NO: caseNo, PO_STS: c ? '1' : '0', HOLD_STS: null, ALREADY_SUBMIT_STS: null, ASN_NO: null, SUB_MANIFEST_NO: null,
          ORDER_DT_REPLACEMENT: null, CUSTOMER_ORDER_NO_REPLACEMENT: null, DESTINATION_CD_REPLACEMENT: null, DETAILED_ITEM_NO_REPLACEMENT: null, SERIAL_NO_REPLACEMENT: null,
          ORDER_STATUS_QTY_REPLACEMENT: null, REPLACEMENT_STS: null, CREATED_BY: user, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null,
        });
        need -= 1;
      }
    }
  } catch {
    error('5.b', MSG.insertNg);
    return end(false);
  }
  db.instrD = [...db.instrD, ...added];
  stats.inserted = added.length;
  stats.withPo = added.filter((d) => d.PO_NO).length;
  stats.withoutPo = added.length - stats.withPo;

  // TB_R_INSTRUCTION_H: one row per unit, rebuilt from its rows; HOLD_STS and CREATED_* of an existing row are kept
  const units = new Map<string, InstrD[]>();
  for (const d of db.instrD) units.set(hKey(d), [...(units.get(hKey(d)) ?? []), d]);
  db.instrH = [...units.entries()].map(([k, rows]) => {
    const old = src.instrH.find((h) => hKey(h) === k);
    const first = rows[0];
    const todo = rows.filter((d) => d.ALREADY_SUBMIT_STS !== '1');
    const withPo = todo.filter((d) => d.PO_NO).length;
    const mapped = rows.find((d) => d.MANIFEST_NO);
    const m = mapped ? manifestOf(mapped.MANIFEST_NO!) : db.praManifest.find((x) => x.CROSS_DOCK_FLAG === 'X' && x.SUPPLIER_CD === first.SUPPLIER_CD && db.praPart.some((c) => c.MANIFEST_NO === x.MANIFEST_NO && c.PART_NO === first.SHIPPING_PART_NO));
    const qty = rows.reduce((s, d) => s + d.ORDER_STATUS_QTY, 0);
    const h: InstrH = {
      ORDER_DT: first.ORDER_DT, SHIPPING_PART_NO: first.SHIPPING_PART_NO, SUPPLIER_CD: first.SUPPLIER_CD, SUPPLIER_PLANT: first.SUPPLIER_PLANT,
      ORDER_STATUS_QTY: qty, SUB_SUPP_CD: first.SUB_SUPP_CD, SUB_SUPP_PLANT: first.SUB_SUPP_PLANT, CASE: Math.ceil(qty / pcsCaseOf(db, first.SHIPPING_PART_NO)),
      DELIVERY_DATE: m?.DELIVERY_DT ?? old?.DELIVERY_DATE ?? at.slice(0, 10), SUB_ROUTE_CD: m?.SUB_ROUTE_CD ?? '', SUB_ROUTE_SEQ: m?.SUB_ROUTE_SEQ ?? '',
      // Data_Map AZ25-BA27: 0 no PO, 1 every pc has a PO, 2 partial (over the rows not yet submitted)
      SUBMIT_ASN_STS: withPo === 0 ? '0' : withPo === todo.length ? '1' : '2',
      HOLD_STS: old?.HOLD_STS ?? null, ALREADY_SUBMIT_STS: todo.length === 0 ? '1' : null,
      CREATED_BY: old?.CREATED_BY ?? user, CREATED_DT: old?.CREATED_DT ?? at,
      CHANGED_BY: old ? user : null, CHANGED_DT: old ? at : null,
    };
    return h;
  });
  stats.units = db.instrH.filter((h) => h.ALREADY_SUBMIT_STS !== '1').length;

  // H0253: PO_MAPPED_FLAG 'Y' on the lines that got rows (Data_Map AZ91)
  const touched = new Set(added.map((d) => lineKey(d)));
  db.h0253 = db.h0253.map((a) => (touched.has(lineKey(a)) && a.PO_MAPPED_FLAG !== '1' ? { ...a, PO_MAPPED_FLAG: 'Y', CHANGED_BY: user, CHANGED_DT: at } : a));

  info('5.a', MSG.insertOk);
  return end(true);
}
