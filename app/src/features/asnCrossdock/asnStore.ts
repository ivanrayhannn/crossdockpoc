import { useSyncExternalStore } from 'react';
import { addDays, caseNoOf, hKey, seedBase, TODAY, type Db } from './data';
import { runXd09, XD09_FN, type Xd09Result } from './xd09';
import { asnRowsOf, holdPart, submitAsn } from './xd10';

/* ---- Tables of the ASN Cross Dock chain (XD09 / XD10 / XD11, ASN Inquiry), kept in the browser ---- */

/** Start state: the base tables, a nightly XD09 run, one ASN submitted four days ago whose order S1036011 was cancelled
 * in GTOPAS afterwards (XD08 UPD_STATUS '2'), the replacement candidates received (UPD_STATUS '6') and held by TMMIN,
 * and one label of the pool taken by another ASN (shows [Generate Case Label]). */
function initialDb(): { db: Db; run: Xd09Result } {
  const run = runXd09(seedBase(), 'XD09.Batch', atTime(addDays(TODAY, -4), '02:00:00'));
  let db = run.db;
  const unit = db.instrH.find((h) => h.ORDER_DT === addDays(TODAY, -5) && h.SHIPPING_PART_NO === '52119BZV60');
  if (unit) {
    const cases = [...new Set(db.instrD.filter((d) => hKey(d) === hKey(unit) && d.CASE_NO).map((d) => d.CASE_NO!))];
    if (asnRowsOf(db, cases).length) db = submitAsn(db, { caseNos: cases, deliveryDate: unit.DELIVERY_DATE, route: unit.SUB_ROUTE_CD, rit: unit.SUB_ROUTE_SEQ, user: 'Supplier 5238' }, atTime(addDays(TODAY, -4), '09:12:40')).db;
  }
  const xd08 = `${addDays(TODAY, -1)} 03:30:00`;
  db = {
    ...db,
    h0253: db.h0253.map((a) =>
      a.CUSTOMER_ORDER_NO === 'S1036011' ? { ...a, UPD_STATUS: '2', CHANGED_BY: 'OrderCtrl.Sync', CHANGED_DT: xd08 }
      : ['S1036097', 'S1036098', 'S1036026'].includes(a.CUSTOMER_ORDER_NO) ? { ...a, UPD_STATUS: '6', CHANGED_BY: 'OrderCtrl.Sync', CHANGED_DT: xd08 } : a),
  };
  const held = db.instrH.filter((h) => h.ORDER_DT === addDays(TODAY, -2) && h.SHIPPING_PART_NO === '52119BZV60');
  db = holdPart(db, held, 'Ali R');
  // a label of 90915YZZD4 was used meanwhile by another ASN of supplier 5011-1
  const d = db.instrD.find((x) => x.SHIPPING_PART_NO === '90915YZZD4' && x.CASE_NO);
  if (d) db = { ...db, labels: db.labels.map((l) => (caseNoOf(l) === d.CASE_NO ? { ...l, USED_FLAG: '1', ASN_LAST_SEQ: `50111${addDays(TODAY, -1).slice(8, 10)}C26001` } : l)) };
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

const init = initialDb();
db = init.db;
logXd09(init.run, 'XD09.Batch');
