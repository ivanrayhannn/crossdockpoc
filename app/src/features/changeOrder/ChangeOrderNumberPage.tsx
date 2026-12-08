import { useMemo, useState, type CSSProperties } from 'react';
import writeExcelFile from 'write-excel-file/browser';
import { getDb, setDb, useDb } from '../asnCrossdock/asnStore';
import { LOGINS, sysLabel, type H0253Row } from '../asnCrossdock/data';
import { MessageDialog, Pager, thGroup, type Dialog } from '../asnCrossdock/ui';
import { card, th, td } from '../asnCrossdock/styles';
import { candidatesOf, changeOrderNo, searchCancelled, XD11_MSG, type CancelRow } from './xd11';

const thC: CSSProperties = { ...th, textAlign: 'center' };
const tdC: CSSProperties = { ...td, textAlign: 'center', whiteSpace: 'nowrap' };
const tdR: CSSProperties = { ...td, textAlign: 'right' };
const mono: CSSProperties = { fontFamily: 'var(--font-mono)' };
const SIX = ['Order Date', 'Customer Order', 'Destination', 'Detail Item No', 'Serial Card No', 'Order Qty'];

/** The 22 data columns of the grid (Item_Desc B16-B37), also the columns of the download. */
function cells(r: CancelRow): (string | number)[] {
  return [
    r.asnNo, r.poNo, r.partNo, r.caseNos.join(', '), r.caseQty, r.orderDt, r.custOrderNo, r.destCd, r.itemNo, r.serialNo, r.orderQty,
    r.rep.orderDt ?? '', r.rep.custOrderNo ?? '', r.rep.destCd ?? '', r.rep.itemNo ?? '', r.rep.serialNo ?? '', r.rep.qty ?? '',
    sysLabel('XDOCK_REPLACEMENT_STS', r.sts).replace(/^\d - /, ''), r.createdBy, r.createdDt, r.changedBy ?? '', r.changedDt ?? '',
  ];
}
const HEADERS = ['ASN No', 'PO No', 'Part No', 'Case No', 'Case QTY', ...SIX.map((x) => `${x} (Cancel)`), ...SIX.map((x) => `${x} (Replacement)`), 'Status', 'Created By', 'Created Date', 'Changed By', 'Changed Date'];

/** XD11 Screen Change Order Number (DR rev 0.1): submitted ASN lines whose customer order was cancelled in GTOPAS get a
 * replacement customer order line of the same quantity. */
