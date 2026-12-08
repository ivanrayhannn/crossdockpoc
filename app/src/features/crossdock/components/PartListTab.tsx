import { useEffect, useMemo, useState } from 'react';
import { validMasterParts } from '../../../data/seed';
import { fmt, fmtDateOnly, fmtDec, monthInputToPeriod, partStatusBadge, periodToMonthInput } from '../../../lib/format';
import { PART_STATUS, type PartStatus } from '../../../types';
import { MSG, type CrossdockState } from '../useCrossdockState';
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
  height: 44,
};

const btn: React.CSSProperties = { fontSize: 13 };

/** Number of grid columns (Item_Desc B18-B30): Action + 12 data columns. */
const COLS = 13;

/** Part List tab: search criteria (Operation_Desc X14-X17), function buttons (Gen_Desc E27-E36), grid (Item_Desc B18-B30).
 * Initial Mode shows the grid header only; the data is retrieved by [Search] (Gen_Desc BX13-BX18). */
export function PartListTab({ state }: { state: CrossdockState }) {
  const { partRows, q, aq, setQ, runSearch, clearQ, openFor, addPart, lastCalc, runCalc, uploadFile, downloadTemplate, downloadParts } = state;
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(25);
  const [file, setFile] = useState<File | null>(null);

  useEffect(() => {
    setPage(1);
  }, [aq, pageSize]);

  // Part No: DISTINCT PART_NO of TB_M_PART_MASTER valid today (Item_Desc BZ11); Part Status: TB_M_SYSTEM (AB14).
  const partOptions = useMemo(() => validMasterParts().map((m) => ({ value: m.PART_NO, label: m.PART_NO, hint: m.PART_NAME })), []);
  const statusOptions = useMemo(() => PART_STATUS.map((s) => ({ value: s.cd, label: `${s.cd} - ${s.value}` })), []);

  const pageStart = (Math.min(page, Math.max(1, Math.ceil(partRows.length / pageSize))) - 1) * pageSize;
  const rows = partRows.slice(pageStart, pageStart + pageSize);
  const searched = aq !== null;
  const hasData = partRows.length > 0;

  const onBrowse = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFile(e.target.files?.[0] ?? null);
    e.target.value = '';
  };
  // [Upload] is enabled in every screen mode (Gen_Desc AW24-CI29); without a file the batch is not run (error notice).
  const onUpload = () => {
    void uploadFile('part', file);
    setFile(null);
  };

  return (
    <>
      <div style={{ padding: '16px 28px 0' }}>
        <div style={{ border: '1px solid var(--color-divider)', borderRadius: 8, background: 'var(--color-neutral-100)', padding: '14px 16px 14px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 9, marginBottom: 11 }}>
            <span style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase' }}>Search criteria</span>
            <span style={{ marginLeft: 'auto', fontSize: 11.5, color: 'var(--color-neutral-700)' }}>
              Last Calc: <b style={{ fontVariantNumeric: 'tabular-nums', color: 'var(--color-text)' }}>{lastCalc ?? '-'}</b>
            </span>
          </div>
          <div style={{ display: 'flex', alignItems: 'flex-start', gap: 13, flexWrap: 'wrap' }}>
            <div className="field" style={{ width: 260 }}>
              <label>Part No</label>
              <MultiSelect options={partOptions} value={q.partNos} onChange={(partNos) => setQ((prev) => ({ ...prev, partNos }))} placeholder="Select Part No" searchable mono />
            </div>
            <div className="field" style={{ width: 240 }}>
              <label>Part Name</label>
              <input className="input" value={q.name} onChange={(e) => setQ((prev) => ({ ...prev, name: e.target.value }))} onKeyDown={(e) => e.key === 'Enter' && runSearch()} placeholder="Part name" />
            </div>
            <div className="field" style={{ width: 160 }}>
              <label>Period</label>
              <input className="input" type="month" value={periodToMonthInput(q.per)} onChange={(e) => setQ((prev) => ({ ...prev, per: monthInputToPeriod(e.target.value) }))} />
            </div>
            <div className="field" style={{ width: 220 }}>
              <label>Part Status</label>
              <MultiSelect options={statusOptions} value={q.partStatus} onChange={(v) => setQ((prev) => ({ ...prev, partStatus: v as PartStatus[] }))} placeholder="Select Part Status" searchable />
            </div>
          </div>

          {/* Function buttons (Gen_Desc E27-E36): Browse, Upload, Download Template, Search, Clear, Add, Calc DAD, Download. */}
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginTop: 14, paddingTop: 12, borderTop: '1px solid var(--color-divider)' }}>
            <label className="btn btn-secondary" style={{ ...btn, margin: 0 }}>
              Browse
              <input type="file" accept=".xlsx" hidden onChange={onBrowse} />
            </label>
            <span title={file?.name} style={{ fontSize: 12, color: file ? 'var(--color-text)' : 'var(--color-neutral-600)', maxWidth: 220, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {file ? file.name : 'No file chosen'}
            </span>
            <button className="btn btn-secondary" onClick={onUpload} title="Run the Part List upload batch (XD02) on the chosen file" style={btn}>
              Upload
            </button>
            <a
              href="#"
              onClick={(e) => {
                e.preventDefault();
                downloadTemplate('part');
              }}
              style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-accent)', textDecoration: 'underline', marginLeft: 6 }}
            >
              Download Template
            </a>
            <span style={{ marginLeft: 'auto', display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <button className="btn btn-primary" onClick={runSearch} style={btn}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.75" strokeLinecap="round">
                  <circle cx="11" cy="11" r="7" />
                  <line x1="16.5" y1="16.5" x2="21" y2="21" />
                </svg>
                Search
              </button>
              <button className="btn btn-secondary" onClick={clearQ} disabled={!hasData} style={btn}>
                Clear
              </button>
              <button className="btn btn-secondary" onClick={addPart} style={btn}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.75" strokeLinecap="round">
                  <line x1="12" y1="5" x2="12" y2="19" />
                  <line x1="5" y1="12" x2="19" y2="12" />
                </svg>
                Add
              </button>
              <button className="btn btn-secondary" onClick={() => runCalc('dad')} title="Call batch XD04 Actual Demand Summary Sync then XD05 DAD Volume Calculation" style={btn}>
                Calc DAD
              </button>
              <button className="btn btn-secondary" onClick={downloadParts} title="Download the grid as .xlsx" style={btn}>
                Download
              </button>
            </span>
          </div>
        </div>
      </div>

      <div style={{ padding: '14px 28px 0' }}>
        <div style={{ border: '1px solid var(--color-divider)', borderRadius: 8, background: 'var(--color-neutral-100)', overflow: 'hidden', boxShadow: 'var(--shadow-sm)' }}>
          <div style={{ overflowX: 'auto', overflowY: 'auto', maxHeight: 560 }}>
            <table style={{ width: '100%', minWidth: 1300, borderCollapse: 'separate', borderSpacing: 0, fontSize: 12.5, tableLayout: 'fixed' }}>
              <thead>
                <tr>
                  <th style={{ ...th, padding: '0 10px 0 16px', width: 120 }}>Action</th>
                  <th style={{ ...th, width: 112 }}>Part No</th>
                  <th style={{ ...th, width: 220 }}>Part Name</th>
                  <th style={{ ...th, width: 72, textAlign: 'center' }}>Period</th>
                  <th style={{ ...th, textAlign: 'right', width: 90 }}>Min MAD (PCS)</th>
                  <th style={{ ...th, textAlign: 'right', width: 70 }}>PCS/Case</th>
                  <th style={{ ...th, textAlign: 'right', width: 88 }}>Max Case/Day</th>
                  <th style={{ ...th, textAlign: 'right', width: 92 }}>Total PCS/Day</th>
                  <th style={{ ...th, width: 104 }}>Part Status</th>
                  <th style={{ ...th, textAlign: 'right', width: 96 }}>Created By</th>
                  <th style={{ ...th, textAlign: 'right', width: 96 }}>Created Date</th>
                  <th style={{ ...th, textAlign: 'right', width: 96 }}>Changed By</th>
                  <th style={{ ...th, textAlign: 'right', width: 96 }}>Changed Date</th>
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
                {rows.map((p) => {
                  const badge = partStatusBadge(p.st);
                  const key = { p: p.p, per: p.per };
                  // audit columns are 'Right' justified (Item_Desc BD27-BD30)
                  const cell = { ...td, fontSize: 11.5, color: 'var(--color-neutral-700)', overflow: 'hidden', textOverflow: 'ellipsis', textAlign: 'right' } as const;
                  return (
                    <tr key={`${p.p}|${p.per}`} className="row-hover">
                      <td style={{ ...td, padding: '0 10px 0 16px' }}>
                        <span style={{ display: 'flex', gap: 4 }}>
                          <button className="btn btn-secondary" onClick={() => openFor(key, 'part')} style={{ fontSize: 12, padding: '4px 12px' }}>
                            Edit
                          </button>
                          <button className="btn btn-ghost" onClick={() => openFor(key, 'history')} title="Setting History" style={{ fontSize: 12, padding: '4px 10px' }}>
                            History
                          </button>
                        </span>
                      </td>
                      <td style={{ ...td, overflow: 'hidden', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{p.p}</td>
                      <td style={{ ...td, overflow: 'hidden', textOverflow: 'ellipsis' }} title={p.n}>{p.n}</td>
                      <td style={{ ...td, textAlign: 'center', fontVariantNumeric: 'tabular-nums' }}>{p.per}</td>
                      <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{p.minMad === '' ? '-' : fmtDec(p.minMad)}</td>
                      <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{fmt(p.pc)}</td>
                      <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{fmt(p.mc)}</td>
                      <td style={{ ...td, textAlign: 'right', fontVariantNumeric: 'tabular-nums', color: 'var(--color-neutral-700)' }}>{fmt(p.totalPcsDay)}</td>
                      <td style={{ ...td, overflow: 'hidden' }}>
                        <span style={{ display: 'inline-flex', alignItems: 'center', fontSize: 10.5, fontWeight: 700, padding: '2px 8px', borderRadius: 999, background: badge.bg, color: badge.fg }}>{badge.t}</span>
                      </td>
                      <td style={cell} title={p.createdBy ?? ''}>{p.createdBy ?? ''}</td>
                      <td style={{ ...cell, fontVariantNumeric: 'tabular-nums' }}>{fmtDateOnly(p.createdDt)}</td>
                      <td style={cell} title={p.changedBy ?? ''}>{p.changedBy ?? ''}</td>
                      <td style={{ ...cell, fontVariantNumeric: 'tabular-nums' }}>{fmtDateOnly(p.changedDt)}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <Pager total={partRows.length} page={page} pageSize={pageSize} onPage={setPage} onPageSize={setPageSize} />
        </div>
      </div>
    </>
  );
}
