import { useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react';
import type { BatchLine } from './data';
import { barsOf, printedAt, type CaseLabelView } from './xd10';
import { th } from './styles';

const TONES = {
  ok: { bg: 'var(--color-accent-2-200)', fg: 'var(--color-accent-2-800)' },
  warn: { bg: 'var(--color-warn-bg, #fff1cc)', fg: 'var(--color-warn-fg, #7a5300)' },
  neutral: { bg: 'var(--color-neutral-200)', fg: 'var(--color-neutral-800)' },
} as const;

export function Chip({ tone, children }: { tone: keyof typeof TONES; children: ReactNode }) {
  return <span style={{ display: 'inline-block', padding: '2px 9px', borderRadius: 999, fontSize: 11, fontWeight: 600, whiteSpace: 'nowrap', background: TONES[tone].bg, color: TONES[tone].fg }}>{children}</span>;
}

export function Modal({ title, children, actions, onClose, width = 420 }: { title: string; children: ReactNode; actions: ReactNode; onClose: () => void; width?: number }) {
  return (
    <div role="dialog" aria-modal="true" onKeyDown={(e) => e.key === 'Escape' && onClose()} style={{ position: 'fixed', inset: 0, zIndex: 110, background: 'rgba(33,33,33,.55)', display: 'grid', placeItems: 'center', padding: 36 }}>
      <div style={{ width, maxWidth: '100%', maxHeight: '100%', overflowY: 'auto', background: 'var(--color-neutral-100)', borderRadius: 10, boxShadow: 'var(--shadow-lg)', padding: '22px 24px 18px' }}>
        <h3 style={{ fontSize: 18, margin: '0 0 8px' }}>{title}</h3>
        <div style={{ fontSize: 13, color: 'var(--color-neutral-700)', margin: '0 0 18px' }}>{children}</div>
        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>{actions}</div>
      </div>
    </div>
  );
}

/** Message dialog of a Display_Message text: Error / Info with [OK], Confirm with [No] / [Yes]. */
export interface Dialog {
  kind: 'Error' | 'Info' | 'Confirm';
  text: string;
  onYes?: () => void;
}
export function MessageDialog({ dialog, onClose }: { dialog: Dialog; onClose: () => void }) {
  const title = dialog.kind === 'Confirm' ? 'Confirmation' : dialog.kind === 'Error' ? 'Error' : 'Information';
  return (
    <Modal title={title} onClose={onClose}
      actions={dialog.kind === 'Confirm' ? (
        <>
          <button className="btn btn-secondary" onClick={onClose}>No</button>
          <button className="btn btn-primary" onClick={() => { onClose(); dialog.onYes?.(); }}>Yes</button>
        </>
      ) : <button className="btn btn-primary" onClick={onClose}>OK</button>}>
      <span style={{ whiteSpace: 'pre-line', color: dialog.kind === 'Error' ? 'var(--color-danger, #b3261e)' : undefined }}>{dialog.text}</span>
    </Modal>
  );
}

/** TB_R_LOG_D lines of a batch run (Info neutral, Error in the danger colour). */
export function LogLines({ lines }: { lines: BatchLine[] }) {
  return (
    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
      <thead><tr><th style={{ ...th, width: 54 }}>No</th><th style={{ ...th, width: 60 }}>Type</th><th style={th}>Message</th></tr></thead>
      <tbody>
        {lines.map((l, i) => (
          <tr key={i} style={{ color: l.type === 'Error' ? 'var(--color-danger, #b3261e)' : undefined }}>
            <td style={{ padding: '4px 10px', fontFamily: 'var(--font-mono)' }}>{l.no}</td><td style={{ padding: '4px 10px' }}>{l.type}</td><td style={{ padding: '4px 10px' }}>{l.text}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Grid pager (Gen_Desc navigation matrix: all disabled without records; First / Prev disabled on the first page,
 * Next / Last on the last page; Go enabled when there is more than one page). */
export function Pager({ total, page, size, onPage, onSize }: { total: number; page: number; size: number; onPage: (n: number) => void; onSize: (n: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / size));
  const cur = Math.min(page, pages);
  const [go, setGo] = useState('');
  const none = total === 0;
  const btn: CSSProperties = { fontSize: 12, padding: '3px 11px' };
  const jump = () => go && onPage(Math.min(pages, Math.max(1, Number(go))));
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 13, padding: '9px 16px', borderTop: '1px solid var(--color-divider)', fontSize: 12 }}>
      <span style={{ color: 'var(--color-neutral-700)' }}>Showing Page {none ? 0 : cur} of {none ? 0 : pages} ({total} row(s))</span>
      <span style={{ marginLeft: 'auto', display: 'flex', gap: 3, alignItems: 'center' }}>
        <button className="btn btn-secondary" style={btn} disabled={none || cur <= 1} onClick={() => onPage(1)}>First</button>
        <button className="btn btn-secondary" style={btn} disabled={none || cur <= 1} onClick={() => onPage(cur - 1)}>Prev</button>
        <button className="btn btn-secondary" style={btn} disabled={none || cur >= pages} onClick={() => onPage(cur + 1)}>Next</button>
        <button className="btn btn-secondary" style={btn} disabled={none || cur >= pages} onClick={() => onPage(pages)}>Last</button>
        <input className="input" aria-label="Page" value={go} disabled={none || pages <= 1} onChange={(e) => setGo(e.target.value.replace(/[^0-9]/g, ''))} onKeyDown={(e) => e.key === 'Enter' && jump()} style={{ width: 54, minHeight: 28, fontSize: 12, padding: '2px 8px', marginLeft: 6 }} />
        <button className="btn btn-secondary" style={btn} disabled={none || pages <= 1 || !go} onClick={jump}>Go</button>
      </span>
      <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        Size
        <select className="input" value={size} onChange={(e) => onSize(Number(e.target.value))} style={{ width: 66, minHeight: 28, fontSize: 12, padding: '2px 8px' }}>
          {[10, 25, 50].map((n) => <option key={n} value={n}>{n}</option>)}
        </select>
      </span>
    </div>
  );
}

/** Dropdown with searching and multiple select (Rit, Submit ASN Status). */
export function MultiSelect({ options, value, onChange, placeholder = '-All-' }: { options: { value: string; label: string }[]; value: string[]; onChange: (v: string[]) => void; placeholder?: string }) {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState('');
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const off = (e: MouseEvent) => ref.current && !ref.current.contains(e.target as Node) && setOpen(false);
    document.addEventListener('mousedown', off);
    return () => document.removeEventListener('mousedown', off);
  }, [open]);
  const shown = options.filter((o) => o.label.toLowerCase().includes(q.trim().toLowerCase()));
  const label = value.length ? options.filter((o) => value.includes(o.value)).map((o) => o.label).join(', ') : placeholder;
  return (
    <div ref={ref} style={{ position: 'relative' }}>
      <button type="button" className="input" onClick={() => setOpen(!open)} aria-expanded={open}
        style={{ width: '100%', textAlign: 'left', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', color: value.length ? undefined : 'var(--color-neutral-600)', background: '#fff' }}>
        {label}
      </button>
      {open && (
        <div style={{ position: 'absolute', zIndex: 20, top: '100%', left: 0, minWidth: '100%', marginTop: 2, background: '#fff', border: '1px solid var(--color-neutral-400)', borderRadius: 4, boxShadow: 'var(--shadow-md)' }}>
          <div style={{ padding: 6, borderBottom: '1px solid var(--color-divider)' }}>
            <input className="input" autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search" style={{ minHeight: 28, fontSize: 12, padding: '2px 8px' }} />
          </div>
          <div style={{ maxHeight: 220, overflowY: 'auto', padding: 4 }}>
            {shown.length === 0 && <div style={{ padding: '6px 8px', fontSize: 12, color: 'var(--color-neutral-600)' }}>No option found</div>}
            {shown.map((o) => (
              <label key={o.value} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '5px 8px', fontSize: 12.5, cursor: 'pointer', whiteSpace: 'nowrap' }}>
                <input type="checkbox" checked={value.includes(o.value)} onChange={() => onChange(value.includes(o.value) ? value.filter((v) => v !== o.value) : [...value, o.value])} />
                {o.label}
              </label>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/** Saves a generated file in the browser. */
export function downloadFile(name: string, content: string, type: string): void {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  a.click();
  URL.revokeObjectURL(url);
}

/** Group header of a grid with two header rows (e.g. 'Cancel' / 'Replacement'). */
export const thGroup: CSSProperties = { ...th, textAlign: 'center', borderBottom: '1px solid var(--color-divider)' };

const esc = (v: string) => v.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);

/** [Download Case Label] (XD10 Operation_Desc Y95, Screen_Layout figure 7): the DR asks for a PDF barcode file; the browser
 * prints the label view (one label per distinct CASE_NO, one per page) so that the user saves it as PDF from the print
 * dialog. */
export function printCaseLabels(labels: CaseLabelView[]): void {
  const ts = printedAt();
  const html = labels.map((l) => `<div class="xdl"><div class="xdl-t">TMMIN - SP EXPORT</div><div class="xdl-r"><div class="xdl-bc">${barsOf(l.caseNo)
    .map(([w, g]) => `<span style="width:${w * 2}px;margin-right:${g * 2}px"></span>`).join('')}</div><div class="xdl-dock">${esc(l.dockCd)}</div></div>`
    + `<div class="xdl-no">${esc(l.caseNo)}</div><div class="xdl-pt">Printed Date &amp; Time:</div><div>${ts}</div></div>`).join('');
  document.getElementById('xd-label-print')?.remove();
  const root = document.createElement('div');
  root.id = 'xd-label-print';
  root.innerHTML = `<style>
#xd-label-print{display:none}
@media print{body *{visibility:hidden}#xd-label-print,#xd-label-print *{visibility:visible}#xd-label-print{display:block;position:absolute;left:0;top:0;width:100%}}
.xdl{font-family:Arial,sans-serif;color:#000;border:2px solid #000;width:520px;padding:28px 26px;margin:0 0 18px;page-break-after:always;background:#fff}
.xdl-t{font-size:28px;margin-bottom:14px}.xdl-r{display:flex;align-items:center;gap:28px}.xdl-bc{display:flex;height:78px}
.xdl-bc span{display:block;background:#000;height:100%;-webkit-print-color-adjust:exact;print-color-adjust:exact}.xdl-dock{font-size:64px;font-weight:700}
.xdl-no{font-size:22px;margin:16px 0 18px}.xdl-pt{font-weight:700;font-size:13px;margin-bottom:6px}
</style>${html}`;
  document.body.appendChild(root);
  const done = () => root.remove();
  window.addEventListener('afterprint', done, { once: true });
  window.print();
}
