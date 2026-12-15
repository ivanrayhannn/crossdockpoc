import { useCallback, useMemo, useState } from 'react';
import { blankDest, blankPart, cloneSeedParts, CUR_PER, destName, masterName, seedHistory, sumCaseDay } from '../../data/seed';
import { dec, isIntText, isNumText, nextPeriod, nowStamp, num, parseDt, roundUp } from '../../lib/format';
import { keyOf, sameKey, type DestRow, type HistRow, type LogLine, type MappingQuery, type ModalKind, type Notice, type Part, type PartKey, type PartQuery, type TabView, type TempDestRow, type TempPartRow, type UploadRecord } from '../../types';
import { addLogRecord } from '../asnCrossdock/asnStore';
import { runCalcBatch, type CalcPartResult } from './calcBatch';
import { addHistRows, editHistRows, histOf as histRowsOf, upsertHist } from './history';
import { downloadMappingTemplate, downloadMappingXlsx, selectMappingRows } from './mappingExport';
import { downloadPartsXlsx, downloadPartTemplate, selectParts } from './partList';
import { addRows, appendRows, exportRows, gtopasRollover, kanbanRows, runIdOf, runRobots, seedStaging, takeRun, type RunType, type StgRow, type SyncOutcome } from './staging';
import { runMappingUpload, runPartUpload, XD02_FN, XD03_FN } from './uploadBatch';

const DEFAULT_Q: PartQuery = { partNos: [], name: '', per: CUR_PER, partStatus: [] };
const DEFAULT_MQ: MappingQuery = { per: CUR_PER, partNos: [], syncStatus: [] };

/** Param.UserLogin of the prototype. */
export const EDITOR = 'D. Anggraini';
/** User of the end-of-month job (XD06 Data_Map AU42 'Job user (TBD)'). */
export const EOM_JOB_USER = 'EOM.Job';
/** Title of the sync interfaces. */
export const SYNC_TITLE = 'XD07 (AP POLE) / XD06 (GTOPAS)';

/** Screen texts of Display_Message / Operation_Desc that carry no parameter. */
export const MSG = {
  leave: 'Are you sure you want to leave this page? Unsaved changes will be lost.',
  noDownload: 'No data found to download file',
  noData: 'MNSPSTD006E : No Data Found',
  backDateEdit: 'Cannot edit data back date',
  backDateDelete: 'Cannot delete data back date',
} as const;

/** Mapping Destination Add / Edit modal: the part row it belongs to (key.p = '' until the Add form picks a Part No;
 * the period is always N, Validation_MD E25), the destination row being edited and, on Edit, the key of the row as it
 * was opened (DEST_CODE, ORDER_TYPE: the update key of Data_Map CF140-CF143; Order Type stays editable, D55). */
export interface DestForm {
  key: PartKey;
  row: DestRow;
  isEdit: boolean;
  orig: { destCode: string; orderType: string } | null;
}

/** Upload modal state: the log header (TB_R_LOG_H) of the run and its lines (TB_R_LOG_D) as the batch writes them. */
export interface UploadState {
  record: UploadRecord;
  lines: LogLine[];
}

/** TB_T_PART_CANDIDATE / TB_T_PART_CANDIDATE_DEST: the rows of the last upload (a new run deletes then inserts). */
export interface TempTables {
  parts: TempPartRow[];
  dests: TempDestRow[];
}

/** 'YYYY-MM-DD HH:mm:ss' of the log rows. */
const logStamp = (d: Date = new Date()) => `${nowStamp(d)}:${String(d.getSeconds()).padStart(2, '0')}`;

const cloneDests = (dests: DestRow[]): DestRow[] => dests.map((d) => ({ ...d }));
const clonePart = (p: Part): Part => ({ ...p, dests: cloneDests(p.dests) });
const maxDt = (xs: (string | null)[]): string | null => xs.filter((x): x is string => !!x).sort((a, b) => parseDt(a) - parseDt(b)).pop() ?? null;

