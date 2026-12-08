"""UR (business requirement) of XD07 - Interface Cross Dock NSP to AP POLE (RPA), RC01 batch layout.
Source: DR_UISS_XD07_Interface_CrossDock_NSP_to_APPOLE_Batch.xlsx rev 0.11 (MoM 03-Dec-26).
Build:  python3 engine.py xd07_doc.py <RC01 base .xlsx> UR_UISS_XD07_InterfaceCrossDockNSPtoAPPOLE_Batch.xlsx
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
    """NSP -> parent flow -> XD07 robot -> files -> AP POLE; result back to NSP; then XD06."""
    gw = int(W * 0.25)
    lx, mx, rx = X0 + 8, X0 + (W - gw) / 2, X0 + W - gw - 8
    y = Y0 + 10
    cv.shape("rect", lx, y, gw, 32, ["D/S user on XD01", "[Sync] / [Re-send", "last Sync]"], sz=600)
    cv.shape("rect", lx, y + 50, gw, 32, ["End-of-month job", "(new part, Next)"], sz=600)
    cv.group(mx, y - 4, gw, [["Parent: TB_H_STG_", "APPOLE_KANBAN"], ["Child: TB_H_STG_", "APPOLE_EXPORT"]],
             "NSP send queue", item_h=26)
    cv.line([(lx + gw, y + 16), (mx, y + 22)])
    cv.line([(lx + gw, y + 66), (mx, y + 66)])
    cv.text(lx + gw + 2, y + 2, mx - lx - gw - 4, 10, ["0 -> 1"], sz=550, align="ctr")
    cv.shape("rect", rx, y + 4, gw, 36, ["Power Automate", "parent flow", "CDX_SYNC_PARENT"], sz=600)
    cv.line([(mx + gw, y + 22), (rx, y + 22)])
    cv.text(mx + gw + 2, y + 9, rx - mx - gw - 4, 12, ["Run ID"], sz=550, align="ctr")
    y2 = y + 92
    cv.shape("rect", rx, y2, gw, 30, ["1st: XD07 robot", "(AP POLE)"], sz=600)
    cv.line([(rx + gw / 2, y + 40), (rx + gw / 2, y2)])
    cv.group(mx, y2 - 6, gw, [["1 EXPORT_PRE"], ["2 KANBAN"], ["3 EXPORT_POST"]],
             "Upload files (.xls)", kind="file", item_h=16)
    cv.line([(rx, y2 + 15), (mx + gw, y2 + 15)])
    y3 = y2 + 100
    cv.group(mx, y3 - 6, gw, [["Kanban Part Master", "Export CD Master"]], "AP POLE (WLM98010)", item_h=28)
    cv.line([(mx + gw / 2, y2 + 72), (mx + gw / 2, y3 - 6)])
    cv.text(mx - 70, y2 + 76, 66 + gw / 2 - 4, 10, ["upload 1 > 2 > 3"], sz=550, align="r")
    cv.shape("rect", rx, y3, gw, 30, ["Check Log Monitoring", "per file"], sz=600)
    cv.line([(mx + gw, y3 + 15), (rx, y3 + 15)])
    y4 = y3 + 62
    cv.group(lx, y4, gw, [["Send status 2 / 3", "Run status, Log"]], "NSP (result)", item_h=28)
    cv.line([(rx + gw * 0.3, y3 + 30), (rx + gw * 0.3, y4 + 30), (lx + gw, y4 + 30)])
    cv.shape("rect", rx + gw * 0.4, y4 + 46, gw * 0.6, 28, ["2nd: XD06 GTOPAS", "if SUCCESS"], sz=550)
    cv.line([(rx + gw * 0.75, y3 + 30), (rx + gw * 0.75, y4 + 46)])
    return y4 + 84


S_KAN = "Kanban (Parent) = part: Pcs/Case and Max Case/Day. Export (Child) = destination: Max Shipping Box (RCS)."

DOC = dict(
    header=dict(phase="UR", project="Crossdock Optimization (NSP)", block="Crossdock",
                function="XD07 - Interface Cross Dock NSP to AP POLE (RPA)", document="UISS-Batch",
                version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "",
                "Newly created (UR): business requirement from DR XD07 rev 0.11 (MoM 03-Dec-26)")],
    objective=[
        "AP POLE must hold the same cross dock master as NSP. This function sends the changes of the NSP Cross Dock Part Master (XD01) to AP POLE by RPA file upload.",
        "   - Kanban Part Master (Parent, file LLM9Q910): part with Pcs/Case and Max Case/Day.",
        "   - Export Customer Cross Dock Master (Child, file LLM9Q880): part + destination with Max Shipping Box.",
        "   - The files are uploaded in a fixed order so that AP POLE never sees destinations above the part Max.",
        "   - XD07 runs first in the run; XD06 (GTOPAS) follows only when XD07 is successful.",
    ],
    opflow_title="Business process: master change in NSP -> AP POLE Cross Dock Master",
    opflow=opflow,
    inputs=[
        ("Kanban send queue (TB_H_STG_APPOLE_KANBAN)", "DB", "Refer to Data Map", "NSP: part rows (Parent)"),
        ("Export send queue (TB_H_STG_APPOLE_EXPORT)", "DB", "Refer to Data Map", "NSP: destination rows (Child)"),
        ("Template LLM9Q910.xls", "File", "Refer to Data Map", "Template (Parent)"),
        ("Template LLM9Q880.xls", "File", "Refer to Data Map", "Template (Child)"),
        ("Run ID + run type", "Parameter", "Refer to Func Flow", "From the parent flow"),
    ],
    outputs=[
        ("LLM9Q880_<Run ID>_1_EXPORT_PRE.xls", "File", "Refer to Data Map", "AP POLE"),
        ("LLM9Q910_<Run ID>_2_KANBAN.xls", "File", "Refer to Data Map", "AP POLE"),
        ("LLM9Q880_<Run ID>_3_EXPORT_POST.xls", "File", "Refer to Data Map", "AP POLE"),
        ("WLM98010 / Log Monitoring", "Screen", "Refer to Func Flow", "AP POLE"),
        ("Send status in both send queues", "DB", "Refer to Data Map", "NSP: 2 Success / 3 Error"),
        ("Run status TB_M_SYSTEM", "DB", "Refer to Data Map", "NSP"),
        ("Log TB_R_LOG_H / TB_R_LOG_D", "DB", "Refer to Logging Msg", "NSP Log Monitoring"),
    ],
    trigger_intro="Interface Cross Dock NSP to AP POLE (RPA) is triggered by:",
    trigger=[("ODB", "[Sync] / [Re-send last Sync] button on NSP (XD01)"),
             ("Scheduler", "End of month (time TBD): new parts, Next period"),
             ("Order", "First robot of the run; XD06 follows on SUCCESS")],
    notes=[
        S_KAN,
        "One failed = all failed: when one file is rejected the next files are not uploaded and ALL rows of the run get 3 (Error), also rows of files already accepted. D/S clicks [Re-send last Sync].",
        "(to confirm) Scheduler time, MFA of the robot login, Log Monitoring timeout, ROW_ORDER source.",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("t", "The parent flow starts XD07 first in the run.")]),
        dict(kind="proc", badge="1", label=["Start run", "[RPA 1 - Send data]"],
             out=("NSP", [["Run status", "TB_M_SYSTEM"], ["Log", "TB_R_LOG_H / _D"]]),
             desc=[("h", "1. Start run  [RPA 1 - Send data]"),
                   ("t", "The robot writes the start log. The run status of XD07 becomes 'Uploading' with the start time."),
                   ("m", "(Message No 1)")]),
        dict(kind="proc", badge="2", label=["Get run parameter"], inp=("Parent flow", [["Run ID (SYNC_DT)", "Run type"]]),
             desc=[("h", "2. Get run parameter"),
                   ("t", "Run ID = date-time of the [Sync] click or of the job. Run type = SYNC / RESEND / SCHEDULE."),
                   ("m", "(Message No 2)")]),
        dict(kind="proc", badge="3a", label=["Read part rows", "(Parent)"], inp=("NSP", [["Kanban send queue", "TB_H_STG_APPOLE_KANBAN"]]),
             desc=[("h", "3a. Read part rows of the run (Parent)"),
                   ("t", "Rows with send status 1 and the Run ID of this run, OPERATION_TYPE 1, 2, 3, 4. The part row of OP 5 (Child only) is not sent."),
                   ("m", "(Message No 3a)")]),
        dict(kind="proc", badge="3b", label=["Read destination rows", "(Child)"], inp=("NSP", [["Export send queue", "TB_H_STG_APPOLE_EXPORT"]]),
             desc=[("h", "3b. Read destination rows of the run (Child)"),
                   ("t", "Rows with send status 1 and the Run ID, each joined to its part row (Period, Part No, Run ID). Each row gets its file: 1 EXPORT_PRE when the part Max goes down (OP 1), else 3 EXPORT_POST."),
                   ("m", "(Message No 3b)")]),
        dict(kind="dec", badge="3c", label=["Any row?"], side="jump", jump="C", side_lab="N",
             desc=[("t", "If no part and no destination row: go to 8 (C)."), ("m", "(Message No 3c)")]),
        dict(kind="proc", badge="3d", label=["Check part in AP POLE"],
             desc=[("h", "3d. Check data in AP POLE (from OPERATION_TYPE)"),
                   ("t", "OP 4 (new part): not in AP POLE, insert new data (Message No 3d)."),
                   ("t", "OP 1, 2, 3, 5: in AP POLE, update data (Message No 3e).")]),
        dict(kind="proc", badge="4", label=["Create upload files"],
             out=("Upload files", [["1 EXPORT_PRE"], ["2 KANBAN"], ["3 EXPORT_POST"]], "file"),
             desc=[("h", "4. Create upload files"),
                   ("t", "Copy the templates and fill from row 4: file 1 EXPORT_PRE (Child, Max down), file 2 KANBAN (Parent), file 3 EXPORT_POST (Child, other). A file without rows is not made."),
                   ("m", "(Message No 4 / 4e)")]),
        dict(kind="proc", badge="5", label=["Login AP POLE"],
             desc=[("h", "5. Login AP POLE"), ("t", "Log in with the robot user and open menu Master."), ("m", "(Message No 5a)")]),
        dict(kind="dec", label=["Login OK?"], side="error", side_lab="N",
             desc=[("t", "If failed: go to E (RPA 2 - Handle error)."), ("m", "(Message No 5b)")]),
        dict(kind="proc", badge="6", id="6", label=["Upload next file"], keep_next=4,
             out=("AP POLE", [["WLM98010", "Common upload"]]),
             desc=[("h", "6. Upload next file"),
                   ("t", "Upload on WLM98010 in the order 1 > 2 > 3 (Report Type LM9Q870 for files 1 / 3, LM9Q900 for file 2)."),
                   ("m", "(Message No 6)")]),
        dict(kind="proc", badge="7", id="7", label=["Check upload result", "[RPA 3 - Check log status]"],
             desc=[("h", "7. Check upload result  [RPA 3 - Check log status]"),
                   ("t", "Search Log Monitoring (robot user, today, function ID) and read the file status."), ("m", "(Message No 7a)"),
                   ("t", "Still processing: wait and search again (timeout TBD = error)."), ("m", "(Message No 7b)")]),
        dict(kind="dec", label=["File Success?"], side="error", side_lab="N",
             desc=[("t", "Success: Message No 7c. Error: the next files are not uploaded, go to E (RPA 2). Files already uploaded stay in AP POLE."),
                   ("m", "(Message No 7d)")]),
        dict(kind="dec", label=["Next file?"], side="loop", loop_to="6", side_lab="Y", down="N", loop_x=18,
             desc=[("t", "If a next file exists: go to 6, else go to 8.")]),
        dict(kind="proc", badge="8", label=["Update result", "as SUCCESS"], jin=("r", "C"),
             out=("NSP", [["Send status 2", "KANBAN / EXPORT"], ["Run status", "TB_M_SYSTEM"]]),
             desc=[("h", "8. Update result as SUCCESS"),
                   ("t", "Every file is Success on Log Monitoring. Rows of the run: send status 1 -> 2 (Success). Run status = Success, Message = file names. End log. Run without rows: run status only."),
                   ("m", "(Message No 8)")]),
        dict(kind="proc", badge="9", label=["Return STATUS"],
             desc=[("h", "9. Return STATUS"),
                   ("t", "Return SUCCESS to the parent flow; it starts XD06 when the run has GTOPAS rows."), ("m", "(Message No 9)")]),
        dict(kind="end", label="End"),
        dict(kind="jstart", label="E", newpage=True),
        dict(kind="proc", badge="10", label=["Update result as ERROR", "[RPA 2 - Handle error]"],
             out=("NSP", [["Send status 3", "KANBAN / EXPORT"], ["Run status", "TB_M_SYSTEM"]]),
             desc=[("h", "10. Update result as ERROR  [RPA 2 - Handle error]"),
                   ("t", "One failed = all failed. ALL rows of the run: send status 1 -> 3 (Error), also rows of files already uploaded."),
                   ("t", "Run status = Error, Message = file name + error. Error log."), ("m", "(Message No 10)")]),
        dict(kind="proc", badge="9", label=["Return FAILED"],
             desc=[("h", "9. Return STATUS (FAILED)"),
                   ("t", "Return FAILED. XD06 is not started; the GTOPAS rows of the run get status 3 (proposed). D/S re-sends the rows with status 3."),
                   ("m", "(Message No 9)")]),
        dict(kind="end", label="End"),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", cols([("No", 3), ("Rule", 22), ("Description", 68)]), [
            ("BR1", "Two masters in AP POLE", S_KAN),
            ("BR2", "What is sent", "Only part and destination rows that changed in NSP (save on XD01, upload XD02 / XD03, batch XD05). NSP decides the OPERATION_TYPE when the master is saved."),
            ("BR3", "Rows of the run", "[Sync] takes the waiting rows (status 0) of the Current period with OPERATION_TYPE 1, 2, 3, 5. The end-of-month job takes the waiting rows of new parts (OP 4) of the Next period. Both give status 1 and one Run ID."),
            ("BR4", "Upload order", "File 1 EXPORT_PRE > file 2 KANBAN > file 3 EXPORT_POST. AP POLE checks that the destinations of a part never total more than its Max; so lower destinations go before a lower Max, and a higher Max goes before higher destinations."),
            ("BR5", "Inside an Export file", "Per part, rows going down come before rows going up or new (ROW_ORDER 1 / 2; source of 'value last sent' to confirm)."),
            ("BR6", "Part No format", "Kanban file: Part No with '-'. Export file: Part No without '-'."),
            ("BR7", "One record failed = file failed", "AP POLE saves no row of a file with one wrong record. The robot stops; the next files are not uploaded."),
            ("BR8", "One failed = all failed", "Any error (login, file rejected, timeout, robot error) sets ALL rows of the run to 3 (Error). XD06 is not started."),
            ("BR9", "Re-send", "D/S clicks [Re-send last Sync] on XD01; the rows with status 3 are sent again (run type RESEND). AP POLE merges, so a file accepted before is safe to send again."),
        ]),
        ("sec", "B. Scenarios by OPERATION_TYPE (set by NSP per part)"),
        ("grid", cols([("OP", 3), ("Change on XD01", 24), ("Trigger", 12), ("In AP POLE", 11), ("Files uploaded (order)", 20), ("Why", 23)]), [
            ("1", "Max Case/Day down", "[Sync], Current", "exists: update", "1 EXPORT_PRE > 2 KANBAN", "Destinations lowered before the part Max"),
            ("2", "Max Case/Day up", "[Sync], Current", "exists: update", "2 KANBAN > 3 EXPORT_POST", "Part Max raised before the destinations"),
            ("3", "Max same, Pcs/Case changed", "[Sync], Current", "exists: update", "2 KANBAN > 3 EXPORT_POST (only if destination rows)", "Part row changes"),
            ("4", "New part", "End-of-month job, Next", "not exist: insert", "2 KANBAN > 3 EXPORT_POST", "AP POLE learns the part first"),
            ("5", "Child only: destination Case/Day, added or removed", "[Sync], Current", "exists: update", "3 EXPORT_POST only", "Part row unchanged, kept only for the join"),
        ]),
        ("italic", "(to confirm) No trigger in the DR for OP 4 rows of the Current period and OP 1 / 2 / 3 / 5 rows of the Next period."),
        ("sec", "C. Send status of a row (SYNC_STATUS), both send queues"),
        ("grid", cols([("Code", 4), ("Status", 12), ("Meaning", 44), ("Set by", 33)]), [
            ("0", "Not Sync", "Row is waiting to be sent", "Save on XD01 / upload XD02, XD03 / batch XD05"),
            ("1", "Uploading", "Row is in a run (has a Run ID)", "[Sync] or end-of-month job"),
            ("2", "Success", "Every file of the run was Success on Log Monitoring", "Robot at the end of the run (step 8)"),
            ("3", "Error", "One file / step failed; waits for a re-send", "Robot (step 10)"),
        ]),
        ("sec", "D. Tables used"),
        ("bold", "D1. TB_H_STG_APPOLE_KANBAN - Kanban send queue (Parent, NSP). One row per part + period + action."),
        ("grid", TABLE_COLS, [
            ("1", "STG_ID", "BIGINT", "-", "No", "", "Row number of the queue (to confirm: not in the final ERD)"),
            ("2", "PERIOD", "CHAR", "6", "No", "PK", "Period YYYYMM; file shows Effective Month / Year"),
            ("3", "ACTION", "VARCHAR", "6", "No", "PK", "ADD / EDIT; KEEP = part row of OP 5, not uploaded"),
            ("4", "PART_STATUS", "VARCHAR", "10", "No", "", "Status of the part on XD01"),
            ("5", "OPERATOR_ID", "CHAR", "2", "No", "", "AP POLE operator, e.g. 'P6'"),
            ("6", "PART_NO", "VARCHAR", "14", "No", "PK", "Part No with '-', e.g. 04000-081B0"),
            ("7", "PART_NAME", "VARCHAR", "60", "No", "", "Part name"),
            ("8", "SHIPPING_BOX_QTY", "NUMBER", "5", "No", "", "Pcs/Case"),
            ("9", "MAX_SHIPPING_BOX_QTY", "NUMBER", "5", "No", "", "Max Case/Day of the part"),
            ("10", "MAX_ALLOWANCE_QTY", "NUMBER", "9", "No", "", "Kept in NSP, not written to the file"),
            ("11", "OPERATION_TYPE", "NUMBER", "1", "No", "", "1 Max down / 2 Max up / 3 Max same / 4 New part / 5 Child only"),
            ("12", "SOURCE / UPLOAD_ID", "VARCHAR", "6 / 4", "No / Yes", "", "Where the change came from (UPLOAD_ID to confirm, not in the ERD)"),
            ("13", "SYNC_STATUS", "CHAR", "1", "No", "", "Send status 0 / 1 / 2 / 3 (see C)"),
            ("14", "SYNC_DT", "DATETIME2", "0", "Yes", "", "Run ID; empty while waiting"),
            ("15", "CREATED_BY / _DT, CHANGED_BY / _DT", "VARCHAR / DATETIME", "20", "No / Yes", "", "Who / when written and last changed"),
        ]),
        ("bold", "D2. TB_H_STG_APPOLE_EXPORT - Export send queue (Child, NSP). One row per part + destination + buyer-PD + order type + action."),
        ("grid", TABLE_COLS, [
            ("1", "STG_ID", "BIGINT", "-", "No", "", "Row number of the queue (to confirm: not in the final ERD)"),
            ("2", "PERIOD", "CHAR", "6", "No", "PK", "Period YYYYMM (join to the part row)"),
            ("3", "NSP_PART_NO", "VARCHAR", "14", "No", "", "Join to the part row (to confirm: naming reversed vs ERD)"),
            ("4", "DEST_CODE", "CHAR", "7", "No", "PK", "Destination code"),
            ("5", "ACTION", "VARCHAR", "6", "No", "PK", "ADD / EDIT / DELETE"),
            ("6", "PART_NO", "VARCHAR", "14", "No", "PK", "Part No written to the file without '-'"),
            ("7", "BUYER_PD", "CHAR", "8", "No", "PK", "Buyer-PD, e.g. 97153-10"),
            ("8", "ORDER_TYPE", "VARCHAR", "2", "No", "PK", "Order type of the destination"),
            ("9", "TRANSPORT_CODE", "CHAR", "1", "No", "", "Always '2'"),
            ("10", "MAX_SHIPPING_BOX_RCS", "NUMBER", "5", "No", "", "Case/Day of the destination; 0 = delete (to confirm)"),
            ("11", "SOURCE / UPLOAD_ID", "VARCHAR", "6 / 4", "No / Yes", "", "Where the change came from"),
            ("12", "SYNC_STATUS / SYNC_DT", "CHAR / DATETIME2", "1 / 0", "No / Yes", "", "Send status and Run ID"),
            ("13", "CREATED_BY / _DT, CHANGED_BY / _DT", "VARCHAR / DATETIME", "20", "No / Yes", "", "Who / when written and last changed"),
        ]),
        ("bold", "D3. TB_M_SYSTEM (run status, App ID XD07, columns to confirm) and TB_R_LOG_H / _D (log, PROCESS_ID 'XD07_RPA_APPOLE')."),
        ("grid", TABLE_COLS, [
            ("1", "App ID", "VARCHAR", "TBD", "No", "PK", "Robot key: XD07 (value TBD)"),
            ("2", "Start Time / End Time", "DATETIME", "-", "Yes", "", "Start / end of the last run"),
            ("3", "Status", "VARCHAR", "TBD", "Yes", "", "Uploading -> Success / Error"),
            ("4", "Message", "VARCHAR", "TBD", "Yes", "", "File names of the run; on error + error message"),
            ("5", "Log: SYNC_DT, RUN_TYPE, STATUS, MESSAGE", "-", "-", "-", "", "Run ID, SYNC / RESEND / SCHEDULE, SUCCESS / ERROR, Logging Message text"),
        ]),
        ("bold", "D4. Upload file layouts (data from row 4)"),
        ("grid", cols([("Col", 4), ("LLM9Q910 KANBAN (Parent)", 30), ("Col", 4), ("LLM9Q880 EXPORT (Child)", 30), ("Note", 24)]), [
            ("A", "Effective Month (MM of Period)", "A", "Effective Month", "Period 202612 -> 12"),
            ("B", "Effective Year (YYYY)", "B", "Effective Year", "-> 2026"),
            ("C", "Operator ID", "C", "Part No. (without '-')", ""),
            ("D", "Part No. (with '-')", "D", "Shipping Box Qty = blank", ""),
            ("E", "Part Name", "E", "Max Shipping Box by Part No. = blank", ""),
            ("F", "Shipping Box Qty (Pcs/Case)", "F", "Buyer-PD", ""),
            ("G", "Max Shipping Box Qty (Max Case/Day)", "G", "Order Type", ""),
            ("H", "Max Allowance Qty = blank", "H", "Transport Code ('2')", ""),
            ("I-AB", "Packing / Pallet ... Outer-Qty = blank", "I", "Max Shipping Box (RCS)", "file 1 shows '0' (to confirm)"),
            ("", "", "J-K", "Max Allowance Qty, Packing/Pallet Type = blank", ""),
        ]),
        ("sec", "E. Sample data (Run ID 2026-12-08 09:15:20 unless stated)"),
        ("bold", "E1. TB_H_STG_APPOLE_KANBAN"),
        ("grid", cols([("ID", 3), ("Period", 6), ("Action", 6), ("Part No", 11), ("Pcs/Case", 7), ("Max", 6), ("OP", 4), ("Status", 9), ("Run ID", 15), ("Case shown", 25)]), [
            ("201", "202612", "EDIT", "04000-081B0", "30", "8 (was 10)", "1", "1 Uploading", "2026-12-08 09:15:20", "Max down: file 1 then file 2"),
            ("202", "202612", "EDIT", "04003-064BZ", "40", "45 (was 41)", "2", "1 Uploading", "2026-12-08 09:15:20", "Max up: file 2 then file 3"),
            ("203", "202612", "KEEP", "04009-111B0", "18", "39", "5", "1 Uploading", "2026-12-08 09:15:20", "Child only: not uploaded, join only"),
            ("190", "202612", "EDIT", "04111-B1A00", "24 (was 20)", "25", "3", "2 Success", "2026-12-05 14:02:11", "Pcs/Case change, done"),
            ("204", "202612", "EDIT", "04003-082BZ", "29", "40 (was 44)", "1", "0 Not Sync", "-", "Saved on XD01, waits for [Sync]"),
            ("205", "202701", "ADD", "04001-11AB0", "15", "20", "4", "1 Uploading", "2026-12-31 22:00:00", "New part, end-of-month job"),
        ]),
        ("bold", "E2. TB_H_STG_APPOLE_EXPORT (buyer-PD / order type shortened)"),
        ("grid", cols([("ID", 3), ("Part No", 11), ("Dest.", 7), ("Action", 6), ("RCS", 8), ("Header OP", 6), ("File", 12), ("Status", 9), ("Case shown", 31)]), [
            ("301", "04000081B0", "9718264", "EDIT", "6 -> 5", "1", "1 EXPORT_PRE", "1 Uploading", "Max 10 -> 8: destinations lowered first"),
            ("302", "04000081B0", "9811110", "DELETE", "1 -> 0", "1", "1 EXPORT_PRE", "1 Uploading", "Destination removed (0 = delete, to confirm)"),
            ("303", "04003064BZ", "9722D10", "EDIT", "20 -> 24", "2", "3 EXPORT_POST", "1 Uploading", "Raised after the new Max 45"),
            ("304", "04009111B0", "9715310", "ADD", "14", "5", "3 EXPORT_POST", "1 Uploading", "Destination added, part row KEEP"),
            ("305", "0400111AB0", "9716110", "ADD", "20", "4", "3 EXPORT_POST", "1 Uploading", "New part (run 2026-12-31 22:00:00)"),
        ]),
        ("bold", "E3. Result of run 2026-12-08 09:15:20 (files 1, 2, 3)"),
        ("grid", cols([("Case", 4), ("File 1", 14), ("File 2", 14), ("File 3", 14), ("Status of rows 201-203, 301-304", 22), ("Next", 25)]), [
            ("A", "Success", "Success", "Success", "2 Success", "XD06 starts if GTOPAS rows"),
            ("B", "Success", "Error (record wrong)", "not uploaded", "3 Error (also file 1 rows)", "XD06 not started; e-mail FAILED; re-send"),
            ("C", "still processing > timeout", "not uploaded", "not uploaded", "3 Error", "Same as B"),
            ("D", "not tried (login failed)", "-", "-", "3 Error", "Same as B"),
        ]),
        ("sec", "F. Acceptance criteria (UAT)"),
        ("grid", cols([("No", 3), ("Given / When", 44), ("Then", 46)]), [
            ("AC1", "Max Case/Day of a part is lowered on XD01 and [Sync] is clicked", "File 1 EXPORT_PRE is uploaded before file 2 KANBAN; AP POLE accepts both; rows status 2"),
            ("AC2", "Max Case/Day is raised", "File 2 KANBAN is uploaded before file 3 EXPORT_POST"),
            ("AC3", "Only a destination Case/Day changes (OP 5)", "Only file 3 is made; the part row is not uploaded but gets the run result"),
            ("AC4", "A run has no part / destination row", "No file, no login; run status Success; XD06 may start"),
            ("AC5", "File 2 is rejected on Log Monitoring", "File 3 is not uploaded; all rows of the run status 3; XD06 not started; e-mail FAILED"),
            ("AC6", "After AC5, D/S clicks [Re-send last Sync]", "Files are made again from the rows with status 3 and uploaded in order; status 2"),
            ("AC7", "End-of-month job with a new part (OP 4)", "Part inserted in Kanban Part Master, then its destinations in Export CD Master"),
        ]),
        ("sec", "G. Points to confirm"),
        ("grid", cols([("No", 3), ("Point", 90)]), [
            ("Q1", "Order XD07 before XD06 (DR) vs XD06 first (older design)."),
            ("Q2", "Scheduler time TBD (22:00 in rev 0.5) and SP name of the end-of-month job."),
            ("Q3", "MFA on the AP POLE robot login; Log Monitoring timeout and function ID."),
            ("Q4", "ROW_ORDER needs the 'value last sent' (source TBD; not kept in the ERD)."),
            ("Q5", "File 1 column I: lowered value or always 0; 0 = delete TBC."),
            ("Q6", "Re-send: which rows, same or new Run ID (the file names carry the Run ID)."),
            ("Q7", "STG_ID / UPLOAD_ID not in the ERD; MAX_SHIPPING_BOX_RCS vs ERD MAX_SHIPPING_BOX_PCS; PART_NO / NSP_PART_NO meaning; SYNC_DT needs time; BUYER_PD length 8."),
            ("Q8", "Rows with no trigger: OP 4 Current period, OP 1 / 2 / 3 / 5 Next period."),
        ]),
    ],
    data_map=[
        dict(title="1. [Sync] (Current, OP 1, 2, 3, 5): waiting part rows become rows of the run", src="TB_H_STG_APPOLE_KANBAN",
             dst="TB_H_STG_APPOLE_KANBAN", op="Update", desc="NSP, when D/S clicks [Sync]",
             keys=[("Send status", "0 (Not Sync)"), ("Run ID", "empty"), ("Period", "Current"), ("OP type", "1, 2, 3, 5")],
             src_fields=[("1", "PART_NO"), ("2", "PERIOD"), ("3", "OPERATION_TYPE"), ("4", "SYNC_STATUS"), ("5", "SYNC_DT")],
             dest=[("4", "SYNC_STATUS", "0 -> 1 (Uploading)"), ("5", "SYNC_DT", "Date-time of the click (Run ID)"),
                   ("-", "CHANGED_BY / _DT", "User who clicked, today's date-time")],
             dkeys=[("Row", "same row")]),
        dict(title="2. [Sync]: waiting destination rows (part row OP 1, 2, 3, 5) become rows of the run", src="TB_H_STG_APPOLE_EXPORT",
             dst="TB_H_STG_APPOLE_EXPORT", op="Update", desc="NSP, when D/S clicks [Sync]",
             keys=[("Send status", "0 (Not Sync)"), ("Run ID", "empty"), ("Period", "Current"), ("Part row OP", "1, 2, 3, 5")],
             src_fields=[("1", "NSP_PART_NO"), ("2", "DEST_CODE"), ("3", "SYNC_STATUS"), ("4", "SYNC_DT")],
             dest=[("3", "SYNC_STATUS", "0 -> 1 (Uploading)"), ("4", "SYNC_DT", "Same Run ID as the part rows")],
             dkeys=[("Row", "same row")]),
        dict(title="3. End-of-month job (Next, new part OP 4): part and destination rows become rows of the run",
             src="KANBAN + EXPORT send queues", dst="KANBAN + EXPORT send queues", op="Update", desc="NSP end-of-month job (time TBD)",
             keys=[("Send status", "0 (Not Sync)"), ("Run ID", "empty"), ("Period", "Next"), ("OP type", "4")],
             src_fields=[("1", "SYNC_STATUS"), ("2", "SYNC_DT")],
             dest=[("1", "SYNC_STATUS", "0 -> 1 (Uploading)"), ("2", "SYNC_DT", "Date-time of the job, e.g. 2026-12-31 22:00:00"),
                   ("-", "CHANGED_BY", "Job user (TBD)")],
             dkeys=[("Row", "same row")]),
        dict(title="4. Part rows -> file 2 KANBAN (LLM9Q910_<Run ID>_2_KANBAN.xls), OP 1, 2, 3, 4", src="TB_H_STG_APPOLE_KANBAN (run)",
             dst="LLM9Q910 file, from row 4", op="Insert", desc="Sorted by Period, Part No",
             keys=[("Send status", "1 (Uploading)"), ("Run ID", "this run"), ("OP type", "1, 2, 3, 4")],
             src_fields=[("1", "PERIOD"), ("2", "OPERATOR_ID"), ("3", "PART_NO"), ("4", "PART_NAME"), ("5", "SHIPPING_BOX_QTY"), ("6", "MAX_SHIPPING_BOX_QTY")],
             dest=[("1", "Effective Month (A)", "Month of the Period, e.g. 12"), ("1", "Effective Year (B)", "Year of the Period, e.g. 2026"),
                   ("2", "Operator ID (C)", "Copied"), ("3", "Part No. (D)", "Copied, with '-'"), ("4", "Part Name (E)", "Copied"),
                   ("5", "Shipping Box Qty (F)", "Copied (Pcs/Case)"), ("6", "Max Shipping Box Qty (G)", "Copied (Max Case/Day)"),
                   ("-", "H to AB", "Blank")],
             dkeys=[("AP POLE key", "Year, Month, Part, region")]),
        dict(title="5. Destination rows -> file 1 EXPORT_PRE (part OP 1) / file 3 EXPORT_POST (other)", src="TB_H_STG_APPOLE_EXPORT (run)",
             dst="LLM9Q880 file, from row 4", op="Insert", desc="Sorted by Period, Part, down before up",
             keys=[("Send status", "1 (Uploading)"), ("Run ID", "this run"), ("File 1", "part row OP 1"), ("File 3", "part row OP 2-5")],
             src_fields=[("1", "PERIOD"), ("2", "PART_NO"), ("3", "BUYER_PD"), ("4", "ORDER_TYPE"), ("5", "TRANSPORT_CODE"), ("6", "MAX_SHIPPING_BOX_RCS")],
             dest=[("1", "Effective Month / Year (A, B)", "From the Period"), ("2", "Part No. (C)", "Copied, without '-'"),
                   ("-", "D, E", "Blank"), ("3", "Buyer-PD (F)", "Copied"), ("4", "Order Type (G)", "Copied"),
                   ("5", "Transport Code (H)", "Copied ('2')"), ("6", "Max Shipping Box RCS (I)", "Copied (file 1 '0' to confirm)"),
                   ("-", "J, K", "Blank")],
             dkeys=[("Row order", "1 down, 2 up / new")]),
        dict(title="6. Upload to AP POLE (WLM98010), result on Log Monitoring", src="Files 1 / 2 / 3", dst="AP POLE Kanban Part / Export CD Master",
             op="Merge", desc="Order 1 > 2 > 3",
             keys=[("Report Type", "LM9Q870 (1, 3)"), ("", "LM9Q900 (2)")],
             src_fields=[("1", "File 2 KANBAN"), ("2", "Files 1 / 3 EXPORT")],
             dest=[("1", "Kanban Part Master", "Part found = update, not found = insert"), ("2", "Export Customer CD Master", "Rows of the file (merge rule to confirm)"),
                   ("-", "Validation", "One failed record = no row of the file saved"), ("-", "Result", "Log Monitoring status per file")]),
        dict(title="7. Result SUCCESS / ERROR of the run", src="Result of Log Monitoring (step 7)", dst="KANBAN + EXPORT send queues",
             op="Update", desc="Robot step 8 / 10 (SP name TBD)",
             keys=[("Send status", "1 (Uploading)"), ("Run ID", "this run")],
             src_fields=[("1", "Result per file")],
             dest=[("1", "SYNC_STATUS", "All files Success: 1 -> 2; any error: 1 -> 3 (all rows)"),
                   ("-", "CHANGED_BY", "Robot user (TBD)"), ("-", "CHANGED_DT", "Today's date-time")],
             dkeys=[("Row", "ALL rows of the run")]),
        dict(title="8. Run status of XD07 and run log", src="Robot run", dst="TB_M_SYSTEM / TB_R_LOG_H / _D", op="Update / Insert",
             desc="Start (step 1), end (step 8 / 10), every step (log)", keys=[("App ID", "XD07 (TBD)")],
             src_fields=[("1", "Start / end"), ("2", "Result"), ("3", "File names")],
             dest=[("1", "Start Time / End Time", "Date-time of start / end"), ("2", "Status", "Uploading -> Success / Error"),
                   ("3", "Message", "File names; on error + error message"), ("-", "Log", "PROCESS_ID 'XD07_RPA_APPOLE', Run ID, run type, message")],
             dkeys=[("App ID", "XD07")]),
    ],
    logs=[
        ("1", "Start log", "Info", ["{0} is started.", "{0} : Function name"]),
        ("2", "Get Run Parameter", "Info", ["Executing {0} process", "{0} : Process name", "Exp : SYNC_DT and RUN_TYPE received from the parent flow."]),
        ("3a", "Insert Header Data (Parent) to Temp Table", "Info", ["Executing {0} process", "{0} : Process name", "Exp : #TMP_APPOLE_UPLOAD_KANBAN created, {n} header row(s) inserted."]),
        ("3b", "Insert Detail Data (Child) to Temp Table", "Info", ["Executing {0} process", "{0} : Process name", "Exp : #TMP_APPOLE_UPLOAD_EXPORT created, {n} detail row(s) inserted."]),
        ("3c", "Get AP POLE Data", "Info", ["Executing {0} process", "{0} : Process name", "Exp : no AP POLE row in the run. go to end process (proposed)."]),
        ("3d", "Check Data in AP POLE", "Info", ["Executing {0} process", "{0} : Process name", "Exp : {n} part(s) not exist in AP POLE (OPERATION_TYPE 4). insert new data."]),
        ("3e", "Check Data in AP POLE", "Info", ["Executing {0} process", "{0} : Process name", "Exp : {n} part(s) exist in AP POLE (OPERATION_TYPE 1, 2, 3, 5). update data."]),
        ("4", "Create Upload Files", "Info", ["Executing {0} process", "{0} : Process name", "Exp : file <FILE_NAME> created with {n} row(s)."]),
        ("4e", "Close DB Connection", "Info", ["Executing {0} process", "{0} : Process name", "Exp : DB connection closed, temp tables dropped."]),
        ("5a", "Login AP POLE", "Info", ["Executing {0} process", "{0} : Process name", "Exp : login success."]),
        ("5b", "Login AP POLE", "Error", ["Executing {0} process", "{0} : Process name", "Exp : login failed. stop process."]),
        ("6", "Upload File", "Info", ["Executing {0} process", "{0} : Process name", "Exp : MLM90001AINF: <FILE_NAME> is being processed."]),
        ("7a", "Check Upload Result", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Log Monitoring searched for <FILE_NAME>."]),
        ("7b", "Check Upload Result", "Info", ["Executing {0} process", "{0} : Process name", "Exp : <FILE_NAME> still processing. wait and search again."]),
        ("7c", "Check Upload Result", "Info", ["Executing {0} process", "{0} : Process name", "Exp : <FILE_NAME> processed successfully."]),
        ("7d", "Check Upload Result", "Error", ["Executing {0} process", "{0} : Process name", "Exp : <FILE_NAME> failed: <error>. no row saved, next files not uploaded."]),
        ("8", "Batch is ended with success", "Info", ["Executing {0} process", "{0} is ended with success"]),
        ("9", "Return Status to Parent Flow", "Info", ["Executing {0} process", "{0} : Process name", "Exp : STATUS <SUCCESS / FAILED> returned to CDX_SYNC_PARENT."]),
        ("10", "Batch is ended with error", "Error", ["Executing {0} process", "{0} is ended with error"]),
        ("11", "Unexpected error", "Critical", ["Unexpected error : {0}", "{0} : Error detail (try-catch). stop process."]),
    ],
)
