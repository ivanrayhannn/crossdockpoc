import { SYSTEM } from '../../data/seed';
import { num } from '../../lib/format';
import type { DestRow, LogLine, Part, PartStatus } from '../../types';

/**
 * Staging tables of the final ERD (2-Dec-2026), written in the same save as the master and read by the RPA:
 * - TB_H_STG_APPOLE_KANBAN  PART_NO, PERIOD, ACTION (+ STG_ID)
 * - TB_H_STG_APPOLE_EXPORT  PERIOD, PART_NO, DEST_CODE, BUYER_PD, ORDER_TYPE, ACTION (+ STG_ID)
 * - TB_H_STG_GTOPAS         PERIOD, P_NO, DESTINATION_CODE, ACTION (+ STG_ID)
 * SYNC_STATUS (XD07 / XD06 Data_Map A): 0 waiting, 1 Uploading (taken by a run, SYNC_DT = ID of the run), 2 Success, 3 Error.
 * The screen saves write one row per key (SP_STG_WRITE, addRows); XD05 inserts its rows directly (appendRows).
 */
export type StgTable = 'KANBAN' | 'EXPORT' | 'GTOPAS';
export type StgStatus = 0 | 1 | 2 | 3;
export type OperationType = 1 | 2 | 3 | 4 | 5;
export interface StgRow {
  tbl: StgTable;
  /** STG_ID (identity). */
  id?: number;
  /** PART_NO (Kanban, Export) / P_NO (GTOPAS). */
  p: string;
  per: string;
  /** ACTION; XD05 writes 'ADD' or 'edit' (Data_Map AZ105, lower case as in the DR). */
  act: 'ADD' | 'EDIT' | 'DELETE' | 'KEEP' | 'edit';
  /** PART_STATUS code (Kanban): '2' Active, '1' Inactive. */
  ps?: PartStatus;
  /** SHIPPING_BOX_QTY, MAX_SHIPPING_BOX_QTY, MAX_ALLOWANCE_QTY, OPERATION_TYPE 1-5 or NULL (Kanban). */
  pcs?: number;
  max?: number;
  allow?: number;
  op?: OperationType | null;
  /** OPERATOR_ID (Kanban, XD05 'P6'). */
  opId?: string;
  /** DEST_CODE / DESTINATION_CODE (Export, GTOPAS); ORDER_TYPE and MAX_SHIPPING_BOX_PCS (Export). */
  dest?: string;
  ot?: string;
  cd?: number;
  /** NSP_PART_NO (Export, formatted), BUYER_PD (Export), SYNC_RUN_ID (Export of XD05 = ProcessId). */
  nsp?: string;
  buyerPd?: string;
  runId?: string;
  src: 'SCREEN' | 'UPLOAD' | 'BATCH' | 'CALC';
  /** SYNC_STATUS and SYNC_DT (ID of the run). */
  st: StgStatus;
  sdt: string | null;
  by: string;
  dt: string;
  chb?: string;
  chd?: string;
}

/** A change from a save, applied to the staging by addRows (SP_STG_WRITE). */
export interface NewRow {
  tbl: StgTable;
  p: string;
  per: string;
  act: 'ADD' | 'EDIT' | 'DELETE';
  ps?: PartStatus;
  pcs?: number;
  max?: number;
  dest?: string;
  ot?: string;
  cd?: number;
  src: StgRow['src'];
  by: string;
  dt: string;
}

const destKey = (d: DestRow) => `${d.destCode}|${d.orderType}`;
const keyOf = (r: { tbl: StgTable; p: string; per: string; dest?: string; ot?: string }) =>
  r.tbl === 'KANBAN' ? `K|${r.per}|${r.p}` : r.tbl === 'EXPORT' ? `E|${r.per}|${r.p}|${r.dest}|${r.ot}` : `G|${r.per}|${r.p}|${r.dest}`;

/** Kanban save: Candidate (0) -> Active (2) = KANBAN ADD; Pcs/Case or Max Case/Day changed = KANBAN EDIT;
 * Active -> Inactive (1) = EXPORT DELETE (0) per destination and GTOPAS DELETE. */