export function ChangeOrderNumberPage() {
  const db = useDb();
  const user = LOGINS[0].user;
  const [asnNo, setAsnNo] = useState('');
  const [applied, setApplied] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [size, setSize] = useState(10);
  const [sel, setSel] = useState<string[]>([]);
  const [open, setOpen] = useState<Record<string, boolean>>({});
  const [cand, setCand] = useState<Record<string, string>>({});
  const [dialog, setDialog] = useState<Dialog | null>(null);

  const rows = useMemo(() => (applied === null ? [] : searchCancelled(db, applied)), [db, applied]);
  const found = rows.length > 0;
  const pages = Math.max(1, Math.ceil(rows.length / size));
  const shown = rows.slice((Math.min(page, pages) - 1) * size, Math.min(page, pages) * size);

  const search = () => {
    setApplied(asnNo);
    setPage(1);
    setSel([]);
    setOpen({});
    setCand({});
  };
  const clear = () => {
    setAsnNo('');
    setApplied(null);
    setSel([]);
    setOpen({});
    setCand({});
  };
  const download = async () => {
    const out = sel.length ? rows.filter((r) => sel.includes(r.key)) : rows;
    await writeExcelFile([{ sheet: 'Change Order Number', data: [HEADERS.map((h) => ({ value: h, fontWeight: 'bold' as const })), ...out.map((r) => cells(r).map((v) => ({ value: v })))] }])
      .toFile(`Change_Order_Number_${new Date().toISOString().slice(0, 10)}.xlsx`);
  };
  const change = (row: CancelRow, candidates: H0253Row[]) => {
    const picked = rows.filter((r) => sel.includes(r.key));
    const c = candidates.find((x) => `${x.CUSTOMER_ORDER_NO}|${x.SERIAL_NO}|${x.DESTINATION_CD}|${x.DETAILED_ITEM_NO}` === cand[row.key]);
    if (!picked.length || !c) return setDialog({ kind: 'Error', text: XD11_MSG.noSelect });
    const r = changeOrderNo(getDb(), picked, c, user);
    if ('error' in r) return setDialog({ kind: 'Error', text: r.error });
    setDb(r.db);
    setSel([]);
    setCand({});
  };

  return (
    <div style={{ padding: '18px 24px 24px', display: 'flex', flexDirection: 'column', gap: 14 }}>
      <div>
        <h1 style={{ fontSize: 22, margin: 0 }}>Change Order Number</h1>
        <div style={{ fontSize: 12.5, color: 'var(--color-neutral-700)', marginTop: 3, maxWidth: 860 }}>
          Submitted ASN lines (TB_R_INSTRUCTION_D) whose customer order was cancelled in GTOPAS (UPD_STATUS 2). Tick the rows, expand one and pick a replacement order line of the same quantity
          (received, on hold in ASN Cross Dock Creation), then Change Order No: the replacement is stored on the same rows, the hold of the replacement line is released and its PO mapping removed.
        </div>
      </div>
      <div style={{ ...card, padding: '14px 16px 16px' }}>
        <div style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase', marginBottom: 11 }}>Search criteria</div>
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: 13 }}>
          <div className="field" style={{ width: 240 }}><label>ASN No</label><input className="input" value={asnNo} maxLength={20} onChange={(e) => setAsnNo(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && search()} /></div>
          <span style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
            <button className="btn btn-secondary" disabled={!found} onClick={download}>Download</button>
            <button className="btn btn-secondary" disabled={!found} onClick={clear}>Clear</button>
            <button className="btn btn-primary" onClick={search}>Search</button>
          </span>
        </div>
      </div>
      <div style={{ ...card }}>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', minWidth: 1900, borderCollapse: 'separate', borderSpacing: 0, fontSize: 12.5 }}>
            <thead>
              <tr>
                <th style={{ ...thC, width: 34 }} rowSpan={2}><input type="checkbox" aria-label="Select all" disabled={!found} checked={found && shown.every((r) => sel.includes(r.key))}
                  onChange={(e) => setSel(e.target.checked ? [...new Set([...sel, ...shown.map((r) => r.key)])] : sel.filter((k) => !shown.some((r) => r.key === k)))} /></th>
                <th style={{ ...thC, width: 50 }} rowSpan={2}>Action</th>
                {['ASN No', 'PO No', 'Part No', 'Case No', 'Case QTY'].map((h) => <th key={h} style={thC} rowSpan={2}>{h}</th>)}
                <th style={thGroup} colSpan={6}>Cancel</th>
                <th style={thGroup} colSpan={6}>Replacement</th>
                {['Status', 'Created By', 'Created Date', 'Changed By', 'Changed Date'].map((h) => <th key={h} style={thC} rowSpan={2}>{h}</th>)}
              </tr>
              <tr>{[...SIX, ...SIX].map((h, i) => <th key={i} style={thC}>{h}</th>)}</tr>
            </thead>
            <tbody>
              {!found && <tr><td colSpan={24} style={{ ...td, textAlign: 'center', padding: '28px 16px', color: 'var(--color-neutral-700)' }}>{applied === null ? 'Enter the ASN No and click Search.' : XD11_MSG.noData}</td></tr>}
              {shown.map((r) => {
                const v = cells(r);
                const candidates = open[r.key] ? candidatesOf(db, r) : [];
                return [
                  <tr key={r.key}>
                    <td style={tdC}><input type="checkbox" aria-label={`Select ${r.custOrderNo}`} checked={sel.includes(r.key)} onChange={() => setSel(sel.includes(r.key) ? sel.filter((k) => k !== r.key) : [...sel, r.key])} /></td>
                    <td style={tdC}><button className="btn btn-secondary" style={{ padding: '2px 8px', fontSize: 11 }} aria-label="Expand" onClick={() => setOpen({ ...open, [r.key]: !open[r.key] })}>{open[r.key] ? '▾' : '▸'}</button></td>
                    {v.map((x, i) => (
                      <td key={i} style={i === 3 ? { ...tdC, ...mono } : i === 4 || i === 10 || i === 16 ? tdR : i === 17 ? { ...td, fontWeight: 600, color: r.sts === '1' ? 'var(--color-accent-2-800)' : undefined } : tdC}>
                        {i === 3 ? r.caseNos.map((c) => <div key={c}>{c}</div>) : x}
                      </td>
                    ))}
                  </tr>,
                  open[r.key] && (
                    <tr key={`${r.key}-x`}>
                      <td colSpan={24} style={{ padding: '6px 16px 12px 84px', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-divider)' }}>
                        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 16 }}>
                          <table style={{ width: 760, borderCollapse: 'collapse', fontSize: 12 }}>
                            <thead><tr><th style={{ ...th, background: 'transparent', width: 30 }} />{SIX.map((h) => <th key={h} style={{ ...th, background: 'transparent', textAlign: h === 'Order Qty' ? 'right' : 'center' }}>{h}</th>)}</tr></thead>
                            <tbody>
                              {candidates.length === 0 && <tr><td colSpan={7} style={{ ...td, textAlign: 'center' }}>{XD11_MSG.noData}</td></tr>}
                              {candidates.map((c) => {
                                const k = `${c.CUSTOMER_ORDER_NO}|${c.SERIAL_NO}|${c.DESTINATION_CD}|${c.DETAILED_ITEM_NO}`;
                                return (
                                  <tr key={k}>
                                    <td style={tdC}><input type="checkbox" aria-label={`Replacement ${c.CUSTOMER_ORDER_NO}`} checked={cand[r.key] === k} onChange={() => setCand({ ...cand, [r.key]: cand[r.key] === k ? '' : k })} /></td>
                                    <td style={tdC}>{c.ORDER_DT}</td><td style={tdC}>{c.CUSTOMER_ORDER_NO}</td><td style={tdC}>{c.DESTINATION_CD}</td><td style={tdC}>{c.DETAILED_ITEM_NO}</td><td style={tdC}>{c.SERIAL_NO}</td><td style={tdR}>{c.ORDER_STATUS_QTY}</td>
                                  </tr>
                                );
                              })}
                            </tbody>
                          </table>
                          <button className="btn btn-primary" disabled={!found} onClick={() => change(r, candidates)}>Change Order No</button>
                        </div>
                      </td>
                    </tr>
                  ),
                ];
              })}
            </tbody>
          </table>
        </div>
        <Pager total={rows.length} page={Math.min(page, pages)} size={size} onPage={setPage} onSize={(n) => { setSize(n); setPage(1); }} />
      </div>
      {dialog && <MessageDialog dialog={dialog} onClose={() => setDialog(null)} />}
    </div>
  );
}
