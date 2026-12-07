"""Proposal 23-Nov, columns of the final ERD since 7-Dec (erd/final/erd_tables.py) (staging per target, replaces TB_H_PART_CANDIDATE_STG_SYNC of 22-Nov; discussion, not yet in the UISS / DB Structure).
Tables: TB_M_PART_CANDIDATE, TB_M_PART_CANDIDATE_DEST, TB_H_STG_APPOLE_KANBAN, TB_H_STG_APPOLE_EXPORT, TB_H_STG_GTOPAS.
Existing columns are read from the specs (erd/build_erd.load_tables). Rules: simulation/Staging_Header_Order.html.
Run: python3 build_table_proposal_v2.py"""
import os
import sys
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from build_erd import load_tables  # noqa: E402

OUT = os.path.join(HERE, 'Proposal_Tables_Staging_Per_Target.xlsx')
T = load_tables()[0]
HDR = PatternFill('solid', fgColor='DCEBFA')
HELP = PatternFill('solid', fgColor='FFF1C2')
FILL = {'New': PatternFill('solid', fgColor='E2EFDA'), 'Changed': PatternFill('solid', fgColor='FFF2CC'),
        'Removed': PatternFill('solid', fgColor='FCE4D6'), 'Existing': None}
thin = Side(style='thin', color='B7C9DB')
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
F, FB = Font(name='Arial', size=9), Font(name='Arial', size=9, bold=True)
COLS = ['No', 'Column', 'Type', 'PK', 'Null', 'Default', 'In upload file / screen', 'Description', 'Status']
WID = [5, 26, 14, 5, 6, 10, 22, 90, 10]


sys.path.insert(0, os.path.join(HERE, '..', 'final'))
import erd_tables  # noqa: E402

# columns written to the upload file / GTOPAS screen (the other columns are helpers)
FILE_COL = {'OPERATOR_ID': 'Operator ID', 'PART_NAME': 'Part Name', 'SHIPPING_BOX_QTY': 'Shipping Box Qty', 'MAX_SHIPPING_BOX_QTY': 'Max Shipping Box Qty',
            'MAX_ALLOWANCE_QTY': 'Max Allowance Qty (left empty)', 'NSP_PART_NO': 'Part No.', 'BUYER_PD': 'Buyer-PD', 'ORDER_TYPE': 'Order Type',
            'TRANSPORT_CODE': 'Transport Code', 'MAX_SHIPPING_BOX_PCS': 'Max Shipping Box (RCS)', 'DEPOT_CODE': 'Depot Code', 'P_NO': 'P/No.',
            'DESTINATION_CODE': 'Destination Code', 'MAKER_CODE': 'Maker Code', 'DOMESTIC_OVERSEAS': 'Domestic/Overseas',
            'TOPAS_ORDER_TYPE': 'TOPAS Order Type', 'ORDER_TRANSPORTATION_CODE': 'Order Transportation Code'}
DEFAULT = {'SYNC_STATUS': "'0'", 'OPERATOR_ID': "'P6'", 'TRANSPORT_CODE': "'2'", 'DEPOT_CODE': "'01'", 'MAKER_CODE': "'A'",
           'DOMESTIC_OVERSEAS': "'2'", 'TOPAS_ORDER_TYPE': "'3'", 'ORDER_TRANSPORTATION_CODE': '2'}


def erd_rows(name, file_cols=True):
    """Columns of the final ERD as rows of the sheet: [column, type, PK, null, default, file / screen column, description, status]."""
    old = {c[0] for c in T.get(name, ('', []))[1]}
    rows = []
    for c, typ, pk, null, d in erd_tables.table(name)['columns']:
        fc = FILE_COL.get(c, '') if file_cols else ''
        if name == 'TB_H_STG_APPOLE_KANBAN' and c == 'PART_NO':
            fc = 'Part No.'
        if name == 'TB_H_STG_APPOLE_EXPORT' and c == 'ORDER_TYPE':
            fc = 'Order Type'
        st = 'New' if name.startswith('TB_H_STG') else ('Existing' if c in old else 'New')
        rows.append([c, typ, pk, null, '' if "Default '" in d else DEFAULT.get(c, ''), fc, d, st])
    if not name.startswith('TB_H_STG'):
        rows += [[c[0], c[1], 'Y' if c[2] == 'Y' else '', c[3], '', '', 'Not in the final ERD: removed', 'Removed']
                 for c in T.get(name, ('', []))[1] if c[0] not in {r[0] for r in rows}]
    return rows


