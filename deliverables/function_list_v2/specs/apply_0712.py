"""7-Dec: the final ERD (erd/final, 2-Dec) is the reference. Every table of the ERD in the specs takes the columns, order, types and
PK of the ERD (erd/final/erd_tables.py); the views of XD06 / XD07 follow the new staging columns.
Staging rules of the final ERD: PK = business key + ACTION, no STG_ID; one row per PK: a new change of a key writes the row of its PK
again, also a sent row (SYNC_STATUS back to 0); an unsent row of the key with another ACTION is deleted; ROW_ORDER from ACTION.
Export: PART_NO with "-" (PK, FK), NSP_PART_NO without "-" (file Part No.), MAX_SHIPPING_BOX_PCS; no UPLOAD_ID in the staging tables.
TB_H_PART_CANDIDATE: PK PART_NO, PERIOD, EVENT_TYPE (no HIST_ID, no ORDER_TYPE)."""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'erd', 'final'))
import erd_tables  # noqa: E402

spec_ = importlib.util.spec_from_file_location('tp2', os.path.join(HERE, '..', 'erd', 'proposal_staging_sync', 'build_table_proposal_v2.py'))
tp = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(tp)
VIEW = {name: (purpose, desc, rows) for name, purpose, desc, rows in tp.VIEWS}

D = '07-Dec-26'
K, E, G = 'TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT', 'TB_H_STG_GTOPAS'
STG = (K, E, G)
REV = {'XD01': '0.18', 'XD02': '0.9', 'XD03': '0.9', 'XD04': '0.2', 'XD05': '0.11', 'XD06': '1.4', 'XD07': '1.6', 'XD08': '0.2', 'XD13': '0.2'}
NOTE_STG = ('Final ERD (2-Dec) as the reference: tables, column types and PK as in the ERD. Staging PK = business key + ACTION, no STG_ID '
            '(and no UPLOAD_ID): a new change of a key writes the row of its PK again, also a sent row (SYNC_STATUS back to 0); one unsent row per key; '
            'Export PART_NO with "-", NSP_PART_NO without "-", MAX_SHIPPING_BOX_PCS. SQL: prepare_code/sql/crossdock_staging_sync.sql.')
NOTE_VIEW = ' Views: ROW_ORDER from ACTION (DELETE 1, EDIT 2, ADD 3, then DEST_CODE); no STG_ID column.'
NOTE_OTHER = 'Final ERD (2-Dec) as the reference: tables, column names, types and PK as in the ERD (audit columns CREATED_* / CHANGED_*).'

ONE_ROW = ('One row per PK (final ERD): the PK of a staging row is the key + ACTION (Kanban PART_NO + PERIOD + ACTION; Export PERIOD + PART_NO + '
           'DEST_CODE + BUYER_PD + ORDER_TYPE + ACTION; GTOPAS PERIOD + P_NO + DESTINATION_CODE + ACTION), no running number. A new change of the key '
           'writes the row of its PK again (value, OPERATION_TYPE, SYNC_STATUS 0, SYNC_DT NULL, CHANGED_BY / CHANGED_DT), also when that row was sent '
           '(the sent values are gone); an unsent row of the key with another ACTION is deleted, so a key has at most one row with SYNC_STATUS 0; a change '
           'back to the values of the sent row of the period deletes the unsent row (nothing to send). TB_H_PART_CANDIDATE keeps every change.')