export function kanbanRows(prev: Part | undefined, next: Part, by: string, dt: string, src: NewRow['src'] = 'SCREEN'): NewRow[] {
  const base = { p: next.p, per: next.per, src, by, dt };
  if (!prev || next.st === '0') return [];
  if (prev.st === '2' && next.st === '1') {
    return prev.dests.filter((d) => num(d.caseDay) > 0).flatMap((d) => [
      { ...base, tbl: 'EXPORT' as const, act: 'DELETE' as const, dest: d.destCode, ot: d.orderType, cd: 0 },
      { ...base, tbl: 'GTOPAS' as const, act: 'DELETE' as const, dest: d.destCode },
    ]);
  }
  if (next.st !== '2') return [];
  const kan = { ...base, tbl: 'KANBAN' as const, ps: '2' as const, pcs: num(next.pc), max: num(next.mc) };
  if (prev.st === '0') return [{ ...kan, act: 'ADD' }];
  return num(prev.pc) !== num(next.pc) || num(prev.mc) !== num(next.mc) ? [{ ...kan, act: 'EDIT' }] : [];
}

/** Export save: one EXPORT row per added / changed / removed destination; GTOPAS ADD / DELETE when a destination appears / goes. */
export function exportRows(part: Part, prev: DestRow[], next: DestRow[], by: string, dt: string, src: NewRow['src'] = 'SCREEN'): NewRow[] {
  const base = { p: part.p, per: part.per, src, by, dt };
  const a = new Map(prev.map((d) => [destKey(d), num(d.caseDay)]));
  const b = new Map(next.map((d) => [destKey(d), num(d.caseDay)]));
  const codes = (m: Map<string, number>) => new Set([...m].filter(([, v]) => v > 0).map(([k]) => k.split('|')[0]));
  const out: NewRow[] = [];
  for (const [k, v] of b) {
    const [dest, ot] = k.split('|');
    if (!a.has(k)) out.push({ ...base, tbl: 'EXPORT', act: 'ADD', dest, ot, cd: v });
    else if (a.get(k) !== v) out.push({ ...base, tbl: 'EXPORT', act: 'EDIT', dest, ot, cd: v });
  }
  for (const [k] of a) {
    const [dest, ot] = k.split('|');
    if (!b.has(k)) out.push({ ...base, tbl: 'EXPORT', act: 'DELETE', dest, ot, cd: 0 });
  }
  const was = codes(a), now = codes(b);
  for (const d of now) if (!was.has(d)) out.push({ ...base, tbl: 'GTOPAS', act: 'ADD', dest: d });
  for (const d of was) if (!now.has(d)) out.push({ ...base, tbl: 'GTOPAS', act: 'DELETE', dest: d });
  return out;
}

/** SP_STG_WRITE per change: write the row of its PK (key + ACTION) again or insert it; replace an unsent row of the key with
 * another ACTION; Kanban OPERATION_TYPE against the Max in the row before this save; header KEEP (5) when only the
 * destinations of a part changed. gtopasPer: GTOPAS has no PERIOD (one row per part + destination), so a save writes GTOPAS only
 * for the period AP POLE uses now (Current); the Next period gets its GTOPAS rows from gtopasRollover (decision 15-Dec). */
