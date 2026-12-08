import { useState } from 'react';
import { useDb } from './asnStore';
import { supplierLabel, type AsnManifest, type AsnPart } from './data';
import { caseLabelHtml } from './xd10';
import { Chip, downloadFile } from './ui';
import { card, th, td } from './styles';

interface Query {
  asn: string;
  from: string;
  to: string;
  part: string;
}
const EMPTY: Query = { asn: '', from: '', to: '', part: '' };

/** One ASN = the TB_R_DAILY_ORDER_MANIFEST rows (one per sub manifest) sharing an ASN_NO, with their part rows. */
interface Asn {
  asnNo: string;
  manifests: AsnManifest[];
  parts: AsnPart[];
}

/** Screen ASN Inquiry: ASNs submitted from ASN Cross Dock Creation (TB_R_DAILY_ORDER_MANIFEST / _PART), read only. */
export function AsnInquiryPage() {
  const db = useDb();
  const [filter, setFilter] = useState<Query>(EMPTY);
  const [query, setQuery] = useState<Query>(EMPTY);
  const [view, setView] = useState<string | null>(null);

  const asns: Asn[] = [...new Set(db.asnManifest.map((m) => m.ASN_NO))]
    .map((asnNo) => ({ asnNo, manifests: db.asnManifest.filter((m) => m.ASN_NO === asnNo), parts: db.asnPart.filter((p) => p.ASN_NO === asnNo) }))
    .sort((a, b) => b.manifests[0].CREATED_DT.localeCompare(a.manifests[0].CREATED_DT));
  const rows = asns.filter((a) => {
    const m = a.manifests[0];
    if (query.asn && !a.asnNo.toLowerCase().includes(query.asn.toLowerCase())) return false;
    if (query.from && m.DELIVERY_DT_ADJUST < query.from) return false;
    if (query.to && m.DELIVERY_DT_ADJUST > query.to) return false;
    if (query.part && !a.parts.some((p) => p.PART_NO.toLowerCase().includes(query.part.toLowerCase()))) return false;
    return true;
  });
  const qtyOf = (a: Asn) => a.parts.reduce((s, p) => s + p.DELIVERY_QTY, 0);
  const casesOf = (a: Asn) => [...new Set(a.parts.map((p) => p.CASE_NO))];
  const cur = view ? asns.find((a) => a.asnNo === view) : undefined;

  if (cur) {
    const m = cur.manifests[0];
    return (
      <div style={{ padding: '18px 24px 24px', display: 'flex', flexDirection: 'column', gap: 14 }}>
        <div><button className="btn btn-secondary" onClick={() => setView(null)} style={{ fontSize: 12, padding: '4px 12px' }}>← Back to ASN Inquiry</button></div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <h1 style={{ fontSize: 22, margin: 0, fontFamily: 'var(--font-mono)' }}>{cur.asnNo}</h1>
          <Chip tone="ok">STATUS {m.STATUS}</Chip>
        </div>
        <div style={{ ...card, padding: 16, display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, fontSize: 12.5 }}>
          <div><div className="ax-lbl">Supplier · Sub Supplier</div><b>{supplierLabel(m.SUPPLIER_CD, m.SUPPLIER_PLANT)} · {supplierLabel(m.SUB_SUPP_CD, m.SUB_SUPP_PLANT)}</b><div className="ax-muted">{m.SUPPLIER_NAME}</div></div>
          <div><div className="ax-lbl">Delivery Date · Route · Rit</div><b>{m.DELIVERY_DT_ADJUST} · {m.SUB_ROUTE_CD} · {m.SUB_ROUTE_SEQ}</b></div>
          <div><div className="ax-lbl">Sub Manifest No</div><b>{cur.manifests.map((x) => x.SUB_MANIFEST_NO).join(', ')}</b></div>
          <div><div className="ax-lbl">Cases · Qty · Created</div><b>{casesOf(cur).length} cases · {qtyOf(cur)} pcs</b><div className="ax-muted">{m.CREATED_BY} · {m.CREATED_DT}</div></div>
        </div>
        <div style={{ ...card }}>
          <div style={{ display: 'flex', alignItems: 'center', padding: '10px 16px', borderBottom: '1px solid var(--color-divider)' }}>
            <span style={{ fontSize: 12.5, fontWeight: 600, marginRight: 'auto' }}>TB_R_DAILY_ORDER_PART</span>
            <button className="btn btn-secondary" onClick={() => downloadFile(`CaseLabel_${cur.asnNo}.html`, caseLabelHtml(casesOf(cur), m.DOCK_CD), 'text/html')}>Download Case Label</button>
          </div>
          <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, fontSize: 12.5 }}>
            <thead><tr>{['Sub Manifest No', 'Item', 'Case No', 'Part No', 'Part Name', 'PO No', 'Manifest No', 'Manifest Item', 'Delivery Qty'].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
            <tbody>
              {cur.parts.map((p) => (
                <tr key={`${p.SUB_MANIFEST_NO}|${p.SUB_MANIFEST_ITEM}`}>
                  <td style={td}>{p.SUB_MANIFEST_NO}</td><td style={td}>{p.SUB_MANIFEST_ITEM}</td><td style={{ ...td, fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{p.CASE_NO}</td>
                  <td style={{ ...td, fontFamily: 'var(--font-mono)' }}>{p.PART_NO}</td><td style={td}>{p.PART_NAME}</td><td style={td}>{p.PO_NO}</td><td style={td}>{p.MANIFEST_NO}</td><td style={td}>{p.MANIFEST_ITEM}</td>
                  <td style={{ ...td, textAlign: 'right', fontWeight: 600 }}>{p.DELIVERY_QTY}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  }

  return (
    <div style={{ padding: '18px 24px 24px', display: 'flex', flexDirection: 'column', gap: 14 }}>
      <div>
        <h1 style={{ fontSize: 22, margin: 0 }}>ASN Inquiry</h1>
        <div style={{ fontSize: 12.5, color: 'var(--color-neutral-700)', marginTop: 3 }}>ASNs submitted in ASN Cross Dock Creation (TB_R_DAILY_ORDER_MANIFEST / TB_R_DAILY_ORDER_PART).</div>
      </div>
      <div style={{ ...card, padding: '14px 16px 16px' }}>
        <div style={{ fontSize: 10.5, fontWeight: 600, letterSpacing: '.04em', textTransform: 'uppercase', marginBottom: 11 }}>Search criteria</div>
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: 13 }}>
          <div className="field" style={{ width: 220 }}><label>ASN No</label><input className="input" value={filter.asn} onChange={(e) => setFilter({ ...filter, asn: e.target.value })} onKeyDown={(e) => e.key === 'Enter' && setQuery(filter)} /></div>
          <div className="field" style={{ width: 160 }}><label>Delivery Date - From</label><input className="input" type="date" value={filter.from} onChange={(e) => setFilter({ ...filter, from: e.target.value })} /></div>
          <div className="field" style={{ width: 160 }}><label>To</label><input className="input" type="date" value={filter.to} onChange={(e) => setFilter({ ...filter, to: e.target.value })} /></div>
          <div className="field" style={{ width: 170 }}><label>Part No</label><input className="input" value={filter.part} onChange={(e) => setFilter({ ...filter, part: e.target.value })} onKeyDown={(e) => e.key === 'Enter' && setQuery(filter)} /></div>
          <span style={{ marginLeft: 'auto', display: 'flex', gap: 8 }}>
            <button className="btn btn-secondary" onClick={() => { setFilter(EMPTY); setQuery(EMPTY); }}>Reset</button>
            <button className="btn btn-primary" onClick={() => setQuery(filter)}>Search</button>
          </span>
        </div>
      </div>
      <div style={{ ...card, overflow: 'hidden' }}>
        <div style={{ padding: '10px 16px', borderBottom: '1px solid var(--color-divider)', fontSize: 12.5, fontWeight: 600 }}>ASN list <span style={{ fontWeight: 400, color: 'var(--color-neutral-600)', fontSize: 11.5 }}>{rows.length} ASN</span></div>
        {rows.length === 0 ? (
          <div style={{ padding: '40px 24px', textAlign: 'center', fontSize: 13 }}>No ASN matches this search.</div>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0, fontSize: 12.5 }}>
            <thead><tr>{['ASN No', 'ASN Date', 'Supplier', 'Sub Supplier', 'Delivery Date', 'Route', 'Rit', 'Part No', 'Cases', 'Qty', 'Status', 'Created'].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
            <tbody>
              {rows.map((a) => {
                const m = a.manifests[0];
                return (
                  <tr key={a.asnNo}>
                    <td style={td}><a href="#" onClick={(e) => { e.preventDefault(); setView(a.asnNo); }} style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{a.asnNo}</a></td>
                    <td style={td}>{m.ASN_DATE}</td>
                    <td style={td}>{supplierLabel(m.SUPPLIER_CD, m.SUPPLIER_PLANT)}</td>
                    <td style={td}>{supplierLabel(m.SUB_SUPP_CD, m.SUB_SUPP_PLANT)}</td>
                    <td style={td}>{m.DELIVERY_DT_ADJUST}</td>
                    <td style={td}>{m.SUB_ROUTE_CD}</td>
                    <td style={td}>{m.SUB_ROUTE_SEQ}</td>
                    <td style={{ ...td, fontFamily: 'var(--font-mono)' }}>{[...new Set(a.parts.map((p) => p.PART_NO))].join(', ')}</td>
                    <td style={td}>{casesOf(a).length}</td>
                    <td style={td}>{qtyOf(a)}</td>
                    <td style={td}><Chip tone="ok">{m.STATUS}</Chip></td>
                    <td style={td}>{m.CREATED_BY}<div className="ax-muted">{m.CREATED_DT}</div></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