TEXT = [
    ('One unsent row per key: a key has at most one row with SYNC_STATUS 0. A new change of the key updates that row (value, ACTION, OPERATION_TYPE, '
     'CHANGED_BY / CHANGED_DT); a change back to the value already sent for the period deletes it (nothing to send); a sent row (SYNC_STATUS 1) is never '
     'changed, the next change inserts a new row. Keys: Kanban PERIOD + PART_NO; Export PERIOD + NSP_PART_NO + DEST_CODE + ORDER_TYPE; GTOPAS PERIOD + '
     'P_NO + DESTINATION_CODE. TB_H_PART_CANDIDATE keeps every change.', ONE_ROW),
    ('Inside a file, per part, rows going down or DELETE (ROW_ORDER 1) come before rows going up or ADD (ROW_ORDER 2).',
     'Inside a file, per part, ROW_ORDER comes from ACTION: DELETE (1), then EDIT (2), then ADD (3), then DEST_CODE (the value sent before is not kept '
     'in the final ERD). One destination going down and another going up are both EDIT: their order follows DEST_CODE and AP POLE can reject the file.'),
    ('The unsent row of the same key (SYNC_STATUS 0) takes the new value; it is deleted when the value is back to the value already sent.',
     'The row of the PK (key + ACTION) is written again with the new value and SYNC_STATUS 0, also a sent row; an unsent row of the key with another '
     'ACTION is deleted; the unsent row is deleted when the value is back to the values sent.'),
    ('OPERATION_TYPE compares the new Max with the last Max sent to AP POLE (same period, else the latest earlier period)',
     'OPERATION_TYPE compares the new Max with the Max of the row before the save (the sent row of the PK, the unsent row of the key, else the last row '
     'sent for the part)'),
    ('ROW_ORDER = 1 when MAX_SHIPPING_BOX_RCS is lower than the value sent before for the key (same period, else the latest earlier period), else 2.',
     'ROW_ORDER from ACTION: DELETE 1, EDIT 2, ADD 3, then DEST_CODE (the value sent before is not kept in the final ERD).'),
    ('ORDER BY PERIOD, NSP_PART_NO, ROW_ORDER, STG_ID.', 'ORDER BY PERIOD, PART_NO, ROW_ORDER, DEST_CODE.'),
    ('Inside an Export file, per part: rows going down or DELETE (ROW_ORDER 1) first, then up or ADD (ROW_ORDER 2).',
     'Inside an Export file, per part: DELETE (ROW_ORDER 1), then EDIT (2), then ADD (3), then DEST_CODE. A destination going down and another going '
     'up (both EDIT) follow DEST_CODE: AP POLE can reject the file.'),
    ('Inside a file the total first goes down, then up to the end value, so it never passes the Max.',
     'Inside a file DELETE rows come first, then EDIT, then ADD; two EDIT rows of one part (one down, one up) follow DEST_CODE, so the total can pass '
     'the Max and AP POLE rejects the file (known result of the final ERD, shown in the simulation).'),
    ('Export rows of the run with FILE_NO (1 EXPORT_PRE / 3 EXPORT_POST) and ROW_ORDER',
     'Export rows of the run with FILE_NO (1 EXPORT_PRE / 3 EXPORT_POST) and ROW_ORDER (from ACTION)'),
    ('MAX_SHIPPING_BOX_RCS', 'MAX_SHIPPING_BOX_PCS'),
    ('(SOURCE UPLOAD, UPLOAD_ID)', '(SOURCE UPLOAD)'),
    ('SOURCE UPLOAD, UPLOAD_ID of the upload.', 'SOURCE UPLOAD (the staging tables keep no upload ID in the final ERD).'),
    ('[Re-send last Sync] before the next [Sync]: the same SYNC_DT, the same rows and order.',
     '[Re-send last Sync] before the next [Sync]: the same SYNC_DT and the rows still in that run (final ERD: a row written again by a save after '
     'the [Sync] leaves the run).'),
    ('TB_R_ACTUAL_DEMAND_SUMMARY (NSP) (CREATE_DT later than', 'TB_R_ACTUAL_DEMAND_SUMMARY (NSP) (CREATED_DT later than'),
    ('Max CREATE_DT of TB_R_ACTUAL_DEMAND_SUMMARY (NSP)', 'Max CREATED_DT of TB_R_ACTUAL_DEMAND_SUMMARY (NSP)'),
    ('when the NSP table has new data (CREATE_DT later than', 'when the NSP table has new data (CREATED_DT later than'),
    ('when the NSP table has new rows (CREATE_DT later than', 'when the NSP table has new rows (CREATED_DT later than'),
    ('[Sync] takes the time of the click once (SYNC_DT, to the second)',
     '[Sync] takes the time of the click once (SYNC_DT, to the second; ERD type date: to confirm)'),
]

