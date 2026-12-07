import writeExcelFile, { getSheetData, type Column } from 'write-excel-file/browser';
import { DESTINATION_MASTER, destName, sumCaseDay, SYSTEM } from '../../data/seed';
import { fmtDateOnly, num, parseDt, roundUp, syncStatusLabel } from '../../lib/format';
import type { DestRow, MappingQuery, Part } from '../../types';

/** Created / Changed of a grid row, taken from the TB_M_PART_CANDIDATE_DEST rows of the part (Item_Desc P51-P54 /
 * AB51-AB54): the first created destination and the last changed one; null when nothing was changed. */
export function destAuditOf(p: Part): { createdBy: string | null; createdDt: string | null; changedBy: string | null; changedDt: string | null } {
  const first = [...p.dests].sort((a, b) => parseDt(a.createdDt) - parseDt(b.createdDt))[0];
  const last = p.dests.filter((d) => d.changedDt).sort((a, b) => parseDt(b.changedDt) - parseDt(a.changedDt))[0];
  return { createdBy: first?.createdBy ?? null, createdDt: first?.createdDt ?? null, changedBy: last?.changedBy ?? null, changedDt: last?.changedDt ?? null };
}

/** Rows of the Mapping Destination grid (one per part + period) for the applied criteria (Operation_Desc Y225-Y228):
 * the data comes from TB_M_PART_CANDIDATE_DEST, so only parts with at least one destination row are listed;
 * PERIOD = Calculation Period, PART_NO in the selection, SYNC_STATUS in the selection; no part status rule.
 * Ordered by Change Date desc (null last), then Created Date desc, then Part No. */
export function selectMappingRows(parts: Part[], mq: MappingQuery): Part[] {
  return parts
    .filter((p) => p.dests.length > 0 && p.per === mq.per && (!mq.partNos.length || mq.partNos.includes(p.p)) && (!mq.syncStatus.length || mq.syncStatus.includes(p.syncStatus)))
    .sort((a, b) => {
      const x = destAuditOf(a), y = destAuditOf(b);
      return parseDt(y.changedDt) - parseDt(x.changedDt) || parseDt(y.createdDt) - parseDt(x.createdDt) || a.p.localeCompare(b.p);
    });
}

/** Allocated Case/Day = SUM(CASE_DAY) and Percentage = ROUNDUP(SUM(CASE_DAY) / MAX_CASE_DAY * 100) of a part. */
export function allocationOf(p: Part): { allocated: number; percentage: number } {
  const allocated = sumCaseDay(p.dests);
  const mc = num(p.mc);
  return { allocated, percentage: mc ? roundUp((allocated / mc) * 100) : 0 };
}

/** One exported line: the part row, then one line per destination of the expand view. */
interface MappingLine {
  part: Part;
  dest: DestRow | null;
}

const HEADER = { fontWeight: 'bold', backgroundColor: '#e8ecf1' } as const;
const NUMBER_FORMAT = '#,##0';
const cell = (value: string | number | null | undefined, format?: string) => (value == null || value === '' ? null : { value, format });

/** Grid columns (Item_Desc B41-B54) then the expand view (B57-B67). */
const LIST_COLUMNS: (Column<MappingLine> & { width: number })[] = [
  { header: { value: 'Period Calculation', ...HEADER }, cell: ({ part }) => cell(part.per), width: 12 },
  { header: { value: 'Part No', ...HEADER }, cell: ({ part }) => cell(part.p), width: 16 },
  { header: { value: 'Part Name', ...HEADER }, cell: ({ part }) => cell(part.n), width: 40 },
  { header: { value: 'PCS/Case', ...HEADER, align: 'right' }, cell: ({ part }) => cell(num(part.pc), NUMBER_FORMAT), width: 11 },
  { header: { value: 'Max Case/Day', ...HEADER, align: 'right' }, cell: ({ part }) => cell(num(part.mc), NUMBER_FORMAT), width: 14 },
  { header: { value: 'Allocated Case/Day', ...HEADER, align: 'right' }, cell: ({ part }) => cell(allocationOf(part).allocated, NUMBER_FORMAT), width: 18 },
  { header: { value: 'PCS/Day', ...HEADER, align: 'right' }, cell: ({ part }) => cell(part.totalPcsDay, NUMBER_FORMAT), width: 11 },
  { header: { value: 'Percentage (%)', ...HEADER, align: 'right' }, cell: ({ part }) => cell(allocationOf(part).percentage), width: 14 },
  { header: { value: 'Sync Status', ...HEADER }, cell: ({ part }) => cell(syncStatusLabel(part.syncStatus)), width: 14 },
  { header: { value: 'Created By', ...HEADER }, cell: ({ part }) => cell(destAuditOf(part).createdBy), width: 14 },
  { header: { value: 'Created Date', ...HEADER }, cell: ({ part }) => cell(fmtDateOnly(destAuditOf(part).createdDt)), width: 13 },
  { header: { value: 'Changed By', ...HEADER }, cell: ({ part }) => cell(destAuditOf(part).changedBy), width: 14 },
  { header: { value: 'Changed Date', ...HEADER }, cell: ({ part }) => cell(fmtDateOnly(destAuditOf(part).changedDt)), width: 13 },
  // expand view (Item_Desc B57-B67); the headers repeat the screen labels
  { header: { value: 'Destination Code', ...HEADER }, cell: ({ dest }) => cell(dest?.destCode), width: 16 },
  { header: { value: 'Destination Name', ...HEADER }, cell: ({ dest }) => cell(dest && destName(dest.destCode)), width: 40 },
  { header: { value: 'Order Type', ...HEADER }, cell: ({ dest }) => cell(dest?.orderType), width: 11 },
  { header: { value: 'Period', ...HEADER }, cell: ({ part, dest }) => cell(dest && part.per), width: 10 },
  { header: { value: 'Case/Day', ...HEADER, align: 'right' }, cell: ({ dest }) => cell(dest && num(dest.caseDay), NUMBER_FORMAT), width: 11 },
  { header: { value: 'Pcs/Day', ...HEADER, align: 'right' }, cell: ({ dest }) => cell(dest?.pcsDay, NUMBER_FORMAT), width: 11 },
  { header: { value: 'Percentage (%)', ...HEADER, align: 'right' }, cell: ({ dest }) => cell(dest?.percentage), width: 14 },
  { header: { value: 'Created By', ...HEADER }, cell: ({ dest }) => cell(dest?.createdBy), width: 14 },
  { header: { value: 'Created Date', ...HEADER }, cell: ({ dest }) => cell(dest && fmtDateOnly(dest.createdDt)), width: 13 },
  { header: { value: 'Changed By', ...HEADER }, cell: ({ dest }) => cell(dest?.changedBy), width: 14 },
  { header: { value: 'Changed Date', ...HEADER }, cell: ({ dest }) => cell(dest && fmtDateOnly(dest.changedDt)), width: 13 },
];

