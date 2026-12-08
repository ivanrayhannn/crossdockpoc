"""UR (UISS-Batch, business level) XD02 Cross Dock Part Master Upload.
Source of truth: DR XD02_Batch_CrossDockPartMasterUpload rev 0.1 (FID) Zsi Zsi, 05-Nov-26); tables: final ERD 02-Dec-26; samples: web prototype seed.
Build: python3 engine.py xd02_doc.py <RC01 base.xlsx> UR_UISS_XD02_CrossDockPartMasterUpload_Batch.xlsx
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
    cv.shape("rect", lx, y + 4, gw, 34, ["Procurement user", "XD01 Part List [Upload]"], sz=650)
    cv.group(lx, y + 56, gw, [["Excel file (.xlsx)", "Part List template"]], "Upload file", kind="file", item_h=28)
    cv.line([(lx + gw / 2, y + 38), (lx + gw / 2, y + 56)])
    cv.shape("rect", mx, y + 60, mw, 40, ["XD02 Cross Dock Part", "Master Upload (batch)"], sz=650)
    cv.line([(lx + gw, y + 88), (mx, y + 88)])
    cv.group(rx, y, gw, [["Part Master", "(valid parts)"], ["Destination mapping", "(total Case/Day)"]], "NSP (check)",
             item_h=26)
    cv.line([(rx, y + 40), (mx + mw / 2, y + 40), (mx + mw / 2, y + 60)])
    cv.group(rx, y + 92, gw, [["Part Master", "Cross Dock (N+1)"], ["Part history"], ["Staging Kanban", "(waiting)"]],
             "NSP (result)", item_h=24)
    cv.line([(mx + mw, y + 80), (mx + mw + 8, y + 80), (mx + mw + 8, y + 136), (rx, y + 136)])
    cv.text(mx - 6, y + 104, mw + 12, 34, ["All rows OK: add / update all.", "Any error: nothing saved,",
                                            "errors in the log."], sz=600, align="ctr")
    return y + 200


# ---------------------------------------------------------------- tables and sample data
FILE_TABLE = [
    ("PART No", "text", "12", "No", "Key", "Part number; must be valid in the Part Master today"),
    ("PERIOD", "YYYYMM", "6", "No", "Key", "Next month (N+1), e.g. 202610 when the system month is 202609"),
    ("MIN MAD", "number", "Int", "No", "", "Minimum average monthly demand"),
    ("PCS/Case", "number", "Int", "No", "", "Pieces per case"),
    ("MAX Case/Day", "number", "Int", "No", "", "Max cases per day; not less than the Case/Day already mapped"),
    ("Part Status", "code", "1", "No", "", "0 Candidate / 1 Inactive / 2 Active"),
]
MASTER_TABLE = [
    ("PART_NO", "TBD", "TBD", "No", "PK", "Part number (existing NSP Part Master, not in the final ERD)"),
    ("PART_NAME", "TBD", "TBD", "No", "", "Part name, copied to the cross dock part"),
    ("VALID_FROM", "date", "-", "No", "", "Part valid from"),
    ("VALID_TO", "date", "-", "No", "", "Part valid to; the part must be valid today"),
]
FILE_COLS = spans((3, "No"), (11, "PART No"), (7, "PERIOD"), (7, "MIN MAD"), (7, "PCS/Case"), (8, "MAX Case/Day"),
                  (7, "Status"), (47, "Result"))
FILE_ROWS = [
    (1, "0400622GB0", "202610", "260", "8", "20", "0", "Exists for 202610: updated (Min MAD 250 to 260, Max 18 to 20)"),
    (2, "PART-009", "202610", "691", "5", "19", "2", "Not yet for 202610: added, name from the Part Master"),
    (3, "0400738HB0", "202610", "320", "24", "36", "0", "Exists, same values: saved again, no history row"),
]
ERR_COLS = spans((3, "No"), (26, "Row in the file"), (6, "Msg"), (62, "Log message (DR text)"))
ERR_ROWS = [
    (1, "File Part_List.xls (not .xlsx)", "3.b", "Error found : Invalid file format. Only .xlsx files are allowed"),
    (2, "0400801JB0, MIN MAD = 'abc'", "4.a", "Error checking basic validation for Part No0400801JB0, MIN MAD must be Int."),
    (3, "0400801JB0, PERIOD = 202609", "4.a", "Error checking basic validation for Part No0400801JB0, PERIOD must be "
                                              "202610. (to confirm)"),
    (4, "0400801JB0 twice in the file", "4.b", "Error duplication from Part No 0400801JB0"),
    (5, "PART-999 (not in Part Master)", "5.a", "Part No PART-999 not exist in table Part Master"),
    (6, "0401710TB0 (valid to 2026-06-30)", "5.a", "Part No 0401710TB0 not exist in table Part Master"),
    (7, "PART-014 with 30 Case/Day mapped, MAX = 25", "5.b", "Part No PART-014 Max Case/Day must more than total "
                                                              "CASE/DAY mapping destination (30)"),
]
RES_COLS = spans((3, "No"), (10, "Part No"), (6, "Period"), (24, "Part Name"), (6, "Min MAD"), (5, "Pcs"), (5, "Max"),
                 (6, "Total"), (5, "Status"), (5, "Sync"), (7, "Source"), (15, "Created / Changed By"))
RES_ROWS = [
    (1, "0400622GB0", "202610", "RELAY ASSY STARTER", "260", "8", "20", "160", "0", "0", "UPLOAD", "Changed: login user"),
    (2, "PART-009", "202610", "(name in Part Master)", "691", "5", "19", "95", "2", "0", "UPLOAD", "Created: login user"),
    (3, "0400738HB0", "202610", "PUMP ASSY WATER", "320", "24", "36", "864", "0", "0", "UPLOAD", "Changed: login user"),
]
HIST_COLS = spans((3, "No"), (10, "Part No"), (6, "Period"), (6, "Event"), (6, "Source"), (14, "Upload ID"),
                  (13, "Field"), (9, "Old"), (9, "New"), (21, "Created By"))
HIST_ROWS = [
    (1, "0400622GB0", "202610", "Edit", "Upload", "Process ID", "Min MAD", "250", "260", "Login user"),
    (2, "0400622GB0", "202610", "Edit", "Upload", "Process ID", "Max Case/Day", "18", "20", "Login user"),
    (3, "0400622GB0", "202610", "Edit", "Upload", "Process ID", "Total PCS/Day", "144", "160", "Login user"),
    (4, "PART-009", "202610", "Add", "Upload", "Process ID", "Min MAD", "(empty)", "691", "Login user"),
    (5, "PART-009", "202610", "Add", "Upload", "Process ID", "Part Status", "(empty)", "2 - Active", "Login user"),
]
KAN_COLS = spans((3, "No"), (10, "Part No"), (6, "Period"), (6, "Action"), (5, "Status"), (5, "Pcs"), (5, "Max"),
                 (7, "Allowance"), (6, "Op Type"), (7, "Source"), (5, "Sync"), (32, "Note"))
KAN_ROWS = [
    (1, "0400622GB0", "202610", "EDIT", "0", "8", "20", "160", "per rule", "UPLOAD", "0", "Updated part"),
    (2, "PART-009", "202610", "ADD", "2", "5", "19", "95", "per rule", "UPLOAD", "0", "New part"),
]

FILE_SRC = [(str(i), f) for i, f in enumerate(["PART No", "PERIOD", "MIN MAD", "PCS/Case", "MAX Case/Day", "Part Status"], 1)]
CONFIRM = [
    ("Q1", "Max Case/Day check", "DR condition 'Max Case/Day >= total mapped = error' is reversed against its own message "
                                 "'must more than total'. This UR: error when Max Case/Day < total mapped."),
    ("Q2", "Effective Start Date, Action", "In the DR template / validation list but not in the final ERD and not "
                                           "written anywhere. This UR drops them."),
    ("Q3", "Period", "DR: Period = N+1. Message for a wrong period not defined (prototype uses 4.a)."),
    ("Q4", "Part No length", "File check max 12; table column is 15."),
    ("Q5", "History", "One row per changed field; unchanged field = no row (prototype). DR does not say."),
    ("Q6", "Kanban operation type", "Same 1-5 rule as XD05, against the previous month."),
    ("Q7", "Status from the file", "The file may set 0 / 1 / 2 directly, also for a new part (XD01 screen: new part "
                                   "is always Candidate)."),
]

DOC = dict(
    header=dict(phase="UR", project="NCS", block="Transaction", function="XD02 - Cross Dock Part Master Upload",
                document="UISS-Batch", version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "",
                "Newly created (UR): business requirement from DR XD02 rev 0.1")],
    objective=[
        "- Let the Procurement user register or change many cross dock parts at once with an Excel file, instead of "
        "one by one on the XD01 Part List screen.",
        "- Runs when the user clicks [Upload] on XD01 Part Master Cross Dock - Part List.",
        "- The whole file is checked first. If one row is wrong, nothing is saved and every error is written in the "
        "log. If all rows are right, new parts are added and existing parts are updated for next month (N+1), with "
        "history and a Kanban row waiting for [Sync] to AP POLE.",
    ],
    opflow_title="Cross Dock Part Master Upload",
    opflow=opflow,
    inputs=[("Excel file Part List (.xlsx)", "Excel", "Refer to Data Map", "Uploaded by the user"),
            ("Part Master", "DB", "Part No, name, valid", "NSP"),
            ("Destination mapping", "DB", "Case/Day", "NSP, total per part")],
    outputs=[("Part Master Cross Dock", "DB", "Refer to Data Map", "Added / updated, period N+1"),
             ("Part history", "DB", "Field old / new", "Add / Edit, source Upload"),
             ("Staging Kanban (AP POLE)", "DB", "Refer to Data Map", "Waiting for XD07 [Sync]"),
             ("Batch log", "DB", "Log header / detail", "Errors per row")],
    trigger_intro="Cross Dock Part Master Upload batch is triggered by:",
    trigger=[("Screen", "XD01 Part List, button [Upload]"), ("User", "Procurement (login user)"),
             ("Parameter", "Uploaded file, Process ID")],
    notes=[
        "- All or nothing: one error rejects the whole file.",
        "- Status codes: 0 Candidate, 1 Inactive, 2 Active.",
        "- Max Case/Day check direction in the DR is reversed (to confirm, Q1).",
        "- Effective Start Date / Action of the DR template are dropped (to confirm, Q2).",
        "- Full list of open points: sheet Func Desc, section E.",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("h", "1. Start log"),
                                                ("t", "User clicks [Upload] and selects the file. The batch writes a "
                                                      "start record in the log."), ("m", "(Message No 1, 2)")]),
        dict(kind="proc", badge="3", label=["Read the Excel file"], inp=("User", [["Part List", ".xlsx"]], "file"),
             desc=[("h", "3. Read the file"),
                   ("t", "The file must be .xlsx. The previous upload data is cleared and the rows of the file "
                         "are loaded.")]),
        dict(kind="dec", label=["File", "OK?"], side="error",
             desc=[("t", "Not .xlsx or unreadable: stop, write the error, end as ERROR."), ("m", "(Message No 3.b)"),
                   ("t", "Else: continue."), ("m", "(Message No 3.a)")]),
        dict(kind="proc", badge="4", label=["Check mandatory, length,", "format, duplicates"],
             desc=[("h", "4. Basic validation"), ("m", "(Message No 4)"),
                   ("t", "a. Each field: filled, max length, number format, Period = next month. See Func Desc B.1."),
                   ("t", "b. The same Part No may appear only once in the file.")]),
        dict(kind="dec", label=["All rows", "valid?"], side="error",
             desc=[("t", "Any error: every failing row is logged, then stop and end as ERROR."),
                   ("m", "(Message No 4.a, 4.b)")]),
        dict(kind="proc", badge="5", label=["Check business rules"],
             inp=("NSP", [["Part Master"], ["Destination", "mapping"]]),
             desc=[("h", "5. Business validation"), ("m", "(Message No 5)"),
                   ("t", "a. Part No must exist and be valid today in the Part Master."),
                   ("t", "b. MAX Case/Day must not be less than the total Case/Day already mapped to the "
                         "destinations of the part (to confirm, Q1).")]),
        dict(kind="dec", label=["All rows", "valid?"], side="error",
             desc=[("t", "Any error: log every failing row, stop and end as ERROR."), ("m", "(Message No 5.a, 5.b)")]),
        dict(kind="proc", badge="6", label=["Add new / update existing", "parts (N+1)"],
             out=("NSP", [["Part Master", "Cross Dock"], ["Part history"], ["Staging Kanban"]]),
             desc=[("h", "6. Save"), ("m", "(Message No 6)"),
                   ("t", "Part + Period exists: update Min MAD, Pcs/Case, Max Case/Day, Total Pcs/Day, Status; "
                         "history Edit per changed field; Kanban row EDIT."),
                   ("t", "Else: add the part (name from Part Master, Sync Status 0, Last Source UPLOAD); history Add; "
                         "Kanban row ADD."),
                   ("t", "See sheet [Data Map].")]),
        dict(kind="dec", label=["Saved", "OK?"], side="error",
             desc=[("t", "Save error: stop, end as ERROR."), ("m", "(Message No 6.b)"),
                   ("t", "Else: write 'successfully saved'."), ("m", "(Message No 6.a)")]),
        dict(kind="end", label="End", desc=[("h", "7. End log as SUCCESS"),
                                            ("t", "Status SUCCESS; XD01 shows the new values."), ("m", "(Message No 7)")]),
        dict(kind="jstart", label="E"),
        dict(kind="end", label="End", desc=[("h", "8. End log as ERROR"),
                                            ("t", "Status ERROR; nothing of the file is saved. The user reads the "
                                                  "errors, fixes the file and uploads again."), ("m", "(Message No 8)")]),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", spans((4, "No"), (20, "Rule"), (73, "Description")), [
            ("BR1", "Who / when", "Procurement user, button [Upload] on XD01 Part Master Cross Dock - Part List."),
            ("BR2", "File", "Excel .xlsx with the Part List template columns (B.1). Other file types are rejected (3.b)."),
            ("BR3", "Field checks", "Mandatory, length and format per column (B.1). Every failing field is logged "
                                    "(4.a)."),
            ("BR4", "Duplicate", "A Part No may appear only once in the file (4.b)."),
            ("BR5", "Period", "Rows are for next month (N+1)."),
            ("BR6", "Part Master", "Part No must exist in the Part Master and be valid today (valid from / to) (5.a)."),
            ("BR7", "Max Case/Day", "Must not be less than the total Case/Day already mapped to the part's "
                                    "destinations (5.b) (Q1)."),
            ("BR8", "All or nothing", "If any row fails, nothing is saved and the batch ends as ERROR."),
            ("BR9", "Update", "Part + Period exists: Min MAD, Pcs/Case, Max Case/Day, Total Pcs/Day (= Pcs/Case x Max "
                              "Case/Day), Status and Last Upload ID are overwritten. Changed By = login user."),
            ("BR10", "Add", "Part + Period not found: new row, name from the Part Master, Sync Status 0 (No Sync), "
                            "Last Source UPLOAD. Created By = login user."),
            ("BR11", "History", "Add: one row per field. Edit: one row per changed field (old / new). Source Upload, "
                                "Upload ID = Process ID."),
            ("BR12", "Staging for [Sync]", "One Kanban row per saved part (ADD for new, EDIT for update), Sync Status 0, "
                                           "sent later by XD07 [Sync] to AP POLE."),
        ]),
        ("sec", "B. Tables"),
        ("bold", "B.1 Upload file - Part List template (sheet 1, row 1 = header)"),
        ("grid", spans((3, "No"), (16, "Column"), (8, "Type"), (5, "Length"), (5, "Mandatory"), (4, "Key"),
                       (56, "Meaning / check")), table_rows(FILE_TABLE)),
        ("bold", "B.2 Part Master (TB_M_PART_MASTER) - read only, existing NSP table"),
        ("grid", TABLE_COLS, table_rows(MASTER_TABLE)),
        ("bold", "B.3 Part Master Cross Dock (TB_M_PART_CANDIDATE) - written"),
        ("grid", TABLE_COLS, table_rows(T_PART_CANDIDATE)),
        ("bold", "B.4 Destination mapping (TB_M_PART_CANDIDATE_DEST) - read: total Case/Day per part (columns in XD03)"),
        ("bold", "B.5 Part history (TB_H_PART_CANDIDATE) - written"),
        ("grid", TABLE_COLS, table_rows(T_HIST)),
        ("bold", "B.6 Staging Kanban for AP POLE (TB_H_STG_APPOLE_KANBAN) - written"),
        ("grid", TABLE_COLS, table_rows(T_KANBAN)),
        ("italic", "Type and length: final ERD. Nullable: DR Design_DB; staging (proposed). The upload temp table "
                   "(TB_T_PART_CANDIDATE) only holds the file rows during the run."),
        ("sec", "C. Sample data (web prototype, system month 202609, next month 202610)"),
        ("bold", "C.1 Valid file: all rows saved"),
        ("grid", FILE_COLS, FILE_ROWS),
        ("bold", "C.2 Rows with errors: any one of them rejects the whole file"),
        ("grid", ERR_COLS, ERR_ROWS),
        ("bold", "C.3 Part Master Cross Dock after the valid file"),
        ("grid", RES_COLS, RES_ROWS),
        ("bold", "C.4 Part history written (extract)"),
        ("grid", HIST_COLS, HIST_ROWS),
        ("bold", "C.5 Staging Kanban written"),
        ("grid", KAN_COLS, KAN_ROWS),
        ("sec", "D. Acceptance criteria (UAT)"),
        ("grid", spans((4, "No"), (34, "Scenario"), (59, "Expected result")), [
            ("T1", "Valid file with new and existing parts", "New parts added, existing updated, history and Kanban rows "
                                                             "written; status SUCCESS."),
            ("T2", "File is .xls / .csv", "Rejected with 3.b; nothing saved."),
            ("T3", "Empty MIN MAD or text in PCS/Case", "4.a per failing field; nothing saved."),
            ("T4", "Same Part No twice", "4.b; nothing saved."),
            ("T5", "Part not in Part Master or expired", "5.a; nothing saved."),
            ("T6", "MAX Case/Day below the mapped total", "5.b; nothing saved."),
            ("T7", "One bad row among 100 good rows", "Nothing saved; the log lists the bad row only."),
        ]),
        ("sec", "E. Points to confirm (DR conflicts)"),
        ("grid", spans((4, "No"), (20, "Topic"), (73, "Point")), CONFIRM),
    ],
    data_map=[
        dict(title="1. Add a new part", src="Upload file (Part List)", dst="Part Master Cross Dock", op="Insert",
             desc="Part + Period not found", keys=[("Part No", "Not for period")], src_fields=FILE_SRC,
             dest=[("1", "Part No", "Copied from the file"), ("2", "Period", "Copied (N+1)"),
                   ("-", "Part Name", "From the Part Master"), ("3", "Min MAD", "Copied"), ("4", "Pcs/Case", "Copied"),
                   ("5", "Max Case/Day", "Copied"), ("-", "Total Pcs/Day", "Pcs/Case x Max Case/Day"),
                   ("6", "Part Status", "Copied"), ("-", "Sync Status", "0 (No Sync)"), ("-", "Last Source", "UPLOAD"),
                   ("-", "Last Upload ID", "Process ID of this upload"), ("-", "Created By", "User who clicked [Upload]"),
                   ("-", "Created Date", "Today")]),
        dict(title="2. Update an existing part", src="Upload file (Part List)", dst="Part Master Cross Dock",
             op="Update", desc="Part + Period found", keys=[("Part No", "Exists for period")], src_fields=FILE_SRC,
             dest=[("3", "Min MAD", "Copied"), ("4", "Pcs/Case", "Copied"), ("5", "Max Case/Day", "Copied"),
                   ("-", "Total Pcs/Day", "Pcs/Case x Max Case/Day"), ("6", "Part Status", "Copied"),
                   ("-", "Last Upload ID", "Process ID of this upload"), ("-", "Changed By", "User who clicked [Upload]"),
                   ("-", "Changed Date", "Today")],
             dkeys=[("Part No", "File value"), ("Period", "File value")]),
        dict(title="3. Part history", src="Upload file + current part", dst="Part history", op="Insert",
             desc="Add: all fields; Edit: changed fields", keys=[], src_fields=FILE_SRC,
             dest=[("1", "Part No", "Copied"), ("2", "Period", "Copied"), ("-", "Event Type", "Add / Edit"),
                   ("-", "Source", "Upload"), ("-", "Upload ID", "Process ID"), ("-", "Field Name", "Changed field"),
                   ("-", "Old Value", "Value before (empty for Add)"), ("3-6", "New Value", "Value from the file"),
                   ("-", "Created By", "User who clicked [Upload]"), ("-", "Created Date", "Today")]),
        dict(title="4. Staging Kanban (AP POLE)", src="Upload file + current part", dst="Staging Kanban", op="Insert",
             desc="One row per saved part", keys=[], src_fields=FILE_SRC,
             dest=[("2", "Period", "Copied"), ("-", "Action", "ADD (new) / EDIT (update)"), ("6", "Part Status", "Copied"),
                   ("-", "Operator ID", "P6"), ("1", "Part No", "Copied"), ("-", "Part Name", "From the Part Master"),
                   ("4", "Shipping Box Qty", "Pcs/Case"), ("5", "Max Shipping Box Qty", "Max Case/Day"),
                   ("-", "Max Allowance Qty", "Pcs/Case x Max Case/Day"), ("-", "Operation Type", "1-5 vs previous month"),
                   ("-", "Source", "UPLOAD"), ("-", "Sync Status", "0 (waiting)"),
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
         ["Error checking basic validation for Part No{1}, {2} must {3}.", "{1}: Part No", "{2}: Field Name",
          "{3}: Data type or mandatory checking"]),
        ("4.b", "Duplicate Part No in the file", "Error", ["Error duplication from Part No {0}", "{0}: Part No"]),
        ("5", "Business validation", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Business Validation"]),
        ("5.a", "Part not in Part Master", "Error", ["Part No {0} not exist in table Part Master", "{0}: PART_NO"]),
        ("5.b", "Max Case/Day below mapped total", "Error",
         ["Part No {0} Max Case/Day must more than total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM "
          "TB_M_PART_CANDIDATE_DEST)'", "{0}: PART_NO"]),
        ("6", "Save parts", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert or Update into permanet tabel"]),
        ("6.a", "Saved successfully", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Succesfully Insert or Update into permanet tabel"]),
        ("6.b", "Save failed", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Error Insert or Update into permanet tabel"]),
        ("7", "Batch is ended with success", "Info", ["{0} is ended with success", "{0} : Batch ID"]),
        ("8", "Batch is ended with error", "Info", ["{0} is ended with error", "{0} : Batch ID"]),
    ],
)
