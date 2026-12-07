import { useEffect, useId, useMemo, useRef, useState } from 'react';

export interface SelectOption {
  value: string;
  label: string;
}

interface Props {
  value: string;
  options: SelectOption[];
  onChange: (value: string) => void;
  disabled?: boolean;
  background?: string;
  placeholder?: string;
  mono?: boolean;
  emptyText?: string;
}

/** "Dropdown with searching", single select (Validation_PL C50, Validation_MD C26 / C55): the input shows the label of the
 * picked value; typing filters the list; a pick calls onChange with the value. */
export function SearchSelect({ value, options, onChange, disabled = false, background, placeholder = 'Select', mono = false, emptyText = 'No option found' }: Props) {
  const selected = useMemo(() => options.find((o) => o.value === value)?.label ?? value, [options, value]);
  const [query, setQuery] = useState(selected);
  const [open, setOpen] = useState(false);
  const [hi, setHi] = useState(0);
  const rootRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLUListElement>(null);
  const listId = useId();

  // keep the text in step with a value set from outside (state adjusted during render, no effect)
  const [prevSelected, setPrevSelected] = useState(selected);
  if (selected !== prevSelected) {
    setPrevSelected(selected);
    if (!open) setQuery(selected);
  }

  // Right after a pick the input equals the selection: show the whole list then, narrow down once the user types.
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q || query === selected) return options;
    return options.filter((o) => o.value.toLowerCase().includes(q) || o.label.toLowerCase().includes(q));
  }, [options, query, selected]);

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
        setQuery(selected);
      }
    };
    document.addEventListener('mousedown', onDown);
    return () => document.removeEventListener('mousedown', onDown);
  }, [open, selected]);

  useEffect(() => {
    if (open) listRef.current?.children[hi]?.scrollIntoView({ block: 'nearest' });
  }, [open, hi]);

  const pick = (opt: SelectOption) => {
    onChange(opt.value);
    setQuery(opt.label);
    setOpen(false);
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      if (!open) setOpen(true);
      else setHi((h) => Math.min(h + 1, filtered.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setHi((h) => Math.max(h - 1, 0));
    } else if (e.key === 'Enter') {
      if (open && filtered[hi]) {
        e.preventDefault();
        pick(filtered[hi]);
      }
    } else if (e.key === 'Escape' && open) {
      e.stopPropagation();
      setOpen(false);
      setQuery(selected);
    }
  };

  const font = mono ? { fontFamily: 'var(--font-mono)', fontSize: 12 } : {};

  return (
    <div ref={rootRef} style={{ position: 'relative' }}>
      <input
        className="input"
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={open && filtered[hi] ? `${listId}-${hi}` : undefined}
        autoComplete="off"
        value={query}
        disabled={disabled}
        placeholder={placeholder}
        onChange={(e) => {
          setQuery(e.target.value);
          setHi(0);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onClick={() => setOpen(true)}
        onKeyDown={onKeyDown}
        style={{ ...font, background, paddingRight: 30 }}
      />
      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" style={{ position: 'absolute', right: 11, top: 12, pointerEvents: 'none', color: 'var(--color-neutral-600)' }}>
        <polyline points="6 9 12 15 18 9" />
      </svg>

      {open && !disabled && (
        <ul
          ref={listRef}
          id={listId}
          role="listbox"
          style={{ position: 'absolute', zIndex: 10, top: '100%', left: 0, right: 0, marginTop: 2, padding: 4, listStyle: 'none', maxHeight: 200, overflowY: 'auto', background: '#fff', border: '1px solid var(--color-neutral-400)', borderRadius: 4, boxShadow: 'var(--shadow-md)' }}
        >
          {filtered.length === 0 && <li style={{ padding: '8px 10px', fontSize: 12, color: 'var(--color-neutral-600)' }}>{emptyText}</li>}
          {filtered.map((o, i) => (
            <li
              key={o.value}
              id={`${listId}-${i}`}
              role="option"
              aria-selected={o.value === value}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => pick(o)}
              onMouseEnter={() => setHi(i)}
              style={{ padding: '6px 10px', borderRadius: 3, cursor: 'pointer', fontSize: 12.5, ...font, background: i === hi ? 'var(--color-accent-200)' : 'transparent', fontWeight: o.value === value ? 700 : 400 }}
            >
              {o.label}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
