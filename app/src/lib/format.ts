import { PART_STATUS, SYNC_STATUS, type SyncStatus, type SystemRow } from '../types';

/** Formats a number with thousands separators; non-numeric input renders as "0". */
export function fmt(v: number | string | undefined | null): string {
  const n = typeof v === 'number' ? v : Number(v);
  return (Number.isNaN(n) ? 0 : Math.round(n)).toLocaleString('en-US');
}

/** Formats a decimal column (MIN_MAD numeric(30,15)) with thousands separators and up to 15 decimals; NaN -> "0". */
export function fmtDec(v: number | string | undefined | null): string {
  const n = typeof v === 'number' ? v : Number(v);
  return (Number.isNaN(n) ? 0 : n).toLocaleString('en-US', { maximumFractionDigits: 15 });
}

/** True when the raw input is an integer (Format 'Number' of PCS/Case, Max Case/Day, Case/Day: integer(8) columns). */
export function isIntText(v: number | string | undefined | null): boolean {
  return /^\d+$/.test(String(v ?? '').trim());
}

/** True when the raw input is a decimal number (Format 'Number' of Min MAD, numeric(30,15)); a comma is accepted. */
export function isNumText(v: number | string | undefined | null): boolean {
  const s = String(v ?? '').trim().replace(',', '.');
  return s !== '' && /^-?\d*\.?\d+$/.test(s);
}

/** Parses an integer column value (PCS_CASE, MAX_CASE_DAY, CASE_DAY); anything that is not an integer -> 0. */
export function num(v: number | string | undefined | null): number {
  if (typeof v === 'number') return Number.isInteger(v) ? v : 0;
  const s = String(v ?? '').trim();
  return /^-?\d+$/.test(s) ? Number(s) : 0;
}

/** Parses a decimal input (MIN_MAD numeric(30,15)); a comma is accepted as decimal separator; NaN -> 0. */
export function dec(v: number | string | undefined | null): number {
  if (typeof v === 'number') return Number.isNaN(v) ? 0 : v;
  const n = parseFloat(String(v ?? '').trim().replace(',', '.'));
  return Number.isNaN(n) ? 0 : n;
}

/** ROUNDUP of the UISS (Percentage = ROUNDUP(PCS_DAY / TOTAL_PCS_DAY * 100)). */
export const roundUp = (v: number): number => (Number.isFinite(v) ? Math.ceil(v) : 0);

/** Parses the app's 'YYYY-MM-DD HH:mm' (or 'YYYY-MM-DD') timestamp into an epoch value; unparsable -> 0 (sorts oldest). */
export function parseDt(s: string | null | undefined): number {
  const m = /^(\d{4})-(\d{2})-(\d{2})(?: (\d{2}):(\d{2}))?/.exec(s ?? '');
  if (!m) return 0;
  const [, yyyy, mm, dd, hh = '0', mi = '0'] = m;
  return new Date(Number(yyyy), Number(mm) - 1, Number(dd), Number(hh), Number(mi)).getTime();
}

const pad = (n: number) => String(n).padStart(2, '0');

/** Current local time as 'YYYY-MM-DD HH:mm' (sortable as a string). */
export function nowStamp(d: Date = new Date()): string {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** Grid cell of a DATETIME column: 'YYYY-MM-DD' (Item_Desc BS27 / BS30); '' when null. */
export function fmtDateOnly(s: string | null | undefined): string {
  return s ? s.slice(0, 10) : '';
}

/** PERIOD 'YYYYMM' -> value of an <input type="month"> 'YYYY-MM'. */
export function periodToMonthInput(per: string): string {
  return /^\d{6}$/.test(per) ? `${per.slice(0, 4)}-${per.slice(4)}` : '';
}

/** <input type="month"> value 'YYYY-MM' -> PERIOD 'YYYYMM'. */
export function monthInputToPeriod(v: string): string {
  return v.replace('-', '').slice(0, 6);
}

/** Period N + n months (negative allowed), e.g. nextPeriod('202612') = '202701'. */
export function nextPeriod(per: string, n = 1): string {
  const y = Number(per.slice(0, 4));
  const m = Number(per.slice(4)) - 1 + n;
  const d = new Date(y, m, 1);
  return `${d.getFullYear()}${pad(d.getMonth() + 1)}`;
}

/** PERIOD of a date: System.Month 'YYYYMM'. */
export function periodOf(d: Date): string {
  return `${d.getFullYear()}${pad(d.getMonth() + 1)}`;
}

/** 'SYSTEM_CD - SYSTEM_VALUE' of a TB_M_SYSTEM code; the bare code when it is unknown. */
export function codeLabel(rows: SystemRow[], cd: string): string {
  const r = rows.find((x) => x.cd === cd);
  return r ? `${r.cd} - ${r.value}` : cd;
}
export const partStatusLabel = (cd: string): string => codeLabel(PART_STATUS, cd);
export const syncStatusLabel = (cd: string): string => codeLabel(SYNC_STATUS, cd);

export interface SyncBadge {
  t: string;
  bg: string;
  fg: string;
}

/** Badge of a SYNC_STATUS code: 0 neutral, 1 accent, 2 accent-2, 3 danger. */
export function syncBadge(cd: SyncStatus): SyncBadge {
  const t = syncStatusLabel(cd);
  if (cd === '1') return { t, bg: 'var(--color-accent-200)', fg: 'var(--color-accent-800)' };
  if (cd === '2') return { t, bg: 'var(--color-accent-2-200)', fg: 'var(--color-accent-2-800)' };
  if (cd === '3') return { t, bg: 'var(--color-danger-bg)', fg: 'var(--color-danger)' };
  return { t, bg: 'var(--color-neutral-200)', fg: 'var(--color-neutral-700)' };
}

/** Badge of a PART_STATUS code: 0 accent, 1 neutral, 2 accent-2. */
export function partStatusBadge(cd: string): SyncBadge {
  const t = partStatusLabel(cd);
  if (cd === '2') return { t, bg: 'var(--color-accent-2-200)', fg: 'var(--color-accent-2-800)' };
  if (cd === '0') return { t, bg: 'var(--color-accent-200)', fg: 'var(--color-accent-800)' };
  return { t, bg: 'var(--color-neutral-200)', fg: 'var(--color-neutral-700)' };
}
