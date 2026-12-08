"""UR (business requirement) of XD06 - Interface Cross Dock NSP to GTOPAS (RPA), RC01 batch layout.
Source: DR_UISS_XD06_Interface_CrossDock_NSP_to_GTOPAS_Batch.xlsx rev 0.8 (MoM 03-Dec-26).
Build:  python3 engine.py xd06_doc.py <RC01 base .xlsx> UR_UISS_XD06_InterfaceCrossDockNSPtoGTOPAS_Batch.xlsx
(engine.py / draw.py = skill generate-dr-batch)."""
from openpyxl.utils import get_column_letter as L, column_index_from_string as CI


def cols(spec, start="E"):
    """[(title, width_in_cols)] -> engine grid columns [(first, last, title)]."""
    out, c = [], CI(start)
    for title, w in spec:
        out.append((L(c), L(c + w - 1), title))
        c += w
    return out


TABLE_COLS = cols([("No", 3), ("Column", 18), ("Type", 9), ("Length", 6), ("Null", 5), ("PK", 4), ("Meaning (business)", 48)])


def opflow(cv, X0, Y0, W):
    """NSP -> parent flow -> XD07 first -> XD06 robot -> GTOPAS; result back to NSP."""
    gw = int(W * 0.25)
    lx, mx, rx = X0 + 8, X0 + (W - gw) / 2, X0 + W - gw - 8
    y = Y0 + 10
    cv.shape("rect", lx, y, gw, 32, ["D/S user on XD01", "[Sync] / [Re-send", "last Sync]"], sz=600)
    cv.shape("rect", lx, y + 50, gw, 32, ["End-of-month job", "(new part, Next)"], sz=600)
    cv.group(mx, y - 4, gw, [["GTOPAS send queue", "TB_H_STG_GTOPAS"]], "NSP", item_h=28)
    cv.line([(lx + gw, y + 16), (mx, y + 22)])
    cv.line([(lx + gw, y + 66), (mx + gw / 2, y + 66), (mx + gw / 2, y + 48)])
    cv.text(lx + gw + 2, y + 2, mx - lx - gw - 4, 10, ["0 -> 1"], sz=550, align="ctr")
    cv.shape("rect", rx, y + 4, gw, 36, ["Power Automate", "parent flow", "CDX_SYNC_PARENT"], sz=600)
    cv.line([(mx + gw, y + 22), (rx, y + 22)])
    cv.text(mx + gw + 2, y + 9, rx - mx - gw - 4, 12, ["Run ID"], sz=550, align="ctr")
    y2 = y + 92
    cv.shape("rect", rx, y2, gw, 30, ["1st: XD07 robot", "(AP POLE)"], sz=600)
    cv.line([(rx + gw / 2, y + 40), (rx + gw / 2, y2)])
    y3 = y2 + 52
    cv.shape("rect", rx, y3, gw, 30, ["2nd: XD06 robot", "(XD07 = SUCCESS)"], sz=600)
    cv.line([(rx + gw / 2, y2 + 30), (rx + gw / 2, y3)])
    cv.group(mx, y3 - 6, gw, [["Crossdock Master", "WVJA5204"]], "GTOPAS", item_h=28)
    cv.line([(rx, y3 + 15), (mx + gw, y3 + 15)])
    cv.text(mx + gw + 2, y3 + 2, rx - mx - gw - 4, 12, ["ADD / DEL"], sz=550, align="ctr")
    y4 = y3 + 62
    cv.group(mx, y4, gw, [["Send status 2 / 3", "Run status, Log"]], "NSP (result)", item_h=28)
    cv.line([(rx + gw * 0.3, y3 + 30), (rx + gw * 0.3, y4 + 30), (mx + gw, y4 + 30)])
    cv.shape("flowChartDocument", rx + gw * 0.45, y4 + 50, gw * 0.55, 28, ["E-mail", "AP POLE + GTOPAS"], sz=550)
    cv.line([(rx + gw * 0.75, y3 + 30), (rx + gw * 0.75, y4 + 50)])
    return y4 + 86


