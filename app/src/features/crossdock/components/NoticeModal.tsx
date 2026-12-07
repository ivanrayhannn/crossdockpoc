import { useEffect, useRef } from 'react';
import type { Notice } from '../../../types';

/** Pop-up message of the screen (Display_Message): Info / Error with [OK], Confirm with [Yes] / [No]. */
export function NoticeModal({ notice, onClose, onYes }: { notice: Notice; onClose: () => void; onYes: () => void }) {
  const okRef = useRef<HTMLButtonElement>(null);
  useEffect(() => okRef.current?.focus(), []);
  const color = notice.type === 'Error' ? 'var(--color-danger)' : notice.type === 'Confirm' ? 'var(--color-accent-800)' : 'var(--color-accent-2-800)';
  const bg = notice.type === 'Error' ? 'var(--color-danger-bg)' : notice.type === 'Confirm' ? 'var(--color-accent-200)' : 'var(--color-accent-2-200)';

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="notice-title"
      onKeyDown={(e) => e.key === 'Escape' && onClose()}
      style={{ position: 'fixed', inset: 0, zIndex: 110, background: 'rgba(33,33,33,.55)', display: 'grid', placeItems: 'center', padding: 36 }}
    >
      <div style={{ width: 420, background: 'var(--color-neutral-100)', borderRadius: 10, boxShadow: 'var(--shadow-lg)', padding: '26px 28px 20px', textAlign: 'center' }}>
        <span style={{ width: 52, height: 52, borderRadius: 999, margin: '0 auto 14px', display: 'grid', placeItems: 'center', background: bg, color, fontSize: 22, fontWeight: 700 }}>
          {notice.type === 'Error' ? '!' : notice.type === 'Confirm' ? '?' : (
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="5 12.5 10 17.5 19 7.5" />
            </svg>
          )}
        </span>
        <h3 id="notice-title" style={{ fontSize: 17, margin: '0 0 6px' }}>
          {notice.type === 'Error' ? 'Error' : notice.type === 'Confirm' ? 'Confirmation' : 'Information'}
        </h3>
        <p style={{ fontSize: 13, color: 'var(--color-neutral-700)', margin: '0 0 18px', wordBreak: 'break-word' }}>{notice.text}</p>
        <div style={{ display: 'flex', justifyContent: 'center', gap: 8 }}>
          {notice.type === 'Confirm' ? (
            <>
              <button className="btn btn-secondary" onClick={onClose} style={{ minWidth: 80 }}>
                No
              </button>
              <button ref={okRef} className="btn btn-primary" onClick={onYes} style={{ minWidth: 80 }}>
                Yes
              </button>
            </>
          ) : (
            <button ref={okRef} className="btn btn-primary" onClick={onClose} style={{ minWidth: 96 }}>
              OK
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
