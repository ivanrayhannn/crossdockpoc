import readXlsxFile from 'read-excel-file';
import { blankPart, CUR_PER, DESTINATION_MASTER, masterName, NEXT_PER, ORDER_TYPES, sumCaseDay, validMasterParts } from '../../data/seed';
import { num, roundUp } from '../../lib/format';
import { PART_STATUS, sameKey, type DestRow, type HistRow, type LogLine, type Part, type PartStatus, type TempDestRow, type TempPartRow } from '../../types';
import { addHistRows, editHistRows } from './history';
import { MAPPING_TEMPLATE_COLUMNS } from './mappingExport';
import { PART_TEMPLATE_COLUMNS } from './partList';
import { exportRows, kanbanRows, runIdOf, type NewRow } from './staging';

/**
 * XD02 (Cross Dock Part Master upload) and XD03 (Part Destination Mapping upload) run in the browser.
 * Steps and log messages follow the Func_Flow / Logging_Message sheets (UISS spelling kept: 'Succesfully',
 * 'permanet tabel'): 1 start, 2-3 insert into the temp table, 4 basic validation (mandatory / length / format,
 * then duplication), 5 business validation, 6 insert or update the permanent table (+ history + staging), 7 / 8 end.
 * Every failing row of a step is logged, then the batch stops (message 8). The functions are pure: they return the
 * log lines and the changes for the state to apply when ok.
 */

export const XD02_FN = 'XD02_Batch_CrossDockPartMasterUpload';
export const XD03_FN = 'XD03_UISS_Batch_PartDestinationMappingUpload';

export interface BatchCtx {
  /** TB_M_PART_CANDIDATE (+ _DEST) as they are when the batch starts. */
  parts: Part[];
  /** Param.UserLogin and Param.SystemDate, stamped on every row the batch writes. */
  user: string;
  at: string;
  now: Date;
  /** Called for every log line as it is produced (the modal shows the log while the batch runs). */
  onLine?: (line: LogLine) => void;
}

export interface UploadRun {
  /** Batch ID = PROCESS_ID of the temp rows = LAST_UPLOAD_ID / UPLOAD_ID of the written rows. */
  processId: number;
  fn: string;
  ok: boolean;
  lines: LogLine[];
  /** TB_T_PART_CANDIDATE / TB_T_PART_CANDIDATE_DEST of this run (empty when the file could not be read). */
  tempParts: TempPartRow[];
  tempDests: TempDestRow[];
  /** Changes to apply when ok. */
  parts: Part[];
  hist: HistRow[];
  stg: NewRow[];
  /** PERIOD of the uploaded rows when they all share one (XD02: the file's PERIOD; XD03: N). */
  period: string | null;
}

/** TB_R_LOG_D of one run: the lines in order, pushed to the listener as they are written. */
class BatchLog {
  lines: LogLine[] = [];
  private readonly onLine?: (line: LogLine) => void;
  constructor(onLine?: (line: LogLine) => void) {
    this.onLine = onLine;
  }
  private push(line: LogLine) {
    this.lines.push(line);
    this.onLine?.(line);
  }
  info(no: string, text: string) {
    this.push({ type: 'Info', no, text });
  }
  error(no: string, text: string) {
    this.push({ type: 'Error', no, text });
  }
}

const MSG = {
  invalidFile: 'Invalid file format. Only .xlsx files are allowed',
  tempStart: 'Executing Insert data into table temp process',
  tempOk: 'Succesfully Insert data into table temp',
  basic: 'Executing Checking Basic Validation process',
  business: 'Executing Business Validation process',
  permStart: 'Executing Insert or Update into permanet tabel process',
  permOk: 'Succesfully Insert or Update into permanet tabel',
} as const;

