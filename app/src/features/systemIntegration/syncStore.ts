import { useSyncExternalStore } from 'react';
import { DESTINATION_MASTER, seedActualDemand, seedNspDestinations, seedOrderControl, seedSurrDestinations, SURR_SYSTEM, surrValue, SYSTEM } from '../../data/seed';
import type { ActualDemandRow, DestinationRow, OrderControlRow, PartMadResultRow } from '../../types';
import { addLogRecord } from '../asnCrossdock/asnStore';
import { adsKey, BATCH_FN, ocKey, runXd04, runXd08, runXd13, type BatchRun, type SyncBatchId } from './syncBatches';

/** Browser copy of the GTOPAS Surrounding DB and of the NSP tables the sync batches write (module store, survives
 * page changes; reload = seed). The watermarks live in SURR.TB_M_SYSTEM (SURR_SYSTEM of seed.ts, written in place). */
export interface SyncTables {
  surrDest: DestinationRow[];
  nspDest: DestinationRow[];
  surrAds: ActualDemandRow[];
  nspAds: ActualDemandRow[];
  surrOc: OrderControlRow[];
  nspOc: OrderControlRow[];
  /** TB_R_PART_MAD_RESULT (written by XD05). */
  madResult: PartMadResultRow[];
  lastRun: Partial<Record<SyncBatchId, BatchRun>>;
}

/** Watermark row of SURR.TB_M_SYSTEM per batch: CATEGORY RUNNING_DT + SUB_CATEGORY + CD (Func_Flow XD04 BT27-BT30,
 * XD08 BT23-BT26). XD13 has none: it reads the whole table every run. */
export const WATERMARK_OF: Record<'XD04' | 'XD08', { sub: string; cd: string }> = {
  XD04: { sub: 'ACTUAL_DEMAND_RUNNING_DT', cd: 'XD04' },
  XD08: { sub: 'ORD_CTRL_RUNNING_DT', cd: 'XD08' },
};
export const watermarkOf = (id: 'XD04' | 'XD08') => surrValue('RUNNING_DT', WATERMARK_OF[id].sub, WATERMARK_OF[id].cd);
/** XD08 status list: SURR.TB_M_SYSTEM ORDER_STS / ORDER_STS / XD08. */
export const orderStsList = () => surrValue('ORDER_STS', 'ORDER_STS', 'XD08');

const SEED_SYS = SYSTEM.map((r) => ({ ...r }));
const SEED_SURR_SYS = SURR_SYSTEM.map((r) => ({ ...r }));
const SEED_DEST = DESTINATION_MASTER.map((d) => ({ ...d }));

function fresh(): SyncTables {
  const ads = seedActualDemand();
  const oc = seedOrderControl();
  return { surrDest: seedSurrDestinations(), nspDest: seedNspDestinations(), surrAds: ads.surr, nspAds: ads.nsp, surrOc: oc.surr, nspOc: oc.nsp, madResult: [], lastRun: {} };
}

let state: SyncTables = fresh();
const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());

function set(patch: Partial<SyncTables>): void {
  state = { ...state, ...patch };
  emit();
}

export const getSyncTables = (): SyncTables => state;

export function useSyncTables(): SyncTables {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => state,
  );
}

const p2 = (n: number) => String(n).padStart(2, '0');
/** 'YYYY-MM-DD HH:mm:ss' of the log and audit columns. */
export const secStamp = (d: Date = new Date()) =>
  `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())}:${p2(d.getSeconds())}`;

let seq = 0;
/** Batch ID of a run: function + yyyymmddhhmmss + counter (unique key of the Log Monitoring record). */
export function newBatchId(functionId: string, d: Date = new Date()): string {
  seq += 1;
  return `${functionId}-${secStamp(d).replace(/\D/g, '')}-${p2(seq)}`;
}

function setWatermark(id: 'XD04' | 'XD08', value: string): void {
  const row = SURR_SYSTEM.find((r) => r.CATEGORY === 'RUNNING_DT' && r.SUB_CATEGORY === WATERMARK_OF[id].sub && r.CD === WATERMARK_OF[id].cd);
  if (row) row.VALUE = value;
}

