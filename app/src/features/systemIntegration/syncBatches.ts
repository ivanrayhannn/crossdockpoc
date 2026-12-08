import { fromOraDt, toOraDt } from '../../data/seed';
import type { ActualDemandRow, DestinationRow, LogLine, OrderControlRow } from '../../types';

/**
 * Sync batches from the GTOPAS Surrounding DB to NSP, as pure functions over the tables (DR UISS rev 0.1):
 * XD13 Destination Master Sync, XD04 Actual Demand Summary Sync, XD08 Order Control Info to NSP.
 * Each run returns the new NSP table and the TB_R_LOG_D lines with the Logging_Message numbers and texts
 * (verbatim from the DR, typos included; the row counts go to the run summary, not into the log text).
 */

export type SyncBatchId = 'XD13' | 'XD04' | 'XD08';

export const BATCH_FN: Record<SyncBatchId | 'XD05', string> = {
  XD13: 'Destination Master Sync',
  XD04: 'Actual Demand Summary Sync',
  XD08: 'Order Control Info to NSP',
  XD05: 'DAD Volume Calculation',
};

/** CREATED_BY / CHANGED_BY written by the batch (Data_Map XD13 AZ24, XD04 AZ21, XD08 AZ61). */
export const BATCH_USER_OF: Record<SyncBatchId, string> = { XD13: 'Dest.Sync', XD04: 'ActDemand.Sync', XD08: 'OrderCtrl.Sync' };
/** Username batch parameter of Gen_Desc BK31 (the run user of the log); XD08 keeps the XD04 value 'ActDemand.Sync'. */
export const BATCH_PARAM_USER: Record<SyncBatchId, string> = { XD13: 'Dest.Sync', XD04: 'ActDemand.Sync', XD08: 'ActDemand.Sync' };

/** Result of one batch run: the log header data and its lines. */
export interface BatchRun {
  functionId: SyncBatchId | 'XD05';
  /** Batch ID / Process ID of the run (TB_R_LOG_H). */
  batchId: string;
  ok: boolean;
  startAt: string;
  endAt: string;
  lines: LogLine[];
  /** One-line result for the card / modal. */
  summary: string;
  inserted: number;
  updated: number;
}

/** Log writer of the shared batch template (Chain C): message 1 at start, 5 / 6 at the end. */
export function batchLog(functionId: BatchRun['functionId'], batchId: string, startAt: string) {
  const lines: LogLine[] = [{ type: 'Info', no: '1', text: `${BATCH_FN[functionId]} is started.` }];
  return {
    lines,
    info: (no: string, text: string) => lines.push({ type: 'Info', no, text }),
    error: (no: string, text: string) => lines.push({ type: 'Error', no, text: `Error found : ${text}` }),
    end(ok: boolean, summary: string, inserted = 0, updated = 0, endAt = startAt): BatchRun {
      lines.push({ type: 'Info', no: ok ? '5' : '6', text: `${batchId} is ${ok ? 'ended with success' : 'ended with error'}` });
      return { functionId, batchId, ok, startAt, endAt, lines, summary, inserted, updated };
    },
  };
}

/* ---------------------------------------------------------------- XD13 */