/** Cell text of the file (TB_T_* columns are varchar(500)): dates as YYYYMM (PERIOD), numbers as typed, text trimmed. */
function cellText(v: unknown): string {
  if (v == null) return '';
  if (v instanceof Date) return `${v.getFullYear()}${String(v.getMonth() + 1).padStart(2, '0')}`;
  return String(v).trim();
}

const isInt = (s: string) => /^\d+$/.test(s);
const isPeriod = (s: string) => /^\d{6}$/.test(s) && Number(s.slice(4)) >= 1 && Number(s.slice(4)) <= 12;
const errMsg = (e: unknown) => (e instanceof Error ? e.message : String(e));

/** Step 3: reads sheet 1 (row 1 = header, matched by title, case-insensitive) into one record per data row. */
async function readSheet(file: File, columns: readonly string[]): Promise<{ rows: Record<string, string>[] } | { err: string }> {
  if (!file.name.toLowerCase().endsWith('.xlsx')) return { err: MSG.invalidFile };
  let raw: unknown[][];
  try {
    raw = (await readXlsxFile(file)) as unknown[][];
  } catch (e) {
    return { err: errMsg(e) || 'The file cannot be read' };
  }
  const header = (raw[0] ?? []).map((c) => cellText(c).toUpperCase());
  const idx = columns.map((c) => header.indexOf(c.toUpperCase()));
  const missing = columns.filter((_, i) => idx[i] < 0);
  if (missing.length) return { err: `Column ${missing.join(', ')} not found in the file` };
  const rows = raw
    .slice(1)
    .map((r) => Object.fromEntries(columns.map((c, i) => [c, cellText(r[idx[i]])])))
    .filter((r) => Object.values(r).some((v) => v !== ''));
  if (!rows.length) return { err: 'The file has no data row' };
  return { rows };
}

/** Mandatory -> length -> format of one field; the first failing rule is the message (Func_Desc 4.a). */
function fieldRule(value: string, opts: { maxLen?: number; int?: boolean; codes?: readonly string[]; period?: boolean }): string | null {
  if (!value) return 'be filled';
  if (opts.maxLen && value.length > opts.maxLen) return `be max length ${opts.maxLen}`;
  if (opts.int && !isInt(value)) return 'be Int';
  if (opts.period && !isPeriod(value)) return 'be YYYYMM';
  if (opts.codes && !opts.codes.includes(value)) return `be ${opts.codes.slice(0, -1).join(', ')} or ${opts.codes[opts.codes.length - 1]}`;
  return null;
}

/* ================================================================ XD02: Part List upload */

