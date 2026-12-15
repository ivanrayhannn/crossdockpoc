import { CUR_PER, sysValue } from '../../data/seed';
import { nextPeriod, num } from '../../lib/format';
import type { ActualDemandRow, DestRow, HistRow, LogLine, Part, PartMadResultRow, PartStatus } from '../../types';
import { BATCH_PARAM_USER, batchLog, splitList, type BatchRun } from '../systemIntegration/syncBatches';
import { getSyncTables, logRun, newBatchId, runSyncBatch, secStamp, writeMadResult } from '../systemIntegration/syncStore';
import { partNoDash, type OperationType, type StgRow } from './staging';

/** Username batch parameter of XD05 (Gen_Desc BK33): CREATED_BY / CHANGED_BY of the result, master, history and dest rows. */
export const DAD_USER = 'DADCalc';

/** One part of the XD05 result as the Calc modal lists it. */
export interface CalcPartResult {
  row: PartMadResultRow;
  /** SUM(MAD) per demand month, MONTH_FROM..MONTH_TO (order type groups of DAD_CALCULATION). */
  months: { ym: string; mad: number }[];
  /** N+1 destination rows (every part with actual demand). */
  dests: DestRow[];
}

export interface Xd05Output {
  run: BatchRun;
  parts: Part[];
  hist: HistRow[];
  stg: StgRow[];
  results: CalcPartResult[];
}

const destCodes = (p: Part | undefined) => (p ? [...new Set(p.dests.map((d) => d.destCode))].sort().join(',') : '');

/**
 * OPERATION_TYPE of the Kanban row (Data_Map AZ113-AZ117), TB_M_PART_CANDIDATE N-1 against N, first rule that holds:
 * TOTAL_PCS_DAY went down '1', up '2', same with another PCS_CASE '3', SYNC_STATUS of N-1 = 0 '4', same TOTAL_PCS_DAY and
 * PCS_CASE with other destinations '5'; else NULL (also when the part has no N-1 row).
 */
export function operationTypeOf(prev: Part | undefined, cur: Part): OperationType | null {
  if (!prev) return null;
  const a = num(prev.totalPcsDay), b = num(cur.totalPcsDay);
  if (a > b) return 1;
  if (a < b) return 2;
  if (num(prev.pc) !== num(cur.pc)) return 3;
  if (prev.syncStatus === '0') return 4;
  if (destCodes(prev) !== destCodes(cur)) return 5;
  return null;
}

/**
 * XD05 DAD Volume Calculation (DR UISS-Batch XD05, Func_Flow / Data_Map) for Param.SystemMonth = N:
 * 2/3  every TB_M_PART_CANDIDATE row of PERIOD N (all part statuses); none = 3.b.
 * 4    per PART_NO, TB_R_ACTUAL_DEMAND_SUMMARY with DEMAND_MONTH_YEAR from N-6 to N (Data_Map AZ15-AZ17) and ORDER_TYPE_GROUP in
 *      DAD_CALCULATION / ORDER_TYPE: TOTAL_MAD = SUM(MAD), AVG_MAD = AVG(MAD) of the rows (AZ21), NUM_OF_MONTH = PERIOD_ACT_DEMAND;
 *      NEW_STATUS '2' when AVG_MAD >= MIN_MAD else '1'. TB_R_PART_MAD_RESULT PERIOD = SystemMonth; TB_H_PART_CANDIDATE CALC
 *      row (PERIOD N+1, SOURCE 'BATCH', FIELD_NAME 'PART_STATUS', codes); TB_M_PART_CANDIDATE N+1 inserted as a copy of the N row
 *      or updated (PART_STATUS, LAST_SOURCE 'CALC', CHANGED_*).
 * 4    per part, every ORDER_TYPE_GROUP: share of GROUPING_BUYER_CD + GROUPING_PD_CD; the TB_M_PART_CANDIDATE_DEST rows of PERIOD
 *      SystemMonth of the part are deleted and the N+1 rows inserted: PERCENTAGE = share * 100, CASE_DAY = PERCENTAGE *
 *      MAX_CASE_DAY / 100, PCS_DAY = CASE_DAY * PCS_CASE, ORDER_TYPE '**' (no rounding in the DR).
 *      Staging (direct inserts): KANBAN N+1 per part and EXPORT N+1 per destination. No GTOPAS row (decision 15-Dec: GTOPAS
 *      has no PERIOD, the end-of-month job writes it at the month change from the N vs N+1 destinations, gtopasRollover).
 */
