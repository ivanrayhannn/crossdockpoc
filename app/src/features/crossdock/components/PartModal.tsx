import { validMasterParts } from '../../../data/seed';
import { fmt, num, partStatusLabel, periodToMonthInput } from '../../../lib/format';
import { PART_STATUS, type PartStatus } from '../../../types';
import type { CrossdockState } from '../useCrossdockState';
import { PartNoCombobox } from './PartNoCombobox';
import { SearchSelect } from './SearchSelect';

/** Part Status options of the Edit form: TB_M_SYSTEM XDOCK_PART_STATUS as 'code - value' (Validation_PL E50). */
const STATUS_OPTIONS = PART_STATUS.map((s) => ({ value: s.cd, label: `${s.cd} - ${s.value}` }));

const LOCKED: React.CSSProperties = { background: 'var(--color-neutral-200)' };

/** Part Add / Edit form (Validation_PL B2-B10 add, B49-B57 edit). */
export function PartModal({ state }: { state: CrossdockState }) {
  const { form: f, editKey, parts, patch, selectMasterPart, confirmLeave, commit } = state;
  if (!f) return null;

  const isEdit = !!editKey;
  const pc = num(f.pc);
  const mc = num(f.mc);
  const inputBg = 'var(--color-neutral-100)';
  // Total Pcs/Day = PCS/Case * Max Case/Day (Validation_PL E10 / E57, disabled).
  const totalPcsDay = pc && mc ? fmt(pc * mc) : '0';
  const numStyle: React.CSSProperties = { textAlign: 'right', fontVariantNumeric: 'tabular-nums', background: inputBg };

  // Add: master parts valid today that are not candidates yet (Validation_PL E4). Part Name = LEFT(PART_NAME, 40).
  const candidates = new Set(parts.map((p) => p.p));
  const options = validMasterParts().filter((m) => !candidates.has(m.PART_NO) || m.PART_NO === f.p).map((m) => ({ no: m.PART_NO, name: m.PART_NAME.slice(0, 40) }));

  return (
    <div style={{ position: 'fixed', inset: 0, zIndex: 100, background: 'rgba(33,33,33,.55)', display: 'grid', placeItems: 'center', padding: 36 }}>
      <div style={{ width: 520, maxHeight: '90vh', overflow: 'auto', background: 'var(--color-neutral-100)', borderRadius: 10, boxShadow: 'var(--shadow-lg)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, padding: '15px 20px 11px', borderBottom: '1px solid var(--color-divider)' }}>
          <div style={{ flex: 1, minWidth: 0 }}>
            <h3 style={{ fontSize: 17, margin: '0 0 2px' }}>{isEdit ? 'Edit Part Candidate Crossdock' : 'Add Part Candidate Crossdock'}</h3>
          </div>
          <button onClick={confirmLeave} title="Close" style={{ flex: 'none', cursor: 'pointer', border: 0, background: 'var(--color-neutral-200)', width: 26, height: 26, borderRadius: 999, display: 'grid', placeItems: 'center' }}>
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round">
              <line x1="5" y1="5" x2="19" y2="19" />
              <line x1="19" y1="5" x2="5" y2="19" />
            </svg>
          </button>
        </div>

        <div style={{ padding: '15px 20px 8px', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
          <div className="field" style={{ gridColumn: '1 / -1' }}>
            <label>Part Status *</label>
            {isEdit ? (
              <SearchSelect value={f.st} options={STATUS_OPTIONS} onChange={(v) => patch((x) => { x.st = v as PartStatus; })} background={inputBg} placeholder="Select Part Status" />
            ) : (
              <input className="input" value={partStatusLabel(f.st)} disabled title="A new part is always 0 - Candidate" style={LOCKED} />
            )}
          </div>
          <div className="field">
            <label>Part No *</label>
            {isEdit ? (
              <input className="input" value={f.p} disabled style={{ ...LOCKED, fontFamily: 'var(--font-mono)', fontSize: 12 }} />
            ) : (
              <PartNoCombobox value={f.p} options={options} background={inputBg} placeholder="Select Part No" onSelect={(opt) => selectMasterPart(opt ? opt.no : '')} />
            )}
          </div>
          <div className="field">
            <label>Part Name *</label>
            <input className="input" value={f.n} disabled placeholder="From the part master" style={LOCKED} />
          </div>
          <div className="field">
            <label>Period *</label>
            <input className="input" type="month" value={periodToMonthInput(f.per)} disabled title={isEdit ? 'The period of the row' : 'A new part is registered for the next period (N+1)'} style={LOCKED} />
          </div>
          <div className="field">
            <label>Min MAD *</label>
            <input className="input" type="number" min={0} step="any" value={String(f.minMad == null ? '' : f.minMad)} onChange={(e) => patch((x) => { x.minMad = e.target.value; })} placeholder="0" style={numStyle} />
          </div>
          <div className="field">
            <label>PCS/Case *</label>
            <input className="input" type="number" min={0} step={1} value={String(f.pc)} onChange={(e) => patch((x) => { x.pc = e.target.value; })} placeholder="0" style={numStyle} />
          </div>
          <div className="field">
            <label>Max Case/Day *</label>
            <input className="input" type="number" min={0} step={1} value={String(f.mc)} onChange={(e) => patch((x) => { x.mc = e.target.value; })} placeholder="0" style={numStyle} />
          </div>
          <div className="field" style={{ gridColumn: '1 / -1' }}>
            <label>Total Pcs/Day *</label>
            <input className="input" value={totalPcsDay} disabled style={{ ...LOCKED, textAlign: 'right', fontFamily: 'var(--font-mono)' }} />
          </div>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '11px 20px 15px', borderTop: '1px solid var(--color-divider)', background: 'var(--color-surface)' }}>
          <span style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
            <button className="btn btn-secondary" onClick={confirmLeave}>
              Cancel
            </button>
            <button className="btn btn-primary" onClick={commit}>
              Save
            </button>
          </span>
        </div>
      </div>
    </div>
  );
}