export async function runPartUpload(file: File, ctx: BatchCtx): Promise<UploadRun> {
  const processId = Number(runIdOf(ctx.now));
  const log = new BatchLog(ctx.onLine);
  const base = { processId, fn: XD02_FN, tempParts: [] as TempPartRow[], tempDests: [], parts: ctx.parts, hist: [], stg: [], period: null };
  const fail = (): UploadRun => {
    log.info('8', `${processId} is ended with error`);
    return { ...base, ok: false, lines: log.lines };
  };

  log.info('1', `${XD02_FN} is started.`);
  log.info('2', MSG.tempStart);

  // 3. delete the previous temp data, insert the file rows into TB_T_PART_CANDIDATE
  const read = await readSheet(file, PART_TEMPLATE_COLUMNS);
  if ('err' in read) {
    log.error('3.b', `Error found : ${read.err}`);
    return fail();
  }
  const [cPart, cPer, cMad, cPcs, cMax, cSt] = PART_TEMPLATE_COLUMNS;
  const temp: TempPartRow[] = read.rows.map((r, i) => ({
    processId, seqNo: i + 1, partNo: r[cPart], period: r[cPer] || NEXT_PER, minMad: r[cMad], pcsCase: r[cPcs], maxCaseDay: r[cMax], partStatus: r[cSt],
    createdBy: ctx.user, createdDt: ctx.at,
  }));
  base.tempParts = temp;
  log.info('3.a', MSG.tempOk);

  // 4.a mandatory, length and format (Func_Desc F13-F17), every failing field of every row; PERIOD = N+1 (Func_Flow BT91)
  log.info('4', MSG.basic);
  const statusCodes = PART_STATUS.map((s) => s.cd);
  let bad = false;
  for (const t of temp) {
    const checks: [string, string | null][] = [
      [cPart, fieldRule(t.partNo, { maxLen: 12 })],
      [cPer, fieldRule(t.period, { maxLen: 6, period: true }) ?? (t.period !== NEXT_PER ? `be ${NEXT_PER}` : null)],
      [cMad, fieldRule(t.minMad, { int: true })],
      [cPcs, fieldRule(t.pcsCase, { int: true })],
      [cMax, fieldRule(t.maxCaseDay, { int: true })],
      [cSt, fieldRule(t.partStatus, { maxLen: 1, codes: statusCodes })],
    ];
    for (const [field, rule] of checks) {
      if (!rule) continue;
      bad = true;
      log.error('4.a', `Error checking basic validation for Part No${t.partNo}, ${field} must ${rule}.`);
    }
  }
  if (bad) return fail();

  // 4.b duplication in the file: PART_NO only (Func_Desc F31-F33)
  const seen = new Set<string>();
  const dup = new Set<string>();
  for (const t of temp) {
    const k = t.partNo;
    if (seen.has(k) && !dup.has(k)) {
      dup.add(k);
      log.error('4.b', `Error duplication from Part No ${t.partNo}`);
    }
    seen.add(k);
  }
  if (dup.size) return fail();

  // 5.a part in TB_M_PART_MASTER (valid today); 5.b Max Case/Day against SUM(CASE_DAY) of the existing candidate row
  log.info('5', MSG.business);
  const master = new Set(validMasterParts(ctx.now).map((m) => m.PART_NO));
  for (const t of temp) {
    if (!master.has(t.partNo)) {
      bad = true;
      log.error('5.a', `Part No ${t.partNo} not exist in table Part Master`);
      continue;
    }
    const existing = ctx.parts.find((p) => p.p === t.partNo && p.per === t.period);
    const sum = existing ? sumCaseDay(existing.dests) : 0;
    if (existing && num(t.maxCaseDay) < sum) {
      bad = true;
      log.error('5.b', `Part No ${t.partNo} Max Case/Day must more than total CASE/DAY mapping destination (${sum})`);
    }
  }
  if (bad) return fail();

  // 6. insert or update TB_M_PART_CANDIDATE, TB_H_PART_CANDIDATE per field, TB_H_STG_APPOLE_KANBAN (Data_Map AM77-AZ121):
  // the update touches MIN_MAD, PCS_CASE, MAX_CASE_DAY, TOTAL_PCS_DAY, PART_STATUS, LAST_UPLOAD_ID, CHANGED_* only
  log.info('6', MSG.permStart);
  const parts = ctx.parts.map((p) => ({ ...p }));
  const hist: HistRow[] = [];
  const stg: NewRow[] = [];
  try {
    const meta = { source: 'Upload' as const, uploadId: processId, by: ctx.user, at: ctx.at };
    for (const t of temp) {
      const pc = num(t.pcsCase), mc = num(t.maxCaseDay);
      const cols = { minMad: num(t.minMad), pc, mc, totalPcsDay: pc * mc, st: t.partStatus as PartStatus, lastUploadId: processId };
      const i = parts.findIndex((p) => p.p === t.partNo && p.per === t.period);
      if (i >= 0) {
        const prev = parts[i];
        const next: Part = { ...prev, ...cols, changedBy: ctx.user, changedDt: ctx.at };
        parts[i] = next;
        hist.push(...editHistRows(prev, next, meta));
        stg.push(...kanbanRows(prev, next, ctx.user, ctx.at, 'UPLOAD'));
      } else {
        const next: Part = {
          ...blankPart(), p: t.partNo, n: masterName(t.partNo).slice(0, 40), per: t.period, ...cols,
          syncStatus: '0', syncDt: null, syncMessage: null, lastSource: 'UPLOAD', createdBy: ctx.user, createdDt: ctx.at,
        };
        parts.push(next);
        hist.push(...addHistRows(next, meta));
        // an Active part inserted by the file gets its KANBAN ADD staging row (Data_Map AM88-AZ100); a Candidate none
        stg.push(...kanbanRows({ ...next, st: '0', dests: [] }, next, ctx.user, ctx.at, 'UPLOAD'));
      }
    }
  } catch (e) {
    log.error('6.b', `Error found : ${errMsg(e)}`);
    return fail();
  }
  log.info('6.a', MSG.permOk);
  log.info('7', `${processId} is ended with success`);
  const periods = new Set(temp.map((t) => t.period));
  return { ...base, ok: true, lines: log.lines, parts, hist, stg, period: periods.size === 1 ? temp[0].period : null };
}