def kanban():
    return erd_rows('TB_M_PART_CANDIDATE', False)


def dest():
    return erd_rows('TB_M_PART_CANDIDATE_DEST', False)


KAN = erd_rows('TB_H_STG_APPOLE_KANBAN')
EXP = erd_rows('TB_H_STG_APPOLE_EXPORT')
GTO = erd_rows('TB_H_STG_GTOPAS')


# ---------- views read by the robots (read-only DB user): one row per row of a file / of the GTOPAS screen ----------
def _t(rows, name):
    return next(r[1] for r in rows if r[0] == name)


MMYYYY = "SUBSTRING(PERIOD, 5, 2) + '/' + LEFT(PERIOD, 4)"
VIEW_COLS = ['No', 'Column', 'Type', 'Source (table column or expression)', 'In upload file / screen', 'Description']
VIEW_WID = [5, 26, 14, 46, 26, 80]
VIEWS = [
    ('V_APPOLE_UPLOAD_KANBAN', 'File 2 KANBAN (LLM9Q910) of XD07',
     "Kanban rows of a run with OPERATION_TYPE 1 to 4. FROM TB_H_STG_APPOLE_KANBAN k WHERE k.SYNC_STATUS = '1' AND k.OPERATION_TYPE <> '5' "
     "(5 = header, not uploaded). The robot filters WHERE SYNC_DT = :sync_dt ORDER BY PERIOD, PART_NO.", [
        ['SYNC_DT', _t(KAN, 'SYNC_DT'), 'k.SYNC_DT', '', 'Run filter (time of the [Sync] click)'],
        ['FILE_NO', 'integer', '2 (constant)', '', 'Upload order of the file: 2 = KANBAN'],
        ['PERIOD', _t(KAN, 'PERIOD'), 'k.PERIOD', '', 'Calculation period YYYYMM; sort key'],
        ['PART_NO', _t(KAN, 'PART_NO'), 'k.PART_NO', 'Part No.', 'With "-" (kept for now, 26-Nov)'],
        ['ACTION', _t(KAN, 'ACTION'), 'k.ACTION', '', 'ADD / EDIT (part of the PK)'],
        ['OPERATION_TYPE', _t(KAN, 'OPERATION_TYPE'), 'k.OPERATION_TYPE', '', '1 Max down, 2 Max up, 3 Max same, 4 never sent (5 is left out)'],
        ['EFFECTIVE_MONTH_YEAR', 'varchar(7)', MMYYYY, 'Effective Month, Effective Year', 'MM/YYYY of PERIOD, not stored; the robot splits it into the two template columns'],
        ['OPERATOR_ID', _t(KAN, 'OPERATOR_ID'), 'k.OPERATOR_ID', 'Operator ID', "'P6'"],
        ['PART_NAME', _t(KAN, 'PART_NAME'), 'k.PART_NAME', 'Part Name', ''],
        ['SHIPPING_BOX_QTY', _t(KAN, 'SHIPPING_BOX_QTY'), 'k.SHIPPING_BOX_QTY', 'Shipping Box Qty', 'Pcs/Case'],
        ['MAX_SHIPPING_BOX_QTY', _t(KAN, 'MAX_SHIPPING_BOX_QTY'), 'k.MAX_SHIPPING_BOX_QTY', 'Max Shipping Box Qty', 'Max Case/Day'],
        ['MAX_ALLOWANCE_QTY', _t(KAN, 'MAX_ALLOWANCE_QTY'), 'k.MAX_ALLOWANCE_QTY', '(not written)', 'Max Allowance Qty of the file is left empty (26-Nov)'],
    ]),
    ('V_APPOLE_UPLOAD_EXPORT', 'Files 1 EXPORT_PRE and 3 EXPORT_POST (LLM9Q880) of XD07',
     "Export rows of a run. FROM TB_H_STG_APPOLE_EXPORT e (SYNC_STATUS '1') JOIN the Kanban row of the part (same SYNC_DT, PERIOD, PART_NO). "
     "The robot filters WHERE SYNC_DT = :sync_dt AND FILE_NO = 1 or 3 ORDER BY PERIOD, PART_NO, ROW_ORDER, DEST_CODE.", [
        ['SYNC_DT', _t(EXP, 'SYNC_DT'), 'e.SYNC_DT', '', 'Run filter'],
        ['FILE_NO', 'integer', "CASE WHEN k.OPERATION_TYPE = '1' THEN 1 ELSE 3 END", '', '1 = EXPORT_PRE (before KANBAN), 3 = EXPORT_POST (after KANBAN)'],
        ['FILE_NAME', 'varchar(11)', "CASE WHEN k.OPERATION_TYPE = '1' THEN 'EXPORT_PRE' ELSE 'EXPORT_POST' END", '', 'Name part of the file'],
        ['ROW_ORDER', 'integer', "CASE e.ACTION WHEN 'DELETE' THEN 1 WHEN 'EDIT' THEN 2 ELSE 3 END",
         '', 'DELETE first, then EDIT, then ADD; inside an ACTION by DEST_CODE. The value sent before is not kept (final ERD), so a destination going '
             'down and another going up (both EDIT) follow DEST_CODE: AP POLE can reject the file'],
        ['PERIOD', _t(EXP, 'PERIOD'), 'e.PERIOD', '', 'Sort key'],
        ['PART_NO', _t(EXP, 'PART_NO'), 'e.PART_NO', '', 'Part with "-"; sort key'],
        ['DEST_CODE', _t(EXP, 'DEST_CODE'), 'e.DEST_CODE', '', 'Last sort key'],
        ['ACTION', _t(EXP, 'ACTION'), 'e.ACTION', '', 'ADD / EDIT / DELETE'],
        ['EFFECTIVE_MONTH_YEAR', 'varchar(7)', MMYYYY, 'Effective Month, Effective Year', 'MM/YYYY of PERIOD, not stored; the robot splits it'],
        ['NSP_PART_NO', _t(EXP, 'NSP_PART_NO'), 'e.NSP_PART_NO', 'Part No.', 'Without "-"'],
        ['BUYER_PD', _t(EXP, 'BUYER_PD'), 'e.BUYER_PD', 'Buyer-PD', 'DEST_CODE as 5-2'],
        ['ORDER_TYPE', _t(EXP, 'ORDER_TYPE'), 'e.ORDER_TYPE', 'Order Type', ''],
        ['TRANSPORT_CODE', _t(EXP, 'TRANSPORT_CODE'), 'e.TRANSPORT_CODE', 'Transport Code', "'2'"],
        ['MAX_SHIPPING_BOX_PCS', _t(EXP, 'MAX_SHIPPING_BOX_PCS'), 'e.MAX_SHIPPING_BOX_PCS', 'Max Shipping Box (RCS)', '0 = delete the destination'],
    ]),
    ('V_GTOPAS_CROSSDOCK', 'Rows of the GTOPAS screen Crossdock Master (WVJA5204) of XD06',
     "GTOPAS rows of a run. FROM TB_H_STG_GTOPAS g WHERE g.SYNC_STATUS = '1'. The robot filters WHERE SYNC_DT = :sync_dt "
     "ORDER BY P_NO, DESTINATION_CODE; the parent flow counts the same rows (scenario 1 when > 0).", [
        ['SYNC_DT', _t(GTO, 'SYNC_DT'), 'g.SYNC_DT', '', 'Run filter ([Sync] or Period Rollover)'],
        ['PERIOD', _t(GTO, 'PERIOD'), 'g.PERIOD', '', 'Period of the row (GTOPAS has no period)'],
        ['P_NO', _t(GTO, 'P_NO'), 'g.P_NO', 'P/No.', 'With "-"'],
        ['DESTINATION_CODE', _t(GTO, 'DESTINATION_CODE'), 'g.DESTINATION_CODE', 'Destination Code', '7 digits'],
        ['ACTION', _t(GTO, 'ACTION'), 'g.ACTION', 'MT (DELETE = DEL)', 'ADD = register the row, DELETE = MT DEL on the row'],
        ['DEPOT_CODE', _t(GTO, 'DEPOT_CODE'), 'g.DEPOT_CODE', 'Depot Code', "'01' (also the search condition)"],
        ['MAKER_CODE', _t(GTO, 'MAKER_CODE'), 'g.MAKER_CODE', 'Maker Code', "'A'"],
        ['DOMESTIC_OVERSEAS', _t(GTO, 'DOMESTIC_OVERSEAS'), 'g.DOMESTIC_OVERSEAS', 'Domestic/Overseas', "'2'"],
        ['TOPAS_ORDER_TYPE', _t(GTO, 'TOPAS_ORDER_TYPE'), 'g.TOPAS_ORDER_TYPE', 'TOPAS Order Type', "'3'"],
        ['ORDER_TRANSPORTATION_CODE', _t(GTO, 'ORDER_TRANSPORTATION_CODE'), 'g.ORDER_TRANSPORTATION_CODE', 'Order Transportation Code', '2'],
    ]),
]


