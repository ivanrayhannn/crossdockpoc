import { histDate } from '../history';
import { MSG, type CrossdockState } from '../useCrossdockState';

const th: React.CSSProperties = { textAlign: 'left', padding: '7px 10px', fontSize: 9.5, letterSpacing: '.06em', textTransform: 'uppercase', color: 'var(--color-neutral-700)', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-neutral-400)', whiteSpace: 'nowrap' };
const td: React.CSSProperties = { padding: '6px 10px', borderBottom: '1px solid var(--color-divider)', fontSize: 12.5, whiteSpace: 'nowrap' };

/** "Setting History" of a part: the latest TB_H_PART_CANDIDATE row of each field (Validation_PL D88-E96). */
export function HistoryModal({ state }: { state: CrossdockState }) {
  const { form: f, confirmLeave, histOf } = state;
  if (!f) return null;
  const hist = histOf(f.p);

  return (
    <div style={{ position: 'fixed', inset: 0, zIndex: 100, background: 'rgba(33,33,33,.55)', display: 'grid', placeItems: 'center', padding: 40 }}>
      <div style={{ width: 860, maxHeight: '86vh', overflow: 'auto', background: 'var(--color-neutral-100)', borderRadius: 10, boxShadow: 'var(--shadow-lg)', padding: '24px 28px 22px' }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 13, marginBottom: 18 }}>
          <div>
            <h3 style={{ fontSize: 22, margin: '0 0 2px' }}>Setting History</h3>
            <div style={{ fontSize: 12.5, color: 'var(--color-neutral-700)' }}>
              Part No <span style={{ fontFamily: 'var(--font-mono)', fontWeight: 600, color: 'var(--color-text)' }}>{f.p}</span>
            </div>
          </div>
          <button
            onClick={confirmLeave}
            title="Close"
            style={{ marginLeft: 'auto', cursor: 'pointer', border: 0, background: 'var(--color-neutral-200)', width: 32, height: 32, borderRadius: 999, display: 'grid', placeItems: 'center' }}
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round">
              <line x1="5" y1="5" x2="19" y2="19" />
              <line x1="19" y1="5" x2="5" y2="19" />
            </svg>
          </button>
        </div>

        <div style={{ border: '1px solid var(--color-divider)', borderRadius: 8, overflow: 'auto', marginBottom: 16 }}>
          <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0 }}>
            <thead>
              <tr>
                <th style={th}>Field Name</th>
                <th style={th}>Event Type</th>
                <th style={th}>Source</th>
                <th style={th}>Value Before</th>
                <th style={th}>Value After</th>
                <th style={th}>Created By</th>
                <th style={th}>Created Date</th>
              </tr>
            </thead>
            <tbody>
              {hist.length === 0 && (
                <tr>
                  <td colSpan={7} style={{ ...td, textAlign: 'center', color: 'var(--color-neutral-700)', padding: '18px 10px' }}>{MSG.noData}</td>
                </tr>
              )}
              {hist.map((h, i) => (
                <tr key={i} className="row-hover">
                  <td style={td}>{h.fieldName}</td>
                  <td style={td}>{h.eventType}</td>
                  <td style={td}>{h.source}</td>
                  <td style={{ ...td, color: 'var(--color-neutral-600)' }}>{h.oldValue ?? ''}</td>
                  <td style={{ ...td, fontWeight: 600 }}>{h.newValue}</td>
                  <td style={td}>{h.createdBy}</td>
                  <td style={{ ...td, fontVariantNumeric: 'tabular-nums' }}>{histDate(h)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
          <button className="btn btn-primary" onClick={confirmLeave}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
