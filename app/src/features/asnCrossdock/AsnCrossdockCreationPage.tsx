import { useMemo, useState, type CSSProperties, type ReactNode } from 'react';
import { getDb, logXd09, resetDb, setDb, useDb } from './asnStore';
import { destName, hKey, LOGINS, supplierLabel, sysLabel, sysRows, TODAY, type InstrD, type InstrH } from './data';
import { runXd09, type Xd09Result } from './xd09';
import {
  asnRowsOf, caseLabelHtml, labelOf, expandRowsOf, generateCaseLabels, holdCase, holdPart, openRowsOf, readinessOf, searchUnits, submitAsn, usedLabel, XD10_MSG, type Xd10Query,
} from './xd10';
import { Chip, downloadFile, LogLines, MessageDialog, Modal, MultiSelect, Pager, type Dialog } from './ui';
import { card, th, td } from './styles';

const EMPTY: Xd10Query = { deliveryDate: TODAY, route: '', rits: [], partNo: '', submitSts: [] };
const thR: CSSProperties = { ...th, textAlign: 'right' };
const thC: CSSProperties = { ...th, textAlign: 'center' };
const tdC: CSSProperties = { ...td, textAlign: 'center', whiteSpace: 'nowrap' };
const tdR: CSSProperties = { ...td, textAlign: 'right' };
const mono: CSSProperties = { fontFamily: 'var(--font-mono)' };
const expBtn: CSSProperties = { padding: '2px 8px', fontSize: 11 };

