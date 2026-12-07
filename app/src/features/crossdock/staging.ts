import { num, parseDt } from '../../lib/format';
import type { DestAllocation, Part } from '../../types';

/**
 * Staging tables of the final ERD (2-Dec-2026), written in the same save as the master and read by the RPA:
 * - TB_H_STG_APPOLE_KANBAN  PK PART_NO, PERIOD, ACTION
 * - TB_H_STG_APPOLE_EXPORT  PK PERIOD, PART_NO, DEST_CODE, BUYER_PD, ORDER_TYPE, ACTION
 * - TB_H_STG_GTOPAS         PK PERIOD, P_NO, DESTINATION_CODE, ACTION
 * One row per PK (no STG_ID): a new change of a key writes the row of its PK again, also a sent row (SYNC_STATUS back to 0);
 * an unsent row of the key with another ACTION is replaced, so a key has one unsent row. SYNC_STATUS 0 = to send, 1 = sent;
 * SYNC_DT = time of the [Sync] click.
 */
export type StgTable = 'KANBAN' | 'EXPORT' | 'GTOPAS';
export interface StgRow {
  tbl: StgTable;
  /** PART_NO (Kanban, Export) / P_NO (GTOPAS). */
  p: string;
  per: string;
  act: 'ADD' | 'EDIT' | 'DELETE' | 'KEEP';
  /** PART_STATUS (Kanban). */
  ps?: 'Active' | 'Inactive';
  /** SHIPPING_BOX_QTY, MAX_SHIPPING_BOX_QTY, OPERATION_TYPE 1-5 (Kanban). */
  pcs?: number;
  max?: number;
  op?: 1 | 2 | 3 | 4 | 5;
  /** DEST_CODE / DESTINATION_CODE (Export, GTOPAS), ORDER_TYPE and MAX_SHIPPING_BOX_PCS (Export). */
  dest?: string;
  ot?: string;
  cd?: number;
  src: 'SCREEN' | 'UPLOAD' | 'BATCH';
  /** SYNC_STATUS 0 / 1 and SYNC_DT. */
  st: 0 | 1;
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
  ps?: 'Active' | 'Inactive';
  pcs?: number;
  max?: number;
  dest?: string;
  ot?: string;
  cd?: number;
  src: StgRow['src'];
  by: string;
  dt: string;
}

const destKey = (d: DestAllocation) => `${d.cd || d.d}|${d.ot || '**'}`;
const keyOf = (r: { tbl: StgTable; p: string; per: string; dest?: string; ot?: string }) =>
  r.tbl === 'KANBAN' ? `K|${r.per}|${r.p}` : r.tbl === 'EXPORT' ? `E|${r.per}|${r.p}|${r.dest}|${r.ot}` : `G|${r.per}|${r.p}|${r.dest}`;

/** Kanban save: Candidate -> Active = KANBAN ADD; Pcs/Case or Max Case/Day changed = KANBAN EDIT;
 * Active -> Inactive = EXPORT DELETE (0) per destination and GTOPAS DELETE. */
export function kanbanRows(prev: Part | undefined, next: Part, by: string, dt: string, src: NewRow['src'] = 'SCREEN'): NewRow[] {
  const base = { p: next.p, per: next.per, src, by, dt };
  if (!prev || next.st === 'Candidate') return [];
  if (prev.st === 'Active' && next.st === 'Inactive') {
    return prev.dests.filter((d) => num(d.al) > 0).flatMap((d) => [
      { ...base, tbl: 'EXPORT' as const, act: 'DELETE' as const, dest: d.cd || d.d, ot: d.ot || '**', cd: 0 },
      { ...base, tbl: 'GTOPAS' as const, act: 'DELETE' as const, dest: d.cd || d.d },
    ]);
  }
  if (next.st !== 'Active') return [];
  const kan = { ...base, tbl: 'KANBAN' as const, ps: 'Active' as const, pcs: num(next.pc), max: num(next.mc) };
  if (prev.st === 'Candidate') return [{ ...kan, act: 'ADD' }];
  return num(prev.pc) !== num(next.pc) || num(prev.mc) !== num(next.mc) ? [{ ...kan, act: 'EDIT' }] : [];
}

/** Export save: one EXPORT row per added / changed / removed destination; GTOPAS ADD / DELETE when a destination appears / goes. */
export function exportRows(part: Part, prev: DestAllocation[], next: DestAllocation[], by: string, dt: string, src: NewRow['src'] = 'SCREEN'): NewRow[] {
  const base = { p: part.p, per: part.per, src, by, dt };
  const a = new Map(prev.map((d) => [destKey(d), num(d.al)]));
  const b = new Map(next.map((d) => [destKey(d), num(d.al)]));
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
 * destinations of a part changed. */
export function addRows(stg: StgRow[], rows: NewRow[]): StgRow[] {
  const next = stg.map((r) => ({ ...r }));
  const write = (r: Omit<StgRow, 'st' | 'sdt'>) => {
    const k = keyOf(r);
    const pend = next.find((x) => keyOf(x) === k && x.st === 0);
    const row = next.find((x) => keyOf(x) === k && x.act === r.act);
    if (pend && pend !== row) next.splice(next.indexOf(pend), 1);
    if (row) Object.assign(row, { ...r, by: row.by, dt: row.dt, st: 0, sdt: null, chb: r.by, chd: r.dt });
    else next.push({ ...r, st: 0, sdt: null });
  };
  for (const r of rows) {
    if (r.tbl === 'KANBAN') {
      const k = keyOf(r);
      const sent = next.some((x) => keyOf(x) === k && x.st === 1);
      const act = sent ? 'EDIT' : r.act;
      const before = next.find((x) => keyOf(x) === k && x.act === act) ?? next.find((x) => keyOf(x) === k && x.st === 0 && x.op !== 5)
        ?? next.filter((x) => keyOf(x) === k && x.st === 1).pop();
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
        write({ tbl: 'KANBAN', p: r.p, per: r.per, act: 'KEEP', ps: 'Active', pcs: last?.pcs, max: last?.max, op: 5, src: r.src, by: r.by, dt: r.dt });
      }
    }
  }
  return next;
}

