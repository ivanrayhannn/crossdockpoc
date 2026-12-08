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

/** History of one part as the History modal lists it: one row per field, the latest change of that field
 * (every period), in form order. */
export function histOf(hist: HistRow[], p: string): HistRow[] {
  const latest = new Map<string, HistRow>();
  for (const h of hist) {
    if (h.p !== p || !HIST_FIELDS.some((f) => f.label === h.fieldName)) continue;
    const cur = latest.get(h.fieldName);
    if (!cur || h.createdDt >= cur.createdDt) latest.set(h.fieldName, h);
  }
  return HIST_FIELDS.flatMap((f) => latest.get(f.label) ?? []);
}

/** 'YYYY-MM-DD' of a history row for the grid. */
export const histDate = (h: HistRow): string => fmtDateOnly(h.createdDt);
