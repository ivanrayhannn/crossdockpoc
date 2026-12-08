import { useRef, useState, type CSSProperties, type ReactNode } from 'react';
import { CUR_PER, DEMAND_MONTHS, DESTINATION_MASTER, fromOraDt, SURR_SYSTEM, SYSTEM } from '../../data/seed';
import { fmtDec } from '../../lib/format';
import type { ActualDemandRow, DestinationRow, LogLine, OrderControlRow } from '../../types';
import { adsKey, BATCH_FN, BATCH_PARAM_USER, ocKey, splitList, xd04Source, xd08Action, xd08Source, type BatchRun, type SyncBatchId } from './syncBatches';
import { addSurrDemand, addSurrDestination, addSurrOrder, orderStsList, resetSyncTables, runSyncBatch, secStamp, useSyncTables, WATERMARK_OF, watermarkOf, type SyncTables } from './syncStore';

/* ---------------------------------------------------------------- styles */

const card: CSSProperties = { border: '1px solid var(--color-divider)', borderRadius: 8, background: 'var(--color-neutral-100)', boxShadow: 'var(--shadow-sm)' };
const th: CSSProperties = { textAlign: 'left', padding: '6px 9px', fontSize: 9.5, letterSpacing: '.06em', textTransform: 'uppercase', color: 'var(--color-neutral-700)', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-neutral-400)', whiteSpace: 'nowrap', position: 'sticky', top: 0 };
const td: CSSProperties = { padding: '5px 9px', borderBottom: '1px solid var(--color-divider)', fontSize: 12, whiteSpace: 'nowrap' };
const mono: CSSProperties = { fontFamily: 'var(--font-mono)', fontSize: 11.5 };
const label: CSSProperties = { fontSize: 10.5, letterSpacing: '.05em', textTransform: 'uppercase', color: 'var(--color-neutral-600)', marginBottom: 2 };
const smallBtn: CSSProperties = { padding: '5px 11px', fontSize: 12.5 };
const smallInput: CSSProperties = { minHeight: 30, padding: '3px 8px', fontSize: 12.5 };

type Tone = 'ok' | 'err' | 'new' | 'upd' | 'off' | 'neutral';
const TONE: Record<Tone, [string, string]> = {
  ok: ['var(--color-accent-2-200)', 'var(--color-accent-2-800)'],
  err: ['var(--color-danger-bg)', 'var(--color-danger)'],
  new: ['var(--color-accent-200)', 'var(--color-accent-800)'],
  upd: ['var(--color-warn-bg)', 'var(--color-warn-fg)'],
  off: ['var(--color-neutral-200)', 'var(--color-neutral-600)'],
  neutral: ['var(--color-neutral-200)', 'var(--color-neutral-700)'],
};
function Badge({ tone, children }: { tone: Tone; children: ReactNode }) {
  const [bg, fg] = TONE[tone];
  return <span style={{ display: 'inline-block', padding: '1px 8px', borderRadius: 999, fontSize: 11, fontWeight: 600, background: bg, color: fg, whiteSpace: 'nowrap' }}>{children}</span>;
}

/* ---------------------------------------------------------------- batch descriptions (DR Gen_Desc) */

interface BatchInfo {
  id: SyncBatchId;
  table: string;
  objective: string;
  trigger: string;
  rule: string;
  consumer: string;
}

