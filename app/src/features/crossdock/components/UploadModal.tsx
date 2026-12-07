import { useEffect } from 'react';
import type { CrossdockState } from '../useCrossdockState';

/** Log viewer of an upload run (XD02 / XD03 in the browser): the file name, the log header 'Batch <id> - <status>'
 * (TB_R_LOG_H) and one line per Logging_Message (TB_R_LOG_D), Info in neutral colour, Error in the danger colour.
 * Close and Escape are disabled while the batch runs (the log is still being written). */
export function UploadModal({ state }: { state: CrossdockState }) {
  const { closeModal, upload } = state;
  const record = upload?.record;
  const lines = upload?.lines ?? [];
  const running = record?.status === 'RUNNING';
  const title = record?.target === 'mapping' ? 'Upload Mapping Destination' : 'Upload Part List';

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
      <div style={{ width: 760, maxHeight: '90vh', overflow: 'auto', background: 'var(--color-neutral-100)', borderRadius: 10, boxShadow: 'var(--shadow-lg)', padding: '24px 28px 22px' }}>
        <h3 id="upload-title" style={{ fontSize: 22, margin: '0 0 3px' }}>{title}</h3>
        <p style={{ fontSize: 12.5, color: 'var(--color-neutral-700)', margin: '0 0 6px' }}>
          File <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--color-text)' }}>{record?.fileName ?? ''}</span>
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
        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
          <button className="btn btn-secondary" onClick={closeModal} disabled={running} title={running ? 'The batch is still running' : 'Close the log'}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