export function useCrossdockState() {
  const [parts, setParts] = useState<Part[]>(() => cloneSeedParts());
  // Staging of the final ERD: one row per PK (key + ACTION), written in the same save as the master (SP_STG_WRITE).
  const [stg, setStg] = useState<StgRow[]>(() => seedStaging(cloneSeedParts(), CUR_PER));
  // TB_H_PART_CANDIDATE
  const [hist, setHist] = useState<HistRow[]>(() => seedHistory());
  const [view, setView] = useState<TabView>('part');
  const [modal, setModal] = useState<ModalKind>(null);
  const [form, setForm] = useState<Part | null>(null);
  const [editKey, setEditKey] = useState<PartKey | null>(null);
  const [expand, setExpand] = useState<Record<string, boolean>>({});
  const [destForm, setDestForm] = useState<DestForm | null>(null);
  // q = criteria being typed; aq = criteria applied by [Search]; null = Initial Mode of a tab (no retrieval yet,
  // Gen_Desc BX13). Lists filter on aq / amq only.
  const [q, setQ] = useState<PartQuery>(DEFAULT_Q);
  const [aq, setAq] = useState<PartQuery | null>(null);
  const [mq, setMq] = useState<MappingQuery>(DEFAULT_MQ);
  const [amq, setAmq] = useState<MappingQuery | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [upload, setUpload] = useState<UploadState | null>(null);
  const [lastUpload, setLastUpload] = useState<UploadRecord | null>(null);
  const [temp, setTemp] = useState<TempTables>({ parts: [], dests: [] });

  const partRows = useMemo(() => (aq ? selectParts(parts, aq) : []), [parts, aq]);
  const mappingRows = useMemo(() => (amq ? selectMappingRows(parts, amq) : []), [parts, amq]);
  /** 'Last Calc' = MAX(CALC_DT), 'Last Sync' = MAX(SYNC_DT) of TB_M_PART_CANDIDATE. */
  const lastCalc = useMemo(() => maxDt(parts.map((p) => p.calcDt)), [parts]);
  const lastSync = useMemo(() => maxDt(parts.map((p) => p.syncDt)), [parts]);

  const findPart = useCallback((k: PartKey) => parts.find((p) => sameKey(p, k)), [parts]);
  const histOf = useCallback((p: string) => histRowsOf(hist, p), [hist]);

  const info = (text: string) => setNotice({ type: 'Info', text });
  const fail = (text: string) => setNotice({ type: 'Error', text });
  const dismissNotice = useCallback(() => setNotice(null), []);
  const confirmYes = useCallback(() => {
    const n = notice;
    setNotice(null);
    n?.onYes?.();
  }, [notice]);

  /* ------------------------------------------------------------ Part Add / Edit / History */

  const openFor = useCallback(
    (key: PartKey | null, modalKind: ModalKind) => {
      const src = key ? findPart(key) : undefined;
      setForm(src ? clonePart(src) : blankPart());
      setModal(modalKind);
      setEditKey(src ? { p: src.p, per: src.per } : null);
    },
    [findPart],
  );

  const patch = useCallback((fn: (f: Part) => void) => {
    setForm((prev) => {
      if (!prev) return prev;
      const next = clonePart(prev);
      fn(next);
      return next;
    });
  }, []);

  /** Add form: Part No picked from TB_M_PART_MASTER; Part Name = LEFT(PART_NAME, 40). */
  const selectMasterPart = useCallback(
    (partNo: string) =>
      patch((f) => {
        f.p = partNo;
        f.n = masterName(partNo).slice(0, 40);
      }),
    [patch],
  );

  const closeModal = useCallback(() => {
    setModal(null);
    setForm(null);
    setEditKey(null);
    setDestForm(null);
    setUpload(null);
  }, []);

  /** Cancel / [x] of a modal: confirm first (Display_Message AW10). */
  const confirmLeave = useCallback(() => setNotice({ type: 'Confirm', text: MSG.leave, onYes: closeModal }), [closeModal]);

  /** [Save] of the Part form (Operation_Desc Y55-Y95 add, Y122-Y157 edit). */
  const commit = useCallback(() => {
    if (!form) return;
    const required: [string, unknown][] = [['Part No', form.p], ['Part Name', form.n], ['Period', form.per], ['Min MAD', form.minMad], ['PCS/Case', form.pc], ['Max Case/Day', form.mc]];
    const missing = required.find(([, v]) => v === '' || v == null);
    if (missing) return fail(`${missing[0]} is required`);
    // Format 'Number' (Validation_PL F7-F9): Min MAD decimal, PCS/Case and Max Case/Day integer(8)
    if (!isNumText(form.minMad)) return fail('Min MAD must be Number');
    const notInt = ([['PCS/Case', form.pc], ['Max Case/Day', form.mc]] as [string, unknown][]).find(([, v]) => !isIntText(v as string));
    if (notInt) return fail(`${notInt[0]} must be Int`);
    const prev = editKey ? parts.find((p) => sameKey(p, editKey)) : undefined;
    if (editKey && !prev) return fail(`${form.p} not found`);
    if (prev) {
      const sum = sumCaseDay(prev.dests);
      if (num(form.mc) < sum) return fail(`Max Case/Day must more than total CASE/DAY mapping destination (${sum})`);
    }
    const at = nowStamp();
    const pc = num(form.pc), mc = num(form.mc);
    // Edit updates MIN_MAD, PCS_CASE, MAX_CASE_DAY, TOTAL_PCS_DAY, PART_STATUS, SYNC_STATUS 0, SYNC_DT null, CHANGED_* only
    // (Data_Map AM53-AO64): SYNC_MESSAGE, LAST_SOURCE and LAST_UPLOAD_ID of the row stay (an uploaded row keeps 'UPLOAD' + its
    // upload id). Add sets every column, LAST_SOURCE = 'SCREEN' (AZ24).
    const next: Part = {
      ...form, minMad: dec(form.minMad), pc, mc, totalPcsDay: pc * mc, syncStatus: '0', syncDt: null,
      ...(prev
        ? { syncMessage: prev.syncMessage, lastSource: prev.lastSource, lastUploadId: prev.lastUploadId, changedBy: EDITOR, changedDt: at, dests: cloneDests(prev.dests) }
        : { syncMessage: null, lastSource: 'SCREEN' as const, lastUploadId: null, createdBy: EDITOR, createdDt: at, changedBy: null, changedDt: null, dests: [] }),
    };
    const meta = { source: 'Screen' as const, uploadId: null, by: EDITOR, at };
    setHist((h) => upsertHist(h, prev ? editHistRows(prev, next, meta) : addHistRows(next, meta)));
    // Staging of the save: KANBAN ADD / EDIT (Active part); Active -> Inactive: EXPORT DELETE (0) and GTOPAS DELETE per destination.
    const rows = kanbanRows(prev, next, EDITOR, at);
    if (rows.length) setStg((s) => addRows(s, rows, CUR_PER));
    setParts((ps) => (prev ? ps.map((p) => (sameKey(p, next) ? next : p)) : [...ps, next]));
    setModal(null);
    setForm(null);
    setEditKey(null);
    info(`${next.p} ${prev ? 'updated' : 'inserted'} successfully.`);
  }, [form, editKey, parts]);

  const addPart = useCallback(() => openFor(null, 'part'), [openFor]);

  /* ------------------------------------------------------------ Search / Download / Calc */

  const runSearch = useCallback(() => setAq(q), [q]);
  /** [Clear]: the criteria go back to their initial values (Period = system month) and the grid is emptied (Operation_Desc Y183). */
  const clearQ = useCallback(() => {
    setQ(DEFAULT_Q);
    setAq(null);
  }, []);
  /** [Search] of the Mapping Destination: Calculation Period is mandatory (Item_Desc B34, Display_Message 'Param.NameField is required'). */
  const runMappingSearch = useCallback(() => {
    if (!mq.per) return fail('Calculation Period is required');
    setAmq(mq);
  }, [mq]);
  /** [Clear] of the Mapping Destination: criteria back to Period = N, grid emptied (Operation_Desc Y363). */
  const clearMq = useCallback(() => {
    setMq(DEFAULT_MQ);
    setAmq(null);
  }, []);

  const onDownloadError = (err: unknown) => {
    console.error('Download failed', err);
    setNotice({ type: 'Error', text: 'Download failed. Please try again.' });
  };
  /** [Download]: the grid of the active search (Operation_Desc Y186-Y189 / Y366-Y369). */
  const downloadParts = useCallback(() => {
    if (!partRows.length) return fail(MSG.noDownload);
    downloadPartsXlsx(partRows).catch(onDownloadError);
  }, [partRows]);
  const downloadMapping = useCallback(() => {
    if (!amq || !mappingRows.length) return fail(MSG.noDownload);
    downloadMappingXlsx(mappingRows, amq.per).catch(onDownloadError);
  }, [mappingRows, amq]);
  const downloadTemplate = useCallback((target: 'part' | 'mapping') => {
    (target === 'part' ? downloadPartTemplate() : downloadMappingTemplate()).catch(onDownloadError);
  }, []);

  /** [Calc DAD] calls the batch (Operation_Desc Y209-Y210): XD04 then XD05 for period N in the browser (calcBatch.ts). The
   * N / N+1 part and destination rows, the CALC history rows and the staging rows (direct inserts, SOURCE 'BATCH') are
   * applied. XD05 writes no CALC_DT (not in its Data_Map), so 'Last Calc' does not move. The step log opens in the upload
   * modal and both runs go to Log Monitoring. */
  const [calcResults, setCalcResults] = useState<CalcPartResult[]>([]);
  const runCalc = useCallback((target: 'dad') => {
    if (target !== 'dad') return;
    const now = new Date();
    const startedAt = logStamp(now);
    const r = runCalcBatch(parts, EDITOR, nowStamp(now), now);
    if (r.run.ok) {
      setParts(r.parts);
      if (r.hist.length) setHist((h) => upsertHist(h, r.hist));
      if (r.stg.length) setStg((s) => appendRows(s, r.stg));
    }
    setCalcResults(r.results);
    const record: UploadRecord = { target: 'calc', batchId: Number(runIdOf(now)), fn: 'XD04 + XD05', fileName: '', status: r.run.ok ? 'SUCCESS' : 'ERROR', startedAt, endedAt: logStamp() };
    setUpload({ record, lines: r.lines });
    setModal('upload');
  }, [parts]);

  /* ------------------------------------------------------------ Mapping Destination rows */

  const toggleExpand = useCallback((key: PartKey) => {
    const k = keyOf(key);
    setExpand((prev) => ({ ...prev, [k]: !prev[k] }));
  }, []);

  /** [Add] of the toolbar (key null: the form picks a part of period N, Validation_MD B25) or [Edit] of an expand row;
   * Edit of a past period is refused (Operation_Desc Y297-Y298). */
  const openDest = useCallback(
    (key: PartKey | null, row: DestRow | null) => {
      if (row && key && key.per < CUR_PER) return fail(MSG.backDateEdit);
      setDestForm({
        key: key ? { p: key.p, per: key.per } : { p: '', per: CUR_PER },
        row: row ? { ...row } : blankDest(),
        isEdit: !!row,
        orig: row ? { destCode: row.destCode, orderType: row.orderType } : null,
      });
      setModal('dest');
    },
    [],
  );

  /** Add form: Part No picked among the TB_M_PART_CANDIDATE rows of period N. */
  const selectDestPart = useCallback((partNo: string) => setDestForm((prev) => (prev ? { ...prev, key: { ...prev.key, p: partNo } } : prev)), []);

  const patchDest = useCallback((fn: (d: DestRow) => void) => {
    setDestForm((prev) => {
      if (!prev) return prev;
      const row = { ...prev.row };
      fn(row);
      return { ...prev, row };
    });
  }, []);

  /** [Save] of the destination form (Operation_Desc Y272-Y293 add, Y327-Y347 edit). */
  const saveDestRow = useCallback(() => {
    if (!destForm) return;
    const { key, row, isEdit, orig } = destForm;
    const required: [string, unknown][] = [['Part No', key.p], ['Destination Code', row.destCode], ['Order Type', row.orderType], ['Case/Day', row.caseDay]];
    const missing = required.find(([, v]) => v === '' || v == null);
    if (missing) return fail(`${missing[0]} is required`);
    const part = parts.find((p) => sameKey(p, key));
    if (!part) return fail(`${key.p} not found`);
    if (!destName(row.destCode)) return fail(`Destination Code ${row.destCode} is not registered`);
    const isKey = (d: DestRow, k: { destCode: string; orderType: string }) => d.destCode === k.destCode && d.orderType === k.orderType;
    // Edit replaces the row opened (orig key); the new key must not hit another row of the part
    const same = (d: DestRow) => isKey(d, isEdit && orig ? orig : row);
    const keyChanged = isEdit && !!orig && !isKey(row, orig);
    if ((!isEdit || keyChanged) && part.dests.some((d) => isKey(d, row))) return fail(`${key.p}, ${row.destCode} and Order Type ${row.orderType} already exist`);
    if (isEdit && !part.dests.some(same)) return fail(`${key.p}, ${row.destCode} and Order Type ${orig?.orderType ?? row.orderType} not found`);
    // Format 'Number' (Validation_MD F27): CASE_DAY is integer(8), the value keyed in is the value saved
    if (!isIntText(row.caseDay)) return fail('Case/Day must be Int');
    const caseDay = num(row.caseDay);
    const sum = sumCaseDay(part.dests.filter((d) => !same(d))) + caseDay;
    if (sum > num(part.mc)) return fail(`Total CASE/DAY mapping destination (${sum}) must less than Max Case/Day`);
    const at = nowStamp();
    const pcsDay = num(part.pc) * caseDay;
    const percentage = part.totalPcsDay ? roundUp((pcsDay / part.totalPcsDay) * 100) : 0;
    const saved: DestRow = isEdit
      ? { ...row, caseDay, pcsDay, percentage, changedBy: EDITOR, changedDt: at }
      : { ...row, caseDay, pcsDay, percentage, createdBy: EDITOR, createdDt: at, changedBy: null, changedDt: null };
    const dests = isEdit ? part.dests.map((d) => (same(d) ? saved : d)) : [...part.dests, saved];
    // One EXPORT change for the row (+ GTOPAS ADD when the destination is new); the part's CHANGED_* stay untouched.
    const rows = exportRows(part, part.dests, dests, EDITOR, at);
    if (rows.length) setStg((s) => addRows(s, rows, CUR_PER));
    setParts((ps) => ps.map((p) => (sameKey(p, key) ? { ...p, dests } : p)));
    setExpand((e) => ({ ...e, [keyOf(key)]: true }));
    setModal(null);
    setDestForm(null);
    info(`${key.p}, ${row.destCode} and ${key.per} ${isEdit ? 'update' : 'insert'} successfully.`);
  }, [destForm, parts]);

  /** [Delete] of a destination row (Operation_Desc Y349-Y361): back-date check, then the row with key PART_NO, PERIOD,
   * DEST_CODE, ORDER_TYPE is removed and the staging gets its EXPORT / GTOPAS DELETE (no confirmation in Display_Message). */
  const deleteDestRow = useCallback(
    (key: PartKey, destCode: string, orderType: string) => {
      if (key.per < CUR_PER) return fail(MSG.backDateDelete);
      const part = parts.find((p) => sameKey(p, key));
      if (!part) return;
      const dests = part.dests.filter((d) => !(d.destCode === destCode && d.orderType === orderType));
      if (dests.length === part.dests.length) return;
      const rows = exportRows(part, part.dests, dests, EDITOR, nowStamp());
      if (rows.length) setStg((s) => addRows(s, rows, CUR_PER));
      setParts((ps) => ps.map((p) => (sameKey(p, key) ? { ...p, dests } : p)));
      info(`${key.p}, ${destCode}, ${orderType} and ${key.per} delete successfully.`);
    },
    [parts],
  );

  /* ------------------------------------------------------------ Sync */

  // CDX_SYNC_PARENT (XD07 / XD06 Func_Flow): the run takes its rows (SYNC_STATUS 0 -> 1, SYNC_DT = ID of the run), XD07 (AP POLE)
  // runs first, XD06 (GTOPAS) only after XD07 SUCCESS and when the run has GTOPAS rows; all rows of the run end 2 or 3. Both
  // robots write Log Monitoring and TB_M_SYSTEM (App ID). The robots' answer is simulated (syncOutcome).
  const [syncOutcome, setSyncOutcome] = useState<SyncOutcome>('OK');
  const [lastRun, setLastRun] = useState<{ run: string; type: RunType; rows: number; ok: boolean } | null>(null);
  const startRun = useCallback((type: RunType) => {
    const now = new Date();
    const at = logStamp(now);
    const by = type === 'SCHEDULE' ? EOM_JOB_USER : EDITOR;
    // end-of-month job: GTOPAS of the Next period from the Current vs Next destinations, written just before the take
    const base = type === 'SCHEDULE' ? addRows(stg, gtopasRollover(parts, stg, CUR_PER, nextPeriod(CUR_PER), by, at), nextPeriod(CUR_PER)) : stg;
    const t = takeRun(base, type, CUR_PER, nextPeriod(CUR_PER), by, at);
    if (!t.sdt) {
      if (type === 'SCHEDULE') info(`No waiting row of period ${nextPeriod(CUR_PER)} (new part OPERATION_TYPE 4 or GTOPAS).`);
      return;
    }
    const sdt = t.sdt;
    const r = runRobots(t.stg, sdt, syncOutcome, at);
    setStg(r.stg);
    // TB_M_PART_CANDIDATE: the part follows the rows of the run (open point, the DR writes the staging only)
    const runRows = r.stg.filter((x) => x.sdt === sdt);
    const stOf = new Map<string, '2' | '3'>();
    for (const x of runRows) {
      const k = `${x.per}|${x.p}`;
      if (x.st === 3 || stOf.get(k) === '3') stOf.set(k, '3');
      else if (x.st === 2) stOf.set(k, '2');
    }
    setParts((ps) => ps.map((p) => {
      const st = stOf.get(`${p.per}|${p.p}`);
      return st ? { ...p, syncStatus: st, syncDt: sdt, syncMessage: st === '3' ? r.message : null } : p;
    }));
    const submit = runIdOf(now);
    for (const l of r.logs) {
      addLogRecord({
        submitId: `${l.functionId}-${submit}`, functionId: l.functionId, process: l.processId, status: l.ok ? 'Success' : 'Error',
        createdBy: by, startAt: at, endAt: at, messages: l.lines.map((x) => ({ time: at, type: x.type, msgId: x.no, text: x.text })),
      });
    }
    setLastRun({ run: sdt, type, rows: t.taken.length, ok: r.ok });
    const record: UploadRecord = { target: 'sync', batchId: Number(submit), fn: SYNC_TITLE, fileName: '', status: r.ok ? 'SUCCESS' : 'ERROR', startedAt: at, endedAt: at };
    const head = (l: (typeof r.logs)[number]): LogLine => ({ type: 'Info', no: '', text: `${l.functionId} ${l.processId} - RUN_TYPE ${type}, SYNC_DT ${sdt}` });
    setUpload({ record, lines: r.logs.flatMap((l) => [head(l), ...l.lines]) });
    setModal('upload');
  }, [stg, parts, syncOutcome]);
  /** [Sync]: RUN_TYPE SYNC. */
  const syncParts = useCallback(() => startRun('SYNC'), [startRun]);
  /** [Re-send last Sync]: RUN_TYPE RESEND on the rows with status 3 of the last run. */
  const resendLast = useCallback(() => startRun('RESEND'), [startRun]);
  /** End-of-month job (time TBD), simulated by a button: RUN_TYPE SCHEDULE on the Next-period rows: OPERATION_TYPE 4 not sent by [Sync] and GTOPAS. */
  const runEomJob = useCallback(() => startRun('SCHEDULE'), [startRun]);
  /** Rows the buttons would take: [Sync] (Current OP 1-5, Next OP 4, GTOPAS Current), [Re-send] (status 3), job (Next OP 4, GTOPAS Current then Next from gtopasRollover). */
  const syncCounts = useMemo(() => ({
    sync: takeRun(stg, 'SYNC', CUR_PER, nextPeriod(CUR_PER), '', '').taken.length,
    resend: takeRun(stg, 'RESEND', CUR_PER, nextPeriod(CUR_PER), '', '').taken.length,
    eom: takeRun(addRows(stg, gtopasRollover(parts, stg, CUR_PER, nextPeriod(CUR_PER), '', ''), nextPeriod(CUR_PER)), 'SCHEDULE', CUR_PER, nextPeriod(CUR_PER), '', '').taken.length,
  }), [stg, parts]);

  /* ------------------------------------------------------------ Upload (XD02 / XD03 in the browser) */

  /** [Upload] of a tab runs XD02 / XD03 on the file chosen with [Browse] (Operation_Desc Y203-Y206 / Y380-Y383); the
   * button is enabled in every mode, so a click without a file gives 'File is required'. The modal opens as the log
   * viewer and shows every line as the batch writes it; it cannot be closed while the batch runs. On success the
   * master, history and staging changes are applied and the search is refreshed; the run is also written to the Log
   * Monitoring store (TB_R_LOG_H / TB_R_LOG_D). */
  const uploadFile = useCallback(
    async (target: 'part' | 'mapping', file: File | null) => {
      if (!file) return fail('File is required');
      const now = new Date();
      const startedAt = logStamp(now);
      const record: UploadRecord = { target, batchId: Number(runIdOf(now)), fn: target === 'part' ? XD02_FN : XD03_FN, fileName: file.name, status: 'RUNNING', startedAt, endedAt: null };
      const times: string[] = [];
      setUpload({ record, lines: [] });
      setLastUpload(record);
      setModal('upload');
      const onLine = (line: LogLine) => {
        times.push(logStamp());
        setUpload((u) => (u ? { ...u, lines: [...u.lines, line] } : u));
      };
      const ctx = { parts, user: EDITOR, at: nowStamp(now), now, onLine };
      const run = target === 'part' ? await runPartUpload(file, ctx) : await runMappingUpload(file, ctx);
      // temp tables: delete the previous rows of the target, insert the rows of this run
      setTemp((t) => (target === 'part' ? { ...t, parts: run.tempParts } : { ...t, dests: run.tempDests }));
      if (run.ok) {
        setParts(run.parts);
        if (run.hist.length) setHist((h) => upsertHist(h, run.hist));
        if (run.stg.length) setStg((s) => addRows(s, run.stg, CUR_PER));
        // Screen Mode 3: the grid shows the records after the data changed (the Part List follows the uploaded PERIOD)
        if (target === 'part') {
          const nq = { ...q, per: run.period ?? q.per };
          setQ(nq);
          setAq(nq);
        } else {
          const nmq = { ...mq, per: CUR_PER };
          setMq(nmq);
          setAmq(nmq);
        }
      }
      const done: UploadRecord = { ...record, status: run.ok ? 'SUCCESS' : 'ERROR', endedAt: logStamp() };
      setUpload((u) => (u ? { ...u, record: done, lines: run.lines } : u));
      setLastUpload(done);
      addLogRecord({
        submitId: String(done.batchId), functionId: target === 'part' ? 'XD02' : 'XD03', process: done.fn, status: run.ok ? 'Success' : 'Error',
        createdBy: EDITOR, startAt: done.startedAt, endAt: done.endedAt,
        messages: run.lines.map((l, i) => ({ time: times[i] ?? done.endedAt ?? '', type: l.type, msgId: l.no, text: l.text })),
      });
    },
    [parts, q, mq],
  );

  return {
    parts,
    partRows,
    mappingRows,
    lastCalc,
    lastSync,
    stg,
    hist,
    histOf,
    view,
    setView,
    modal,
    form,
    editKey,
    expand,
    destForm,
    q,
    setQ,
    aq,
    runSearch,
    clearQ,
    mq,
    setMq,
    amq,
    runMappingSearch,
    clearMq,
    notice,
    dismissNotice,
    confirmYes,
    runCalc,
    calcResults,
    openFor,
    patch,
    selectMasterPart,
    toggleExpand,
    openDest,
    selectDestPart,
    patchDest,
    saveDestRow,
    deleteDestRow,
    syncParts,
    syncOutcome,
    setSyncOutcome,
    syncCounts,
    lastRun,
    resendLast,
    runEomJob,
    closeModal,
    confirmLeave,
    commit,
    addPart,
    upload,
    lastUpload,
    temp,
    uploadFile,
    downloadParts,
    downloadMapping,
    downloadTemplate,
  };
}

export type CrossdockState = ReturnType<typeof useCrossdockState>;