export function addRows(stg: StgRow[], rows: NewRow[], gtopasPer?: string): StgRow[] {
  const next = stg.map((r) => ({ ...r }));
  const write = (r: Omit<StgRow, 'st' | 'sdt'>) => {
    const k = keyOf(r);
    const pend = next.find((x) => keyOf(x) === k && x.st === 0);
    const row = next.find((x) => keyOf(x) === k && x.act === r.act);
    if (pend && pend !== row) next.splice(next.indexOf(pend), 1);
    if (row) Object.assign(row, { ...r, by: row.by, dt: row.dt, st: 0, sdt: null, chb: r.by, chd: r.dt });
    else next.push({ ...r, id: nextId(next), st: 0, sdt: null });
  };
  for (const r of rows) {
    if (r.tbl === 'GTOPAS' && gtopasPer && r.per !== gtopasPer) continue;
    if (r.tbl === 'KANBAN') {
      const k = keyOf(r);
      const sent = next.some((x) => keyOf(x) === k && x.st !== 0);
      const act = sent ? 'EDIT' : r.act;
      const before = next.find((x) => keyOf(x) === k && x.act === act) ?? next.find((x) => keyOf(x) === k && x.st === 0 && x.op !== 5)
        ?? next.filter((x) => keyOf(x) === k && x.st !== 0).pop();
      const op = !before ? 4 : num(r.max) < num(before.max) ? 1 : num(r.max) > num(before.max) ? 2 : 3;
      write({ ...r, act, op });
      continue;
    }
    write({ ...r });
    if (r.tbl === 'EXPORT') {
      // header (5): a part + period with an unsent Export row has one unsent Kanban row
      const kk = `K|${r.per}|${r.p}`;
      if (!next.some((x) => keyOf(x) === kk && x.st === 0)) {
        const last = next.filter((x) => keyOf(x) === kk).pop();
        write({ tbl: 'KANBAN', p: r.p, per: r.per, act: 'KEEP', ps: '2', pcs: last?.pcs, max: last?.max, op: 5, src: r.src, by: r.by, dt: r.dt });
      }
    }
  }
  return next;
}

/**
 * GTOPAS at the month change (end-of-month job, decision 15-Dec): GTOPAS keeps one row per part + destination without PERIOD,
 * so it follows the destinations of the period in use. Per part: destinations with Case/Day > 0 of an Active part in the Next
 * period and not in the Current period -> ADD, in the Current period and not in the Next period -> DELETE (PERIOD Next).
 * A row already sent for the same key and ACTION is not written again (job run twice).
 */
export function gtopasRollover(parts: Part[], stg: StgRow[], curPer: string, nextPer: string, by: string, at: string): NewRow[] {
  const codes = (p?: Part) => new Set(p && p.st === '2' ? p.dests.filter((d) => num(d.caseDay) > 0).map((d) => d.destCode) : []);
  const out: NewRow[] = [];
  for (const pn of [...new Set(parts.filter((x) => x.per === curPer || x.per === nextPer).map((x) => x.p))].sort()) {
    const cur = codes(parts.find((x) => x.p === pn && x.per === curPer));
    const nxt = codes(parts.find((x) => x.p === pn && x.per === nextPer));
    const rows: NewRow[] = [
      ...[...nxt].filter((d) => !cur.has(d)).sort().map((d) => ({ tbl: 'GTOPAS' as const, act: 'ADD' as const, dest: d })),
      ...[...cur].filter((d) => !nxt.has(d)).sort().map((d) => ({ tbl: 'GTOPAS' as const, act: 'DELETE' as const, dest: d })),
    ].map((r) => ({ ...r, p: pn, per: nextPer, src: 'BATCH' as const, by, dt: at }));
    out.push(...rows.filter((r) => !stg.some((x) => x.tbl === 'GTOPAS' && x.p === pn && x.per === nextPer && x.dest === r.dest && x.act === r.act && x.st !== 0)));
  }
  return out;
}

export const runIdOf = (d: Date) => {
  const p = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
};

const nextId = (rows: StgRow[]) => rows.reduce((m, r) => Math.max(m, r.id ?? 0), 0) + 1;

/** Direct inserts (XD05): every row is a new STG_ID, no row of the staging is replaced. */
export function appendRows(stg: StgRow[], rows: StgRow[]): StgRow[] {
  let id = nextId(stg);
  return [...stg.map((r) => ({ ...r })), ...rows.map((r) => ({ ...r, id: id++ }))];
}

/** NSP_PART_NO / P_NO of XD05 (Data_Map AZ136 'Separate per 5 digit'): 04000081B0 -> 04000-081B0. */
export const partNoDash = (p: string) => (p.match(/.{1,5}/g) ?? [p]).join('-');

/** RUN_TYPE received by XD07 / XD06 from CDX_SYNC_PARENT (Func_Flow BT25). */
export type RunType = 'SYNC' | 'RESEND' | 'SCHEDULE';

export interface TakeResult {
  stg: StgRow[];
  /** SYNC_DT of the run (its ID); null = no row taken. */
  sdt: string | null;
  taken: StgRow[];
}

