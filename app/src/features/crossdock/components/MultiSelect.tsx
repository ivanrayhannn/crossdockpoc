import { useEffect, useId, useMemo, useRef, useState } from 'react';

export interface MultiOption {
  value: string;
  label: string;
  /** Secondary text in the list (e.g. the Part Name under a Part No). */
  hint?: string;
}

interface Props {
  options: MultiOption[];
  value: string[];
  onChange: (v: string[]) => void;
  placeholder?: string;
  /** Type-to-filter box in the list ("dropdown with searching", Item_Desc B11). */
  searchable?: boolean;
  mono?: boolean;
  disabled?: boolean;
}

const CHIP: React.CSSProperties = { display: 'inline-flex', alignItems: 'center', gap: 4, padding: '1px 4px 1px 8px', borderRadius: 999, fontSize: 11.5, fontWeight: 600, background: 'var(--color-accent-200)', color: 'var(--color-accent-800)', maxWidth: '100%' };

/** Dropdown with multiple select: the selected values show as chips, the list has one checkbox per option. */
export function MultiSelect({ options, value, onChange, placeholder = 'All', searchable = false, mono = false, disabled = false }: Props) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const rootRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const listId = useId();

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter((o) => o.value.toLowerCase().includes(q) || o.label.toLowerCase().includes(q) || (o.hint ?? '').toLowerCase().includes(q));
  }, [options, query]);

  useEffect(() => {
    if (!open) return;
    searchRef.current?.focus();
    const onDown = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', onDown);
    return () => document.removeEventListener('mousedown', onDown);
  }, [open]);

  const toggle = (v: string) => onChange(value.includes(v) ? value.filter((x) => x !== v) : [...value, v]);
  const labelOf = (v: string) => options.find((o) => o.value === v)?.label ?? v;
  const font = mono ? { fontFamily: 'var(--font-mono)', fontSize: 12 } : {};

  return (
    <div ref={rootRef} style={{ position: 'relative' }} onKeyDown={(e) => e.key === 'Escape' && open && (e.stopPropagation(), setOpen(false))}>
      <div
        className="input"
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-disabled={disabled}
        tabIndex={disabled ? -1 : 0}
        onClick={() => !disabled && setOpen((o) => !o)}
        onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && !disabled && (e.preventDefault(), setOpen((o) => !o))}
        style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 4, padding: '4px 30px 4px 8px', minHeight: 36, cursor: disabled ? 'not-allowed' : 'pointer', background: disabled ? 'var(--color-neutral-200)' : undefined }}
      >
        {value.length === 0 && <span style={{ color: 'var(--color-neutral-500)', fontSize: 13, paddingLeft: 4 }}>{placeholder}</span>}
        {value.map((v) => (
          <span key={v} style={{ ...CHIP, ...font }} title={labelOf(v)}>
            <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{labelOf(v)}</span>
            {!disabled && (
              <button
                type="button"
                aria-label={`Remove ${labelOf(v)}`}
                onClick={(e) => {
                  e.stopPropagation();
                  toggle(v);
                }}
                style={{ border: 0, background: 'transparent', cursor: 'pointer', padding: 2, display: 'grid', placeItems: 'center', color: 'inherit' }}
              >
                <svg width="9" height="9" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.5" strokeLinecap="round">
                  <line x1="5" y1="5" x2="19" y2="19" />
                  <line x1="19" y1="5" x2="5" y2="19" />
                </svg>
              </button>
            )}
          </span>
        ))}
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" style={{ position: 'absolute', right: 11, top: 12, pointerEvents: 'none', color: 'var(--color-neutral-600)' }}>
          <polyline points="6 9 12 15 18 9" />
        </svg>
      </div>

      {open && (
        <div style={{ position: 'absolute', zIndex: 10, top: '100%', left: 0, right: 0, marginTop: 2, background: '#fff', border: '1px solid var(--color-neutral-400)', borderRadius: 4, boxShadow: 'var(--shadow-md)', minWidth: 220 }}>
          {searchable && (
            <div style={{ padding: 6, borderBottom: '1px solid var(--color-divider)' }}>
              <input ref={searchRef} className="input" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search" style={{ minHeight: 28, fontSize: 12, padding: '2px 8px' }} />
            </div>
          )}
          <ul id={listId} role="listbox" aria-multiselectable="true" style={{ margin: 0, padding: 4, listStyle: 'none', maxHeight: 220, overflowY: 'auto' }}>
            {filtered.length === 0 && <li style={{ padding: '8px 10px', fontSize: 12, color: 'var(--color-neutral-600)' }}>No option found</li>}
            {filtered.map((o) => {
              const on = value.includes(o.value);
              return (
                <li key={o.value} role="option" aria-selected={on} onClick={() => toggle(o.value)} className="row-hover" style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '5px 8px', borderRadius: 3, cursor: 'pointer' }}>
                  <input type="checkbox" readOnly checked={on} tabIndex={-1} style={{ margin: 0, pointerEvents: 'none' }} />
                  <span style={{ display: 'flex', flexDirection: 'column', minWidth: 0 }}>
                    <span style={{ fontSize: 12.5, fontWeight: on ? 700 : 400, ...font }}>{o.label}</span>
                    {o.hint && <span style={{ fontSize: 11, color: 'var(--color-neutral-600)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{o.hint}</span>}
                  </span>
                </li>
              );
            })}
          </ul>
          {value.length > 0 && (
            <div style={{ padding: 6, borderTop: '1px solid var(--color-divider)', display: 'flex' }}>
              <button type="button" className="btn btn-ghost" onClick={() => onChange([])} style={{ fontSize: 12, padding: '2px 6px', marginLeft: 'auto' }}>
                Clear selection
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
