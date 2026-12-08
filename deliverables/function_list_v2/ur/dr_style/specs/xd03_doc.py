"""UR (UISS-Batch, business level) XD03 Part Destination Mapping Upload.
Source of truth: DR XD03_UISS_Batch_PartDestinationMappingUpload rev 0.1 (FID) Zsi Zsi, 05-Nov-26); tables: final ERD 02-Dec-26; samples: web prototype seed.
Build: python3 engine.py xd03_doc.py <RC01 base.xlsx> UR_UISS_XD03_PartDestinationMappingUpload_Batch.xlsx
(engine.py / draw.py of the generate-dr-batch skill)."""
import sys

# ---------------------------------------------------------------- helpers (same in every UR batch spec)
COLS = ["D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y",
        "Z"] + [a + b for a in "ABC" for b in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]


def spans(*widths_titles):
    """[(width_in_columns, title), ...] -> engine grid columns [(first, last, title)] starting at column D."""
    out, i = [], 0
    for w, t in widths_titles:
        out.append((COLS[i], COLS[i + w - 1], t))
        i += w
    return out


TABLE_COLS = spans((3, "No"), (16, "Column"), (8, "Type"), (5, "Length"), (5, "Nullable"), (4, "PK"), (56, "Meaning"))


def table_rows(cols):
    return [(i, c, t, ln, n, pk, m) for i, (c, t, ln, n, pk, m) in enumerate(cols, 1)]


def _paginate(ws, first, last, cap, cols):
    """Manual page breaks so that a block (rows between blank rows) is not split when it fits on one page."""
    from openpyxl.worksheet.pagebreak import Break, RowBreak
    def filled(r):
        return any(ws.cell(r, c).value not in (None, "") for c in cols)
    segs, r = [], first
    while r <= last:
        if filled(r):
            s = r
            while r + 1 <= last and filled(r + 1):
                r += 1
            segs.append((s, r))
        r += 1
    ws.row_breaks = RowBreak()
    page = first
    for s, e in segs:
        if e - page + 1 <= cap:
            continue
        if e - s + 1 <= cap or s - page > cap * 2 // 3:
            if s > page:
                ws.row_breaks.append(Break(id=s - 1))
                page = s
        while e - page + 1 > cap:
            page += cap


def patch_engine(user_action):
    """Post-process the sheets of the skill engine for a UR: batch user action on error rows instead of the RPA
    text, header without the stray line break, page breaks that keep tables and mapping blocks together."""
    for name in ("__main__", "engine"):
        m = sys.modules.get(name)
        if m is None or not hasattr(m, "logging_msg") or getattr(m.logging_msg, "_ur", False):
            continue

        def logging_msg(wb, logs, _orig=m.logging_msg):
            _orig(wb, logs)
            ws = wb["Logging Message"]
            for r in range(9, ws.max_row + 1):
                v = ws[f"BY{r}"].value
                if v == "System : Insert error log, STATUS = FAILED":
                    ws[f"BY{r}"].value = "System : Insert error log, batch ends as ERROR"
                elif v == "User : Check the e-mail, click [Re-send last Sync]":
                    ws[f"BY{r}"].value = user_action
            for s in wb.worksheets:
                t = s.oddHeader.right.text
                if t:
                    s.oddHeader.right.text = t.replace("\n", "")

        def func_desc(wb, blocks, _orig=m.func_desc):
            _orig(wb, blocks)
            ws = wb["Func Desc"]
            _paginate(ws, 7, ws.max_row, 44, range(4, 102))

        def data_map(wb, blocks, _orig=m.data_map):
            _orig(wb, blocks)
            ws = wb["Data Map"]
            _paginate(ws, 8, ws.max_row, 56, range(2, 98))
        logging_msg._ur = True
        m.logging_msg, m.func_desc, m.data_map = logging_msg, func_desc, data_map





