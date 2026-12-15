"""Build a BCT (Business Continuity Test) scenario matrix workbook from a spec JSON.

Usage:
  python3 build_bct.py SPEC.json OUT.xlsx           scenarios from the spec
  python3 build_bct.py SPEC.json OUT.xlsx --blank   same columns, rows left empty
  python3 build_bct.py SPEC.json --check            validate the spec only

Sheets: Guide, Scenario Matrix, Data Test, Lists (hidden). Format: references/spec-schema.md.
"""
import json
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

FONT = 'Aptos Narrow'
thin = Side(style='thin')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
F_HEAD = PatternFill('solid', fgColor='D9D9D9')
F_DATA = PatternFill('solid', fgColor='F7C7AC')
F_OPS = PatternFill('solid', fgColor='C1F0C8')
F_EXEC = PatternFill('solid', fgColor='CAEDFB')
F_RED = PatternFill('solid', fgColor='FFC7CE')
F_GREEN = PatternFill('solid', fgColor='C6EFCE')
F_MARK = PatternFill('solid', fgColor='FCE4D6')
CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
TOP = Alignment(vertical='top', wrap_text=True)

DEFAULT_LISTS = {
    'result': ['OK', 'NG'],
    'exec_status': ['Not Yet', 'On Progress', 'Done', 'Pending'],
    'actual': ['Match expectation', 'Not match'],
    'type': ['Normal', 'Abnormal'],
}
EXTRA_COLS = ['Test Date', 'Evidence', 'Remark / Defect No']


class SpecError(Exception):
    pass


def load(path):
    spec = json.loads(Path(path).read_text(encoding='utf-8'))
    for k in ('title', 'data_variation', 'operation_variation'):
        if not spec.get(k):
            raise SpecError(f'missing "{k}"')
    spec.setdefault('scenarios', [])
    spec.setdefault('data_sets', [])
    spec.setdefault('blank_rows', 60)
    spec['lists'] = {**DEFAULT_LISTS, **spec.get('lists', {})}
    return spec


def resolve(spec):
    """Map every data value and op id to its column offset; check every scenario."""
    keys, seen = [], {}
    for g in spec['data_variation']:
        for v in g['values']:
            keys.append(f"{g['group']}: {v}")
            seen.setdefault(v, []).append(g['group'])
    dv = {k: i for i, k in enumerate(keys)}
    ops = {}
    for i, o in enumerate(spec['operation_variation']):
        oid = o.split()[0]
        if oid in ops:
            raise SpecError(f'operation id {oid} used twice')
        ops[oid] = i
    sets = {d['name'] for d in spec['data_sets']}
    errs = []
    for n, s in enumerate(spec['scenarios'], 1):
        s['_dv'] = []
        for v in s.get('data', []):
            if v in dv:
                s['_dv'].append(dv[v])
            elif len(seen.get(v, [])) == 1:
                s['_dv'].append(dv[f'{seen[v][0]}: {v}'])
            elif v in seen:
                errs.append(f'scenario {n}: "{v}" is in groups {seen[v]}; write "Group: {v}"')
            else:
                errs.append(f'scenario {n}: data value "{v}" not in data_variation')
        s['_op'] = []
        for o in s.get('ops', []):
            if o in ops:
                s['_op'].append(ops[o])
            else:
                errs.append(f'scenario {n}: operation "{o}" not in operation_variation')
        if s.get('type') and s['type'] not in spec['lists']['type']:
            errs.append(f'scenario {n}: type "{s["type"]}" not in {spec["lists"]["type"]}')
        if s.get('expected') and s['expected'] not in spec['lists']['result']:
            errs.append(f'scenario {n}: expected "{s["expected"]}" not in {spec["lists"]["result"]}')
        td = s.get('test_data')
        if td and sets and td not in sets:
            errs.append(f'scenario {n}: test_data "{td}" not in data_sets')
        if not s.get('scenario'):
            errs.append(f'scenario {n}: empty "scenario"')
    if errs:
        raise SpecError('\n'.join(errs))
    return keys


def head(ws, rng, text, fill, rot=0, size=10):
    first = rng.split(':')[0]
    if ':' in rng:
        ws.merge_cells(rng)
        for row in ws[rng]:
            for c in row:
                c.border, c.fill = BOX, fill
    c = ws[first]
    c.value, c.fill, c.border = text, fill, BOX
    c.font = Font(name=FONT, size=size, bold=True)
    c.alignment = Alignment(horizontal='center', vertical='bottom' if rot else 'center',
                            wrap_text=True, textRotation=rot)


