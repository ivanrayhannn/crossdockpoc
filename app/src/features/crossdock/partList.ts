import writeExcelFile, { getSheetData, type Column } from 'write-excel-file/browser';
import { PART_STATUS } from '../../types';
import { dec, fmtDateOnly, num, parseDt, partStatusLabel } from '../../lib/format';
import type { Part, PartQuery } from '../../types';

/** Rows of the Part List grid for the applied criteria (Operation_Desc Y21-Y25): Part No in the selection (empty = all),
 * Part Name contains, Period =, Part Status in the selection; ordered by Change Date desc (Gen_Desc G22; rows never
 * changed come last), then Created Date desc, then Part No. */
export function selectParts(parts: Part[], q: PartQuery): Part[] {
  const name = q.name.trim().toLowerCase();
  return parts
    .filter(
      (p) =>
        (!q.partNos.length || q.partNos.includes(p.p)) &&
        (!name || p.n.toLowerCase().includes(name)) &&
        (!q.per || p.per === q.per) &&
        (!q.partStatus.length || q.partStatus.includes(p.st)),
    )
    .sort((a, b) => parseDt(b.changedDt) - parseDt(a.changedDt) || parseDt(b.createdDt) - parseDt(a.createdDt) || a.p.localeCompare(b.p));
}

const HEADER = { fontWeight: 'bold', backgroundColor: '#e8ecf1' } as const;
const NUMBER_FORMAT = '#,##0';
/** MIN_MAD numeric(30,15): shown with its decimals, not rounded. */
const DECIMAL_FORMAT = '#,##0.###############';

/** The Part List grid columns (Item_Desc B19-B30), as shown on the screen. */
const LIST_COLUMNS: (Column<Part> & { width: number })[] = [
  { header: { value: 'Part No', ...HEADER }, cell: (p) => ({ value: p.p }), width: 16 },
  { header: { value: 'Part Name', ...HEADER }, cell: (p) => ({ value: p.n }), width: 40 },
  { header: { value: 'Period', ...HEADER }, cell: (p) => ({ value: p.per }), width: 10 },
  { header: { value: 'Min MAD (PCS)', ...HEADER, align: 'right' }, cell: (p) => (p.minMad === '' ? null : { value: dec(p.minMad), format: DECIMAL_FORMAT }), width: 14 },
  { header: { value: 'PCS/Case', ...HEADER, align: 'right' }, cell: (p) => ({ value: num(p.pc), format: NUMBER_FORMAT }), width: 11 },
  { header: { value: 'Max Case/Day', ...HEADER, align: 'right' }, cell: (p) => ({ value: num(p.mc), format: NUMBER_FORMAT }), width: 14 },
  { header: { value: 'Total PCS/Day', ...HEADER, align: 'right' }, cell: (p) => ({ value: p.totalPcsDay, format: NUMBER_FORMAT }), width: 14 },
  { header: { value: 'Part Status', ...HEADER }, cell: (p) => ({ value: partStatusLabel(p.st) }), width: 14 },
  { header: { value: 'Created By', ...HEADER }, cell: (p) => ({ value: p.createdBy ?? '' }), width: 14 },
  { header: { value: 'Created Date', ...HEADER }, cell: (p) => ({ value: fmtDateOnly(p.createdDt) }), width: 13 },
  { header: { value: 'Changed By', ...HEADER }, cell: (p) => ({ value: p.changedBy ?? '' }), width: 14 },
  { header: { value: 'Changed Date', ...HEADER }, cell: (p) => ({ value: fmtDateOnly(p.changedDt) }), width: 13 },
];

const fileStamp = (d = new Date()) => `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;

/** [Download]: the grid columns of the active search as .xlsx (Operation_Desc Y186-Y189). The caller checks for rows. */
export async function downloadPartsXlsx(rows: Part[]): Promise<void> {
  await writeExcelFile([
    { sheet: 'Cross Dock Kanban Part Master', data: getSheetData(rows, LIST_COLUMNS), columns: LIST_COLUMNS.map((c) => ({ width: c.width })) },
  ]).toFile(`CrossDock_Kanban_Part_Master_${fileStamp()}.xlsx`);
}

/** Headers of the Part List upload template (XD02 Template_Upload A1-F1 minus Effective Start Date). */
export const PART_TEMPLATE_COLUMNS = ['PART No', 'PERIOD', 'MIN MAD', 'PCS/Case', 'MAX Case/Day', 'Part Status'] as const;

/** Example rows of the template (XD02 Template_Upload A2-F10): PERIOD left blank (the batch takes N+1). */
const PART_TEMPLATE_SAMPLE: [string, number, number, number, string][] = [
  ['PART-009', 691, 5, 19, '2'],
  ['PART-010', 162, 28, 28, '1'],
  ['PART-011', 122, 50, 38, '2'],
  ['PART-012', 112, 54, 40, '2'],
  ['PART-013', 873, 56, 47, '2'],
  ['PART-014', 308, 29, 44, '2'],
  ['PART-015', 841, 27, 45, '2'],
  ['PART-016', 626, 39, 33, '2'],
  ['PART-017', 359, 24, 23, '1'],
];

/** Part Status legend in the order of the template sheet (XD02 Template_Upload M2-M4): 1, 2, 0. */
const LEGEND_ORDER = ['1', '2', '0'];

/** [Download Template] of the Part List: the headers, the example rows and the Part Status legend two columns right of
 * the data (XD02 Template_Upload L1-M4: 'Legend:' above the 'Part Status' label, the codes in the next column). */
export async function downloadPartTemplate(): Promise<void> {
  const h = (value: string) => ({ value, ...HEADER });
  const legend = LEGEND_ORDER.map((cd) => PART_STATUS.find((s) => s.cd === cd)!).map((s) => ({ value: `${s.cd}: ${s.value}` }));
  const data = [
    [...PART_TEMPLATE_COLUMNS.map(h), null, h('Legend:')],
    ...PART_TEMPLATE_SAMPLE.map(([partNo, minMad, pcsCase, maxCaseDay, status], i) => [
      { value: partNo }, null, { value: minMad }, { value: pcsCase }, { value: maxCaseDay }, { value: status },
      null, i === 0 ? { value: 'Part Status' } : null, legend[i] ?? null,
    ]),
  ];
  await writeExcelFile(data, { sheet: 'Template', columns: [14, 10, 10, 10, 13, 12, 3, 12, 14].map((width) => ({ width })) }).toFile('Template_Part_List.xlsx');
}