const BATCHES: BatchInfo[] = [
  {
    id: 'XD13', table: 'TB_M_H0125_DESTINATION',
    objective: 'Get the destination master (I/F H01-25) from the Surrounding DB into the NSP DB: update existing data and insert new data.',
    trigger: 'Scheduler, timing TBD (Gen_Desc BD26-BE27). Parameters Process ID, Username Dest.Sync.',
    rule: 'Whole table every run, no condition and no TB_M_SYSTEM watermark (Func_Flow BT24-BT25); no row = ERROR (3.b); upsert by DESTINATION_CD, never deletes; CREATED_* / CHANGED_* = Dest.Sync.',
    consumer: 'XD01 destination dropdown / XD03 validation',
  },
  {
    id: 'XD04', table: 'TB_R_ACTUAL_DEMAND_SUMMARY',
    objective: 'Get the actual demand (MAD / DAD per part, buyer, PD, order type and month) from the Surrounding DB into the NSP DB for XD05.',
    trigger: 'Scheduler DAILY, timing TBD (Gen_Desc BD26-BE27); also step 1 of [Calc DAD] on XD01. Username ActDemand.Sync.',
    rule: 'Rows with CREATED_DT > SURR.TB_M_SYSTEM VALUE (RUNNING_DT / ACTUAL_DEMAND_RUNNING_DT / XD04); no row = ERROR (3.b); upsert on GROUPING_BUYER_CD, GROUPING_PD_CD, ORDER_TYPE_GROUP, DEMAND_MONTH_YEAR, PART_NO; then VALUE = SystemDate when the batch started.',
    consumer: 'XD05 DAD Volume Calculation ([Calc DAD])',
  },
  {
    id: 'XD08', table: 'TB_R_H0253_ORDER_CONTROL_PRE',
    objective: 'Get the GTOPAS order control lines (I/F H02-53) into the NSP DB: update data exist and insert new data.',
    trigger: 'Scheduler, timing TBD (Gen_Desc BD25-BE27). Username ActDemand.Sync (Gen_Desc BK31); audit OrderCtrl.Sync (Data_Map AZ61).',
    rule: 'Rows with INTF_UPDATE_DT > SURR.TB_M_SYSTEM VALUE (RUNNING_DT / ORD_CTRL_RUNNING_DT / XD08) AND ORDER_STATUS in ORDER_STS (7;2;6;); ORDER_STATUS 2 / 6 and the 7-column key exists = update UPD_STATUS = A.4 (ORDER_TIME), else insert with HOLD_FLAG / PO_MAPPED_FLAG Null, UPD_STATUS blank; then VALUE = SystemDate when the batch started.',
    consumer: 'XD09 PO mapping ([Generate Draft] on XD10)',
  },
];

