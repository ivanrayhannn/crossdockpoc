"""UR (UISS-Batch, business level) XD04 Actual Demand Summary Sync.
Source of truth: DR XD04_UISS_Batch_ActualDemandSummarySync rev 0.1 (FID) Zsi Zsi, 09-Nov-26); tables: final ERD 02-Dec-26; samples: web prototype seed.
Build: python3 engine.py xd04_doc.py <RC01 base.xlsx> UR_UISS_XD04_ActualDemandSummarySync_Batch.xlsx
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

patch_engine("User : Check the log, run the batch again")


# ---------------------------------------------------------------- operation flow (Gen Desc)
def opflow(cv, X0, Y0, W):
    gw = int(W * 0.30)
    lx, rx = X0 + 8, X0 + W - gw - 8
    mx, mw = lx + gw + 22, rx - (lx + gw) - 44
    y = Y0 + 12
    cv.group(lx, y, gw, [["Actual Demand", "Summary"], ["System master", "(last run time)"]], "GTOPAS (Surrounding DB)",
             item_h=28)
    cv.shape("rect", mx, y + 26, mw, 36, ["XD04 Actual Demand", "Summary Sync (batch)"], sz=700)
    cv.group(rx, y + 14, gw, [["Actual Demand", "Summary"]], "NSP", item_h=28)
    cv.line([(lx + gw, y + 44), (mx, y + 44)])
    cv.line([(mx + mw, y + 44), (rx, y + 44)])
    cv.text(mx, y + 4, mw, 18, ["Scheduler DAILY (time TBD)"], sz=600, align="ctr")
    cv.text(mx, y + 64, mw, 30, ["Only rows created after", "the last run; add new /", "update existing"], sz=600,
            align="ctr")
    cv.line([(mx + mw / 2, y + 96), (mx + mw / 2, y + 108), (lx + gw / 2, y + 108), (lx + gw / 2, y + 82)])
    cv.text(lx + gw / 2 + 4, y + 108, mx + mw / 2 - lx - gw / 2 - 8, 12, ["Save run start time"], sz=600, align="ctr")
    y2 = y + 128
    cv.shape("rect", rx - 6, y2, gw + 12, 30, ["Used by: XD05 DAD Volume", "Calculation (monthly)"], sz=600,
             dashed=True)
    cv.line([(rx + gw / 2, y + 72), (rx + gw / 2, y2)])
    return y2 + 42


# ---------------------------------------------------------------- sample data (web prototype seed, run 11-Sep-26)
ADS_SAMPLE_COLS = spans((3, "No"), (6, "Buyer"), (3, "PD"), (4, "Grp"), (7, "Month"), (10, "Part No"), (8, "MAD"),
                        (6, "DAD"), (16, "Created in GTOPAS"), (34, "What the batch does"))
ADS_ROWS = [
    (1, "97182", "64", "N", "202606", "04000081B0", "1321.92", "66.10", "2026-06-30 02:32",
     "Skipped: created before the last run (already in NSP)"),
    (2, "97182", "64", "N", "202607", "04000081B0", "1418.31", "70.92", "2026-08-31 02:40",
     "Corrected in GTOPAS: key exists in NSP, MAD 1276.48 is updated to 1418.31"),
    (3, "97182", "64", "N", "202608", "04000081B0", "1349.46", "67.47", "2026-08-31 02:32", "New: added to NSP"),
    (4, "97182", "64", "S", "202608", "04000081B0", "238.14", "11.91", "2026-08-31 02:32",
     "New: added (order type group S)"),
    (5, "97182", "64", "N", "202609", "04000081B0", "1377.00", "68.85", "2026-09-10 02:32", "New: added to NSP"),
]
WM_COLS = spans((3, "No"), (12, "Category"), (24, "Sub Category"), (6, "CD"), (24, "Value"), (28, "When"))
WM_ROWS = [
    (1, "RUNNING_DT", "ACT_DEMAND_RUNNING_DT", "XD04", "01-AUG-26 05:00:15 AM", "Before the run (last run time)"),
    (2, "RUNNING_DT", "ACT_DEMAND_RUNNING_DT", "XD04", "11-SEP-26 05:00:00 AM", "After a successful run (run start)"),
]
WM_TABLE = [
    ("CATEGORY", "TBD", "TBD", "No", "PK", "'RUNNING_DT'"),
    ("SUB_CATEGORY", "TBD", "TBD", "No", "PK", "'ACT_DEMAND_RUNNING_DT' (to confirm, see note)"),
    ("CD", "TBD", "TBD", "No", "PK", "'XD04'"),
    ("VALUE", "TBD", "TBD", "Yes", "", "Start time of the last successful run, e.g. 08-NOV-26 05:00:15 AM"),
    ("REMARK", "TBD", "TBD", "Yes", "", "'NSP LOCAL SYSTEM'"),
    ("STATUS", "TBD", "TBD", "Yes", "", "'Y'"),
]

KEY_FIELDS = ["Buyer Code", "PD Code", "Order Type Group", "Demand Month", "Part No"]
VAL_FIELDS = ["MAD", "DAD", "N01 Qty .. N06 Qty", "Num of Old Part No", "Num of Working Day 6M", "EM/MS Flag"]
SRC_FIELDS = [(str(i), f) for i, f in enumerate(KEY_FIELDS + VAL_FIELDS + ["Created Date"], 1)]

DOC = dict(
    header=dict(phase="UR", project="NCS", block="Transaction", function="XD04 - Actual Demand Summary Sync",
                document="UISS-Batch", version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "",
                "Newly created (UR): business requirement from DR XD04 rev 0.1")],
    objective=[
        "- Bring the actual demand summary (MAD per part, destination, order type group and month) from GTOPAS "
        "(Surrounding DB) into NSP, so that XD05 can calculate the cross dock part status inside NSP.",
        "- Only rows created in GTOPAS after the last run are taken. A new key is added, an existing key is updated "
        "with the new demand values.",
        "- After a successful copy the batch saves its start time as the new 'last run time'.",
    ],
    opflow_title="Actual Demand Summary Sync",
    opflow=opflow,
    inputs=[("Actual demand summary (GTOPAS)", "DB", "Refer to Data Map", "Surrounding DB, rows after last run"),
            ("System master - last run time", "DB", "RUNNING_DT / XD04", "Surrounding DB (to confirm)")],
    outputs=[("Actual demand summary in NSP", "DB", "Refer to Data Map", "NSP, add new / update existing"),
             ("System master - last run time", "DB", "VALUE", "Set to the run start time"),
             ("Batch log", "DB", "Log header / detail", "Start, steps, end status")],
    trigger_intro="Actual Demand Summary Sync batch is triggered by:",
    trigger=[("Scheduler", "DAILY, timing TBD (to confirm)"), ("Process ID", "Given by the scheduler"),
             ("Username", "ActDemand.Sync")],
    notes=[
        "- GTOPAS creates the demand rows once a month (month end). With a daily run most days find no new row and "
        "end as ERROR (message 3.b). Daily or monthly? (to confirm)",
        "- 'Last run time' key: DR flow says ACTUAL_DEMAND_RUNNING_DT, DR data map ACT_DEMAND_RUNNING_DT (to confirm).",
        "- The last run time is kept in the system master of the Surrounding DB; NSP writes into it (to confirm).",
        "- DR objective says 'replace data'; the DR flow adds / updates per key. This UR follows the flow (to confirm).",
        "- No automatic retry in the DR; XD05 does not wait for XD04 (to confirm).",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("h", "1. Start log"),
                                                ("t", "The batch starts and writes a start record in the batch log."),
                                                ("m", "(Message No 1, 2)")]),
        dict(kind="proc", badge="2", label=["Read new demand rows", "from GTOPAS"],
             inp=("Surrounding DB", [["Actual Demand", "Summary"], ["System master", "(last run time)"]]),
             desc=[("h", "2. Read new actual demand rows"),
                   ("t", "The batch reads the last run time (system master RUNNING_DT / XD04)."),
                   ("t", "It takes the GTOPAS demand rows whose created date is later than the last run time.")]),
        dict(kind="dec", label=["New rows", "found?"], side="error",
             desc=[("t", "No new row: stop, write an error in the log and end as ERROR."), ("m", "(Message No 3.b)"),
                   ("t", "Else: write 'data exist' and continue."), ("m", "(Message No 3.a)")]),
        dict(kind="proc", badge="3", label=["Add new / update existing", "demand rows in NSP"],
             out=("NSP", [["Actual Demand", "Summary"]]),
             desc=[("h", "3. Save into the NSP actual demand summary"), ("m", "(Message No 4)"),
                   ("t", "Key: Buyer Code + PD Code + Order Type Group + Demand Month + Part No."),
                   ("t", "- Key not in NSP: add the row (created by ActDemand.Sync, today)."),
                   ("t", "- Key in NSP: overwrite MAD, DAD, N01..N06 Qty, old part no, working days, EM/MS flag "
                         "(changed by ActDemand.Sync, today)."),
                   ("t", "See sheet [Data Map].")]),
        dict(kind="dec", label=["Saved", "OK?"], side="error",
             desc=[("t", "Save error: stop, write the system error in the log, end as ERROR. The last run time is "
                         "not changed, so the next run reads the same rows again."), ("m", "(Message No 4.b)"),
                   ("t", "Else: write 'successfully saved'."), ("m", "(Message No 4.a)")]),
        dict(kind="proc", badge="4", label=["Save run start time as", "new last run time"],
             out=("Surrounding DB", [["System master", "(last run time)"]]),
             desc=[("h", "4. Update the last run time"),
                   ("t", "System master RUNNING_DT / XD04: VALUE = the time this run started reading GTOPAS.")]),
        dict(kind="end", label="End", desc=[("h", "5. End log as SUCCESS"),
                                            ("t", "Write the end message and set the batch log status to SUCCESS."),
                                            ("m", "(Message No 5)")]),
        dict(kind="jstart", label="E"),
        dict(kind="end", label="End", desc=[("h", "6. End log as ERROR"),
                                            ("t", "Write the end message and set the batch log status to ERROR."),
                                            ("t", "No automatic retry in the DR (to confirm)."), ("m", "(Message No 6)")]),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", spans((4, "No"), (22, "Rule"), (71, "Description")), [
            ("BR1", "Source", "Actual demand summary of GTOPAS in the Surrounding DB. One row = MAD / DAD of one part for "
                              "one destination (buyer + PD), one order type group (N / S) and one demand month."),
            ("BR2", "Only new rows", "Rows with Created Date later than the last run time (system master RUNNING_DT / "
                                     "XD04) are read. Older rows are not read again."),
            ("BR3", "No new row", "If no row is newer than the last run time, the batch ends as ERROR (message 3.b)."),
            ("BR4", "Key", "Buyer Code + PD Code + Order Type Group + Demand Month + Part No."),
            ("BR5", "New key", "Added in NSP with all GTOPAS values. Created By = ActDemand.Sync, Created Date = run time."),
            ("BR6", "Existing key", "Demand values are overwritten (MAD, DAD, N01..N06 Qty, Num of Old Part No, Num of "
                                    "Working Day 6M, EM/MS Flag). Changed By = ActDemand.Sync, Changed Date = run time."),
            ("BR7", "Last run time", "After a successful save, VALUE = start time of this run. On error it is not "
                                     "changed. Rows created in GTOPAS during the run may be skipped (to confirm)."),
            ("BR8", "Nothing deleted", "Rows are never deleted in NSP."),
        ]),
        ("sec", "B. Tables"),
        ("bold", "B.1 Actual demand summary in NSP (TB_R_ACTUAL_DEMAND_SUMMARY) - the GTOPAS table has the same columns"),
        ("grid", TABLE_COLS, table_rows(T_ADS)),
        ("italic", "Type and length: final ERD (the DR has PART_NO 20, MAD / DAD NUMBER(8,2), CREATE_* / UPDATE_* "
                   "names). Two ERD columns added by the drawing tool (TB_R_PART_MAD_RESULT...) are not used."),
        ("bold", "B.2 System master - last run time (TB_M_SYSTEM, Surrounding DB; not in the final ERD)"),
        ("grid", TABLE_COLS, table_rows(WM_TABLE)),
        ("sec", "C. Sample data"),
        ("bold", "C.1 GTOPAS demand rows of part 04000081B0, destination 9718264 (last run time 01-AUG-26 05:00:15 AM)"),
        ("grid", ADS_SAMPLE_COLS, ADS_ROWS),
        ("bold", "C.2 System master - last run time before / after the run"),
        ("grid", WM_COLS, WM_ROWS),
        ("italic", "Rows 2 to 5 are written to NSP with Created / Changed By = ActDemand.Sync. A run on 12-Sep with "
                   "no new GTOPAS row ends as ERROR (3.b) and keeps 11-SEP-26 05:00:00 AM."),
        ("sec", "D. Acceptance criteria (UAT)"),
        ("grid", spans((4, "No"), (34, "Scenario"), (59, "Expected result")), [
            ("T1", "GTOPAS has new month-end rows", "Rows are added in NSP; last run time = run start; status SUCCESS."),
            ("T2", "GTOPAS re-created a row of an existing key", "NSP row is updated with the new MAD / DAD; "
                                                                 "Changed By ActDemand.Sync."),
            ("T3", "Row created before the last run time", "Row is not read; NSP unchanged."),
            ("T4", "No new row since the last run", "Batch ends as ERROR with message 3.b; last run time unchanged."),
            ("T5", "Save error", "Batch ends as ERROR (4.b); last run time unchanged; next run reads the rows again."),
        ]),
    ],
    data_map=[
        dict(title="1. Add a new demand row", src="GTOPAS actual demand summary (Surrounding DB)",
             dst="Actual demand summary in NSP", op="Insert", desc="Key not yet in NSP",
             keys=[("Created Date", "> last run time")], src_fields=SRC_FIELDS,
             dest=[(str(i), f, "Copied from GTOPAS") for i, f in enumerate(KEY_FIELDS + VAL_FIELDS, 1)]
             + [("-", "Created By", "ActDemand.Sync (batch user)"), ("-", "Created Date", "Date and time of the run"),
                ("-", "Changed By", "Empty"), ("-", "Changed Date", "Empty")]),
        dict(title="2. Update an existing demand row", src="GTOPAS actual demand summary (Surrounding DB)",
             dst="Actual demand summary in NSP", op="Update", desc="Key already in NSP",
             keys=[("Created Date", "> last run time")], src_fields=SRC_FIELDS,
             dest=[(str(i), f, "Overwritten with the GTOPAS value") for i, f in enumerate(VAL_FIELDS, 6)]
             + [("-", "Changed By", "ActDemand.Sync (batch user)"), ("-", "Changed Date", "Date and time of the run")],
             dkeys=[(f, "Same value") for f in KEY_FIELDS]),
        dict(title="3. Save the last run time", src="-", dst="System master (Surrounding DB)", op="Update",
             desc="After a successful save", keys=[], src_fields=[],
             dest=[("-", "Value", "Date and time this run started reading GTOPAS"),
                   ("", "", "Row: Category RUNNING_DT, Sub Category ACT_DEMAND_RUNNING_DT, CD XD04")],
             dkeys=[("CD", "XD04")]),
    ],
    logs=[
        ("1", "Start log", "Info", ["{0} is started.", "{0} : Function name"]),
        ("2", "Read new demand rows from GTOPAS", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert data into table temp"]),
        ("3.a", "New rows found", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Data exist from surrounidng"]),
        ("3.b", "No new row since the last run", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Data not exist from surrounding"]),
        ("4", "Save into NSP actual demand summary", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert or Update into permanet tabel"]),
        ("4.a", "Saved successfully", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Succesfully Insert or Update into permanet tabel"]),
        ("4.b", "Save failed", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Error Insert or Update into permanet tabel"]),
        ("5", "Batch is ended with success", "Info", ["{0} is ended with success", "{0} : Batch ID"]),
        ("6", "Batch is ended with error", "Info", ["{0} is ended with error", "{0} : Batch ID"]),
    ],
)