/** Writes the run to Log Monitoring (TB_R_LOG_H / TB_R_LOG_D). */
export function logRun(run: BatchRun, user: string): void {
  addLogRecord({
    submitId: run.batchId, functionId: run.functionId, process: BATCH_FN[run.functionId], status: run.ok ? 'Success' : 'Error',
    createdBy: user, startAt: run.startAt, endAt: run.endAt,
    messages: run.lines.map((l) => ({ time: run.endAt, type: l.type, msgId: l.no, text: l.text })),
  });
}

/** XD13 also feeds the XD01 destination dropdown / validation (DESTINATION_MASTER of seed.ts). */
function refreshDestinationMaster(rows: DestinationRow[]): void {
  for (const r of rows) {
    const cur = DESTINATION_MASTER.find((d) => d.DESTINATION_CD === r.DESTINATION_CD);
    if (cur) cur.DESTINATION_NAME_ENG = r.DESTINATION_NAME_ENG;
    else DESTINATION_MASTER.push({ DESTINATION_CD: r.DESTINATION_CD, DESTINATION_NAME_ENG: r.DESTINATION_NAME_ENG });
  }
}

/** Runs one sync batch on the store: NSP table, watermark (on success), Log Monitoring record. */
export function runSyncBatch(id: SyncBatchId, user = 'Scheduler', now: Date = new Date()): BatchRun {
  const at = secStamp(now);
  const batchId = newBatchId(id, now);
  const s = state;
  let run: BatchRun;
  if (id === 'XD13') {
    const r = runXd13(s.surrDest, s.nspDest, batchId, at);
    run = r.run;
    if (run.ok) {
      refreshDestinationMaster(r.nsp);
      set({ nspDest: r.nsp });
    }
  } else if (id === 'XD04') {
    const r = runXd04(s.surrAds, s.nspAds, watermarkOf('XD04'), batchId, at);
    run = r.run;
    if (r.watermark) setWatermark('XD04', r.watermark);
    if (run.ok) set({ nspAds: r.nsp });
  } else {
    const r = runXd08(s.surrOc, s.nspOc, watermarkOf('XD08'), orderStsList(), batchId, at);
    run = r.run;
    if (r.watermark) setWatermark('XD08', r.watermark);
    if (run.ok) set({ nspOc: r.nsp });
  }
  set({ lastRun: { ...state.lastRun, [id]: run } });
  logRun(run, user);
  return run;
}

/** Source helpers of the page: GTOPAS writes a row now (a row with the same key is replaced). */
export function addSurrDestination(row: DestinationRow): void {
  set({ surrDest: [...state.surrDest.filter((r) => r.DESTINATION_CD !== row.DESTINATION_CD), row] });
}
export function addSurrDemand(row: ActualDemandRow): void {
  set({ surrAds: [...state.surrAds.filter((r) => adsKey(r) !== adsKey(row)), row] });
}
export function addSurrOrder(row: OrderControlRow): void {
  set({ surrOc: [...state.surrOc.filter((r) => ocKey(r) !== ocKey(row)), row] });
}

/** TB_R_PART_MAD_RESULT insert (XD05 Func_Flow BX63); a row with the same PK PERIOD + PART_NO (re-run in the same
 * month) is replaced, as two rows with one key cannot exist. */
export function writeMadResult(rows: PartMadResultRow[]): void {
  const keys = new Set(rows.map((r) => `${r.PERIOD}|${r.PART_NO}`));
  set({ madResult: [...state.madResult.filter((r) => !keys.has(`${r.PERIOD}|${r.PART_NO}`)), ...rows] });
}

/** Back to the seed: tables, watermarks and the destination master. */
export function resetSyncTables(): void {
  SEED_SYS.forEach((r, i) => Object.assign(SYSTEM[i], r));
  SYSTEM.length = SEED_SYS.length;
  SEED_SURR_SYS.forEach((r, i) => Object.assign(SURR_SYSTEM[i], r));
  DESTINATION_MASTER.length = 0;
  SEED_DEST.forEach((d) => DESTINATION_MASTER.push({ ...d }));
  state = fresh();
  emit();
}