export function runXd05(parts: Part[], ads: ActualDemandRow[], per: string, batchId: string, at: string, stamp: string, user: string): Xd05Output {
  const log = batchLog('XD05', batchId, stamp);
  const next = nextPeriod(per);
  const prevPer = nextPeriod(per, -1);
  const nMonths = Number(sysValue('DAD_CALCULATION', 'PERIOD_ACT_DEMAND')) || 6;
  const groups = splitList(sysValue('DAD_CALCULATION', 'ORDER_TYPE'));
  const months = Array.from({ length: nMonths + 1 }, (_, i) => nextPeriod(per, i - nMonths));
  const fail = (no: string, text: string, summary: string): Xd05Output => {
    log.error(no, text);
    return { run: log.end(false, summary, 0, 0, stamp), parts, hist: [], stg: [], results: [] };
  };

  log.info('2', 'Executing Insert data into table temp');
  const partsN = parts.filter((p) => p.per === per);
  if (!partsN.length) return fail('3.b', 'Data part master crossdock active not exist', `No TB_M_PART_CANDIDATE row of period ${per}`);
  log.info('3.a', 'Data part master crossdock active exist');

  log.info('4', 'Executing Calculation data actual demand by Part No');
  const inMonths = ads.filter((r) => r.DEMAND_MONTH_YEAR >= months[0] && r.DEMAND_MONTH_YEAR <= months[months.length - 1]);
  const inRange = inMonths.filter((r) => groups.includes(r.ORDER_TYPE_GROUP));
  const results: CalcPartResult[] = [];
  const hist: HistRow[] = [];
  const nextParts = parts.map((p) => ({ ...p, dests: p.dests.map((d) => ({ ...d })) }));
  const rowsN1 = new Map<string, { row: Part; existed: boolean }>();
  for (const p of partsN) {
    const rows = inRange.filter((r) => r.PART_NO === p.p);
    const total = rows.reduce((a, r) => a + r.MAD, 0);
    const avg = rows.length ? total / rows.length : 0;
    const minMad = Number(p.minMad) || 0;
    const st: PartStatus = avg >= minMad ? '2' : '1';
    results.push({
      row: {
        PERIOD: per, PART_NO: p.p, MONTH_FROM: months[0], MONTH_TO: months[months.length - 1], NUM_OF_MONTH: nMonths, TOTAL_MAD: total, AVG_MAD: avg, MIN_MAD: minMad,
        OLD_STATUS: p.st, NEW_STATUS: st, CREATED_BY: DAD_USER, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null,
      },
      months: months.map((ym) => ({ ym, mad: rows.filter((r) => r.DEMAND_MONTH_YEAR === ym).reduce((a, r) => a + r.MAD, 0) })),
      dests: [],
    });
    // TB_M_PART_CANDIDATE N+1: update PART_STATUS / LAST_SOURCE / CHANGED_* of the existing row, else insert a copy of the N row
    const existing = nextParts.find((x) => x.p === p.p && x.per === next);
    const row: Part = existing
      ? { ...existing, st, lastSource: 'CALC', changedBy: DAD_USER, changedDt: at }
      : { ...p, per: next, st, lastSource: 'CALC', createdBy: DAD_USER, createdDt: at, changedBy: null, changedDt: null, dests: [] };
    rowsN1.set(p.p, { row, existed: !!existing });
    // TB_H_PART_CANDIDATE (Data_Map AZ65-AZ77)
    hist.push({
      p: p.p, per: next, eventType: 'CALC', source: 'BATCH', uploadId: null, destCode: null, fieldName: 'PART_STATUS',
      oldValue: p.st, newValue: st, remark: null, createdBy: DAD_USER, createdDt: at, changedBy: null, changedDt: null,
    });
  }
  const active = results.filter((r) => r.row.NEW_STATUS === '2').length;
  log.info('4.a', 'Succesfully Calculation data actual demand by Part No');

  log.info('4', 'Executing Calculation data by destination');
  if (!inMonths.length) return fail('4.b', 'Error Calculation data by destination', `No TB_R_ACTUAL_DEMAND_SUMMARY row for ${months[0]}-${months[months.length - 1]}`);
  const stg: StgRow[] = [];
  let destRows = 0;
  for (const res of results) {
    const a = partsN.find((x) => x.p === res.row.PART_NO) as Part;
    const entry = rowsN1.get(a.p);
    if (!entry) continue;
    const { row, existed } = entry;
    const byDest = new Map<string, { buyer: string; pd: string; mad: number }>();
    for (const r of inMonths.filter((x) => x.PART_NO === a.p)) {
      const cd = r.GROUPING_BUYER_CD + r.GROUPING_PD_CD;
      const cur = byDest.get(cd) ?? { buyer: r.GROUPING_BUYER_CD, pd: r.GROUPING_PD_CD, mad: 0 };
      cur.mad += r.MAD;
      byDest.set(cd, cur);
    }
    const sum = [...byDest.values()].reduce((s, d) => s + d.mad, 0);
    const pc = num(a.pc), mc = num(a.mc);
    const dests: DestRow[] = [...byDest].sort(([x], [y]) => x.localeCompare(y)).map(([destCode, d]) => {
      const percentage = sum ? (d.mad / sum) * 100 : 0;
      const caseDay = (percentage * mc) / 100;
      return { destCode, orderType: '**', caseDay, pcsDay: caseDay * pc, percentage, createdBy: DAD_USER, createdDt: at, changedBy: null, changedDt: null };
    });
    // delete the TB_M_PART_CANDIDATE_DEST rows of PERIOD SystemMonth of the part, insert the N+1 rows (same key replaced)
    const iN = nextParts.findIndex((x) => x.p === a.p && x.per === per);
    if (iN >= 0) nextParts[iN] = { ...nextParts[iN], dests: [] };
    const newKeys = new Set(dests.map((d) => `${d.destCode}|${d.orderType}`));
    row.dests = [...row.dests.filter((d) => !newKeys.has(`${d.destCode}|${d.orderType}`)), ...dests];
    res.dests = dests;
    destRows += dests.length;
    const i1 = nextParts.findIndex((x) => x.p === row.p && x.per === next);
    if (i1 >= 0) nextParts[i1] = row;
    else nextParts.push(row);

    // staging (Data_Map AZ104-AZ126 Kanban, AZ135-AZ149 Export; GTOPAS AZ162-AZ179 left out, see gtopasRollover)
    const base = { p: a.p, src: 'BATCH' as const, by: user, dt: at };
    stg.push({
      ...base, tbl: 'KANBAN', per: next, act: existed ? 'edit' : 'ADD', ps: row.st, opId: 'P6', pcs: pc, max: mc, allow: num(a.totalPcsDay),
      op: operationTypeOf(parts.find((x) => x.p === a.p && x.per === prevPer), a), st: 0, sdt: null,
    });
    for (const d of dests) {
      const g = byDest.get(d.destCode);
      stg.push({
        ...base, tbl: 'EXPORT', per: next, act: 'ADD', nsp: partNoDash(a.p), dest: g?.buyer ?? d.destCode, buyerPd: g?.pd ?? '', ot: '**', cd: Number(d.caseDay),
        runId: batchId, st: 0, sdt: at,
      });
    }
  }
  log.info('4.a', 'Succesfully Calculation data by destination');
  return {
    run: log.end(true, `${results.length} part(s) of ${per} (demand ${months[0]}-${months[months.length - 1]}): ${active} Active, ${results.length - active} Inactive for ${next}; ${destRows} destination row(s), ${stg.length} staging row(s)`, results.length, 0, stamp),
    parts: nextParts, hist, stg, results,
  };
}

