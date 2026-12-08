import { CUR_PER, sysValue } from '../../data/seed';
import { nextPeriod, num, partStatusLabel, roundUp } from '../../lib/format';
import type { ActualDemandRow, DestRow, HistRow, LogLine, Part, PartMadResultRow, PartStatus } from '../../types';
import { batchLog, splitList, type BatchRun } from '../systemIntegration/syncBatches';
import { getSyncTables, logRun, newBatchId, runSyncBatch, secStamp, writeMadResult } from '../systemIntegration/syncStore';
import { exportRows, kanbanRows, type NewRow } from './staging';

/** Username batch parameter of XD05 (Gen_Desc BK33): CREATED_BY / CHANGED_BY of the result, master, history and dest rows. */
export const DAD_USER = 'DADCalc';

/** One part of the XD05 result as the Calc modal lists it. */
export interface CalcPartResult {
  row: PartMadResultRow;
  /** SUM(MAD) per demand month, MONTH_FROM..MONTH_TO. */
  months: { ym: string; mad: number }[];
  /** N+1 destination split (Active parts only). */
  dests: DestRow[];
}

export interface Xd05Output {
  run: BatchRun;
  parts: Part[];
  hist: HistRow[];
  stg: NewRow[];
  results: CalcPartResult[];
}

/** Largest remainder: integer shares of `total` in proportion to `weights`, summing to `total`. */
export function splitLargestRemainder(total: number, weights: number[]): number[] {
  const sum = weights.reduce((a, w) => a + w, 0);
  if (!sum || total <= 0) return weights.map(() => 0);
  const raw = weights.map((w) => (total * w) / sum);
  const out = raw.map(Math.floor);
  let left = total - out.reduce((a, v) => a + v, 0);
  const order = raw.map((v, i) => ({ i, r: v - Math.floor(v) })).sort((a, b) => b.r - a.r || a.i - b.i);
  for (const { i } of order) {
    if (left <= 0) break;
    out[i] += 1;
    left -= 1;
  }
  return out;
}

const r2 = (v: number) => Math.round(v * 100) / 100;

/**
 * XD05 DAD Volume Calculation for period N (decision D5): for every TB_M_PART_CANDIDATE row of N, AVG_MAD = SUM(MAD of the
 * PERIOD_ACT_DEMAND full months before N, ORDER_TYPE_GROUP in the DAD_CALCULATION list) / PERIOD_ACT_DEMAND; '2' Active
 * when AVG_MAD >= MIN_MAD else '1' Inactive; TB_R_PART_MAD_RESULT, the N+1 part row, a CALC history row, the N+1
 * destination split (largest remainder so SUM(CASE_DAY) = MAX_CASE_DAY) and the staging rows (SOURCE 'CALC').
 */