const fileStamp = (d = new Date()) => `${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}`;

/** [Download] of the Mapping Destination: the grid rows of the active search, one line per destination (Operation_Desc Y366-Y369). */
export async function downloadMappingXlsx(rows: Part[], period: string): Promise<void> {
  const lines = rows.flatMap<MappingLine>((part) => (part.dests.length ? part.dests.map((dest) => ({ part, dest })) : [{ part, dest: null }]));
  await writeExcelFile([
    { sheet: 'Mapping Destination', data: getSheetData(lines, LIST_COLUMNS), columns: LIST_COLUMNS.map((c) => ({ width: c.width })) },
  ]).toFile(`Mapping_Destination_${period}_${fileStamp()}.xlsx`);
}

/** Headers of the Mapping Destination upload template (XD03 Template_Upload A1-D1). */
export const MAPPING_TEMPLATE_COLUMNS = ['PART NO', 'DEST CODE', 'CASE/DAY', 'ORDER_TYPE'] as const;

/** Example rows of the template (XD03 Template_Upload A2-D13). */
const TEMPLATE_SAMPLE: [string, string, number, string][] = [
  ['PART-009', '9722D10', 7, '**'],
  ['PART-009', '9811110', 7, '**'],
  ['PART-009', '9715310', 5, '**'],
  ['PART-011', '9811110', 28, '**'],
  ['PART-012', '9722D10', 40, '**'],
  ['PART-014', '9811110', 21, '**'],
  ['PART-014', '9715310', 23, '**'],
  ['PART-016', '9722D10', 17, '**'],
  ['PART-016', '9715310', 16, '**'],
  ['PART-018', '9722D10', 26, '**'],
  ['PART-020', '9715310', 17, '**'],
  ['PART-020', '9811110', 21, '**'],
];

/** [Download Template] of the Mapping Destination (Operation_Desc Y371): the 4 columns with the example rows of the
 * sheet, plus a 'Legend' sheet with the XDOCK_ORDER_TYPE rows of TB_M_SYSTEM (values only, no meaning text) and the
 * DEST CODE source. */
export async function downloadMappingTemplate(): Promise<void> {
  const h = (value: string) => ({ value, ...HEADER });
  const template = [
    MAPPING_TEMPLATE_COLUMNS.map(h),
    ...TEMPLATE_SAMPLE.map(([partNo, destCode, caseDay, orderType]) => [{ value: partNo }, { value: destCode }, { value: caseDay }, { value: orderType }]),
  ];
  const legend = [
    [h('SYSTEM_TYPE'), h('SYSTEM_VALUE')],
    ...SYSTEM.filter((r) => r.SYSTEM_TYPE === 'XDOCK_ORDER_TYPE').map((r) => [{ value: r.SYSTEM_TYPE }, { value: r.SYSTEM_VALUE }]),
    [null, null],
    [h('DEST CODE'), h('Destination Name (TB_M_H0125_DESTINATION)')],
    ...DESTINATION_MASTER.map((d) => [{ value: d.DESTINATION_CD }, { value: d.DESTINATION_NAME_ENG }]),
  ];
  await writeExcelFile([
    { sheet: 'Template', data: template, columns: [14, 12, 11, 12].map((width) => ({ width })) },
    { sheet: 'Legend', data: legend, columns: [20, 48].map((width) => ({ width })) },
  ]).toFile('Template_Mapping_Destination.xlsx');
}
