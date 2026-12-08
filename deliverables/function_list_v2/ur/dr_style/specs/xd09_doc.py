"""UR (business requirement) of XD09 - Mapping Customer Order PO (ASN draft), RC01 batch layout.
Source: DR XD09_UISS_Batch_MappingCustomerOrderPO rev 0.1 (11-Nov-26, FID) Zsi Zsi), incl. sheet Simulasi_v3.
Build:  python3 engine.py xd09_doc.py <RC01 base .xlsx> UR_UISS_XD09_MappingCustomerOrderPO_Batch.xlsx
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
USER_ACTION = "User : Check Log Monitoring, then press [Generate Draft] again"


def _patch_log_actions():
    """The engine writes the RPA user action on Error rows; this batch is started by the user (DR: inform through log)."""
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
    cv.shape("rect", mx, y + 6, gw, 30, ["ASN Cross Dock Creation (XD10)", "[Generate Draft] (to confirm)"], sz=600)
    cv.group(lx, y + 56, gw, [["Customer order", "(H0253, from XD08)"],
                              ["Cross dock PO", "(PRA Daily Order)"],
                              ["PCS per case", "(Part Candidate)"],
                              ["Case label number", "(Case Label Seq)"]], "NSP (input)", item_h=26)
    cv.shape("rect", mx, y + 90, gw, 54, ["XD09 batch", "Mapping Customer Order PO", "(ASN draft)"], sz=600)
    cv.line([(mx + gw / 2, y + 36), (mx + gw / 2, y + 90)])
    cv.line([(lx + gw, y + 112), (mx, y + 112)])
    cv.text(lx + gw + 2, y + 98, mx - lx - gw - 4, 12, ["read"], sz=550, align="ctr")
    cv.group(rx, y + 56, gw, [["ASN draft header", "TB_R_INSTRUCTION_H"],
                              ["ASN draft detail", "TB_R_INSTRUCTION_D"],
                              ["Order line", "PO mapped = Y"]], "NSP (output)", item_h=26)
    cv.line([(mx + gw, y + 112), (rx, y + 112)])
    cv.text(mx + gw + 2, y + 98, rx - mx - gw - 4, 12, ["write"], sz=550, align="ctr")
    y2 = y + 200
    cv.shape("rect", rx, y2, gw, 36, ["XD10 Create / Submit ASN", "XD11 Change Order Number"], sz=600)
    cv.line([(rx + gw / 2, y + 56 + 3 * 26 + 24), (rx + gw / 2, y2)])
    cv.text(rx + gw / 2 + 4, y2 - 18, gw / 2, 10, ["used by"], sz=550)
    cv.group(mx, y2 - 4, gw, [["Log Header / Detail", "TB_R_LOG_H / _D"]], "NSP log", item_h=26)
    cv.line([(mx + gw / 2, y + 144), (mx + gw / 2, y2 - 4)])
    return y2 + 54


DOC = dict(
    header=dict(phase="UR", project="Cross Dock", block="Transaction",
                function="XD09 - Mapping Customer Order PO (ASN draft)", document="UISS-Batch",
                version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "", "Newly created (UR): business requirement from DR XD09 rev 0.1")],
    objective=[
        "The supplier must ship cross dock parts against a customer order. This batch links each open customer order to the supplier cross dock PO and prepares the ASN draft.",
        "   - Input: customer order lines copied from GTOPAS by XD08 (status 7, not yet mapped to a PO).",
        "   - Input: the cross dock PO of the supplier (Cross Dock Flag X) with its remaining quantity.",
        "   - Output: one draft header per unit (order date + part + supplier) and one draft row per piece with PO and case label.",
        "   - Draft rows of lines cancelled in GTOPAS and not yet submitted are removed.",
        "   - Decision 8-Dec: regular ASN (ASN03 / ASN04) cannot be made for Cross Dock Flag X parts. All cross dock ASN goes through XD10 from this draft.",
    ],
    opflow_title="Business process: customer order + cross dock PO -> ASN draft",
    opflow=opflow,
    inputs=[
        ("TB_R_H0253_ORDER_CONTROL_PRE", "DB", "Refer to Data Map", "NSP, customer order (XD08)"),
        ("TB_R_PRA_DAILY_ORDER_MANIFEST", "DB", "Refer to Data Map", "NSP, cross dock PO header"),
        ("TB_R_PRA_DAILY_ORDER_PART", "DB", "Refer to Data Map", "NSP, PO part lines"),
        ("TB_M_PART_CANDIDATE", "DB", "Refer to Data Map", "NSP, pieces per case"),
        ("TB_R_CASE_LABEL_LAST_SEQ", "DB", "Refer to Data Map", "NSP, case label number"),
    ],
    outputs=[
        ("TB_R_INSTRUCTION_H (to confirm: TB_T_)", "DB", "Refer to Data Map", "NSP, draft header"),
        ("TB_R_INSTRUCTION_D (to confirm: TB_T_)", "DB", "Refer to Data Map", "NSP, draft per piece"),
        ("TB_R_H0253_ORDER_CONTROL_PRE", "DB", "Refer to Data Map", "NSP, PO mapped flag"),
        ("Log Header / Log Detail", "DB", "Refer to Logging Msg", "NSP Log Monitoring"),
    ],
    trigger_intro="Customer Order PO batch is triggered by:",
    trigger=[("Button", "[Generate Draft] on ASN Cross Dock Creation (XD10) (to confirm)"),
             ("Parameter", "Process ID, Username (user login)")],
    notes=[
        "(to confirm) The XD10 DR has no [Generate Draft] button; user notes call it [Remap]. Trigger and timing to be agreed.",
        "(to confirm) Output table names: DR General Description says TB_T_INSTRUCTION_H / _D (temporary); the flow, data map and ERD say TB_R_.",
        "Piece = 1 unit of the part. Unit = Customer Order Date + Part No + Supplier / Plant.",
        "SUBMIT_ASN_STS of the draft header: 0 Not Yet Ready, 1 Ready, 2 Partial Ready.",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("t", "User presses [Generate Draft] on ASN Cross Dock Creation (to confirm).")]),
        dict(kind="proc", badge="1", label=["Start log"], out=("NSP", [["Log Header / Detail", "TB_R_LOG_H / _D"]]),
             desc=[("h", "1. Start log"), ("t", "Write the start of the batch into the log header and detail."), ("m", "(Message No 1)")]),
        dict(kind="proc", badge="2", label=["Insert info log"],
             desc=[("h", "2. Insert info log"), ("t", "Write an info line into the log detail."), ("m", "(Message No 2)")]),
        dict(kind="proc", badge="3", label=["Get open", "customer orders"],
             inp=("NSP", [["TB_R_H0253_ORDER_", "CONTROL_PRE"]]),
             desc=[("h", "3. Get data customer order"),
                   ("t", "Take the customer order lines with order status 7 that are not yet mapped to a PO (PO mapped flag empty)."),
                   ("t", "(to confirm) Data Map also says PO mapped flag 'N' and Hold flag 'N'."),
                   ("m", "(Message No 3.a)")]),
        dict(kind="dec", label=["Data", "exist?"], side="error", side_lab="N",
             desc=[("t", "If no line: stop the process, error 'Data order customer not exist' (E)."), ("m", "(Message No 3.b)")]),
        dict(kind="proc", badge="3a", label=["Insert info log"],
             desc=[("h", "3a. Insert info log"), ("t", "Write an info line into the log detail."), ("m", "(Message No 4)")]),
        dict(kind="proc", badge="4", label=["Remove draft of", "cancelled lines"],
             inp=("NSP", [["TB_R_H0253_ORDER_", "CONTROL_PRE"]]), out=("NSP", [["TB_R_INSTRUCTION_D"]]),
             desc=[("h", "4. Check cancelled orders"),
                   ("t", "If a line was cancelled in GTOPAS (change status 2) and its draft pieces are not yet in a submitted ASN, delete these draft pieces (same order date, part, order no, destination, item no, serial no)."),
                   ("t", "Pieces already submitted stay; they are handled by XD11 Change Order.")]),
        dict(kind="proc", badge="5", label=["Get cross dock PO", "of the supplier"],
             inp=("NSP", [["PRA_DAILY_ORDER_", "MANIFEST / PART"]]),
             desc=[("h", "5. Get data PO supplier"),
                   ("t", "Take the PO lines of the same part whose manifest has Cross Dock Flag X and that still have remaining quantity. Oldest PO date first (to confirm: the simulation uses another order)."),
                   ("m", "(Message No 4.a)")]),
        dict(kind="dec", label=["PO", "exist?"], side="error", side_lab="N",
             desc=[("t", "If no PO: stop the process, error 'Data PO Supplier not exist' (E)."), ("m", "(Message No 4.b)")]),
        dict(kind="proc", badge="6", label=["Build ASN draft", "(header + pieces)"], keep_next=1,
             inp=("NSP", [["TB_M_PART_CANDIDATE"], ["TB_R_CASE_LABEL_", "LAST_SEQ"]]),
             out=("NSP", [["TB_R_INSTRUCTION_H"], ["TB_R_INSTRUCTION_D"]]),
             desc=[("h", "6. Insert data into the draft"),
                   ("t", "Delete the draft rows not yet submitted, then build the draft again: one header per unit (order date + part + supplier / plant) and one row per piece with PO, PO item, manifest, manifest item and case label."),
                   ("t", "The same case label is used until the case holds PCS / CASE pieces."),
                   ("m", "(Message No 5)")]),
        dict(kind="dec", label=["Saved OK?"], side="error", side_lab="N",
             desc=[("t", "OK: Message No 5.a. Error: stop the process (E)."), ("m", "(Message No 5.b; DR flow says 4.a / 4.b, to confirm)")]),
        dict(kind="proc", badge="6", label=["Set order line", "PO mapped = Y"], out=("NSP", [["TB_R_H0253_ORDER_", "CONTROL_PRE"]]),
             desc=[("h", "6. (cont.) Mark the order lines"),
                   ("t", "Each mapped customer order line gets PO mapped flag = 'Y', so the next run does not take it again.")]),
        dict(kind="proc", badge="7", label=["End log as SUCCESS"],
             desc=[("h", "7. End log as SUCCESS"), ("t", "Log detail and log header status SUCCESS."), ("m", "(Message No 6)")]),
        dict(kind="end", label="End"),
        dict(kind="jstart", label="E"),
        dict(kind="proc", badge="8", label=["End log as ERROR"],
             desc=[("h", "8. End log as ERROR"),
                   ("t", "Log detail and log header status ERROR (DR writes 'SUCCESS' here, to confirm). No order line is marked as mapped."),
                   ("m", "(Message No 7)")]),
        dict(kind="end", label="End"),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", cols([("No", 4), ("Rule", 20), ("Description", 69)]), [
            ("BR1", "Trigger", "Started by the user from ASN Cross Dock Creation, button [Generate Draft] (to confirm: not in the XD10 DR; user notes call it [Remap])."),
            ("BR2", "Open orders", "Customer order lines with order status 7 and PO mapped flag empty. Lines on hold are skipped (to confirm)."),
            ("BR3", "Cancelled line", "Change status 2 from GTOPAS and not yet submitted: the draft pieces are deleted. Submitted pieces stay for XD11."),
            ("BR4", "Cross dock PO", "Only PO of a manifest with Cross Dock Flag X, same part, remaining quantity left. Oldest PO date first (to confirm)."),
            ("BR5", "Order priority", "DR does not say which order date is served first. Simulation serves the newest date first (to confirm vs FIFO)."),
            ("BR6", "Unit (header)", "One header per order date + part + supplier / plant: total pieces, number of cases, delivery date, route, rit, ready status."),
            ("BR7", "Piece (detail)", "Each order line is broken down to 1 piece. Each piece gets PO, PO item, manifest, manifest item, PO qty 1 and a case label."),
            ("BR8", "Case label", "Label = next number of the supplier (sub supplier first if any) from the case label sequence. One label for PCS / CASE pieces of the part."),
            ("BR9", "Number of cases", "Total pieces of the unit / PCS per case (to confirm: round up for a part-full last case)."),
            ("BR10", "Ready status", "1 Ready = every piece has a PO; 2 Partial Ready = some pieces without PO; 0 Not Yet Ready = no piece has a PO."),
            ("BR11", "Rebuild", "Every run deletes the draft rows not yet submitted and builds them again (to confirm: holds and labels set in XD10 would be lost)."),
            ("BR12", "Mapped flag", "After a good save the order line gets PO mapped flag 'Y'."),
            ("BR13", "Only through XD10", "Decision 8-Dec: ASN03 / ASN04 cannot create ASN for Cross Dock Flag X parts. Cross dock ASN only from this draft in XD10."),
        ]),
        ("sec", "B. Scenarios"),
        ("grid", cols([("No", 3), ("Situation", 32), ("What XD09 does", 36), ("Result for XD10", 22)]), [
            ("S1", "PO quantity covers all pieces of the unit", "Every piece gets PO and case label", "Header Ready (1)"),
            ("S2", "PO quantity covers only part of the unit", "Pieces up to the PO qty get a PO; the rest stay without PO", "Header Partial Ready (2)"),
            ("S3", "No cross dock PO for the part", "Stop with error 4.b (to confirm: whole run stops)", "No new draft"),
            ("S4", "Line cancelled in GTOPAS, draft not submitted", "Draft pieces of the line deleted", "Line gone from the draft"),
            ("S5", "Line cancelled after the ASN was submitted", "Pieces kept", "XD11 Change Order"),
            ("S6", "No new customer order line", "Stop with error 3.b (to confirm: normal end)", "Draft unchanged"),
            ("S7", "Batch run again the same day", "Unsubmitted rows deleted and built again; submitted rows kept", "Fresh draft"),
        ]),
        ("italic", "(to confirm) Pieces without PO: the latest simulation gives them no case label; an older one does."),
        ("sec", "C. Tables used"),
        ("bold", "C1. TB_R_H0253_ORDER_CONTROL_PRE - customer order line from GTOPAS (columns used by XD09)."),
        ("grid", TABLE_COLS, [
            ("1", "CUSTOMER_CD", "VARCHAR", "7", "No", "PK", "Customer code"),
            ("2", "CUSTOMER_ORDER_NO", "VARCHAR", "8", "No", "PK", "Customer order number"),
            ("3", "ORDER_DT", "DATE", "-", "No", "PK", "Customer order date (part of the unit)"),
            ("4", "ORDER_TIME", "VARCHAR", "6", "No", "PK", "Order time (not used in the DR keys, to confirm)"),
            ("5", "DESTINATION_CD", "VARCHAR", "7", "No", "PK", "Destination code"),
            ("6", "DETAILED_ITEM_NO", "VARCHAR", "4", "No", "PK", "Item number in the order"),
            ("7", "SERIAL_NO", "VARCHAR", "7", "No", "PK", "Serial number (DR also writes SERIAL_CARD_NO)"),
            ("8", "SHIPPING_PART_NO", "VARCHAR", "15", "No", "", "Part number (part of the unit)"),
            ("9", "ORDER_STATUS_QTY", "NUMBER", "8", "Yes", "", "Pieces ordered; broken down to 1 per draft row"),
            ("10", "ORDER_STATUS", "VARCHAR", "1", "Yes", "", "7 = order to deliver (only 7 is taken)"),
            ("11", "HOLD_FLAG", "VARCHAR", "1", "Yes", "", "Line on hold"),
            ("12", "PO_MAPPED_FLAG", "VARCHAR", "1", "Yes", "", "Empty = not yet mapped; 'Y' = mapped by XD09"),
            ("13", "UPD_STATUS", "VARCHAR", "1", "Yes", "", "Change from GTOPAS: 2 cancel / 6 received (XD08)"),
        ]),
        ("bold", "C2. TB_R_PRA_DAILY_ORDER_MANIFEST - PO / manifest header of the supplier (columns used)."),
        ("grid", TABLE_COLS, [
            ("1", "MANIFEST_NO", "VARCHAR", "20", "No", "PK", "Manifest number"),
            ("2", "SUPPLIER_CD / SUPPLIER_PLANT", "VARCHAR", "4 / 1", "No", "", "Supplier and plant"),
            ("3", "SUB_SUPP_CD / SUB_SUPP_PLANT", "VARCHAR", "4 / 1", "Yes", "", "Sub supplier and plant"),
            ("4", "PO_NO / PO_DT", "VARCHAR / DATE", "20 / -", "No", "", "PO number and PO date"),
            ("5", "CROSS_DOCK_FLAG", "VARCHAR", "10", "Yes", "", "'X' = cross dock PO (only these are used)"),
            ("6", "DELIVERY_DT", "DATETIME", "-", "Yes", "", "Planned delivery date"),
            ("7", "SUB_ROUTE_CD / SUB_ROUTE_SEQ", "VARCHAR", "10 / 10", "Yes", "", "Route and rit of the delivery"),
            ("8", "ORDER_TYPE / DOCK_CD", "VARCHAR", "2 / 4", "Yes", "", "Read but not used in the DR (to confirm)"),
        ]),
        ("bold", "C3. TB_R_PRA_DAILY_ORDER_PART - PO part line (columns used)."),
        ("grid", TABLE_COLS, [
            ("1", "MANIFEST_NO", "VARCHAR", "20", "No", "PK", "Manifest number"),
            ("2", "MANIFEST_ITEM", "VARCHAR", "4", "No", "PK", "Manifest item"),
            ("3", "PO_NO / PO_ITEM", "VARCHAR", "20 / 4", "No", "", "PO number and PO item"),
            ("4", "PART_NO", "VARCHAR", "15", "No", "", "Part number (= order part)"),
            ("5", "REMAIN_QTY", "NUMERIC", "-", "Yes", "", "PO quantity still open for ASN"),
            ("6", "DELIVERY_DT", "DATETIME", "-", "Yes", "", "Delivery date of the line"),
        ]),
        ("bold", "C4. TB_M_PART_CANDIDATE and TB_R_CASE_LABEL_LAST_SEQ (columns used)."),
        ("grid", TABLE_COLS, [
            ("1", "PART_NO", "VARCHAR", "15", "No", "PK", "Part candidate: part number (period row to confirm)"),
            ("2", "PCS_CASE", "NUMBER", "TBD", "Yes", "", "Part candidate: pieces in one case"),
            ("3", "SUPPLIER_CD / SUPPLIER_PLANT", "VARCHAR", "TBD", "No", "PK", "Case label: supplier (sub supplier first if any)"),
            ("4", "INITIAL_PALETIZE_CD", "VARCHAR", "TBD", "Yes", "", "Case label: prefix of the label"),
            ("5", "CASE_LABEL_LAST_SEQ", "VARCHAR", "TBD", "Yes", "", "Case label: last number given"),
            ("6", "USED_FLAG / ASN_LAST_SEQ", "VARCHAR", "TBD", "Yes", "", "Case label: empty = free (to confirm who marks used)"),
        ]),
        ("bold", "C5. TB_R_INSTRUCTION_H - ASN draft header, one row per unit."),
        ("grid", TABLE_COLS, [
            ("1", "ORDER_DT", "DATE", "-", "No", "PK", "Customer order date"),
            ("2", "SHIPPING_PART_NO", "VARCHAR", "15", "No", "PK", "Part number"),
            ("3", "SUPPLIER_CD", "VARCHAR", "4", "No", "PK", "Supplier"),
            ("4", "SUPPLIER_PLANT", "VARCHAR", "1", "No", "PK", "Supplier plant"),
            ("5", "SUB_SUPP_CD / SUB_SUPP_PLANT", "VARCHAR", "4 / 1", "Yes", "", "Sub supplier and plant"),
            ("6", "ORDER_STATUS_QTY", "NUMBER", "8", "No", "", "Total pieces of the unit"),
            ("7", "CASE", "NUMBER", "8", "Yes", "", "Number of cases = pieces / PCS per case"),
            ("8", "DELIVERY_DATE", "DATETIME", "-", "Yes", "", "Delivery date of the manifest"),
            ("9", "SUB_ROUTE_CD / SUB_ROUTE_SEQ", "VARCHAR", "10 / 10", "Yes", "", "Route and rit"),
            ("10", "SUBMIT_ASN_STS", "VARCHAR", "1", "Yes", "", "0 Not Yet Ready / 1 Ready / 2 Partial Ready"),
            ("11", "HOLD_STS", "VARCHAR", "1", "Yes", "", "Hold of the part, set in XD10"),
            ("12", "ALREADY_SUBMIT_STS", "VARCHAR", "1", "Yes", "", "'1' = already in a submitted ASN (XD10)"),
            ("13", "CREATE / UPDATE (DT, BY)", "TIMESTAMP / VARCHAR", "20", "-", "", "When / who (user of the run)"),
        ]),
        ("bold", "C6. TB_R_INSTRUCTION_D - ASN draft detail, one row per piece."),
        ("grid", TABLE_COLS, [
            ("1", "ORDER_DT / SHIPPING_PART_NO", "DATE / VARCHAR", "- / 15", "No", "PK", "Unit: order date and part"),
            ("2", "SUPPLIER_CD / SUPPLIER_PLANT", "VARCHAR", "4 / 1", "No", "PK", "Unit: supplier and plant"),
            ("3", "SUB_SUPP_CD / SUB_SUPP_PLANT", "VARCHAR", "1 / 4", "Yes", "", "Sub supplier (DR lengths look swapped, to confirm)"),
            ("4", "CUSTOMER_CD", "VARCHAR", "7", "No", "(PK)", "Customer (in Data Map, not in DR table list, to confirm)"),
            ("5", "CUSTOMER_ORDER_NO", "VARCHAR", "8", "No", "(PK)", "Customer order number"),
            ("6", "DESTINATION_CD", "VARCHAR", "7", "No", "(PK)", "Destination"),
            ("7", "DETAILED_ITEM_NO / SERIAL_NO", "VARCHAR", "4 / 7", "No", "(PK)", "Order item and serial"),
            ("8", "SEQ_NO", "NUMBER", "4", "No", "(PK)", "Piece number 0001... within the order line"),
            ("9", "ORDER_STATUS_QTY", "NUMBER", "8", "No", "", "Always 1 (one piece)"),
            ("10", "PO_NO / PO_ITEM", "VARCHAR", "20 / 4", "Yes", "", "PO of the piece; empty = no PO yet"),
            ("11", "MANIFEST_NO / MANIFEST_ITEM", "VARCHAR", "20 / 4", "Yes", "", "Manifest of the piece"),
            ("12", "PO_QTY", "NUMERIC", "-", "Yes", "", "Always 1 when a PO is given"),
            ("13", "CASE_NO", "VARCHAR", "8", "Yes", "", "Case label; same label for PCS / CASE pieces"),
            ("14", "HOLD_STS", "VARCHAR", "1", "Yes", "", "Hold of the case, set in XD10 (empty at insert)"),
            ("15", "ALREADY_SUBMIT_STS", "VARCHAR", "1", "Yes", "", "'1' = piece in a submitted ASN (XD10)"),
            ("16", "PO_STS / REMAINING_QTY", "VARCHAR / NUMERIC", "1 / -", "Yes", "", "Shown in XD10; no rule in XD09 (to confirm)"),
            ("17", "CREATE / UPDATE (DT, BY)", "TIMESTAMP / VARCHAR", "20", "-", "", "When / who (user of the run)"),
        ]),
        ("italic", "(PK) = key in the ERD, not in the DR table list. Nullable is not stated in the DR; values follow the meaning (to confirm)."),
        ("sec", "D. Sample data (DR simulation, part 52119BZV60, PCS / CASE = 2)"),
        ("bold", "D1. Open customer order lines (status 7, PO mapped flag empty)"),
        ("grid", cols([("Customer", 9), ("Order No", 10), ("Order dt", 10), ("Destination", 10), ("Item", 6), ("Serial", 9), ("Pieces", 7), ("Note", 32)]), [
            ("9718210", "S1036022", "11-NOV-26", "9790110", "0001", "0000001", "4", "11-NOV unit: 7 lines, 18 pieces"),
            ("9722D10", "ID1H6144", "11-NOV-26", "9722D88", "0006", "0000001", "1", "Shares a case with ID1H6171"),
            ("9722D10", "ID1H6171", "11-NOV-26", "9722D88", "0010", "0000001", "3", "1 piece in the shared case, 2 in the next"),
            ("9718210", "OS633359", "11-NOV-26", "9104051", "0094", "0000001", "5", "Last piece shares a case with OS633334"),
            ("9718210", "S1036021", "10-NOV-26", "9790110", "0001", "0000001", "2", "10-NOV unit: 3 lines, 12 pieces"),
            ("9718210", "OS633334", "10-NOV-26", "9104051", "0094", "0000001", "6", "No PO left for these 6 pieces"),
        ]),
        ("bold", "D2. Cross dock PO lines (supplier 0005 / X, sub supplier 5238 / 3, flag X)"),
        ("grid", cols([("PO No", 10), ("PO item", 7), ("PO date", 11), ("Manifest", 11), ("Item", 6), ("Remain qty", 9), ("Delivery", 11), ("Used for", 28)]), [
            ("A7501272", "0001", "05-NOV-26", "3X26W495", "0001", "12", "11-NOV-26", "11-NOV unit, pieces 1-12"),
            ("A7501275", "0003", "06-NOV-26", "3X26W638", "0003", "6", "10-NOV-26", "11-NOV unit, pieces 13-18"),
            ("A7501286", "0003", "04-NOV-26", "3X26WA67", "0003", "6", "17-NOV-26", "10-NOV unit, 6 of 12 pieces"),
        ]),
        ("italic", "(to confirm) PO A7501286 has the oldest PO date but is used last; the DR rule says oldest PO date first. Manifest is 3X26WC18 in one place of the DR."),
        ("bold", "D3. Result: ASN draft header"),
        ("grid", cols([("Order dt", 10), ("Part No", 12), ("Supplier", 8), ("Sub supp.", 8), ("Pieces", 7), ("Cases", 6), ("Ready status", 18), ("Why", 24)]), [
            ("11-NOV-26", "52119BZV60", "0005 / X", "5238 / 3", "18", "9", "1 Ready (sim: Y)", "All 18 pieces have a PO"),
            ("10-NOV-26", "52119BZV60", "0005 / X", "5238 / 3", "12", "6", "2 Partial Ready (sim: N)", "Only 6 pieces have a PO"),
        ]),
        ("bold", "D4. Result: ASN draft detail (selected pieces, each row = 1 piece, PO qty 1)"),
        ("grid", cols([("Order dt", 10), ("Order No", 10), ("Dest.", 9), ("Item", 6), ("PO No", 10), ("Manifest", 10), ("Case No", 10), ("Note", 28)]), [
            ("11-NOV-26", "S1036022", "9790110", "0001", "A7501272", "3X26W495", "50111X2N", "Pieces 1-2: first case"),
            ("11-NOV-26", "ID1H6144", "9722D88", "0006", "A7501272", "3X26W495", "50111XEA", "Case shared by 2 orders"),
            ("11-NOV-26", "ID1H6171", "9722D88", "0010", "A7501272", "3X26W495", "50111XEA", "Same destination, same case"),
            ("11-NOV-26", "OS633359", "9104051", "0094", "A7501275", "3X26W638", "50111XEP", "PO changes after 12 pieces"),
            ("10-NOV-26", "S1036021", "9790110", "0001", "A7501286", "3X26WA67", "50111XEY", "Older order date served second"),
            ("10-NOV-26", "OS633334", "9104051", "0094", "(empty)", "(empty)", "(empty)", "No PO: no case label (to confirm)"),
        ]),
        ("italic", "Case label 50111X2N = supplier 5011 + plant / prefix + sequence (to confirm: DR says sub supplier first)."),
        ("sec", "E. Acceptance criteria (UAT)"),
        ("grid", cols([("No", 4), ("Given / When", 43), ("Then", 46)]), [
            ("AC1", "Open order lines and enough cross dock PO; user presses [Generate Draft]", "One header per unit, one row per piece, all with PO and case label; header Ready (1)"),
            ("AC2", "PO quantity smaller than the pieces of the unit", "Pieces over the PO qty have no PO; header Partial Ready (2)"),
            ("AC3", "Part has PCS / CASE = 2", "Each case label is used by 2 pieces; number of cases = pieces / 2"),
            ("AC4", "Mapping saved", "Order lines have PO mapped flag 'Y' and are not taken by the next run"),
            ("AC5", "A line is cancelled in GTOPAS before submit", "Its draft pieces are removed at the next run"),
            ("AC6", "A line is cancelled after submit", "Its pieces stay; XD11 handles the change"),
            ("AC7", "PO of a manifest without Cross Dock Flag X", "Not used for the draft"),
            ("AC8", "No open order line, or no cross dock PO", "Log error 3.b or 4.b; log header ERROR; no flag changed"),
        ]),
        ("sec", "F. Points to confirm"),
        ("grid", cols([("No", 4), ("Point", 89)]), [
            ("Q1", "Trigger: [Generate Draft] is not in the XD10 DR; user notes call it [Remap]. Button, XD10 [Search] or schedule? What is 'Process ID'?"),
            ("Q2", "Output tables: TB_T_INSTRUCTION_H / _D (temporary) or TB_R_INSTRUCTION_H / _D (permanent, ERD)."),
            ("Q3", "Order filter: PO mapped flag empty or 'N'; is Hold flag 'N' a condition; exclude lines with change status 2 / 6?"),
            ("Q4", "Cancel check: DR puts the change status and the submit status on the wrong tables; after delete, reset PO mapped flag, header qty / cases, PO qty and case label?"),
            ("Q5", "PO order: oldest PO date (DR) vs simulation (PO no / manifest / delivery date). Order date order: newest first (simulation) vs FIFO."),
            ("Q6", "Remaining qty >= line qty: may one order line be split over two POs? Does XD09 reduce the PO remaining qty, or only XD10 Submit?"),
            ("Q7", "Pieces without PO: case label or not? Number of cases for a part-full last case (round up?). May one case mix destinations?"),
            ("Q8", "Ready status codes: 0 / 1 / 2 (DR) vs Y / N (simulation) vs 1 / 2 / 3 (XD10 screen). What is GENERATE_ASN_STS?"),
            ("Q9", "Rebuild every run: holds and case labels set in XD10 are lost; unit partly submitted vs header key; scope all suppliers or company of the user?"),
            ("Q10", "Case label: pool of free labels or last number + 1; who marks a label as used; supplier vs sub supplier first."),
            ("Q11", "Order time is part of the order key but missing in the DR keys (update, piece number)."),
            ("Q12", "Messages: flow cites 4.a / 4.b for the save (sheet: 5.a / 5.b); end with error writes 'SUCCESS'; 'ended with error' typed Info; no order / no PO = error or normal end?"),
            ("Q13", "Who is stored as creator: user login (parameter) or system login (Data Map)?"),
        ]),
    ],
    data_map=[
        dict(title="1. Remove draft pieces of cancelled lines", src="TB_R_H0253_ORDER_CONTROL_PRE (NSP)",
             dst="TB_R_INSTRUCTION_D (NSP)", op="Delete", desc="Cancelled, not submitted",
             keys=[("Change status", "2 (cancel)"), ("Submitted", "not '1'")],
             src_fields=[("1", "ORDER_DT"), ("2", "SHIPPING_PART_NO"), ("3", "CUSTOMER_ORDER_NO"), ("4", "DESTINATION_CD"),
                         ("5", "DETAILED_ITEM_NO"), ("6", "SERIAL_NO")],
             dest=[("-", "Draft piece rows", "Deleted")],
             dkeys=[("Order date", "same"), ("Part", "same"), ("Order No", "same"), ("Destination", "same"), ("Item No", "same"), ("Serial", "same")]),
        dict(title="2. Draft header per unit", src="Customer order lines + cross dock PO (NSP)",
             dst="TB_R_INSTRUCTION_H (NSP)", op="Insert", desc="One row per unit",
             keys=[("Order status", "7"), ("PO mapped", "empty"), ("Cross Dock Flag", "X"), ("PO part", "same part")],
             src_fields=[("1", "Order date"), ("2", "Part number"), ("3", "Pieces of the order lines"), ("4", "Supplier / plant (manifest)"),
                         ("5", "Sub supplier / plant (manifest)"), ("6", "Delivery date (manifest)"), ("7", "Route / rit (manifest)"),
                         ("8", "PCS per case (part candidate)")],
             dest=[("1", "ORDER_DT", "Order date"), ("2", "SHIPPING_PART_NO", "Part number"),
                   ("3", "ORDER_STATUS_QTY", "Total pieces of the unit"), ("4", "SUPPLIER_CD / _PLANT", "Supplier of the PO"),
                   ("5", "SUB_SUPP_CD / _PLANT", "Sub supplier of the PO"), ("8", "CASE", "Total pieces / PCS per case"),
                   ("6", "DELIVERY_DATE", "Delivery date"), ("7", "SUB_ROUTE_CD / _SEQ", "Route and rit"),
                   ("-", "SUBMIT_ASN_STS", "0 no piece with PO / 1 all / 2 some"),
                   ("-", "CREATE_DT / CREATE_BY", "Run date-time / user")]),
        dict(title="3. Draft detail per piece", src="Customer order lines + cross dock PO (NSP)",
             dst="TB_R_INSTRUCTION_D (NSP)", op="Insert", desc="One row per piece",
             keys=[("PO order", "oldest date"), ("Remain qty", "enough")],
             src_fields=[("1", "Order line key (customer, order no, date, destination, item, serial)"), ("2", "Part number"),
                         ("3", "Supplier / sub supplier"), ("4", "PO no / PO item"), ("5", "Manifest no / item"),
                         ("6", "Case label sequence")],
             dest=[("1", "Order line key", "Copied"), ("2", "SHIPPING_PART_NO", "Part"), ("3", "Supplier / sub supplier", "From the manifest"),
                   ("-", "SEQ_NO", "0001, 0002... within the order line"), ("-", "ORDER_STATUS_QTY", "1 (piece)"),
                   ("4", "PO_NO / PO_ITEM", "PO of the piece; empty if no PO"), ("5", "MANIFEST_NO / _ITEM", "Manifest of the piece"),
                   ("-", "PO_QTY", "1"), ("6", "CASE_NO", "Next label; same for PCS / CASE pieces"),
                   ("-", "HOLD_STS", "Empty"), ("-", "CREATE_DT / CREATE_BY", "Run date-time / user")]),
        dict(title="4. Give a PO to pieces still without PO", src="Cross dock PO (NSP)",
             dst="TB_R_INSTRUCTION_D (NSP)", op="Update", desc="Piece without PO (to confirm when)",
             keys=[("Remain qty", "left")],
             src_fields=[("1", "PO no / PO item"), ("2", "Manifest no / item"), ("3", "Case label sequence")],
             dest=[("1", "PO_NO / PO_ITEM", "PO found"), ("2", "MANIFEST_NO / _ITEM", "Manifest found"), ("-", "PO_QTY", "1"),
                   ("3", "CASE_NO", "Next label"), ("-", "HOLD_STS", "Empty (to confirm)"), ("-", "UPDATE_DT / UPDATE_BY", "Run date-time / user")],
             dkeys=[("Order date", "same"), ("Part", "same"), ("Supplier", "same"), ("Order No", "same"),
                    ("Destination", "same"), ("PO / Manifest", "empty")]),
        dict(title="5. Mark the order line as mapped", src="Draft saved", dst="TB_R_H0253_ORDER_CONTROL_PRE (NSP)", op="Update",
             desc="After a good save", keys=[],
             src_fields=[("1", "Order line key")],
             dest=[("-", "PO_MAPPED_FLAG", "'Y'"), ("-", "UPDATE_DT / UPDATE_BY", "Run date-time / user")],
             dkeys=[("Customer", "same"), ("Order No", "same"), ("Order date", "same"), ("Destination", "same"),
                    ("Item No", "same"), ("Serial No", "same"), ("Part", "same")]),
    ],
    logs=[
        ("1", "Start log", "Info", ["{0} is started.", "{0} : Function name"]),
        ("2", "Get Data Customer Order", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Executing Get Data Customer Order"]),
        ("3.a", "Get Data Customer Order", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Data order customer exist"]),
        ("3.b", "Get Data Customer Order", "Error", ["Error found : {0}", "{0} : System error message", "Exp : Data order customer not exist"]),
        ("4", "Get data PO Supplier", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Executing Get data PO Supplier"]),
        ("4.a", "Get data PO Supplier", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Data PO Supplier exist"]),
        ("4.b", "Get data PO Supplier", "Error", ["Error found : {0}", "{0} : System error message", "Exp : Data PO Supplier not exist"]),
        ("5", "Insert data into table temporary", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert data into table temporary"]),
        ("5.a", "Insert data into table temporary", "Info", ["Executing {0} process", "{0} : Process name", "Exp : Succesfully Insert data into table temporary"]),
        ("5.b", "Insert data into table temporary", "Error", ["Error found : {0}", "{0} : System error message", "Exp : Error Insert data into table temporary"]),
        ("6", "Batch is ended with success", "Info", ["{0} is ended with success", "{0} : Batch ID"]),
        ("7", "Batch is ended with error", "Info", ["{0} is ended with error", "{0} : Batch ID"]),
    ],
)
