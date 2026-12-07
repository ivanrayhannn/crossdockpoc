"""Diagrams of the final ERD (Entity_Relationship_Diagram_ERD_xdock_20261202_1.pdf, Visual Paradigm, 2-Dec-2026).
Columns and types: erd_final_text.txt (pdftotext -raw of the PDF; the columns of a table come before its name).
Keys, relationships and positions: read from the PDF picture (PK = key icon, FK = italic / arrow icon), written below.
Writes erd_final.json, erd_final.dot, ldm_final.dot and two HTML fragments (ERD, LDM) for the simulation page.
Run: python3 build_final_diagrams.py"""
import html
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
e = html.escape

# ---------- tables from the PDF text ----------
tables, cols = [], []
for line in open(os.path.join(HERE, 'erd_final_text.txt'), encoding='utf-8'):
    line = line.strip()
    if not line:
        continue
    line = re.sub(r'^(TB_[A-Z0-9_]+) ([A-Z][A-Z0-9_]+ )', r'\1\2', line)   # tool-added FK column printed as '<table> <column> <type>'
    m = re.match(r'^(\S+)\s+(.+)$', line)
    if re.fullmatch(r'TB_[A-Z0-9_]+', line):
        tables.append({'name': line, 'cols': cols})
        cols = []
    elif m:
        cols.append([m.group(1), m.group(2)])