# ---------------------------------------------------------------- business tables (type / length: final ERD 02-Dec;
# nullable: DR Design_DB where the DR gives it, else marked (proposed) in the caption)
# (column, type, length, nullable, PK, meaning)
T_PART_CANDIDATE = [
    ("PART_NO", "varchar", "15", "No", "PK", "Cross dock part number"),
    ("PERIOD", "varchar", "6", "No", "PK", "Month the setting is valid for (YYYYMM)"),
    ("PART_NAME", "varchar", "50", "No", "", "Part name, taken from the Part Master"),
    ("MIN_MAD", "numeric", "30,15", "No", "", "Minimum average monthly demand for the part to be Active"),
    ("PCS_CASE", "integer", "8", "No", "", "Pieces per case"),
    ("MAX_CASE_DAY", "integer", "8", "No", "", "Maximum cases per day for cross dock"),
    ("TOTAL_PCS_DAY", "integer", "8", "No", "", "Pcs/Case x Max Case/Day"),
    ("PART_STATUS", "varchar", "1", "No", "", "0 Candidate / 1 Inactive / 2 Active"),
    ("SYNC_STATUS", "varchar", "1", "No", "", "0 No Sync / 1 Waiting / 2 Success / 3 Failed"),
    ("SYNC_DT", "date", "-", "Yes", "", "Date of the last sync to GTOPAS / AP POLE"),
    ("SYNC_MESSAGE", "varchar", "500", "Yes", "", "Message of the last sync"),
    ("LAST_SOURCE", "varchar", "50", "Yes", "", "Who changed it last: SCREEN / UPLOAD / CALC"),
    ("LAST_UPLOAD_ID", "bigint", "19", "Yes", "", "Process ID of the last upload"),
    ("CALC_DT", "date", "-", "Yes", "", "Date of the last DAD calculation"),
    ("CREATED_BY", "varchar", "20", "No", "", "User or batch that created the row"),
    ("CREATED_DT", "date", "-", "No", "", "Creation date and time"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "User or batch of the last change"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Date and time of the last change"),
]
T_PART_DEST = [
    ("PART_NO", "varchar", "15", "No", "PK", "Cross dock part number"),
    ("DEST_CODE", "varchar", "7", "No", "PK", "Destination code (must exist in the destination master)"),
    ("PERIOD", "varchar", "6", "No", "PK", "Month (YYYYMM)"),
    ("ORDER_TYPE", "varchar", "2", "No", "PK", "Order type: ** / 9 / 3"),
    ("CASE_DAY", "integer", "8", "No", "", "Cases per day sent to this destination"),
    ("PCS_DAY", "integer", "8", "No", "", "Pieces per day = Pcs/Case x Case/Day"),
    ("PERCENTAGE", "integer", "8", "No", "", "Share of the part's volume for this destination (%)"),
    ("CREATED_BY", "varchar", "20", "No", "", "User or batch that created the row"),
    ("CREATED_DT", "date", "-", "No", "", "Creation date and time"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "User or batch of the last change"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Date and time of the last change"),
]
T_HIST = [
    ("PART_NO", "varchar", "15", "No", "PK", "Cross dock part number"),
    ("PERIOD", "varchar", "6", "No", "PK", "Month of the part setting (YYYYMM)"),
    ("EVENT_TYPE", "varchar", "10", "No", "PK", "Add / Edit / CALC"),
    ("SOURCE", "varchar", "10", "No", "", "Screen / Upload / BATCH"),
    ("UPLOAD_ID", "bigint", "19", "Yes", "", "Process ID of the upload"),
    ("DEST_CODE", "varchar", "7", "Yes", "", "Destination, for mapping changes"),
    ("FIELD_NAME", "varchar", "50", "No", "", "Changed field"),
    ("OLD_VALUE", "varchar", "255", "Yes", "", "Value before (empty for Add)"),
    ("NEW_VALUE", "varchar", "255", "No", "", "Value after"),
    ("REMARK", "varchar", "255", "Yes", "", "Free remark"),
    ("CREATED_BY", "varchar", "20", "No", "", "User or batch"),
    ("CREATED_DT", "date", "-", "No", "", "Date and time of the change"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "Not used"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Not used"),
]
T_KANBAN = [
    ("PART_NO", "varchar", "15", "No", "PK", "Cross dock part number"),
    ("PERIOD", "varchar", "6", "No", "PK", "Month (YYYYMM)"),
    ("ACTION", "varchar", "10", "No", "PK", "ADD / EDIT"),
    ("PART_STATUS", "varchar", "1", "Yes", "", "1 Inactive / 2 Active"),
    ("OPERATOR_ID", "varchar", "20", "Yes", "", "Fixed 'P6'"),
    ("PART_NAME", "varchar", "50", "Yes", "", "Part name"),
    ("SHIPPING_BOX_QTY", "integer", "8", "Yes", "", "Pcs/Case"),
    ("MAX_SHIPPING_BOX_QTY", "integer", "8", "Yes", "", "Max Case/Day"),
    ("MAX_ALLOWANCE_QTY", "integer", "8", "Yes", "", "Pcs/Case x Max Case/Day"),
    ("OPERATION_TYPE", "varchar", "1", "Yes", "", "1 down / 2 up / 3 Pcs/Case changed / 4 new / 5 destination changed"),
    ("SOURCE", "varchar", "20", "No", "", "UPLOAD / BATCH / SCREEN"),
    ("SYNC_STATUS", "varchar", "1", "No", "", "0 = waiting to be sent by XD07 [Sync]"),
    ("SYNC_DT", "date", "-", "Yes", "", "Set when the row is sent"),
    ("CREATED_BY", "varchar", "20", "No", "", "User or batch"),
    ("CREATED_DT", "date", "-", "No", "", "Date and time"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "Last change by"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Last change date"),
]
T_EXPORT = [
    ("PERIOD", "varchar", "6", "No", "PK", "Month (YYYYMM)"),
    ("PART_NO", "varchar", "15", "No", "PK", "Cross dock part number"),
    ("DEST_CODE", "varchar", "7", "No", "PK", "Destination (buyer code)"),
    ("BUYER_PD", "varchar", "2", "No", "PK", "PD code of the destination"),
    ("ORDER_TYPE", "varchar", "2", "No", "PK", "Order type, '**' from the batch"),
    ("ACTION", "varchar", "10", "No", "PK", "ADD / EDIT"),
    ("NSP_PART_NO", "varchar", "20", "Yes", "", "Part number split per 5 digits with '-'"),
    ("TRANSPORT_CODE", "varchar", "4", "Yes", "", "Fixed '2'"),
    ("MAX_SHIPPING_BOX_PCS", "integer", "8", "Yes", "", "Cases per day of the destination"),
    ("SOURCE", "varchar", "20", "No", "", "BATCH"),
    ("SYNC_STATUS", "varchar", "1", "No", "", "0 = waiting to be sent by XD07 [Sync]"),
    ("SYNC_DT", "date", "-", "Yes", "", "Set when the row is sent"),
    ("CREATED_BY", "varchar", "20", "No", "", "User or batch"),
    ("CREATED_DT", "date", "-", "No", "", "Date and time"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "Last change by"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Last change date"),
]
T_GTOPAS = [
    ("PERIOD", "varchar", "6", "No", "PK", "Month (YYYYMM)"),
    ("P_NO", "varchar", "15", "No", "PK", "Part number split per 5 digits with '-'"),
    ("DESTINATION_CODE", "varchar", "7", "No", "PK", "Destination code"),
    ("ACTION", "varchar", "10", "No", "PK", "ADD / EDIT"),
    ("DEPOT_CODE", "varchar", "4", "Yes", "", "Fixed '01'"),
    ("MAKER_CODE", "varchar", "4", "Yes", "", "Fixed 'A'"),
    ("DOMESTIC_OVERSEAS", "varchar", "4", "Yes", "", "Fixed '2'"),
    ("TOPAS_ORDER_TYPE", "varchar", "4", "Yes", "", "Fixed '3'"),
    ("ORDER_TRANSPORTATION_CODE", "integer", "10", "Yes", "", "Fixed '2'"),
    ("SOURCE", "varchar", "20", "No", "", "BATCH"),
    ("SYNC_STATUS", "varchar", "1", "No", "", "0 = waiting to be sent by XD06 [Sync]"),
    ("SYNC_DT", "date", "-", "Yes", "", "Set when the row is sent"),
    ("CREATED_BY", "varchar", "20", "No", "", "User or batch"),
    ("CREATED_DT", "date", "-", "No", "", "Date and time"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "Last change by"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Last change date"),
]
T_ADS = [
    ("GROUPING_BUYER_CD", "varchar", "5", "No", "PK", "Buyer code (first 5 characters of the destination)"),
    ("GROUPING_PD_CD", "varchar", "2", "No", "PK", "PD code (last 2 characters of the destination)"),
    ("ORDER_TYPE_GROUP", "varchar", "1", "No", "PK", "N = normal / S = special (order type group)"),
    ("DEMAND_MONTH_YEAR", "varchar", "6", "No", "PK", "Demand month (YYYYMM)"),
    ("PART_NO", "varchar", "15", "No", "PK", "Part number"),
    ("MAD", "numeric", "30,15", "No", "", "Monthly actual demand (pcs) - used by XD05"),
    ("DAD", "numeric", "30,15", "No", "", "Daily actual demand (pcs)"),
    ("N01_QTY .. N06_QTY", "integer", "9", "Yes", "", "Demand quantity of the last 6 months (6 columns)"),
    ("NUM_OF_OLD_PART_NO", "integer", "9", "Yes", "", "Number of old part numbers"),
    ("NUM_OF_WORKINGDAY_6M", "integer", "9", "Yes", "", "Working days in 6 months"),
    ("EM_MS_FLAG", "varchar", "1", "No", "", "EM / MS flag from GTOPAS"),
    ("CREATED_BY", "varchar", "20", "No", "", "Batch user on insert (ActDemand.Sync)"),
    ("CREATED_DT", "date", "-", "No", "", "Date and time of the insert"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "Batch user on update (ActDemand.Sync)"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Date and time of the last update"),
]
T_MAD_RESULT = [
    ("PERIOD", "varchar", "6", "No", "PK", "Run month (YYYYMM)"),
    ("PART_NO", "varchar", "15", "No", "PK", "Cross dock part number"),
    ("MONTH_FROM", "varchar", "6", "No", "", "First demand month used"),
    ("MONTH_TO", "varchar", "6", "No", "", "Last demand month used"),
    ("NUM_OF_MONTH", "integer", "10", "No", "", "Number of months (system master, 6)"),
    ("TOTAL_MAD", "numeric", "30,15", "No", "", "Sum of MAD in the range"),
    ("AVG_MAD", "numeric", "30,15", "No", "", "Average MAD"),
    ("MIN_MAD", "numeric", "30,15", "No", "", "Min MAD of the part"),
    ("OLD_STATUS", "varchar", "1", "Yes", "", "Status before the calculation"),
    ("NEW_STATUS", "varchar", "1", "No", "", "Status after: 2 Active / 1 Inactive"),
    ("CREATED_BY", "varchar", "20", "No", "", "DADCalc"),
    ("CREATED_DT", "date", "-", "No", "", "Date and time of the run"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "Not used"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Not used"),
]

patch_engine("User : Fix the file, upload again")


# ---------------------------------------------------------------- operation flow (Gen Desc)
def opflow(cv, X0, Y0, W):
    gw = int(W * 0.28)
    lx, rx = X0 + 6, X0 + W - gw - 6
    mx, mw = lx + gw + 18, rx - (lx + gw) - 36
    y = Y0 + 10
    cv.shape("rect", lx, y + 4, gw, 34, ["D/S user, XD01", "Destination Mapping [Upload]"], sz=650)
    cv.group(lx, y + 56, gw, [["Excel file (.xlsx)", "Mapping template"]], "Upload file", kind="file", item_h=28)
    cv.line([(lx + gw / 2, y + 38), (lx + gw / 2, y + 56)])
    cv.shape("rect", mx, y + 72, mw, 40, ["XD03 Part Destination", "Mapping Upload (batch)"], sz=650)
    cv.line([(lx + gw, y + 88), (mx, y + 88)])
    cv.group(rx, y, gw, [["Part Master Cross", "Dock (month N)"], ["Destination Master"], ["System master", "order types"]],
             "NSP (check)", item_h=22)
    cv.line([(rx, y + 50), (mx + mw / 2, y + 50), (mx + mw / 2, y + 72)])
    cv.group(rx, y + 104, gw, [["Destination mapping", "(month N)"], ["Staging Export /", "GTOPAS (waiting)"]],
             "NSP (result)", item_h=24)
    cv.line([(mx + mw, y + 100), (mx + mw + 8, y + 100), (mx + mw + 8, y + 140), (rx, y + 140)])
    cv.text(mx - 6, y + 116, mw + 12, 34, ["All rows OK: add / update all.", "Any error: nothing saved,",
                                            "errors in the log."], sz=600, align="ctr")
    return y + 190


# ---------------------------------------------------------------- tables and sample data
FILE_TABLE = [
    ("PART NO", "text", "12", "No", "Key", "Cross dock part of the current month (N)"),
    ("DEST CODE", "text", "7", "No", "Key", "Destination code; must exist in the destination master"),
    ("CASE/DAY", "number", "Int", "No", "", "Cases per day for this destination"),
    ("ORDER_TYPE", "text", "2", "No", "Key", "Order type: ** / 9 / 3 (system master XDOCK_ORDER_TYPE)"),
    ("(PERIOD)", "YYYYMM", "6", "-", "Key", "Not in the file: the system month (N) is used"),
]
PART_READ = [
    ("PART_NO", "varchar", "15", "No", "PK", "Cross dock part number"),
    ("PERIOD", "varchar", "6", "No", "PK", "Current month (N)"),
    ("PCS_CASE", "integer", "8", "No", "", "Used for Pcs/Day"),
    ("MAX_CASE_DAY", "integer", "8", "No", "", "Upper limit of the total Case/Day"),
    ("TOTAL_PCS_DAY", "integer", "8", "No", "", "Used for the percentage"),
]
DEST_READ = [("DESTINATION_CD", "varchar", "7", "No", "PK", "Destination code (copied from GTOPAS by XD13)")]
SYS_READ = [("SYSTEM_TYPE", "TBD", "TBD", "No", "PK", "'XDOCK_ORDER_TYPE'"),
            ("SYSTEM_CD", "TBD", "TBD", "No", "PK", "'XDOCK_ORDER_TYPE'"),
            ("SYSTEM_VALUE", "TBD", "TBD", "No", "PK", "Allowed order type: 9 / 3 / **")]
FILE_COLS = spans((3, "No"), (11, "PART NO"), (9, "DEST CODE"), (7, "CASE/DAY"), (8, "ORDER_TYPE"), (59, "Result"))
FILE_ROWS = [
    (1, "PART-009", "9722D10", "7", "**", "Mapping exists (5 cases): updated to 7"),
    (2, "PART-009", "9811110", "7", "**", "New destination for the part: added"),
    (3, "PART-009", "9715310", "5", "**", "New: added. Total PART-009 = 19 = Max Case/Day 19: OK"),
    (4, "PART-014", "9811110", "21", "**", "Mapping exists (20 cases): updated to 21"),
    (5, "PART-014", "9715310", "23", "**", "New: added. Total PART-014 = 44 = Max Case/Day 44: OK (Q1)"),
]
ERR_COLS = spans((3, "No"), (27, "Row in the file"), (5, "Msg"), (62, "Log message (DR text)"))
ERR_ROWS = [
    (1, "File Mapping.csv (not .xlsx)", "3.b", "Error found : Invalid file format. Only .xlsx files are allowed"),
    (2, "PART-009, 9722D10, CASE/DAY = 'x'", "4.a", "Error checking basic validation for Part NoPART-009 and Dest Code "
                                                    "9722D10, CASE/DAY must be Int."),
    (3, "PART-009, 9722D10, ** twice", "4.b", "Error duplication from Part No PART-009 and Dest Code 9722D10"),
    (4, "0400622GB0 (only registered for N+1)", "5.a", "Part No 0400622GB0 not exist in table Part Master Candidate"),
    (5, "PART-011, DEST CODE 9999910", "5.b", "Part No PART-011 not exist in table Destination Master 9999910"),
    (6, "PART-012, 9722D10, 41 (Max 40)", "5.C", "Part No PART-012 Total CASE/DAY mapping destination (41) must less "
                                                "than Max Case/Day"),
    (7, "PART-009, 9722D10, ORDER_TYPE = 5", "5.D", "ORDER TYPE MUST **, 9, 3"),
]
RES_COLS = spans((3, "No"), (10, "Part No"), (8, "Dest Code"), (6, "Period"), (6, "Order"), (7, "Case/Day"),
                 (7, "Pcs/Day"), (5, "%"), (45, "How"))
RES_ROWS = [
    (1, "PART-009", "9722D10", "202609", "**", "7", "35", "37", "Updated. Pcs/Day = 5 x 7; % = roundup(35 / 95 x 100)"),
    (2, "PART-009", "9811110", "202609", "**", "7", "35", "37", "Added"),
    (3, "PART-009", "9715310", "202609", "**", "5", "25", "27", "Added. roundup(25 / 95 x 100 = 26.3)"),
    (4, "PART-014", "9811110", "202609", "**", "21", "609", "48", "Updated. Pcs/Case 29, Total Pcs/Day 1276"),
    (5, "PART-014", "9715310", "202609", "**", "23", "667", "53", "Added. Sum of % can exceed 100 by rounding"),
]
STG_COLS = spans((3, "No"), (7, "Table"), (6, "Period"), (6, "Action"), (11, "Part No"), (10, "Destination"),
                 (54, "Values"))
STG_ROWS = [
    (1, "Export", "202609", "EDIT", "PART-009", "9722D / 10", "NSP Part No PART--009, Order Type **, Transport 2, "
                                                            "Max Shipping Box = Pcs/Case 5 (Q4), Sync 0"),
    (2, "GTOPAS", "202609", "EDIT", "PART--009", "9722D10", "Depot 01, Maker A, Dom/Os 2, TOPAS Order Type 3, "
                                                          "Transport 2, Sync 0"),
]
FILE_SRC = [(str(i), f) for i, f in enumerate(["PART NO", "DEST CODE", "CASE/DAY", "ORDER_TYPE"], 1)]
CONFIRM = [
    ("Q1", "Total = Max", "DR condition 'Max Case/Day =< total = error' rejects total = Max, but the DR template "
                          "files have total = Max. This UR: error only when total > Max."),
    ("Q2", "Rule order", "Checks 5.a to 5.D run one after the other; the batch stops at the first check that fails "
                         "(all failing rows of that check are logged)."),
    ("Q3", "Staging action", "DR writes ACTION EDIT for every destination row, also for a new destination; the web "
                             "prototype writes ADD for new and DELETE for removed ones."),
    ("Q4", "Export value", "DR fills Max Shipping Box with Pcs/Case of the part; the meaning is Case/Day of the "
                           "destination?"),
    ("Q5", "Export sync date", "DR sets the sync date of the Export row at upload; XD07 takes rows without sync date."),
    ("Q6", "Part status", "DR does not require the part to be Active (older UR did)."),
    ("Q7", "Order type length", "DR checks length 4; final ERD column is 2."),
    ("Q8", "History", "No history row for mapping changes (DR outputs); XD01 screen writes history for mapping."),
]

DOC = dict(
    header=dict(phase="UR", project="NCS", block="Transaction", function="XD03 - Part Destination Mapping Upload",
                document="UISS-Batch", version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "",
                "Newly created (UR): business requirement from DR XD03 rev 0.1")],
    objective=[
        "- Let the D/S user set the Case/Day per destination for many cross dock parts at once with an Excel file, "
        "instead of one by one on the XD01 Destination Mapping screen.",
        "- Runs when the user clicks [Upload] on XD01 Part Master Cross Dock - Destination Mapping. The mapping is "
        "for the current month (system month N).",
        "- The whole file is checked first. If one row is wrong, nothing is saved and every error is written in the "
        "log. If all rows are right, destinations are added / updated with Pcs/Day and percentage, and rows waiting "
        "for [Sync] to AP POLE (Export) and GTOPAS are written.",
    ],
    opflow_title="Part Destination Mapping Upload",
    opflow=opflow,
    inputs=[("Excel file Destination Mapping (.xlsx)", "Excel", "Refer to Data Map", "Uploaded by the user"),
            ("Part Master Cross Dock (month N)", "DB", "Pcs/Case, Max Case/Day", "NSP"),
            ("Destination master", "DB", "Destination code", "NSP, from XD13"),
            ("System master XDOCK_ORDER_TYPE", "DB", "Order types", "NSP")],
    outputs=[("Destination mapping", "DB", "Refer to Data Map", "Added / updated, month N"),
             ("Staging Export (AP POLE)", "DB", "Refer to Data Map", "Waiting for XD07 [Sync]"),
             ("Staging GTOPAS", "DB", "Refer to Data Map", "Waiting for XD06 [Sync]"),
             ("Batch log", "DB", "Log header / detail", "Errors per row")],
    trigger_intro="Part Destination Mapping Upload batch is triggered by:",
    trigger=[("Screen", "XD01 Destination Mapping, [Upload]"), ("User", "D/S (login user)"),
             ("Parameter", "Uploaded file, Process ID")],
    notes=[
        "- All or nothing: one error rejects the whole file.",
        "- Total Case/Day per part must not be above Max Case/Day; total = Max is accepted (to confirm, Q1).",
        "- Destinations of the part that are not in the file are kept as they are.",
        "- Staging action EDIT for every row as in the DR (to confirm, Q3).",
        "- Full list of open points: sheet Func Desc, section E.",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("h", "1. Start log"),
                                                ("t", "User clicks [Upload] and selects the file. The batch writes a "
                                                      "start record in the log."), ("m", "(Message No 1, 2)")]),
        dict(kind="proc", badge="3", label=["Read the Excel file"], inp=("User", [["Mapping", ".xlsx"]], "file"),
             desc=[("h", "3. Read the file"),
                   ("t", "The file must be .xlsx. The previous upload data is cleared and the rows of the file are "
                         "loaded with Period = system month (N).")]),
        dict(kind="dec", label=["File", "OK?"], side="error",
             desc=[("t", "Not .xlsx or unreadable: stop, write the error, end as ERROR."), ("m", "(Message No 3.b)"),
                   ("t", "Else: continue."), ("m", "(Message No 3.a)")]),
        dict(kind="proc", badge="4", label=["Check mandatory, length,", "format, duplicates"],
             desc=[("h", "4. Basic validation"), ("m", "(Message No 4)"),
                   ("t", "a. Each field: filled, max length, number format. See Func Desc B.1."),
                   ("t", "b. Part No + Dest Code + Order Type may appear only once in the file.")]),
        dict(kind="dec", label=["All rows", "valid?"], side="error",
             desc=[("t", "Any error: every failing row is logged, then stop and end as ERROR."),
                   ("m", "(Message No 4.a, 4.b)")]),
        dict(kind="proc", badge="5", label=["Check business rules"],
             inp=("NSP", [["Part Master", "Cross Dock"], ["Destination", "Master"], ["System master"]]),
             desc=[("h", "5. Business validation"), ("m", "(Message No 5)"),
                   ("t", "a. Part must be in the Part Master Cross Dock for month N."),
                   ("t", "b. Dest Code must exist in the destination master."),
                   ("t", "c. Total Case/Day of the part (existing rows with the file values) must not be above Max "
                         "Case/Day."),
                   ("t", "d. Order Type must be one of the system master list (**, 9, 3).")]),
        dict(kind="dec", label=["All rows", "valid?"], side="error",
             desc=[("t", "Any error: log every failing row, stop and end as ERROR."),
                   ("m", "(Message No 5.a, 5.b, 5.C, 5.D)")]),
        dict(kind="proc", badge="6", label=["Add new / update existing", "destination rows"],
             out=("NSP", [["Destination", "mapping"], ["Staging Export", "/ GTOPAS"]]),
             desc=[("h", "6. Save"), ("m", "(Message No 6)"),
                   ("t", "Part + Dest Code + Period + Order Type exists: update Case/Day, Pcs/Day, percentage. "
                         "Else: add the row."),
                   ("t", "Pcs/Day = Pcs/Case x Case/Day. Percentage = roundup(Pcs/Day / Total Pcs/Day x 100)."),
                   ("t", "Write the waiting Export (AP POLE) and GTOPAS rows (action EDIT, sync status 0)."),
                   ("t", "See sheet [Data Map].")]),
        dict(kind="dec", label=["Saved", "OK?"], side="error",
             desc=[("t", "Save error: stop, end as ERROR."), ("m", "(Message No 6.b)"),
                   ("t", "Else: write 'successfully saved'."), ("m", "(Message No 6.a)")]),
        dict(kind="end", label="End", desc=[("h", "7. End log as SUCCESS"),
                                            ("t", "Status SUCCESS; XD01 shows the new mapping."), ("m", "(Message No 7)")]),
        dict(kind="jstart", label="E"),
        dict(kind="end", label="End", desc=[("h", "8. End log as ERROR"),
                                            ("t", "Status ERROR; nothing of the file is saved. The user reads the "
                                                  "errors, fixes the file and uploads again."), ("m", "(Message No 8)")]),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", spans((4, "No"), (20, "Rule"), (73, "Description")), [
            ("BR1", "Who / when", "D/S user, button [Upload] on XD01 Part Master Cross Dock - Destination Mapping."),
            ("BR2", "Period", "The mapping is for the system month (N); the file has no period column."),
            ("BR3", "File", "Excel .xlsx with the mapping template columns (B.1). Other file types are rejected (3.b)."),
            ("BR4", "Field checks", "Mandatory, length and format per column (B.1); every failing field is logged (4.a)."),
            ("BR5", "Duplicate", "Part No + Dest Code + Order Type only once in the file (4.b)."),
            ("BR6", "Part", "Part must exist in the Part Master Cross Dock for month N (5.a)."),
            ("BR7", "Destination", "Dest Code must exist in the destination master (5.b)."),
            ("BR8", "Total Case/Day", "Per part: existing rows, with the file values replacing rows of the same key, "
                                      "summed. Total above Max Case/Day = error (5.C) (Q1)."),
            ("BR9", "Order type", "Must be in system master XDOCK_ORDER_TYPE: **, 9, 3 (5.D)."),
            ("BR10", "All or nothing", "If any row fails, nothing is saved and the batch ends as ERROR."),
            ("BR11", "Save", "Same key exists: update; else add. Pcs/Day = Pcs/Case x Case/Day; Percentage = "
                             "roundup(Pcs/Day / Total Pcs/Day of the part x 100). Destinations not in the file stay."),
            ("BR12", "Staging for [Sync]", "Per saved row: Export row for AP POLE (dest = first 5 characters, buyer PD = "
                                           "last 2) and GTOPAS row, action EDIT, sync status 0 (Q3)."),
        ]),
        ("sec", "B. Tables"),
        ("bold", "B.1 Upload file - Destination Mapping template (sheet 1, row 1 = header)"),
        ("grid", spans((3, "No"), (16, "Column"), (8, "Type"), (5, "Length"), (5, "Mandatory"), (4, "Key"),
                       (56, "Meaning / check")), table_rows(FILE_TABLE)),
        ("bold", "B.2 Part Master Cross Dock (TB_M_PART_CANDIDATE) - read, columns used (full list in XD02)"),
        ("grid", TABLE_COLS, table_rows(PART_READ)),
        ("bold", "B.3 Destination master (TB_M_H0125_DESTINATION) and system master (TB_M_SYSTEM) - read"),
        ("grid", TABLE_COLS, table_rows(DEST_READ + SYS_READ)),
        ("bold", "B.4 Destination mapping (TB_M_PART_CANDIDATE_DEST) - written"),
        ("grid", TABLE_COLS, table_rows(T_PART_DEST)),
        ("bold", "B.5 Staging Export for AP POLE (TB_H_STG_APPOLE_EXPORT) - written"),
        ("grid", TABLE_COLS, table_rows(T_EXPORT)),
        ("bold", "B.6 Staging for GTOPAS (TB_H_STG_GTOPAS) - written"),
        ("grid", TABLE_COLS, table_rows(T_GTOPAS)),
        ("italic", "Type and length: final ERD. Nullable: DR Design_DB; staging (proposed). The upload temp table "
                   "(TB_T_PART_CANDIDATE_DEST) only holds the file rows during the run."),
        ("sec", "C. Sample data (web prototype / DR template, system month 202609)"),
        ("bold", "C.1 Valid file: all rows saved (PART-009: Pcs/Case 5, Max 19; PART-014: Pcs/Case 29, Max 44)"),
        ("grid", FILE_COLS, FILE_ROWS),
        ("bold", "C.2 Rows with errors: any one of them rejects the whole file"),
        ("grid", ERR_COLS, ERR_ROWS),
        ("bold", "C.3 Destination mapping after the valid file"),
        ("grid", RES_COLS, RES_ROWS),
        ("bold", "C.4 Staging rows written for C.3 row 1 (part number split per 5 digits with '-')"),
        ("grid", STG_COLS, STG_ROWS),
        ("sec", "D. Acceptance criteria (UAT)"),
        ("grid", spans((4, "No"), (34, "Scenario"), (59, "Expected result")), [
            ("T1", "Valid file with new and existing destinations", "Rows added / updated with Pcs/Day and %; Export "
                                                                    "and GTOPAS rows waiting; status SUCCESS."),
            ("T2", "File is .csv", "Rejected with 3.b; nothing saved."),
            ("T3", "Text in CASE/DAY", "4.a; nothing saved."),
            ("T4", "Same part + destination + order type twice", "4.b; nothing saved."),
            ("T5", "Part not registered for month N", "5.a; nothing saved."),
            ("T6", "Unknown destination code", "5.b; nothing saved."),
            ("T7", "Total Case/Day above Max Case/Day", "5.C; nothing saved."),
            ("T8", "Order type not in the list", "5.D; nothing saved."),
            ("T9", "Part has a destination not in the file", "That destination row is unchanged."),
        ]),
        ("sec", "E. Points to confirm (DR conflicts)"),
        ("grid", spans((4, "No"), (20, "Topic"), (73, "Point")), CONFIRM),
    ],
    data_map=[
        dict(title="1. Add / update a destination row", src="Upload file (Destination Mapping)",
             dst="Destination mapping", op="Ins / Upd", desc="Same key: update; else add",
             keys=[("Period", "System month")], src_fields=FILE_SRC,
             dest=[("1", "Part No", "Copied from the file"), ("2", "Dest Code", "Copied"),
                   ("-", "Period", "System month (N)"), ("4", "Order Type", "Copied"), ("3", "Case/Day", "Copied"),
                   ("-", "Pcs/Day", "Pcs/Case of the part x Case/Day"),
                   ("-", "Percentage", "roundup(Pcs/Day / Total Pcs/Day x 100)"),
                   ("-", "Created By / Date", "User who clicked [Upload], today (new row)"),
                   ("-", "Changed By / Date", "User who clicked [Upload], today (update)")],
             dkeys=[("Part No", "File"), ("Dest Code", "File"), ("Period", "N"), ("Order Type", "File")]),
        dict(title="2. Staging Export (AP POLE)", src="Upload file + Part Master Cross Dock", dst="Staging Export",
             op="Ins / Upd", desc="One row per saved destination", keys=[], src_fields=FILE_SRC,
             dest=[("-", "Period", "System month (N)"), ("1", "NSP Part No", "Split per 5 digits with '-'"),
                   ("2", "Dest Code", "First 5 characters"), ("-", "Action", "EDIT (Q3)"), ("1", "Part No", "Copied"),
                   ("2", "Buyer PD", "Last 2 characters"), ("4", "Order Type", "Copied"), ("-", "Transport Code", "2"),
                   ("-", "Max Shipping Box", "Pcs/Case of the part (Q4)"), ("-", "Source", "BATCH"),
                   ("-", "Sync Status", "0 (waiting)"), ("-", "Created By / Date", "User, today")]),
        dict(title="3. Staging GTOPAS", src="Upload file", dst="Staging GTOPAS", op="Ins / Upd",
             desc="One row per saved destination", keys=[], src_fields=FILE_SRC,
             dest=[("-", "Period", "System month (N)"), ("-", "Action", "EDIT (Q3)"), ("-", "Depot Code", "01"),
                   ("1", "P No", "Split per 5 digits with '-'"), ("2", "Destination Code", "Copied"),
                   ("-", "Maker Code", "A"), ("-", "Domestic / Overseas", "2"), ("-", "TOPAS Order Type", "3"),
                   ("-", "Order Transportation", "2"), ("-", "Source", "BATCH"), ("-", "Sync Status", "0 (waiting)"),
                   ("-", "Created By / Date", "User, today")]),
    ],
    logs=[
        ("1", "Start log", "Info", ["{0} is started.", "{0} : Function name"]),
        ("2", "Read the file", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert data into table temp"]),
        ("3.a", "File read", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Succesfully Insert data into table temp"]),
        ("3.b", "File not .xlsx / unreadable", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Invalid file format. Only .xlsx files are allowed"]),
        ("4", "Basic validation", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Checking Basic Validation"]),
        ("4.a", "Field mandatory / length / format", "Error",
         ["Error checking basic validation for Part No{1} and Dest Code {4}, {2} must {3}.", "{1}: Part No",
          "{2}: Field Name", "{3}: Data type or mandatory checking", "{4}: Dest Code"]),
        ("4.b", "Duplicate row in the file", "Error",
         ["Error duplication from Part No {0} and Dest Code {1}", "{0}: Part No", "{1}: Dest Code"]),
        ("5", "Business validation", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Business Validation"]),
        ("5.a", "Part not in month N", "Error", ["Part No {0} not exist in table Part Master Candidate", "{0}: PART_NO"]),
        ("5.b", "Unknown destination", "Error",
         ["Part No {0} not exist in table Destination Master {1}", "{0}: PART_NO", "{1}: DESTINATION_CD"]),
        ("5.C", "Total Case/Day above Max", "Error",
         ["Part No {0} Total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST) must "
          "less than Max Case/Day '", "{0}: PART_NO"]),
        ("5.D", "Order type not allowed", "Error",
         ["ORDER TYPE MUST {0}", "{0}: allowed order types (system master", "      XDOCK_ORDER_TYPE)"]),
        ("6", "Save destination rows", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert or Update into permanet tabel"]),
        ("6.a", "Saved successfully", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Succesfully Insert or Update into permanet tabel"]),
        ("6.b", "Save failed", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Error Insert or Update into permanet tabel"]),
        ("7", "Batch is ended with success", "Info", ["{0} is ended with success", "{0} : Batch ID"]),
        ("8", "Batch is ended with error", "Info", ["{0} is ended with error", "{0} : Batch ID"]),
    ],
)