AUDIT_REN = {'CREATE_BY': 'CREATED_BY', 'CREATE_DT': 'CREATED_DT', 'UPDATE_BY': 'CHANGED_BY', 'UPDATE_DT': 'CHANGED_DT'}
PK_FIELDS = {K: ['PART_NO', 'PERIOD', 'ACTION'], E: ['PERIOD', 'PART_NO', 'DEST_CODE', 'BUYER_PD', 'ORDER_TYPE', 'ACTION'],
             G: ['PERIOD', 'P_NO', 'DESTINATION_CODE', 'ACTION']}


def text(o):
    if isinstance(o, dict):
        return {k: text(v) for k, v in o.items()}
    if isinstance(o, list):
        return [text(v) for v in o]
    if isinstance(o, str):
        for a, b in TEXT:
            o = o.replace(a, b)
    return o


def order(maps, table):
    """mappings in the column order of the ERD (unknown fields last)."""
    cols = [c[0] for c in erd_tables.table(table)['columns']]
    return sorted(maps, key=lambda m: cols.index(m['dest_field']) if m['dest_field'] in cols else len(cols))


def stg_block(b):
    dest = b['destination']
    t, op = dest['table'], dest['operation']
    maps = [m for m in b['mappings'] if m['dest_field'] not in ('STG_ID', 'UPLOAD_ID')]
    for m in maps:
        if m['dest_field'] == 'MAX_SHIPPING_BOX_RCS':
            m['dest_field'] = 'MAX_SHIPPING_BOX_PCS'
    if t == E:   # the ERD swaps the two part numbers: PART_NO with "-" (key), NSP_PART_NO without "-" (file)
        for m in maps:
            if m['dest_field'] == 'NSP_PART_NO' and 'With' in m['description']:
                m['dest_field'] = 'PART_NO*'
            elif m['dest_field'] == 'PART_NO' and 'Without' in m['description']:
                m['dest_field'] = 'NSP_PART_NO'
        for m in maps:
            if m['dest_field'] == 'PART_NO*':
                m['dest_field'] = 'PART_NO'
    d = dest.get('description', '')
    if op == 'Insert' and 'SP_STG_WRITE' in d:
        dest['description'] = d.replace('(when the key has no unsent row yet)', '(when the row of the PK, key + ACTION, does not exist yet)')
        if t == G and not any(m['dest_field'] == 'TB_M_PART_CANDIDATE_DESTORDER_TYPE' for m in maps):
            maps.append({'source_field': 'ORDER_TYPE', 'dest_field': 'TB_M_PART_CANDIDATE_DESTORDER_TYPE',
                         'description': 'Order Type of the Export row that wrote the row (column added by the ERD tool)'})
        maps = order(maps, t)
    elif op == 'Update' and 'SP_STG_WRITE' in d:
        dest['description'] = ('SP_STG_WRITE: the row of the PK (key + ACTION) exists: it is written again, also when it was sent '
                               '(SYNC_STATUS 1 -> 0, SYNC_DT NULL: the sent values are gone)')
        dest['keys'] = [{'field': f, 'value': 'Of the key; ACTION of this change' if f == 'ACTION' else 'Of the key'} for f in PK_FIELDS[t]]
        maps = [m for m in maps if m['dest_field'] != 'ACTION']
        for m in maps:
            if m['dest_field'] == 'OPERATION_TYPE':
                m['description'] = 'Against the Max of the row before the save (the sent row of the PK, the unsent row of the key, else the last row sent)'
        maps += [{'source_field': '-', 'dest_field': 'SYNC_STATUS', 'description': "'0'"},
                 {'source_field': '-', 'dest_field': 'SYNC_DT', 'description': 'NULL'}]
        if t == G:
            maps.append({'source_field': 'ORDER_TYPE', 'dest_field': 'TB_M_PART_CANDIDATE_DESTORDER_TYPE', 'description': 'Order Type of the Export row'})
        maps = order(maps, t)
    elif op == 'Delete' and 'SP_STG_WRITE' in d:
        dest['description'] = ('SP_STG_WRITE: the unsent row (SYNC_STATUS 0) of the key when another ACTION is written (one unsent row per key), or '
                               'when the value is back to the values of the sent row of the period'
                               + (' (Kanban: also the header 5 when no Export row of the part + period waits)' if t == K else ''))
        maps = [{'source_field': '-', 'dest_field': f, 'description': 'Unsent row (SYNC_STATUS 0) of the key' if f != 'ACTION' else 'ACTION of the unsent row'}
                for f in PK_FIELDS[t]]
    b['mappings'] = maps
    return b