/**
 * The rows of a run (XD07 Data_Map A 1-4, XD06 Data_Map A 1-2), SYNC_STATUS 0 -> 1 (Uploading) and SYNC_DT = time of the
 * click / job (ID of the run), CHANGED_BY = user of [Sync] / job user:
 * - SYNC ([Sync]): Kanban SYNC_STATUS 0, SYNC_DT NULL with PERIOD Current and OPERATION_TYPE 1-5, or PERIOD Next and
 *   OPERATION_TYPE 4 (new part: AP POLE keeps one row per PERIOD + PART_NO, so a new part of the Next period can go now;
 *   decision 15-Dec, the DR takes OP 4 only in the end-of-month job); Export rows of those headers (same PERIOD + PART_NO);
 *   GTOPAS SYNC_STATUS 0, SYNC_DT NULL, PERIOD Current. GTOPAS has no PERIOD (one row per part + destination): a save on
 *   the Next period writes no GTOPAS row (addRows gtopasPer).
 * - SCHEDULE (end-of-month job): Kanban PERIOD Next with OPERATION_TYPE 4 not sent yet, their Export rows; GTOPAS waiting
 *   rows of PERIOD Current first, then PERIOD Next (written by gtopasRollover just before). The GTOPAS part must run at the
 *   month change, not before the last day of the Current period ends (time TBD).
 * - RESEND ([Re-send last Sync]): the rows with status 3 of the last run go back to 1 with the SYNC_DT of that run, so the robots
 *   read them again (XD07 Func_Flow BS227, XD06 BS224-BS225 'D/S re-sends the rows with status 3').
 */
export function takeRun(stg: StgRow[], type: RunType, curPer: string, nextPer: string, by: string, at: string): TakeResult {
  const next = stg.map((r) => ({ ...r }));
  if (type === 'RESEND') {
    const failed = next.filter((r) => r.st === 3 && r.sdt);
    const sdt = failed.map((r) => r.sdt as string).sort().pop() ?? null;
    const taken = failed.filter((r) => r.sdt === sdt);
    for (const r of taken) Object.assign(r, { st: 1, chb: by, chd: at });
    return { stg: next, sdt, taken };
  }
  const waiting = (r: StgRow) => r.st === 0 && r.sdt === null;
  const isHead = (r: StgRow) => r.op != null && (type === 'SYNC'
    ? (r.per === curPer && r.op >= 1 && r.op <= 5) || (r.per === nextPer && r.op === 4)
    : r.per === nextPer && r.op === 4);
  const heads = next.filter((r) => r.tbl === 'KANBAN' && waiting(r) && isHead(r));
  const hk = new Set(heads.map((r) => `${r.per}|${r.p}`));
  const det = next.filter((r) => r.tbl === 'EXPORT' && waiting(r) && hk.has(`${r.per}|${r.p}`));
  const gtOf = (per: string) => next.filter((r) => r.tbl === 'GTOPAS' && waiting(r) && r.per === per);
  const gt = type === 'SYNC' ? gtOf(curPer) : [...gtOf(curPer), ...gtOf(nextPer)];
  const taken = [...heads, ...det, ...gt];
  for (const r of taken) Object.assign(r, { st: 1, sdt: at, chb: by, chd: at });
  return { stg: next, sdt: taken.length ? at : null, taken };
}

/** Simulated answer of the robots: both succeed, XD07 (AP POLE) fails on its first file, or XD06 (GTOPAS) fails on its last row. */
export type SyncOutcome = 'OK' | 'XD07' | 'XD06';
export const XD07_PROCESS = 'XD07_RPA_APPOLE';
export const XD06_PROCESS = 'XD06_RPA_GTOPAS';

export interface RobotLog {
  functionId: 'XD07' | 'XD06';
  processId: string;
  ok: boolean;
  lines: LogLine[];
}

export interface RobotResult {
  stg: StgRow[];
  logs: RobotLog[];
  ok: boolean;
  /** Error of the run (file / row and its message), null on success. */
  message: string | null;
}