/** XD13: whole Surrounding table (no condition, no watermark), upsert by DESTINATION_CD, never deletes; audit 'Dest.Sync'. */
export function runXd13(surr: DestinationRow[], nsp: DestinationRow[], batchId: string, at: string): { run: BatchRun; nsp: DestinationRow[] } {
  const log = batchLog('XD13', batchId, at);
  log.info('2', 'Executing Insert data into table temp');
  if (!surr.length) {
    log.error('3.b', 'Data not exist from surrounding');
    return { run: log.end(false, 'No row in the Surrounding table'), nsp };
  }
  log.info('3.a', 'Data exist from surrounidng');
  log.info('4', 'Executing Insert or Update into permanet tabel');
  const next = nsp.map((r) => ({ ...r }));
  let ins = 0, upd = 0;
  for (const s of surr) {
    const cur = next.find((r) => r.DESTINATION_CD === s.DESTINATION_CD);
    const { DESTINATION_CD, CUSTOMER_CD, ORDER_TRANSPORTATION_CD, BO_INSTRUCTION_CD, DESTINATION_NAME_ENG, REGION_CD, COUNTRY_NAME_ENG } = s;
    const cols = { CUSTOMER_CD, ORDER_TRANSPORTATION_CD, BO_INSTRUCTION_CD, DESTINATION_NAME_ENG, REGION_CD, COUNTRY_NAME_ENG };
    if (cur) {
      Object.assign(cur, cols, { CHANGED_BY: BATCH_USER_OF.XD13, CHANGED_DT: at });
      upd += 1;
    } else {
      next.push({ DESTINATION_CD, ...cols, CREATED_BY: BATCH_USER_OF.XD13, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null });
      ins += 1;
    }
  }
  log.info('4.a', 'Succesfully Insert or Update into permanet tabel');
  return { run: log.end(true, `${surr.length} row(s) read (full table): ${ins} inserted, ${upd} updated`, ins, upd), nsp: next };
}

/* ---------------------------------------------------------------- XD04 */

export const adsKey = (r: ActualDemandRow) => `${r.GROUPING_BUYER_CD}|${r.GROUPING_PD_CD}|${r.ORDER_TYPE_GROUP}|${r.DEMAND_MONTH_YEAR}|${r.PART_NO}`;

/** Surrounding rows XD04 reads: CREATED_DT > VALUE of SURR.TB_M_SYSTEM RUNNING_DT / ACTUAL_DEMAND_RUNNING_DT / XD04 (Func_Flow BT27-BT30). */
export const xd04Source = (surr: ActualDemandRow[], watermark: string) => surr.filter((r) => r.CREATED_DT > fromOraDt(watermark));

/** XD04: delta by CREATED_DT, no row = ERROR (3.b), upsert on the 5-column key, new watermark = SystemDate at the batch start
 * (Data_Map AZ68), written in the TB_M_SYSTEM VALUE format. */
export function runXd04(surr: ActualDemandRow[], nsp: ActualDemandRow[], watermark: string, batchId: string, at: string): { run: BatchRun; nsp: ActualDemandRow[]; watermark: string | null } {
  const log = batchLog('XD04', batchId, at);
  log.info('2', 'Executing Insert data into table temp');
  const rows = xd04Source(surr, watermark);
  if (!rows.length) {
    log.error('3.b', 'Data not exist from surrounding');
    return { run: log.end(false, `No row with CREATED_DT > ${watermark}`), nsp, watermark: null };
  }
  log.info('3.a', 'Data exist from surrounidng');
  log.info('4', 'Executing Insert or Update into permanet tabel');
  const next = nsp.map((r) => ({ ...r }));
  const index = new Map(next.map((r) => [adsKey(r), r]));
  let ins = 0, upd = 0;
  for (const s of rows) {
    const cur = index.get(adsKey(s));
    if (cur) {
      Object.assign(cur, { MAD: s.MAD, DAD: s.DAD, EM_MS_FLAG: s.EM_MS_FLAG, CHANGED_BY: BATCH_USER_OF.XD04, CHANGED_DT: at });
      upd += 1;
    } else {
      const row = { ...s, CREATED_BY: BATCH_USER_OF.XD04, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null };
      next.push(row);
      index.set(adsKey(row), row);
      ins += 1;
    }
  }
  log.info('4.a', 'Succesfully Insert or Update into permanet tabel');
  const wm = toOraDt(at);
  return { run: log.end(true, `${rows.length} row(s) with CREATED_DT > ${watermark}: ${ins} inserted, ${upd} updated; watermark ${wm}`, ins, upd), nsp: next, watermark: wm };
}

/* ---------------------------------------------------------------- XD08 */

