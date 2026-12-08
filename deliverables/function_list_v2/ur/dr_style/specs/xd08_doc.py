"""UR (business requirement) of XD08 - Order Control Info to NSP, RC01 batch layout.
Source: DR XD08_UISS_Batch_OrderControlInfoToNSP rev 0.1 (09-Nov-26, FID) Zsi Zsi).
Build:  python3 engine.py xd08_doc.py <RC01 base .xlsx> UR_UISS_XD08_OrderControlInfoToNSP_Batch.xlsx
(engine.py / draw.py = skill generate-dr-batch)."""
import sys
from openpyxl.utils import get_column_letter as L, column_index_from_string as CI


def cols(spec, start="E"):
    """[(title, width_in_cols)] -> engine grid columns [(first, last, title)]."""
    out, c = [], CI(start)
    for title, w in spec:
        out.append((L(c), L(c + w - 1), title))
        c += w
    return out


TABLE_COLS = cols([("No", 3), ("Column", 18), ("Type", 9), ("Length", 6), ("Null", 5), ("PK", 4), ("Meaning (business)", 48)])
USER_ACTION = "User : Check Log Monitoring; rows are taken again next run"


def _patch_log_actions():
    """The engine writes the RPA user action on Error rows; this batch has no re-send button (DR: inform through log)."""
    m = sys.modules.get("__main__")
    if not (m and hasattr(m, "logging_msg")) or getattr(m.logging_msg, "_ur_patched", False):
        return
    orig = m.logging_msg

    def logging_msg(wb, logs):
        orig(wb, logs)
        ws = wb["Logging Message"]
        for r in range(9, ws.max_row + 1):
            v = ws[f"BY{r}"].value
            if isinstance(v, str) and v.startswith("System : Insert error log"):
                ws[f"BY{r}"].value = "System : Inform user through log message"
            elif isinstance(v, str) and v.startswith("User : Check the e-mail"):
                ws[f"BY{r}"].value = USER_ACTION
    logging_msg._ur_patched = True
    m.logging_msg = logging_msg


_patch_log_actions()


def opflow(cv, X0, Y0, W):
    gw = int(W * 0.27)
    lx, mx, rx = X0 + 8, X0 + (W - gw) / 2, X0 + W - gw - 8
    y = Y0 + 10
    cv.shape("rect", lx, y + 6, gw, 30, ["GTOPAS", "order control (I/F H02-53)"], sz=600)
    cv.group(lx, y + 56, gw, [["TB_R_H0253_ORDER_", "CONTROL_PRE"], ["TB_M_SYSTEM", "last run, status list"]], "DB Surrounding", item_h=26)
    cv.line([(lx + gw / 2, y + 36), (lx + gw / 2, y + 56)])
    cv.shape("rect", mx, y + 70, gw, 54, ["XD08 batch", "Order Control Info", "to NSP (daily)"], sz=600)
    cv.shape("rect", mx, y + 6, gw, 30, ["Scheduler", "(timing TBD)"], sz=600)
    cv.line([(mx + gw / 2, y + 36), (mx + gw / 2, y + 70)])
    cv.line([(lx + gw, y + 88), (mx, y + 88)])
    cv.text(lx + gw + 2, y + 74, mx - lx - gw - 4, 12, ["changed rows"], sz=550, align="ctr")
    cv.group(rx, y + 56, gw, [["TB_R_H0253_ORDER_", "CONTROL_PRE"]], "NSP", item_h=26)
    cv.line([(mx + gw, y + 88), (rx, y + 88)])
    cv.text(mx + gw + 2, y + 74, rx - mx - gw - 4, 12, ["insert / update"], sz=550, align="ctr")
    cv.line([(mx, y + 116), (lx + gw, y + 116)])
    cv.text(lx + gw + 2, y + 104, mx - lx - gw - 4, 12, ["last run"], sz=550, align="ctr")
    y2 = y + 160
    cv.shape("rect", rx, y2, gw, 36, ["XD09 PO mapping", "XD10 ASN creation", "XD11 Change Order"], sz=600)
    cv.line([(rx + gw / 2, y + 112), (rx + gw / 2, y2)])
    cv.text(rx + gw / 2 + 4, y + 130, gw / 2, 10, ["used by"], sz=550)
    cv.group(mx, y2 - 4, gw, [["Log Header / Detail", "TB_R_LOG_H / _D"]], "NSP log", item_h=26)
    cv.line([(mx + gw / 2, y + 124), (mx + gw / 2, y2 - 4)])
    return y2 + 54