def blocks(s):
    for b in s.get('data_map', {}).get('blocks', []):
        dest = b.get('destination') or {}
        t = dest.get('table')
        if t in STG:
            stg_block(b)
        elif t == 'TB_H_PART_CANDIDATE':
            b['mappings'] = [m for m in b['mappings'] if m['dest_field'] not in ('HIST_ID', 'ORDER_TYPE')]
        elif isinstance(dest, dict) and 'LLM9Q880' in str(t):
            for m in b['mappings']:
                if m['source_field'] == 'PART_NO' and 'Without' in m['description']:
                    m['source_field'] = 'NSP_PART_NO'
                if m['source_field'] == 'MAX_SHIPPING_BOX_RCS':
                    m['source_field'] = 'MAX_SHIPPING_BOX_PCS'
        base = t.replace(' (NSP)', '') if isinstance(t, str) else None
        if base in erd_tables.ERD and base not in STG:   # NSP copy of an ERD table: columns of the ERD only
            cols = [c[0] for c in erd_tables.ERD[base]['cols']]
            ren = {o: n for o, n in AUDIT_REN.items() if n in cols and o not in cols}
            for m in b['mappings']:
                f = m['dest_field']
                m['dest_field'] = ' / '.join(ren.get(x, x) for x in f.split(' / '))
            for k in dest.get('keys', []):
                k['field'] = ren.get(k['field'], k['field'])
            b['mappings'] = [m for m in b['mappings'] if m['dest_field'] == '-' or all(x in cols for x in m['dest_field'].split(' / '))]


def tables(s):
    spec_cols = {t['name']: {c[0]: c for c in t['columns']} for t in s['tables']}
    for t in s['tables']:
        n = t['name']
        if n in erd_tables.ERD:
            new = erd_tables.table(n, spec_cols[n])
            t['columns'] = new['columns']
            if new['description']:
                t['description'] = new['description']
        elif n in VIEW:
            purpose, desc, rows = VIEW[n]
            t['columns'] = [[c, typ, '', 'Y', (f'{fc}: ' if fc else 'Helper, not written: ') + (f'{d}. ' if d else '') + f'Source: {src}']
                            for c, typ, src, fc, d in rows]
            t['description'] = f'View ({purpose}). {desc}'


def appendix(s):
    """XD01 copies the TB_H_PART_CANDIDATE columns in its operation section (table after the heading of the history)."""
    h = erd_tables.table('TB_H_PART_CANDIDATE', {c[0]: c for t in s['tables'] if t['name'] == 'TB_H_PART_CANDIDATE' for c in t['columns']})
    for o in s.get('operation', []):
        if o.get('type') == 'table' and o.get('rows') and o['rows'][0][:1] == ['HIST_ID']:
            o['rows'] = [list(c) for c in h['columns']]


for fid, no in REV.items():
    p = os.path.join(HERE, f'{fid}_spec.json')
    s = json.load(open(p))
    if any(r['date'] == D and r['description'].startswith('Final ERD (2-Dec) as the reference') for r in s['revisions']):
        continue
    has_stg = any(t['name'] in STG for t in s['tables'])
    has_view = any(t['name'] in VIEW for t in s['tables'])
    if fid == 'XD01':
        appendix(s)
    tables(s)
    blocks(s)
    s = {k: (text(v) if k not in ('revisions', 'tables', 'header') else v) for k, v in s.items()}
    note = (NOTE_STG + (NOTE_VIEW if has_view else '')) if has_stg else NOTE_OTHER
    s['revisions'].append({'revision': no, 'author': 'FID Rayhan', 'date': D, 'reviewed_by': '', 'description': note})
    s['header']['updated_date'] = D
    s['header']['updated_by'] = 'FID Rayhan'
    json.dump(s, open(p, 'w'), indent=1, ensure_ascii=False)
    print('patched', fid)
