import { useSyncExternalStore } from 'react';
import { addDays, caseNoOf, convertMonth, hKey, LOGINS, pra, seedBase, TODAY, type Db } from './data';
import { runXd09, XD09_FN, type Xd09Result } from './xd09';
import { asnRowsOf, holdCase, holdOf, holdPart, poHoldOf, submitAsn, XD10_MSG, type SubmitInput } from './xd10';

/* ---- Tables of the ASN Cross Dock chain (XD09 / XD10 / XD11, ASN Inquiry), kept in the browser ---- */

/** Start state: the base tables and a [Generate Draft] (XD09) four days ago; the unit of D-5 of part 52119BZV60 submitted
 * as an ASN; then XD08 brought order S1036011 of that ASN as cancelled (UPD_STATUS '2') and the orders S1036097 / S1036098
 * / S1036026 as received (UPD_STATUS '6'); TMMIN held their cases ([Hold Case], HOLD_STS '1': the XD11 candidates) and
 * the part of that day ([Hold Part]); one label of the pool was taken by another ASN (shows [Generate Case Label]); a new
 * cross-dock PO of 312500K205 arrived after the draft (the next [Generate Draft] maps order OS633334 to it). */
function initialDb(): { db: Db; run: Xd09Result } {
  const run = runXd09(seedBase(), 'Ali R', atTime(addDays(TODAY, -4), '08:02:00'));
  let db = run.db;
  const unit = db.instrH.find((h) => h.ORDER_DT === addDays(TODAY, -5) && h.SHIPPING_PART_NO === '52119BZV60');
  if (unit) {
    const cases = [...new Set(db.instrD.filter((d) => hKey(d) === hKey(unit) && d.CASE_NO).map((d) => d.CASE_NO!))];
    if (asnRowsOf(db, cases).length) db = submitAsn(db, { caseNos: cases, deliveryDate: unit.DELIVERY_DATE, route: unit.SUB_ROUTE_CD, rit: unit.SUB_ROUTE_SEQ, user: 'Supplier 5238' }, atTime(addDays(TODAY, -4), '09:12:40')).db;
  }
  const xd08 = `${addDays(TODAY, -1)} 03:30:00`;
  const received = ['S1036097', 'S1036098', 'S1036026'];
  db = {
    ...db,
    h0253: db.h0253.map((a) =>
      a.CUSTOMER_ORDER_NO === 'S1036011' ? { ...a, UPD_STATUS: '2', CHANGED_BY: 'OrderCtrl.Sync', CHANGED_DT: xd08 }
      : received.includes(a.CUSTOMER_ORDER_NO) ? { ...a, UPD_STATUS: '6', CHANGED_BY: 'OrderCtrl.Sync', CHANGED_DT: xd08 } : a),
  };
  const tmmin = LOGINS.find((l) => l.company === '1000')!;
  const heldCases = db.instrD.filter((d) => received.includes(d.CUSTOMER_ORDER_NO) && d.CASE_NO).map((d) => ({ caseNo: d.CASE_NO!, custOrderNo: d.CUSTOMER_ORDER_NO }));
  db = holdCase(db, heldCases, tmmin);
  db = holdPart(db, db.instrH.filter((h) => h.ORDER_DT === addDays(TODAY, -2) && h.SHIPPING_PART_NO === '52119BZV60'), tmmin);
  const po = pra([['3X26WB20', 'A7501310', addDays(TODAY, -1), '5011-1', null, '312500K205', 6, TODAY, 'X', 'SD01', '2']]);
  db = { ...db, praManifest: [...db.praManifest, ...po.m], praPart: [...db.praPart, ...po.p] };
  // a label of 90915YZZD4 was used meanwhile by another ASN of supplier 5011-1
  const d = db.instrD.find((x) => x.SHIPPING_PART_NO === '90915YZZD4' && x.CASE_NO);
  if (d) db = { ...db, labels: db.labels.map((l) => (caseNoOf(l) === d.CASE_NO ? { ...l, USED_FLAG: '1', ASN_LAST_SEQ: `50111${addDays(TODAY, -1).slice(8, 10)}${convertMonth(addDays(TODAY, -1))}${addDays(TODAY, -1).slice(2, 4)}001` } : l)) };
  return { db, run };
}

function atTime(iso: string, hms: string): Date {
  const [y, m, d] = iso.split('-').map(Number);
  const [hh, mm, ss] = hms.split(':').map(Number);
  return new Date(y, m - 1, d, hh, mm, ss);
}

