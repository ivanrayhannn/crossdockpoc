"""UR (UISS-Batch, business level) XD05 DAD Volume Calculation.
Source of truth: DR XD05_UISS_Batch_DADVolumeCalculation rev 0.1 (FID) Zsi Zsi, 10-Nov-26); tables: final ERD 02-Dec-26; samples: web prototype seed.
Build: python3 engine.py xd05_doc.py <RC01 base.xlsx> UR_UISS_XD05_DADVolumeCalculation_Batch.xlsx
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

patch_engine("User : Check the log, fix the data, run the batch again")


# ---------------------------------------------------------------- operation flow (Gen Desc)
def opflow(cv, X0, Y0, W):
    gw = int(W * 0.30)
    lx, rx = X0 + 6, X0 + W - gw - 6
    mx, mw = lx + gw + 18, rx - (lx + gw) - 36
    y = Y0 + 10
    cv.group(lx, y, gw, [["Part Master Cross Dock", "(run month N)"], ["Actual Demand", "Summary (from XD04)"],
                         ["System master", "DAD_CALCULATION"]], "NSP (input)", item_h=26)
    cv.shape("rect", mx, y + 20, mw, 34, ["1. Part status", "Avg MAD vs Min MAD"], sz=650)
    cv.shape("rect", mx, y + 70, mw, 34, ["2. Split Max Case/Day", "per destination"], sz=650)
    cv.line([(mx + mw / 2, y + 54), (mx + mw / 2, y + 70)])
    cv.text(mx - 4, y + 2, mw + 8, 14, ["Scheduler monthly / XD01 [Calc DAD]"], sz=550, align="ctr")
    cv.group(rx, y, gw, [["MAD result", "(run month)"], ["Part Master (N+1)", "+ history"]], "NSP (output 1)", item_h=26)
    cv.group(rx, y + 84, gw, [["Destination mapping", "(N+1)"], ["Staging Kanban / Export", "/ GTOPAS (waiting)"]],
             "NSP (output 2)", item_h=26)
    cv.line([(lx + gw, y + 37), (mx, y + 37)])
    cv.line([(lx + gw, y + 87), (mx, y + 87)])
    cv.line([(mx + mw, y + 37), (rx, y + 37)])
    cv.line([(mx + mw, y + 87), (mx + mw + 8, y + 87), (mx + mw + 8, y + 127), (rx, y + 127)])
    y2 = y + 168
    cv.shape("rect", rx - 6, y2, gw + 12, 30, ["Sent later by XD07 (AP POLE)", "and XD06 (GTOPAS) [Sync]"], sz=600,
             dashed=True)
    cv.line([(rx + gw / 2, y + 160), (rx + gw / 2, y2)])
    return y2 + 42


# ---------------------------------------------------------------- sample data
SYS_COLS = spans((3, "No"), (16, "System Type"), (18, "System Code"), (12, "Value"), (12, "Remark"), (36, "Meaning"))
SYS_ROWS = [
    (1, "DAD_CALCULATION", "PERIOD_ACT_DEMAND", "6", "month", "Number of demand months for the average"),
    (2, "DAD_CALCULATION", "ORDER_TYPE", "N;S;", "order_type", "Order type groups that are summed (N and S)"),
]
STATUS_COLS = spans((3, "No"), (10, "Part No"), (6, "Period"), (7, "Min MAD"), (8, "Avg MAD"), (9, "Old status"),
                    (9, "New status"), (45, "Case"))
STATUS_ROWS = [
    (1, "04000081B0", "202609", "600", "810.00", "2 Active", "2 Active", "Avg >= Min: stays Active; N+1 row added"),
    (2, "04009111B0", "202609", "395", "244.90", "2 Active", "1 Inactive", "Avg < Min: becomes Inactive"),
    (3, "04003082BZ", "202609", "308", "344.96", "1 Inactive", "2 Active", "Avg >= Min: becomes Active again"),
    (4, "0400207CB0", "202609", "180", "190.80", "0 Candidate", "2 Active", "Candidate with enough demand: Active"),
    (5, "0400111AB0", "202609", "300", "135.00", "0 Candidate", "1 Inactive",
     "Candidate with too little demand: Inactive (to confirm)"),
    (6, "0400622GB0", "202610", "250", "-", "0 Candidate", "-", "Registered only for N+1: not calculated in this run"),
]
SIM_COLS = spans((3, "No"), (10, "Part No"), (10, "Destination"), (10, "MAD 6 months"), (9, "Share %"),
                 (11, "Case/Day"), (10, "Pcs/Day"), (34, "Note"))
SIM_ROWS = [
    (1, "04000081B0", "9715310", "13.34", "4.90", "1.22", "12.2", "Only S rows 202609-202611"),
    (2, "04000081B0", "9722D10", "3.50", "1.29", "0.32", "3.2", "Small demand, still gets a row"),
    (3, "04000081B0", "9811110", "255.50", "93.82", "23.45", "234.5", "Main destination"),
    ("", "Total", "", "272.34", "100.00", "25.00", "250.0", "Same as Max Case/Day 25 (Pcs/Case 10)"),
]
RES_COLS = spans((3, "No"), (10, "Part No"), (6, "Period"), (7, "From"), (7, "To"), (5, "Months"), (8, "Total MAD"),
                 (8, "Avg MAD"), (7, "Min MAD"), (7, "Old"), (7, "New"), (22, "Note"))
RES_ROWS = [(1, "04000081B0", "202611", "202605", "202611", "6", "272.34", "45.39", "40", "2", "2",
             "Avg = 272.34 / 6 (DR Simulation)")]
STG_COLS = spans((3, "No"), (8, "Table"), (6, "Period"), (5, "Action"), (12, "Part No"), (10, "Destination"),
                 (53, "Values"))
STG_ROWS = [
    (1, "Kanban", "202610", "ADD", "04000081B0", "-", "Status 2, Operator P6, Pcs/Case 30, Max Case/Day 20, Max "
                                                     "Allowance 600, Operation Type 2 (higher than 202608: 357), Sync 0"),
    (2, "Export", "202610", "ADD", "04000-081B0", "97182 / 64", "Order Type **, Transport 2, Max Shipping Box 20 "
                                                               "(Case/Day), Sync 0"),
    (3, "GTOPAS", "202609", "ADD", "04000-081B0", "9718264", "Depot 01, Maker A, Dom/Os 2, TOPAS Order Type 3, "
                                                            "Transport 2, Sync 0"),
]
SYSTEM_TABLE = [
    ("SYSTEM_TYPE", "TBD", "TBD", "No", "PK", "'DAD_CALCULATION'"),
    ("SYSTEM_CD", "TBD", "TBD", "No", "PK", "PERIOD_ACT_DEMAND / ORDER_TYPE"),
    ("SYSTEM_VALUE", "TBD", "TBD", "No", "", "6 / 'N;S;'"),
    ("REMARK", "TBD", "TBD", "Yes", "", "Free text"),
]
ADS_USED = T_ADS[:6] + [("(other columns)", "-", "-", "-", "", "Not used by XD05, see XD04")]

PART_SRC = [(str(i), f) for i, f in enumerate(
    ["Part No", "Part Name", "Min MAD", "Pcs/Case", "Max Case/Day", "Total Pcs/Day", "Period", "Part Status",
     "Sync Status"], 1)]
ADS_SRC = [("10", "Buyer Code"), ("11", "PD Code"), ("12", "Order Type Group"), ("13", "Demand Month"),
           ("14", "MAD")]
CONFIRM = [
    ("Q1", "Average MAD", "DR formula = average of the demand rows; DR Simulation = Total MAD / 6 months. This UR "
                          "shows the Simulation. Which one?"),
    ("Q2", "Demand months", "From = run month - 6, To = run month: 7 months incl. the running month, but 'months' = 6."),
    ("Q3", "Parts calculated", "All statuses of the run month (Candidate, Inactive, Active). A Candidate can become "
                               "Inactive directly. Only Active? (message 3.a says 'active')"),
    ("Q4", "Rounding", "Case/Day and Pcs/Day are integers in the tables; the DR gives no rounding rule (Simulation: "
                       "1.225 / 0.3 / 24 cases). Rule for remainder and minimum 1 case?"),
    ("Q5", "Inactive parts", "Destination rows and ADD staging rows are also written for parts that become Inactive; "
                             "no DELETE rows are written for removed destinations."),
    ("Q6", "Periods", "Result = N; part / history / mapping / Kanban / Export = N+1; GTOPAS = N; the existing "
                      "mapping deleted first is the one of N (would remove current D/S changes)."),
    ("Q7", "Destination check", "Destination master is listed as input but not checked; unknown destination codes "
                                "are written."),
    ("Q8", "Export value", "DR fills Max Shipping Box with the part name; this UR uses the destination Case/Day."),
    ("Q9", "Batch user", "DADCalc on result / part / history / mapping; logged-in user on staging rows."),
    ("Q10", "Re-run in the same month", "Result and history keys allow one row per part and month; a re-run rule is "
                                        "not given."),
    ("Q11", "Message numbers", "The DR uses 4 / 4.a / 4.b twice (part step and destination step); kept as in the DR."),
]

DOC = dict(
    header=dict(phase="UR", project="Cross Dock", block="Transaction", function="XD05 - DAD Volume Calculation",
                document="UISS-Batch", version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "",
                "Newly created (UR): business requirement from DR XD05 rev 0.1")],
    objective=[
        "- Once a month, decide from the actual demand which cross dock parts are Active and which are Inactive, "
        "and split each part's Max Case/Day over its destinations for the next month.",
        "- Step 1: average MAD of the last 6 months (order types N and S) is compared with the part's Min MAD: "
        "average >= Min MAD = Active (2), else Inactive (1). The result is kept, the part setting of the next month "
        "is created / updated and a history row is written.",
        "- Step 2: each destination gets a share of Max Case/Day equal to its share of the part's demand. The "
        "destination mapping of the next month is written, and rows waiting for XD06 / XD07 [Sync] are prepared.",
    ],
    opflow_title="DAD Volume Calculation",
    opflow=opflow,
    inputs=[("Part Master Cross Dock (run month)", "DB", "Refer to Data Map", "NSP, every part of the month"),
            ("Actual Demand Summary", "DB", "Refer to Data Map", "NSP, copied by XD04"),
            ("System master DAD_CALCULATION", "DB", "Months, order types", "NSP"),
            ("Destination mapping", "DB", "Existing rows", "NSP, replaced"),
            ("Destination master", "DB", "Destination code", "Listed, not checked (to confirm)")],
    outputs=[("MAD result", "DB", "Refer to Data Map", "One row per part, run month"),
             ("Part Master Cross Dock (N+1)", "DB", "Status, last source", "Added or updated"),
             ("Part history", "DB", "Status old / new", "Event CALC"),
             ("Destination mapping (N+1)", "DB", "Case/Day, Pcs/Day, %", "Per destination"),
             ("Staging Kanban / Export / GTOPAS", "DB", "Refer to Data Map", "Waiting for [Sync]"),
             ("Batch log", "DB", "Log header / detail", "Start, steps, end status")],
    trigger_intro="DAD Volume Calculation batch is triggered by:",
    trigger=[("Scheduler", "Every month, day TBD (to confirm)"), ("Screen", "XD01 [Calc DAD] (XD01 DR)"),
             ("Process ID", "Given by the scheduler"), ("Username", "DADCalc")],
    notes=[
        "- Status codes: 0 Candidate, 1 Inactive, 2 Active.",
        "- Average MAD: DR formula (average of rows) and DR Simulation (total / 6) differ (to confirm, Q1).",
        "- Rounding of Case/Day is not defined in the DR (to confirm, Q4).",
        "- XD05 does not check that XD04 has loaded the month (to confirm).",
        "- Full list of open points: sheet Func Desc, section E.",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("h", "1. Start log"),
                                                ("t", "The batch starts and writes a start record in the batch log."),
                                                ("m", "(Message No 1, 2)")]),
        dict(kind="proc", badge="2", label=["Get cross dock parts", "of the run month"],
             inp=("NSP", [["Part Master", "Cross Dock"]]),
             desc=[("h", "2. Get the cross dock parts"),
                   ("t", "All parts of the Part Master Cross Dock with Period = run month (system month), any status.")]),
        dict(kind="dec", label=["Parts", "found?"], side="error",
             desc=[("t", "No part: stop, write an error and end as ERROR."), ("m", "(Message No 3.b)"),
                   ("t", "Else: write 'data exist' and continue."), ("m", "(Message No 3.a)")]),
        dict(kind="proc", badge="3", label=["Calculate part status", "(Avg MAD vs Min MAD)"],
             inp=("NSP", [["Actual Demand", "Summary"], ["System master", "DAD_CALCULATION"]]),
             out=("NSP", [["MAD result"], ["Part Master (N+1)"], ["Part history"]]),
             keep_next=1,
             desc=[("h", "3. Calculate the part status"), ("m", "(Message No 4)"),
                   ("t", "Per part: sum the MAD of the last 6 months (system master PERIOD_ACT_DEMAND) for order "
                         "type groups N and S (system master ORDER_TYPE)."),
                   ("t", "Average MAD >= Min MAD: Active (2). Else: Inactive (1)."),
                   ("t", "Write the MAD result (run month), add or update the part setting of next month (status, "
                         "last source CALC) and write a history row (old / new status)."),
                   ("t", "See sheet [Data Map] 1-3.")]),
        dict(kind="dec", label=["Calculated", "OK?"], side="error",
             desc=[("t", "Calculation error: stop, write the error, end as ERROR."), ("m", "(Message No 4.b)"),
                   ("t", "Else: write 'successfully calculated'."), ("m", "(Message No 4.a)")]),
        dict(kind="proc", badge="4", label=["Split Max Case/Day", "per destination"],
             inp=("NSP", [["Actual Demand", "Summary"], ["Destination", "mapping"]]),
             out=("NSP", [["Destination", "mapping (N+1)"], ["Staging Kanban /", "Export / GTOPAS"]]),
             keep_next=1,
             desc=[("h", "4. Calculate the volume per destination"), ("m", "(Message No 4, second block)"),
                   ("t", "Per part and destination (Buyer Code + PD Code): Share % = MAD of the destination / MAD of "
                         "the part x 100."),
                   ("t", "Case/Day = Share % x Max Case/Day / 100. Pcs/Day = Case/Day x Pcs/Case. Order type '**'."),
                   ("t", "The part's existing destination rows are deleted and the new rows are written for next month."),
                   ("t", "Staging rows waiting for [Sync]: 1 Kanban row per part, 1 Export and 1 GTOPAS row per "
                         "destination, action ADD, sync status 0."),
                   ("t", "See sheet [Data Map] 4-7.")]),
        dict(kind="dec", label=["Demand", "found / OK?"], side="error",
             desc=[("t", "No demand or error: stop, write the error, end as ERROR."),
                   ("m", "(Message No 4.b, second block)"),
                   ("t", "Else: write 'successfully calculated by destination'."),
                   ("m", "(Message No 4.a, second block)")]),
        dict(kind="end", label="End", desc=[("h", "5. End log as SUCCESS"),
                                            ("t", "Write the end message and set the batch log status to SUCCESS."),
                                            ("m", "(Message No 5)")]),
        dict(kind="jstart", label="E"),
        dict(kind="end", label="End", desc=[("h", "6. End log as ERROR"),
                                            ("t", "Write the end message and set the batch log status to ERROR."),
                                            ("t", "No rollback / retry rule in the DR (to confirm)."),
                                            ("m", "(Message No 6)")]),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", spans((4, "No"), (20, "Rule"), (73, "Description")), [
            ("BR1", "Parts", "Every part of the Part Master Cross Dock with Period = run month (system month), "
                             "any status. No part = ERROR (3.b)."),
            ("BR2", "Demand range", "Demand months from run month - 6 to run month (system master PERIOD_ACT_DEMAND = 6)."),
            ("BR3", "Order types", "Order type groups listed in system master ORDER_TYPE ('N;S;'): N and S are summed."),
            ("BR4", "Average and status", "Total MAD = sum of MAD of the part. Average MAD compared with Min MAD: "
                                          ">= Min MAD = Active (2), < Min MAD = Inactive (1). (formula: Q1)"),
            ("BR5", "Result", "One MAD result row per part for the run month: from / to month, months, total, average, "
                              "Min MAD, old and new status. Created by DADCalc."),
            ("BR6", "Next month setting", "Part setting of next month (N+1): added as a copy of the run month when "
                                          "missing, else updated. Status = new status, Last Source = CALC."),
            ("BR7", "History", "One history row per part: event CALC, source BATCH, field Part Status, old / new value."),
            ("BR8", "Destination", "Destination code = Buyer Code + PD Code of the demand row (e.g. 97153 + 10 = "
                                   "9715310)."),
            ("BR9", "Volume split", "Share % = destination MAD / part MAD x 100. Case/Day = Share % x Max Case/Day / 100. "
                                    "Pcs/Day = Case/Day x Pcs/Case. Order type '**'. Rounding: Q4."),
            ("BR10", "Replace mapping", "Existing destination rows of the part are deleted, then the new rows are "
                                        "written for next month (period: Q6)."),
            ("BR11", "Staging for [Sync]", "Kanban (AP POLE): 1 row per part, next month, ADD (or EDIT when next month "
                                           "already existed). Export (AP POLE) and GTOPAS: 1 row per destination, ADD. "
                                           "Sync status 0 = waiting for XD07 / XD06."),
            ("BR12", "Kanban operation type", "Compared with the previous month: 1 Max Allowance lower, 2 higher, "
                                              "3 same but Pcs/Case changed, 4 previous month not synced, 5 same but "
                                              "destinations changed. First rule that matches."),
            ("BR13", "Part number format", "Export and GTOPAS part number split per 5 digits with '-' "
                                           "(04000081B0 = 04000-081B0)."),
            ("BR14", "Error", "Any step error stops the batch: end as ERROR. Rollback / retry not defined (to confirm)."),
        ]),
        ("sec", "B. Tables"),
        ("bold", "B.1 Part Master Cross Dock (TB_M_PART_CANDIDATE) - read for the run month, written for next month"),
        ("grid", TABLE_COLS, table_rows(T_PART_CANDIDATE)),
        ("bold", "B.2 Actual demand summary (TB_R_ACTUAL_DEMAND_SUMMARY) - read only, columns used"),
        ("grid", TABLE_COLS, table_rows(ADS_USED)),
        ("bold", "B.3 System master (TB_M_SYSTEM) - read only, not in the final ERD"),
        ("grid", TABLE_COLS, table_rows(SYSTEM_TABLE)),
        ("bold", "B.4 MAD result (TB_R_PART_MAD_RESULT; DR name TB_R_PART_DAD_RESULT) - written"),
        ("grid", TABLE_COLS, table_rows(T_MAD_RESULT)),
        ("bold", "B.5 Part history (TB_H_PART_CANDIDATE) - written"),
        ("grid", TABLE_COLS, table_rows(T_HIST)),
        ("bold", "B.6 Destination mapping (TB_M_PART_CANDIDATE_DEST) - replaced"),
        ("grid", TABLE_COLS, table_rows(T_PART_DEST)),
        ("bold", "B.7 Staging Kanban for AP POLE (TB_H_STG_APPOLE_KANBAN) - written"),
        ("grid", TABLE_COLS, table_rows(T_KANBAN)),
        ("bold", "B.8 Staging Export for AP POLE (TB_H_STG_APPOLE_EXPORT) - written"),
        ("grid", TABLE_COLS, table_rows(T_EXPORT)),
        ("bold", "B.9 Staging for GTOPAS (TB_H_STG_GTOPAS) - written"),
        ("grid", TABLE_COLS, table_rows(T_GTOPAS)),
        ("italic", "Type and length: final ERD. Nullable: DR Design_DB of XD02 / XD03; staging and result tables "
                   "(proposed). Columns STG_ID / UPLOAD_ID / SYNC_RUN_ID of the DR are not in the final ERD."),
        ("sec", "C. Sample data"),
        ("bold", "C.1 System master DAD_CALCULATION"),
        ("grid", SYS_COLS, SYS_ROWS),
        ("bold", "C.2 Part status per case (web prototype, run month 202609, next month 202610)"),
        ("grid", STATUS_COLS, STATUS_ROWS),
        ("bold", "C.3 Worked example of the DR Simulation: part 04000081B0, run month 202611, Min MAD 40, Pcs/Case 10, "
                 "Max Case/Day 25"),
        ("grid", RES_COLS, RES_ROWS),
        ("grid", SIM_COLS, SIM_ROWS),
        ("italic", "Case/Day and Pcs/Day are shown before rounding. The DR Simulation shows 1.225 / 0.3 / 24 cases and "
                   "10 / 0 / 240 pcs (to confirm, Q4)."),
        ("bold", "C.4 Staging rows written for part 04000081B0 (web prototype, run month 202609, one destination 9718264)"),
        ("grid", STG_COLS, STG_ROWS),
        ("sec", "D. Acceptance criteria (UAT)"),
        ("grid", spans((4, "No"), (34, "Scenario"), (59, "Expected result")), [
            ("T1", "Part with average MAD >= Min MAD", "MAD result New = 2; next month part setting Active; history CALC."),
            ("T2", "Active part with average MAD < Min MAD", "New status 1 Inactive in the result and next month setting."),
            ("T3", "Candidate part of the run month", "Calculated like the others (2 or 1) (Q3)."),
            ("T4", "Part with 3 destinations in the demand", "3 mapping rows for next month; shares add up to 100 %; "
                                                             "Case/Day adds up to Max Case/Day (after rounding, Q4)."),
            ("T5", "Next month setting already exists", "Row is updated (status, Last Source CALC), not duplicated; "
                                                        "Kanban action EDIT."),
            ("T6", "No part in the run month", "Batch ends as ERROR with message 3.b; nothing written."),
            ("T7", "Normal run", "Staging rows have sync status 0 and are sent by the next XD06 / XD07 [Sync]."),
        ]),
        ("sec", "E. Points to confirm (DR conflicts)"),
        ("grid", spans((4, "No"), (20, "Topic"), (73, "Point")), CONFIRM),
    ],
    data_map=[
        dict(title="1. MAD result per part", src="Part Master Cross Dock + Actual Demand Summary",
             dst="MAD result", op="Insert", desc="One row per part",
             keys=[("Period", "N (run month)"), ("Demand Month", "N-6 .. N"), ("Order Type Grp", "N, S")],
             src_fields=PART_SRC + ADS_SRC,
             dest=[("-", "Period", "Run month (YYYYMM)"), ("1", "Part No", "Copied"),
                   ("-", "Month From", "Run month - 6 months"), ("-", "Month To", "Run month"),
                   ("-", "Num of Month", "System master PERIOD_ACT_DEMAND (6)"), ("14", "Total MAD", "Sum of MAD"),
                   ("14", "Avg MAD", "Average MAD (Q1)"), ("3", "Min MAD", "Copied"), ("8", "Old Status", "Copied"),
                   ("-", "New Status", "2 if Avg MAD >= Min MAD, else 1"), ("-", "Created By", "DADCalc"),
                   ("-", "Created Date", "Date and time of the run")]),
        dict(title="2. Part setting of next month", src="Part Master Cross Dock (run month)",
             dst="Part Master Cross Dock (N+1)", op="Ins / Upd", desc="Added if missing, else updated",
             keys=[("Part No", "Same part"), ("Period", "Run month")], src_fields=PART_SRC,
             dest=[("1-6", "Part No .. Total Pcs/Day", "Copied from the run month (new row only)"),
                   ("-", "Period", "Run month + 1"), ("-", "Part Status", "New status (2 / 1)"),
                   ("-", "Last Source", "CALC"), ("-", "Created By / Date", "DADCalc, run time (new row)"),
                   ("-", "Changed By / Date", "DADCalc, run time (existing row)")],
             dkeys=[("Part No", "Same part"), ("Period", "N+1")]),
        dict(title="3. Part history", src="Part Master Cross Dock (run month)", dst="Part history", op="Insert",
             desc="One row per part", keys=[("Period", "Run month")], src_fields=PART_SRC,
             dest=[("1", "Part No", "Copied"), ("-", "Period", "Run month + 1"), ("-", "Event Type", "CALC"),
                   ("-", "Source", "BATCH"), ("-", "Field Name", "PART_STATUS"), ("8", "Old Value", "Status before"),
                   ("-", "New Value", "New status (2 / 1)"), ("-", "Created By", "DADCalc"),
                   ("-", "Created Date", "Date and time of the run")]),
        dict(title="4. Destination mapping of next month", src="Actual Demand Summary + Part Master Cross Dock",
             dst="Destination mapping", op="Replace", desc="Old rows of the part deleted first",
             keys=[("Part No", "Same part"), ("Demand Month", "N-6 .. N")],
             src_fields=PART_SRC + ADS_SRC,
             dest=[("1", "Part No", "Copied"), ("10+11", "Dest Code", "Buyer Code + PD Code"),
                   ("-", "Period", "Run month + 1 (Q6)"), ("-", "Order Type", "'**'"),
                   ("-", "Percentage", "MAD of destination / MAD of part x 100"),
                   ("5", "Case/Day", "Percentage x Max Case/Day / 100 (Q4)"), ("4", "Pcs/Day", "Case/Day x Pcs/Case"),
                   ("-", "Created By / Date", "DADCalc, run time")]),
        dict(title="5. Staging Kanban (AP POLE)", src="Part Master Cross Dock", dst="Staging Kanban", op="Insert",
             desc="One row per part", keys=[("Period", "Run month")], src_fields=PART_SRC,
             dest=[("-", "Period", "Run month + 1"), ("-", "Action", "ADD (EDIT if next month existed)"),
                   ("-", "Part Status", "New status"), ("-", "Operator ID", "P6"), ("1", "Part No", "Copied"),
                   ("2", "Part Name", "Copied"), ("4", "Shipping Box Qty", "Pcs/Case"),
                   ("5", "Max Shipping Box Qty", "Max Case/Day"), ("6", "Max Allowance Qty", "Total Pcs/Day"),
                   ("-", "Operation Type", "1-5, see rule BR12"), ("-", "Source", "BATCH"),
                   ("-", "Sync Status", "0 (waiting)"), ("-", "Created By / Date", "User, run time")]),
        dict(title="6. Staging Export (AP POLE)", src="Destination mapping (step 4)", dst="Staging Export",
             op="Insert", desc="One row per destination", keys=[], src_fields=PART_SRC[:1] + ADS_SRC[:2],
             dest=[("-", "Period", "Run month + 1"), ("1", "NSP Part No", "Split per 5 digits with '-'"),
                   ("10", "Dest Code", "Buyer Code"), ("11", "Buyer PD", "PD Code"), ("-", "Action", "ADD"),
                   ("1", "Part No", "Copied"), ("-", "Order Type", "'**'"), ("-", "Transport Code", "2"),
                   ("-", "Max Shipping Box", "Case/Day of the destination (Q8)"), ("-", "Source", "BATCH"),
                   ("-", "Sync Status", "0 (waiting)"), ("-", "Created By / Date", "User, run time")]),
        dict(title="7. Staging GTOPAS", src="Destination mapping (step 4)", dst="Staging GTOPAS", op="Insert",
             desc="One row per destination", keys=[], src_fields=PART_SRC[:1] + ADS_SRC[:2],
             dest=[("-", "Period", "Run month (Q6)"), ("-", "Action", "ADD"), ("-", "Depot Code", "01"),
                   ("1", "P No", "Split per 5 digits with '-'"), ("10+11", "Destination Code", "Buyer + PD Code"),
                   ("-", "Maker Code", "A"), ("-", "Domestic / Overseas", "2"), ("-", "TOPAS Order Type", "3"),
                   ("-", "Order Transportation", "2"), ("-", "Source", "BATCH"), ("-", "Sync Status", "0 (waiting)"),
                   ("-", "Created By / Date", "User, run time")]),
    ],
    logs=[
        ("1", "Start log", "Info", ["{0} is started.", "{0} : Function name"]),
        ("2", "Get the cross dock parts", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert data into table temp"]),
        ("3.a", "Get data part master cross dock", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Data part master crossdock active exist"]),
        ("3.b", "Get data part master cross dock", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Data part master crossdock active not exist"]),
        ("4", "Part status calculation", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Calculation data actual demand by Part No"]),
        ("4.a", "Part status calculation", "Info",
         ["Executing {0} process", "{0} : Process name",
          "Exp : Succesfully Calculation data actual demand by Part No"]),
        ("4.b", "Part status calculation", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Error Calculation data actual demand by Part No"]),
        ("4", "Destination calculation", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Calculation data by destination"]),
        ("4.a", "Destination calculation", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Succesfully Calculation data by destination"]),
        ("4.b", "Destination calculation", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Error Calculation data by destination"]),
        ("5", "Batch is ended with success", "Info", ["{0} is ended with success", "{0} : Batch ID"]),
        ("6", "Batch is ended with error", "Info", ["{0} is ended with error", "{0} : Batch ID"]),
    ],
)
