"""Build one BCT script workbook per scenario (format "ST_BCT_Script_...").

Usage:
  python3 build_bct_script.py SCRIPTS.json OUT_DIR            every script
  python3 build_bct_script.py SCRIPTS.json OUT_DIR 1.2 1.15   only these scenario numbers
  python3 build_bct_script.py SCRIPTS.json --check            validate only

Template: ../assets/bct_script_template.xlsx (sheets Revision, Test Script, Evidence, Data Preparation).
Format of SCRIPTS.json: references/script-schema.md.
"""
import json
import re
import sys
import textwrap
from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import column_index_from_string as CI
from openpyxl.utils import get_column_letter as L

TEMPLATE = Path(__file__).resolve().parent.parent / 'assets' / 'bct_script_template.xlsx'

# Test Script grid: block start column, width in characters (Arial 8 on 1.43 wide columns)
COLS = {'no': 'B', 'function': 'E', 'procedure': 'W', 'checking': 'AU', 'expected': 'BP', 'evidence': 'CQ'}
WRAP = {'function': 24, 'procedure': 46, 'checking': 42, 'expected': 52}
LAST_COL = 'CW'
FIRST_ROW = 18
EVIDENCE_GAP = 36

thin, hair = Side(style='thin'), Side(style='hair')
F8 = Font(name='Arial', size=8)
F8B = Font(name='Arial', size=8, bold=True)
SECTION_FILL = PatternFill('solid', fgColor='FCD5B4')
TITLE_FILL = PatternFill('solid', fgColor='C2D69B')
LEFT = Alignment(horizontal='left', vertical='center')
CENTER = Alignment(horizontal='center', vertical='center')


class SpecError(Exception):
    pass


def check(spec):
    errs = []
    for k in ('project', 'author', 'scripts'):
        if not spec.get(k):
            errs.append(f'missing "{k}"')
    seen = set()
    for i, s in enumerate(spec.get('scripts', []), 1):
        tag = f'script {s.get("no", i)}'
        if not s.get('no') or not s.get('name'):
            errs.append(f'{tag}: "no" and "name" are required')
        if s.get('no') in seen:
            errs.append(f'{tag}: number used twice')
        seen.add(s.get('no'))
        if len(s.get('preparation', [])) > 4:
            errs.append(f'{tag}: at most 4 preparation lines')
        if not any('function' in st for st in s.get('steps', [])):
            errs.append(f'{tag}: no step with "function"')
        for st in s.get('steps', []):
            if 'section' not in st and 'function' not in st:
                errs.append(f'{tag}: a step needs "section" or "function"')
        for d in s.get('data', []):
            n = len(d.get('columns', []))
            for r in d.get('rows', []):
                if len(r) != n:
                    errs.append(f'{tag}: data "{d.get("title")}" row {r} has {len(r)} values, {n} columns')
    if errs:
        raise SpecError('\n'.join(errs))


def lines(items, width):
    """Return (indent, text) rows. "- x" -> bullet, "  x" -> indented, wrapped to width."""
    out = []
    for item in items or []:
        if item.startswith('  '):
            ind, txt = 2, item.strip()
        elif item.startswith('- '):
            ind, txt = 1, item[2:]
        else:
            ind, txt = 0, item
        parts = textwrap.wrap(txt, max(10, width - 3 * ind)) or ['']
        for k, p in enumerate(parts):
            out.append((ind, p, k == 0))
    return out


def put(ws, row, col, ind, text, first, bold=False):
    c0 = CI(col)
    if ind == 1 and first:
        ws.cell(row, c0, '-').font = F8
    c = ws.cell(row, c0 + (1 if ind == 1 else 3 if ind == 2 else 0), text)
    c.font, c.alignment = (F8B if bold else F8), LEFT


def frame(ws, r1, r2, top=hair):
    starts = [CI(COLS[k]) for k in ('no', 'function', 'procedure', 'checking', 'expected', 'evidence')]
    last = CI(LAST_COL)
    for r in range(r1, r2 + 1):
        for c in range(CI('B'), last + 1):
            cell = ws.cell(r, c)
            b = copy(cell.border)
            left = thin if c in starts else b.left
            right = thin if c == last else b.right
            tp = top if r == r1 else b.top
            cell.border = Border(left=left, right=right, top=tp, bottom=b.bottom)


