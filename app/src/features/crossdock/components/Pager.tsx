import { useState } from 'react';

interface PagerProps {
  total: number;
  page: number;
  pageSize: number;
  onPage: (n: number) => void;
  onPageSize: (n: number) => void;
}

const PAGE_SIZE_OPTIONS = [25, 50, 100];

/** First / Prev / Next / Last / Go of a grid (Gen_Desc "Navigation Buttons Control"); all disabled when the grid is empty. */
export function Pager({ total, page, pageSize, onPage, onPageSize }: PagerProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const cur = Math.min(page, totalPages);
  const [go, setGo] = useState('');
  const empty = total === 0;
  // Gen_Desc AV38-AX54: everything disabled when there is no record or a single page; Go clamps to [1, totalPages].
  const single = empty || totalPages <= 1;
  const start = empty ? 0 : (cur - 1) * pageSize + 1;
  const btn: React.CSSProperties = { fontSize: 12, padding: '3px 11px' };
  const goTo = () => {
    const n = Number(go);
    if (!go || single) return;
    onPage(Math.min(totalPages, Math.max(1, n)));
  };
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 13, padding: '9px 16px', borderTop: '1px solid var(--color-divider)', fontSize: 12 }}>
      <span style={{ color: 'var(--color-neutral-700)' }}>Rows per page</span>
      <select className="input" value={pageSize} onChange={(e) => onPageSize(Number(e.target.value))} disabled={empty} style={{ width: 72, minHeight: 28, fontSize: 12, padding: '2px 10px' }}>
        {PAGE_SIZE_OPTIONS.map((n) => (
          <option key={n} value={n}>
            {n}
          </option>
        ))}
      </select>
      <span style={{ marginLeft: 'auto', color: 'var(--color-neutral-700)', fontVariantNumeric: 'tabular-nums' }}>
        {start}–{Math.min(cur * pageSize, total)} of {total} · page {empty ? 0 : cur}/{empty ? 0 : totalPages}
      </span>
      <span style={{ display: 'flex', gap: 3, alignItems: 'center' }}>
        <button className="btn btn-secondary" onClick={() => onPage(1)} disabled={empty || cur <= 1} style={btn}>First</button>
        <button className="btn btn-secondary" onClick={() => onPage(Math.max(1, cur - 1))} disabled={empty || cur <= 1} style={btn}>Prev</button>
        <button className="btn btn-secondary" onClick={() => onPage(Math.min(totalPages, cur + 1))} disabled={empty || cur >= totalPages} style={btn}>Next</button>
        <button className="btn btn-secondary" onClick={() => onPage(totalPages)} disabled={empty || cur >= totalPages} style={btn}>Last</button>
        <input className="input" value={go} onChange={(e) => setGo(e.target.value.replace(/[^0-9]/g, ''))} onKeyDown={(e) => e.key === 'Enter' && goTo()} disabled={single} placeholder="Page" style={{ width: 58, minHeight: 28, fontSize: 12, padding: '2px 8px', marginLeft: 6 }} />
        <button className="btn btn-secondary" onClick={goTo} disabled={single || !go} style={btn}>Go</button>
      </span>
    </div>
  );
}