export const runIdOf = (d: Date) => {
  const p = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
};

/** [Sync] (SP_STG_SYNC): AP POLE rows (Kanban, Export) of the given periods and GTOPAS rows of the Current period go from
 * SYNC_STATUS 0 to 1 with SYNC_DT = time of the click. Returns the new staging and the number of parts sent. */
export function runSync(stg: StgRow[], apPeriods: string[], curPer: string, _run: string, at: string): { stg: StgRow[]; parts: number } {
  const next = stg.map((r) => ({ ...r }));
  const take = next.filter((r) => r.st === 0 && (r.tbl === 'GTOPAS' ? r.per === curPer : apPeriods.includes(r.per)));
  for (const r of take) Object.assign(r, { st: 1, sdt: at });
  return { stg: next, parts: new Set(take.map((r) => `${r.per}|${r.p}`)).size };
}

/** [Re-send last Sync]: the robots read the rows of the last SYNC_DT again; nothing changes in the staging. */
export function resendRun(stg: StgRow[], _run: string, _at: string): StgRow[] {
  return stg;
}

/** Sync Status of a part + period, worked out from the staging (AP POLE = Kanban + Export rows, GTOPAS rows). */
export function syncOfPart(stg: StgRow[], p: string, per: string) {
  const rows = stg.filter((r) => r.p === p && r.per === per);
  const ap = rows.filter((r) => r.tbl !== 'GTOPAS'), gt = rows.filter((r) => r.tbl === 'GTOPAS');
  const latest = (xs: StgRow[]) => (xs.map((r) => r.sdt).filter(Boolean) as string[]).sort((a, b) => parseDt(a) - parseDt(b)).pop() ?? null;
  return {
    ap: ap.some((r) => r.st === 0) ? 0 : ap.length ? 1 : null,
    gt: gt.some((r) => r.st === 0) ? 0 : gt.length ? 1 : null,
    apDt: latest(ap),
    gtDt: latest(gt),
  } as { ap: 0 | 1 | null; gt: 0 | 1 | null; apDt: string | null; gtDt: string | null };
}

/** Seed: the rows of an earlier send for every part that was sent before, plus the waiting rows of the parts shown Non Sync.
 * Past-period rows are all sent (a past period is never taken again). */
export function seedStaging(parts: Part[], curPer: string): StgRow[] {
  const rows: StgRow[] = [];
  for (const p of parts) {
    if (p.st === 'Candidate') continue;
    const past = p.per !== curPer;
    const sent = p.apSyncDt || p.lastSyncDt || (past ? '28-Aug-2026 10:05' : null);
    const pending = !past && p.syncStatus === 0;
    const ps = p.st === 'Inactive' ? 'Inactive' : 'Active';
    const base = { p: p.p, per: p.per, src: 'BATCH', by: 'XD05BATCH', dt: '27-Aug-2026 02:00' } as const;
    const sync = (at: string | null) => (at ? { st: 1 as const, sdt: at } : { st: 0 as const, sdt: null });
    rows.push({ ...base, tbl: 'KANBAN', act: 'ADD', ps, pcs: num(p.pc), max: num(p.mc), op: 4, ...sync(sent) });
    if (p.st === 'Inactive') {
      // an Inactive part that was sent and is Non Sync now waits for the EXPORT DELETE (0) and GTOPAS DELETE of its destinations
      if (sent && pending) {
        const w = { ...base, src: 'SCREEN', by: 'D. Anggraini', dt: '03-Sep-2026 08:30' } as const;
        for (const d of p.dests.filter((x) => num(x.al) > 0)) {
          rows.push({ ...w, tbl: 'EXPORT', act: 'DELETE', dest: d.cd || d.d, ot: d.ot || '**', cd: 0, st: 0, sdt: null });
          rows.push({ ...w, tbl: 'GTOPAS', act: 'DELETE', dest: d.cd || d.d, st: 0, sdt: null });
        }
        rows.push({ ...w, tbl: 'KANBAN', act: 'KEEP', ps, pcs: num(p.pc), max: num(p.mc), op: 5, st: 0, sdt: null });
      }
      continue;
    }
    for (const d of p.dests) {
      rows.push({ ...base, tbl: 'EXPORT', act: 'ADD', dest: d.cd || d.d, ot: d.ot || '**', cd: num(d.al), ...sync(sent) });
    }
    for (const code of new Set(p.dests.map((d) => d.cd || d.d))) {
      rows.push({ ...base, tbl: 'GTOPAS', act: 'ADD', dest: code, ...sync(sent ? (p.lastSyncDt ?? sent) : null) });
    }
    // a sent part shown Non Sync: one change after the last send (Max Case/Day lowered by 1 on the screen), Kanban EDIT
    if (sent && pending) {
      rows.push({ ...base, src: 'SCREEN', by: 'D. Anggraini', dt: '02-Sep-2026 09:00', tbl: 'KANBAN', act: 'EDIT', ps, pcs: num(p.pc), max: num(p.mc), op: 1, st: 0, sdt: null });
    }
  }
  return rows;
}
