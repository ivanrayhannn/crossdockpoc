import { useEffect, useMemo, useState } from 'react';
import { CUR_PER, destName, validMasterParts } from '../../../data/seed';
import { fmt, fmtDateOnly, monthInputToPeriod, nextPeriod, num, periodToMonthInput, syncBadge } from '../../../lib/format';
import { SYNC_STATUS, type Part, type SyncStatus } from '../../../types';
import { allocationOf, destAuditOf } from '../mappingExport';
import type { SyncOutcome } from '../staging';
import { MSG, SYNC_TITLE, type CrossdockState } from '../useCrossdockState';
import { MultiSelect } from './MultiSelect';
import { Pager } from './Pager';

const th: React.CSSProperties = {
  textAlign: 'left',
  padding: '0 10px',
  fontSize: 9.5,
  letterSpacing: '.06em',
  textTransform: 'uppercase',
  color: 'var(--color-neutral-700)',
  background: 'var(--color-surface)',
  borderBottom: '1px solid var(--color-neutral-400)',
  whiteSpace: 'nowrap',
  overflow: 'hidden',
  textOverflow: 'ellipsis',
  height: 34,
  position: 'sticky',
  top: 0,
  zIndex: 1,
};

const td: React.CSSProperties = {
  padding: '0 10px',
  borderBottom: '1px solid var(--color-divider)',
  whiteSpace: 'nowrap',
  height: 42,
};

const sub: React.CSSProperties = { textAlign: 'left', padding: '6px 12px', fontSize: 9.5, letterSpacing: '.06em', textTransform: 'uppercase', color: 'var(--color-neutral-700)', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-neutral-400)', whiteSpace: 'nowrap' };
const subTd: React.CSSProperties = { padding: '0 12px', height: 38, borderBottom: '1px solid var(--color-divider)', fontSize: 12.5, whiteSpace: 'nowrap' };
const btn: React.CSSProperties = { fontSize: 13 };

/** Number of grid columns (Item_Desc B40-B54): Action + 13 data columns. */
const COLS = 14;

/** Mapping Destination tab: search criteria (Operation_Desc X218-X220), function buttons (Gen_Desc E38-E46), grid per
 * part + period with the destination rows in the expand view (Item_Desc B40-B67). Initial Mode shows the grid header
 * only; the data is retrieved by [Search]. */