/** Create ASN Cross Dock sub screen: the selected cases, or the rows of the submitted ASN once it is submitted. */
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
  const tmmin = login.company === '1000';
  const [form, setForm] = useState<Xd10Query>(EMPTY);
  const [q, setQ] = useState<Xd10Query | null>(null);
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(10);
  const [selUnits, setSelUnits] = useState<string[]>([]);
  const [selCases, setSelCases] = useState<string[]>([]);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [draft, setDraft] = useState<Xd09Result | null>(null);
  const [create, setCreate] = useState<CreateState | null>(null);
  const [openCase, setOpenCase] = useState<Record<string, boolean>>({});

  const units = useMemo(() => (q ? searchUnits(db, q, login) : []), [db, q, login]);
  const pages = Math.max(1, Math.ceil(units.length / size));
  const shown = units.slice((Math.min(page, pages) - 1) * size, Math.min(page, pages) * size);
  const ritOptions = [...new Set(db.instrH.map((h) => h.SUB_ROUTE_SEQ).filter(Boolean))].sort().map((v) => ({ value: v, label: v }));
  const stsOptions = sysRows('XDOCK_SUBMIT_ASN_STS').map((r) => ({ value: r.SYSTEM_CD, label: `${r.SYSTEM_CD} - ${r.SYSTEM_VALUE}` }));
  const found = units.length > 0;
  const user = login.user;

  const resetSel = () => {
    setSelUnits([]);
    setSelCases([]);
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
    setDraft(r);
    resetSel();
  };

  // ---- Part List actions ----
  const checkedUnits = units.filter((h) => selUnits.includes(hKey(h)));
  const onHoldPart = () => {
    if (!checkedUnits.length) return setDialog({ kind: 'Error', text: XD10_MSG.noSelect });
    const dates = [...new Set(checkedUnits.map((h) => h.ORDER_DT))].join(', ');
    const parts = [...new Set(checkedUnits.map((h) => h.SHIPPING_PART_NO))].join(', ');
    setDialog({ kind: 'Confirm', text: XD10_MSG.holdPart(dates, parts), onYes: () => { setDb(holdPart(getDb(), checkedUnits, user)); resetSel(); } });
  };
  const onHoldCase = () => {
    if (!selCases.length) return setDialog({ kind: 'Error', text: XD10_MSG.noSelect });
    setDialog({ kind: 'Confirm', text: XD10_MSG.holdCase(selCases.join(', ')), onYes: () => { setDb(holdCase(getDb(), selCases, user)); resetSel(); } });
  };
  /** Cases of the selection: every case of a ticked part row, plus the ticked cases of the expand. */
  const selectionCases = () => {
    const fromUnits = checkedUnits.flatMap((h) => openRowsOf(db, h).map((d) => d.CASE_NO).filter(Boolean) as string[]);
    return [...new Set([...fromUnits, ...selCases])];
  };
  const onCreateAsn = () => {
    const caseNos = selectionCases();
    const rows = asnRowsOf(db, caseNos);
    if (!rows.length) return setDialog({ kind: 'Error', text: XD10_MSG.noSelect });
    if (new Set(rows.map((d) => `${d.SUPPLIER_CD}-${d.SUPPLIER_PLANT}|${d.SUB_SUPP_CD}`)).size > 1) {
      return setDialog({ kind: 'Error', text: 'Please select records of one Supplier / Sub Supplier only. (prototype message, not in the DR)' });
    }
    const okCases = [...new Set(rows.map((d) => d.CASE_NO!))];
    const h = db.instrH.find((x) => hKey(x) === hKey(rows[0]));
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
        <label>Prototype data</label>
        <button className="btn btn-secondary" onClick={() => { resetDb(); resetSel(); setCreate(null); }} title="Back to the start state (the log is kept)">Reset</button>
      </div>
    </div>
  );

  const modals = (
    <>
      {dialog && <MessageDialog dialog={dialog} onClose={() => setDialog(null)} />}
      {draft && (
        <Modal title="[Generate Draft] XD09 Mapping Customer Order PO" width={680} onClose={() => setDraft(null)}
          actions={<>
            <button className="btn btn-secondary" onClick={() => generateDraft('XD09.Batch')} title="Same batch as the nightly scheduler would start">Run as nightly batch (simulated)</button>
            <button className="btn btn-primary" onClick={() => { setDraft(null); if (!q) search(); }}>OK</button>
          </>}>
          <div style={{ display: 'flex', gap: 16, alignItems: 'center', marginBottom: 10 }}>
            <span>Batch ID <b style={mono}>{draft.batchId}</b></span>
            <Chip tone={draft.ok ? 'ok' : 'neutral'}>{draft.ok ? 'SUCCESS' : 'ERROR'}</Chip>
            <span className="ax-muted">{draft.startAt} – {draft.endAt}</span>
          </div>
          {draft.ok && (
            <div style={{ marginBottom: 10 }}>
              {draft.stats.orders} customer order lines read · {draft.stats.cancelledDeleted} rows of cancelled lines deleted · {draft.stats.deleted} unsubmitted rows deleted and {draft.stats.inserted} inserted
              ({draft.stats.withPo} pcs with PO, {draft.stats.withoutPo} without) · {draft.stats.kept} held rows kept · {draft.stats.units} units open.
            </div>
          )}
          <div style={{ border: '1px solid var(--color-divider)', borderRadius: 6 }}><LogLines lines={draft.lines} /></div>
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
          <button className="btn btn-secondary" disabled={!found} onClick={onHoldPart}>Hold Part</button>
          <button className="btn btn-secondary" disabled={!found} onClick={onHoldCase}>Hold Case</button>
          <button className="btn btn-primary" disabled={!found} onClick={onCreateAsn}>Create ASN</button>
        </div>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', minWidth: 1180, borderCollapse: 'separate', borderSpacing: 0, fontSize: 12.5 }}>
            <thead>
              <tr>
                <th style={{ ...thC, width: 34 }}><input type="checkbox" aria-label="Select all" disabled={!found} checked={allShownChecked}
                  onChange={() => setSelUnits(allShownChecked ? selUnits.filter((k) => !shown.some((h) => hKey(h) === k)) : [...new Set([...selUnits, ...shown.map(hKey)])])} /></th>
                <th style={{ ...thC, width: 50 }}>Action</th>
                {['Customer Order Date', 'Supplier', 'Sub Supplier'].map((h) => <th key={h} style={thC}>{h}</th>)}
                <th style={th}>Part No</th><th style={thR}>Case QTY</th><th style={thR}>Case QTY Readiness</th><th style={th}>Submit ASN Status</th><th style={th}>Hold Status</th>
                <th style={th}>Created By</th><th style={thC}>Created Date</th><th style={th}>Changed By</th><th style={thC}>Changed Date</th>
              </tr>
            </thead>
            <tbody>
              {!found && <tr><td colSpan={14} style={{ ...td, textAlign: 'center', padding: '28px 16px', color: 'var(--color-neutral-700)' }}>{q ? XD10_MSG.noData : 'Enter the criteria and click Search.'}</td></tr>}
              {shown.map((h) => {
                const k = hKey(h);
                return [
                  <tr key={k}>
                    <td style={tdC}><input type="checkbox" aria-label={`Select ${h.SHIPPING_PART_NO} ${h.ORDER_DT}`} checked={selUnits.includes(k)} onChange={() => setSelUnits(selUnits.includes(k) ? selUnits.filter((x) => x !== k) : [...selUnits, k])} /></td>
                    <td style={tdC}><button className="btn btn-secondary" style={expBtn} aria-label="Expand" onClick={() => setOpen({ ...open, [k]: !open[k] })}>{open[k] ? '▾' : '▸'}</button></td>
                    <td style={tdC}>{h.ORDER_DT}</td>
                    <td style={tdC}>{supplierLabel(h.SUPPLIER_CD, h.SUPPLIER_PLANT)}</td>
                    <td style={tdC}>{supplierLabel(h.SUB_SUPP_CD, h.SUB_SUPP_PLANT)}</td>
                    <td style={{ ...td, ...mono }}>{h.SHIPPING_PART_NO}</td>
                    <td style={tdR}>{h.CASE}</td>
                    <td style={tdR}>{readinessOf(db, h)}</td>
                    <td style={td}><Chip tone={h.SUBMIT_ASN_STS === '1' ? 'ok' : h.SUBMIT_ASN_STS === '2' ? 'warn' : 'neutral'}>{sysLabel('XDOCK_SUBMIT_ASN_STS', h.SUBMIT_ASN_STS)}</Chip></td>
                    <td style={td}>{sysLabel('XDOCK_HOLD_STS', h.HOLD_STS ?? '0')}</td>
                    <td style={td}>{h.CREATED_BY}</td>
                    <td style={tdC}>{h.CREATED_DT}</td>
                    <td style={td}>{h.CHANGED_BY ?? ''}</td>
                    <td style={tdC}>{h.CHANGED_DT ?? ''}</td>
                  </tr>,
                  open[k] && (
                    <tr key={`${k}-x`}>
                      <td colSpan={14} style={{ padding: '6px 16px 12px 84px', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-divider)' }}>
                        <ExpandGrid h={h} tmmin={tmmin} selCases={selCases} setSelCases={setSelCases} />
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
function ExpandGrid({ h, tmmin, selCases, setSelCases }: { h: InstrH; tmmin: boolean; selCases: string[]; setSelCases: (v: string[]) => void }) {
  const db = useDb();
  const rows = expandRowsOf(db, h, !tmmin);
  const toggle = (c: string) => setSelCases(selCases.includes(c) ? selCases.filter((x) => x !== c) : [...selCases, c]);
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
            <td style={tdC}>{r.caseNo && <input type="checkbox" aria-label={`Select case ${r.caseNo}`} checked={selCases.includes(r.caseNo)} onChange={() => toggle(r.caseNo!)} />}</td>
            <td style={{ ...tdC, ...mono }}>{r.caseNo ?? ''}</td>
            <td style={tdR}>{r.qty}</td>
            <td style={tdR}>{r.remaining}</td>
            {tmmin && <><td style={td}>{r.destCd} - {destName(db, r.destCd)}</td><td style={tdC}>{r.custOrderNo}</td><td style={tdR}>{r.orderQty}</td></>}
            <td style={tdC}>{r.poNo ?? ''}</td>
            <td style={td}>{sysRows('XDOCK_PO_STS').find((s) => s.SYSTEM_CD === r.poSts)?.SYSTEM_VALUE ?? ''}</td>
            {tmmin && <td style={td}>{sysLabel('XDOCK_HOLD_STS', r.holdSts)}</td>}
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

  const onDownload = () => downloadFile(`CaseLabel_${create.asnNo ?? 'draft'}.html`, caseLabelHtml(caseNos, dock), 'text/html');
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
        const r = submitAsn(getDb(), { caseNos, deliveryDate: create.deliveryDate, route, rit, user });
        setDb(r.db);
        setCreate({ ...create, asnNo: r.asnNo });
      },
    });
  };

  const byCase = caseNos.map((c) => ({ c, rows: rows.filter((d) => d.CASE_NO === c) }));
  const lbl = (label: string, value: ReactNode) => <div><div className="ax-lbl">{label}</div><div style={{ fontWeight: 600 }}>{value}</div></div>;
  return (
    <div style={{ padding: '18px 24px 24px', display: 'flex', flexDirection: 'column', gap: 14 }}>
      {header}
      <div><button className="btn btn-secondary" onClick={onBack} style={{ fontSize: 12, padding: '4px 12px' }}>← Back to ASN Cross Dock Creation</button></div>
      {done && (
        <div role="status" style={{ ...card, padding: '10px 16px', fontSize: 12.5, background: 'var(--color-accent-100, #eef4fb)' }}>
          ASN <b style={mono}>{create.asnNo}</b> is submitted: TB_R_DAILY_ORDER_MANIFEST / _PART inserted with STATUS 0, labels marked used. See <a href="#/asn-inquiry">ASN Inquiry</a>.
        </div>
      )}
      <div style={{ ...card, padding: 16 }}>
        <div style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase', marginBottom: 11 }}>Create ASN Cross Dock</div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, fontSize: 12.5 }}>
          {lbl('ASN No', <span style={mono}>{create.asnNo ?? ''}</span>)}
          {lbl('Supplier', first ? supplierLabel(first.SUPPLIER_CD, first.SUPPLIER_PLANT) : '')}
          {lbl('Sub Supplier', first ? supplierLabel(first.SUB_SUPP_CD, first.SUB_SUPP_PLANT) : '')}
          <div className="field" style={{ margin: 0 }}><label>Delivery Date</label><input className="input" type="date" value={create.deliveryDate} disabled={done} onChange={(e) => setCreate({ ...create, deliveryDate: e.target.value })} /></div>
          {lbl('Rit', <>{rit}{!driver && rit && <span className="ax-muted"> (not in TB_R_DRIVER_DATA)</span>}</>)}
          {lbl('Route', route)}
          {lbl('Delivery QTY', <>{qty} <span className="ax-muted" style={{ fontWeight: 400 }}>{poNos.map((p) => `${p}: ${rows.filter((d) => d.PO_NO === p).reduce((s, d) => s + d.PO_QTY, 0)}`).join(' · ')}</span></>)}
          {lbl('Case QTY', caseNos.length)}
        </div>
      </div>
      <div style={{ ...card }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '10px 16px', borderBottom: '1px solid var(--color-divider)' }}>
          <span style={{ fontSize: 12.5, fontWeight: 600, marginRight: 'auto' }}>Cases</span>
          <button className="btn btn-secondary" disabled={!caseNos.length} onClick={onDownload}>Download Case Label</button>
          <button className="btn btn-secondary" disabled={done || !caseNos.length} onClick={onGenerate}>Generate Case Label</button>
          <button className="btn btn-primary" disabled={done || !caseNos.length} onClick={onSubmit}>Submit ASN</button>
        </div>
        <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, fontSize: 12.5 }}>
          <thead><tr><th style={{ ...thC, width: 50 }}>Action</th><th style={thC}>Case No</th><th style={th}>Part No</th><th style={thR}>PCS QTY</th></tr></thead>
          <tbody>
            {byCase.map(({ c, rows: cr }) => {
              const label = labelOf(db, c);
              const usedElsewhere = !done && label?.USED_FLAG === '1';
              return [
                <tr key={c}>
                  <td style={tdC}><button className="btn btn-secondary" style={expBtn} aria-label="Expand" onClick={() => setOpenCase({ ...openCase, [c]: !openCase[c] })}>{openCase[c] ? '▾' : '▸'}</button></td>
                  <td style={{ ...tdC, ...mono, fontWeight: 600 }}>{c}{usedElsewhere && <span style={{ marginLeft: 8 }}><Chip tone="warn">label used on {label?.ASN_LAST_SEQ}</Chip></span>}</td>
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
            <tr><td colSpan={3} style={{ ...td, textAlign: 'right', fontWeight: 600 }}>Total</td><td style={{ ...tdR, fontWeight: 700 }}>{qty}</td></tr>
          </tbody>
        </table>
      </div>
      {modals}
    </div>
  );
}
