import { useMemo, useState, type CSSProperties, type ReactNode } from 'react';
import { getDb, logXd09, resetDb, runRemap, setDb, submitAsnNow, useDb } from './asnStore';
import { destName, hKey, holdLabel, LOGINS, supplierLabel, sysLabel, sysRows, sysValue, TODAY, type InstrD, type InstrH } from './data';
import { runXd09, type Xd09Result } from './xd09';
import {
  asnRowsOf, canHold, expandRowsOf, fifoBreach, generateCaseLabels, holdCase, holdMessage, holdOf, holdPart, notReadyOf, openRowsOf, poHoldOf, readinessOf, searchUnits, unHoldCase, unHoldPart, usedLabel,
  XD10_MSG, type CaseOrderKey, type ExpandRow, type Xd10Query,
} from './xd10';
import { Chip, LogLines, MessageDialog, Modal, MultiSelect, Pager, printCaseLabels, type Dialog } from './ui';
import { card, th, td } from './styles';

const EMPTY: Xd10Query = { deliveryDate: TODAY, route: '', rits: [], partNo: '', submitSts: [] };
const thR: CSSProperties = { ...th, textAlign: 'right' };
const thC: CSSProperties = { ...th, textAlign: 'center' };
const tdC: CSSProperties = { ...td, textAlign: 'center', whiteSpace: 'nowrap' };
const tdR: CSSProperties = { ...td, textAlign: 'right' };
const mono: CSSProperties = { fontFamily: 'var(--font-mono)' };
const expBtn: CSSProperties = { padding: '2px 8px', fontSize: 11 };

/** Selection token of an expand row: CASE_NO + CUSTOMER_ORDER_NO (the [Hold Case] key, XD10 D2). */
const tokenOf = (r: Pick<ExpandRow, 'caseNo' | 'custOrderNo'>) => `${r.caseNo}|${r.custOrderNo}`;
const caseOfToken = (t: string) => t.slice(0, t.lastIndexOf('|'));
const keyOfToken = (t: string): CaseOrderKey => ({ caseNo: caseOfToken(t), custOrderNo: t.slice(t.lastIndexOf('|') + 1) });

/** Create ASN Cross Dock sub screen (nothing reserved, X62-Y65): the selected cases, or the rows of the ASN once submitted. */
interface CreateState {
  caseNos: string[];
  deliveryDate: string;
  asnNo: string | null;
}

/** XD10 Screen ASN Cross Dock Creation (DR rev 0.1): Part List with TMMIN / supplier expand, holds, [Generate Draft]
 * (XD09), Create ASN Cross Dock summary with Download / Generate Case Label and Submit ASN. */