T = {t['name']: t for t in tables}
PK = {
    'TB_T_PART_CANDIDATE': ['PROCESS_ID', 'SEQ_NO'], 'TB_T_PART_CANDIDATE_DEST': ['PROCESS_ID', 'SEQ_NO'],
    'TB_M_H0125_DESTINATION': ['DESTINATION_CD'], 'TB_M_PART_CANDIDATE': ['PART_NO', 'PERIOD'],
    'TB_M_PART_CANDIDATE_DEST': ['PART_NO', 'DEST_CODE', 'PERIOD', 'ORDER_TYPE'], 'TB_H_PART_CANDIDATE': ['PART_NO', 'PERIOD', 'EVENT_TYPE'],
    'TB_R_ACTUAL_DEMAND_SUMMARY': ['GROUPING_BUYER_CD', 'GROUPING_PD_CD', 'ORDER_TYPE_GROUP', 'DEMAND_MONTH_YEAR', 'PART_NO'],
    'TB_R_PART_MAD_RESULT': ['PERIOD', 'PART_NO'],
    'TB_H_STG_APPOLE_KANBAN': ['PART_NO', 'PERIOD', 'ACTION'],
    'TB_H_STG_APPOLE_EXPORT': ['PERIOD', 'PART_NO', 'DEST_CODE', 'BUYER_PD', 'ORDER_TYPE', 'ACTION'],
    'TB_H_STG_GTOPAS': ['PERIOD', 'P_NO', 'DESTINATION_CODE', 'ACTION'],
    'TB_R_H0253_ORDER_CONTROL_PRE': ['CUSTOMER_CD', 'CUSTOMER_ORDER_NO', 'ORDER_DT', 'ORDER_TIME', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SHIPPING_PART_NO', 'SERIAL_NO'],
    'TB_R_INSTRUCTION_H': ['ORDER_DT', 'SHIPPING_PART_NO', 'SUPPLIER_CD', 'SUPPLIER_PLANT'],
    'TB_R_INSTRUCTION_D': ['ORDER_DT', 'SHIPPING_PART_NO', 'SUPPLIER_CD', 'SUPPLIER_PLANT', 'CUSTOMER_ORDER_NO', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SERIAL_NO', 'SEQ_NO'],
}
FK = {  # FK columns shown in italic in the PDF (besides the columns the tool added, named <table><column>)
    'TB_M_PART_CANDIDATE_DEST': ['DEST_CODE'], 'TB_H_PART_CANDIDATE': ['PART_NO', 'PERIOD'], 'TB_R_PART_MAD_RESULT': ['PERIOD', 'PART_NO'],
    'TB_H_STG_APPOLE_KANBAN': ['PART_NO', 'PERIOD'], 'TB_H_STG_APPOLE_EXPORT': ['PERIOD', 'PART_NO', 'DEST_CODE', 'ORDER_TYPE'],
    'TB_H_STG_GTOPAS': ['PERIOD', 'P_NO', 'DESTINATION_CODE'],
    'TB_R_INSTRUCTION_D': ['ORDER_DT', 'SHIPPING_PART_NO', 'SUPPLIER_CD', 'SUPPLIER_PLANT', 'CUSTOMER_ORDER_NO', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SERIAL_NO'],
}
KIND = {'TB_T': 'Temporary (upload)', 'TB_M_H0125': 'Replicated (GTOPAS)', 'TB_R_ACTUAL': 'Replicated (GTOPAS)', 'TB_R_H0253': 'Replicated (GTOPAS)',
        'TB_H_STG': 'New: staging', 'TB_': 'New table (Crossdock)'}
COLOR = {'New table (Crossdock)': ('#123a6b', '#ffffff'), 'New: staging': ('#1f7a74', '#ffffff'), 'Replicated (GTOPAS)': ('#5b4a8b', '#ffffff'),
         'Temporary (upload)': ('#d9d9d9', '#0f2540')}
POS = {  # header position in the PDF picture (110 dpi), kept in the diagram
    'TB_T_PART_CANDIDATE': (92, 48), 'TB_T_PART_CANDIDATE_DEST': (188, 48), 'TB_M_H0125_DESTINATION': (303, 48), 'TB_M_PART_CANDIDATE_DEST': (435, 48),
    'TB_M_PART_CANDIDATE': (566, 48), 'TB_H_PART_CANDIDATE': (675, 48), 'TB_R_ACTUAL_DEMAND_SUMMARY': (798, 163), 'TB_H_STG_APPOLE_EXPORT': (215, 186),
    'TB_H_STG_GTOPAS': (362, 210), 'TB_H_STG_APPOLE_KANBAN': (515, 210), 'TB_R_PART_MAD_RESULT': (642, 210),
    'TB_R_H0253_ORDER_CONTROL_PRE': (112, 358), 'TB_R_INSTRUCTION_D': (292, 358), 'TB_R_INSTRUCTION_H': (474, 358),
}
REL = [  # parent, child, verb for the LDM
    ('TB_M_H0125_DESTINATION', 'TB_M_PART_CANDIDATE_DEST', 'receives'), ('TB_M_PART_CANDIDATE', 'TB_M_PART_CANDIDATE_DEST', 'is mapped to'),
    ('TB_M_PART_CANDIDATE', 'TB_H_PART_CANDIDATE', 'keeps changes in'), ('TB_M_PART_CANDIDATE', 'TB_H_STG_APPOLE_KANBAN', 'is sent to AP POLE as'),
    ('TB_M_PART_CANDIDATE_DEST', 'TB_H_STG_APPOLE_EXPORT', 'is sent to AP POLE as'), ('TB_M_PART_CANDIDATE_DEST', 'TB_H_STG_GTOPAS', 'is sent to GTOPAS as'),
    ('TB_M_PART_CANDIDATE', 'TB_R_PART_MAD_RESULT', 'is calculated in'), ('TB_R_PART_MAD_RESULT', 'TB_R_ACTUAL_DEMAND_SUMMARY', 'uses'),
    ('TB_R_H0253_ORDER_CONTROL_PRE', 'TB_R_INSTRUCTION_D', 'is packed in'), ('TB_R_INSTRUCTION_H', 'TB_R_INSTRUCTION_D', 'contains'),
]
LOGICAL = {
    'TB_M_H0125_DESTINATION': 'Destination', 'TB_M_PART_CANDIDATE': 'Crossdock Part', 'TB_M_PART_CANDIDATE_DEST': 'Part Destination Mapping',
    'TB_H_PART_CANDIDATE': 'Crossdock Part History', 'TB_R_PART_MAD_RESULT': 'MAD Volume Result', 'TB_R_ACTUAL_DEMAND_SUMMARY': 'Actual Demand Summary',
    'TB_H_STG_APPOLE_KANBAN': 'AP POLE Kanban Change', 'TB_H_STG_APPOLE_EXPORT': 'AP POLE Export Change', 'TB_H_STG_GTOPAS': 'GTOPAS Destination Change',
    'TB_R_H0253_ORDER_CONTROL_PRE': 'Customer Order Line', 'TB_R_INSTRUCTION_H': 'Crossdock ASN Draft', 'TB_R_INSTRUCTION_D': 'Crossdock ASN Draft Line',
}
kind = lambda n: next(v for k, v in KIND.items() if n.startswith(k))


def key(table, col):
    if col.startswith('TB_'):
        return 'FK (added by the tool)'
    return ', '.join(k for k, ok in (('PK', col in PK.get(table, [])), ('FK', col in FK.get(table, []))) if ok)


out = [{'name': t['name'], 'kind': kind(t['name']), 'cols': [[c, ty, key(t['name'], c)] for c, ty in t['cols']]} for t in tables]
json.dump(out, open(os.path.join(HERE, 'erd_final.json'), 'w'), indent=1)
FONT = 'IBM Plex Sans, Segoe UI, Arial, sans-serif'


def render(dot, prog, name, label, minw):
    open(os.path.join(HERE, name + '.dot'), 'w').write(dot)
    svg = subprocess.run([prog] + (['-n2'] if prog == 'neato' else []) + ['-Tsvg'], input=dot, capture_output=True, text=True, check=True).stdout
    svg = re.sub(r'<!--.*?-->', '', svg[svg.index('<svg'):], flags=re.S)
    return re.sub(r'<svg width="[^"]+" height="[^"]+"', f'<svg role="img" aria-label="{label}" style="min-width:{minw}px;width:100%;height:auto"', svg, count=1)


# ---------- physical ERD ----------
L = ['digraph ERD {', 'graph [bgcolor="transparent", splines=true, pad=0.3, outputorder=edgesfirst];', f'node [shape=plaintext, fontname="{FONT}", fontsize=10];',
     'edge [color="#4f6580", arrowsize=0.8, dir=both, arrowtail=tee, arrowhead=crow, penwidth=1.1];']
for t in out:
    bg, fg = COLOR[t['kind']]
    keys = [c for c in t['cols'] if c[2]]
    rows = ''.join(f'<tr><td align="left">{e(c[0])}</td><td align="left"><font color="#4f6580">{e(c[1])}</font></td><td align="left"><b>{e(c[2])}</b></td></tr>' for c in keys)
    more = len(t['cols']) - len(keys)
    rows += f'<tr><td align="left" colspan="3"><font color="#4f6580">+ {more} other columns</font></td></tr>' if more else ''
    x, y = POS[t['name']]
    L.append(f'{t["name"]} [pos="{x * 3.0},{-y * 3.4}!", label=<<table border="1" cellborder="0" cellspacing="0" cellpadding="3" color="#c9dcef" bgcolor="#ffffff">'
             f'<tr><td colspan="3" align="left" bgcolor="{bg}"><font color="{fg}"><b>{e(t["name"])}</b></font></td></tr>{rows}</table>>];')
L += [f'{a} -> {b};' for a, b, _ in REL] + ['}']
erd_svg = render('\n'.join(L), 'neato', 'erd_final', 'Final ERD: 14 Crossdock tables and their relationships', 1500)

# ---------- LDM ----------
AUDIT = re.compile(r'^(CREATED?_|CHANGED_|UPDATE_)')
attr = lambda c: c.replace('_CD', '_CODE').replace('_DT', '_DATE').replace('_', ' ').title().replace('Mad', 'MAD').replace('Dad', 'DAD').replace(' No', ' No.').replace('Po ', 'PO ').replace('Asn', 'ASN').replace('Nsp', 'NSP').replace('Pcs', 'Pcs').replace('Sts', 'Status')
G = {'New table (Crossdock)': ('#123a6b', '#ffffff'), 'New: staging': ('#1f7a74', '#ffffff'), 'Replicated (GTOPAS)': ('#5b4a8b', '#ffffff')}
L = ['digraph LDM {', 'graph [rankdir=LR, bgcolor="transparent", nodesep=0.5, ranksep=1.2, pad=0.3, splines=true];', f'node [shape=plaintext, fontname="{FONT}", fontsize=10];',
     f'edge [fontname="{FONT}", fontsize=9, color="#4f6580", fontcolor="#4f6580", dir=both, arrowtail=teetee, arrowhead=crow, arrowsize=0.8];']
for t in out:
    if t['name'] not in LOGICAL:
        continue
    real = [c for c in t['cols'] if not c[0].startswith('TB_')]
    ids = [c for c in real if 'PK' in c[2]]
    rest = [c for c in real if not c[2] and not AUDIT.match(c[0])]
    rows = ''.join(f'<tr><td align="left"><u>{e(attr(c[0]))}</u></td><td align="left"><font color="#4f6580">id{" · ref" if "FK" in c[2] else ""}</font></td></tr>' for c in ids)
    rows += ''.join(f'<tr><td align="left">{e(attr(c[0]))}</td><td></td></tr>' for c in rest[:6])
    rows += f'<tr><td align="left" colspan="2"><font color="#4f6580">+ {len(rest) - 6} more attributes</font></td></tr>' if len(rest) > 6 else ''
    bg, fg = G[t['kind']]
    L.append(f'{t["name"]} [label=<<table border="1" cellborder="0" cellspacing="0" cellpadding="3" color="#c9dcef" bgcolor="#ffffff" style="rounded">'
             f'<tr><td colspan="2" align="left" bgcolor="{bg}"><font color="{fg}"><b>{e(LOGICAL[t["name"]])}</b></font></td></tr>{rows}</table>>];')
L += [f'{a} -> {b} [label="{v}"];' for a, b, v in REL] + ['}']
ldm_svg = render('\n'.join(L), 'dot', 'ldm_final', 'Final LDM: 12 Crossdock entities and their relationships', 1300)

# ---------- HTML fragments ----------
chips = ''.join(f'<span class="kchip"><i style="background:{bg}"></i>{e(k)}</span>' for k, (bg, _) in COLOR.items())
cards = ''.join(
    f'<details class="tcard"><summary><i style="background:{COLOR[t["kind"]][0]}"></i><b>{e(t["name"])}</b> <span class="note">{len(t["cols"])} columns · {e(t["kind"])}</span></summary>'
    f'<div class="tbl"><table><thead><tr><th>Column</th><th>Type</th><th>Key</th></tr></thead><tbody>'
    + ''.join(f'<tr><td>{e(c[0])}</td><td>{e(c[1])}</td><td>{e(c[2])}</td></tr>' for c in t['cols']) + '</tbody></table></div></details>'
    for t in out)
open(os.path.join(HERE, 'erd_final_fragment.html'), 'w').write(
    f'<div class="erdkinds">{chips}<span class="note">Line: 1 (bar) to N (crow foot). Only key columns are drawn; open a table below for all columns. '
    f'Positions as in the PDF.</span></div><div class="tbl erd">{erd_svg}</div><h3>All columns ({len(out)} tables)</h3><div class="tcards">{cards}</div>')
rows = ''.join(f'<tr><td>{e(LOGICAL[t["name"]])}</td><td>{e(t["name"])}</td><td>{e(t["kind"])}</td><td class="t">{e(", ".join(attr(c[0]) for c in t["cols"] if "PK" in c[2]))}</td></tr>'
               for t in out if t['name'] in LOGICAL)
open(os.path.join(HERE, 'ldm_final_fragment.html'), 'w').write(
    '<p class="note">Entities by business name; underlined = identifier; no data types; audit columns left out. Bar-bar = exactly one, crow foot = many; '
    'the label reads from left to right. TB_T_PART_CANDIDATE and TB_T_PART_CANDIDATE_DEST are upload work tables, not in the LDM.</p>'
    f'<div class="tbl erd">{ldm_svg}</div><h3>Entity to table</h3><div class="tbl"><table><thead><tr><th>Entity</th><th>Table</th><th>Group</th><th>Identifier</th></tr></thead><tbody>{rows}</tbody></table></div>')
print('tables', len(out), [len(t['cols']) for t in out])