def test_script(ws, s):
    ws['Q6'] = s['no']
    for i, p in enumerate(s.get('preparation', [])):
        ws.cell(9 + i, CI('R'), f'- {p}').font = F8
    r, n, ev = FIRST_ROW, 0, 0
    evid = []
    for st in s['steps']:
        if 'section' in st:
            for c in range(CI('E'), CI('V') + 1):
                ws.cell(r, c).fill = SECTION_FILL
            c = ws.cell(r, CI('E'), st['section'])
            c.font, c.alignment = F8B, LEFT
            frame(ws, r, r)
            r += 1
            continue
        n += 1
        blocks = {k: lines(st.get(k) if k != 'function' else [st['function']], WRAP[k])
                  for k in ('function', 'procedure', 'checking', 'expected')}
        height = max(len(v) for v in blocks.values())
        ws.merge_cells(f'B{r}:D{r}')
        c = ws.cell(r, CI('B'), n)
        c.font, c.alignment = F8B, CENTER
        for k, rows in blocks.items():
            for i, (ind, txt, first) in enumerate(rows):
                put(ws, r + i, COLS[k], ind, txt, first)
        if st.get('evidence', True):
            ev += 1
            c = ws.cell(r, CI('CQ'), f'Evidence {ev}')
            c.font, c.alignment = F8B, LEFT
            evid.append((ev, n, st['function'], (st.get('expected') or [''])[0]))
        frame(ws, r, r + height)
        r += height + 1
    for c in range(CI('B'), CI(LAST_COL) + 1):
        cell = ws.cell(r - 1, c)
        cell.border = Border(left=cell.border.left, right=cell.border.right, top=cell.border.top, bottom=thin)
    for k in range(FIRST_ROW, r):
        ws.row_dimensions[k].height = 11.1
    ws.print_area = f'A1:{LAST_COL}{r}'
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return evid


def evidence(ws, evid):
    for ev, step, func, exp in evid:
        r = 8 + (ev - 1) * EVIDENCE_GAP
        ws.cell(r, 3, f'Evidence {ev}').font = Font(name='Arial', size=9, bold=True)
        note = ws.cell(r + 1, 3, f'Step {step} {func}: {exp.lstrip("- ")}')
        note.font = Font(name='Arial', size=8, italic=True, color='595959')
        ws.cell(r + 2, 3, 'Paste the screenshot below.').font = Font(name='Arial', size=8, italic=True, color='808080')


def data_prep(ws, data):
    r = 1
    widths = {}
    for k, d in enumerate(data, 1):
        cols = d['columns']
        title = f'{k}. {d["title"]}' + (f'  ({d["table"]})' if d.get('table') else '')
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=max(4, len(cols)))
        c = ws.cell(r, 1, title)
        c.font, c.fill, c.alignment = Font(name='Calibri', size=9, bold=True), TITLE_FILL, LEFT
        if d.get('note'):
            ws.cell(r + 1, 1, d['note']).font = Font(name='Calibri', size=9, italic=True)
        hr = r + 2
        box = Border(left=thin, right=thin, top=thin, bottom=thin)
        for i, h in enumerate(cols, 1):
            c = ws.cell(hr, i, h)
            c.font, c.border, c.fill = Font(name='Calibri', size=9, bold=True), box, PatternFill('solid', fgColor='D9D9D9')
            widths[i] = max(widths.get(i, 8), len(str(h)) + 2)
        for j, row in enumerate(d.get('rows', []), 1):
            for i, v in enumerate(row, 1):
                c = ws.cell(hr + j, i, v)
                c.font, c.border = Font(name='Calibri', size=9), box
                if isinstance(v, str):
                    c.number_format = '@'
                widths[i] = max(widths.get(i, 8), min(40, len(str(v)) + 2))
        r = hr + len(d.get('rows', [])) + 3
    for i, w in widths.items():
        ws.column_dimensions[L(i)].width = w


def safe(name):
    return re.sub(r'_+', '_', re.sub(r'[^A-Za-z0-9.]+', '_', name)).strip('_')


def build_one(spec, s, out_dir):
    wb = load_workbook(TEMPLATE)
    rv = wb['Revision']
    rv['H2'], rv['O3'], rv['O4'] = spec.get('phase', 'ST'), spec.get('block', 'ST'), spec.get('document', 'BCT')
    rv['AB2'], rv['CC2'] = spec['project'], spec.get('version', '0.1')
    rv['AT3'] = f'{s["no"]} {s["name"]}'
    rv['CC3'], rv['CO3'] = spec.get('created', ''), spec['author']
    revs = s.get('revisions') or spec.get('revisions') or [
        {'rev': spec.get('version', '0.1'), 'author': spec['author'], 'date': spec.get('created', ''), 'desc': '1st created document'}]
    for i, v in enumerate(revs):
        rr = 10 + i
        rv[f'C{rr}'], rv[f'M{rr}'], rv[f'Z{rr}'], rv[f'AU{rr}'] = v['rev'], v['author'], v['date'], v['desc']
    wb['Test Script']['CC2'] = '=Revision!CC2'
    evid = test_script(wb['Test Script'], s)
    evidence(wb['Evidence'], evid)
    if s.get('data'):
        data_prep(wb['Data Preparation'], s['data'])
    else:
        del wb['Data Preparation']
    wb.active = 1
    prefix = spec.get('file_prefix', 'ST_BCT_Script')
    out = Path(out_dir) / f'{prefix}_{s["no"]}_-_{safe(s["name"])}.xlsx'
    wb.save(out)
    return out, len(evid)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    spec = json.loads(Path(argv[1]).read_text(encoding='utf-8'))
    try:
        check(spec)
    except SpecError as e:
        print('spec error:\n' + str(e))
        return 1
    if argv[2] == '--check':
        print(f'spec ok: {len(spec["scripts"])} scripts')
        return 0
    out_dir = Path(argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    only = set(argv[3:])
    for s in spec['scripts']:
        if only and s['no'] not in only:
            continue
        out, n = build_one(spec, s, out_dir)
        print(f'written {out.name}: {n} evidences')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