/** TB_M_SYSTEM row of an App ID (XD07 Data_Map 21, XD06 Data_Map 9): START_TIME, END_TIME, STATUS, MESSAGE. */
function setApp(app: 'XD07' | 'XD06', values: Partial<Record<'START_TIME' | 'END_TIME' | 'STATUS' | 'MESSAGE', string>>) {
  for (const [cd, v] of Object.entries(values)) {
    const row = SYSTEM.find((r) => r.SYSTEM_TYPE === app && r.SYSTEM_CD === cd);
    if (row) row.SYSTEM_VALUE = v ?? '';
  }
}

/**
 * CDX_SYNC_PARENT for one run (SYNC_DT): XD07 (AP POLE) first, then XD06 (GTOPAS) only when XD07 returned SUCCESS and the run
 * has GTOPAS rows (XD06 Func_Flow BS27-BS29). Each robot ends with SP: all rows of the run 1 -> 2, or one failed = ALL rows
 * 1 -> 3; when XD07 fails the GTOPAS rows of the run go to 3 too and XD06 is not started (XD07 BS225-BS227). Log texts are the
 * 'Exp :' lines of the Logging_Message sheets.
 */
export function runRobots(stg: StgRow[], sdt: string, outcome: SyncOutcome, at: string): RobotResult {
  const next = stg.map((r) => ({ ...r }));
  const run = next.filter((r) => r.st === 1 && r.sdt === sdt);
  const K = run.filter((r) => r.tbl === 'KANBAN'), E = run.filter((r) => r.tbl === 'EXPORT'), G = run.filter((r) => r.tbl === 'GTOPAS');
  const set = (rows: StgRow[], st: StgStatus) => rows.forEach((r) => Object.assign(r, { st }));
  const id = sdt.replace(/\D/g, '');
  const logs: RobotLog[] = [];

  // ---- XD07 AP POLE
  const l7: LogLine[] = [];
  const i7 = (no: string, text: string) => l7.push({ type: 'Info', no, text });
  const e7 = (no: string, text: string) => l7.push({ type: 'Error', no, text });
  setApp('XD07', { START_TIME: at, END_TIME: '', STATUS: 'Uploading', MESSAGE: '' });
  i7('1', `${XD07_PROCESS} is started.`);
  i7('2', 'SYNC_DT and RUN_TYPE received from the parent flow.');
  const heads = K.filter((r) => r.op != null && r.op !== 5);
  const headOp = new Map(K.map((r) => [r.p, r.op ?? null]));
  i7('3a', `#TMP_APPOLE_UPLOAD_KANBAN created, ${heads.length} header row(s) inserted.`);
  i7('3b', `#TMP_APPOLE_UPLOAD_EXPORT created, ${E.length} detail row(s) inserted.`);
  let ok7 = true;
  let message: string | null = null;
  const files: string[] = [];
  if (!heads.length && !E.length) {
    i7('3c', 'no AP POLE row in the run. go to end process (proposed).');
  } else {
    const ins = new Set(K.filter((r) => r.op === 4).map((r) => r.p)).size;
    const upd = new Set(K.filter((r) => r.op != null && r.op !== 4).map((r) => r.p)).size;
    if (ins) i7('3d', `${ins} part(s) not exist in AP POLE (OPERATION_TYPE 4). insert new data.`);
    if (upd) i7('3e', `${upd} part(s) exist in AP POLE (OPERATION_TYPE 1, 2, 3, 5). update data.`);
    const pre = E.filter((r) => headOp.get(r.p) === 1), post = E.filter((r) => headOp.get(r.p) !== 1);
    const made = ([[`LLM9Q880_${id}_1_EXPORT_PRE.xls`, pre.length], [`LLM9Q910_${id}_2_KANBAN.xls`, heads.length], [`LLM9Q880_${id}_3_EXPORT_POST.xls`, post.length]] as [string, number][]).filter(([, n]) => n > 0);
    for (const [f, n] of made) i7('4', `file ${f} created with ${n} row(s).`);
    i7('4e', 'DB connection closed, temp tables dropped.');
    i7('5a', 'login success.');
    for (const [f] of made) {
      i7('6', `MLM90001AINF: ${f} is being processed.`);
      i7('7a', `Log Monitoring searched for ${f}.`);
      files.push(f);
      if (outcome === 'XD07') {
        const err = 'Error on Log Monitoring (simulation)';
        e7('7d', `${f} failed: ${err}. no row saved, next files not uploaded.`);
        message = `AP POLE: ${f} failed: ${err}`;
        ok7 = false;
        break;
      }
      i7('7c', `${f} processed successfully.`);
    }
  }
  if (ok7) {
    set([...K, ...E], 2);
    setApp('XD07', { END_TIME: at, STATUS: 'Success', MESSAGE: files.join(', ') });
    i7('8', `${XD07_PROCESS} is ended with success`);
    i7('9', 'STATUS SUCCESS returned to CDX_SYNC_PARENT.');
  } else {
    set(run, 3);
    setApp('XD07', { END_TIME: at, STATUS: 'Error', MESSAGE: message ?? '' });
    e7('10', `${XD07_PROCESS} is ended with error`);
    i7('9', 'STATUS FAILED returned to CDX_SYNC_PARENT.');
  }
  logs.push({ functionId: 'XD07', processId: XD07_PROCESS, ok: ok7, lines: l7 });

  // ---- XD06 GTOPAS: only after XD07 SUCCESS and when the run has GTOPAS rows
  let ok6 = true;
  if (ok7 && G.length) {
    const l6: LogLine[] = [];
    const i6 = (no: string, text: string) => l6.push({ type: 'Info', no, text });
    const e6 = (no: string, text: string) => l6.push({ type: 'Error', no, text });
    setApp('XD06', { START_TIME: at, END_TIME: '', STATUS: 'Uploading', MESSAGE: '' });
    i6('1', `${XD06_PROCESS} is started.`);
    i6('2', 'SYNC_DT and RUN_TYPE received from the parent flow.');
    i6('3a', `#TMP_GTOPAS_CROSSDOCK created, ${G.length} row(s) inserted and read; connection closed.`);
    i6('4a', 'login success, Crossdock Master opened.');
    const list = [...G].sort((a, b) => a.p.localeCompare(b.p) || (a.dest ?? '').localeCompare(b.dest ?? ''));
    const failed: string[] = [];
    list.forEach((r, i) => {
      const pn = partNoDash(r.p), dc = r.dest ?? '';
      i6('5', `row ${pn} ${dc} searched.`);
      if (outcome === 'XD06' && i === list.length - 1) {
        const err = `destination ${dc} is not registered (simulation)`;
        e6('5d', `row ${pn} ${dc} failed: ${err}. go to next row.`);
        failed.push(`${pn} ${dc}: ${err}`);
      } else if (r.act === 'DELETE') i6('5b', `row ${pn} ${dc} deleted (MZD34006FEI).`);
      else i6('5a', `row ${pn} ${dc} registered (MZD34006FEI).`);
    });
    if (failed.length) {
      ok6 = false;
      message = `GTOPAS: ${failed.join('; ')}`;
      e6('6', `GTOPAS ended with ${failed.length} failed row(s).`);
      set(G, 3);
      setApp('XD06', { END_TIME: at, STATUS: 'Error', MESSAGE: failed.join('; ') });
      e6('8', `${XD06_PROCESS} is ended with error`);
      i6('9a', 'STATUS FAILED returned to CDX_SYNC_PARENT.');
    } else {
      set(G, 2);
      setApp('XD06', { END_TIME: at, STATUS: 'Success' });
      i6('7', `${XD06_PROCESS} is ended with success`);
      i6('9a', 'STATUS SUCCESS returned to CDX_SYNC_PARENT.');
    }
    i6('9b', 'notification e-mail sent by the parent flow.');
    logs.push({ functionId: 'XD06', processId: XD06_PROCESS, ok: ok6, lines: l6 });
  }
  return { stg: next, logs, ok: ok7 && ok6, message };
}