const scrollTo = (id: string) => document.getElementById(`si-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });

/* ---------------------------------------------------------------- page */

/** System Integration: the GTOPAS Surrounding DB -> NSP sync batches XD13 / XD04 / XD08 run in the browser (decision D4). */
export function SystemIntegrationPage() {
  const t = useSyncTables();
  return (
    <div style={{ padding: '18px 24px 28px', display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', alignItems: 'flex-end', gap: 16 }}>
        <div>
          <h1 style={{ fontSize: 26, margin: 0 }}>System Integration</h1>
          <div style={{ fontSize: 12.5, color: 'var(--color-neutral-700)', marginTop: 3, maxWidth: 820 }}>
            Data flow from the GTOPAS Surrounding DB to NSP. Each [Run] executes the DR Func_Flow steps on the simulated tables, moves
            the TB_M_SYSTEM watermark and writes the Logging_Message lines to Log Monitoring. Current period N = {CUR_PER}.
          </div>
        </div>
        <button className="btn btn-secondary" style={{ ...smallBtn, marginLeft: 'auto' }} onClick={resetSyncTables} title="Back to the seed tables and watermarks">
          Reset data
        </button>
      </div>
      <Diagram t={t} />
      <SystemPanel />
      {BATCHES.map((b) => <BatchCard key={b.id} info={b} t={t} />)}
    </div>
  );
}

/* ---------------------------------------------------------------- diagram strip */

function Box({ title, sub, tone }: { title: string; sub: string; tone: 'surr' | 'nsp' | 'use' }) {
  const bg = tone === 'surr' ? 'var(--color-neutral-200)' : tone === 'nsp' ? 'var(--color-accent-100)' : 'var(--color-accent-2-200)';
  const bd = tone === 'surr' ? 'var(--color-neutral-400)' : tone === 'nsp' ? 'var(--color-accent-300)' : 'var(--color-accent-2-300)';
  return (
    <div style={{ background: bg, border: `1px solid ${bd}`, borderRadius: 6, padding: '7px 10px', minWidth: 0 }}>
      <div style={{ ...mono, fontWeight: 700, fontSize: 11, overflow: 'hidden', textOverflow: 'ellipsis' }}>{title}</div>
      <div style={{ fontSize: 11, color: 'var(--color-neutral-700)' }}>{sub}</div>
    </div>
  );
}

function Arrow({ text, sub, onClick, run }: { text: string; sub?: string; onClick?: () => void; run?: BatchRun }) {
  return (
    <button onClick={onClick} disabled={!onClick} title={onClick ? `Go to ${text}` : undefined}
      style={{ border: 0, background: 'transparent', cursor: onClick ? 'pointer' : 'default', padding: '0 4px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2, font: 'inherit', color: 'inherit' }}>
      <span style={{ fontSize: 11.5, fontWeight: 700, color: 'var(--color-accent-800)' }}>{text} {run && <Badge tone={run.ok ? 'ok' : 'err'}>{run.ok ? 'OK' : 'ERR'}</Badge>}</span>
      <span style={{ display: 'flex', alignItems: 'center', width: '100%' }}>
        <span style={{ flex: 1, height: 2, background: 'var(--color-accent-600)' }} />
        <span style={{ width: 0, height: 0, borderTop: '5px solid transparent', borderBottom: '5px solid transparent', borderLeft: '8px solid var(--color-accent-600)' }} />
      </span>
      {sub && <span style={{ fontSize: 10.5, color: 'var(--color-neutral-600)' }}>{sub}</span>}
    </button>
  );
}

function Diagram({ t }: { t: SyncTables }) {
  const rows: [BatchInfo, number, number, string][] = [
    [BATCHES[0], t.surrDest.length, t.nspDest.length, 'full load'],
    [BATCHES[1], t.surrAds.length, t.nspAds.length, 'daily, delta (SURR.TB_M_SYSTEM)'],
    [BATCHES[2], t.surrOc.length, t.nspOc.length, 'delta, 7;2;6'],
  ];
  const col = '1fr 130px 1fr 60px 1fr';
  return (
    <div style={{ ...card, padding: '12px 16px' }}>
      <div style={{ display: 'grid', gridTemplateColumns: col, gap: '8px 6px', alignItems: 'center' }}>
        <div style={label}>GTOPAS Surrounding DB</div><div /><div style={label}>NSP DB</div><div /><div style={label}>Consumer</div>
        {rows.map(([b, ns, nn, sub]) => [
          <Box key={`${b.id}s`} title={b.table} sub={`${ns} rows`} tone="surr" />,
          <Arrow key={`${b.id}a`} text={`${b.id} ${BATCH_FN[b.id]}`} sub={sub} run={t.lastRun[b.id]} onClick={() => scrollTo(b.id)} />,
          <Box key={`${b.id}n`} title={b.table} sub={`${nn} rows${b.id === 'XD04' ? ` · TB_R_PART_MAD_RESULT ${t.madResult.length}` : ''}`} tone="nsp" />,
          <Arrow key={`${b.id}c`} text="" />,
          <Box key={`${b.id}u`} title={b.consumer.split(' ')[0]} sub={b.consumer.split(' ').slice(1).join(' ')} tone="use" />,
        ])}
      </div>
    </div>
  );
}

/** TB_M_SYSTEM rows read / written by the sync batches (SURR.TB_M_SYSTEM, CATEGORY layout) and by XD05 (NSP). */
function SystemPanel() {
  useSyncTables();
  const rows = SYSTEM.filter((r) => ['DAD_CALCULATION', 'XD07', 'XD06'].includes(r.SYSTEM_TYPE));
  const item = (k: string, name: string, value: string, remark?: string) => (
    <span key={k} style={{ fontSize: 12 }}>
      <span style={{ ...mono, color: 'var(--color-neutral-600)' }}>{name}</span> = <b style={mono}>{value}</b>
      {remark && <span style={{ color: 'var(--color-neutral-600)' }}> ({remark})</span>}
    </span>
  );
  return (
    <div style={{ ...card, padding: '10px 16px', display: 'flex', flexDirection: 'column', gap: 6 }}>
      <div style={{ fontSize: 12.5, fontWeight: 600 }}>SURR.TB_M_SYSTEM <span style={{ fontWeight: 400, color: 'var(--color-neutral-600)' }}>CATEGORY / SUB_CATEGORY / CD = VALUE (XD04 / XD08; the watermark moves on a successful run)</span></div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px 18px' }}>
        {SURR_SYSTEM.map((r) => item(r.CATEGORY + r.SUB_CATEGORY + r.CD, `${r.CATEGORY} / ${r.SUB_CATEGORY} / ${r.CD}`, r.VALUE, r.REMARK))}
      </div>
      <div style={{ fontSize: 12.5, fontWeight: 600 }}>NSP TB_M_SYSTEM <span style={{ fontWeight: 400, color: 'var(--color-neutral-600)' }}>SYSTEM_TYPE / SYSTEM_CD = SYSTEM_VALUE (XD05; App ID rows of XD07 / XD06 written by [Sync])</span></div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px 18px' }}>
        {rows.map((r) => item(r.SYSTEM_TYPE + r.SYSTEM_CD, `${r.SYSTEM_TYPE} / ${r.SYSTEM_CD}`, r.SYSTEM_VALUE, r.REMARK))}
      </div>
    </div>
  );
}

/* ---------------------------------------------------------------- batch card */

function BatchCard({ info, t }: { info: BatchInfo; t: SyncTables }) {
  const run = t.lastRun[info.id];
  const watermark = info.id === 'XD13' ? '' : watermarkOf(info.id);
  const pending = info.id === 'XD13' ? t.surrDest.length : info.id === 'XD04' ? xd04Source(t.surrAds, watermark).length
    : xd08Source(t.surrOc, watermark, splitList(orderStsList())).length;
  return (
    <section id={`si-${info.id}`} style={{ ...card, padding: '14px 18px', display: 'flex', flexDirection: 'column', gap: 12, scrollMarginTop: 12 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <h2 style={{ fontSize: 18, margin: 0 }}>{info.id} {BATCH_FN[info.id]}</h2>
        {run && <Badge tone={run.ok ? 'ok' : 'err'}>Last run {run.ok ? 'SUCCESS' : 'ERROR'} · {run.endAt}</Badge>}
        <button className="btn btn-primary" style={{ ...smallBtn, marginLeft: 'auto' }} onClick={() => runSyncBatch(info.id, BATCH_PARAM_USER[info.id])}>
          Run {info.id}
        </button>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr 1fr', gap: 14, fontSize: 12.5 }}>
        <div><div style={label}>Objective</div>{info.objective}</div>
        <div><div style={label}>Trigger / schedule</div>{info.trigger}</div>
        <div>
          {info.id === 'XD13' ? (
            <><div style={label}>Watermark</div><span style={{ color: 'var(--color-neutral-600)' }}>None: full table every run</span></>
          ) : (
            <><div style={label}>Watermark (SURR.TB_M_SYSTEM RUNNING_DT / {WATERMARK_OF[info.id].sub} / {WATERMARK_OF[info.id].cd})</div><b style={mono}>{watermark}</b></>
          )}
          <div style={{ marginTop: 4 }}>
            Source rows to read: <b>{pending}</b>
          </div>
        </div>
      </div>
      <div style={{ fontSize: 12, color: 'var(--color-neutral-700)' }}><b>Rule.</b> {info.rule}</div>
      {info.id === 'XD13' && <Xd13Tables t={t} />}
      {info.id === 'XD04' && <Xd04Tables t={t} watermark={watermark} />}
      {info.id === 'XD08' && <Xd08Tables t={t} watermark={watermark} />}
      {run && <RunLog run={run} />}
    </section>
  );
}

function RunLog({ run }: { run: BatchRun }) {
  return (
    <div>
      <div style={label}>Result of the last run: {run.summary}</div>
      <div style={{ padding: '8px 12px', borderRadius: 8, background: 'var(--color-surface)', ...mono, display: 'flex', flexDirection: 'column', gap: 2 }}>
        {run.lines.map((l: LogLine, i) => (
          <div key={i} style={{ display: 'flex', gap: 10, color: l.type === 'Error' ? 'var(--color-danger)' : 'var(--color-neutral-800)' }}>
            <span style={{ width: 40, fontWeight: 700 }}>{l.type}</span>
            <span style={{ width: 28, color: 'var(--color-neutral-600)' }}>{l.no}</span>
            <span>{l.text}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

/** A titled scrolling grid. */
function Grid({ title, note, head, rows, empty = 'No row.' }: { title: string; note?: ReactNode; head: string[]; rows: ReactNode[][]; empty?: string }) {
  return (
    <div style={{ minWidth: 0 }}>
      <div style={{ fontSize: 12.5, fontWeight: 600, marginBottom: 4 }}>{title} {note && <span style={{ fontWeight: 400, color: 'var(--color-neutral-600)' }}>{note}</span>}</div>
      <div style={{ border: '1px solid var(--color-divider)', borderRadius: 8, overflow: 'auto', maxHeight: 240 }}>
        <table style={{ width: '100%', borderCollapse: 'separate', borderSpacing: 0 }}>
          <thead><tr>{head.map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
          <tbody>
            {rows.length === 0 && <tr><td colSpan={head.length} style={{ ...td, textAlign: 'center', color: 'var(--color-neutral-600)', padding: 14 }}>{empty}</td></tr>}
            {rows.map((r, i) => <tr key={i} className="row-hover">{r.map((c, j) => <td key={j} style={td}>{c}</td>)}</tr>)}
          </tbody>
        </table>
      </div>
    </div>
  );
}

const two = { display: 'grid', gridTemplateColumns: 'minmax(0,1fr) minmax(0,1fr)', gap: 14 } as const;
/** Rows written by the last successful run (audit time = batch start), else the most recent ones. */
function written<T>(rows: T[], at: string | undefined, dts: (r: T) => (string | null)[], max = 40): { rows: T[]; note: string } {
  const hit = at ? rows.filter((r) => dts(r).includes(at)) : [];
  if (hit.length) return { rows: hit.slice(0, max), note: `${hit.length} row(s) written by the last run, of ${rows.length}` };
  const last = (r: T) => dts(r).reduce<string>((m, d) => (d && d > m ? d : m), '');
  const recent = [...rows].sort((a, b) => last(b).localeCompare(last(a)));
  return { rows: recent.slice(0, 12), note: `latest 12 of ${rows.length}` };
}

/* ---------------------------------------------------------------- XD13 */

function Xd13Tables({ t }: { t: SyncTables }) {
  const [cd, setCd] = useState('');
  const [name, setName] = useState('');
  const at = t.lastRun.XD13?.ok ? t.lastRun.XD13.startAt : undefined;
  const state = (s: DestinationRow) => {
    const n = t.nspDest.find((r) => r.DESTINATION_CD === s.DESTINATION_CD);
    return !n ? <Badge tone="new">insert</Badge> : n.DESTINATION_NAME_ENG !== s.DESTINATION_NAME_ENG || n.COUNTRY_NAME_ENG !== s.COUNTRY_NAME_ENG ? <Badge tone="upd">update (changed)</Badge> : <Badge tone="upd">update</Badge>;
  };
  const tgt = written(t.nspDest, at, (r) => [r.CREATED_DT, r.CHANGED_DT], 50);
  const add = () => {
    if (!/^\w{7}$/.test(cd) || !name.trim()) return;
    const now = secStamp();
    addSurrDestination({ DESTINATION_CD: cd.toUpperCase(), CUSTOMER_CD: `${cd.slice(0, 5).toUpperCase()}00`, ORDER_TRANSPORTATION_CD: '2', BO_INSTRUCTION_CD: '1', DESTINATION_NAME_ENG: name.trim().toUpperCase(), REGION_CD: '', COUNTRY_NAME_ENG: '', CREATED_BY: 'GTOPAS', CREATED_DT: now, CHANGED_BY: null, CHANGED_DT: null });
    setCd('');
    setName('');
  };
  return (
    <>
      <div style={two}>
        <Grid title="Source: Surrounding TB_M_H0125_DESTINATION" note="(whole table)" head={['Destination', 'Name', 'Country', 'Next run']}
          rows={t.surrDest.map((r) => [<span style={mono}>{r.DESTINATION_CD}</span>, r.DESTINATION_NAME_ENG, r.COUNTRY_NAME_ENG, state(r)])} />
        <Grid title="Target: NSP TB_M_H0125_DESTINATION" note={`(${tgt.note})`} head={['Destination', 'Name', 'Created', 'Changed']}
          rows={tgt.rows.map((r) => [<span style={mono}>{r.DESTINATION_CD}</span>, r.DESTINATION_NAME_ENG, `${r.CREATED_BY} ${r.CREATED_DT}`, r.CHANGED_DT ? `${r.CHANGED_BY} ${r.CHANGED_DT}` : ''])} />
      </div>
      <Helper title="GTOPAS adds a destination" onAdd={add} disabled={!/^\w{7}$/.test(cd) || !name.trim()}>
        <input className="input" style={{ ...smallInput, width: 110 }} maxLength={7} placeholder="Code (7)" value={cd} onChange={(e) => setCd(e.target.value)} />
        <input className="input" style={{ ...smallInput, width: 300 }} placeholder="DESTINATION_NAME_ENG" value={name} onChange={(e) => setName(e.target.value)} />
      </Helper>
    </>
  );
}

function Helper({ title, onAdd, disabled, children }: { title: string; onAdd: () => void; disabled?: boolean; children: ReactNode }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', fontSize: 12.5 }}>
      <span style={{ color: 'var(--color-neutral-700)' }}>{title}:</span>
      {children}
      <button className="btn btn-secondary" style={smallBtn} onClick={onAdd} disabled={disabled}>Add source row</button>
    </div>
  );
}

/* ---------------------------------------------------------------- XD04 */

function Xd04Tables({ t, watermark }: { t: SyncTables; watermark: string }) {
  const parts = useRef([...new Set(t.surrAds.map((r) => r.PART_NO))].sort()).current;
  const [p, setP] = useState(parts[0] ?? '');
  const [dest, setDest] = useState(DESTINATION_MASTER[0]?.DESTINATION_CD ?? '');
  const [grp, setGrp] = useState('N');
  const [ym, setYm] = useState(DEMAND_MONTHS[DEMAND_MONTHS.length - 1]);
  const [mad, setMad] = useState('100');
  const src = xd04Source(t.surrAds, watermark);
  const nspKeys = new Set(t.nspAds.map(adsKey));
  const at = t.lastRun.XD04?.ok ? t.lastRun.XD04.startAt : undefined;
  const tgt = written(t.nspAds, at, (r) => [r.CREATED_DT, r.CHANGED_DT], 60);
  const cols = (r: ActualDemandRow) => [<span style={mono}>{r.PART_NO}</span>, `${r.GROUPING_BUYER_CD}${r.GROUPING_PD_CD}`, r.ORDER_TYPE_GROUP, r.DEMAND_MONTH_YEAR, fmtDec(r.MAD)];
  const add = () => {
    const v = Number(mad);
    if (!p || !dest || !(v >= 0)) return;
    addSurrDemand({ GROUPING_BUYER_CD: dest.slice(0, 5), GROUPING_PD_CD: dest.slice(5), ORDER_TYPE_GROUP: grp, DEMAND_MONTH_YEAR: ym, PART_NO: p, MAD: v, DAD: Math.round((v / 20) * 100) / 100, EM_MS_FLAG: 'M', CREATED_BY: 'SYSTEM', CREATED_DT: secStamp(), CHANGED_BY: null, CHANGED_DT: null });
  };
  return (
    <>
      <div style={two}>
        <Grid title="Source: Surrounding TB_R_ACTUAL_DEMAND_SUMMARY" note={`(${src.length} row(s) with CREATED_DT > ${fromOraDt(watermark)}, of ${t.surrAds.length})`} head={['Part No', 'Buyer+PD', 'Type', 'Month', 'MAD', 'Created', 'Next run']}
          empty="No row since the watermark: the next run ends with ERROR (3.b)."
          rows={src.map((r) => [...cols(r), r.CREATED_DT, nspKeys.has(adsKey(r)) ? <Badge tone="upd">update</Badge> : <Badge tone="new">insert</Badge>])} />
        <Grid title="Target: NSP TB_R_ACTUAL_DEMAND_SUMMARY" note={`(${tgt.note})`} head={['Part No', 'Buyer+PD', 'Type', 'Month', 'MAD', 'Created', 'Changed']}
          rows={tgt.rows.map((r) => [...cols(r), `${r.CREATED_BY} ${r.CREATED_DT}`, r.CHANGED_DT ? `${r.CHANGED_BY} ${r.CHANGED_DT}` : ''])} />
      </div>
      <Helper title="GTOPAS creates a demand row" onAdd={add} disabled={!p || !dest || !(Number(mad) >= 0)}>
        <select className="input" style={{ ...smallInput, width: 140 }} value={p} onChange={(e) => setP(e.target.value)}>{parts.map((x) => <option key={x}>{x}</option>)}</select>
        <select className="input" style={{ ...smallInput, width: 110 }} value={dest} onChange={(e) => setDest(e.target.value)}>{DESTINATION_MASTER.map((d) => <option key={d.DESTINATION_CD}>{d.DESTINATION_CD}</option>)}</select>
        <select className="input" style={{ ...smallInput, width: 60 }} value={grp} onChange={(e) => setGrp(e.target.value)}>{['N', 'S', 'E'].map((x) => <option key={x}>{x}</option>)}</select>
        <select className="input" style={{ ...smallInput, width: 100 }} value={ym} onChange={(e) => setYm(e.target.value)}>{DEMAND_MONTHS.map((x) => <option key={x}>{x}</option>)}</select>
        <input className="input" style={{ ...smallInput, width: 90, textAlign: 'right' }} value={mad} onChange={(e) => setMad(e.target.value)} aria-label="MAD" />
      </Helper>
    </>
  );
}

/* ---------------------------------------------------------------- XD08 */

let orderSeq = 7501400;

function Xd08Tables({ t, watermark }: { t: SyncTables; watermark: string }) {
  const [base, setBase] = useState('');
  const [status, setStatus] = useState('7');
  const [part, setPart] = useState('04000081B0');
  const [dest, setDest] = useState('9718264');
  const [qty, setQty] = useState('30');
  const list = splitList(orderStsList());
  const delta = t.surrOc.filter((r) => r.INTF_UPDATE_DT > fromOraDt(watermark));
  const nspIdx = new Map(t.nspOc.map((r) => [ocKey(r), r]));
  const next = (r: OrderControlRow) => {
    if (!list.includes(r.ORDER_STATUS)) return <Badge tone="off">filtered (status)</Badge>;
    const exists = nspIdx.has(ocKey(r));
    if (xd08Action(r, exists) === 'update') return <Badge tone="upd">update UPD_STATUS = {r.ORDER_TIME}</Badge>;
    return exists ? <Badge tone="upd">insert (key exists: replaced)</Badge> : <Badge tone="new">insert</Badge>;
  };
  const at = t.lastRun.XD08?.ok ? t.lastRun.XD08.startAt : undefined;
  const tgt = written(t.nspOc, at, (r) => [r.CREATE_DT, r.CHANGED_DT], 40);
  const line = (r: OrderControlRow) => [<span style={mono}>{r.CUSTOMER_ORDER_NO}</span>, r.ORDER_DT, <span style={mono}>{r.SHIPPING_PART_NO}</span>, r.DESTINATION_CD, `${r.DETAILED_ITEM_NO}/${r.SERIAL_NO}`, r.ORIGINAL_SHIPPING_QTY, r.ORDER_STATUS];
  const add = () => {
    const now = secStamp();
    const src = base ? t.nspOc.find((r) => ocKey(r) === base) : undefined;
    if (src) {
      addSurrOrder({ ...src, ORDER_STATUS: status, ORDER_STATUS_QTY: status === '2' ? 0 : src.ORIGINAL_SHIPPING_QTY, INTF_UPDATE_DT: now, HOLD_FLAG: null, PO_MAPPED_FLAG: null, UPD_STATUS: null, CREATE_DT: now, CREATE_BY: 'GTOPAS', CHANGED_DT: null, CHANGED_BY: null });
      return;
    }
    orderSeq += 1;
    const q = Math.max(1, Number(qty) || 1);
    addSurrOrder({
      CUSTOMER_CD: `${dest.slice(0, 5)}00`, CUSTOMER_ORDER_NO: `A${orderSeq}`, ORDER_DT: now.slice(0, 10), ORDER_TIME: now.slice(11).replace(/:/g, ''), DESTINATION_CD: dest,
      DETAILED_ITEM_NO: '0001', SHIPPING_PART_NO: part, SERIAL_NO: '0000001', ORIGINAL_SHIPPING_QTY: q, ORDER_STATUS_QTY: q, ORDER_STATUS: status, INTF_UPDATE_DT: now,
      HOLD_FLAG: null, PO_MAPPED_FLAG: null, UPD_STATUS: null, CREATE_DT: now, CREATE_BY: 'GTOPAS', CHANGED_DT: null, CHANGED_BY: null,
    });
  };
  return (
    <>
      <div style={two}>
        <Grid title="Source: Surrounding TB_R_H0253_ORDER_CONTROL_PRE" note={`(${delta.length} row(s) with INTF_UPDATE_DT > ${fromOraDt(watermark)}, of ${t.surrOc.length})`}
          head={['Cust. Order', 'Order Date', 'Part No', 'Dest', 'Item/Serial', 'Qty', 'Status', 'I/F update', 'Next run']}
          empty="No row since the watermark: the next run ends with ERROR (3.b)."
          rows={delta.map((r) => [...line(r), r.INTF_UPDATE_DT, next(r)])} />
        <Grid title="Target: NSP TB_R_H0253_ORDER_CONTROL_PRE" note={`(${tgt.note})`} head={['Cust. Order', 'Order Date', 'Part No', 'Dest', 'Item/Serial', 'Qty', 'Status', 'UPD_STATUS', 'PO mapped', 'Changed']}
          rows={tgt.rows.map((r) => [...line(r), r.UPD_STATUS ?? '', r.PO_MAPPED_FLAG ?? '', r.CHANGED_DT ? `${r.CHANGED_BY} ${r.CHANGED_DT}` : ''])} />
      </div>
      <Helper title="GTOPAS sends an order line" onAdd={add}>
        <select className="input" style={{ ...smallInput, width: 250 }} value={base} onChange={(e) => setBase(e.target.value)} aria-label="Line">
          <option value="">New order line</option>
          {t.nspOc.map((r) => <option key={ocKey(r)} value={ocKey(r)}>Status change of {r.CUSTOMER_ORDER_NO} {r.SHIPPING_PART_NO} {r.DETAILED_ITEM_NO}</option>)}
        </select>
        <select className="input" style={{ ...smallInput, width: 120 }} value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status">
          {[['7', '7 Order'], ['2', '2 Cancel'], ['6', '6 Received'], ['4', '4 (not listed)']].map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
        {!base && (
          <>
            <select className="input" style={{ ...smallInput, width: 130 }} value={part} onChange={(e) => setPart(e.target.value)} aria-label="Part No">
              {['04000081B0', '04009111B0', '04003064BZ', '04111B1A00', '0400312DB0'].map((x) => <option key={x}>{x}</option>)}
            </select>
            <select className="input" style={{ ...smallInput, width: 110 }} value={dest} onChange={(e) => setDest(e.target.value)} aria-label="Destination">
              {DESTINATION_MASTER.map((d) => <option key={d.DESTINATION_CD}>{d.DESTINATION_CD}</option>)}
            </select>
            <input className="input" style={{ ...smallInput, width: 70, textAlign: 'right' }} value={qty} onChange={(e) => setQty(e.target.value)} aria-label="Qty" />
          </>
        )}
      </Helper>
    </>
  );
}
