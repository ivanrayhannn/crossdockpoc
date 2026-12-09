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
# (group, change in NSP, example data, column index 0..5). Example parts and destinations are dummy data.
ROWS = [
    ('Candidate', 'Part added or edited while Candidate',
     'DUMMY-007 added for 202612: Pcs/Case 6, Max 20, status Candidate', 5),
    ('Candidate to Active', 'Part becomes Active, never sent to AP POLE',
     'DUMMY-007: Candidate to Active, Max 20', 3),
    ('Candidate to Active', 'Part becomes Active, Max lower than the last Max sent',
     'DUMMY-003: Max 20 sent in 202610. Active in 202612 with Max 15', 0),
    ('Candidate to Active', 'Part becomes Active, Max higher than the last Max sent',
     'DUMMY-003: Max 20 sent in 202610. Active in 202612 with Max 25', 1),
    ('Candidate to Active', 'Part becomes Active, Max same as the last Max sent',
     'DUMMY-003: Max 20 sent in 202610. Active in 202612 with Max 20', 2),
    ('Active part', 'Max Case/Day lowered',
     'DUMMY-002: Max 20 to 15. 9811110: 12 to 9. 9655510: 8 to 6', 0),
    ('Active part', 'Max Case/Day raised',
     'DUMMY-002: Max 20 to 24. 9715310 added with Case/Day 4', 1),
    ('Active part', 'Pcs/Case changed, Max unchanged',
     'DUMMY-002: Pcs/Case 12 to 10. Max stays 20', 2),
    ('Destinations', 'Destination added, Max unchanged',
     'DUMMY-004: 9715310: 12 to 9. 9811110 added with Case/Day 3. Max stays 20', 4),
    ('Destinations', 'Destination removed, Max unchanged',
     'DUMMY-004: 9600110 removed (sent as 0). Max stays 20', 4),
    ('Destinations', 'Case/Day moved between destinations, Max unchanged',
     'DUMMY-002: 9811110: 12 to 10. 9655510: 8 to 10. Max stays 20', 4),
    ('Status', 'Active to Inactive',
     'DUMMY-004: Active to Inactive. 9715310 and 9600110 sent as 0', 4),
    ('Status', 'Inactive to Active, Pcs/Case and Max unchanged',
     'DUMMY-004: Inactive to Active. Pcs/Case 6, Max 20 as before. 9715310 mapped again', 4),
    ('Status', 'Inactive to Active, Max lowered',
     'DUMMY-004: Inactive to Active. Max 20 to 16', 0),
    ('Status', 'Inactive to Active, Max raised',
     'DUMMY-004: Inactive to Active. Max 20 to 24', 1),
    ('Status', 'Inactive to Active, Pcs/Case changed, Max unchanged',
     'DUMMY-004: Inactive to Active. Pcs/Case 6 to 8. Max stays 20', 2),
    ('No change', 'Min MAD changed, or saved with nothing changed',
     'DUMMY-002: Min MAD 100 to 120', 5),
]
ORDER = [
    ('1', 'Part is Candidate, only Min MAD changed, or nothing changed', 'No row'),
    ('2', 'Pcs/Case and Max are the same as before. Only destinations or status changed', '5'),
    ('3', 'AP POLE has never received a Max for this part', '4'),
    ('4', 'New Max is lower than the Max before the save', '1'),
    ('5', 'New Max is higher than the Max before the save', '2'),
    ('6', 'Max is the same, Pcs/Case changed', '3'),
]
NOTES = [
    'Max before the save: the Max on the sent row of the period. If there is none, the unsent row. If there is none, the last Max sent for the part.',
    'Max and destinations changed in the same save: the type follows the Max (1 or 2). The Export rows go to the file of that type.',
    'The part already has an unsent Kanban row with type 1 to 4: a later destination change keeps that type.',
    'Type 5 is a header row (ACTION KEEP). It is never uploaded. It is deleted when the part has no Export row left to send.',
    'In an Export file, the rows of one part go DELETE, EDIT, ADD, then by DEST_CODE. If one destination goes down and another goes up, both are EDIT and AP POLE can reject the file.',
    'GTOPAS has no OPERATION_TYPE. It gets ADD or DELETE only when a destination is added or removed.',
    'XD07 makes no file when it has no rows for it.',
    'Example parts and destination codes are dummy data.',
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
ws['B1'] = 'Kanban OPERATION_TYPE per change in NSP'
ws['B1'].font = F(bold=True, size=13)
ws['B2'] = 'Each change gets one OPERATION_TYPE. SP_STG_WRITE sets it on TB_H_STG_APPOLE_KANBAN when the user saves.'
ws['B2'].font = F(italic=True, color='595959')
r0 = 4
for c, t in enumerate(['No', 'Group', 'Change in NSP', 'Example'] + COLS, start=1):
    cell = ws.cell(r0, c + 1, t)
    cell.font, cell.fill, cell.alignment, cell.border = F(bold=True), HEAD, CTR, BOX
ws.row_dimensions[r0].height = 32
for i, (g, ch, ex, k) in enumerate(ROWS, start=1):
    r = r0 + i
    for c, v in enumerate([i, g, ch, ex], start=2):
        cell = ws.cell(r, c, v)
        cell.font, cell.border = F(), BOX
        cell.alignment = CTR if c == 2 else WRAP
        if c == 3:
            cell.fill = GROUP
    for j in range(len(COLS)):
        cell = ws.cell(r, 6 + j, '✓' if j == k else '')
        cell.font, cell.alignment, cell.border = F(bold=True, color='375623'), CTR, BOX
        if j == k:
            cell.fill = HIT
    ws.row_dimensions[r].height = 30
rf = r0 + len(ROWS) + 1
ws.cell(rf, 2, '').border = BOX
c = ws.cell(rf, 3, 'Files XD07 uploads')
ws.merge_cells(start_row=rf, start_column=3, end_row=rf, end_column=5)
c.font, c.fill, c.alignment = F(bold=True), FILEF, WRAP
for cc in range(2, 6):
    ws.cell(rf, cc).border = BOX
for j, t in enumerate(FILES):
    cell = ws.cell(rf, 6 + j, t)
    cell.font, cell.fill, cell.alignment, cell.border = F(size=9), FILEF, CTR, BOX
ws.row_dimensions[rf].height = 44
for col, w in zip('ABCDEFGHIJK', [2, 5, 19, 40, 60, 13, 13, 13, 13, 15, 10]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = 'F5'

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
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=11)
    c.font, c.alignment = F(), WRAP
    ws.row_dimensions[r].height = 28

ws.page_setup.orientation = 'landscape'
ws.page_setup.paperSize = 9
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(OUT)
print('written', OUT)