export function AsnCrossdockCreationPage() {
  const db = useDb();
  const [loginIx, setLoginIx] = useState(0);
  const login = LOGINS[loginIx];
  const tmmin = canHold(login);
  const [form, setForm] = useState<Xd10Query>(EMPTY);
  const [q, setQ] = useState<Xd10Query | null>(null);
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(10);
  const [selUnits, setSelUnits] = useState<string[]>([]);
  /** Ticked expand rows (tokenOf); [Create ASN] takes their whole CASE_NO (A5), [Hold Case] only the customer order (D2). */
  const [selRows, setSelRows] = useState<string[]>([]);
  const selCases = [...new Set(selRows.map(caseOfToken))];
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [draft, setDraft] = useState<{ r: Xd09Result; remap: boolean } | null>(null);
  const [create, setCreate] = useState<CreateState | null>(null);
  const [openCase, setOpenCase] = useState<Record<string, boolean>>({});

  const units = useMemo(() => (q ? searchUnits(db, q, login) : []), [db, q, login]);
  const pages = Math.max(1, Math.ceil(units.length / size));
  const shown = units.slice((Math.min(page, pages) - 1) * size, Math.min(page, pages) * size);
  const ritOptions = [...new Set(db.instrH.map((h) => h.SUB_ROUTE_SEQ).filter(Boolean))].sort().map((v) => ({ value: v, label: v }));
  const stsOptions = sysRows('SUBMIT_ASN_STS').map((r) => ({ value: r.SYSTEM_CD, label: `${r.SYSTEM_CD} - ${r.SYSTEM_VALUE}` }));
  const found = units.length > 0;
  const user = login.user;

  const resetSel = () => {
    setSelUnits([]);
    setSelRows([]);
  };
  const search = () => {
    setQ({ ...form });
    setPage(1);
    resetSel();
    setOpen({});
  };
  const clear = () => {
    setForm(EMPTY);
    setQ(null);
    resetSel();
    setOpen({});
  };
  const switchLogin = (i: number) => {
    setLoginIx(i);
    resetSel();
    setOpen({});
  };

  const generateDraft = (who: string) => {
    const r = runXd09(getDb(), who);
    setDb(r.db);
    logXd09(r, who);
    setDraft({ r, remap: false });
    resetSel();
  };
  /** Search again with the same criteria (after Hold / Un-Hold / Re-Map, 2.4.4 / 2.4.5). */
  const refresh = () => {
    resetSel();
    if (q) setQ({ ...q });
  };
  const onRemap = () => setDialog({
    kind: 'Confirm', text: XD10_MSG.remap,
    onYes: () => {
      const r = runRemap(user);
      if (r.locked) return setDialog({ kind: 'Error', text: XD10_MSG.remapRunning });
      setDraft({ r: r.result, remap: true });
      refresh();
    },
  });

  // ---- Part List actions ----
  const checkedUnits = units.filter((h) => selUnits.includes(hKey(h)));
  const saved = () => {
    refresh();
    setDialog({ kind: 'Info', text: XD10_MSG.saved });
  };
  const onPartHold = (hold: boolean) => {
    if (!checkedUnits.length) return setDialog({ kind: 'Error', text: XD10_MSG.noSelect });
    const msg = hold ? XD10_MSG.holdPart : XD10_MSG.unHoldPart;
    const text = [...new Map(checkedUnits.map((h) => [`${h.ORDER_DT}|${h.SHIPPING_PART_NO}`, msg(h.ORDER_DT, h.SHIPPING_PART_NO)])).values()].join('\n');
    setDialog({ kind: 'Confirm', text, onYes: () => { setDb((hold ? holdPart : unHoldPart)(getDb(), checkedUnits, login)); saved(); } });
  };
  const onCaseHold = (hold: boolean) => {
    const keys = selRows.map(keyOfToken);
    if (!keys.length) return setDialog({ kind: 'Error', text: XD10_MSG.noSelect });
    const text = (hold ? XD10_MSG.holdCase : XD10_MSG.unHoldCase)(selCases.join(', '));
    setDialog({ kind: 'Confirm', text, onYes: () => { setDb((hold ? holdCase : unHoldCase)(getDb(), keys, login)); saved(); } });
  };
  /** Unit and case checkboxes in sync: ticking a unit ticks every case row of its expand, a unit is ticked when all its rows are. */
  const rowsOfUnit = (h: InstrH) => [...new Set(expandRowsOf(db, h, !tmmin).filter((r) => r.caseNo).map(tokenOf))];
  const setUnitsChecked = (hs: InstrH[], on: boolean) => {
    const keys = hs.map(hKey);
    const ts = hs.flatMap(rowsOfUnit);
    setSelUnits(on ? [...new Set([...selUnits, ...keys])] : selUnits.filter((k) => !keys.includes(k)));
    setSelRows(on ? [...new Set([...selRows, ...ts])] : selRows.filter((t) => !ts.includes(t)));
  };
  const toggleRow = (h: InstrH, t: string) => {
    const next = selRows.includes(t) ? selRows.filter((x) => x !== t) : [...selRows, t];
    const ts = rowsOfUnit(h);
    const all = ts.length > 0 && ts.every((x) => next.includes(x));
    const k = hKey(h);
    setSelRows(next);
    setSelUnits(all ? [...new Set([...selUnits, k])] : selUnits.filter((x) => x !== k));
  };
  /** Cases of the selection: every case of a ticked part row, plus the ticked cases of the expand. */
  const selectionCases = () => {
    const fromUnits = checkedUnits.flatMap((h) => openRowsOf(db, h).map((d) => d.CASE_NO).filter(Boolean) as string[]);
    return [...new Set([...fromUnits, ...selCases])];
  };
  const onCreateAsn = () => {
    if (!checkedUnits.length && !selCases.length) return setDialog({ kind: 'Error', text: XD10_MSG.noSelect });
    const nr = notReadyOf(db, checkedUnits.map(hKey), selectionCases());
    if (nr) return setDialog({ kind: 'Error', text: XD10_MSG.notReady(nr.orderDt, nr.partNo) });
    const held = holdOf(db, checkedUnits.map(hKey), selectionCases());
    if (held) return setDialog({ kind: 'Error', text: holdMessage(held) });
    const poHeld = poHoldOf(db, selectionCases());
    if (poHeld.length) return setDialog({ kind: 'Error', text: XD10_MSG.poOnHold(poHeld.join(', ')) });
    const breach = fifoBreach(db, selectionCases());
    if (breach) return setDialog({ kind: 'Error', text: XD10_MSG.fifo(breach.caseNo, breach.orderDt, breach.partNo) });
    const rows = asnRowsOf(db, selectionCases());
    if (!rows.length) return setDialog({ kind: 'Error', text: XD10_MSG.noAsnRows });
    const okCases = [...new Set(rows.map((d) => d.CASE_NO!))];
    const h = rows.length ? db.instrH.find((x) => hKey(x) === hKey(rows[0])) : checkedUnits[0];
    setDialog({ kind: 'Confirm', text: XD10_MSG.createAsn, onYes: () => { setCreate({ caseNos: okCases, deliveryDate: h?.DELIVERY_DATE ?? TODAY, asnNo: null }); setOpenCase({}); } });
  };

  const header = (
    <div style={{ display: 'flex', alignItems: 'flex-start', gap: 16 }}>
      <div style={{ marginRight: 'auto' }}>
        <h1 style={{ fontSize: 22, margin: 0 }}>ASN Cross Dock Creation</h1>
        <div style={{ fontSize: 12.5, color: 'var(--color-neutral-700)', marginTop: 3, maxWidth: 760 }}>
          TB_R_INSTRUCTION_H / _D produced by XD09 Mapping Customer Order PO ([Generate Draft]). Hold a part or a case, select records and create the ASN.
        </div>
      </div>
      <div className="field">
        <label>Login as (prototype)</label>
        <div style={{ display: 'flex' }}>
          {LOGINS.map((l, i) => (
            <button key={l.company} className={`btn ${i === loginIx ? 'btn-primary' : 'btn-secondary'}`} onClick={() => switchLogin(i)}
              style={{ borderRadius: i === 0 ? '6px 0 0 6px' : i === LOGINS.length - 1 ? '0 6px 6px 0' : 0, padding: '8px 12px', whiteSpace: 'nowrap' }}>{l.label}</button>
          ))}
        </div>
      </div>
      <div className="field">
        <label>Prototype</label>
        <button className="btn btn-secondary" onClick={() => { resetDb(); resetSel(); setCreate(null); }} title="Back to the start state (the log is kept)">Reset</button>
      </div>
    </div>
  );

  const modals = (
    <>
      {dialog && <MessageDialog dialog={dialog} onClose={() => setDialog(null)} />}
      {draft && (
        <Modal title={`${draft.remap ? '[Re-Map]' : '[Generate Draft]'} XD09 Mapping Customer Order PO`} width={680} onClose={() => setDraft(null)}
          actions={<button className="btn btn-primary" onClick={() => { setDraft(null); if (!q) search(); }}>OK</button>}>
          <div style={{ display: 'flex', gap: 16, alignItems: 'center', marginBottom: 10 }}>
            <span>Batch ID <b style={mono}>{draft.r.batchId}</b></span>
            <Chip tone={draft.r.ok ? 'ok' : 'neutral'}>{draft.r.ok ? 'SUCCESS' : 'ERROR'}</Chip>
            <span className="ax-muted">{draft.r.startAt} – {draft.r.endAt}</span>
          </div>
          {draft.r.ok && (
            <div style={{ marginBottom: 10 }}>
              {draft.r.stats.orders} customer order lines read (PO_MAPPED_FLAG Null) · {draft.r.stats.cancelledDeleted} rows of cancelled lines deleted · {draft.r.stats.deleted} not submitted rows deleted and {draft.r.stats.inserted} inserted
              ({draft.r.stats.withPo} pcs with PO, {draft.r.stats.withoutPo} without) · {draft.r.stats.mapped} lines set PO_MAPPED_FLAG Y.
            </div>
          )}
          <div style={{ border: '1px solid var(--color-divider)', borderRadius: 6 }}><LogLines lines={draft.r.lines} /></div>
          <div className="ax-muted" style={{ marginTop: 8 }}>Written to <a href="#/log-monitoring">Log Monitoring</a> (TB_R_LOG_H / TB_R_LOG_D).</div>
        </Modal>
      )}
    </>
  );

  if (create) return <CreateAsnView create={create} setCreate={setCreate} user={user} openCase={openCase} setOpenCase={setOpenCase} setDialog={setDialog} header={header} modals={modals}
    onBack={() => { setCreate(null); resetSel(); }} />;

  const allShownChecked = shown.length > 0 && shown.every((h) => selUnits.includes(hKey(h)));
  return (
    <div style={{ padding: '18px 24px 24px', display: 'flex', flexDirection: 'column', gap: 14 }}>
      {header}
      <div style={{ ...card, padding: '14px 16px 16px' }}>
        <div style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase', marginBottom: 11 }}>Search criteria</div>
        <div style={{ display: 'grid', gridTemplateColumns: '160px 150px 150px 170px 220px 1fr', alignItems: 'end', gap: 13 }}>
          <div className="field"><label>Delivery Date</label><input className="input" type="date" value={form.deliveryDate} onChange={(e) => setForm({ ...form, deliveryDate: e.target.value })} /></div>
          <div className="field"><label>Route</label><input className="input" value={form.route} maxLength={40} onChange={(e) => setForm({ ...form, route: e.target.value })} onKeyDown={(e) => e.key === 'Enter' && search()} /></div>
          <div className="field"><label>Rit</label><MultiSelect options={ritOptions} value={form.rits} onChange={(rits) => setForm({ ...form, rits })} /></div>
          <div className="field"><label>Part No</label><input className="input" value={form.partNo} maxLength={15} onChange={(e) => setForm({ ...form, partNo: e.target.value })} onKeyDown={(e) => e.key === 'Enter' && search()} /></div>
          <div className="field"><label>Submit ASN Status</label><MultiSelect options={stsOptions} value={form.submitSts} onChange={(submitSts) => setForm({ ...form, submitSts })} placeholder="" /></div>
          <span style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
            <button className="btn btn-secondary" onClick={clear}>Clear</button>
            <button className="btn btn-primary" onClick={search}>Search</button>
          </span>
        </div>
      </div>

      <div style={{ ...card }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 16px', borderBottom: '1px solid var(--color-divider)' }}>
          <span style={{ fontSize: 12.5, fontWeight: 600, marginRight: 'auto' }}>ASN Cross Dock Creation <span className="ax-muted" style={{ fontWeight: 400 }}>{login.label} · {tmmin ? 'all suppliers' : `rows of company ${login.company}`}</span></span>
          <button className="btn btn-secondary" onClick={() => generateDraft(user)} title="XD09 Mapping Customer Order PO">Generate Draft</button>
          {tmmin && (
            <>
              <button className="btn btn-secondary" onClick={onRemap} title="XD09 on all suppliers">Re-Map</button>
              <button className="btn btn-secondary" disabled={!found} onClick={() => onPartHold(true)}>Hold Part</button>
              <button className="btn btn-secondary" disabled={!found} onClick={() => onPartHold(false)}>Un-Hold Part</button>
              <button className="btn btn-secondary" disabled={!found} onClick={() => onCaseHold(true)}>Hold Case</button>
              <button className="btn btn-secondary" disabled={!found} onClick={() => onCaseHold(false)}>Un-Hold Case</button>
            </>
          )}
          <button className="btn btn-primary" disabled={!found} onClick={onCreateAsn}>Create ASN</button>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', minWidth: 1180, borderCollapse: 'separate', borderSpacing: 0, fontSize: 12.5 }}>
            <thead>
              <tr>
                <th style={{ ...thC, width: 34 }}><input type="checkbox" aria-label="Select all" disabled={!found} checked={allShownChecked}
                  onChange={() => setUnitsChecked(shown, !allShownChecked)} /></th>
                <th style={{ ...thC, width: 50 }}>Action</th>
                {['Customer Order Date', 'Supplier', 'Sub Supplier'].map((h) => <th key={h} style={thC}>{h}</th>)}
                <th style={th}>Part No</th><th style={thR}>Case QTY</th><th style={thR}>Case QTY Readiness</th><th style={th}>Submit ASN Status</th><th style={th}>Hold Status</th>
                <th style={th}>Created By</th><th style={thC}>Created Date</th><th style={th}>Changed By</th><th style={thC}>Changed Date</th>
              </tr>
            </thead>
            <tbody>
              {!found && q && <tr><td colSpan={14} style={{ ...td, textAlign: 'center', padding: '28px 16px', color: 'var(--color-neutral-700)' }}>{XD10_MSG.noData}</td></tr>}
              {shown.map((h) => {
                const k = hKey(h);
                const partly = !selUnits.includes(k) && rowsOfUnit(h).some((t) => selRows.includes(t));
                return [
                  <tr key={k}>
                    <td style={tdC}><input type="checkbox" aria-label={`Select ${h.SHIPPING_PART_NO} ${h.ORDER_DT}`} checked={selUnits.includes(k)}
                      ref={(el) => { if (el) el.indeterminate = partly; }} onChange={() => setUnitsChecked([h], !selUnits.includes(k))} /></td>
                    <td style={tdC}><button className="btn btn-secondary" style={expBtn} aria-label="Expand" onClick={() => setOpen({ ...open, [k]: !open[k] })}>{open[k] ? '▾' : '▸'}</button></td>
                    <td style={tdC}>{h.ORDER_DT}</td>
                    <td style={tdC}>{supplierLabel(h.SUPPLIER_CD, h.SUPPLIER_PLANT)}</td>
                    <td style={tdC}>{supplierLabel(h.SUB_SUPP_CD, h.SUB_SUPP_PLANT)}</td>
                    <td style={{ ...td, ...mono }}>{h.SHIPPING_PART_NO}</td>
                    <td style={tdR}>{h.CASE}</td>
                    <td style={tdR}>{readinessOf(db, h)}</td>
                    <td style={td}><Chip tone={h.SUBMIT_ASN_STS === '1' ? 'ok' : h.SUBMIT_ASN_STS === '2' ? 'warn' : 'neutral'}>{sysLabel('SUBMIT_ASN_STS', h.SUBMIT_ASN_STS)}</Chip></td>
                    <td style={td}>{holdLabel(h.HOLD_STS)}</td>
                    <td style={td}>{h.CREATED_BY}</td>
                    <td style={tdC}>{h.CREATED_DT}</td>
                    <td style={td}>{h.CHANGED_BY ?? ''}</td>
                    <td style={tdC}>{h.CHANGED_DT ?? ''}</td>
                  </tr>,
                  open[k] && (
                    <tr key={`${k}-x`}>
                      <td colSpan={14} style={{ padding: '6px 16px 12px 84px', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-divider)' }}>
                        <ExpandGrid h={h} tmmin={tmmin} selRows={selRows} onToggle={(t) => toggleRow(h, t)} />
                      </td>
                    </tr>
                  ),
                ];
              })}
            </tbody>
          </table>
        </div>
        <Pager total={units.length} page={Math.min(page, pages)} size={size} onPage={setPage} onSize={(n) => { setSize(n); setPage(1); }} />
      </div>
      {modals}
    </div>
  );
}

/** Expand of a part row: view as TMMIN (case, destination, customer order, hold) or as supplier (cases with PO only). */
function ExpandGrid({ h, tmmin, selRows, onToggle }: { h: InstrH; tmmin: boolean; selRows: string[]; onToggle: (t: string) => void }) {
  const db = useDb();
  const rows = expandRowsOf(db, h, !tmmin);
  const xth: CSSProperties = { ...th, background: 'transparent' };
  return (
    <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
      <thead>
        <tr>
          <th style={{ ...xth, width: 30 }} /><th style={{ ...xth, textAlign: 'center' }}>Case No</th><th style={{ ...xth, textAlign: 'right' }}>QTY</th><th style={{ ...xth, textAlign: 'right' }}>Remaining QTY</th>
          {tmmin && <><th style={xth}>Destination</th><th style={{ ...xth, textAlign: 'center' }}>Customer Order No</th><th style={{ ...xth, textAlign: 'right' }}>Order QTY</th></>}
          <th style={{ ...xth, textAlign: 'center' }}>PO No</th><th style={xth}>PO Status</th>{tmmin && <th style={xth}>Hold Status</th>}
        </tr>
      </thead>
      <tbody>
        {rows.length === 0 && <tr><td colSpan={10} style={{ ...td, textAlign: 'center' }}>{XD10_MSG.noData}</td></tr>}
        {rows.map((r) => (
          <tr key={r.key}>
            <td style={tdC}>{r.caseNo && <input type="checkbox" aria-label={`Select case ${r.caseNo} order ${r.custOrderNo}`} checked={selRows.includes(tokenOf(r))} onChange={() => onToggle(tokenOf(r))} />}</td>
            <td style={{ ...tdC, ...mono }}>{r.caseNo ?? ''}</td>
            <td style={tdR}>{r.qty}</td>
            <td style={tdR}>{r.remaining}</td>
            {tmmin && <><td style={td}>{r.destCd} - {destName(db, r.destCd)}</td><td style={tdC}>{r.custOrderNo}</td><td style={tdR}>{r.orderQty}</td></>}
            <td style={tdC}>{r.poNo ?? ''}</td>
            <td style={td}>{sysValue('PO_STS', r.poSts)}</td>
            {tmmin && <td style={td}>{holdLabel(r.holdSts)}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** Create ASN Cross Dock: header D, grid E (case) with expand F (PO), Download Case Label, Generate Case Label, Submit ASN. */
function CreateAsnView({ create, setCreate, user, openCase, setOpenCase, setDialog, header, modals, onBack }: {
  create: CreateState; setCreate: (c: CreateState) => void; user: string; openCase: Record<string, boolean>; setOpenCase: (o: Record<string, boolean>) => void;
  setDialog: (d: Dialog) => void; header: ReactNode; modals: ReactNode; onBack: () => void;
}) {
  const db = useDb();
  const rows: InstrD[] = create.asnNo ? db.instrD.filter((d) => d.ASN_NO === create.asnNo) : asnRowsOf(db, create.caseNos);
  const first = rows[0];
  const h = first ? db.instrH.find((x) => hKey(x) === hKey(first)) : undefined;
  const caseNos = [...new Set(rows.map((d) => d.CASE_NO!))];
  const poNos = [...new Set(rows.map((d) => d.PO_NO!))];
  const qty = rows.reduce((s, d) => s + d.PO_QTY, 0);
  const route = h?.SUB_ROUTE_CD ?? '';
  const rit = h?.SUB_ROUTE_SEQ ?? '';
  const driver = db.driverData.find((x) => x.RTEGRPCD === route && String(x.RUN_SEQ) === rit);
  const done = create.asnNo !== null;
  const dock = first ? db.praManifest.find((m) => m.MANIFEST_NO === first.MANIFEST_NO)?.DOCK_CD ?? '' : '';

  const onDownload = () => printCaseLabels(caseNos.map((caseNo) => ({ caseNo, dockCd: dock })));
  const onGenerate = () => {
    const r = generateCaseLabels(getDb(), caseNos, user);
    if (!r) return setDialog({ kind: 'Error', text: XD10_MSG.noLabel });
    setDb(r.db);
    setCreate({ ...create, caseNos: create.caseNos.map((c) => r.changed.find(([o]) => o === c)?.[1] ?? c) });
    setDialog({ kind: 'Info', text: XD10_MSG.labelOk });
  };
  const onSubmit = () => {
    const used = usedLabel(db, caseNos);
    if (used) return setDialog({ kind: 'Error', text: XD10_MSG.labelUsed(used.caseNo, used.asnNo) });
    setDialog({
      kind: 'Confirm', text: XD10_MSG.submit(caseNos.join(', '), poNos.join(', ')),
      onYes: () => {
        const r = submitAsnNow({ caseNos, deliveryDate: create.deliveryDate, route, rit, user });
        if (!r.ok) return setDialog({ kind: 'Error', text: r.message });
        setCreate({ ...create, asnNo: r.asnNo });
      },
    });
  };

  const byCase = caseNos.map((c) => ({ c, rows: rows.filter((d) => d.CASE_NO === c) }));
  const lbl = (label: string, value: ReactNode) => <div><div className="ax-lbl">{label}</div><div style={{ fontWeight: 600 }}>{value}</div></div>;
  return (
    <div style={{ padding: '18px 24px 24px', display: 'flex', flexDirection: 'column', gap: 14 }}>
      {header}
      {/* not in the DR layout (DS_ASN_Submit): the only way back to the Part List */}
      <div><button className="btn btn-secondary" onClick={onBack} style={{ fontSize: 12, padding: '4px 12px' }}>← Back to ASN Cross Dock Creation</button></div>
      <div style={{ ...card, padding: 16 }}>
        <div style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase', marginBottom: 11 }}>Create ASN Cross Dock</div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, fontSize: 12.5 }}>
          {lbl('ASN No', <span style={mono}>{create.asnNo ?? ''}</span>)}
          {lbl('Supplier', [...new Set(rows.map((d) => supplierLabel(d.SUPPLIER_CD, d.SUPPLIER_PLANT)))].join(', '))}
          {lbl('Sub Supplier', [...new Set(rows.map((d) => supplierLabel(d.SUB_SUPP_CD, d.SUB_SUPP_PLANT)))].join(', '))}
          <div className="field" style={{ margin: 0 }}><label>Delivery Date</label><input className="input" type="date" value={create.deliveryDate} disabled={done} onChange={(e) => setCreate({ ...create, deliveryDate: e.target.value })} /></div>
          {lbl('Rit', driver ? String(driver.RUN_SEQ) : rit)}
          {lbl('Route', driver ? driver.RTEGRPCD : route)}
          {lbl('Delivery QTY', qty)}
          {lbl('Case QTY', caseNos.length)}
        </div>
      </div>
      <div style={{ ...card }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 16px', borderBottom: '1px solid var(--color-divider)' }}>
          <span style={{ fontSize: 12.5, fontWeight: 600, marginRight: 'auto' }}>Create ASN Cross Dock</span>
          <button className="btn btn-secondary" disabled={!caseNos.length} onClick={onDownload}>Download Case Label</button>
          <button className="btn btn-secondary" disabled={done || !caseNos.length} onClick={onGenerate}>Generate Case Label</button>
          <button className="btn btn-primary" disabled={done || !caseNos.length} onClick={onSubmit}>Submit ASN</button>
        </div>
        <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, fontSize: 12.5 }}>
          <thead><tr><th style={{ ...thC, width: 50 }}>Action</th><th style={thC}>Case No</th><th style={th}>Part No</th><th style={thR}>PCS QTY</th></tr></thead>
          <tbody>
            {byCase.map(({ c, rows: cr }) => {
              return [
                <tr key={c}>
                  <td style={tdC}><button className="btn btn-secondary" style={expBtn} aria-label="Expand" onClick={() => setOpenCase({ ...openCase, [c]: !openCase[c] })}>{openCase[c] ? '▾' : '▸'}</button></td>
                  <td style={{ ...tdC, ...mono, fontWeight: 600 }}>{c}</td>
                  <td style={{ ...td, ...mono }}>{cr[0].SHIPPING_PART_NO}</td>
                  <td style={tdR}>{cr.reduce((s, d) => s + d.PO_QTY, 0)}</td>
                </tr>,
                openCase[c] && (
                  <tr key={`${c}-x`}>
                    <td colSpan={4} style={{ padding: '6px 16px 10px 66px', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-divider)' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
                        <thead><tr>{['PO No', 'Manifest No', 'Manifest Item No', 'PO QTY'].map((x) => <th key={x} style={{ ...th, background: 'transparent', textAlign: x === 'PO QTY' ? 'right' : 'center' }}>{x}</th>)}</tr></thead>
                        <tbody>
                          {[...new Set(cr.map((d) => `${d.PO_NO}|${d.MANIFEST_NO}|${d.MANIFEST_ITEM}`))].map((k) => {
                            const [po, mf, item] = k.split('|');
                            return <tr key={k}><td style={tdC}>{po}</td><td style={tdC}>{mf}</td><td style={tdC}>{item}</td><td style={tdR}>{cr.filter((d) => d.PO_NO === po && d.MANIFEST_NO === mf && d.MANIFEST_ITEM === item).reduce((s, d) => s + d.PO_QTY, 0)}</td></tr>;
                          })}
                        </tbody>
                      </table>
                    </td>
                  </tr>
                ),
              ];
            })}
          </tbody>
        </table>
      </div>
      {modals}
    </div>
  );
}
