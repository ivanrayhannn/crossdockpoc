import { dec, fmtDateOnly, num, partStatusLabel } from '../../lib/format';
import type { HistRow, Part } from '../../types';

/** Fields of the Part Add / Edit form in screen order: FIELD_NAME of TB_H_PART_CANDIDATE is the screen label
 * (Validation_PL C39 Param.LabelField) and the value is written as text. */
export const PART_FIELDS: { label: string; value: (p: Part) => string }[] = [
  { label: 'Part Status', value: (p) => partStatusLabel(p.st) },
  { label: 'Part No', value: (p) => p.p },
  { label: 'Part Name', value: (p) => p.n },
  { label: 'Period', value: (p) => p.per },
  { label: 'Min MAD', value: (p) => String(dec(p.minMad)) },
  { label: 'PCS/Case', value: (p) => String(num(p.pc)) },
  { label: 'Max Case/Day', value: (p) => String(num(p.mc)) },
  { label: 'Total PCS/Day', value: (p) => String(num(p.pc) * num(p.mc)) },
];

/** Fields written to TB_H_PART_CANDIDATE. Part No and Part Name are the part's identity, not a setting, so they get no history row. */
const HIST_FIELDS = PART_FIELDS.filter((f) => f.label !== 'Part No' && f.label !== 'Part Name');

interface HistMeta {
  source: HistRow['source'];
  uploadId: number | null;
  by: string;
  at: string;
}

/** Add: one history row per field with OLD_VALUE null (Validation_PL B32-B44). */
export function addHistRows(p: Part, m: HistMeta): HistRow[] {
  return HIST_FIELDS.map((f) => ({
    p: p.p, per: p.per, eventType: 'Add', source: m.source, uploadId: m.uploadId, destCode: null,
    fieldName: f.label, oldValue: null, newValue: f.value(p), remark: null, createdBy: m.by, createdDt: m.at, changedBy: null, changedDt: null,
  }));
}

/** Edit: one history row per field whose value changed (Operation_Desc Z140 "If Value Before <> Param.Value"). */
export function editHistRows(prev: Part, next: Part, m: HistMeta): HistRow[] {
  return HIST_FIELDS.flatMap((f) => {
    const o = f.value(prev), n = f.value(next);
    if (o === n) return [];
    return [{
      p: next.p, per: next.per, eventType: 'Edit' as const, source: m.source, uploadId: m.uploadId, destCode: null,
      fieldName: f.label, oldValue: o, newValue: n, remark: null, createdBy: m.by, createdDt: m.at, changedBy: null, changedDt: null,
    }];
  });
}

/** Write history rows into TB_H_PART_CANDIDATE: one row per part and field. A newer row of a field replaces the
 * part's earlier row of that field (any period), so Add and Edit of the same field never sit side by side. */
export function upsertHist(hist: HistRow[], rows: HistRow[]): HistRow[] {
  if (!rows.length) return hist;
  const key = (h: HistRow) => `${h.p}\u0000${h.fieldName}`;
  const byKey = new Map(hist.map((h) => [key(h), h]));
  for (const r of rows) {
    const cur = byKey.get(key(r));
    if (!cur || r.createdDt >= cur.createdDt) byKey.set(key(r), r);
  }
  return [...byKey.values()];
}

/** History of one part as the History modal lists it: its one row per field (the latest change), in form order. */
export function histOf(hist: HistRow[], p: string): HistRow[] {
  const own = hist.filter((h) => h.p === p);
  // XD05 writes FIELD_NAME 'PART_STATUS' with the codes (Data_Map AZ65-AZ77): shown on the Part Status line with the labels
  const calc = (h: HistRow): HistRow => ({ ...h, fieldName: 'Part Status', oldValue: h.oldValue == null ? null : partStatusLabel(h.oldValue as Part['st']), newValue: partStatusLabel(h.newValue as Part['st']) });
  return HIST_FIELDS.flatMap((f) => {
    const rows = own.filter((h) => h.fieldName === f.label || (f.label === 'Part Status' && h.fieldName === 'PART_STATUS'));
    const last = rows.sort((a, b) => b.createdDt.localeCompare(a.createdDt))[0];
    return !last ? [] : last.fieldName === 'PART_STATUS' ? [calc(last)] : [last];
  });
}

/** 'YYYY-MM-DD' of a history row for the grid. */
export const histDate = (h: HistRow): string => fmtDateOnly(h.createdDt);