export function DestMappingTab({ state }: { state: CrossdockState }) {
  const { mappingRows, mq, amq, setMq, runMappingSearch, clearMq, expand, toggleExpand, openDest, deleteDestRow, syncParts, lastRun, resendLast, runEomJob, syncCounts, syncOutcome, setSyncOutcome, lastSync, parts, uploadFile, downloadTemplate, downloadMapping } = state;
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [file, setFile] = useState<File | null>(null);

  useEffect(() => {
    setPage(1);
  }, [amq, pageSize]);

  // Part No: DISTINCT PART_NO of TB_M_PART_MASTER valid today plus the candidate parts (Item_Desc B35); Sync Status: TB_M_SYSTEM (AB36).
  const partOptions = useMemo(() => {
    const seen = new Map(validMasterParts().map((m) => [m.PART_NO, m.PART_NAME]));
    for (const p of parts) if (!seen.has(p.p)) seen.set(p.p, p.n);
    return [...seen].sort(([a], [b]) => a.localeCompare(b)).map(([value, hint]) => ({ value, label: value, hint }));
  }, [parts]);
  const syncOptions = useMemo(() => SYNC_STATUS.map((s) => ({ value: s.cd, label: `${s.cd} - ${s.value}` })), []);

  const pageStart = (Math.min(page, Math.max(1, Math.ceil(mappingRows.length / pageSize))) - 1) * pageSize;
  const rows = mappingRows.slice(pageStart, pageStart + pageSize);
  const searched = amq !== null;
  const hasData = mappingRows.length > 0;
  // [Sync] takes the waiting staging rows: Kanban of period N with OPERATION_TYPE 1-5 and of period N+1 with OPERATION_TYPE 4
  // (new part), with their Export rows, and GTOPAS of period N (XD07 / XD06 Data_Map A, OP 4 decision 15-Dec). [Re-send last Sync] needs rows with status 3.
  const syncableCount = syncCounts.sync;

  const onBrowse = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFile(e.target.files?.[0] ?? null);
    e.target.value = '';
  };
  // [Upload] is enabled in every screen mode (Gen_Desc AY34-BC36); without a file the batch is not run (error notice).
  const onUpload = () => {
    void uploadFile('mapping', file);
    setFile(null);
  };

  return (
    <>
      <div style={{ padding: '16px 28px 0' }}>
        <div style={{ border: '1px solid var(--color-divider)', borderRadius: 8, background: 'var(--color-neutral-100)', padding: '14px 16px 14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 9, marginBottom: 11 }}>
            <span style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase' }}>Search criteria</span>
            <span style={{ marginLeft: 'auto', fontSize: 11.5, color: 'var(--color-neutral-700)' }}>
              Last Sync: <b style={{ fontVariantNumeric: 'tabular-nums', color: 'var(--color-text)' }}>{lastSync ?? '-'}</b>
            </span>
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: 13, flexWrap: 'wrap' }}>
            <div className="field" style={{ width: 170 }}>
              <label>Calculation Period *</label>
              <input className="input" type="month" required value={periodToMonthInput(mq.per)} onChange={(e) => setMq((prev) => ({ ...prev, per: monthInputToPeriod(e.target.value) }))} onKeyDown={(e) => e.key === 'Enter' && runMappingSearch()} />
            </div>
            <div className="field" style={{ width: 260 }}>
              <label>Part No</label>
              <MultiSelect options={partOptions} value={mq.partNos} onChange={(partNos) => setMq((prev) => ({ ...prev, partNos }))} placeholder="Select Part No" searchable mono />
            </div>
            <div className="field" style={{ width: 220 }}>
              <label>Sync Status</label>
              <MultiSelect options={syncOptions} value={mq.syncStatus} onChange={(v) => setMq((prev) => ({ ...prev, syncStatus: v as SyncStatus[] }))} placeholder="Select Sync Status" searchable />
            </div>
          </div>

          {/* Function buttons (Gen_Desc E38-E46): Browse, Upload, Download Template, Search, Clear, Add, Download, Sync. */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginTop: 14, paddingTop: 12, borderTop: '1px solid var(--color-divider)' }}>
            <label className="btn btn-secondary" style={{ ...btn, margin: 0 }}>
              Browse
              <input type="file" accept=".xlsx" hidden onChange={onBrowse} />
            </label>
            <span title={file?.name} style={{ fontSize: 12, color: file ? 'var(--color-text)' : 'var(--color-neutral-600)', maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {file ? file.name : 'No file chosen'}
            </span>
            <button className="btn btn-secondary" onClick={onUpload} title="Run the Mapping Destination upload batch (XD03) on the chosen file" style={btn}>
              Upload
            </button>
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                downloadTemplate('mapping');
              }}
              style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-accent)', textDecoration: 'underline', marginLeft: 6 }}
            >
              Download Template
            </a>
            <span style={{ marginLeft: 'auto', display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <button className="btn btn-primary" onClick={runMappingSearch} style={btn}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.75" strokeLinecap="round">
                  <circle cx="11" cy="11" r="7" />
                  <line x1="16.5" y1="16.5" x2="21" y2="21" />
                </svg>
                Search
              </button>
              <button className="btn btn-secondary" onClick={clearMq} disabled={!hasData} style={btn}>
                Clear
              </button>
              <button className="btn btn-secondary" onClick={() => openDest(null, null)} title="Add a mapping destination for a part of the current period" style={btn}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.75" strokeLinecap="round">
                  <line x1="12" y1="5" x2="12" y2="19" />
                  <line x1="5" y1="12" x2="19" y2="12" />
                </svg>
                Add
              </button>
              <button className="btn btn-secondary" onClick={downloadMapping} title="Download the grid as .xlsx" style={btn}>
                Download
              </button>
              <button className="btn btn-secondary" onClick={syncParts} disabled={!syncableCount} title={`${SYNC_TITLE}: send the waiting staging rows of the current period and new parts of the next period${syncableCount ? ` (${syncableCount} row(s))` : ''}`} style={btn}>
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
                  <path d="M21 12a9 9 0 1 1-3-6.7" />
                  <path d="M21 4v5h-5" />
                </svg>
                Sync
              </button>
              <button className="btn btn-ghost" onClick={resendLast} disabled={!syncCounts.resend} title={syncCounts.resend ? `${SYNC_TITLE}: send the ${syncCounts.resend} row(s) with status 3 - Failed of the last run again${lastRun ? ` (SYNC_DT ${lastRun.run})` : ''}` : 'No row with status 3 - Failed'} style={btn}>
                Re-send last Sync
              </button>
              <button className="btn btn-ghost" onClick={runEomJob} title={`Simulation of the end-of-month job: send the waiting rows of period ${nextPeriod(CUR_PER)}: new parts (OPERATION_TYPE 4) not sent yet and GTOPAS (${syncCounts.eom} row(s))`} style={btn}>
                Run end-of-month job
              </button>
              <select className="input" value={syncOutcome} onChange={(e) => setSyncOutcome(e.target.value as SyncOutcome)} title="Simulated answer of the robots" style={{ height: 32, fontSize: 12 }}>
                <option value="OK">Robots: both succeed</option>
                <option value="XD07">Robots: XD07 AP POLE fails</option>
                <option value="XD06">Robots: XD06 GTOPAS fails</option>
              </select>
            </span>
          </div>
        </div>
      </div>

      <div style={{ padding: '14px 28px 0' }}>
        <div style={{ border: '1px solid var(--color-divider)', borderRadius: 8, background: 'var(--color-neutral-100)', overflow: 'hidden', boxShadow: 'var(--shadow-sm)' }}>
          <div style={{ overflowX: 'auto', overflowY: 'auto', maxHeight: 560 }}>
            <table style={{ width: '100%', minWidth: 1420, tableLayout: 'fixed', borderCollapse: 'separate', borderSpacing: 0, fontSize: 12 }}>
              <thead>
                <tr>
                  <th style={{ ...th, padding: '0 10px 0 16px', width: 64 }}>Action</th>
                  <th style={{ ...th, width: 88 }}>Period Calculation</th>
                  <th style={{ ...th, width: 120 }}>Part No</th>
                  <th style={{ ...th, width: 210 }}>Part Name</th>
                  <th style={{ ...th, textAlign: 'right', width: 70 }}>PCS/Case</th>
                  <th style={{ ...th, textAlign: 'right', width: 88 }}>Max Case/Day</th>
                  <th style={{ ...th, textAlign: 'right', width: 104 }}>Allocated Case/Day</th>
                  <th style={{ ...th, textAlign: 'right', width: 76 }}>PCS/Day</th>
                  <th style={{ ...th, textAlign: 'right', width: 88 }}>Percentage (%)</th>
                  <th style={{ ...th, width: 110 }}>Sync Status</th>
                  <th style={{ ...th, width: 96 }}>Created By</th>
                  <th style={{ ...th, width: 96 }}>Created Date</th>
                  <th style={{ ...th, width: 96 }}>Changed By</th>
                  <th style={{ ...th, width: 96 }}>Changed Date</th>
                </tr>
              </thead>
              <tbody>
                {searched && !hasData && (
                  <tr>
                    <td colSpan={COLS} style={{ ...td, height: 72, textAlign: 'center', color: 'var(--color-neutral-700)', fontSize: 13 }}>
                      {MSG.noData}
                    </td>
                  </tr>
                )}
                {rows.map((p) => (
                  <MappingRow
                    key={`${p.p}|${p.per}`}
                    p={p}
                    isOpen={!!expand[`${p.p}|${p.per}`]}
                    onToggle={() => toggleExpand(p)}
                    onEdit={(i) => openDest(p, p.dests[i])}
                    onDelete={(i) => deleteDestRow(p, p.dests[i].destCode, p.dests[i].orderType)}
                  />
                ))}
              </tbody>
            </table>
          </div>

          <Pager total={mappingRows.length} page={page} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
        </div>
      </div>
    </>
  );
}