DOC = dict(
    header=dict(phase="UR", project="Crossdock Optimization (NSP)", block="Crossdock",
                function="XD06 - Interface Cross Dock NSP to GTOPAS (RPA)", document="UISS-Batch",
                version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "",
                "Newly created (UR): business requirement from DR XD06 rev 0.8 (MoM 03-Dec-26)")],
    objective=[
        "GTOPAS must know which part is handled by cross dock for which destination. This function keeps the GTOPAS Crossdock Master (screen WVJA5204) the same as the NSP Cross Dock Part Master (XD01).",
        "   - A robot (RPA) registers a part + destination that NSP added (ADD).",
        "   - The robot deletes (MT = DEL) a part + destination that NSP removed (DELETE).",
        "   - XD06 runs after XD07 (AP POLE) in the same run and only when XD07 was successful.",
        "   - The result goes back to NSP (send status, run status, log); one e-mail is sent per run.",
    ],
    opflow_title="Business process: master change in NSP -> GTOPAS Crossdock Master",
    opflow=opflow,
    inputs=[
        ("GTOPAS send queue (TB_H_STG_GTOPAS)", "DB", "Refer to Data Map", "NSP: rows waiting to send"),
        ("Run ID + run type", "Parameter", "Refer to Func Flow", "From the parent flow"),
        ("Crossdock Master WVJA5204", "Screen", "Refer to Func Flow", "GTOPAS (search)"),
    ],
    outputs=[
        ("Crossdock Master WVJA5204", "Screen", "Refer to Data Map", "GTOPAS (add / delete)"),
        ("Send status in TB_H_STG_GTOPAS", "DB", "Refer to Data Map", "NSP: 2 Success / 3 Error"),
        ("Run status TB_M_SYSTEM", "DB", "Refer to Data Map", "NSP"),
        ("Log TB_R_LOG_H / TB_R_LOG_D", "DB", "Refer to Logging Msg", "NSP Log Monitoring"),
        ("Notification e-mail", "Mail", "Refer to Func Flow", "Power Automate"),
    ],
    trigger_intro="Interface Cross Dock NSP to GTOPAS (RPA) is triggered by:",
    trigger=[("ODB", "[Sync] / [Re-send last Sync] button on NSP (XD01)"),
             ("Scheduler", "End of month (time TBD): new parts, Next period"),
             ("Order", "After XD07 (AP POLE) returned SUCCESS")],
    notes=[
        "One failed = all failed: one row in error sets ALL rows of the run to 3 (Error), also rows already done on GTOPAS. A re-send is safe: a row already in the wanted state counts as OK.",
        "GTOPAS has no period: a Next-period row sent by the end-of-month job is live on GTOPAS at once.",
        "(to confirm) Period Rollover as trigger, scheduler time, MFA of the robot login, TOPAS Order Type 3 or *.",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("t", "The parent flow starts XD06 after XD07 (AP POLE).")]),
        dict(kind="proc", badge="1", label=["Start run", "[RPA 1 - Send data]"],
             out=("NSP", [["Run status", "TB_M_SYSTEM"], ["Log", "TB_R_LOG_H / _D"]]),
             desc=[("h", "1. Start run  [RPA 1 - Send data]"),
                   ("t", "The robot writes the start log. The run status of XD06 becomes 'Uploading' with the start time."),
                   ("m", "(Message No 1)")]),
        dict(kind="proc", badge="2", label=["Get run parameter"], inp=("Parent flow", [["Run ID (SYNC_DT)", "Run type"]]),
             desc=[("h", "2. Get run parameter"),
                   ("t", "Run ID = date-time of the [Sync] click or of the job. Run type = SYNC / RESEND / SCHEDULE / ROLLOVER."),
                   ("t", "XD06 is started only when the run has GTOPAS rows and XD07 returned SUCCESS (or the run has no AP POLE row)."),
                   ("t", "When XD07 failed, XD06 is not started and the GTOPAS rows of the run get status 3 (proposed)."),
                   ("m", "(Message No 2)")]),
        dict(kind="proc", badge="3", label=["Read rows of the run"], inp=("NSP", [["GTOPAS send queue", "TB_H_STG_GTOPAS"]]),
             desc=[("h", "3. Read rows of the run"),
                   ("t", "The robot takes the rows with send status 1 (Uploading) and the Run ID of this run, sorted by Part No and Destination."),
                   ("m", "(Message No 3a)")]),
        dict(kind="dec", label=["Any row?"], side="jump", jump="C", side_lab="N",
             desc=[("t", "If no row: go to 7 (C)."), ("m", "(Message No 3b)")]),
        dict(kind="proc", badge="4", label=["Login GTOPAS"], out=("GTOPAS", [["Crossdock Master", "WVJA5204"]]),
             desc=[("h", "4. Login GTOPAS"),
                   ("t", "Log in with the robot user, open Supply > Master > Crossdock Master (WVJA5204)."),
                   ("m", "(Message No 4a)")]),
        dict(kind="dec", label=["Login OK?"], side="error", side_lab="N",
             desc=[("t", "If failed: go to E (RPA 2 - Handle error). No row is touched."), ("m", "(Message No 4b)")]),
        dict(kind="proc", badge="5a", id="5a", label=["Search row on GTOPAS"], keep_next=4,
             desc=[("h", "5a. Search row (for each row)"),
                   ("t", "Search WVJA5204 by Depot Code '01', P/No. and Destination Code."), ("m", "(Message No 5)")]),
        dict(kind="split", badge="5b", label="Action?", left_lab="ADD", right_lab="DELETE",
             left=["Register new row"], right=["Set MT = DEL"],
             desc=[("h", "5b. Add / Delete"),
                   ("t", "ADD: register a new row (Depot 01, Maker A, Domestic/Overseas 2, TOPAS Order Type 3, Order Transportation 2)."),
                   ("m", "(Message No 5a)"),
                   ("t", "DELETE: set MT = DEL on the row found and confirm."), ("m", "(Message No 5b)")]),
        dict(kind="proc", badge="5c", label=["Check result", "[RPA 3 - Check log status]"],
             desc=[("h", "5c. Check result  [RPA 3 - Check log status]"),
                   ("t", "Message MZD34006FEI, or the row is already in the wanted state (ADD: already there; DELETE: not found) = OK."),
                   ("m", "(Message No 5c)"),
                   ("t", "Else the row failed: it is listed and the robot goes to the next row."), ("m", "(Message No 5d)")]),
        dict(kind="dec", label=["Next row?"], side="loop", loop_to="5a", side_lab="Y", down="N",
             desc=[("t", "Repeat 5a - 5c for every row of the run.")]),
        dict(kind="dec", badge="6", label=["All rows OK?"], side="error", side_lab="N",
             desc=[("h", "6. Check all rows"),
                   ("t", "If any row failed: go to E (RPA 2). One failed = all failed."), ("m", "(Message No 6)")]),
        dict(kind="proc", badge="7", label=["Update result", "as SUCCESS"], jin=("r", "C"),
             out=("NSP", [["Send status 2", "TB_H_STG_GTOPAS"], ["Run status", "TB_M_SYSTEM"]]),
             desc=[("h", "7. Update result as SUCCESS"),
                   ("t", "Every row is OK. Rows of the run: send status 1 -> 2 (Success). Run status = Success with the end time. End log."),
                   ("m", "(Message No 7)")]),
        dict(kind="proc", badge="9", label=["Return STATUS"], out=("Power Automate", [["Notification", "e-mail"]], "file"),
             desc=[("h", "9. Return STATUS"),
                   ("t", "Return SUCCESS to the parent flow. The parent flow sends one e-mail with the AP POLE + GTOPAS result."),
                   ("m", "(Message No 9a / 9b)")]),
        dict(kind="end", label="End"),
        dict(kind="jstart", label="E", newpage=True),
        dict(kind="proc", badge="8", label=["Update result as ERROR", "[RPA 2 - Handle error]"],
             out=("NSP", [["Send status 3", "TB_H_STG_GTOPAS"], ["Run status", "TB_M_SYSTEM"]]),
             desc=[("h", "8. Update result as ERROR  [RPA 2 - Handle error]"),
                   ("t", "One failed = all failed. ALL rows of the run: send status 1 -> 3 (Error), also the rows already done on GTOPAS."),
                   ("t", "Run status = Error with the end time and the failed rows. Error log."),
                   ("m", "(Message No 8)")]),
        dict(kind="proc", badge="9", label=["Return FAILED"], out=("Power Automate", [["Notification", "e-mail"]], "file"),
             desc=[("h", "9. Return STATUS (FAILED)"),
                   ("t", "Return FAILED. The e-mail lists the failed rows. D/S clicks [Re-send last Sync] to send the rows with status 3 again."),
                   ("m", "(Message No 9a / 9b)")]),
        dict(kind="end", label="End"),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", cols([("No", 3), ("Rule", 22), ("Description", 68)]), [
            ("BR1", "What is sent", "Only part + destination rows that NSP added or removed (ACTION ADD / DELETE). NSP decides this when the master is saved; the robot does not compare NSP with GTOPAS."),
            ("BR2", "Order of the interfaces", "XD07 (AP POLE) runs first. XD06 runs only when XD07 returned SUCCESS, or when the run has no AP POLE row."),
            ("BR3", "Rows of the run", "[Sync] takes the waiting rows (status 0) of the Current period. The end-of-month job takes the waiting rows of new parts (OP 4) of the Next period. Both give the rows status 1 and one Run ID."),
            ("BR4", "Fixed values on GTOPAS", "Depot Code 01, Maker Code A, Domestic/Overseas 2, TOPAS Order Type 3, Order Transportation Code 2. P/No. is written with '-'; Destination Code has 7 digits."),
            ("BR5", "Row key on GTOPAS", "Depot Code + P/No. + Destination Code, whatever the order type."),
            ("BR6", "Already done = OK", "ADD of a row that is already there, or DELETE of a row that is not found, counts as OK. So a re-send never makes a double row."),
            ("BR7", "One failed = all failed", "If one row fails, or the login fails, every row of the run gets status 3 (Error). The robot still tries the other rows."),
            ("BR8", "Re-send", "D/S clicks [Re-send last Sync] on XD01; the rows with status 3 are sent again (run type RESEND)."),
            ("BR9", "No period on GTOPAS", "GTOPAS keeps no period. A Next-period ADD sent by the end-of-month job is active on GTOPAS right away."),
        ]),
        ("sec", "B. Scenarios: which change on XD01 reaches GTOPAS"),
        ("grid", cols([("No", 3), ("Change on XD01 (part / destination)", 30), ("Trigger", 16), ("Rows sent", 12), ("Result on GTOPAS", 32)]), [
            ("S1", "Destination added to an active part (XD07 OP 5, Current period)", "[Sync]", "ADD", "New row on WVJA5204"),
            ("S2", "Destination removed from a part (XD07 OP 5, Current period)", "[Sync]", "DELETE", "Row gets MT = DEL"),
            ("S3", "New part with its destinations (XD07 OP 4, Next period)", "End-of-month job", "ADD", "New rows on WVJA5204, live at once"),
            ("S4", "Only Max Case/Day or Pcs/Case changed (XD07 OP 1, 2, 3)", "[Sync]", "None", "XD06 is not started (AP POLE only)"),
            ("S5", "Robot run failed (any row / login)", "[Re-send last Sync]", "Rows with status 3", "Same rows sent again; done rows count as OK"),
        ]),
        ("italic", "(to confirm) Not named in the DR: a part becoming Inactive, an OP 4 part of the Current period, an OP 5 change with only Case/Day or order type, a destination added for the Next period of an existing part."),
        ("sec", "C. Send status of a row (SYNC_STATUS)"),
        ("grid", cols([("Code", 4), ("Status", 12), ("Meaning", 44), ("Set by", 33)]), [
            ("0", "Not Sync", "Row is waiting to be sent", "Save on XD01 / upload XD02, XD03 / batch XD05"),
            ("1", "Uploading", "Row is in a run (has a Run ID)", "[Sync], end-of-month job or rollover"),
            ("2", "Success", "Every row of the run was OK on GTOPAS", "Robot at the end of the run (step 7)"),
            ("3", "Error", "At least one row of the run failed; waits for a re-send", "Robot (step 8) or parent flow when XD07 failed"),
        ]),
        ("sec", "D. Tables used"),
        ("bold", "D1. TB_H_STG_GTOPAS - GTOPAS send queue (NSP). One row per part + destination + action to send."),
        ("grid", TABLE_COLS, [
            ("1", "STG_ID", "BIGINT", "-", "No", "", "Row number of the queue (to confirm: not in the final ERD, key there = Period + P/No + Destination + Action)"),
            ("2", "PERIOD", "CHAR", "6", "No", "PK", "Period of the master row, YYYYMM (GTOPAS itself has no period)"),
            ("3", "ACTION", "VARCHAR", "6", "No", "PK", "ADD = register on GTOPAS, DELETE = MT DEL"),
            ("4", "DEPOT_CODE", "CHAR", "2", "No", "", "Always '01'"),
            ("5", "P_NO", "VARCHAR", "TBD", "No", "PK", "Part No with '-', e.g. 04000-081B0"),
            ("6", "DESTINATION_CODE", "CHAR", "7", "No", "PK", "Destination code, 7 digits"),
            ("7", "MAKER_CODE", "CHAR", "1", "No", "", "Always 'A'"),
            ("8", "DOMESTIC_OVERSEAS", "CHAR", "1", "No", "", "Always '2'"),
            ("9", "TOPAS_ORDER_TYPE", "CHAR", "1", "No", "", "'3' (3 or * to confirm, FB-203)"),
            ("10", "ORDER_TRANSPORTATION_CODE", "CHAR", "1", "No", "", "Always '2'"),
            ("11", "SOURCE", "VARCHAR", "6", "No", "", "Where the change came from: SCREEN / UPLOAD / BATCH"),
            ("12", "UPLOAD_ID", "VARCHAR", "TBD", "Yes", "", "Upload that made the row (to confirm: not used, not in the ERD)"),
            ("13", "SYNC_STATUS", "CHAR", "1", "No", "", "Send status 0 / 1 / 2 / 3 (see C)"),
            ("14", "SYNC_DT", "DATETIME2", "0", "Yes", "", "Run ID = date-time of the [Sync] / job; empty while waiting"),
            ("15", "CREATED_BY / CREATED_DT", "VARCHAR / DATETIME", "20", "No", "", "Who / when the row was written"),
            ("16", "CHANGED_BY / CHANGED_DT", "VARCHAR / DATETIME", "20", "Yes", "", "Who / when the status was last changed (user of [Sync], job, robot)"),
        ]),
        ("bold", "D2. TB_M_SYSTEM - run status of the robot (NSP). One row per robot; columns to confirm."),
        ("grid", TABLE_COLS, [
            ("1", "App ID", "VARCHAR", "TBD", "No", "PK", "Robot key: XD06 (value TBD)"),
            ("2", "Start Time", "DATETIME", "-", "Yes", "", "Start of the last run"),
            ("3", "End Time", "DATETIME", "-", "Yes", "", "End of the last run"),
            ("4", "Status", "VARCHAR", "TBD", "Yes", "", "Uploading -> Success / Error"),
            ("5", "Message", "VARCHAR", "TBD", "Yes", "", "Failed rows of the run (GTOPAS has no file ID)"),
        ]),
        ("bold", "D3. TB_R_LOG_H / TB_R_LOG_D - run log (NSP, Log Monitoring). Columns proposed, to confirm."),
        ("grid", TABLE_COLS, [
            ("1", "PROCESS_ID", "VARCHAR", "TBD", "No", "", "'XD06_RPA_GTOPAS'"),
            ("2", "SYNC_DT", "DATETIME2", "0", "No", "", "Run ID"),
            ("3", "RUN_TYPE", "VARCHAR", "TBD", "No", "", "SYNC / RESEND / SCHEDULE / ROLLOVER"),
            ("4", "STATUS (header)", "VARCHAR", "TBD", "No", "", "SUCCESS / ERROR"),
            ("5", "MESSAGE (detail)", "VARCHAR", "TBD", "Yes", "", "Text of the Logging Message sheet"),
            ("6", "START_DT / END_DT", "DATETIME", "-", "Yes", "", "Start / end of the run"),
        ]),
        ("bold", "D4. GTOPAS screen WVJA5204 Crossdock Master (Supply > Master > Crossdock Master) - fields filled by the robot."),
        ("grid", cols([("No", 3), ("Field on screen", 24), ("ADD", 24), ("DELETE", 24), ("Note", 18)]), [
            ("1", "Depot Code", "01", "search key", ""),
            ("2", "Maker Code", "A", "-", ""),
            ("3", "P/No.", "Part No with '-'", "search key", ""),
            ("4", "Domestic/Overseas", "2", "-", ""),
            ("5", "Destination Code", "7 digits", "search key", ""),
            ("6", "TOPAS Order Type", "3", "-", "3 or * (to confirm)"),
            ("7", "Order Transportation Code", "2", "-", ""),
            ("8", "MT", "-", "DEL", "then confirm"),
            ("9", "Result message", "MZD34006FEI = done", "MZD34006FEI = done", "already in state = OK"),
        ]),
        ("sec", "E. Sample data"),
        ("bold", "E1. TB_H_STG_GTOPAS (fixed values Depot 01, Maker A, Dom/Ovs 2, Order Type 3, Transport 2 on every row)"),
        ("grid", cols([("ID", 3), ("Period", 6), ("Action", 7), ("P/No.", 11), ("Dest.", 7), ("Source", 7), ("Status", 9), ("Run ID (SYNC_DT)", 16), ("Case shown", 27)]), [
            ("101", "202612", "ADD", "04000-081B0", "9718264", "SCREEN", "0 Not Sync", "-", "Destination added on XD01, waits for [Sync]"),
            ("102", "202612", "ADD", "04003-064BZ", "9811110", "SCREEN", "1 Uploading", "2026-12-08 09:15:20", "In the run of [Sync] 08-Dec 09:15"),
            ("103", "202612", "DELETE", "04009-111B0", "9715310", "UPLOAD", "1 Uploading", "2026-12-08 09:15:20", "Same run, destination removed by upload"),
            ("98", "202612", "ADD", "04111-B1A00", "9718264", "SCREEN", "2 Success", "2026-12-05 14:02:11", "Done on GTOPAS"),
            ("99", "202612", "DELETE", "04003-082BZ", "9722D10", "SCREEN", "3 Error", "2026-12-06 10:30:00", "Run failed, waits for [Re-send last Sync]"),
            ("104", "202701", "ADD", "04001-11AB0", "9716110", "BATCH", "1 Uploading", "2026-12-31 22:00:00", "New part (OP 4) Next period, end-of-month job"),
        ]),
        ("bold", "E2. Result of run 2026-12-08 09:15:20 (rows 102, 103)"),
        ("grid", cols([("Case", 4), ("Row 102 ADD", 18), ("Row 103 DELETE", 18), ("Status after run", 18), ("Run status / e-mail", 35)]), [
            ("A", "MZD34006FEI", "MZD34006FEI", "102 = 2, 103 = 2", "Success; e-mail SUCCESS"),
            ("B", "Row already there = OK", "Not found = OK", "102 = 2, 103 = 2", "Success (re-send case)"),
            ("C", "MZD34006FEI", "Failed (GTOPAS error)", "102 = 3, 103 = 3", "Error, message = 04009-111B0 / 9715310; e-mail FAILED"),
            ("D", "Not tried (login failed)", "Not tried", "102 = 3, 103 = 3", "Error; e-mail FAILED"),
            ("E", "XD07 failed first", "-", "102 = 3, 103 = 3 (proposed)", "XD06 not started; e-mail FAILED"),
        ]),
        ("sec", "F. Acceptance criteria (UAT)"),
        ("grid", cols([("No", 3), ("Given / When", 44), ("Then", 46)]), [
            ("AC1", "A destination is added on XD01 and D/S clicks [Sync]; XD07 is SUCCESS", "The part + destination is on WVJA5204 with the fixed values; send status 2; e-mail SUCCESS"),
            ("AC2", "A destination is removed on XD01 and D/S clicks [Sync]", "The GTOPAS row has MT = DEL; send status 2"),
            ("AC3", "Only Max Case/Day is changed on XD01 and [Sync] is clicked", "XD06 does not start; GTOPAS is not touched"),
            ("AC4", "One of two rows fails on GTOPAS", "Both rows get status 3; run status Error; e-mail lists the failed row"),
            ("AC5", "After AC4, D/S clicks [Re-send last Sync]", "Both rows are sent again; the row already done counts as OK; both get status 2"),
            ("AC6", "XD07 (AP POLE) fails in the run", "XD06 is not started; GTOPAS rows of the run get status 3 (proposed)"),
            ("AC7", "End-of-month job with a new part for the Next period", "Its destinations are registered on WVJA5204 the same night"),
        ]),
        ("sec", "G. Points to confirm"),
        ("grid", cols([("No", 3), ("Point", 90)]), [
            ("Q1", "Order XD07 before XD06 (DR) vs XD06 first (older design); and 'XD07 failed -> GTOPAS rows 3' is marked proposed."),
            ("Q2", "Scheduler time TBD (22:00 in rev 0.5); Period Rollover as trigger TBC."),
            ("Q3", "MFA on the robot login (open in MoM 03-Dec)."),
            ("Q4", "Re-send: which rows (status 3 of the last run?), same or new Run ID."),
            ("Q5", "STG_ID / UPLOAD_ID not in the final ERD; SYNC_DT needs date + time (ERD has date)."),
            ("Q6", "TOPAS Order Type '3' or '*' (FB-203)."),
            ("Q7", "TB_M_SYSTEM and log table columns, App ID value, SP names."),
        ]),
    ],
    data_map=[
        dict(title="1. [Sync] (Current period): waiting rows become rows of the run", src="TB_H_STG_GTOPAS (send queue)",
             dst="TB_H_STG_GTOPAS (send queue)", op="Update", desc="NSP, when D/S clicks [Sync]",
             keys=[("Send status", "0 (Not Sync)"), ("Run ID", "empty"), ("Period", "Current"), ("Rollover", "new Cur. (TBC)")],
             src_fields=[("1", "PERIOD"), ("2", "ACTION"), ("3", "P_NO"), ("4", "DESTINATION_CODE"), ("5", "SYNC_STATUS"), ("6", "SYNC_DT")],
             dest=[("5", "SYNC_STATUS", "0 -> 1 (Uploading)"), ("6", "SYNC_DT", "Date-time of the click (Run ID)"),
                   ("-", "CHANGED_BY", "User who clicked [Sync] (XD05BATCH on rollover)"), ("-", "CHANGED_DT", "Today's date-time"),
                   ("-", "Other columns", "Not changed")],
             dkeys=[("Row", "same row")]),
        dict(title="2. End-of-month job (Next period, new part OP 4): waiting rows become rows of the run", src="TB_H_STG_GTOPAS + Kanban header",
             dst="TB_H_STG_GTOPAS (send queue)", op="Update", desc="NSP end-of-month job (time TBD)",
             keys=[("Send status", "0 (Not Sync)"), ("Run ID", "empty"), ("Period", "Next"), ("Part", "new part (OP 4)")],
             src_fields=[("1", "PERIOD"), ("2", "P_NO"), ("3", "DESTINATION_CODE"), ("4", "SYNC_STATUS"), ("5", "SYNC_DT")],
             dest=[("4", "SYNC_STATUS", "0 -> 1 (Uploading)"), ("5", "SYNC_DT", "Date-time of the job, e.g. 2026-12-31 22:00:00"),
                   ("-", "CHANGED_BY", "Job user (TBD)"), ("-", "CHANGED_DT", "Today's date-time")],
             dkeys=[("Row", "same row")]),
        dict(title="3. Scenario ADD: register the part + destination on GTOPAS", src="TB_H_STG_GTOPAS (rows of the run)",
             dst="GTOPAS WVJA5204 Crossdock Master", op="Insert", desc="Robot, one row per part + destination",
             keys=[("Send status", "1 (Uploading)"), ("Run ID", "this run"), ("Action", "ADD")],
             src_fields=[("1", "DEPOT_CODE"), ("2", "MAKER_CODE"), ("3", "P_NO"), ("4", "DOMESTIC_OVERSEAS"), ("5", "DESTINATION_CODE"),
                         ("6", "TOPAS_ORDER_TYPE"), ("7", "ORDER_TRANSPORTATION_CODE")],
             dest=[("1", "Depot Code", "Copied ('01')"), ("2", "Maker Code", "Copied ('A')"), ("3", "P/No.", "Copied, with '-'"),
                   ("4", "Domestic/Overseas", "Copied ('2')"), ("5", "Destination Code", "Copied (7 digits)"),
                   ("6", "TOPAS Order Type", "Copied ('3'; 3 or * to confirm)"), ("7", "Order Transportation Code", "Copied ('2')"),
                   ("-", "Result message", "MZD34006FEI = done; row already there = OK")],
             dkeys=[("Depot Code", "01"), ("P/No.", "Part No"), ("Destination Code", "Destination")]),
        dict(title="4. Scenario DELETE: delete the part + destination on GTOPAS", src="TB_H_STG_GTOPAS (rows of the run)",
             dst="GTOPAS WVJA5204 Crossdock Master", op="Delete", desc="Robot: MT = DEL",
             keys=[("Send status", "1 (Uploading)"), ("Run ID", "this run"), ("Action", "DELETE")],
             src_fields=[("1", "DEPOT_CODE"), ("2", "P_NO"), ("3", "DESTINATION_CODE"), ("4", "ACTION")],
             dest=[("4", "MT", "'DEL' on the row found, then confirm"), ("-", "Result message", "MZD34006FEI = done; row not found = OK")],
             dkeys=[("Depot Code", "01"), ("P/No.", "Part No"), ("Destination Code", "Destination")]),
        dict(title="5. Result SUCCESS: every row OK", src="Result of the robot (step 5c)", dst="TB_H_STG_GTOPAS (send queue)",
             op="Update", desc="Robot, step 7 (SP name TBD)",
             keys=[("Send status", "1 (Uploading)"), ("Run ID", "this run"), ("Condition", "every row OK")],
             src_fields=[("1", "Run ID"), ("2", "Result per row")],
             dest=[("-", "SYNC_STATUS", "1 -> 2 (Success)"), ("-", "CHANGED_BY", "Robot user (TBD)"), ("-", "CHANGED_DT", "Today's date-time"),
                   ("-", "Other columns", "Not changed")],
             dkeys=[("Row", "rows of the run")]),
        dict(title="6. Result ERROR: one failed = all failed", src="Result of the robot / XD07", dst="TB_H_STG_GTOPAS (send queue)",
             op="Update", desc="Robot step 8, or parent flow when XD07 failed",
             keys=[("Send status", "1 (Uploading)"), ("Run ID", "this run"), ("Condition", "any error")],
             src_fields=[("1", "Run ID"), ("2", "Result per row / XD07")],
             dest=[("-", "SYNC_STATUS", "1 -> 3 (Error), also rows already done"), ("-", "CHANGED_BY", "Robot user (TBD)"),
                   ("-", "CHANGED_DT", "Today's date-time")],
             dkeys=[("Row", "ALL rows of the run")]),
        dict(title="7. Run status of XD06 (start and end of the run)", src="Robot run", dst="TB_M_SYSTEM (run status)",
             op="Update", desc="Step 1 start, step 7 / 8 end (columns TBC)",
             keys=[("App ID", "XD06 (value TBD)")],
             src_fields=[("1", "Start / end of the run"), ("2", "Result"), ("3", "Failed rows")],
             dest=[("1", "Start Time", "Step 1: date-time of the start"), ("1", "End Time", "Step 7 / 8: date-time of the end"),
                   ("2", "Status", "Uploading -> Success / Error"), ("3", "Message", "Failed rows (no file for GTOPAS)")],
             dkeys=[("App ID", "XD06")]),
        dict(title="8. Run log (every step)", src="Robot run", dst="TB_R_LOG_H / TB_R_LOG_D", op="Insert",
             desc="Message No of the Logging Message sheet", keys=[],
             src_fields=[("1", "Run ID"), ("2", "Run type"), ("3", "Message No")],
             dest=[("-", "PROCESS_ID", "'XD06_RPA_GTOPAS'"), ("1", "SYNC_DT", "Run ID"), ("2", "RUN_TYPE", "SYNC / RESEND / SCHEDULE / ROLLOVER"),
                   ("-", "STATUS", "SUCCESS / ERROR (header)"), ("3", "MESSAGE", "Text of the Logging Message sheet (detail)"),
                   ("-", "START_DT / END_DT", "Date-time of the step")]),
    ],
    logs=[
        ("1", "Start log", "Info", ["{0} is started.", "{0} : Function name"]),
        ("2", "Get Run Parameter", "Info", ["Executing {0} process", "{0} : Process name", "Exp : SYNC_DT and RUN_TYPE received from the parent flow."]),
        ("3a", "Insert GTOPAS Data to Temp Table", "Info", ["Executing {0} process", "{0} : Process name", "Exp : #TMP_GTOPAS_CROSSDOCK created, {n} row(s) inserted and read; connection closed."]),
        ("3b", "Get GTOPAS Data", "Info", ["Executing {0} process", "{0} : Process name", "Exp : no GTOPAS row in the run. go to end process."]),
        ("4a", "Login GTOPAS", "Info", ["Executing {0} process", "{0} : Process name", "Exp : login success, Crossdock Master opened."]),
        ("4b", "Login GTOPAS", "Error", ["Executing {0} process", "{0} : Process name", "Exp : login or screen failed. stop process."]),
        ("5", "Search GTOPAS Row", "Info", ["Executing {0} process", "{0} : Process name", "Exp : row <P_NO> <DESTINATION_CODE> searched."]),
        ("5a", "Register GTOPAS Row (ADD)", "Info", ["Executing {0} process", "{0} : Process name", "Exp : row <P_NO> <DESTINATION_CODE> registered (MZD34006FEI)."]),
        ("5b", "Delete GTOPAS Row (DELETE)", "Info", ["Executing {0} process", "{0} : Process name", "Exp : row <P_NO> <DESTINATION_CODE> deleted (MZD34006FEI)."]),
        ("5c", "Check Result Message", "Info", ["Executing {0} process", "{0} : Process name", "Exp : row already in the wanted state. counted as OK."]),
        ("5d", "Check Result Message", "Error", ["Executing {0} process", "{0} : Process name", "Exp : row <P_NO> <DESTINATION_CODE> failed: <message>. go to next row."]),
        ("6", "Check All GTOPAS Rows", "Error", ["Executing {0} process", "{0} : Process name", "Exp : GTOPAS ended with {n} failed row(s)."]),
        ("7", "Batch is ended with success", "Info", ["Executing {0} process", "{0} is ended with success"]),
        ("8", "Batch is ended with error", "Error", ["Executing {0} process", "{0} is ended with error"]),
        ("9a", "Return Status to Parent Flow", "Info", ["Executing {0} process", "{0} : Process name", "Exp : STATUS <SUCCESS / FAILED> returned to CDX_SYNC_PARENT."]),
        ("9b", "Send as Email", "Info", ["Executing {0} process", "{0} : Process name", "Exp : notification e-mail sent by the parent flow."]),
        ("10", "Unexpected error", "Critical", ["Unexpected error : {0}", "{0} : Error detail (try-catch). stop process."]),
    ],
)