DOC = dict(
    header=dict(phase="UR", project="Cross Dock", block="Transaction",
                function="XD08 - Order Control Info to NSP", document="UISS-Batch",
                version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "", "Newly created (UR): business requirement from DR XD08 rev 0.1")],
    objective=[
        "The cross dock customer orders of GTOPAS (order control, I/F H02-53) must be in NSP before the supplier creates the cross dock ASN. This batch copies them every day from DB Surrounding to NSP.",
        "   - New order lines are inserted in NSP.",
        "   - A line cancelled (status 2) or received (status 6) in GTOPAS updates the change status (UPD_STATUS) of the NSP line.",
        "   - Only lines changed since the last run and with a status of the list (7, 2, 6) are taken.",
        "   - The NSP copy is used by XD09 (PO mapping), XD10 (ASN Cross Dock Creation) and XD11 (Change Order Number).",
    ],
    opflow_title="Business process: GTOPAS order control -> NSP",
    opflow=opflow,
    inputs=[
        ("TB_R_H0253_ORDER_CONTROL_PRE", "DB", "Refer to Data Map", "DB Surrounding (GTOPAS)"),
        ("TB_M_SYSTEM (last run, status list)", "DB", "Refer to Data Map", "DB Surrounding"),
        ("TB_R_H0253_ORDER_CONTROL_PRE", "DB", "Refer to Func Flow", "NSP (does the line exist?)"),
    ],
    outputs=[
        ("TB_R_H0253_ORDER_CONTROL_PRE", "DB", "Refer to Data Map", "NSP"),
        ("TB_M_SYSTEM (last run time)", "DB", "Refer to Data Map", "DB Surrounding"),
        ("Log Header / Log Detail", "DB", "Refer to Logging Msg", "NSP Log Monitoring"),
    ],
    trigger_intro="Order Control Info to NSP batch is triggered by:",
    trigger=[("Scheduler", "Daily, timing TBD"), ("Parameter", "Process ID, Username (batch user)")],
    notes=[
        "Order status in GTOPAS: 7 = cross dock order to deliver, 6 = received / allocated, 2 = cancelled.",
        "The 'last run' time and the status list are kept in TB_M_SYSTEM, so the business can change the list without a program change.",
        "(to confirm) DR also lists TB_R_INSTRUCTION and TB_R_PRA_DAILY_ORDER_MAPPED as output, but no step writes them.",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("t", "Scheduler starts the batch (timing TBD).")]),
        dict(kind="proc", badge="1", label=["Start log"], out=("NSP", [["Log Header / Detail", "TB_R_LOG_H / _D"]]),
             desc=[("h", "1. Start log"), ("t", "Write the start of the batch into the log header and detail."), ("m", "(Message No 1)")]),
        dict(kind="proc", badge="2", label=["Insert info log"],
             desc=[("h", "2. Insert info log"), ("t", "Write an info line into the log detail."), ("m", "(Message No 2)")]),
        dict(kind="proc", badge="3", label=["Get order control data", "from GTOPAS"],
             inp=("DB Surrounding", [["TB_R_H0253_ORDER_", "CONTROL_PRE"], ["TB_M_SYSTEM"]]),
             desc=[("h", "3. Get order control data"),
                   ("t", "Take the order lines of DB Surrounding that changed after the last run (interface update date later than the last-run time in TB_M_SYSTEM) and whose order status is in the TB_M_SYSTEM list (7, 2, 6)."),
                   ("m", "(Message No 3.a)")]),
        dict(kind="dec", label=["Data", "exist?"], side="error", side_lab="N",
             desc=[("t", "If no line: stop the process, error log 'Data not exist from surrounding' (E)."), ("m", "(Message No 3.b)")]),
        dict(kind="proc", badge="4", id="4", label=["Insert or update", "order line in NSP"], keep_next=1,
             out=("NSP", [["TB_R_H0253_ORDER_", "CONTROL_PRE"]]),
             desc=[("h", "4. Insert or update into NSP (per line)"),
                   ("t", "If the GTOPAS status is 2 (cancel) or 6 (received) and the line already exists in NSP (same customer, order no, order date, order time, destination, item no, serial no): update the change status UPD_STATUS."),
                   ("t", "Else: insert the line as new, with Hold flag and PO mapped flag empty."),
                   ("m", "(Message No 4)")]),
        dict(kind="dec", label=["Saved OK?"], side="error", side_lab="N",
             desc=[("t", "OK: Message No 4.a. Error: stop the process (E)."), ("m", "(Message No 4.b)")]),
        dict(kind="proc", badge="4", label=["Save new last-run time"], out=("DB Surrounding", [["TB_M_SYSTEM", "last run"]]),
             desc=[("h", "4. (cont.) Save the last-run time"),
                   ("t", "The last-run time in TB_M_SYSTEM becomes the start time of this batch. Next run takes only lines changed after it.")]),
        dict(kind="proc", badge="5", label=["End log as SUCCESS"],
             desc=[("h", "5. End log as SUCCESS"), ("t", "Log detail and log header status SUCCESS."), ("m", "(Message No 5)")]),
        dict(kind="end", label="End"),
        dict(kind="jstart", label="E"),
        dict(kind="proc", badge="6", label=["End log as ERROR"],
             desc=[("h", "6. End log as ERROR"),
                   ("t", "Log detail and log header status ERROR. The last-run time is not changed, so the next run takes the same lines again."),
                   ("m", "(Message No 6)")]),
        dict(kind="end", label="End"),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", cols([("No", 3), ("Rule", 22), ("Description", 68)]), [
            ("BR1", "Only changes", "A GTOPAS line is taken when its interface update date (INTF_UPDATE_DT) is later than the last-run time in TB_M_SYSTEM (RUNNING_DT / ORD_CTRL_RUNNING_DT / XD08)."),
            ("BR2", "Status list", "Only lines with order status in the TB_M_SYSTEM list (ORDER_STS / XD08, value '7;2;6;') are taken. Other statuses (e.g. 4) are ignored."),
            ("BR3", "Line key", "Customer, Customer Order No, Order Date, Order Time, Destination, Detailed Item No, Serial No (to confirm: Shipping Part No is also in the ERD key)."),
            ("BR4", "Cancel / receive", "Status 2 or 6 on a line that exists in NSP: only the change status UPD_STATUS and the change date / user are updated. Order status and quantity keep the first copied value."),
            ("BR5", "New line", "Every other line is inserted with all GTOPAS columns; Hold flag, PO mapped flag and UPD_STATUS stay empty."),
            ("BR6", "Last-run time", "After a good run the last-run time = start time of the batch. On error it is not changed."),
            ("BR7", "No change = error", "A run without any changed line ends with error 3.b (to confirm: a quiet day should rather be a normal end)."),
            ("BR8", "Batch user", "Created / changed by = 'OrderCtrl.Sync' (to confirm: DR parameter says 'ActDemand.Sync')."),
        ]),
        ("sec", "B. Scenarios"),
        ("grid", cols([("No", 3), ("GTOPAS line", 28), ("In NSP before", 16), ("What XD08 does", 26), ("Used later by", 20)]), [
            ("S1", "New order line, status 7", "not there", "Insert, flags empty", "XD09 maps a PO"),
            ("S2", "Line cancelled in GTOPAS (status 2)", "there", "Update UPD_STATUS = 2", "XD09 removes the draft; XD11 if already in an ASN"),
            ("S3", "Line received / allocated (status 6)", "there", "Update UPD_STATUS = 6", "XD11 candidate"),
            ("S4", "Cancel of a line NSP never saw (status 2)", "not there", "Insert with status 2", "(to confirm) UPD_STATUS stays empty"),
            ("S5", "Line re-sent with status 7 (e.g. qty corrected)", "there", "Insert (DR rule) (to confirm: key already exists)", "-"),
            ("S6", "Line with status 4, or not changed since the last run", "-", "Ignored", "-"),
        ]),
        ("sec", "C. Tables used"),
        ("bold", "C1. TB_R_H0253_ORDER_CONTROL_PRE - customer order line (same layout in DB Surrounding and NSP; the last 3 flags are NSP only)."),
        ("grid", TABLE_COLS, [
            ("1", "CUSTOMER_CD", "VARCHAR", "7", "No", "PK", "Customer code"),
            ("2", "CUSTOMER_ORDER_NO", "VARCHAR", "8", "No", "PK", "Customer order number"),
            ("3", "ORDER_DT", "DATE", "-", "No", "PK", "Customer order date"),
            ("4", "ORDER_TIME", "VARCHAR", "6", "No", "PK", "Order time HHMMSS"),
            ("5", "DESTINATION_CD", "VARCHAR", "7", "No", "PK", "Destination code"),
            ("6", "DETAILED_ITEM_NO", "VARCHAR", "4", "No", "PK", "Item number in the order"),
            ("7", "SERIAL_NO", "VARCHAR", "7", "No", "PK", "Serial; a new serial when GTOPAS splits a line"),
            ("8", "SHIPPING_PART_NO", "VARCHAR", "15", "No", "(PK)", "Part number (FK; PK in the ERD, to confirm)"),
            ("9", "TOPAS_ORDER_TYPE", "VARCHAR", "1", "Yes", "", "Order type of GTOPAS"),
            ("10", "ORIGINAL_SHIPPING_QTY", "NUMBER", "8", "Yes", "", "Quantity ordered"),
            ("11", "ORDER_STATUS_QTY", "NUMBER", "8", "Yes", "", "Quantity in the current status"),
            ("12", "ORDER_STATUS", "VARCHAR", "1", "Yes", "", "7 order / 6 received / 2 cancel (first value kept)"),
            ("13", "INTF_UPDATE_DT", "TIMESTAMP", "-", "Yes", "", "When GTOPAS changed the line (used for 'only changes')"),
            ("14", "Other GTOPAS columns", "various", "-", "Yes", "", "Prices, currency, back order, allocation, codes: copied as is (30 columns)"),
            ("15", "HOLD_FLAG", "VARCHAR", "1", "Yes", "", "NSP: line on hold (empty at insert)"),
            ("16", "PO_MAPPED_FLAG", "VARCHAR", "1", "Yes", "", "NSP: line mapped to a PO by XD09 (empty at insert)"),
            ("17", "UPD_STATUS", "VARCHAR", "1", "Yes", "", "NSP: change from GTOPAS, 2 cancel / 6 received"),
            ("18", "CREATE_DT / CREATE_BY", "TIMESTAMP / VARCHAR", "20", "No", "", "When / who inserted (batch user)"),
            ("19", "UPDATE_DT / UPDATE_BY", "TIMESTAMP / VARCHAR", "20", "Yes", "", "When / who last changed (ERD: CHANGED_DT / CHANGED_BY)"),
        ]),
        ("italic", "Nullable is not stated in the DR; values above follow the key / flag meaning (to confirm)."),
        ("bold", "C2. TB_M_SYSTEM - batch settings (DB Surrounding)."),
        ("grid", TABLE_COLS, [
            ("1", "CATEGORY", "VARCHAR", "TBD", "No", "PK", "RUNNING_DT (last-run time) / ORDER_STS (status list)"),
            ("2", "SUB_CATEGORY", "VARCHAR", "TBD", "No", "PK", "ORD_CTRL_RUNNING_DT / ORDER_STS"),
            ("3", "CD", "VARCHAR", "TBD", "No", "PK", "XD08 (DR writes '8' in one place, to confirm)"),
            ("4", "VALUE", "VARCHAR", "TBD", "Yes", "", "Last-run date-time, or the status list '7;2;6;'"),
            ("5", "REMARK / STATUS", "VARCHAR", "TBD", "Yes", "", "Remark; STATUS Y = active"),
            ("6", "CREATE_BY / _DT, UPDATE_BY / _DT", "VARCHAR / TIMESTAMP", "-", "Yes", "", "Audit"),
        ]),
        ("sec", "D. Sample data"),
        ("bold", "D1. TB_M_SYSTEM"),
        ("grid", cols([("Category", 12), ("Sub category", 18), ("CD", 6), ("Value", 22), ("Remark", 16), ("Status", 6)]), [
            ("RUNNING_DT", "ORD_CTRL_RUNNING_DT", "XD08", "08-NOV-26 05:00:15 AM", "NSP LOCAL SYSTEM", "Y"),
            ("ORDER_STS", "ORDER_STS", "XD08", "7;2;6;", "Order status", "Y"),
        ]),
        ("bold", "D2. Run of 11-Nov-26 05:00 (last run 08-NOV-26 05:00:15): GTOPAS lines (DB Surrounding) and result in NSP"),
        ("grid", cols([("Order No", 9), ("Order dt", 9), ("Dest.", 7), ("Part No", 10), ("Qty", 4), ("Status", 5), ("Changed in GTOPAS", 14), ("In NSP", 8), ("Result in NSP", 27)]), [
            ("A7501301", "2026-11-09", "9718264", "04000081B0", "90", "7", "2026-11-09 22:10", "no", "Inserted, flags empty (S1)"),
            ("A7501302", "2026-11-09", "9811110", "04009111B0", "18", "7", "2026-11-09 22:10", "no", "Inserted; same order, item 0002 serial 0000002 also inserted"),
            ("A7501275", "2026-11-05", "9718264", "04000081B0", "0", "2", "2026-11-09 22:05", "yes", "UPD_STATUS = 2 (cancel) (S2)"),
            ("A7501286", "2026-11-04", "9811110", "04009111B0", "36", "6", "2026-11-09 22:06", "yes", "UPD_STATUS = 6 (received) (S3)"),
            ("A7501306", "2026-11-10", "9722D10", "04003064BZ", "0", "2", "2026-11-10 22:14", "no", "Inserted with status 2 (S4)"),
            ("A7501290", "2026-11-06", "9715310", "0400312DB0", "25", "7", "2026-11-10 22:20", "yes (20)", "Insert on existing key (S5, to confirm)"),
            ("A7501308", "2026-11-10", "9715310", "04111B1A00", "20", "4", "2026-11-10 22:15", "no", "Ignored: status not in the list (S6)"),
            ("A7501272", "2026-11-04", "9718264", "04000081B0", "60", "7", "2026-11-05 22:10", "yes", "Ignored: not changed since last run"),
        ]),
        ("italic", "Common values of the sample: customer = first 5 digits of destination + '00', order time 083000, item 0001, serial 0000001. After the run the last-run time becomes 11-NOV-26 05:00 AM."),
        ("sec", "E. Acceptance criteria (UAT)"),
        ("grid", cols([("No", 3), ("Given / When", 44), ("Then", 46)]), [
            ("AC1", "GTOPAS has a new status-7 line changed after the last run", "The line is in NSP with Hold / PO mapped flags empty; created by the batch user"),
            ("AC2", "A copied line is cancelled in GTOPAS (status 2)", "UPD_STATUS of the NSP line = 2; order status and qty unchanged"),
            ("AC3", "A copied line is received (status 6)", "UPD_STATUS = 6"),
            ("AC4", "A line has status 4", "The line is not copied"),
            ("AC5", "The run ends OK", "Last-run time in TB_M_SYSTEM = start time of the run; log SUCCESS"),
            ("AC6", "Saving into NSP fails", "Log ERROR (4.b, 6); last-run time unchanged; next run takes the same lines"),
            ("AC7", "No line changed since the last run", "Log error 3.b 'Data not exist from surrounding' (to confirm)"),
        ]),
        ("sec", "F. Points to confirm"),
        ("grid", cols([("No", 3), ("Point", 90)]), [
            ("Q1", "Update rule: only for status 2 / 6 on an existing key; a re-sent status-7 line with an existing key would be inserted again (key clash)."),
            ("Q2", "Update writes UPD_STATUS = 'A.4' in the DR (that is ORDER_TIME); meant: the GTOPAS order status. Should qty also be refreshed (partial cancel / serial split)?"),
            ("Q3", "Line key without Shipping Part No (DR) vs ERD key with it."),
            ("Q4", "Last-run time = batch start time vs latest INTF_UPDATE_DT read; CD 'XD08' vs '8'; date text format; TB_M_SYSTEM on Surrounding or NSP."),
            ("Q5", "No changed line = error 3.b, or normal end with 0 lines?"),
            ("Q6", "Flag values: Null (XD08) vs 'N' / 'Y' (XD09) vs '1' (XD10); UPD_STATUS on insert of a status 2 / 6 line."),
            ("Q7", "Schedule time, retry, all-or-nothing (rollback) of the run; batch user name."),
            ("Q8", "Message numbers in the flow (4, 6, 7) differ from the Logging sheet; message 3.c (pcs/case) has no step; 'ended with error' typed Info."),
            ("Q9", "Outputs TB_R_INSTRUCTION / TB_R_PRA_DAILY_ORDER_MAPPED listed without any step (draft release now in XD09?)."),
        ]),
    ],
    data_map=[
        dict(title="1. New order line: insert into NSP", src="TB_R_H0253_ORDER_CONTROL_PRE (DB Surrounding)",
             dst="TB_R_H0253_ORDER_CONTROL_PRE (NSP)", op="Insert", desc="Line not in NSP, or status 7",
             keys=[("Changed", "after last run"), ("Status", "in list 7;2;6")],
             src_fields=[("1", "CUSTOMER_CD"), ("2", "CUSTOMER_ORDER_NO"), ("3", "ORDER_DT"), ("4", "ORDER_TIME"), ("5", "DESTINATION_CD"),
                         ("6", "DETAILED_ITEM_NO"), ("7", "SERIAL_NO"), ("8", "TOPAS_ORDER_TYPE"), ("9", "SHIPPING_PART_NO"),
                         ("10", "ORIGINAL_SHIPPING_QTY"), ("11", "ORDER_STATUS_QTY"), ("12", "ORDER_STATUS"), ("13", "Other GTOPAS columns"),
                         ("14", "INTF_UPDATE_DT")],
             dest=[("1-12", "Same columns", "Copied from GTOPAS"), ("13", "Other GTOPAS columns", "Copied from GTOPAS"),
                   ("14", "INTF_UPDATE_DT", "Copied from GTOPAS"), ("-", "HOLD_FLAG", "Empty"), ("-", "PO_MAPPED_FLAG", "Empty"),
                   ("-", "UPD_STATUS", "Empty"), ("-", "CREATE_DT / UPDATE_DT", "Batch date-time"),
                   ("-", "CREATE_BY / UPDATE_BY", "Batch user 'OrderCtrl.Sync'")]),
        dict(title="2. Cancelled / received line: update the change status", src="TB_R_H0253_ORDER_CONTROL_PRE (DB Surrounding)",
             dst="TB_R_H0253_ORDER_CONTROL_PRE (NSP)", op="Update", desc="Status 2 or 6 and line exists",
             keys=[("Status", "2 or 6"), ("In NSP", "line exists")],
             src_fields=[("1", "Line key (7 columns)"), ("2", "ORDER_STATUS")],
             dest=[("2", "UPD_STATUS", "GTOPAS order status: 2 cancel / 6 received (DR: 'A.4', to confirm)"),
                   ("-", "UPDATE_DT", "Batch date-time"), ("-", "UPDATE_BY", "Batch user 'OrderCtrl.Sync'"), ("-", "Other columns", "Not changed")],
             dkeys=[("Customer", "same"), ("Order No", "same"), ("Order date", "same"), ("Order time", "same"), ("Destination", "same"),
                    ("Item No", "same"), ("Serial No", "same")]),
        dict(title="3. Save the last-run time", src="Batch run", dst="TB_M_SYSTEM (DB Surrounding)", op="Update",
             desc="After a good save", keys=[],
             src_fields=[("1", "Start time of the batch")],
             dest=[("1", "VALUE", "Start date-time of this batch")],
             dkeys=[("CATEGORY", "RUNNING_DT"), ("SUB_CATEGORY", "ORD_CTRL_RUNNING_DT"), ("CD", "XD08")]),
    ],
    logs=[
        ("1", "Start log", "Info", ["{0} is started.", "{0} : Function name"]),
        ("2", "Insert data into table temp", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert data into table temp"]),
        ("3.a", "Get data order Control", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Data exist from surrounidng"]),
        ("3.b", "Get data order Control", "Error", ["Error found : {0}", "{0} : System error message", "Exp : Data not exist from surrounding"]),
        ("3.c", "Get data order Control", "Error", ["Part {0} and Order date {0} not divisible PCS/Case", "{0} : System error message"]),
        ("4", "Insert or Update into permanet tabel", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert or Update into permanet tabel"]),
        ("4.a", "Insert or Update into permanet tabel", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Succesfully Insert or Update into permanet tabel"]),
        ("4.b", "Insert or Update into permanet tabel", "Error", ["Error found : {0}", "{0} : System error message", "Exp : Error Insert or Update into permanet tabel"]),
        ("5", "Batch is ended with success", "Info", ["{0} is ended with success", "{0} : Batch ID"]),
        ("6", "Batch is ended with error", "Info", ["{0} is ended with error", "{0} : Batch ID"]),
    ],
)