def guide(wb, spec):
    ws = wb.active
    ws.title = 'Guide'
    lines = [
        (spec['title'], 16, True),
        ('BCT (Business Continuity Test) checks complete business flows end to end, across screens, batches and interfaces.', 11, False),
        ('', 11, False),
        ('How to fill the Scenario Matrix', 12, True),
        ('1. One row is one end-to-end scenario. Write it as a business action, not as a screen step.', 11, False),
        ('2. Type: Normal for the expected business flow, Abnormal for errors, failures and unusual timing. PIC: the person who runs the test. Test Data: the set in sheet Data Test.', 11, False),
        ('3. Expected Result: OK when the flow should succeed, NG when the system should stop it (error or validation).', 11, False),
        ('4. Data Variation: mark with "O" each data condition the scenario uses.', 11, False),
        ('5. Operation Variation: mark with "O" each function (screen, batch, interface) the scenario passes through.', 11, False),
        ('6. During the test: set Execution Status, Actual Result, Detail, Test Date and Evidence.', 11, False),
        ('7. The Coverage row counts scenarios per variation. A red 0 means that variation is not tested yet.', 11, False),
        ('', 11, False),
        ('Colours', 12, True),
        ('Orange header: Data Variation. Green header: Operation Variation. Blue header: filled during execution.', 11, False),
    ]
    for extra in spec.get('guide_notes', []):
        lines.append((extra, 11, False))
    for i, (t, sz, b) in enumerate(lines, 1):
        ws.cell(i, 1, t).font = Font(name=FONT, size=sz, bold=b)
    ws.column_dimensions['A'].width = 120