export function runXd05(parts: Part[], ads: ActualDemandRow[], per: string, batchId: string, at: string, stamp: string, user: string): Xd05Output {
  const log = batchLog('XD05', batchId, stamp);
  const next = nextPeriod(per);
  const nMonths = Number(sysValue('DAD_CALCULATION', 'PERIOD_ACT_DEMAND')) || 6;
  const groups = splitList(sysValue('DAD_CALCULATION', 'ORDER_TYPE'));
  const months = Array.from({ length: nMonths }, (_, i) => nextPeriod(per, i - nMonths));
  const fail = (no: string, text: string, summary: string): Xd05Output => {
    log.error(no, text);
    return { run: log.end(false, summary, 0, 0, stamp), parts, hist: [], stg: [], results: [] };
  };

  log.info('2', 'Executing Insert data into table temp');
  const partsN = parts.filter((p) => p.per === per);
  if (!partsN.length) return fail('3.b', `Data part master crossdock active not exist : no TB_M_PART_CANDIDATE row of period ${per}`, `No part of period ${per}`);
  log.info('3.a', `Data part master crossdock active exist : ${partsN.length} part(s) of period ${per}`);

  // step 3 of the DR: demand per part over the months, order type groups of TB_M_SYSTEM
  log.info('4', 'Executing Calculation data actual demand by Part No');
  const inRange = ads.filter((r) => months.includes(r.DEMAND_MONTH_YEAR) && groups.includes(r.ORDER_TYPE_GROUP));
  const results: CalcPartResult[] = [];
  const hist: HistRow[] = [];
  const nextParts = parts.map((p) => ({ ...p, dests: p.dests.map((d) => ({ ...d })) }));
  const nextRows = new Map<string, { prev: Part; row: Part }>();
  for (const p of partsN) {
    const rows = inRange.filter((r) => r.PART_NO === p.p);
    const total = r2(rows.reduce((a, r) => a + r.MAD, 0));
    const avg = r2(total / nMonths);
    const minMad = Number(p.minMad) || 0;
    const st: PartStatus = avg >= minMad ? '2' : '1';
    results.push({
      row: {
        PERIOD: next, PART_NO: p.p, MONTH_FROM: months[0], MONTH_TO: months[months.length - 1], NUM_OF_MONTH: nMonths, TOTAL_MAD: total, AVG_MAD: avg, MIN_MAD: minMad,
        OLD_STATUS: p.st, NEW_STATUS: st, CREATED_BY: DAD_USER, CREATED_DT: at, CHANGED_BY: null, CHANGED_DT: null,
      },
      months: months.map((ym) => ({ ym, mad: r2(rows.filter((r) => r.DEMAND_MONTH_YEAR === ym).reduce((a, r) => a + r.MAD, 0)) })),
      dests: [],
    });
    // TB_M_PART_CANDIDATE N+1: insert, or update when the row exists
    const existing = nextParts.find((x) => x.p === p.p && x.per === next);
    const prev: Part = existing ? { ...existing, dests: existing.dests.map((d) => ({ ...d })) } : { ...p, per: next, st: '0', dests: [] };
    const pc = num(p.pc), mc = num(p.mc);
    const row: Part = {
      ...(existing ?? { ...p, per: next, syncMessage: null, lastUploadId: null, createdBy: DAD_USER, createdDt: at, dests: [] }),
      minMad, pc, mc, totalPcsDay: pc * mc, st, syncStatus: '0', syncDt: null, lastSource: 'CALC', calcDt: at, changedBy: DAD_USER, changedDt: at,
    };
    nextRows.set(p.p, { prev, row });
    // TB_H_PART_CANDIDATE: CALC event of the N+1 period, PART_STATUS old (period N) -> new (DR Data_Map AZ65-AZ77)
    hist.push({
      p: p.p, per: next, eventType: 'CALC', source: 'Batch', uploadId: null, destCode: null, fieldName: 'Part Status',
      oldValue: partStatusLabel(p.st), newValue: partStatusLabel(st), remark: `AVG_MAD ${avg} vs MIN_MAD ${minMad}`, createdBy: DAD_USER, createdDt: at, changedBy: null, changedDt: null,
    });
  }
  const active = results.filter((r) => r.row.NEW_STATUS === '2').length;
  log.info('4.a', `Succesfully Calculation data actual demand by Part No : ${results.length} part(s), ${active} Active, ${results.length - active} Inactive (months ${months[0]}-${months[months.length - 1]}, order type ${groups.join(', ')})`);

  // step 4 of the DR: destination split of N+1 (second '4' block of Logging_Message)
  log.info('4', 'Executing Calculation data by destination');
  if (!inRange.length) return fail('4.b', `Error Calculation data by destination : no TB_R_ACTUAL_DEMAND_SUMMARY row for ${months[0]}-${months[months.length - 1]}`, 'No actual demand in the range');
  const stg: NewRow[] = [];
  let destRows = 0;
  for (const res of results) {
    const entry = nextRows.get(res.row.PART_NO);
    if (!entry) continue;
    const { prev, row } = entry;
    let dests: DestRow[] = [];
    if (row.st === '2') {
      const byDest = new Map<string, number>();
      for (const r of inRange.filter((x) => x.PART_NO === row.p)) {
        const cd = r.GROUPING_BUYER_CD + r.GROUPING_PD_CD;
        byDest.set(cd, (byDest.get(cd) ?? 0) + r.MAD);
      }
      const codes = [...byDest.keys()].sort();
      const caseDays = splitLargestRemainder(num(row.mc), codes.map((c) => byDest.get(c) ?? 0));
      dests = codes.flatMap((destCode, i) => {
        const caseDay = caseDays[i];
        if (!caseDay) return [];
        const pcsDay = caseDay * num(row.pc);
        return [{ destCode, orderType: '**', caseDay, pcsDay, percentage: row.totalPcsDay ? roundUp((pcsDay / row.totalPcsDay) * 100) : 0, createdBy: DAD_USER, createdDt: at, changedBy: null, changedDt: null }];
      });
    }
    // delete the N+1 rows of the part, insert the new split
    row.dests = dests;
    res.dests = dests;
    destRows += dests.length;
    stg.push(...kanbanRows(prev, row, user, at, 'CALC'));
    if (row.st === '2') stg.push(...exportRows(row, prev.dests, dests, user, at, 'CALC'));
    const i = nextParts.findIndex((x) => x.p === row.p && x.per === next);
    if (i >= 0) nextParts[i] = row;
    else nextParts.push(row);
  }
  log.info('4.a', `Succesfully Calculation data by destination : ${destRows} TB_M_PART_CANDIDATE_DEST row(s) of period ${next}, ${stg.length} staging row(s) (SOURCE CALC)`);
  return { run: log.end(true, `${results.length} part(s) of ${per}: ${active} Active, ${results.length - active} Inactive for ${next}`, results.length, 0, stamp), parts: nextParts, hist, stg, results };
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
  const xd04 = runSyncBatch('XD04', user, now);
  const stamp = secStamp(now);
  const out = runXd05(parts, getSyncTables().nspAds, CUR_PER, newBatchId('XD05', now), at, stamp, user);
  if (out.run.ok) writeMadResult(out.results.map((r) => r.row));
  logRun(out.run, user);
  const head = (r: BatchRun): LogLine => ({ type: 'Info', no: '', text: `${r.functionId} ${r.functionId === 'XD04' ? 'Actual Demand Summary Sync' : 'DAD Volume Calculation'} - batch ${r.batchId}` });
  const bridge: LogLine[] = xd04.ok ? [] : [{ type: 'Info', no: '', text: 'XD04 ended with error: XD05 calculates on the actual demand already in NSP.' }];
  return { ...out, xd04, lines: [head(xd04), ...xd04.lines, ...bridge, head(out.run), ...out.run.lines] };
}
