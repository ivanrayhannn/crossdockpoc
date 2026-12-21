"""XD11 Change Order Number: simulation data on the tables of the final ERD (2-Dec-2026).

The final ERD has no TB_R_INSTRUCTION and no TB_H_CROSSDOCK_ORDER_CHANGE (UISS XD11 still names them). It has
TB_R_INSTRUCTION_H (one row per unit) and TB_R_INSTRUCTION_D, whose key holds the customer order line, plus the columns
*_REPLACEMENT and REPLACEMENT_STS. This simulation keeps the key of a cancelled row (it is part of the PK) and writes the
replacement line into those columns. TB_R_INSTRUCTION_D has one row per pc (table concept of the DR XD09, 11-Nov).

Timeline (supplier 5001 plant 1, PART-X and PART-Y, 6 pcs/case):
  19-Oct XD08: CO-14104 and CO-14109 cancelled in ASN0003, 6 of 8 pcs of CO-B cancelled in ASN00020 -> 3 rows, waiting.
  21-Oct XD08: candidates CO-14111 (PART-X), CO-E and CO-F (PART-Y).
  21-Oct XD11: DS01 moves CO-14104 -> CO-14111; DS02 had CO-14111 ticked for CO-14109 -> MSG4, nothing saved.
               DS01 moves CO-B 6 -> CO-E 4 (case 2) + CO-F 2 (case 1, 2 of its 4 pcs).
  22-Oct XD08: candidate CO-14116 (PART-X); DS02 moves CO-14109 -> CO-14116. List empty (MSG1).

Outputs: XD11_Simulation_Change_Order_Number.xlsx and XD11_simulation_data.sql (SQLite: DDL, data, list query, writes of
[Yes]); the SQL is run in SQLite and must give the same list and the same rows as the Python model.
Run: python3 build_sim_xd11.py
"""
import copy
import json
import os
import sqlite3

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
ERD = {t['name']: t for t in json.load(open(os.path.join(HERE, '..', 'erd', 'final', 'erd_final.json'), encoding='utf-8'))}
OUT = os.path.join(HERE, 'XD11_Simulation_Change_Order_Number.xlsx')
OUT_SQL = os.path.join(HERE, 'XD11_simulation_data.sql')

SUP, PLANT = '5001', '1'
KR, JP, TW, TH = '9715310', '9722D10', '9811110', '9655510'
CUST = {KR: '9715300', JP: '9722D00', TW: '9811100', TH: '9655500'}
NAME = {KR: 'Korea', JP: 'Japan', TW: 'Taiwan', TH: 'Thailand'}
TIME = '080000'
FK_CUST, FK_TIME = 'TB_R_H0253_ORDER_CONTROL_PRECUSTOMER_CD', 'TB_R_H0253_ORDER_CONTROL_PREORDER_TIME'

# ---------- columns (final ERD names) ----------
H253_COLS = ['CUSTOMER_CD', 'CUSTOMER_ORDER_NO', 'ORDER_DT', 'ORDER_TIME', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SHIPPING_PART_NO',
             'SERIAL_NO', 'ORIGINAL_SHIPPING_QTY', 'ORDER_STATUS_QTY', 'ORDER_STATUS', 'HOLD_FLAG', 'PO_MAPPED_FLAG', 'UPD_STATUS',
             'CREATE_BY', 'CREATE_DT', 'CHANGED_BY', 'CHANGED_DT']