def view_sheet(wb, title, name, purpose, desc, rows):
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws['A1'] = f'{name} (view, new: {purpose})'
    ws['A1'].font = Font(name='Arial', size=12, bold=True)
    ws['A2'] = desc
    ws['A2'].font = Font(name='Arial', size=9, italic=True)
    for c, h in enumerate(VIEW_COLS, 1):
        x = ws.cell(4, c, h)
        x.font, x.fill, x.border = FB, HDR, BOX
        x.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    for i, row in enumerate(rows, 1):
        for c, v in enumerate([i] + row, 1):
            x = ws.cell(4 + i, c, v)
            x.font, x.border = F, BOX
            x.alignment = Alignment(wrap_text=True, vertical='top')
            if c == 2 and not row[3]:
                x.fill = HELP   # helper column: not written to the file / screen
    for c, w in enumerate(VIEW_WID, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    ws.cell(6 + len(rows), 1, 'Yellow column = helper (filter, sort, file choice), not written to the file / screen. Read-only DB user of the robots: SELECT on the views only.').font = F
    ws.freeze_panes = 'C5'


def sheet(wb, title, table, desc, rows, notes):
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws['A1'] = table
    ws['A1'].font = Font(name='Arial', size=12, bold=True)
    ws['A2'] = desc
    ws['A2'].font = Font(name='Arial', size=9, italic=True)
    r0 = 4
    for c, h in enumerate(COLS, 1):
        x = ws.cell(r0, c, h)
        x.font, x.fill, x.border = FB, HDR, BOX
        x.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    new_table = all(r[7] == 'New' for r in rows)
    for i, row in enumerate(rows, 1):
        for c, v in enumerate([i] + row, 1):
            x = ws.cell(r0 + i, c, v)
            x.font, x.border = F, BOX
            x.alignment = Alignment(wrap_text=True, vertical='top')
            if new_table:
                if c == 2 and not row[5]:
                    x.fill = HELP   # helper column: not in the upload file / GTOPAS screen
            elif FILL[row[7]]:
                x.fill = FILL[row[7]]
            if row[7] == 'Removed' and c in (2, 3):
                x.font = Font(name='Arial', size=9, strike=True)
    for c, w in enumerate(WID, 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    r = r0 + len(rows) + 2
    for n in notes:
        ws.cell(r, 1, n).font = F
        r += 1
    ws.freeze_panes = 'C5'


def summary(wb):
    ws = wb.create_sheet('0. Summary', 0)
    ws.sheet_view.showGridLines = False
    ws['A1'] = 'Staging per target: tables, procedures and views (proposal 23-Nov-2026, final ERD 2-Dec-2026, rev. 7-Dec-2026)'
    ws['A1'].font = Font(name='Arial', size=12, bold=True)
    rows = [
        ['Object', 'Kind', 'Status', 'Purpose'],
        ['TB_M_PART_CANDIDATE', 'Table', 'Changed', 'Kanban Crossdock Master per part + period, columns of the final ERD (SYNC_STATUS / SYNC_DT / SYNC_MESSAGE are in the ERD, not written by the staging design: to confirm)'],
        ['TB_M_PART_CANDIDATE_DEST', 'Table', 'Changed (final ERD)', 'Export Crossdock Master per part + period + destination + order type; PCS_DAY, PERCENTAGE added'],
        ['TB_H_STG_APPOLE_KANBAN', 'Table', 'New', 'AP POLE Kanban rows in the LLM9Q910 format; header of the part (OPERATION_TYPE 1 to 5). PK PART_NO, PERIOD, ACTION'],
        ['TB_H_STG_APPOLE_EXPORT', 'Table', 'New', 'AP POLE Export rows in the LLM9Q880 format. PK PERIOD, PART_NO, DEST_CODE, BUYER_PD, ORDER_TYPE, ACTION'],
        ['TB_H_STG_GTOPAS', 'Table', 'New', 'GTOPAS WVJA5204 rows (part + destination ADD / DELETE). PK PERIOD, P_NO, DESTINATION_CODE, ACTION'],
        ['TB_H_PART_CANDIDATE_STG_SYNC', 'Table', 'Removed (22-Nov proposal)', 'Replaced by the three tables above'],
        ['TB_H_PART_CANDIDATE', 'Table', 'Changed (final ERD)', 'Screen history; PK PART_NO, PERIOD, EVENT_TYPE (HIST_ID and ORDER_TYPE removed)'],
        ['SP_STG_WRITE', 'Stored procedure', 'New', 'Called by XD01 (screen), XD02 / XD03 (upload) and XD05 per changed value: writes the row of the PK (key + ACTION) again or inserts it, deletes an unsent row of the key with another ACTION, or deletes when back to the sent value; OPERATION_TYPE; GTOPAS row'],
        ['SP_STG_HEADER', 'Stored procedure', 'New', 'Called by SP_STG_WRITE: Kanban header with OPERATION_TYPE 5 when only the destinations changed'],
        ['SP_STG_SYNC', 'Stored procedure', 'New', '[Sync]: 0 -> 1 with SYNC_DT = time of the click (AP POLE Current + Next, GTOPAS Current); LAST_SYNC_DATE_APPOLE'],
        ['SP_STG_ROLLOVER', 'Stored procedure', 'New', 'Period Rollover (XD05 process 3): GTOPAS rows of the new Current period 0 -> 1 with SYNC_DT'],
        ['V_APPOLE_UPLOAD_KANBAN', 'View', 'New', 'File KANBAN (order 2): Kanban rows of a run (SYNC_DT) with OPERATION_TYPE 1 to 4'],
        ['V_APPOLE_UPLOAD_EXPORT', 'View', 'New', 'Files EXPORT_PRE (1) and EXPORT_POST (3) from the header OPERATION_TYPE; ROW_ORDER from ACTION (DELETE 1, EDIT 2, ADD 3)'],
        ['V_GTOPAS_CROSSDOCK', 'View', 'New', 'GTOPAS rows of a run (SYNC_DT) for WVJA5204, read by XD06 and counted by the parent flow'],
    ]
    for i, row in enumerate(rows, 3):
        for c, v in enumerate(row, 1):
            x = ws.cell(i, c, v)
            x.font, x.border = (FB if i == 3 else F), BOX
            if i == 3:
                x.fill = HDR
            x.alignment = Alignment(wrap_text=True, vertical='top')
    for c, w in enumerate([32, 18, 24, 100], 1):
        ws.column_dimensions[get_column_letter(c)].width = w
    r = len(rows) + 4
    for n in ['Colours: green = new column (final ERD), yellow fill on a new table = helper column (not in the upload file / GTOPAS screen), yellow row = changed description, red = removed (strike-through).',
              'Rules and simulation: simulation/Staging_Header_Order.html, simulation/Staging_Per_Target_Full_Flow.html, simulation/Staging_Per_Target_Full_Flow_Simulation.xlsx.',
              'Decided 23-Nov: EFFECTIVE_START_DATE removed; a part takes effect from the period it is first registered (Candidate). Add Part after day D also writes the Next period.',
              'Decided 26-Nov: no run ID column; the run is SYNC_DT (one value per [Sync] click); SYNC_STATUS is 0 / 1 only.',
              'Decided 7-Dec: the final ERD (2-Dec) as it is. PK = business key + ACTION, no STG_ID: a new change of a key writes the row of its PK again, also a sent row (SYNC_STATUS back to 0); one unsent row per key; ROW_ORDER from ACTION.',
              'Final ERD points to confirm: SYNC_DT type date (no time), BUYER_PD varchar(2) (value 9722D-10), columns added by the ERD tool, SYNC_* on TB_M_PART_CANDIDATE, PK of TB_H_PART_CANDIDATE.',
              'Open points: table names; constants stored in every row (P6, 2, 01, A, 2 / 3 / 2); Active -> Inactive removes the mapping of the period (TB_M_PART_CANDIDATE_DEST).']:
        ws.cell(r, 1, n).font = F
        r += 1


def main():
    wb = Workbook()
    wb.remove(wb.active)
    sheet(wb, '1. TB_M_PART_CANDIDATE', 'TB_M_PART_CANDIDATE (Kanban Crossdock Master)', T['TB_M_PART_CANDIDATE'][0], kanban(), [
        'PK: PART_NO, PERIOD. Columns of the final ERD. Sync Status and Last Sent of the screen come from the staging tables.',
        'Green = new in the final ERD, red = removed (strike-through).'])
    sheet(wb, '2. TB_M_PART_CANDIDATE_DEST', 'TB_M_PART_CANDIDATE_DEST (Export Crossdock Master)', T['TB_M_PART_CANDIDATE_DEST'][0], dest(), [
        'PK: PART_NO, PERIOD, DEST_CODE, ORDER_TYPE. FK: (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE.',
        'A removed destination is deleted at once; the staging keeps the DELETE row until it is sent. Green = new in the final ERD.'])
    sheet(wb, '3. TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_KANBAN (new, AP POLE Kanban LLM9Q910)',
          'One row per Kanban change of a part + period in the format of the upload template, plus the header row (OPERATION_TYPE 5) when only the destinations changed. '
          'Written by SP_STG_WRITE (XD01, XD02, XD05); SYNC_STATUS and SYNC_DT set by SP_STG_SYNC. ' + erd_tables.STG_RULE, KAN, [
              'PK (final ERD): PART_NO, PERIOD, ACTION. FK: (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE. Key of a change: PART_NO + PERIOD (one unsent row at a time).',
              'IX1: SYNC_STATUS, PERIOD, PART_NO (rows to send, header lookup at the save). IX2: SYNC_DT, PERIOD, PART_NO (files of a run, re-send).',
              'Read by V_APPOLE_UPLOAD_KANBAN (OPERATION_TYPE 1 to 4) and by V_APPOLE_UPLOAD_EXPORT (file of the Export rows).'])
    sheet(wb, '4. TB_H_STG_APPOLE_EXPORT', 'TB_H_STG_APPOLE_EXPORT (new, AP POLE Export LLM9Q880)',
          'One row per added / changed / removed destination + order type of a part + period in the format of the upload template. '
          'Written by SP_STG_WRITE (XD01, XD03, XD05); SYNC_STATUS and SYNC_DT set by SP_STG_SYNC. ' + erd_tables.STG_RULE, EXP, [
              'PK (final ERD): PERIOD, PART_NO, DEST_CODE, BUYER_PD, ORDER_TYPE, ACTION. FK: (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE. Key of a change: PERIOD + PART_NO + DEST_CODE + ORDER_TYPE.',
              'IX1: SYNC_STATUS, PERIOD, PART_NO. IX2: SYNC_DT, PERIOD, PART_NO.',
              'No order column: the file comes from the Kanban header (OPERATION_TYPE), the order inside the file from the view (ROW_ORDER from ACTION: DELETE, EDIT, ADD, then DEST_CODE).'])
    sheet(wb, '5. TB_H_STG_GTOPAS', 'TB_H_STG_GTOPAS (new, GTOPAS WVJA5204)',
          'One row when a destination appears (ADD) or disappears (DELETE) for a part, whatever the order type, and GTOPAS does not have that state yet. '
          'Written by SP_STG_WRITE (EXPORT); sent by [Sync] (Current period) or the Period Rollover (new Current period). ' + erd_tables.STG_RULE, GTO, [
              'PK (final ERD): PERIOD, P_NO, DESTINATION_CODE, ACTION. FK: (P_NO, PERIOD) -> TB_M_PART_CANDIDATE. Key: PERIOD + P_NO + DESTINATION_CODE.',
              'IX1: SYNC_STATUS, PERIOD. IX2: SYNC_DT (rows of a run).',
              'No MT column: the RPA deletes the row on WVJA5204 (MT = DEL) when ACTION = DELETE.',
              'Read by V_GTOPAS_CROSSDOCK (rows of a run, SYNC_STATUS 1).'])
    for i, (name, purpose, desc, rows) in enumerate(VIEWS, 6):
        view_sheet(wb, f'{i}. {name}', name, purpose, desc, rows)
    summary(wb)
    wb.save(OUT)
    print('saved', OUT)


if __name__ == '__main__':
    main()
