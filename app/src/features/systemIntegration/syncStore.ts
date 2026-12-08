import { useSyncExternalStore } from 'react';
import { DESTINATION_MASTER, seedActualDemand, seedNspDestinations, seedOrderControl, seedSurrDestinations, SYSTEM, sysValue } from '../../data/seed';
import type { ActualDemandRow, DestinationRow, OrderControlRow, PartMadResultRow } from '../../types';
import { addLogRecord } from '../asnCrossdock/asnStore';
import { adsKey, BATCH_FN, ocKey, runXd04, runXd08, runXd13, type BatchRun, type SyncBatchId } from './syncBatches';

/** Browser copy of the GTOPAS Surrounding DB and of the NSP tables the sync batches write (module store, survives
 * page changes; reload = seed). TB_M_SYSTEM is the SYSTEM array of seed.ts, written in place. */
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

/** Watermark row (RUNNING_DT) of each batch. */
export const WATERMARK_CD: Record<SyncBatchId, string> = { XD13: 'DESTINATION_RUNNING_DT', XD04: 'ACTUAL_DEMAND_RUNNING_DT', XD08: 'ORDER_CONTROL_RUNNING_DT' };

const SEED_SYS = SYSTEM.map((r) => ({ ...r }));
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

function setWatermark(cd: string, value: string): void {
  const row = SYSTEM.find((r) => r.SYSTEM_TYPE === 'RUNNING_DT' && r.SYSTEM_CD === cd);
  if (row) row.SYSTEM_VALUE = value;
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
      setWatermark(WATERMARK_CD.XD13, at);
      refreshDestinationMaster(r.nsp);
      set({ nspDest: r.nsp });
    }
  } else if (id === 'XD04') {
    const r = runXd04(s.surrAds, s.nspAds, sysValue('RUNNING_DT', WATERMARK_CD.XD04), batchId, at);
    run = r.run;
    if (r.watermark) setWatermark(WATERMARK_CD.XD04, r.watermark);
    if (run.ok) set({ nspAds: r.nsp });
  } else {
    const r = runXd08(s.surrOc, s.nspOc, sysValue('RUNNING_DT', WATERMARK_CD.XD08), sysValue('ORDER_CONTROL', 'ORDER_STS'), batchId, at);
    run = r.run;
    if (r.watermark) setWatermark(WATERMARK_CD.XD08, r.watermark);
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

/** TB_R_PART_MAD_RESULT upsert by PERIOD + PART_NO (XD05). */
export function writeMadResult(rows: PartMadResultRow[]): void {
  const keys = new Set(rows.map((r) => `${r.PERIOD}|${r.PART_NO}`));
  set({ madResult: [...state.madResult.filter((r) => !keys.has(`${r.PERIOD}|${r.PART_NO}`)), ...rows] });
}

/** Back to the seed: tables, watermarks and the destination master. */
export function resetSyncTables(): void {
  SEED_SYS.forEach((r, i) => Object.assign(SYSTEM[i], r));
  SYSTEM.length = SEED_SYS.length;
  DESTINATION_MASTER.length = 0;
  SEED_DEST.forEach((d) => DESTINATION_MASTER.push({ ...d }));
  state = fresh();
  emit();
}