def matrix(wb, spec, keys, blank):
    ws = wb.create_sheet('Scenario Matrix')
    lists = spec['lists']
    c_exp, c_dv = 6, 8
    c_op = c_dv + len(keys)
    ops = spec['operation_variation']
    c_ex = c_op + len(ops)
    c_ar, c_rm = c_ex + 1, c_ex + 3
    last = c_rm + len(EXTRA_COLS) - 1

    ws['A1'] = spec['title']
    ws['A1'].font = Font(name=FONT, size=16, bold=True)
    ws['A2'] = spec.get('note', 'Mark the variations of each scenario with "O". Fill Execution Status and Actual Result during the test.')
    ws['A2'].font = Font(name=FONT, size=10, italic=True)

    for i, t in enumerate(['No', 'Scenario', 'Type', 'PIC', 'Test Data'], 1):
        head(ws, f'{L(i)}3:{L(i)}5', t, F_HEAD)
    head(ws, f'{L(c_exp)}3:{L(c_exp + 1)}4', 'Expected Result', F_HEAD)
    head(ws, f'{L(c_exp)}5', 'Result', F_HEAD)
    head(ws, f'{L(c_exp + 1)}5', 'Detail Result', F_HEAD)
    head(ws, f'{L(c_dv)}3:{L(c_op - 1)}3' if len(keys) > 1 else f'{L(c_dv)}3', 'Data Variation', F_DATA)
    col = c_dv
    for g in spec['data_variation']:
        n = len(g['values'])
        head(ws, f'{L(col)}4:{L(col + n - 1)}4' if n > 1 else f'{L(col)}4', g['group'], F_DATA)
        for v in g['values']:
            head(ws, f'{L(col)}5', v, F_DATA, rot=90)
            col += 1
    head(ws, f'{L(c_op)}3:{L(c_ex - 1)}4' if len(ops) > 1 else f'{L(c_op)}3:{L(c_op)}4', 'Operation Variation', F_OPS)
    for i, o in enumerate(ops):
        head(ws, f'{L(c_op + i)}5', o, F_OPS, rot=90, size=9)
    head(ws, f'{L(c_ex)}3:{L(c_ex)}5', 'Execution Status', F_EXEC)
    head(ws, f'{L(c_ar)}3:{L(c_ar + 1)}4', 'Actual Result', F_EXEC)
    head(ws, f'{L(c_ar)}5', 'Result', F_EXEC)
    head(ws, f'{L(c_ar + 1)}5', 'Detail Actual Result', F_EXEC)
    for i, t in enumerate(EXTRA_COLS, c_rm):
        head(ws, f'{L(i)}3:{L(i)}5', t, F_EXEC)

    widths = {1: 6, 2: 60, 3: 10, 4: 12, 5: 10, c_exp: 9, c_exp + 1: 50, c_ex: 12,
              c_ar: 17, c_ar + 1: 45, c_rm: 12, c_rm + 1: 22, c_rm + 2: 24}
    for i in range(1, last + 1):
        ws.column_dimensions[L(i)].width = widths.get(i, 3.6)
    ws.row_dimensions[4].height = 42
    ws.row_dimensions[5].height = 190

    first = 6
    rows = [] if blank else spec['scenarios']
    end = first + max(len(rows), spec['blank_rows']) - 1
    for r in range(first, end + 1):
        ws.cell(r, 1, f'=IF(B{r}="","",ROW()-{first - 1})')
        for c in range(1, last + 1):
            cell = ws.cell(r, c)
            cell.border, cell.font = BOX, Font(name=FONT, size=10)
            cell.alignment = TOP if c in (2, c_exp + 1, c_ar + 1, c_rm + 2) else CENTER
        ws.row_dimensions[r].height = 30
    for k, s in enumerate(rows):
        r = first + k
        vals = {2: s['scenario'], 3: s.get('type') or lists['type'][0], 4: s.get('pic'), 5: s.get('test_data'), c_exp: s.get('expected'),
                c_exp + 1: s.get('expected_detail'), c_ex: s.get('status') or lists['exec_status'][0],
                c_ar: s.get('actual'), c_ar + 1: s.get('actual_detail'), c_rm: s.get('test_date'),
                c_rm + 1: s.get('evidence'), c_rm + 2: s.get('remark')}
        for c, v in vals.items():
            if v not in (None, ''):
                ws.cell(r, c, v)
        longest = max(len(s['scenario']) / 70, len(s.get('expected_detail') or '') / 58,
                      len(s.get('actual_detail') or '') / 52)
        ws.row_dimensions[r].height = max(30, 14 * (int(longest) + 1) + 4)
        for i in s['_dv']:
            ws.cell(r, c_dv + i, 'O')
        for i in s['_op']:
            ws.cell(r, c_op + i, 'O')

    cov = end + 1
    ws.cell(cov, 2, 'Coverage (number of scenarios per variation)').font = Font(name=FONT, size=10, bold=True)
    for c in range(c_dv, c_ex):
        cell = ws.cell(cov, c, f'=COUNTIF({L(c)}{first}:{L(c)}{end},"O")')
        cell.font, cell.alignment, cell.border = Font(name=FONT, size=10, bold=True), CENTER, BOX
    ws.conditional_formatting.add(f'{L(c_dv)}{cov}:{L(c_ex - 1)}{cov}',
                                  CellIsRule(operator='equal', formula=['0'], fill=F_RED))

    ex, ar = L(c_ex), L(c_ar)
    done = 'Done' if 'Done' in lists['exec_status'] else lists['exec_status'][-1]
    ok, ng = lists['actual'][0], lists['actual'][-1]
    summ = [('Total', f'=COUNTA(B{first}:B{end})'), ('Done', f'=COUNTIF({ex}{first}:{ex}{end},"{done}")'),
            (lists['type'][0], f'=COUNTIF(C{first}:C{end},"{lists["type"][0]}")'),
            (lists['type'][-1], f'=COUNTIF(C{first}:C{end},"{lists["type"][-1]}")'),
            ('Match', f'=COUNTIF({ar}{first}:{ar}{end},"{ok}")'), ('Not match', f'=COUNTIF({ar}{first}:{ar}{end},"{ng}")')]
    for i, (k, f) in enumerate(summ):
        r, lc = 1 + (i % 2), [c_ar, c_exp + 1, c_rm][i // 2]
        ws.cell(r, lc, k).font = Font(name=FONT, size=10, bold=True)
        ws.cell(r, lc).alignment = Alignment(horizontal='right')
        v = ws.cell(r, lc + 1, f)
        v.font, v.alignment = Font(name=FONT, size=10, bold=True), Alignment(horizontal='left')

    def dvl(formula, rng):
        d = DataValidation(type='list', formula1=formula, allow_blank=True)
        ws.add_data_validation(d)
        d.add(rng)
    q = lambda xs: '"' + ','.join(xs) + '"'
    dvl('"O"', f'{L(c_dv)}{first}:{L(c_ex - 1)}{end}')
    dvl(q(lists['result']), f'{L(c_exp)}{first}:{L(c_exp)}{end}')
    dvl(q(lists['type']), f'C{first}:C{end}')
    dvl(q(lists['exec_status']), f'{ex}{first}:{ex}{end}')
    dvl(q(lists['actual']), f'{ar}{first}:{ar}{end}')
    if spec['data_sets']:
        dvl(f"=Lists!$A$2:$A${1 + len(spec['data_sets'])}", f'E{first}:E{end}')

    ws.conditional_formatting.add(f'{ar}{first}:{ar}{end}', CellIsRule(operator='equal', formula=[f'"{ng}"'], fill=F_RED))
    ws.conditional_formatting.add(f'{ar}{first}:{ar}{end}', CellIsRule(operator='equal', formula=[f'"{ok}"'], fill=F_GREEN))
    ws.conditional_formatting.add(f'{L(c_exp)}{first}:{L(c_exp)}{end}',
                                  CellIsRule(operator='equal', formula=['"NG"'], font=Font(color='C00000', bold=True)))
    ws.conditional_formatting.add(f'{L(c_dv)}{first}:{L(c_ex - 1)}{end}',
                                  CellIsRule(operator='equal', formula=['"O"'], fill=F_MARK))
    ws.freeze_panes = f'{L(c_exp)}{first}'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = '3:5'
    ws.sheet_view.zoomScale = 90


def data_test(wb, spec, blank):
    ws = wb.create_sheet('Data Test')
    ws['A1'] = 'Test data per set. Refer to the set name in column Test Data of the Scenario Matrix.'
    ws['A1'].font = Font(name=FONT, size=10, italic=True)
    col = 1
    for d in spec['data_sets']:
        cols, n = d['columns'], len(d['columns'])
        label = f"{d['name']}  {d['title']}" if d.get('title') else d['name']
        head(ws, f'{L(col)}3:{L(col + n - 1)}3' if n > 1 else f'{L(col)}3', label, F_DATA)
        for i, h in enumerate(cols):
            head(ws, f'{L(col + i)}4', h, F_HEAD)
            ws.column_dimensions[L(col + i)].width = 14
        rows = [] if blank else d.get('rows', [])
        for r in range(5, 5 + max(20, len(rows))):
            for i in range(n):
                c = ws.cell(r, col + i)
                c.border, c.font = BOX, Font(name=FONT, size=10)
        for k, row in enumerate(rows):
            for i, v in enumerate(row):
                ws.cell(5 + k, col + i, v)
        ws.column_dimensions[L(col + n)].width = 3
        col += n + 1
    ws.freeze_panes = 'A5'


def lists_sheet(wb, spec):
    ws = wb.create_sheet('Lists')
    ws['A1'] = 'Test Data set'
    for i, d in enumerate(spec['data_sets'], 2):
        ws.cell(i, 1, d['name'])
    for c, k in enumerate(['result', 'exec_status', 'actual', 'type'], 2):
        ws.cell(1, c, k)
        for i, v in enumerate(spec['lists'][k], 2):
            ws.cell(i, c, v)
    ws.sheet_state = 'hidden'


def build(spec_path, out, blank=False):
    spec = load(spec_path)
    keys = resolve(spec)
    wb = Workbook()
    guide(wb, spec)
    matrix(wb, spec, keys, blank)
    data_test(wb, spec, blank)
    lists_sheet(wb, spec)
    wb.active = 1
    wb.save(out)
    print(f'written {out}: {0 if blank else len(spec["scenarios"])} scenarios, '
          f'{len(keys)} data values, {len(spec["operation_variation"])} operations')
    if not blank:
        used_d = {i for s in spec['scenarios'] for i in s['_dv']}
        used_o = {i for s in spec['scenarios'] for i in s['_op']}
        gaps = [keys[i] for i in range(len(keys)) if i not in used_d] + \
               [spec['operation_variation'][i] for i in range(len(spec['operation_variation'])) if i not in used_o]
        if gaps:
            print('not covered by any scenario:', '; '.join(gaps))


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    try:
        if '--check' in argv:
            spec = load(argv[1])
            resolve(spec)
            print('spec ok')
            return 0
        build(argv[1], argv[2], '--blank' in argv)
    except SpecError as e:
        print('spec error:\n' + str(e))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