export interface CalcBatchResult extends Xd05Output {
  xd04: BatchRun;
  /** XD04 + XD05 lines as the modal shows them. */
  lines: LogLine[];
}

/**
 * [Calc DAD] / monthly scheduler: one run of XD04 (same code as the System Integration page) then XD05 on the NSP actual
 * demand. XD04 ending with ERROR (no new row since the watermark) does not stop XD05: the DR has no dependency between
 * them, XD05 then calculates on the rows already in NSP. Both runs are written to Log Monitoring.
 */
export function runCalcBatch(parts: Part[], user: string, at: string, now: Date = new Date()): CalcBatchResult {
  const xd04 = runSyncBatch('XD04', BATCH_PARAM_USER.XD04, now);
  const stamp = secStamp(now);
  const out = runXd05(parts, getSyncTables().nspAds, CUR_PER, newBatchId('XD05', now), at, stamp, user);
  if (out.run.ok) writeMadResult(out.results.map((r) => r.row));
  logRun(out.run, DAD_USER);
  const head = (r: BatchRun): LogLine => ({ type: 'Info', no: '', text: `${r.functionId} ${r.functionId === 'XD04' ? 'Actual Demand Summary Sync' : 'DAD Volume Calculation'} - batch ${r.batchId}` });
  const bridge: LogLine[] = xd04.ok ? [] : [{ type: 'Info', no: '', text: 'XD04 ended with error: XD05 calculates on the actual demand already in NSP.' }];
  return { ...out, xd04, lines: [head(xd04), ...xd04.lines, ...bridge, head(out.run), ...out.run.lines] };
}