H253_PK = ['CUSTOMER_CD', 'CUSTOMER_ORDER_NO', 'ORDER_DT', 'ORDER_TIME', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SHIPPING_PART_NO', 'SERIAL_NO']
INSH_COLS = ['ORDER_DT', 'SHIPPING_PART_NO', 'SUPPLIER_CD', 'SUPPLIER_PLANT', 'ORDER_STATUS_QTY', 'SUB_SUPP_CD', 'SUB_SUPP_PLANT', 'CASE',
             'DELIVERY_DATE', 'SUB_ROUTE_CD', 'SUB_ROUTE_SEQ', 'SUBMIT_ASN_STS', 'HOLD_STS', 'ALREADY_SUBMIT_STS',
             'CREATED_BY', 'CREATED_DT', 'CHANGED_BY', 'CHANGED_DT']
REPL = ['ORDER_DT_REPLACEMENT', 'CUSTOMER_ORDER_NO_REPLACEMENT', 'DESTINATION_CD_REPLACEMENT', 'DETAILED_ITEM_NO_REPLACEMENT',
        'SERIAL_NO_REPLACEMENT', 'ORDER_STATUS_QTY_REPLACEMENT', 'REPLACEMENT_STS']
INSD_COLS = ['ORDER_DT', 'SHIPPING_PART_NO', 'SUPPLIER_CD', 'SUPPLIER_PLANT', 'CUSTOMER_ORDER_NO', 'DESTINATION_CD', 'DETAILED_ITEM_NO',
             'SERIAL_NO', 'SEQ_NO', FK_CUST, FK_TIME, 'ORDER_STATUS_QTY', 'PO_NO', 'PO_ITEM', 'MANIFEST_NO', 'MANIFEST_ITEM',
             'PO_QTY', 'REMAINING_QTY', 'CASE_NO', 'PO_STS', 'HOLD_STS', 'ALREADY_SUBMIT_STS', 'ASN_NO', 'SUB_MANIFEST_NO'] + REPL + [
             'CREATED_BY', 'CREATED_DT', 'CHANGED_BY', 'CHANGED_DT']
INSD_PK = ['ORDER_DT', 'SHIPPING_PART_NO', 'SUPPLIER_CD', 'SUPPLIER_PLANT', 'CUSTOMER_ORDER_NO', 'DESTINATION_CD', 'DETAILED_ITEM_NO',
           'SERIAL_NO', 'SEQ_NO']
# columns shown in the sheets for TB_R_INSTRUCTION_D (the other columns are in sheet Tables and in the SQL)
INSD_SHOW = ['ORDER_DT', 'SHIPPING_PART_NO', 'CUSTOMER_ORDER_NO', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SERIAL_NO', 'SEQ_NO',
             'ORDER_STATUS_QTY', 'PO_NO', 'CASE_NO', 'ASN_NO'] + REPL + ['CHANGED_BY', 'CHANGED_DT']
H253_SHOW = ['CUSTOMER_CD', 'CUSTOMER_ORDER_NO', 'ORDER_DT', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SHIPPING_PART_NO', 'SERIAL_NO',
             'ORDER_STATUS_QTY', 'ORDER_STATUS', 'HOLD_FLAG', 'PO_MAPPED_FLAG', 'UPD_STATUS', 'CHANGED_BY', 'CHANGED_DT']


# ---------- data ----------
def h253(co, d, part, qty, od, serial='0000001', st='7', hold='N', mapped='N', upd=None, orig=None, by='XD08BATCH', dt=None):
    return {'CUSTOMER_CD': CUST[d], 'CUSTOMER_ORDER_NO': co, 'ORDER_DT': od, 'ORDER_TIME': TIME, 'DESTINATION_CD': d, 'DETAILED_ITEM_NO': '0001',
            'SHIPPING_PART_NO': part, 'SERIAL_NO': serial, 'ORIGINAL_SHIPPING_QTY': orig or qty, 'ORDER_STATUS_QTY': qty, 'ORDER_STATUS': st,
            'HOLD_FLAG': hold, 'PO_MAPPED_FLAG': mapped, 'UPD_STATUS': upd, 'CREATE_BY': 'XD08BATCH', 'CREATE_DT': od + ' 22:00',
            'CHANGED_BY': by, 'CHANGED_DT': dt}


def ins_h(od, part, qty, cases, deliv):
    return {'ORDER_DT': od, 'SHIPPING_PART_NO': part, 'SUPPLIER_CD': SUP, 'SUPPLIER_PLANT': PLANT, 'ORDER_STATUS_QTY': qty, 'SUB_SUPP_CD': None,
            'SUB_SUPP_PLANT': None, 'CASE': cases, 'DELIVERY_DATE': deliv, 'SUB_ROUTE_CD': 'SD01', 'SUB_ROUTE_SEQ': '1', 'SUBMIT_ASN_STS': 'Y',
            'HOLD_STS': 'N', 'ALREADY_SUBMIT_STS': 'Y', 'CREATED_BY': 'S5001', 'CREATED_DT': deliv + ' 07:30', 'CHANGED_BY': None, 'CHANGED_DT': None}


def ins_d(od, part, cases, by, dt):
    """cases: list of (case_no, asn, po, manifest, [(customer order, dest, pcs), ...]); one row per pc, SEQ_NO 1.. per unit."""
    rows, seq = [], 0
    for case_no, asn, po, mf, lines in cases:
        for co, d, pcs in lines:
            for _ in range(pcs):
                seq += 1
                r = {'ORDER_DT': od, 'SHIPPING_PART_NO': part, 'SUPPLIER_CD': SUP, 'SUPPLIER_PLANT': PLANT, 'CUSTOMER_ORDER_NO': co,
                     'DESTINATION_CD': d, 'DETAILED_ITEM_NO': '0001', 'SERIAL_NO': '0000001', 'SEQ_NO': f'{seq:04d}', FK_CUST: CUST[d],
                     FK_TIME: TIME, 'ORDER_STATUS_QTY': 1, 'PO_NO': po, 'PO_ITEM': '0001', 'MANIFEST_NO': mf, 'MANIFEST_ITEM': '0001',
                     'PO_QTY': 1, 'REMAINING_QTY': 0, 'CASE_NO': case_no, 'PO_STS': '6', 'HOLD_STS': 'N', 'ALREADY_SUBMIT_STS': 'Y',
                     'ASN_NO': asn, 'SUB_MANIFEST_NO': mf + '-S1', 'CREATED_BY': by, 'CREATED_DT': dt, 'CHANGED_BY': None, 'CHANGED_DT': None}
                r.update({c: None for c in REPL})
                rows.append(r)
    return rows


def before():
    X, Y = 'PART-X', 'PART-Y'
    h = [h253('CO-14102', JP, X, 6, '2026-10-15', hold='Y', upd='2', by='XD08BATCH', dt='2026-10-17 22:00'),  # cancelled, no ASN
         h253('CO-14105', KR, X, 6, '2026-10-17', mapped='Y', upd='6', dt='2026-10-19 22:00'),
         h253('CO-14106', KR, X, 3, '2026-10-17', mapped='Y', upd='6', dt='2026-10-19 22:00'),
         h253('CO-14107', KR, X, 3, '2026-10-17', mapped='Y', upd='6', dt='2026-10-19 22:00'),
         h253('CO-14104', JP, X, 6, '2026-10-17', mapped='Y', upd='2', dt='2026-10-19 22:00'),
         h253('CO-14109', TW, X, 6, '2026-10-17', mapped='Y', upd='2', dt='2026-10-19 22:00'),
         h253('CO-14110', TH, X, 6, '2026-10-17', mapped='Y', upd='6', dt='2026-10-19 22:00'),
         h253('CO-A', KR, Y, 2, '2026-10-16', mapped='Y', upd='6', dt='2026-10-19 22:00'),
         h253('CO-B', KR, Y, 2, '2026-10-16', mapped='Y', upd='6', orig=8, dt='2026-10-19 22:00'),
         h253('CO-B', KR, Y, 6, '2026-10-16', serial='0000002', st='2', upd='2', orig=6, dt='2026-10-19 22:00'),
         h253('CO-C', KR, Y, 2, '2026-10-16', mapped='Y', upd='6', dt='2026-10-19 22:00')]
    ih = [ins_h('2026-10-17', X, 30, 5, '2026-10-18'), ins_h('2026-10-16', Y, 12, 2, '2026-10-17')]
    d = ins_d('2026-10-17', X, [('C0003-01', 'ASN0003', 'PO-0002', 'MF-0002', [('CO-14105', KR, 6)]),
                               ('C0003-02', 'ASN0003', 'PO-0003', 'MF-0003', [('CO-14106', KR, 3), ('CO-14107', KR, 3)]),
                               ('C0003-03', 'ASN0003', 'PO-0003', 'MF-0003', [('CO-14104', JP, 6)]),
                               ('C0003-04', 'ASN0003', 'PO-0003', 'MF-0003', [('CO-14109', TW, 6)]),
                               ('C0004-01', 'ASN0004', 'PO-0004', 'MF-0004', [('CO-14110', TH, 6)])], 'S5001', '2026-10-18 07:30')
    d += ins_d('2026-10-16', Y, [('C0020-01', 'ASN00020', 'PO-0016', 'MF-0016', [('CO-A', KR, 2), ('CO-B', KR, 4)]),
                                ('C0020-02', 'ASN00020', 'PO-0016', 'MF-0016', [('CO-B', KR, 4), ('CO-C', KR, 2)])], 'S5001', '2026-10-17 07:30')
    return {'H253': h, 'INSH': ih, 'INSD': d}


NEW_21 = [h253('CO-14111', JP, 'PART-X', 6, '2026-10-19', upd='6', dt='2026-10-21 22:00'),
          h253('CO-E', TW, 'PART-Y', 4, '2026-10-16', upd='6', dt='2026-10-21 22:00'),
          h253('CO-F', KR, 'PART-Y', 2, '2026-10-17', upd='6', dt='2026-10-21 22:00')]
NEW_22 = [h253('CO-14116', TW, 'PART-X', 6, '2026-10-20', upd='6', dt='2026-10-22 22:00')]
for r in NEW_21 + NEW_22:
    r['CREATE_DT'] = r['CHANGED_DT']


# ---------- XD11 rules (UISS XD11 5.1 / 5.2 on the final ERD) ----------
LINE = ['CUSTOMER_CD', 'CUSTOMER_ORDER_NO', 'ORDER_DT', 'ORDER_TIME', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SHIPPING_PART_NO']


def line_of_d(r):
    return (r[FK_CUST], r['CUSTOMER_ORDER_NO'], r['ORDER_DT'], r[FK_TIME], r['DESTINATION_CD'], r['DETAILED_ITEM_NO'], r['SHIPPING_PART_NO'])


def line_of_h(r):
    return tuple(r[c] for c in LINE)


def used_lines(S):
    """Lines that already have a PO / ASN through TB_R_INSTRUCTION_D (own rows or as a replacement)."""
    u = {line_of_d(r) for r in S['INSD']}
    u |= {(r['CUSTOMER_ORDER_NO_REPLACEMENT'], r['ORDER_DT_REPLACEMENT'], r['DESTINATION_CD_REPLACEMENT'], r['SHIPPING_PART_NO'])
          for r in S['INSD'] if r['REPLACEMENT_STS'] == 'Y'}
    return u


def candidates(S, part):
    u = used_lines(S)
    c = [r for r in S['H253'] if r['SHIPPING_PART_NO'] == part and r['UPD_STATUS'] == '6' and r['PO_MAPPED_FLAG'] == 'N'
         and line_of_h(r) not in u and (r['CUSTOMER_ORDER_NO'], r['ORDER_DT'], r['DESTINATION_CD'], part) not in u]
    return sorted(c, key=lambda r: (r['ORDER_DT'], r['CUSTOMER_ORDER_NO']))


def cancelled_rows(S):
    """List Mode: one row per cancelled line (UPD_STATUS 2) and ASN with pcs not replaced yet."""
    out = []
    for h in sorted([r for r in S['H253'] if r['UPD_STATUS'] == '2'], key=lambda r: r['ORDER_DT']):
        rows = [r for r in S['INSD'] if line_of_d(r) == line_of_h(h) and r['ASN_NO']]
        for asn in sorted({r['ASN_NO'] for r in rows}):
            mine = [r for r in rows if r['ASN_NO'] == asn]
            q = min(h['ORDER_STATUS_QTY'], len(mine)) - sum(1 for r in mine if r['REPLACEMENT_STS'] == 'Y')
            if q <= 0:
                continue
            pcs = sorted([r for r in mine if r['REPLACEMENT_STS'] != 'Y'], key=lambda r: (r['CASE_NO'], r['SEQ_NO']), reverse=True)[:q]
            cand = candidates(S, h['SHIPPING_PART_NO'])
            out.append({'asn': asn, 'h': h, 'q': q, 'pcs': pcs, 'cand': cand,
                        'status': 'Candidate available' if cand else 'Waiting for a candidate'})
    return sorted(out, key=lambda x: (x['asn'], x['h']['ORDER_DT']))


def case_txt(pcs):
    by = {}
    for r in pcs:
        by[r['CASE_NO']] = by.get(r['CASE_NO'], 0) + 1
    return ', '.join(f'{c}: {n}' for c, n in sorted(by.items(), reverse=True))


def pretick(cand, q):
    t, s = [], 0
    for c in cand:
        if s >= q:
            break
        t.append(c)
        s += c['ORDER_STATUS_QTY']
    return t


def yes(S, row, ticked, user, when):
    """[Yes]: re-check, then move pc by pc (from the last case) to the ticked lines in their order. Returns (ok, changed pcs)."""
    live = candidates(S, row['h']['SHIPPING_PART_NO'])
    for t in ticked:
        if line_of_h(t) not in {line_of_h(c) for c in live}:
            return False, t
    assert sum(t['ORDER_STATUS_QTY'] for t in ticked) == row['q']
    changed, i = [], 0
    for t in ticked:
        for _ in range(t['ORDER_STATUS_QTY']):
            p = next(r for r in S['INSD'] if all(r[k] == row['pcs'][i][k] for k in INSD_PK))
            p.update({'ORDER_DT_REPLACEMENT': t['ORDER_DT'], 'CUSTOMER_ORDER_NO_REPLACEMENT': t['CUSTOMER_ORDER_NO'],
                      'DESTINATION_CD_REPLACEMENT': t['DESTINATION_CD'], 'DETAILED_ITEM_NO_REPLACEMENT': t['DETAILED_ITEM_NO'],
                      'SERIAL_NO_REPLACEMENT': t['SERIAL_NO'], 'ORDER_STATUS_QTY_REPLACEMENT': 1, 'REPLACEMENT_STS': 'Y',
                      'CHANGED_BY': user, 'CHANGED_DT': when})
            changed.append(p)
            i += 1
        hh = next(r for r in S['H253'] if line_of_h(r) == line_of_h(t) and r['SERIAL_NO'] == t['SERIAL_NO'])
        hh.update({'PO_MAPPED_FLAG': 'Y', 'CHANGED_BY': user, 'CHANGED_DT': when})
    return True, changed


def msg3(row, ticked):
    to = ', '.join(f"{t['CUSTOMER_ORDER_NO']} ({NAME[t['DESTINATION_CD']]} {t['ORDER_STATUS_QTY']})" for t in ticked)
    return f"{row['q']} pcs of {row['h']['CUSTOMER_ORDER_NO']} in {row['asn']} ({case_txt(row['pcs'])}) will be moved to {to}."


# ---------- SQL (SQLite) ----------
def sqltype(t):
    t = t.lower()
    if t.startswith('varchar'):
        return t.upper()
    if t.startswith('integer') or t.startswith('bigint'):
        return 'INTEGER'
    if t.startswith('numeric'):
        return t.upper().replace(', ', ',')
    return 'DATETIME' if t == 'date' else t.upper()


def qid(c):
    return f'"{c}"' if c in ('CASE',) else c  # reserved word (column CASE of TB_R_INSTRUCTION_H)


def ddl(name):
    cols, pk = [], []
    for c, t, k in ERD[name]['cols']:
        is_pk = k.startswith('PK')
        cols.append(f'  {qid(c)} {sqltype(t)}{" NOT NULL" if is_pk else ""}')
        if is_pk:
            pk.append(c)
    return f'CREATE TABLE {name} (\n' + ',\n'.join(cols) + f',\n  PRIMARY KEY ({", ".join(pk)})\n);'


def lit(v):
    if v is None:
        return 'NULL'
    if isinstance(v, int):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"


def inserts(table, cols, rows):
    return '\n'.join(f'INSERT INTO {table} ({", ".join(qid(c) for c in cols)}) VALUES ({", ".join(lit(r[c]) for c in cols)});' for r in rows)


LIST_SQL = f"""-- XD11 List Mode: cancelled line (UPD_STATUS 2) x ASN with pcs not replaced yet; status from the candidates
WITH c AS (
  SELECT h.CUSTOMER_ORDER_NO, h.SERIAL_NO AS CANCEL_SERIAL_NO, h.DESTINATION_CD, h.SHIPPING_PART_NO, h.ORDER_STATUS_QTY AS CANCEL_QTY,
         d.ASN_NO, COUNT(*) AS PCS_IN_ASN, SUM(CASE WHEN d.REPLACEMENT_STS = 'Y' THEN 1 ELSE 0 END) AS REPLACED
  FROM TB_R_H0253_ORDER_CONTROL_PRE h
  JOIN TB_R_INSTRUCTION_D d                       -- the line key without SERIAL_NO: a partial cancel makes a new serial
    ON d.{FK_CUST} = h.CUSTOMER_CD AND d.CUSTOMER_ORDER_NO = h.CUSTOMER_ORDER_NO AND d.ORDER_DT = h.ORDER_DT
   AND d.{FK_TIME} = h.ORDER_TIME AND d.DESTINATION_CD = h.DESTINATION_CD AND d.DETAILED_ITEM_NO = h.DETAILED_ITEM_NO
   AND d.SHIPPING_PART_NO = h.SHIPPING_PART_NO
  WHERE h.UPD_STATUS = '2' AND d.ASN_NO IS NOT NULL
  GROUP BY h.CUSTOMER_ORDER_NO, h.SERIAL_NO, h.DESTINATION_CD, h.SHIPPING_PART_NO, h.ORDER_STATUS_QTY, d.ASN_NO
)
SELECT c.ASN_NO, c.SHIPPING_PART_NO, c.CUSTOMER_ORDER_NO, c.CANCEL_SERIAL_NO, c.DESTINATION_CD,
       MIN(c.CANCEL_QTY, c.PCS_IN_ASN) - c.REPLACED AS CANCELLED_QTY,
       CASE WHEN EXISTS (
         SELECT 1 FROM TB_R_H0253_ORDER_CONTROL_PRE k
         WHERE k.SHIPPING_PART_NO = c.SHIPPING_PART_NO AND k.UPD_STATUS = '6' AND k.PO_MAPPED_FLAG = 'N'
           AND NOT EXISTS (SELECT 1 FROM TB_R_INSTRUCTION_D x WHERE x.CUSTOMER_ORDER_NO = k.CUSTOMER_ORDER_NO AND x.ORDER_DT = k.ORDER_DT
                             AND x.DESTINATION_CD = k.DESTINATION_CD AND x.SHIPPING_PART_NO = k.SHIPPING_PART_NO)
           AND NOT EXISTS (SELECT 1 FROM TB_R_INSTRUCTION_D x WHERE x.REPLACEMENT_STS = 'Y' AND x.CUSTOMER_ORDER_NO_REPLACEMENT = k.CUSTOMER_ORDER_NO
                             AND x.ORDER_DT_REPLACEMENT = k.ORDER_DT AND x.DESTINATION_CD_REPLACEMENT = k.DESTINATION_CD
                             AND x.SHIPPING_PART_NO = k.SHIPPING_PART_NO))
       THEN 'Candidate available' ELSE 'Waiting for a candidate' END AS STATUS
FROM c
WHERE MIN(c.CANCEL_QTY, c.PCS_IN_ASN) - c.REPLACED > 0
ORDER BY c.ASN_NO, c.CUSTOMER_ORDER_NO;"""

HIST_SQL = """-- XD11 History section: the moved pcs are the rows with REPLACEMENT_STS 'Y' (no history table in the final ERD)
SELECT CHANGED_DT, ASN_NO, CASE_NO, SHIPPING_PART_NO, CUSTOMER_ORDER_NO AS FROM_ORDER, CUSTOMER_ORDER_NO_REPLACEMENT AS TO_ORDER,
       DESTINATION_CD_REPLACEMENT AS TO_DESTINATION, SUM(ORDER_STATUS_QTY_REPLACEMENT) AS QTY, CHANGED_BY
FROM TB_R_INSTRUCTION_D
WHERE REPLACEMENT_STS = 'Y'
GROUP BY CHANGED_DT, ASN_NO, CASE_NO, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, CUSTOMER_ORDER_NO_REPLACEMENT, DESTINATION_CD_REPLACEMENT, CHANGED_BY
ORDER BY CHANGED_DT DESC, ASN_NO, CASE_NO DESC;"""


def update_sql(changed, h_changed, title):
    out = [f'-- {title}', 'BEGIN TRANSACTION;']
    for p in changed:
        sets = ', '.join(f'{c} = {lit(p[c])}' for c in REPL + ['CHANGED_BY', 'CHANGED_DT'])
        out.append(f'UPDATE TB_R_INSTRUCTION_D SET {sets}\n WHERE ' + ' AND '.join(f'{k} = {lit(p[k])}' for k in INSD_PK) + ';')
    for h in h_changed:
        out.append(f"UPDATE TB_R_H0253_ORDER_CONTROL_PRE SET PO_MAPPED_FLAG = 'Y', CHANGED_BY = {lit(h['CHANGED_BY'])}, CHANGED_DT = {lit(h['CHANGED_DT'])}\n WHERE "
                   + ' AND '.join(f'{k} = {lit(h[k])}' for k in H253_PK) + ';')
    out.append('COMMIT;')
    return '\n'.join(out)


# ---------- workbook ----------
HDR = PatternFill('solid', fgColor='DDEBF7')
PKF = PatternFill('solid', fgColor='FFE699')
NEW = PatternFill('solid', fgColor='C6EFCE')
UPD = PatternFill('solid', fgColor='FFF2CC')
CHG = PatternFill('solid', fgColor='F4B084')
GREY = PatternFill('solid', fgColor='F2F2F2')
RED = PatternFill('solid', fgColor='FF7C80')
thin = Side(style='thin', color='999999')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
F, FB, FI = Font(name='Arial', size=9), Font(name='Arial', size=9, bold=True), Font(name='Arial', size=9, italic=True)
VALUE_FILL = {('UPD_STATUS', '2'): RED, ('UPD_STATUS', '6'): NEW, ('REPLACEMENT_STS', 'Y'): NEW, ('ORDER_STATUS', '2'): RED,
              ('HOLD_FLAG', 'Y'): RED, ('STATUS', 'Waiting for a candidate'): GREY, ('STATUS', 'Candidate available'): UPD}


def new_sheet(wb, title, heading, notes=()):
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws['A1'] = heading
    ws['A1'].font = Font(name='Arial', size=12, bold=True)
    r = 2
    for n in notes:
        ws.cell(r, 1, n).font = FI
        r += 1
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.paperSize = 9
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    return ws, r + 1


def title(ws, r, text):
    ws.cell(r, 1, text).font = Font(name='Arial', size=10, bold=True)
    return r + 1


def grid(ws, r0, cols, rows, pk=(), state=None, changed=None, note=None):
    """rows: list of dicts or lists. state[i] in new / upd / ref / del; changed[i] = set of columns."""
    allc = cols + (['Note'] if note else [])
    for c, h in enumerate(allc, 1):
        x = ws.cell(r0, c, h)
        x.font, x.border = FB, BOX
        x.fill = PKF if h in pk else HDR
        x.alignment = Alignment(wrap_text=True, horizontal='center', vertical='center')
    for i, row in enumerate(rows):
        vals = [row.get(c) for c in cols] if isinstance(row, dict) else list(row)
        st = (state or {}).get(i, 'ref')
        for c, v in enumerate(vals, 1):
            x = ws.cell(r0 + 1 + i, c, v)
            x.font, x.border = F, BOX
            x.alignment = Alignment(vertical='top', wrap_text=isinstance(v, str) and len(v) > 30)
            fill = {'new': NEW, 'upd': UPD}.get(st)
            if (changed or {}).get(i) and cols[c - 1] in changed[i]:
                fill = CHG
            if fill is None:
                fill = VALUE_FILL.get((cols[c - 1], v))
            if fill:
                x.fill = fill
        if note and note.get(i):
            x = ws.cell(r0 + 1 + i, len(cols) + 1, note[i])
            x.font, x.border = FI, BOX
    return r0 + len(rows) + 2


def widths(ws, n=40):
    for c in range(1, n + 1):
        L = get_column_letter(c)
        best = max([len(str(ws.cell(r, c).value or '')) for r in range(4, ws.max_row + 1)] + [6])
        ws.column_dimensions[L].width = min(max(8, best * 0.95 + 2), 46)
    ws.column_dimensions['A'].width = max(ws.column_dimensions['A'].width, 14)


def list_grid(ws, r, rows):
    cols = ['ASN No', 'Part Number', 'Cancelled Customer Order', 'Destination', 'Cancelled Qty', 'Cases (from the last case)', 'Status', 'Candidates']
    data = [[x['asn'], x['h']['SHIPPING_PART_NO'], f"{x['h']['CUSTOMER_ORDER_NO']} / {x['h']['SERIAL_NO']}",
             f"{x['h']['DESTINATION_CD']} {NAME[x['h']['DESTINATION_CD']]}", x['q'], case_txt(x['pcs']), x['status'],
             ', '.join(f"{c['CUSTOMER_ORDER_NO']} {NAME[c['DESTINATION_CD']]} {c['ORDER_STATUS_QTY']}" for c in x['cand']) or '-'] for x in rows]
    if not data:
        ws.cell(r, 1, 'MSG1 "No cancelled qty in a submitted ASN."').font = FB
        return r + 2
    return grid(ws, r, cols, data, state={}, changed={})


def detail(ws, r, S, row, ticked):
    r = title(ws, r, f"Detail of {row['asn']} / {row['h']['CUSTOMER_ORDER_NO']}: cases of the ASN (rows of the cancelled line highlighted)")
    asn_rows = sorted([p for p in S['INSD'] if p['ASN_NO'] == row['asn']], key=lambda p: (p['CASE_NO'], p['SEQ_NO']))
    agg = {}
    for p in asn_rows:
        k = (p['CASE_NO'], p['CUSTOMER_ORDER_NO'], p['DESTINATION_CD'], p['PO_NO'])
        agg[k] = agg.get(k, 0) + 1
    keys = list(agg)
    cancel_cases = {(p['CASE_NO'], p['CUSTOMER_ORDER_NO']) for p in row['pcs']}
    r = grid(ws, r, ['Case No', 'Customer Order', 'Destination', 'Qty', 'PO No'],
             [[k[0], k[1], f'{k[2]} {NAME[k[2]]}', agg[k], k[3]] for k in keys],
             state={i: 'upd' for i, k in enumerate(keys) if (k[0], k[1]) in cancel_cases})
    r = title(ws, r, 'Replacement order lines (UPD_STATUS 6, PO_MAPPED_FLAG N, not in TB_R_INSTRUCTION_D; oldest first)')
    tk = {line_of_h(t) for t in ticked}
    r = grid(ws, r, ['Candidate', 'Customer Order', 'Order Date', 'Destination', 'Qty'],
             [['[x]' if line_of_h(c) in tk else '[ ]', c['CUSTOMER_ORDER_NO'], c['ORDER_DT'], f"{c['DESTINATION_CD']} {NAME[c['DESTINATION_CD']]}",
               c['ORDER_STATUS_QTY']] for c in row['cand']], state={})
    n = sum(t['ORDER_STATUS_QTY'] for t in ticked)
    ws.cell(r - 1, 1, f"Selected {n} of {row['q']} pcs" + ('' if n == row['q'] else ' (MSG2)')).font = FB
    return r + 1


def d_rows(S, keys):
    return [p for p in S['INSD'] if (p['ASN_NO'], p['CUSTOMER_ORDER_NO']) in keys]


def main():
    S = before()
    for r in S['H253']:
        r.setdefault('CHANGED_DT', None)
    wb = Workbook()
    wb.remove(wb.active)
    sql = ['-- XD11 Change Order Number: simulation data on the final ERD (2-Dec-2026). SQLite dialect',
           '-- (SQL Server: MIN(a, b) -> CASE WHEN a < b THEN a ELSE b END; DATETIME columns are date in the ERD).',
           '-- Generated by deliverables/function_list_v2/simulation/build_sim_xd11.py: do not edit by hand.', '',
           ddl('TB_R_H0253_ORDER_CONTROL_PRE'), '', ddl('TB_R_INSTRUCTION_H'), '', ddl('TB_R_INSTRUCTION_D'), '',
           '-- ===== 19-Oct after XD08: data before XD11 =====',
           inserts('TB_R_H0253_ORDER_CONTROL_PRE', H253_COLS, S['H253']), inserts('TB_R_INSTRUCTION_H', INSH_COLS, S['INSH']),
           inserts('TB_R_INSTRUCTION_D', INSD_COLS, S['INSD']), '']
    checks = []  # (label, python list rows) checked against LIST_SQL in SQLite

    # ---- Read me ----
    ws, r = new_sheet(wb, 'Read me', 'XD11 Change Order Number: simulation data on the final ERD (2-Dec-2026)')
    text = [
        ('Purpose', 'Data to simulate XD11 end to end on the tables of the final ERD: the list of cancelled qty in submitted ASNs, the detail with candidates, '
                    '[Yes] and the rows it writes, a candidate taken by another user (MSG4), and the history.'),
        ('Tables', 'TB_R_H0253_ORDER_CONTROL_PRE (replicated from GTOPAS, XD08), TB_R_INSTRUCTION_H (one row per unit), TB_R_INSTRUCTION_D '
                   '(one row per pc, key = unit + customer order line + SEQ_NO; columns *_REPLACEMENT and REPLACEMENT_STS).'),
        ('Model', 'A cancelled pc keeps its key (the key is the PK). XD11 writes the replacement line into the *_REPLACEMENT columns of the pc and '
                  'sets REPLACEMENT_STS Y; ORDER_STATUS_QTY_REPLACEMENT = 1 (one pc). The case, PO and ASN of the pc do not change. The replacement '
                  'line gets PO_MAPPED_FLAG Y. The cancelled line is not changed.'),
        ('Data', 'Supplier 5001 plant 1, 6 pcs/case. PART-X order date 17-Oct: ASN0003 cases C0003-01..04, CO-14110 in ASN0004. PART-Y order date 16-Oct: '
                 'ASN00020 cases C0020-01 (CO-A 2 + CO-B 4) and C0020-02 (CO-B 4 + CO-C 2). Destinations 9715310 Korea, 9722D10 Japan, 9811110 Taiwan, '
                 '9655510 Thailand (customer codes dummy).'),
        ('Timeline', '19-Oct XD08: CO-14104 and CO-14109 cancelled in ASN0003; 6 of 8 pcs of CO-B cancelled in ASN00020 (new serial 0000002). '
                     'CO-14102 cancelled without ASN (not listed). 21-Oct XD08: candidates CO-14111, CO-E, CO-F. 21-Oct XD11: DS01 moves CO-14104; DS02 '
                     'gets MSG4 for CO-14109; DS01 moves CO-B. 22-Oct XD08: CO-14116; DS02 moves CO-14109. List empty.'),
        ('Files', 'XD11_simulation_data.sql: DDL of the 3 tables (all ERD columns), the data of 19-Oct, the new lines of 21 / 22-Oct, the list query, '
                  'the writes of each [Yes] and the history query. The build runs it in SQLite and checks the list and the rows against this workbook.'),
        ('Legend', 'Header yellow = PK column. Row green = new, yellow = updated (changed cell orange), white = read. UPD_STATUS 2 red, 6 green.'),
    ]
    for k, v in text:
        y = ws.cell(r, 1, k)
        y.font, y.alignment = FB, Alignment(vertical='top')
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
        x = ws.cell(r, 2, v)
        x.font, x.alignment = F, Alignment(wrap_text=True, vertical='top')
        ws.row_dimensions[r].height = 12.5 * (1 + len(v) // 140)
        r += 1
    r = title(ws, r + 1, 'Open points (final ERD vs UISS XD11)')
    opens = [
        ['1', 'UISS XD11 writes TB_R_INSTRUCTION and TB_H_CROSSDOCK_ORDER_CHANGE; neither is in the final ERD.',
         'Here: the change is kept in TB_R_INSTRUCTION_D (*_REPLACEMENT). The History section reads the rows with REPLACEMENT_STS Y. UISS XD11 to update.'],
        ['2', 'REPLACEMENT_STS has no code list.', 'Proposal: NULL = not replaced, Y = replaced by XD11.'],
        ['3', 'The replacement key has no CUSTOMER_CD and no ORDER_TIME, which are in the PK of H0253.',
         'Two lines with the same order no, date, destination and item but another customer code cannot be told apart. Add the 2 columns or confirm the key.'],
        ['4', 'A partial cancel makes a new serial (CO-B 0000002, status 2); the pcs keep serial 0000001.',
         'XD11 matches the line without SERIAL_NO. The serial of the status 2 row is not kept (the former history had FROM_SERIAL_NO).'],
        ['5', 'History: no user / time per change other than CHANGED_BY / CHANGED_DT of the pc.', 'A later change of the pc overwrites them. Confirm that this is enough.'],
        ['6', 'One row per pc (DR XD09) is assumed for TB_R_INSTRUCTION_D.',
         'With one row per pc a partial move needs no row split. If the rows are per line x case x PO, a split needs a new SEQ_NO.'],
        ['7', 'CASE_NO is varchar(8) in the final ERD; the samples used C-0003-03 (9).', 'Data here: C0003-03.'],
        ['8', 'XD08 still re-checks UPD_STATUS: a replacement line that GTOPAS cancels later is a new cancel of the same pcs.',
         'Not simulated; the list query would show it only if its pcs carry its key. To confirm with the team.'],
    ]
    r = grid(ws, r, ['No', 'Point', 'Note / proposal'], opens)
    ws.column_dimensions['A'].width, ws.column_dimensions['B'].width, ws.column_dimensions['C'].width = 14, 70, 90
    for i, o in enumerate(opens):
        rr = r - len(opens) - 1 + i
        for c in (2, 3):
            ws.cell(rr, c).alignment = Alignment(wrap_text=True, vertical='top')
        ws.row_dimensions[rr].height = 12.5 * (1 + max(len(o[1]) // 75, len(o[2]) // 95))

    # ---- Tables ----
    ws, r = new_sheet(wb, 'Tables', 'Columns of the final ERD used by XD11', ['R = read, W = written by [Yes], K = key / join. Other columns: not used by XD11.'])
    use = {'TB_R_H0253_ORDER_CONTROL_PRE': {**{c: 'K' for c in H253_PK}, 'ORDER_STATUS_QTY': 'R', 'UPD_STATUS': 'R', 'PO_MAPPED_FLAG': 'R / W',
                                            'CHANGED_BY': 'W', 'CHANGED_DT': 'W'},
           'TB_R_INSTRUCTION_H': {'ORDER_DT': 'K', 'SHIPPING_PART_NO': 'K', 'SUPPLIER_CD': 'K', 'SUPPLIER_PLANT': 'K'},
           'TB_R_INSTRUCTION_D': {**{c: 'K' for c in INSD_PK}, FK_CUST: 'K', FK_TIME: 'K', 'CASE_NO': 'R', 'ASN_NO': 'R', 'PO_NO': 'R',
                                  **{c: 'W' for c in REPL}, 'CHANGED_BY': 'W', 'CHANGED_DT': 'W'}}
    why = {'PO_MAPPED_FLAG': 'Candidate when N; set Y for the replacement line', 'UPD_STATUS': "2 = cancelled line, 6 = candidate",
           'REPLACEMENT_STS': 'Proposal: Y = replaced (open point 2)', 'ORDER_STATUS_QTY_REPLACEMENT': '1 per pc',
           FK_CUST: 'Customer code of the line (column added by the ERD tool)', FK_TIME: 'Order time of the line (column added by the ERD tool)',
           'SEQ_NO': 'Pc of the unit; moved pcs taken from the last case backwards', 'CASE_NO': 'Cases of the ASN, the proposal starts at the last case'}
    for t in ['TB_R_H0253_ORDER_CONTROL_PRE', 'TB_R_INSTRUCTION_H', 'TB_R_INSTRUCTION_D']:
        r = title(ws, r, f"{t} ({ERD[t]['kind']})")
        r = grid(ws, r, ['Column', 'Type', 'PK', 'XD11', 'Note'], [[c, ty, k, use[t].get(c, ''), why.get(c, '')] for c, ty, k in ERD[t]['cols']])
    widths(ws, 5)

    # ---- 1. Before ----
    ws, r = new_sheet(wb, '1 Before 19-Oct', '19-Oct after XD08: data before XD11', [
        'CO-14104 / CO-14109 (PART-X) are cancelled after ASN0003; CO-B is cancelled for 6 of 8 pcs (new serial 0000002) after ASN00020.',
        'CO-14102 is cancelled without ASN: not listed.'])
    r = title(ws, r, 'TB_R_H0253_ORDER_CONTROL_PRE')
    r = grid(ws, r, H253_SHOW, S['H253'], pk=H253_PK)
    r = title(ws, r, 'TB_R_INSTRUCTION_H (read only for XD11)')
    r = grid(ws, r, INSH_COLS, S['INSH'], pk=INSD_PK)
    r = title(ws, r, 'TB_R_INSTRUCTION_D (one row per pc; all columns in sheet Tables and in the SQL)')
    r = grid(ws, r, INSD_SHOW, S['INSD'], pk=INSD_PK)
    widths(ws, len(INSD_SHOW))

    # ---- 2. List 19-Oct ----
    L = cancelled_rows(S)
    checks.append(('19-Oct', L))
    sql += ['-- ===== 19-Oct: list (expected: 3 rows, waiting for a candidate) =====', LIST_SQL, '']
    ws, r = new_sheet(wb, '2 List 19-Oct', 'List Mode on 19-Oct: three cancelled qty, no candidate yet (N1)')
    r = list_grid(ws, r, L)
    widths(ws, 8)

    # ---- 3. XD08 21-Oct ----
    S['H253'] += copy.deepcopy(NEW_21)
    sql += ['-- ===== 21-Oct XD08: candidates received in GTOPAS without ASN =====', inserts('TB_R_H0253_ORDER_CONTROL_PRE', H253_COLS, NEW_21), '']
    L = cancelled_rows(S)
    checks.append(('21-Oct', L))
    sql += ['-- 21-Oct: list (expected: 3 rows, candidate available)', LIST_SQL, '']
    ws, r = new_sheet(wb, '3 XD08 21-Oct', '21-Oct XD08: candidates arrive; the three rows show Candidate available')
    r = title(ws, r, 'TB_R_H0253_ORDER_CONTROL_PRE: new lines (UPD_STATUS 6, PO_MAPPED_FLAG N, no ASN)')
    r = grid(ws, r, H253_SHOW, NEW_21, pk=H253_PK, state={i: 'new' for i in range(len(NEW_21))})
    r = title(ws, r, 'List Mode')
    r = list_grid(ws, r, L)
    ws.cell(r, 1, 'CO-14104 and CO-14109 share the only PART-X candidate CO-14111 (6 pcs).').font = FI
    widths(ws, len(H253_SHOW))

    # ---- 4. A: DS01 moves CO-14104 ; DS02 opened CO-14109 at the same time ----
    rowA = next(x for x in L if x['h']['CUSTOMER_ORDER_NO'] == 'CO-14104')
    rowA2 = next(x for x in L if x['h']['CUSTOMER_ORDER_NO'] == 'CO-14109')
    tA, tA2 = pretick(rowA['cand'], rowA['q']), pretick(rowA2['cand'], rowA2['q'])
    ws, r = new_sheet(wb, '4 A ASN0003 CO-14104', '21-Oct 10:00 DS01: ASN0003 case C0003-03 (CO-14104, Japan 6) -> CO-14111 (N2)',
                      ['DS02 opens CO-14109 at 09:58 with CO-14111 pre-ticked as well (sheet 5).'])
    r = detail(ws, r, S, rowA, tA)
    ws.cell(r, 1, 'MSG3 "' + msg3(rowA, tA) + '"  -> [Yes]').font = FB
    r += 2
    okA, chA = yes(S, rowA, tA, 'DS01', '2026-10-21 10:00')
    assert okA
    sql += [update_sql(chA, tA and [next(h for h in S['H253'] if line_of_h(h) == line_of_h(t)) for t in tA],
                       '21-Oct 10:00 DS01 [Yes]: ASN0003 C0003-03 CO-14104 -> CO-14111'), '']
    r = title(ws, r, 'TB_R_INSTRUCTION_D after [Yes] (rows of ASN0003, CO-14104 / CO-14109)')
    show = d_rows(S, {('ASN0003', 'CO-14104'), ('ASN0003', 'CO-14109')})
    r = grid(ws, r, INSD_SHOW, show, pk=INSD_PK, state={i: 'upd' for i, p in enumerate(show) if p in chA},
             changed={i: set(REPL + ['CHANGED_BY', 'CHANGED_DT']) for i, p in enumerate(show) if p in chA})
    r = title(ws, r, 'TB_R_H0253_ORDER_CONTROL_PRE after [Yes]')
    hs = [h for h in S['H253'] if h['CUSTOMER_ORDER_NO'] in ('CO-14104', 'CO-14111')]
    r = grid(ws, r, H253_SHOW, hs, pk=H253_PK, state={i: 'upd' for i, h in enumerate(hs) if h['CUSTOMER_ORDER_NO'] == 'CO-14111'},
             changed={i: {'PO_MAPPED_FLAG', 'CHANGED_BY', 'CHANGED_DT'} for i, h in enumerate(hs) if h['CUSTOMER_ORDER_NO'] == 'CO-14111'},
             note={i: ('PO and ASN through ASN0003' if h['CUSTOMER_ORDER_NO'] == 'CO-14111' else 'Cancelled line: not changed') for i, h in enumerate(hs)})
    widths(ws, len(INSD_SHOW))

    # ---- 5. DS02 [Yes] on CO-14109 with CO-14111 -> MSG4 ----
    okB, taken = yes(S, rowA2, tA2, 'DS02', '2026-10-21 10:01')
    assert not okB
    L = cancelled_rows(S)
    checks.append(('21-Oct 10:01', L))
    sql += ['-- 21-Oct 10:01 DS02 [Yes] on CO-14109 with CO-14111: the re-check finds CO-14111 taken -> MSG4, nothing written.',
            '-- List (expected: ASN0003 CO-14109 waiting, ASN00020 CO-B candidate available)', LIST_SQL, '']
    ws, r = new_sheet(wb, '5 Taken CO-14109', '21-Oct 10:01 DS02: [Yes] on CO-14109 with CO-14111, taken by DS01 one minute before (E1)')
    ws.cell(r, 1, f'MSG4 "{taken["CUSTOMER_ORDER_NO"]} is no longer available. The candidates are refreshed."  Nothing is saved.').font = FB
    r += 2
    r = title(ws, r, 'Re-check in the transaction of [Yes]: CO-14111 is no candidate any more')
    r = grid(ws, r, ['Check', 'CO-14111'], [['UPD_STATUS 6', 'Yes'], ['PO_MAPPED_FLAG N', 'No (Y since 10:00)'],
                                           ['Not in TB_R_INSTRUCTION_D (own or replacement)', 'No (replacement of ASN0003 C0003-03)']])
    r = title(ws, r, 'List Mode after the refresh')
    r = list_grid(ws, r, L)
    widths(ws, 8)

    # ---- 6. B: CO-B partial ----
    rowB = next(x for x in L if x['h']['CUSTOMER_ORDER_NO'] == 'CO-B')
    tB = pretick(rowB['cand'], rowB['q'])
    ws, r = new_sheet(wb, '6 B ASN00020 CO-B', '21-Oct 10:05 DS01: 6 cancelled pcs of CO-B -> CO-E 4 + CO-F 2, from the last case (N3)',
                      ['Case C0020-02: the 4 pcs of CO-B -> CO-E (Taiwan, another destination). Case C0020-01: 2 of the 4 pcs of CO-B -> CO-F; 2 pcs stay with CO-B.'])
    r = detail(ws, r, S, rowB, tB)
    ws.cell(r, 1, 'MSG3 "' + msg3(rowB, tB) + '"  -> [Yes]').font = FB
    r += 2
    okC, chB = yes(S, rowB, tB, 'DS01', '2026-10-21 10:05')
    assert okC
    sql += [update_sql(chB, [next(h for h in S['H253'] if line_of_h(h) == line_of_h(t)) for t in tB],
                       '21-Oct 10:05 DS01 [Yes]: ASN00020 CO-B 6 pcs -> CO-E 4 (C0020-02) + CO-F 2 (C0020-01)'), '']
    r = title(ws, r, 'TB_R_INSTRUCTION_D after [Yes] (all rows of ASN00020)')
    show = [p for p in S['INSD'] if p['ASN_NO'] == 'ASN00020']
    r = grid(ws, r, INSD_SHOW, show, pk=INSD_PK, state={i: 'upd' for i, p in enumerate(show) if p in chB},
             changed={i: set(REPL + ['CHANGED_BY', 'CHANGED_DT']) for i, p in enumerate(show) if p in chB},
             note={i: ('Stays with CO-B (not cancelled)' if p['CUSTOMER_ORDER_NO'] == 'CO-B' and p not in chB else '') for i, p in enumerate(show)})
    r = title(ws, r, 'TB_R_H0253_ORDER_CONTROL_PRE after [Yes]')
    hs = [h for h in S['H253'] if h['CUSTOMER_ORDER_NO'] in ('CO-B', 'CO-E', 'CO-F')]
    r = grid(ws, r, H253_SHOW, hs, pk=H253_PK, state={i: 'upd' for i, h in enumerate(hs) if h['CUSTOMER_ORDER_NO'] != 'CO-B'},
             changed={i: {'PO_MAPPED_FLAG', 'CHANGED_BY', 'CHANGED_DT'} for i, h in enumerate(hs) if h['CUSTOMER_ORDER_NO'] != 'CO-B'})
    widths(ws, len(INSD_SHOW))

    # ---- 7. 22-Oct: CO-14116, DS02 moves CO-14109 ----
    S['H253'] += copy.deepcopy(NEW_22)
    L = cancelled_rows(S)
    checks.append(('22-Oct', L))
    rowD = next(x for x in L if x['h']['CUSTOMER_ORDER_NO'] == 'CO-14109')
    tD = pretick(rowD['cand'], rowD['q'])
    sql += ['-- ===== 22-Oct XD08: CO-14116 received without ASN =====', inserts('TB_R_H0253_ORDER_CONTROL_PRE', H253_COLS, NEW_22), '',
            '-- 22-Oct: list (expected: ASN0003 CO-14109, candidate available)', LIST_SQL, '']
    ws, r = new_sheet(wb, '7 XD08 22-Oct CO-14109', '22-Oct: CO-14116 arrives; DS02 moves ASN0003 case C0003-04 (CO-14109) -> CO-14116')
    r = title(ws, r, 'TB_R_H0253_ORDER_CONTROL_PRE: new line')
    r = grid(ws, r, H253_SHOW, NEW_22, pk=H253_PK, state={0: 'new'})
    r = title(ws, r, 'List Mode')
    r = list_grid(ws, r, L)
    r = detail(ws, r, S, rowD, tD)
    ws.cell(r, 1, 'MSG3 "' + msg3(rowD, tD) + '"  -> [Yes]').font = FB
    r += 2
    okD, chD = yes(S, rowD, tD, 'DS02', '2026-10-22 09:15')
    assert okD
    sql += [update_sql(chD, [next(h for h in S['H253'] if line_of_h(h) == line_of_h(t)) for t in tD],
                       '22-Oct 09:15 DS02 [Yes]: ASN0003 C0003-04 CO-14109 -> CO-14116'), '']
    r = title(ws, r, 'TB_R_INSTRUCTION_D after [Yes]')
    show = d_rows(S, {('ASN0003', 'CO-14109')})
    r = grid(ws, r, INSD_SHOW, show, pk=INSD_PK, state={i: 'upd' for i in range(len(show))},
             changed={i: set(REPL + ['CHANGED_BY', 'CHANGED_DT']) for i in range(len(show))})
    widths(ws, len(INSD_SHOW))

    # ---- 8. After ----
    L = cancelled_rows(S)
    checks.append(('end', L))
    sql += ['-- ===== End: list (expected: no row -> MSG1) =====', LIST_SQL, '', HIST_SQL, '']
    ws, r = new_sheet(wb, '8 After', 'End state: list empty (MSG1), history, all rows')
    r = title(ws, r, 'List Mode')
    r = list_grid(ws, r, L)
    r = title(ws, r, 'History section (rows of TB_R_INSTRUCTION_D with REPLACEMENT_STS Y, grouped per case and replacement line; newest first)')
    hist = {}
    for p in S['INSD']:
        if p['REPLACEMENT_STS'] == 'Y':
            k = (p['CHANGED_DT'], p['ASN_NO'], p['CASE_NO'], p['SHIPPING_PART_NO'], p['CUSTOMER_ORDER_NO'], p['CUSTOMER_ORDER_NO_REPLACEMENT'],
                 p['DESTINATION_CD_REPLACEMENT'], p['CHANGED_BY'])
            hist[k] = hist.get(k, 0) + 1
    hrows = sorted(hist.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2]), reverse=True)
    hrows = sorted(hrows, key=lambda kv: kv[0][0], reverse=True)
    r = grid(ws, r, ['Time', 'ASN No', 'Case No', 'Part', 'From Order', 'To Order', 'To Destination', 'Qty', 'By'],
             [[k[0], k[1], k[2], k[3], k[4], k[5], f'{k[6]} {NAME[k[6]]}', n, k[7]] for k, n in hrows])
    r = title(ws, r, 'TB_R_H0253_ORDER_CONTROL_PRE')
    r = grid(ws, r, H253_SHOW, S['H253'], pk=H253_PK)
    r = title(ws, r, 'TB_R_INSTRUCTION_D')
    r = grid(ws, r, INSD_SHOW, S['INSD'], pk=INSD_PK, state={i: 'upd' for i, p in enumerate(S['INSD']) if p['REPLACEMENT_STS'] == 'Y'})
    widths(ws, len(INSD_SHOW))
    for w in wb.worksheets:
        w.freeze_panes = None
    wb.save(OUT)

    sql_text = '\n'.join(sql) + '\n'
    open(OUT_SQL, 'w', encoding='utf-8').write(sql_text)
    verify(sql_text, checks, S, hrows)
    print('saved', OUT, 'and', OUT_SQL)


def verify(sql_text, checks, S, hrows):
    """Run the SQL in SQLite: every list query must give the Python list; the end rows must equal the Python model."""
    db = sqlite3.connect(':memory:', isolation_level=None)  # the SQL has its own BEGIN / COMMIT
    stmts, buf = [], []
    for line in sql_text.split('\n'):
        buf.append(line)
        if line.rstrip().endswith(';'):
            stmts.append('\n'.join(buf))
            buf = []
    lists = []
    for s in stmts:
        cur = db.execute(s)
        if 'XD11 List Mode' in s:
            lists.append([(a, c, d, int(q), st) for a, _p, c, _s, d, q, st in cur.fetchall()])
        if 'XD11 History section' in s:
            got_hist = cur.fetchall()
    assert len(lists) == len(checks), (len(lists), len(checks))
    for (label, L), got in zip(checks, lists):
        exp = [(x['asn'], x['h']['CUSTOMER_ORDER_NO'], x['h']['DESTINATION_CD'], x['q'], x['status']) for x in L]
        assert sorted(got) == sorted(exp), (label, got, exp)
    rows = db.execute(f'SELECT {", ".join(INSD_PK + REPL)} FROM TB_R_INSTRUCTION_D').fetchall()
    exp = {tuple(p[c] for c in INSD_PK + REPL) for p in S['INSD']}
    assert set(rows) == exp
    flags = db.execute('SELECT CUSTOMER_ORDER_NO, SERIAL_NO, PO_MAPPED_FLAG FROM TB_R_H0253_ORDER_CONTROL_PRE').fetchall()
    assert set(flags) == {(h['CUSTOMER_ORDER_NO'], h['SERIAL_NO'], h['PO_MAPPED_FLAG']) for h in S['H253']}
    assert len(got_hist) == len(hrows)
    print('SQLite check OK:', len(checks), 'list queries,', len(rows), 'TB_R_INSTRUCTION_D rows,', len(got_hist), 'history rows')


if __name__ == '__main__':
    main()
