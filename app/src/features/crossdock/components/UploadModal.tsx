import { useEffect } from 'react';
import { fmtDec, partStatusLabel } from '../../../lib/format';
import type { CrossdockState } from '../useCrossdockState';

/** Log viewer of an upload run (XD02 / XD03 in the browser) or of a [Calc DAD] run (XD04 + XD05, with the
 * TB_R_PART_MAD_RESULT rows under the log): the file name, the log header 'Batch <id> - <status>'
 * (TB_R_LOG_H) and one line per Logging_Message (TB_R_LOG_D), Info in neutral colour, Error in the danger colour.
 * Close and Escape are disabled while the batch runs (the log is still being written). */
export function UploadModal({ state }: { state: CrossdockState }) {
  const { closeModal, upload, calcResults } = state;
  const record = upload?.record;
  const lines = upload?.lines ?? [];
  const running = record?.status === 'RUNNING';
  const calc = record?.target === 'calc';
  const sync = record?.target === 'sync';
  const title = calc ? 'Calc DAD (XD04 + XD05)' : sync ? record?.fn ?? '' : record?.target === 'mapping' ? 'Upload Mapping Destination' : 'Upload Part List';

  // Escape closes the dialog wherever the focus is, once the batch has ended.
  useEffect(() => {
    if (running) return;
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && closeModal();
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [closeModal, running]);

  const statusColor = record?.status === 'SUCCESS' ? 'var(--color-accent-2-500)' : record?.status === 'ERROR' ? 'var(--color-danger)' : 'var(--color-neutral-700)';

  return (
    <div role="dialog" aria-modal="true" aria-labelledby="upload-title" style={{ position: 'fixed', inset: 0, zIndex: 100, background: 'rgba(33,33,33,.55)', display: 'grid', placeItems: 'center', padding: 36 }}>
      <div style={{ width: calc ? 980 : 760, maxHeight: '90vh', overflow: 'auto', background: 'var(--color-neutral-100)', borderRadius: 10, boxShadow: 'var(--shadow-lg)', padding: '24px 28px 22px' }}>
        <h3 id="upload-title" style={{ fontSize: 22, margin: '0 0 3px' }}>{title}</h3>
        <p style={{ fontSize: 12.5, color: 'var(--color-neutral-700)', margin: '0 0 6px' }}>
          {calc ? (
            'Actual Demand Summary Sync, then DAD Volume Calculation of the current period; the part status and destinations are written to period N+1.'
          ) : sync ? (
            'CDX_SYNC_PARENT: XD07 (AP POLE) first, XD06 (GTOPAS) only after XD07 success when the run has GTOPAS rows. Answer of the robots simulated.'
          ) : (
            <>
              File <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--color-text)' }}>{record?.fileName ?? ''}</span>
            </>
          )}
        </p>
        {record && (
          <p style={{ fontSize: 12.5, margin: '0 0 14px', display: 'flex', gap: 14, flexWrap: 'wrap', color: 'var(--color-neutral-700)' }}>
            <span>
              Batch <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--color-text)' }}>{record.batchId}</span> - <span style={{ fontWeight: 700, color: statusColor }}>{record.status}</span>
            </span>
            <span>Start {record.startedAt}</span>
            <span>End {record.endedAt ?? '—'}</span>
          </p>
        )}
        <div style={{ padding: '11px 14px', borderRadius: 8, background: 'var(--color-surface)', marginBottom: 15, fontFamily: 'var(--font-mono)', fontSize: 11.5, display: 'flex', flexDirection: 'column', gap: 3, minHeight: 60 }}>
          {lines.length === 0 && <span style={{ color: 'var(--color-neutral-600)' }}>{running ? 'Starting the batch…' : 'No log line.'}</span>}
          {lines.map((l, i) => (
            <div key={i} style={{ display: 'flex', gap: 10, color: l.type === 'Error' ? 'var(--color-danger)' : 'var(--color-neutral-800)' }}>
              <span style={{ flex: 'none', width: 42, fontWeight: 700 }}>{l.type}</span>
              <span style={{ flex: 'none', width: 30, color: 'var(--color-neutral-600)' }}>{l.no}</span>
              <span>{l.text}</span>
            </div>
          ))}
          {running && lines.length > 0 && <span style={{ color: 'var(--color-neutral-600)' }}>…</span>}
        </div>
        {calc && record?.status === 'SUCCESS' && calcResults.length > 0 && <CalcResultTable state={state} />}
        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
          <button className="btn btn-secondary" onClick={closeModal} disabled={running} title={running ? 'The batch is still running' : 'Close the log'}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

const th: React.CSSProperties = { textAlign: 'right', padding: '6px 8px', fontSize: 9.5, letterSpacing: '.05em', textTransform: 'uppercase', color: 'var(--color-neutral-700)', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-neutral-400)', whiteSpace: 'nowrap', position: 'sticky', top: 0 };
const td: React.CSSProperties = { padding: '5px 8px', borderBottom: '1px solid var(--color-divider)', fontSize: 12, whiteSpace: 'nowrap', textAlign: 'right', fontVariantNumeric: 'tabular-nums' };
const n2 = (v: number) => fmtDec(Math.round(v * 100) / 100);

/** TB_R_PART_MAD_RESULT of the run with the MAD per month and the N+1 destination split (CASE_DAY per destination). */
function CalcResultTable({ state }: { state: CrossdockState }) {
  const rows = state.calcResults;
  const months = rows[0]?.months.map((m) => m.ym) ?? [];
  return (
    <div style={{ marginBottom: 15 }}>
      <div style={{ fontSize: 12.5, fontWeight: 600, margin: '0 0 6px' }}>
        TB_R_PART_MAD_RESULT <span style={{ fontWeight: 400, color: 'var(--color-neutral-700)' }}>period {rows[0]?.row.PERIOD}, months {rows[0]?.row.MONTH_FROM} to {rows[0]?.row.MONTH_TO}, AVG_MAD = AVG(MAD) of the demand rows, Active when AVG_MAD &gt;= MIN_MAD</span>
      </div>
      <div style={{ border: '1px solid var(--color-divider)', borderRadius: 8, overflow: 'auto', maxHeight: 300 }}>
        <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0 }}>
          <thead>
            <tr>
              <th style={{ ...th, textAlign: 'left' }}>Part No</th>
              {months.map((m) => <th key={m} style={th}>MAD {m}</th>)}
              <th style={th}>Total MAD</th>
              <th style={th}>AVG MAD</th>
              <th style={th}>Min MAD</th>
              <th style={{ ...th, textAlign: 'left' }}>Status N to N+1</th>
              <th style={{ ...th, textAlign: 'left' }}>Case/Day per destination (N+1)</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ row, months: ms, dests }) => (
              <tr key={row.PART_NO} className="row-hover">
                <td style={{ ...td, textAlign: 'left', fontFamily: 'var(--font-mono)' }}>{row.PART_NO}</td>
                {ms.map((m) => <td key={m.ym} style={td}>{n2(m.mad)}</td>)}
                <td style={td}>{n2(row.TOTAL_MAD)}</td>
                <td style={{ ...td, fontWeight: 600 }}>{n2(row.AVG_MAD)}</td>
                <td style={td}>{n2(row.MIN_MAD)}</td>
                <td style={{ ...td, textAlign: 'left', color: row.NEW_STATUS === '2' ? 'var(--color-accent-2-800)' : 'var(--color-neutral-700)' }}>
                  {partStatusLabel(row.OLD_STATUS)} &rarr; <b>{partStatusLabel(row.NEW_STATUS)}</b>
                </td>
                <td style={{ ...td, textAlign: 'left', fontFamily: 'var(--font-mono)', fontSize: 11.5 }}>
                  {dests.length ? dests.map((d) => `${d.destCode} ${n2(Number(d.caseDay))}`).join(' · ') : '-'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
