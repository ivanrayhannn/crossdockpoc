import type { ActualDemandRow, DestinationRow, LogLine, OrderControlRow } from '../../types';

/**
 * Sync batches from the GTOPAS Surrounding DB to NSP, as pure functions over the tables (DR UISS rev 0.1):
 * XD13 Destination Master Sync, XD04 Actual Demand Summary Sync, XD08 Order Control Info to NSP.
 * Each run returns the new NSP table and the TB_R_LOG_D lines with the Logging_Message numbers and texts
 * (texts verbatim from the DR, typos included; counts are added after ' : ').
 */

export type SyncBatchId = 'XD13' | 'XD04' | 'XD08';

export const BATCH_FN: Record<SyncBatchId | 'XD05', string> = {
  XD13: 'Destination Master Sync',
  XD04: 'Actual Demand Summary Sync',
  XD08: 'Order Control Info to NSP',
  XD05: 'DAD Volume Calculation',
};

/** Username batch parameter = CREATED_BY / CHANGED_BY written by the batch (Gen_Desc BK31, Data_Map). */
export const BATCH_USER_OF: Record<SyncBatchId, string> = { XD13: 'Dest.Sync', XD04: 'ActDemand.Sync', XD08: 'OrderCtrl.Sync' };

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

/** XD13: whole Surrounding table (no condition), upsert by DESTINATION_CD, never deletes; audit 'Dest.Sync'. */
export function runXd13(surr: DestinationRow[], nsp: DestinationRow[], batchId: string, at: string): { run: BatchRun; nsp: DestinationRow[] } {
  const log = batchLog('XD13', batchId, at);
  log.info('2', 'Executing Insert data into table temp');
  if (!surr.length) {
    log.error('3.b', 'Data not exist from surrounding');
    return { run: log.end(false, 'No row in the Surrounding table'), nsp };
  }
  log.info('3.a', `Data exist from surrounidng : ${surr.length} row(s), full table`);
  log.info('4', 'Executing Insert or Update into permanet tabel');
  const next = nsp.map((r) => ({ ...r }));
  let ins = 0, upd = 0, changed = 0;
  for (const s of surr) {
    const cur = next.find((r) => r.DESTINATION_CD === s.DESTINATION_CD);
    const { DESTINATION_CD, CUSTOMER_CD, ORDER_TRANSPORTATION_CD, BO_INSTRUCTION_CD, DESTINATION_NAME_ENG, REGION_CD, COUNTRY_NAME_ENG } = s;
    const cols = { CUSTOMER_CD, ORDER_TRANSPORTATION_CD, BO_INSTRUCTION_CD, DESTINATION_NAME_ENG, REGION_CD, COUNTRY_NAME_ENG };
    if (cur) {
      if ((Object.keys(cols) as (keyof typeof cols)[]).some((k) => cur[k] !== cols[k])) changed += 1;
      Object.assign(cur, cols, { CHANGED_BY: BATCH_USER_OF.XD13, CHANGED_DT: at });
      upd += 1;
    } else {
      next.push({ DESTINATION_CD, ...cols, CREATED_BY: BATCH_USER_OF.XD13, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null });
      ins += 1;
    }
  }
  log.info('4.a', `Succesfully Insert or Update into permanet tabel : ${ins} inserted, ${upd} updated (${changed} with a changed value)`);
  return { run: log.end(true, `${ins} inserted, ${upd} updated (${changed} changed)`, ins, upd), nsp: next };
}

/* ---------------------------------------------------------------- XD04 */

export const adsKey = (r: ActualDemandRow) => `${r.GROUPING_BUYER_CD}|${r.GROUPING_PD_CD}|${r.ORDER_TYPE_GROUP}|${r.DEMAND_MONTH_YEAR}|${r.PART_NO}`;

/** Surrounding rows XD04 reads: CREATED_DT > watermark (RUNNING_DT / ACTUAL_DEMAND_RUNNING_DT). */
export const xd04Source = (surr: ActualDemandRow[], watermark: string) => surr.filter((r) => r.CREATED_DT > watermark);

