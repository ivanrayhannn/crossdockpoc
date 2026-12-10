"""Kanban OPERATION_TYPE per change in NSP: rows = change with example data, columns = OPERATION_TYPE, one type per change.

Rule source: SP_STG_WRITE (prepare_code/sql/crossdock_staging_sync.sql) and UISS XD01 5.10.
Output: Operation_Type_Matrix.xlsx (same folder).
Run: python3 deliverables/function_list_v2/erd/proposal_staging_sync/build_operation_type_matrix.py
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

OUT = Path(__file__).resolve().parent / 'Operation_Type_Matrix.xlsx'

COLS = ['1\nMax lower', '2\nMax higher', '3\nMax same', '4\nFirst send', '5\nDestinations only', 'No row']
FILES = ['1 EXPORT_PRE, then 2 KANBAN', '2 KANBAN, then 3 EXPORT_POST', '2 KANBAN, then 3 EXPORT_POST',
         '2 KANBAN, then 3 EXPORT_POST', '3 EXPORT_POST only', 'No file']
# (group, change in NSP, example, ACTION of the Kanban row, ACTION of the Export rows, column index 0..5). One part number in every example; YYYYMM only when two periods are compared.
ROWS = [
    ('Candidate', 'Part added or edited while Candidate',
     'Status : Candidate\nPcs/Case : 8\nMax : 20',
     '-', '-', 5),
    ('Candidate to Active', 'Part becomes Active, never sent to AP POLE',
     'Status : Candidate -> Active\nMax : 20',
     'ADD', '-', 3),
    ('Candidate to Active', 'Part becomes Active, Max lower than the last Max sent',
     '202601\nMax : 20 (sent)\n202602\nStatus : Candidate -> Active\nMax : 15',
     'ADD', '-', 0),
    ('Candidate to Active', 'Part becomes Active, Max higher than the last Max sent',
     '202601\nMax : 20 (sent)\n202602\nStatus : Candidate -> Active\nMax : 25',
     'ADD', '-', 1),
    ('Candidate to Active', 'Part becomes Active, Max same as the last Max sent',
     '202601\nMax : 20 (sent)\n202602\nStatus : Candidate -> Active\nMax : 20',
     'ADD', '-', 2),
    ('Active part', 'Max lowered',
     'Max : 20 -> 15\n9722D10 : 10 -> 8\n9811110 : 10 -> 7',
     'EDIT', '9722D10 : EDIT\n9811110 : EDIT', 0),
    ('Active part', 'Max raised',
     'Max : 20 -> 24\n9722D10 : 10 -> 12\n9811110 : 10 -> 12',
     'EDIT', '9722D10 : EDIT\n9811110 : EDIT', 1),
    ('Active part', 'Pcs/Case changed, Max unchanged',
     '202601\nPcs/Case : 8\n202602\nPcs/Case : 4\nMax : 20 in both periods',
     'ADD', '-', 2),
    ('Destinations', 'Destination added, Max unchanged',
     'Max : 20\n9722D10 : 10 -> 8\n9655510 : new, 2',
     'EDIT', '9722D10 : EDIT\n9655510 : ADD', 4),
    ('Destinations', 'Destination removed, Max unchanged',
     'Max : 20\n9811110 : 10 -> 0 (removed)',
     'EDIT', '9811110 : DELETE', 4),
    ('Destinations', 'Allocation for Destination moved, Max unchanged',
     'Max : 20\n9722D10 : 8 -> 10\n9811110 : 10 -> 8',
     'EDIT', '9722D10 : EDIT\n9811110 : EDIT', 4),
    ('Status', 'Active to Inactive',
     'Status : Active -> Inactive\n9722D10 : 10 -> 0\n9811110 : 10 -> 0',
     'EDIT', '9722D10 : DELETE\n9811110 : DELETE', 4),
    ('Status', 'Inactive to Active, Pcs/Case and Max unchanged',
     'Status : Inactive -> Active\nPcs/Case : 8, Max : 20 (no change)\n9722D10 : 0 -> 10',
     'EDIT', '9722D10 : ADD', 4),
    ('Status', 'Inactive to Active, Max lowered',
     'Status : Inactive -> Active\nMax : 20 -> 16',
     'EDIT', '-', 0),
    ('Status', 'Inactive to Active, Max raised',
     'Status : Inactive -> Active\nMax : 20 -> 24',
     'EDIT', '-', 1),
    ('Status', 'Inactive to Active, Pcs/Case changed, Max unchanged',
     'Status : Inactive -> Active\nPcs/Case : 8 -> 4\nMax : 20',
     'EDIT', '-', 2),
    ('No change', 'Min MAD changed, or saved with nothing changed',
     'Min MAD : 100 -> 120',
     '-', '-', 5),
]
ORDER = [
    ('1', 'Part is Candidate, only Min MAD changed, or nothing changed', 'No row'),
    ('2', 'Pcs/Case and Max are the same as before. Only Allocation for Destination or status changed', '5'),
    ('3', 'AP POLE has never received a Max for this part', '4'),
    ('4', 'New Max is lower than the Max before the save', '1'),
    ('5', 'New Max is higher than the Max before the save', '2'),
    ('6', 'Max is the same, Pcs/Case changed', '3'),
]
NOTES = [
    'ACTION of the Kanban row: ADD when AP POLE has no Kanban row of this period yet (first send, or a new period), EDIT when the period was sent before. The header of type 5 follows the same rule (EDIT when the period was sent, else ADD) and is not uploaded. ACTION is only ADD, EDIT or DELETE.',
    'ACTION of an Export row: DELETE when the Allocation for Destination goes to 0, EDIT when the destination was sent for this period with a value above 0, else ADD.',
    'Examples in one period (no YYYYMM) assume the period was already sent to AP POLE.',
    'Max before the save: the Max on the sent row of the period. If there is none, the unsent row. If there is none, the last Max sent for the part.',
    'Max and Allocation for Destination changed in the same save: the type follows the Max (1 or 2). The Export rows go to the file of that type.',
    'The part already has an unsent Kanban row with type 1 to 4: a later Allocation for Destination change keeps that type.',
    'Type 5 is a header row with ACTION EDIT (or ADD when the period was never sent). It holds the Kanban values AP POLE already has and is never uploaded. When the part has no Export row left to send, an ADD header is deleted; an EDIT header stays and the next [Sync] takes it without upload.',
    'In an Export file, the rows of one part go DELETE, EDIT, ADD, then by DEST_CODE. If one Allocation for Destination goes down and another goes up, both are EDIT and AP POLE can reject the file.',
    'GTOPAS has no OPERATION_TYPE. It gets ADD or DELETE only when a destination is added or removed.',
    'XD07 makes no file when it has no rows for it.',
    'Every example is one part number. YYYYMM is written only when two periods are compared. Destination codes are examples.',
    'Terms: Max = Max Case/Day, Allocation for Destination = Case/Day of a destination, Pcs/Case as on XD01.',
]

thin = Side(style='thin', color='808080')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
HEAD = PatternFill('solid', fgColor='B4C6E7')
GROUP = PatternFill('solid', fgColor='EDEDED')
HIT = PatternFill('solid', fgColor='C6E0B4')
FILEF = PatternFill('solid', fgColor='FFF2CC')
ACTF = PatternFill('solid', fgColor='F2F2F2')
F = lambda **k: Font(**{'name': 'Arial', 'size': 10, **k})
WRAP = Alignment(wrap_text=True, vertical='center')
CTR = Alignment(horizontal='center', vertical='center', wrap_text=True)

wb = Workbook()
ws = wb.active
ws.title = 'Matrix'
ws.sheet_view.showGridLines = False
ws['B1'] = 'Kanban OPERATION_TYPE per change in NSP'
ws['B1'].font = F(bold=True, size=13)
r0 = 4
for c, t in enumerate(['No', 'Group', 'Change in NSP', 'Example', 'ACTION\nKANBAN', 'ACTION\nEXPORT'] + COLS, start=1):
    cell = ws.cell(r0, c + 1, t)
    cell.font, cell.fill, cell.alignment, cell.border = F(bold=True), HEAD, CTR, BOX
ws.row_dimensions[r0].height = 32
for i, (g, ch, ex, ka, ea, k) in enumerate(ROWS, start=1):
    r = r0 + i
    for c, v in enumerate([i, g, ch, ex], start=2):
        cell = ws.cell(r, c, v)
        cell.font, cell.border = F(), BOX
        cell.alignment = CTR if c == 2 else WRAP
        if c == 3:
            cell.fill = GROUP
    for c, v in ((6, ka), (7, ea)):
        cell = ws.cell(r, c, v)
        cell.font, cell.border, cell.fill = F(bold=v != '-'), BOX, ACTF
        cell.alignment = CTR if c == 6 or v == '-' else WRAP
    for j in range(len(COLS)):
        cell = ws.cell(r, 8 + j, '✓' if j == k else '')
        cell.font, cell.alignment, cell.border = F(bold=True, color='375623'), CTR, BOX
        if j == k:
            cell.fill = HIT
    ws.row_dimensions[r].height = max(30, 14 * (ex.count('\n') + 1) + 4)
rf = r0 + len(ROWS) + 1
ws.cell(rf, 2, '').border = BOX
c = ws.cell(rf, 3, 'Files XD07 uploads')
ws.merge_cells(start_row=rf, start_column=3, end_row=rf, end_column=7)
c.font, c.fill, c.alignment = F(bold=True), FILEF, WRAP
for cc in range(2, 8):
    ws.cell(rf, cc).border = BOX
for j, t in enumerate(FILES):
    cell = ws.cell(rf, 8 + j, t)
    cell.font, cell.fill, cell.alignment, cell.border = F(size=9), FILEF, CTR, BOX
ws.row_dimensions[rf].height = 44
for col, w in zip('ABCDEFGHIJKLM', [2, 5, 19, 44, 34, 10, 20, 13, 13, 13, 13, 15, 10]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = 'H5'

r = rf + 2
ws.cell(r, 2, 'How the type is chosen (check from the top, the first match wins)').font = F(bold=True, size=11)
r += 1
for c, t in enumerate(['Step', 'Condition', '', '', 'OPERATION_TYPE'], start=2):
    cell = ws.cell(r, c, t)
    cell.font, cell.fill, cell.alignment, cell.border = F(bold=True), HEAD, CTR, BOX
ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)
for s, cond, op in ORDER:
    r += 1
    ws.cell(r, 2, s).alignment = CTR
    ws.cell(r, 3, cond).alignment = WRAP
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)
    ws.cell(r, 6, op).alignment = CTR
    for cc in range(2, 7):
        ws.cell(r, cc).border, ws.cell(r, cc).font = BOX, F()
    ws.row_dimensions[r].height = 20

r += 2
ws.cell(r, 2, 'Notes').font = F(bold=True, size=11)
for n in NOTES:
    r += 1
    ws.cell(r, 2, '-').alignment = CTR
    c = ws.cell(r, 3, n)
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=13)
    c.font, c.alignment = F(), WRAP
    ws.row_dimensions[r].height = 28

ws.page_setup.orientation = 'landscape'
ws.page_setup.paperSize = 9
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(OUT)
print('written', OUT)