/* ================================================================ XD03: Mapping Destination upload (period N) */

export async function runMappingUpload(file: File, ctx: BatchCtx): Promise<UploadRun> {
  const processId = Number(runIdOf(ctx.now));
  const log = new BatchLog(ctx.onLine);
  const base = { processId, fn: XD03_FN, tempParts: [], tempDests: [] as TempDestRow[], parts: ctx.parts, hist: [], stg: [], period: CUR_PER };
  const fail = (): UploadRun => {
    log.info('8', `${processId} is ended with error`);
    return { ...base, ok: false, lines: log.lines };
  };

  log.info('1', `${XD03_FN} is started.`);
  log.info('2', MSG.tempStart);

  // 3. insert the file rows into TB_T_PART_CANDIDATE_DEST; PERIOD = Param.SystemMonth (Data_Map AZ18)
  const read = await readSheet(file, MAPPING_TEMPLATE_COLUMNS);
  if ('err' in read) {
    log.error('3.b', `Error found : ${read.err}`);
    return fail();
  }
  const [cPart, cDest, cCase, cOt] = MAPPING_TEMPLATE_COLUMNS;
  const temp: TempDestRow[] = read.rows.map((r, i) => ({
    processId, seqNo: i + 1, partNo: r[cPart], destCode: r[cDest], period: CUR_PER, orderType: r[cOt], caseDay: r[cCase],
    createdBy: ctx.user, createdDt: ctx.at,
  }));
  base.tempDests = temp;
  log.info('3.a', MSG.tempOk);

  // 4.a mandatory, length and format (Func_Desc F13-F17; ORDER_TYPE varchar(2) per the ERD)
  log.info('4', MSG.basic);
  let bad = false;
  for (const t of temp) {
    const checks: [string, string | null][] = [
      [cPart, fieldRule(t.partNo, { maxLen: 12 })],
      [cDest, fieldRule(t.destCode, { maxLen: 7 })],
      [cCase, fieldRule(t.caseDay, { int: true })],
      ['PERIOD', fieldRule(t.period, { maxLen: 6, period: true })],
      [cOt, fieldRule(t.orderType, { maxLen: 2 })],
    ];
    for (const [field, rule] of checks) {
      if (!rule) continue;
      bad = true;
      log.error('4.a', `Error checking basic validation for Part No${t.partNo} and Dest Code ${t.destCode}, ${field} must ${rule}.`);
    }
  }
  if (bad) return fail();

  // 4.b duplication in the file: PART_NO + DEST CODE + ORDER_TYPE + PERIOD
  const seen = new Set<string>();
  const dup = new Set<string>();
  for (const t of temp) {
    const k = `${t.partNo}|${t.destCode}|${t.orderType}|${t.period}`;
    if (seen.has(k) && !dup.has(k)) {
      dup.add(k);
      log.error('4.b', `Error duplication from Part No ${t.partNo} and Dest Code ${t.destCode}`);
    }
    seen.add(k);
  }
  if (dup.size) return fail();

  // 5. business validation in the order of Func_Flow BT94-BU113, the batch stops at the first failing sub-step:
  // 5.a candidate of period N, 5.b destination master, 5.C SUM(CASE_DAY) per part with the file values replacing the
  // rows of the same key (decision 9), 5.D order type
  log.info('5', MSG.business);
  const destCodes = new Set(DESTINATION_MASTER.map((d) => d.DESTINATION_CD));
  const orderTypes: readonly string[] = ORDER_TYPES;
  const parts = ctx.parts.map((p) => ({ ...p, dests: p.dests.map((d) => ({ ...d })) }));
  const partOf = (t: TempDestRow) => parts.find((p) => p.p === t.partNo && p.per === t.period);
  for (const t of temp) {
    if (partOf(t)) continue;
    bad = true;
    log.error('5.a', `Part No ${t.partNo} not exist in table Part Master Candidate`);
  }
  if (bad) return fail();
  for (const t of temp) {
    if (destCodes.has(t.destCode)) continue;
    bad = true;
    log.error('5.b', `Part No ${t.partNo} not exist in table Destination Master ${t.destCode}`);
  }
  if (bad) return fail();
  const nextDests = new Map<string, DestRow[]>();
  for (const t of temp) {
    const part = partOf(t)!;
    const list = nextDests.get(part.p) ?? part.dests.map((d) => ({ ...d }));
    const caseDay = num(t.caseDay);
    const pcsDay = num(part.pc) * caseDay;
    const percentage = part.totalPcsDay ? roundUp((pcsDay / part.totalPcsDay) * 100) : 0;
    const i = list.findIndex((d) => d.destCode === t.destCode && d.orderType === t.orderType);
    if (i >= 0) list[i] = { ...list[i], caseDay, pcsDay, percentage, changedBy: ctx.user, changedDt: ctx.at };
    else list.push({ destCode: t.destCode, orderType: t.orderType, caseDay, pcsDay, percentage, createdBy: ctx.user, createdDt: ctx.at, changedBy: null, changedDt: null });
    nextDests.set(part.p, list);
  }
  for (const [p, list] of nextDests) {
    const part = parts.find((x) => sameKey(x, { p, per: CUR_PER }))!;
    const sum = sumCaseDay(list);
    if (sum > num(part.mc)) {
      bad = true;
      log.error('5.C', `Part No ${p} Total CASE/DAY mapping destination (${sum}) must less than Max Case/Day`);
    }
  }
  if (bad) return fail();
  for (const t of temp) {
    if (orderTypes.includes(t.orderType)) continue;
    bad = true;
    log.error('5.D', `ORDER TYPE MUST ${ORDER_TYPES.join(', ')}`);
  }
  if (bad) return fail();

  // 6. insert or update TB_M_PART_CANDIDATE_DEST; staging EXPORT / GTOPAS with SOURCE 'BATCH' (Data_Map AZ85 / AZ109);
  // no TB_H_PART_CANDIDATE row (XD03 Gen_Desc BE18-BE19)
  log.info('6', MSG.permStart);
  const stg: NewRow[] = [];
  try {
    for (const [p, list] of nextDests) {
      const i = parts.findIndex((x) => sameKey(x, { p, per: CUR_PER }));
      const prev = parts[i];
      stg.push(...exportRows(prev, prev.dests, list, ctx.user, ctx.at, 'BATCH'));
      parts[i] = { ...prev, dests: list };
    }
  } catch (e) {
    log.error('6.b', `Error found : ${errMsg(e)}`);
    return fail();
  }
  log.info('6.a', MSG.permOk);
  log.info('7', `${processId} is ended with success`);
  return { ...base, ok: true, lines: log.lines, parts, hist: [], stg };
}