interface MappingRowProps {
  p: Part;
  isOpen: boolean;
  onToggle: () => void;
  onEdit: (i: number) => void;
  onDelete: (i: number) => void;
}

/** One part + period of the grid with its expand view (Item_Desc B55-B67; Operation_Desc B234: display only, the
 * rows are changed through the Edit / Delete actions). */
function MappingRow({ p, isOpen, onToggle, onEdit, onDelete }: MappingRowProps) {
  const { allocated, percentage } = allocationOf(p);
  // Created / Changed of the grid row come from TB_M_PART_CANDIDATE_DEST (Item_Desc P51-P54)
  const audit = destAuditOf(p);
  const badge = syncBadge(p.syncStatus);
  const cell = { ...td, fontSize: 11.5, color: 'var(--color-neutral-700)', overflow: 'hidden', textOverflow: 'ellipsis' } as const;
  const rowBtn: React.CSSProperties = { fontSize: 12, padding: '4px 10px' };
  return (
    <>
      <tr className="row-hover">
        <td style={{ ...td, padding: '0 10px 0 16px' }}>
          <button onClick={onToggle} title={isOpen ? 'Collapse' : 'Expand'} aria-expanded={isOpen} style={{ cursor: 'pointer', border: '1px solid var(--color-neutral-400)', background: 'var(--color-neutral-100)', borderRadius: 4, width: 24, height: 24, display: 'grid', placeItems: 'center', color: 'var(--color-neutral-700)' }}>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" style={{ transform: `rotate(${isOpen ? 90 : 0}deg)`, transition: 'transform .12s' }}>
              <polyline points="9 6 15 12 9 18" />
            </svg>
          </button>
        </td>
        <td style={{ ...td, fontVariantNumeric: 'tabular-nums' }}>{p.per}</td>
        <td style={{ ...td, fontFamily: 'var(--font-mono)', fontWeight: 600, overflow: 'hidden' }}>{p.p}</td>
        <td style={{ ...td, overflow: 'hidden', textOverflow: 'ellipsis' }} title={p.n}>{p.n}</td>
        <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{fmt(p.pc)}</td>
        <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{fmt(p.mc)}</td>
        <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums', fontWeight: 600 }}>{fmt(allocated)}</td>
        <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums', color: 'var(--color-neutral-700)' }}>{fmt(p.totalPcsDay)}</td>
        <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums', color: allocated > num(p.mc) ? 'var(--color-danger)' : undefined }}>{percentage}</td>
        <td style={{ ...td, overflow: 'hidden' }}>
          <span title={p.syncMessage ?? (p.syncDt ? `Sync ${p.syncDt}` : undefined)} style={{ display: 'inline-flex', alignItems: 'center', fontSize: 10.5, fontWeight: 700, padding: '2px 8px', borderRadius: 999, background: badge.bg, color: badge.fg }}>{badge.t}</span>
        </td>
        <td style={cell} title={audit.createdBy ?? ''}>{audit.createdBy ?? ''}</td>
        <td style={{ ...cell, fontVariantNumeric: 'tabular-nums' }}>{fmtDateOnly(audit.createdDt)}</td>
        <td style={cell} title={audit.changedBy ?? ''}>{audit.changedBy ?? ''}</td>
        <td style={{ ...cell, fontVariantNumeric: 'tabular-nums' }}>{fmtDateOnly(audit.changedDt)}</td>
      </tr>
      {isOpen && (
        <tr>
          <td colSpan={COLS} style={{ padding: '10px 16px 14px 46px', borderBottom: '1px solid var(--color-divider)', background: 'var(--color-surface)' }}>
            <div style={{ border: '1px solid var(--color-divider)', borderRadius: 8, overflow: 'auto', background: 'var(--color-neutral-100)' }}>
              <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0 }}>
                <thead>
                  <tr>
                    <th style={sub}>Action</th>
                    <th style={sub}>Destination Code</th>
                    <th style={sub}>Destination Name</th>
                    <th style={{ ...sub, textAlign: 'center' }}>Order Type</th>
                    <th style={{ ...sub, textAlign: 'right' }}>Period</th>
                    <th style={{ ...sub, textAlign: 'right' }}>Case/Day</th>
                    <th style={{ ...sub, textAlign: 'right' }}>Pcs/Day</th>
                    <th style={{ ...sub, textAlign: 'right' }}>Percentage (%)</th>
                    <th style={sub}>Created By</th>
                    <th style={sub}>Created Date</th>
                    <th style={sub}>Changed By</th>
                    <th style={sub}>Changed Date</th>
                  </tr>
                </thead>
                <tbody>
                  {p.dests.length === 0 && (
                    <tr>
                      <td colSpan={12} style={{ ...subTd, textAlign: 'center', color: 'var(--color-neutral-700)', height: 48 }}>{MSG.noData}</td>
                    </tr>
                  )}
                  {p.dests.map((d, i) => (
                    <tr key={`${d.destCode}|${d.orderType}`} className="row-hover">
                      <td style={subTd}>
                        <span style={{ display: 'flex', gap: 4 }}>
                          <button className="btn btn-secondary" onClick={() => onEdit(i)} style={rowBtn}>Edit</button>
                          <button className="btn btn-ghost" onClick={() => onDelete(i)} style={{ ...rowBtn, color: 'var(--color-danger)' }}>Delete</button>
                        </span>
                      </td>
                      <td style={{ ...subTd, fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{d.destCode}</td>
                      <td style={subTd}>{destName(d.destCode)}</td>
                      <td style={{ ...subTd, textAlign: 'center', fontFamily: 'var(--font-mono)' }}>{d.orderType}</td>
                      <td style={{ ...subTd, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{p.per}</td>
                      <td style={{ ...subTd, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{fmt(d.caseDay)}</td>
                      <td style={{ ...subTd, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{fmt(d.pcsDay)}</td>
                      <td style={{ ...subTd, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{d.percentage}</td>
                      <td style={{ ...subTd, fontSize: 11.5, color: 'var(--color-neutral-700)' }}>{d.createdBy}</td>
                      <td style={{ ...subTd, fontSize: 11.5, color: 'var(--color-neutral-700)', fontVariantNumeric: 'tabular-nums' }}>{fmtDateOnly(d.createdDt)}</td>
                      <td style={{ ...subTd, fontSize: 11.5, color: 'var(--color-neutral-700)' }}>{d.changedBy ?? ''}</td>
                      <td style={{ ...subTd, fontSize: 11.5, color: 'var(--color-neutral-700)', fontVariantNumeric: 'tabular-nums' }}>{fmtDateOnly(d.changedDt)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}