/** XD04: delta by CREATED_DT, no row = ERROR (3.b), upsert on the 5-column key, new watermark = batch start time. */
export function runXd04(surr: ActualDemandRow[], nsp: ActualDemandRow[], watermark: string, batchId: string, at: string): { run: BatchRun; nsp: ActualDemandRow[]; watermark: string | null } {
  const log = batchLog('XD04', batchId, at);
  log.info('2', 'Executing Insert data into table temp');
  const rows = xd04Source(surr, watermark);
  if (!rows.length) {
    log.error('3.b', `Data not exist from surrounding : no row with CREATED_DT > ${watermark}`);
    return { run: log.end(false, `No new row since ${watermark}`), nsp, watermark: null };
  }
  log.info('3.a', `Data exist from surrounidng : ${rows.length} row(s) with CREATED_DT > ${watermark}`);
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
  log.info('4.a', `Succesfully Insert or Update into permanet tabel : ${ins} inserted, ${upd} updated; watermark ACTUAL_DEMAND_RUNNING_DT = ${at}`);
  return { run: log.end(true, `${ins} inserted, ${upd} updated`, ins, upd), nsp: next, watermark: at };
}

/* ---------------------------------------------------------------- XD08 */

/** ERD PK of TB_R_H0253_ORDER_CONTROL_PRE (8 columns; the DR update key leaves SHIPPING_PART_NO out). */
export const ocKey = (r: OrderControlRow) =>
  [r.CUSTOMER_CD, r.CUSTOMER_ORDER_NO, r.ORDER_DT, r.ORDER_TIME, r.DESTINATION_CD, r.DETAILED_ITEM_NO, r.SHIPPING_PART_NO, r.SERIAL_NO].join('|');

/** Status list of TB_M_SYSTEM ('7;2;6;' -> ['7', '2', '6']). */
export const splitList = (v: string) => v.split(';').map((x) => x.trim()).filter(Boolean);

/** Surrounding rows XD08 reads: INTF_UPDATE_DT > watermark AND ORDER_STATUS in the list. */
export const xd08Source = (surr: OrderControlRow[], watermark: string, statuses: string[]) =>
  surr.filter((r) => r.INTF_UPDATE_DT > watermark && statuses.includes(r.ORDER_STATUS));

/** XD08: delta by INTF_UPDATE_DT and status list; status 2 / 6 on an existing key updates UPD_STATUS, otherwise insert;
 * an existing key arriving again with status 7 is kept as is (the DR would insert it and break the PK; open point). */
export function runXd08(surr: OrderControlRow[], nsp: OrderControlRow[], watermark: string, statusList: string, batchId: string, at: string): { run: BatchRun; nsp: OrderControlRow[]; watermark: string | null } {
  const log = batchLog('XD08', batchId, at);
  log.info('2', 'Executing Insert data into table temp');
  const statuses = splitList(statusList);
  const delta = surr.filter((r) => r.INTF_UPDATE_DT > watermark);
  const rows = xd08Source(surr, watermark, statuses);
  if (!rows.length) {
    log.error('3.b', `Data not exist from surrounding : no row with INTF_UPDATE_DT > ${watermark} and ORDER_STATUS in ${statusList}`);
    return { run: log.end(false, `No new row since ${watermark}`), nsp, watermark: null };
  }
  log.info('3.a', `Data exist from surrounidng : ${rows.length} row(s) with INTF_UPDATE_DT > ${watermark} and ORDER_STATUS in ${statusList} (${delta.length - rows.length} filtered out by status)`);
  log.info('4', 'Executing Insert or Update into permanet tabel');
  const next = nsp.map((r) => ({ ...r }));
  const index = new Map(next.map((r) => [ocKey(r), r]));
  let ins = 0, upd = 0, kept = 0;
  for (const s of rows) {
    const cur = index.get(ocKey(s));
    if (cur && (s.ORDER_STATUS === '2' || s.ORDER_STATUS === '6')) {
      Object.assign(cur, { UPD_STATUS: s.ORDER_STATUS, CHANGED_DT: at, CHANGED_BY: BATCH_USER_OF.XD08 });
      upd += 1;
    } else if (cur) {
      kept += 1;
    } else {
      const row: OrderControlRow = { ...s, HOLD_FLAG: null, PO_MAPPED_FLAG: null, UPD_STATUS: null, CREATE_DT: at, CREATE_BY: BATCH_USER_OF.XD08, CHANGED_DT: at, CHANGED_BY: BATCH_USER_OF.XD08 };
      next.push(row);
      index.set(ocKey(row), row);
      ins += 1;
    }
  }
  log.info('4.a', `Succesfully Insert or Update into permanet tabel : ${ins} inserted, ${upd} updated (UPD_STATUS)${kept ? `, ${kept} existing status-7 line(s) kept` : ''}; watermark ORDER_CONTROL_RUNNING_DT = ${at}`);
  return { run: log.end(true, `${ins} inserted, ${upd} updated${kept ? `, ${kept} kept` : ''}`, ins, upd), nsp: next, watermark: at };
}