let db: Db;
const dbListeners = new Set<() => void>();

export function getDb(): Db {
  return db;
}
export function setDb(next: Db): void {
  db = next;
  dbListeners.forEach((l) => l());
}
export function useDb(): Db {
  return useSyncExternalStore(
    (l) => {
      dbListeners.add(l);
      return () => dbListeners.delete(l);
    },
    () => db,
  );
}
/** [Submit ASN] Yes (XD10 2.4.7 step 3): the A14 recheck on the current tables, then the save. A case of the screen
 * that is now held (part or case, holdOf) or has no piece left to deliver gives M14, a held row in a PO of the
 * selection gives poOnHold (Re-Map not run, poHoldOf); nothing is saved then. */
export function submitAsnNow(inp: SubmitInput, now = new Date()): { ok: true; asnNo: string } | { ok: false; message: string } {
  const cur = getDb();
  const rows = asnRowsOf(cur, inp.caseNos);
  if (holdOf(cur, [], inp.caseNos) || inp.caseNos.some((c) => !rows.some((d) => d.CASE_NO === c))) return { ok: false, message: XD10_MSG.changed };
  const poHeld = poHoldOf(cur, inp.caseNos);
  if (poHeld.length) return { ok: false, message: XD10_MSG.poOnHold(poHeld.join(', ')) };
  const r = submitAsn(cur, inp, now);
  setDb(r.db);
  return { ok: true, asnNo: r.asnNo };
}
/** Back to the start state of the prototype (the log is kept). */
export function resetDb(): void {
  setDb(initialDb().db);
}

/* ---- Batch log (TB_R_LOG_H / TB_R_LOG_D of the prototype), shown on Log Monitoring ---- */

export interface LogMessage {
  time: string;
  type: 'Info' | 'Error';
  msgId: string;
  text: string;
}

export interface LogRecord {
  submitId: string;
  functionId: string;
  process: string;
  status: 'Processing' | 'Success' | 'Error';
  createdBy: string;
  startAt: string;
  endAt: string | null;
  messages: LogMessage[];
}

let logs: LogRecord[] = [];
const logListeners = new Set<() => void>();

function emitLogs(): void {
  logs = [...logs];
  logListeners.forEach((l) => l());
}

/** A finished batch run started from a screen (e.g. the XD02 / XD03 upload, XD09 [Generate Draft]) with its messages. */
export function addLogRecord(rec: LogRecord): void {
  logs = [rec, ...logs];
  emitLogs();
}

function subscribeLogs(l: () => void): () => void {
  logListeners.add(l);
  return () => logListeners.delete(l);
}

export function useLogs(): LogRecord[] {
  return useSyncExternalStore(subscribeLogs, () => logs);
}

/** Writes an XD09 run to the log (Batch ID made unique when two runs share the same second). */
export function logXd09(r: Xd09Result, user: string): string {
  let id = r.batchId;
  for (let i = 2; logs.some((l) => l.submitId === id); i += 1) id = `${r.batchId}-${i}`;
  addLogRecord({
    submitId: id, functionId: 'XD09', process: XD09_FN, status: r.ok ? 'Success' : 'Error', createdBy: user, startAt: r.startAt, endAt: r.endAt,
    messages: r.lines.map((l) => ({ time: r.endAt, type: l.type, msgId: l.no, text: l.text.replace(r.batchId, id) })),
  });
  return id;
}

/* ---- [Re-Map] (XD10 2.4.5, A1): XD09 on the current tables, one run at a time ---- */

let remapRunning = false;

/** Runs XD09 for [Re-Map] and writes it to the log; 'locked' when a Re-Map is still running. */
export function runRemap(user: string, now = new Date()): { locked: true } | { locked: false; result: Xd09Result; batchId: string } {
  if (remapRunning) return { locked: true };
  remapRunning = true;
  try {
    const result = runXd09(getDb(), user, now);
    if (result.ok) setDb(result.db);
    return { locked: false, result, batchId: logXd09(result, user) };
  } finally {
    remapRunning = false;
  }
}
/** Test hook: hold the Re-Map lock (a run in progress). */
export function setRemapLock(on: boolean): void {
  remapRunning = on;
}

const init = initialDb();
db = init.db;
logXd09(init.run, 'Ali R');
