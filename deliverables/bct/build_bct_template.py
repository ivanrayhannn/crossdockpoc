"""BCT (Business Continuity Test) scenario matrix template for Crossdock NSP.

Layout follows the reference "NSP Batch 3 CR BCT Scenario" (Sheet1 + Data Test):
one row per end-to-end scenario, Data Variation and Operation Variation marked with "O",
then Execution Status and Actual Result filled during the test.

Output (same folder):
  BCT_Scenario_Template.xlsx        with Crossdock example rows
  BCT_Scenario_Template_Blank.xlsx  same columns, no rows filled
Run: python3 deliverables/bct/build_bct_template.py
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

HERE = Path(__file__).resolve().parent
TITLE = 'Crossdock NSP - BCT Scenario Matrix'
FONT = 'Aptos Narrow'
BLANK_ROWS = 60

# Data Variation: (group, [values]). Mark one or more values per scenario with "O".
DATA_VAR = [
    ('Part Status', ['Candidate', 'Active', 'Inactive']),
    ('Max Shipping Box', ['Lower', 'Higher', 'Same']),
    ('Destination', ['Added', 'Removed', 'Moved']),
    ('Send to AP POLE', ['First send', 'Next send']),
    ('Upload File', ['Valid', 'Invalid']),
]
# Operation Variation: functions the scenario passes through.
OPS = [
    'XD01 Cross Dock Part Master Screen',
    'XD02 Cross Dock Part Master Upload Batch',
    'XD03 Part and Destination Mapping Upload Batch',
    'XD04 Actual Demand Summary Synch to NSP',
    'XD05 DAD Volume Calculation Batch',
    'XD06 IF Cross Dock Master to GTOPAS',
    'XD07 RPA Cross Dock Master to AP POLE',
    'XD08 Order Control Information to NSP Batch',
    'XD09 Mapping Customer Order and PO Batch',
    'XD10 ASN Cross Dock Creation Screen',
    'XD11 Change Order Number Screen',
    'XD13 Destination Master Synch into NSP',
    'XD15 ASN Crossdock Inquiry Screen (Buffer)',
]
EXEC_STATUS = ['Not Yet', 'On Progress', 'Done', 'Pending']
RESULT = ['OK', 'NG']
ACTUAL = ['Match expectation', 'Not match']

# Example rows: (scenario, PIC, test data, expected OK/NG, expected detail, data values, ops)
EXAMPLES = [
    ('Upload new part as Candidate, then search it in Part Master screen', '', 'Set A',
     'OK', 'Part shown with status Candidate. No staging row is written.',
     ['Candidate', 'Valid'], ['XD02', 'XD01']),
    ('Upload Part Master file with wrong format', '', 'Set A',
     'NG', 'Batch stops and shows the error message. No data is changed.',
     ['Invalid'], ['XD02']),
    ('Activate part and send it to AP POLE and GTOPAS for the first time', '', 'Set A',
     'OK', 'AP POLE Kanban ADD and Export ADD. GTOPAS ADD per destination.',
     ['Active', 'First send'], ['XD01', 'XD06', 'XD07']),
    ('Lower Max Shipping Box of an Active part, then Sync', '', 'Set B',
     'OK', 'File EXPORT_PRE is uploaded before KANBAN (OPERATION_TYPE 1).',
     ['Active', 'Lower', 'Next send'], ['XD01', 'XD07']),
    ('Raise Max Shipping Box of an Active part, then Sync', '', 'Set B',
     'OK', 'File KANBAN is uploaded before EXPORT_POST (OPERATION_TYPE 2).',
     ['Active', 'Higher', 'Next send'], ['XD01', 'XD07']),
    ('Add a destination by mapping upload, Max unchanged, then Sync', '', 'Set C',
     'OK', 'Kanban header EDIT (OPERATION_TYPE 5) is not uploaded. EXPORT_POST only. GTOPAS ADD.',
     ['Active', 'Same', 'Added', 'Next send', 'Valid'], ['XD03', 'XD01', 'XD06', 'XD07']),
    ('Remove a destination (allocation 0), then Sync', '', 'Set C',
     'OK', 'Export row DELETE in EXPORT_POST. GTOPAS DELETE for that destination.',
     ['Active', 'Same', 'Removed', 'Next send'], ['XD01', 'XD06', 'XD07']),
    ('Move allocation between two destinations, Max unchanged', '', 'Set C',
     'OK', 'Both Export rows EDIT, the lowered one first. No GTOPAS row.',
     ['Active', 'Same', 'Moved', 'Next send'], ['XD01', 'XD07']),
    ('Change part from Active to Inactive, then Sync', '', 'Set B',
     'OK', 'All destinations sent as DELETE (0). Kanban stays in AP POLE.',
     ['Inactive', 'Removed', 'Next send'], ['XD01', 'XD06', 'XD07']),
    ('Calculate DAD after Actual Demand synch', '', 'Set D',
     'OK', 'DAD volume per part and destination is calculated. Last Calc is updated.',
     ['Active'], ['XD04', 'XD05', 'XD01']),
    ('Create ASN Crossdock from Order Control data, then check it in Inquiry', '', 'Set D',
     'OK', 'ASN is created and shown in ASN Crossdock Inquiry.',
     ['Active'], ['XD08', 'XD09', 'XD10', 'XD15']),
]

# Data Test blocks: (set name, columns, rows)
DATA_SETS = [
    ('Set A  New / Candidate parts', ['PART_NO', 'PART_STATUS', 'PCS_CASE', 'MAX'],
     [['DUMMY-001', 'Candidate', 8, 20], ['DUMMY-002', 'Candidate', 4, 16]]),
    ('Set B  Active parts (Max change)', ['PART_NO', 'PERIOD', 'MAX_BEFORE', 'MAX_AFTER'],
     [['DUMMY-003', '202612', 20, 16], ['DUMMY-004', '202612', 16, 20]]),
    ('Set C  Destination mapping', ['PART_NO', 'DEST_CODE', 'ALLOC_BEFORE', 'ALLOC_AFTER'],
     [['DUMMY-005', '9722D10', 10, 8], ['DUMMY-005', '9655510', 0, 2], ['DUMMY-006', '9811110', 10, 0]]),
    ('Set D  Demand / ASN', ['PART_NO', 'ORDER_NO', 'DEST_CODE', 'QTY'],
     [['DUMMY-007', 'ORD-0001', '9722D10', 40]]),
]

thin = Side(style='thin')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
F_HEAD = PatternFill('solid', fgColor='D9D9D9')
F_DATA = PatternFill('solid', fgColor='F7C7AC')
F_OPS = PatternFill('solid', fgColor='C1F0C8')
F_EXEC = PatternFill('solid', fgColor='CAEDFB')
F_EX = PatternFill('solid', fgColor='FFF2CC')
CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
TOP = Alignment(vertical='top', wrap_text=True)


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


def matrix(wb, with_examples):
    ws = wb.create_sheet('Scenario Matrix')
    # fixed columns
    cols = ['No', 'Scenario', 'PIC', 'Test Data']
    c_exp = 5                                   # E,F = Expected Result / Detail
    c_dv = 7                                    # data variation start
    dv_cols = [(g, v) for g, vals in DATA_VAR for v in vals]
    c_op = c_dv + len(dv_cols)
    c_ex = c_op + len(OPS)                      # Execution Status
    c_ar = c_ex + 1                             # Actual Result, Detail
    c_rm = c_ar + 2                             # Test Date, Evidence, Remark
    last = c_rm + 2

    ws['A1'] = TITLE
    ws['A1'].font = Font(name=FONT, size=16, bold=True)
    ws['A2'] = 'Mark the variations of each scenario with "O". Fill Execution Status and Actual Result during the test.'
    ws['A2'].font = Font(name=FONT, size=10, italic=True)

    for i, t in enumerate(cols, 1):
        head(ws, f'{L(i)}3:{L(i)}5', t, F_HEAD)
    head(ws, f'{L(c_exp)}3:{L(c_exp + 1)}4', 'Expected Result', F_HEAD)
    head(ws, f'{L(c_exp)}5', 'Result', F_HEAD)
    head(ws, f'{L(c_exp + 1)}5', 'Detail Result', F_HEAD)

    head(ws, f'{L(c_dv)}3:{L(c_op - 1)}3', 'Data Variation', F_DATA)
    col = c_dv
    for g, vals in DATA_VAR:
        head(ws, f'{L(col)}4:{L(col + len(vals) - 1)}4' if len(vals) > 1 else f'{L(col)}4', g, F_DATA)
        for v in vals:
            head(ws, f'{L(col)}5', v, F_DATA, rot=90)
            col += 1
    head(ws, f'{L(c_op)}3:{L(c_ex - 1)}4', 'Operation Variation', F_OPS)
    for i, o in enumerate(OPS):
        head(ws, f'{L(c_op + i)}5', o, F_OPS, rot=90, size=9)
    head(ws, f'{L(c_ex)}3:{L(c_ex)}5', 'Execution Status', F_EXEC)
    head(ws, f'{L(c_ar)}3:{L(c_ar + 1)}4', 'Actual Result', F_EXEC)
    head(ws, f'{L(c_ar)}5', 'Result', F_EXEC)
    head(ws, f'{L(c_ar + 1)}5', 'Detail Actual Result', F_EXEC)
    for i, t in enumerate(['Test Date', 'Evidence', 'Remark / Defect No'], c_rm):
        head(ws, f'{L(i)}3:{L(i)}5', t, F_EXEC)

    widths = {1: 6, 2: 60, 3: 12, 4: 10, c_exp: 9, c_exp + 1: 50, c_ex: 12,
              c_ar: 17, c_ar + 1: 45, c_rm: 12, c_rm + 1: 22, c_rm + 2: 24}
    for i in range(1, last + 1):
        ws.column_dimensions[L(i)].width = widths.get(i, 3.6)
    ws.row_dimensions[4].height = 42
    ws.row_dimensions[5].height = 190

    first = 6
    rows = EXAMPLES if with_examples else []
    end = first + max(len(rows), BLANK_ROWS) - 1
    dv_index = {v: c_dv + i for i, (_, v) in enumerate(dv_cols)}
    op_index = {o.split()[0]: c_op + i for i, o in enumerate(OPS)}
    for r in range(first, end + 1):
        ws.cell(r, 1, f'=IF(B{r}="","",ROW()-{first - 1})')
        for c in range(1, last + 1):
            cell = ws.cell(r, c)
            cell.border, cell.font = BOX, Font(name=FONT, size=10)
            cell.alignment = TOP if c in (2, c_exp + 1, c_ar + 1, c_rm + 2) else CENTER
        ws.cell(r, c_ex, 'Not Yet' if r - first < len(rows) else None)
        ws.row_dimensions[r].height = 30
    for k, (sc, pic, ds, res, det, dvs, ops) in enumerate(rows):
        r = first + k
        ws.cell(r, 2, sc); ws.cell(r, 3, pic or None); ws.cell(r, 4, ds)
        ws.cell(r, c_exp, res); ws.cell(r, c_exp + 1, det)
        for v in dvs:
            ws.cell(r, dv_index[v], 'O')
        for o in ops:
            ws.cell(r, op_index[o], 'O')

    # coverage row: how many scenarios touch each variation
    cov = end + 1
    ws.cell(cov, 2, 'Coverage (number of scenarios per variation)').font = Font(name=FONT, size=10, bold=True)
    for c in range(c_dv, c_ex):
        cell = ws.cell(cov, c, f'=COUNTIF({L(c)}{first}:{L(c)}{end},"O")')
        cell.font, cell.alignment, cell.border = Font(name=FONT, size=10, bold=True), CENTER, BOX
    ws.conditional_formatting.add(f'{L(c_dv)}{cov}:{L(c_ex - 1)}{cov}',
                                  CellIsRule(operator='equal', formula=['0'], fill=PatternFill('solid', fgColor='FFC7CE')))

    # summary at the top right
    ex, ar = L(c_ex), L(c_ar)
    summ = [('Total', f'=COUNTA(B{first}:B{end})'),
            ('Done', f'=COUNTIF({ex}{first}:{ex}{end},"Done")'),
            ('Match', f'=COUNTIF({ar}{first}:{ar}{end},"Match expectation")'),
            ('Not match', f'=COUNTIF({ar}{first}:{ar}{end},"Not match")')]
    for i, (k, f) in enumerate(summ):
        r = 1 + (i % 2)
        lc = c_ar if i < 2 else c_rm
        ws.cell(r, lc, k).font = Font(name=FONT, size=10, bold=True)
        ws.cell(r, lc).alignment = Alignment(horizontal='right')
        v = ws.cell(r, lc + 1, f)
        v.font, v.alignment = Font(name=FONT, size=10, bold=True), Alignment(horizontal='left')

    # validations
    def dv(formula, rng):
        d = DataValidation(type='list', formula1=formula, allow_blank=True)
        ws.add_data_validation(d)
        d.add(rng)
    dv('"O"', f'{L(c_dv)}{first}:{L(c_ex - 1)}{end}')
    dv('"' + ','.join(RESULT) + '"', f'{L(c_exp)}{first}:{L(c_exp)}{end}')
    dv('"' + ','.join(EXEC_STATUS) + '"', f'{ex}{first}:{ex}{end}')
    dv('"' + ','.join(ACTUAL) + '"', f'{ar}{first}:{ar}{end}')
    dv('=Lists!$A$2:$A$20', f'D{first}:D{end}')

    rng = f'A{first}:{L(last)}{end}'
    ws.conditional_formatting.add(f'{ar}{first}:{ar}{end}',
                                  CellIsRule(operator='equal', formula=['"Not match"'], fill=PatternFill('solid', fgColor='FFC7CE')))
    ws.conditional_formatting.add(f'{ar}{first}:{ar}{end}',
                                  CellIsRule(operator='equal', formula=['"Match expectation"'], fill=PatternFill('solid', fgColor='C6EFCE')))
    ws.conditional_formatting.add(f'{L(c_exp)}{first}:{L(c_exp)}{end}',
                                  CellIsRule(operator='equal', formula=['"NG"'], font=Font(color='C00000', bold=True)))
    ws.conditional_formatting.add(f'{L(c_dv)}{first}:{L(c_ex - 1)}{end}',
                                  CellIsRule(operator='equal', formula=['"O"'], fill=PatternFill('solid', fgColor='FCE4D6')))
    ws.freeze_panes = f'{L(c_exp)}{first}'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = '3:5'
    ws.sheet_view.zoomScale = 90
    return ws


def data_test(wb, with_examples):
    ws = wb.create_sheet('Data Test')
    ws['A1'] = 'Test data per set. Refer to the set name in column Test Data of the Scenario Matrix.'
    ws['A1'].font = Font(name=FONT, size=10, italic=True)
    col = 1
    for name, heads, rows in DATA_SETS:
        n = len(heads)
        head(ws, f'{L(col)}3:{L(col + n - 1)}3', name, F_DATA)
        for i, h in enumerate(heads):
            head(ws, f'{L(col + i)}4', h, F_HEAD)
            ws.column_dimensions[L(col + i)].width = 14
        for r in range(5, 5 + 20):
            for i in range(n):
                c = ws.cell(r, col + i)
                c.border, c.font = BOX, Font(name=FONT, size=10)
        if with_examples:
            for k, row in enumerate(rows):
                for i, v in enumerate(row):
                    ws.cell(5 + k, col + i, v)
        ws.column_dimensions[L(col + n)].width = 3
        col += n + 1
    ws.freeze_panes = 'A5'


def lists(wb):
    ws = wb.create_sheet('Lists')
    ws['A1'] = 'Test Data set'
    for i, (name, _, _) in enumerate(DATA_SETS, 2):
        ws.cell(i, 1, name.split('  ')[0])
    for c, (t, vals) in enumerate([('Result', RESULT), ('Execution Status', EXEC_STATUS), ('Actual Result', ACTUAL)], 2):
        ws.cell(1, c, t)
        for i, v in enumerate(vals, 2):
            ws.cell(i, c, v)
    ws.sheet_state = 'hidden'


def guide(wb):
    ws = wb.active
    ws.title = 'Guide'
    lines = [
        (TITLE, 16, True),
        ('BCT (Business Continuity Test) checks complete business flows end to end, across screens, batches and interfaces.', 11, False),
        ('', 11, False),
        ('How to fill the Scenario Matrix', 12, True),
        ('1. One row is one end-to-end scenario. Write it as a business action, not as a screen step.', 11, False),
        ('2. PIC: the person who runs the test. Test Data: the set in sheet Data Test.', 11, False),
        ('3. Expected Result: OK when the flow should succeed, NG when the system should stop it (error or validation).', 11, False),
        ('4. Data Variation: mark with "O" each data condition the scenario uses.', 11, False),
        ('5. Operation Variation: mark with "O" each function (screen, batch, interface) the scenario passes through.', 11, False),
        ('6. During the test: set Execution Status, Actual Result (Match expectation / Not match), Detail, Test Date and Evidence.', 11, False),
        ('7. The Coverage row counts scenarios per variation. A red 0 means that variation is not tested yet.', 11, False),
        ('', 11, False),
        ('Colours', 12, True),
        ('Orange header: Data Variation. Green header: Operation Variation. Blue header: filled during execution.', 11, False),
        ('', 11, False),
        ('Change the columns', 12, True),
        ('Data Variation groups, functions and example rows are set in deliverables/bct/build_bct_template.py (DATA_VAR, OPS, EXAMPLES, DATA_SETS).', 11, False),
        ('Run: python3 deliverables/bct/build_bct_template.py', 11, False),
    ]
    for i, (t, sz, b) in enumerate(lines, 1):
        c = ws.cell(i, 1, t)
        c.font = Font(name=FONT, size=sz, bold=b)
    ws.column_dimensions['A'].width = 120


def build(path, with_examples):
    wb = Workbook()
    guide(wb)
    matrix(wb, with_examples)
    data_test(wb, with_examples)
    lists(wb)
    wb.active = 1
    wb.save(path)
    print('written', path)


if __name__ == '__main__':
    build(HERE / 'BCT_Scenario_Template.xlsx', True)
    build(HERE / 'BCT_Scenario_Template_Blank.xlsx', False)
