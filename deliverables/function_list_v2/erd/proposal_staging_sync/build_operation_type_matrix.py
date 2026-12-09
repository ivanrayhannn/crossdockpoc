"""Matrix of the Kanban OPERATION_TYPE: change in NSP (rows) x OPERATION_TYPE (columns), one type per change.

Rule source: SP_STG_WRITE (prepare_code/sql/crossdock_staging_sync.sql) and UISS XD01 5.10.
Output: Operation_Type_Matrix.xlsx (same folder).
Run: python3 deliverables/function_list_v2/erd/proposal_staging_sync/build_operation_type_matrix.py
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

OUT = Path(__file__).resolve().parent / 'Operation_Type_Matrix.xlsx'

COLS = ['1\nMax down', '2\nMax up', '3\nMax same', '4\nNever sent', '5\nDestinations only', 'No row']
FILES = ['1 EXPORT_PRE, then 2 KANBAN', '2 KANBAN, then 3 EXPORT_POST', '2 KANBAN, then 3 EXPORT_POST',
         '2 KANBAN, then 3 EXPORT_POST', '3 EXPORT_POST only (header not uploaded)', 'Nothing']
# (group, change in NSP, column index 0..5)
ROWS = [
    ('Candidate', 'Add part / Edit while Candidate', 5),
    ('Candidate -> Active', 'Candidate -> Active, part never sent to AP POLE', 3),
    ('Candidate -> Active', 'Candidate -> Active, sent in an earlier period, Max lower than the last Max sent', 0),
    ('Candidate -> Active', 'Candidate -> Active, sent in an earlier period, Max higher than the last Max sent', 1),
    ('Candidate -> Active', 'Candidate -> Active, sent in an earlier period, Max same as the last Max sent', 2),
    ('Active part', 'Max Case/Day down (destinations down / removed with it)', 0),
    ('Active part', 'Max Case/Day up (destinations up / added with it)', 1),
    ('Active part', 'Pcs/Case changed, Max same', 2),
    ('Destinations', 'Destination added, Max same', 4),
    ('Destinations', 'Destination removed, Max same', 4),
    ('Destinations', 'Case/Day moved between destinations, Max same', 4),
    ('Status', 'Active -> Inactive', 4),
    ('Status', 'Inactive -> Active, Pcs/Case and Max same', 4),
    ('Status', 'Inactive -> Active, Max down', 0),
    ('Status', 'Inactive -> Active, Max up', 1),
    ('Status', 'Inactive -> Active, Pcs/Case changed, Max same', 2),
    ('No change', 'Min MAD changed / Save without change', 5),
]
ORDER = [
    ('1', 'Part is Candidate, or only Min MAD changed, or nothing changed', 'No row'),
    ('2', 'Pcs/Case and Max same as before; only the destinations or the status changed', '5'),
    ('3', 'No Max was ever sent for the part', '4'),
    ('4', 'New Max lower than the Max before the save', '1'),
    ('5', 'New Max higher than the Max before the save', '2'),
    ('6', 'Max same, Pcs/Case changed', '3'),
]
NOTES = [
    'One change gives one OPERATION_TYPE. It is set by SP_STG_WRITE at the save, on the Kanban row of the part + period.',
    'Max before the save = the sent row of the PK, else the unsent row of the key, else the last row sent for the part.',
    'Max and destinations changed together: the type follows the Max (1 or 2); the Export rows of the part go to the file of that type.',
    'Type 5 does not replace a pending type 1-4: when the part already has an unsent Kanban row, a later destination change keeps that type.',
    'Type 5 is a header (ACTION KEEP), never uploaded; it is deleted when no Export row of the part waits.',
    'Inside an Export file, per part: DELETE, EDIT, ADD, then DEST_CODE. Two EDIT rows of one part (one down, one up) can be rejected by AP POLE.',
    'GTOPAS has no OPERATION_TYPE: ADD / DELETE only when a destination appears or disappears (XD06 runs before XD07).',
    'A file without rows is not made.',
]

thin = Side(style='thin', color='808080')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
HEAD = PatternFill('solid', fgColor='B4C6E7')
GROUP = PatternFill('solid', fgColor='EDEDED')
HIT = PatternFill('solid', fgColor='C6E0B4')
FILEF = PatternFill('solid', fgColor='FFF2CC')
F = lambda **k: Font(**{'name': 'Arial', 'size': 10, **k})
WRAP = Alignment(wrap_text=True, vertical='center')
CTR = Alignment(horizontal='center', vertical='center', wrap_text=True)

wb = Workbook()
ws = wb.active
ws.title = 'Matrix'
ws.sheet_view.showGridLines = False
ws['B1'] = 'Kanban OPERATION_TYPE matrix: change in NSP x OPERATION_TYPE'
ws['B1'].font = F(bold=True, size=13)
ws['B2'] = 'One change = one OPERATION_TYPE (SP_STG_WRITE). Columns = OPERATION_TYPE of TB_H_STG_APPOLE_KANBAN.'
ws['B2'].font = F(italic=True, color='595959')
r0 = 4
for c, t in enumerate(['No', 'Group', 'Change in NSP'] + COLS, start=1):
    cell = ws.cell(r0, c + 1, t)
    cell.font, cell.fill, cell.alignment, cell.border = F(bold=True), HEAD, CTR, BOX
ws.row_dimensions[r0].height = 32
for i, (g, ch, k) in enumerate(ROWS, start=1):
    r = r0 + i
    for c, v in enumerate([i, g, ch], start=2):
        cell = ws.cell(r, c, v)
        cell.font, cell.border = F(), BOX
        cell.alignment = CTR if c == 2 else WRAP
        if c == 3:
            cell.fill = GROUP
    for j in range(len(COLS)):
        cell = ws.cell(r, 5 + j, '✓' if j == k else '')
        cell.font, cell.alignment, cell.border = F(bold=True, color='375623'), CTR, BOX
        if j == k:
            cell.fill = HIT
    ws.row_dimensions[r].height = 28
rf = r0 + len(ROWS) + 1
ws.cell(rf, 2, '').border = BOX
c = ws.cell(rf, 3, 'File uploaded by XD07')
ws.merge_cells(start_row=rf, start_column=3, end_row=rf, end_column=4)
c.font, c.fill, c.alignment = F(bold=True), FILEF, WRAP
for cc in range(2, 5):
    ws.cell(rf, cc).border = BOX
for j, t in enumerate(FILES):
    cell = ws.cell(rf, 5 + j, t)
    cell.font, cell.fill, cell.alignment, cell.border = F(size=9), FILEF, CTR, BOX
ws.row_dimensions[rf].height = 44
for col, w in zip('ABCDEFGHIJK', [2, 5, 20, 62, 14, 14, 14, 14, 18, 12]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = 'E5'

r = rf + 2
ws.cell(r, 2, 'Decision order (checked from the top)').font = F(bold=True, size=11)
r += 1
for c, t in enumerate(['Step', 'Condition', '', 'OPERATION_TYPE'], start=2):
    cell = ws.cell(r, c, t)
    cell.font, cell.fill, cell.alignment, cell.border = F(bold=True), HEAD, CTR, BOX
ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
for s, cond, op in ORDER:
    r += 1
    ws.cell(r, 2, s).alignment = CTR
    ws.cell(r, 3, cond).alignment = WRAP
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
    ws.cell(r, 5, op).alignment = CTR
    for cc in range(2, 6):
        ws.cell(r, cc).border, ws.cell(r, cc).font = BOX, F()
    ws.row_dimensions[r].height = 20

r += 2
ws.cell(r, 2, 'Notes').font = F(bold=True, size=11)
for n in NOTES:
    r += 1
    ws.cell(r, 2, '-').alignment = CTR
    c = ws.cell(r, 3, n)
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=10)
    c.font, c.alignment = F(), WRAP
    ws.row_dimensions[r].height = 28

ws.page_setup.orientation = 'landscape'
ws.page_setup.paperSize = 9
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(OUT)
print('written', OUT)