/** Sync status of a part + period from the staging: the status of its waiting row (0) or of its last run (1 / 2 / 3). */
export function syncOfPart(stg: StgRow[], p: string, per: string) {
  const rows = stg.filter((r) => r.p === p && r.per === per);
  const of = (xs: StgRow[]): { st: StgStatus | null; dt: string | null } => {
    if (xs.some((r) => r.st === 0)) return { st: 0, dt: null };
    const dt = (xs.map((r) => r.sdt).filter(Boolean) as string[]).sort().pop() ?? null;
    const last = xs.filter((r) => r.sdt === dt);
    return { st: last.length ? (Math.max(...last.map((r) => r.st)) as StgStatus) : null, dt };
  };
  const ap = of(rows.filter((r) => r.tbl !== 'GTOPAS')), gt = of(rows.filter((r) => r.tbl === 'GTOPAS'));
  return { ap: ap.st, gt: gt.st, apDt: ap.dt, gtDt: gt.dt };
}

/** Seed: the rows of an earlier send for every part that was sent before (status of the run = Sync Status of the part:
 * 1 Uploading, 2 Success, 3 Error), plus the waiting rows (0) of the parts shown No Sync. Past-period rows are all Success. */
export function seedStaging(parts: Part[], curPer: string): StgRow[] {
  const rows: StgRow[] = [];
  for (const p of parts) {
    if (p.st === '0') continue;
    const past = p.per !== curPer;
    // sent before: a Sync date, a past period, or a part that already has a row of an earlier period (so it is in AP POLE)
    const sent = p.syncDt || (past || parts.some((x) => x.p === p.p && x.per < p.per) ? '2026-08-28 10:05' : null);
    const pending = !past && p.syncStatus === '0';
    const ps: PartStatus = p.st === '1' ? '1' : '2';
    const base = { p: p.p, per: p.per, src: 'BATCH', by: 'DADCalc', dt: '2026-08-27 02:00' } as const;
    const done: StgStatus = past ? 2 : p.syncStatus === '1' ? 1 : p.syncStatus === '3' ? 3 : 2;
    const sync = (at: string | null) => (at ? { st: done, sdt: at } : { st: 0 as const, sdt: null });
    rows.push({ ...base, tbl: 'KANBAN', act: 'ADD', ps, pcs: num(p.pc), max: num(p.mc), op: 4, ...sync(sent) });
    if (p.st === '1') {
      // an Inactive part that was sent and is No Sync now waits for the EXPORT DELETE (0) and GTOPAS DELETE of its destinations
      if (sent && pending) {
        const w = { ...base, src: 'SCREEN', by: 'D. Anggraini', dt: '2026-09-03 08:30' } as const;
        for (const d of p.dests.filter((x) => num(x.caseDay) > 0)) {
          rows.push({ ...w, tbl: 'EXPORT', act: 'DELETE', dest: d.destCode, ot: d.orderType, cd: 0, st: 0, sdt: null });
          if (p.per <= curPer) rows.push({ ...w, tbl: 'GTOPAS', act: 'DELETE', dest: d.destCode, st: 0, sdt: null });
        }
        rows.push({ ...w, tbl: 'KANBAN', act: 'KEEP', ps, pcs: num(p.pc), max: num(p.mc), op: 5, st: 0, sdt: null });
      }
      continue;
    }
    for (const d of p.dests) {
      rows.push({ ...base, tbl: 'EXPORT', act: 'ADD', dest: d.destCode, ot: d.orderType, cd: num(d.caseDay), ...sync(sent) });
    }
    // GTOPAS has no PERIOD: a Next-period part gets its GTOPAS rows at the month change (gtopasRollover)
    if (p.per <= curPer) {
      for (const code of new Set(p.dests.map((d) => d.destCode))) {
        rows.push({ ...base, tbl: 'GTOPAS', act: 'ADD', dest: code, ...sync(sent) });
      }
    }
    // a sent part shown No Sync: one change after the last send (Max Case/Day lowered by 1 on the screen), Kanban EDIT
    if (sent && pending) {
      rows.push({ ...base, src: 'SCREEN', by: 'D. Anggraini', dt: '2026-09-02 09:00', tbl: 'KANBAN', act: 'EDIT', ps, pcs: num(p.pc), max: num(p.mc), op: 1, st: 0, sdt: null });
    }
  }
  return rows.map((r, i) => ({ ...r, id: i + 1 }));
}