/** Key Update of XD08 (Func_Flow BT61-BT67, Data_Map CH72-CH78): 7 columns, SHIPPING_PART_NO not in it. */
export const ocKey = (r: OrderControlRow) =>
  [r.CUSTOMER_CD, r.CUSTOMER_ORDER_NO, r.ORDER_DT, r.ORDER_TIME, r.DESTINATION_CD, r.DETAILED_ITEM_NO, r.SERIAL_NO].join('|');

/** Status list of TB_M_SYSTEM ('7;2;6;' -> ['7', '2', '6']). */
export const splitList = (v: string) => v.split(';').map((x) => x.trim()).filter(Boolean);

/** Surrounding rows XD08 reads: INTF_UPDATE_DT > watermark AND ORDER_STATUS in the list (Func_Flow BT23-BT30). */
export const xd08Source = (surr: OrderControlRow[], watermark: string, statuses: string[]) =>
  surr.filter((r) => r.INTF_UPDATE_DT > fromOraDt(watermark) && statuses.includes(r.ORDER_STATUS));

/** What XD08 does with a source row (Func_Flow BT58-BT69): ORDER_STATUS 2 / 6 and the key exists = update, else insert. */
export const xd08Action = (s: OrderControlRow, exists: boolean): 'update' | 'insert' => (exists && (s.ORDER_STATUS === '2' || s.ORDER_STATUS === '6') ? 'update' : 'insert');

/** XD08: delta by INTF_UPDATE_DT and the status list; ORDER_STATUS IN ('2','6') on an existing key updates UPD_STATUS = A.4
 * (ORDER_TIME, Data_Map AM72) + UPDATE_*; every other row is inserted with HOLD_FLAG / PO_MAPPED_FLAG Null and UPD_STATUS blank.
 * An insert whose key already exists (status 7 re-sent) replaces that row: two rows with one key cannot exist. */
export function runXd08(surr: OrderControlRow[], nsp: OrderControlRow[], watermark: string, statusList: string, batchId: string, at: string): { run: BatchRun; nsp: OrderControlRow[]; watermark: string | null } {
  const log = batchLog('XD08', batchId, at);
  log.info('2', 'Executing Insert data into table temp');
  const statuses = splitList(statusList);
  const rows = xd08Source(surr, watermark, statuses);
  if (!rows.length) {
    log.error('3.b', 'Data not exist from surrounding');
    return { run: log.end(false, `No row with INTF_UPDATE_DT > ${watermark} and ORDER_STATUS in ${statusList}`), nsp, watermark: null };
  }
  log.info('3.a', 'Data exist from surrounidng');
  log.info('4', 'Executing Insert or Update into permanet tabel');
  const next = nsp.map((r) => ({ ...r }));
  let ins = 0, upd = 0, replaced = 0;
  for (const s of rows) {
    const i = next.findIndex((r) => ocKey(r) === ocKey(s));
    if (xd08Action(s, i >= 0) === 'update') {
      Object.assign(next[i], { UPD_STATUS: s.ORDER_TIME, CHANGED_DT: at, CHANGED_BY: BATCH_USER_OF.XD08 });
      upd += 1;
      continue;
    }
    const row: OrderControlRow = { ...s, HOLD_FLAG: null, PO_MAPPED_FLAG: null, UPD_STATUS: null, CREATE_DT: at, CREATE_BY: BATCH_USER_OF.XD08, CHANGED_DT: at, CHANGED_BY: BATCH_USER_OF.XD08 };
    if (i >= 0) {
      next[i] = row;
      replaced += 1;
    } else next.push(row);
    ins += 1;
  }
  log.info('4.a', 'Succesfully Insert or Update into permanet tabel');
  const wm = toOraDt(at);
  return { run: log.end(true, `${rows.length} row(s) read: ${ins} inserted${replaced ? ` (${replaced} on an existing key, row replaced)` : ''}, ${upd} updated (UPD_STATUS = ORDER_TIME); watermark ${wm}`, ins, upd), nsp: next, watermark: wm };
}
