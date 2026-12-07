import { useEffect, useMemo } from 'react';
import { CUR_PER, DESTINATION_MASTER, destName, ORDER_TYPES } from '../../../data/seed';
import { fmt, num, periodToMonthInput, roundUp } from '../../../lib/format';
import type { CrossdockState } from '../useCrossdockState';
import { PartNoCombobox } from './PartNoCombobox';
import { SearchSelect } from './SearchSelect';

const LOCKED: React.CSSProperties = { background: 'var(--color-neutral-200)' };
const MONO: React.CSSProperties = { fontFamily: 'var(--font-mono)', fontSize: 12 };
const INPUT_BG = 'var(--color-neutral-100)';

/** Order Type options: TB_M_SYSTEM XDOCK_ORDER_TYPE values (Validation_MD E55). */
const ORDER_TYPE_OPTIONS = ORDER_TYPES.map((o) => ({ value: o, label: o }));

/** Mapping Destination Add / Edit form (Screen_Layout figure 11; Validation_MD B21-B33 add, B50-B62 edit).
 * Add also keys in the Part No (Data_Map B124 / B127: Part No and PCS/Case of the candidate part of period N). */
export function DestModal({ state }: { state: CrossdockState }) {
  const { destForm, parts, notice, selectDestPart, patchDest, saveDestRow, confirmLeave } = state;

  // Escape = Cancel / [x]: the same confirmation (Operation_Desc Y268-Y270); ignored while a pop-up message is open.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && !notice && confirmLeave();
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [notice, confirmLeave]);

  // Add: the TB_M_PART_CANDIDATE rows of period N (Validation_MD E25 Period = N).
  const partOptions = useMemo(() => parts.filter((p) => p.per === CUR_PER).map((p) => ({ no: p.p, name: p.n })).sort((a, b) => a.no.localeCompare(b.no)), [parts]);
  const destOptions = useMemo(() => DESTINATION_MASTER.map((d) => ({ no: d.DESTINATION_CD, name: d.DESTINATION_NAME_ENG })), []);

  if (!destForm) return null;
  const { key, row, isEdit } = destForm;
  const part = parts.find((p) => p.p === key.p && p.per === key.per);
  const pc = part ? num(part.pc) : 0;
  const total = part?.totalPcsDay ?? 0;
  // Preview with the save rule: a non-integer Case/Day counts as 0 (num) and is refused by [Save].
  const caseDay = num(row.caseDay);
  // Pcs/Day = PCS_CASE * Param.CaseDay; Percentage = ROUNDUP(PcsDay / TOTAL_PCS_DAY * 100) (Validation_MD E28 / E29).
  const pcsDay = pc * caseDay;
  const percentage = total ? roundUp((pcsDay / total) * 100) : 0;

  return (
    <div role="dialog" aria-modal="true" style={{ position: 'fixed', inset: 0, zIndex: 100, background: 'rgba(33,33,33,.55)', display: 'grid', placeItems: 'center', padding: 36 }}>
      <div style={{ width: 560, maxHeight: '90vh', overflow: 'auto', background: 'var(--color-neutral-100)', borderRadius: 10, boxShadow: 'var(--shadow-lg)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '15px 20px 11px', borderBottom: '1px solid var(--color-divider)' }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <h3 style={{ fontSize: 17, margin: 0 }}>{isEdit ? 'Edit Mapping Destination' : 'Add Mapping Destination'}</h3>
          </div>
          <button onClick={confirmLeave} title="Close" style={{ flex: 'none', cursor: 'pointer', border: 0, background: 'var(--color-neutral-200)', width: 26, height: 26, borderRadius: 999, display: 'grid', placeItems: 'center' }}>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round">
              <line x1="5" y1="5" x2="19" y2="19" />
              <line x1="19" y1="5" x2="5" y2="19" />
            </svg>
          </button>
        </div>

        <div style={{ padding: '15px 20px 8px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
          {/* Part of the mapping: picked on Add (period N), fixed on Edit */}
          <div className="field">
            <label>Part No *</label>
            {isEdit ? (
              <input className="input" value={key.p} disabled style={{ ...LOCKED, ...MONO }} />
            ) : (
              <PartNoCombobox value={key.p} options={partOptions} background={INPUT_BG} placeholder="Select Part No" onSelect={(opt) => selectDestPart(opt ? opt.no : '')} />
            )}
          </div>
          <div className="field">
            <label>Part Name</label>
            <input className="input" value={part?.n ?? ''} disabled placeholder="From the part candidate" style={LOCKED} />
          </div>
          <div className="field">
            <label>PCS/Case</label>
            <input className="input" value={part ? fmt(part.pc) : ''} disabled style={{ ...LOCKED, textAlign: 'right' }} />
          </div>
          <div className="field">
            <label>Period *</label>
            <input className="input" type="month" value={periodToMonthInput(key.per)} disabled title="A mapping is always registered for the current period (N)" style={LOCKED} />
          </div>

          <div className="field">
            <label>Destination Code *</label>
            {isEdit ? (
              <input className="input" value={row.destCode} disabled style={{ ...LOCKED, ...MONO }} />
            ) : (
              <PartNoCombobox value={row.destCode} options={destOptions} background={INPUT_BG} placeholder="Select Destination Code" emptyText="Destination not found" onSelect={(opt) => patchDest((d) => { d.destCode = opt ? opt.no : ''; })} />
            )}
          </div>
          <div className="field">
            <label>Destination Name</label>
            <input className="input" value={destName(row.destCode)} disabled placeholder="From TB_M_H0125_DESTINATION" style={LOCKED} />
          </div>
          <div className="field">
            <label>Order Type *</label>
            <SearchSelect value={row.orderType} options={ORDER_TYPE_OPTIONS} onChange={(v) => patchDest((d) => { d.orderType = v; })} background={INPUT_BG} placeholder="Select Order Type" mono />
          </div>
          <div className="field">
            <label>Case/Day *</label>
            <input className="input" type="number" min={0} step={1} value={String(row.caseDay)} onChange={(e) => patchDest((d) => { d.caseDay = e.target.value; })} placeholder="0" style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums', background: INPUT_BG }} />
          </div>
          <div className="field">
            <label>Pcs/Day</label>
            <input className="input" value={fmt(pcsDay)} disabled title="PCS/Case * Case/Day" style={{ ...LOCKED, textAlign: 'right' }} />
          </div>
          <div className="field">
            <label>Percentage (%)</label>
            <input className="input" value={String(percentage)} disabled title="ROUNDUP(Pcs/Day / Total PCS/Day * 100)" style={{ ...LOCKED, textAlign: 'right' }} />
          </div>

          {/* Audit fields, disabled on Add (empty, Validation_MD B30-B33) and on Edit (B59-B62) */}
          <div className="field">
            <label>Created By</label>
            <input className="input" value={row.createdBy} disabled style={LOCKED} />
          </div>
          <div className="field">
            <label>Created Date</label>
            <input className="input" value={row.createdDt} disabled style={LOCKED} />
          </div>
          <div className="field">
            <label>Changed By</label>
            <input className="input" value={row.changedBy ?? ''} disabled style={LOCKED} />
          </div>
          <div className="field">
            <label>Changed Date</label>
            <input className="input" value={row.changedDt ?? ''} disabled style={LOCKED} />
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '11px 20px 15px', borderTop: '1px solid var(--color-divider)', background: 'var(--color-surface)' }}>
          <span style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
            <button className="btn btn-secondary" onClick={confirmLeave}>
              Cancel
            </button>
            <button className="btn btn-primary" onClick={saveDestRow}>
              Save
            </button>
          </span>
        </div>
      </div>
    </div>
  );
}
