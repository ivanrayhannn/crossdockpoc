"""UR (business requirement) of XD11 Change Order Number (Screen), in the DR UISS-Screen layout (INV03 / INV19).
Source of truth: DR XD11_UISS_Screen_ChangeOrderNumber rev 0.1 (FID) Zsi Zsi, 20-Nov-26), incl. its sheets
Item Desc / Operation Desc / Display Message / Data Map / DS, the reviewer note on its Screen Layout and the user
notes of its Sheet8.
Build (generate-dr-screen engine):
  python3 screen_engine.py xd11_doc.py 3._DR_UISS_INV03_-_Ready_Cargo_Adjustment_Screen.xlsx \
          UR_UISS_XD11_ChangeOrderNumber_Screen.xlsx
Mockups: media/xd11/figNN.png next to this file (rendered from the DR Screen Layout, reviewer note left out)."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ur_ds  # noqa: E402

ur_ds.install()

MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media", "xd11")


def img(n):
    return os.path.join(MEDIA, f"fig{n:02d}.png")


T_D, T_OC = "TB_R_INSTRUCTION_D", "TB_R_H0253_ORDER_CONTROL_PRE"

# ---------------------------------------------------------------- Screen Layout: (title, image, callouts)
LAYOUT = [
    ("Change Order Number - Initial Mode", img(1), [
        ((0.10, 0.25), ["ASN No: part of an ASN number.", "Not mandatory in the DR."], "G"),
        ((0.93, 0.35), ["Search shows the cancelled lines.", "Clear empties the grid."], "G"),
        ((0.50, 0.70), ["Grid empty until Search is clicked", "(the DR uses the 'No Data Found' picture)."], "G")]),
    ("Change Order Number - Search, no data found", img(2), [
        ((0.50, 0.70), ["Nothing matches: grid shows", "'MNSPSTD006E : No Data Found'."], "R")]),
    ("Change Order Number - Search, data found", img(3), [
        ((0.03, 0.56), ["Check box: lines to give a", "replacement order."], "G"),
        ((0.42, 0.40), ["Cancel ('Original' in this picture): the", "customer order line cancelled in GTOPAS."], "G"),
        ((0.65, 0.40), ["Replacement: empty until", "Change Order No is done."], "G"),
        ((0.78, 0.62), ["Status: Not yet Change /", "Already Change."], "G")]),
    ("Expand Mode - replacement order lines of a row", img(4), [
        ((0.06, 0.44), ["Arrow shows the order lines that can", "replace the cancelled line."], "G"),
        ((0.25, 0.62), ["Check one replacement line. Its quantity", "must equal the checked cancelled quantity."], "R"),
        ((0.94, 0.49), ["Change Order No saves the replacement."], "G"),
        ((0.88, 0.22), ["Download (arrow): Excel of the grid."], "G")]),
    ("Change Order Number - after Change Order No", img(5), [
        ((0.65, 0.56), ["Replacement filled: 2026-11-13, S1036097,", "9790110, 0001, 0000001, quantity 4."], "G"),
        ((0.78, 0.56), ["Status 'Already Change',", "changed date 2026-11-24."], "G")]),
]

# ---------------------------------------------------------------- Item Desc
CAN = "Cancelled line"
REP = "Replacement line"
items = [
    ("Search Criteria", [
        ("ASN No", T_D, "ASN_NO", "Varchar", "20", "I", "Free text", "Left", "Blank", "N", "-", "-", "Contains the typed text."),
    ]),
    ("Grid (one row per cancelled customer order line of an ASN)", [
        ("Check box", "-", "-", "-", "-", "I", "Check box", "Center", "Unchecked", "-", "-", "-", "Cancelled lines to change."),
        ("Action", "-", "-", "-", "-", "I", "Expand arrow", "Center", "-", "-", "-", "-", "Hidden when already changed."),
        ("ASN No", T_D, "ASN_NO", "Varchar", "20", "O", "Label", "Left", "Value", "-", "-", "-", "ASN the cases were sent with."),
        ("PO No", T_D, "PO_NO", "Varchar", "20", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("Part No", T_D, "SHIPPING_PART_NO", "Varchar", "15", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("Case No", T_D, "CASE_NO", "Varchar", "8", "O", "Label", "Left", "Value", "-", "-", "-", "One or more cases of the line."),
        ("Case QTY", T_D, "PO_QTY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "In the mockup not shown as a column (to confirm)."),
        ("Cancel: Order Date", T_D, "ORDER_DT", "Date", "-", "O", "Label", "Center", "Value", "-", "YYYY-MM-DD", "-", CAN),
        ("Cancel: Customer Order", T_D, "CUSTOMER_ORDER_NO", "Varchar", "8", "O", "Label", "Left", "Value", "-", "-", "-", CAN),
        ("Cancel: Destination", T_D, "DESTINATION_CD", "Varchar", "7", "O", "Label", "Left", "Value", "-", "-", "-", CAN),
        ("Cancel: Detail Item No / Serial Card No", T_D, "DETAILED_ITEM_NO / SERIAL_NO", "Varchar", "4 / 7", "O", "Label", "Left", "Value", "-", "-", "-", CAN),
        ("Cancel: Order Qty", T_D, "ORDER_STATUS_QTY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", CAN),
        ("Replacement: Order Date", T_D, "ORDER_DT_REPLACEMENT", "Date", "-", "O", "Label", "Center", "Value", "-", "YYYY-MM-DD", "-", REP),
        ("Replacement: Customer Order", T_D, "CUSTOMER_ORDER_NO_REPLACEMENT", "Varchar", "8", "O", "Label", "Left", "Value", "-", "-", "-", REP),
        ("Replacement: Destination", T_D, "DESTINATION_CD_REPLACEMENT", "Varchar", "7", "O", "Label", "Left", "Value", "-", "-", "-", REP),
        ("Replacement: Detail Item No / Serial Card No", T_D, "DETAILED_ITEM_NO_ / SERIAL_NO_REPLACEMENT", "Varchar", "4 / 7", "O", "Label", "Left", "Value", "-", "-", "-", REP),
        ("Replacement: Order Qty", T_D, "ORDER_STATUS_QTY_REPLACEMENT", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", REP),
        ("Status", T_D, "REPLACEMENT_STS (DR: CANCEL_MAPPED_FLAG)", "Varchar", "1", "O", "Label", "Left", "Value", "-", "name", "-", "Not yet Change / Already Change."),
        ("Created / Changed By, Date", T_D, "CREATED_* / CHANGED_*", "Varchar / Date", "20", "O", "Label", "Left", "Value", "-", "YYYY-MM-DD", "-", "-"),
    ]),
    ("Expand (order lines that can replace the cancelled line)", [
        ("Check box", "-", "-", "-", "-", "I", "Check box", "Center", "Unchecked", "Y", "-", "One line", "Replacement to use."),
        ("Order Date", T_OC, "ORDER_DT", "Date", "-", "O", "Label", "Center", "Value", "-", "YYYY-MM-DD", "-", "-"),
        ("Customer Order", T_OC, "CUSTOMER_ORDER_NO", "Varchar", "8", "O", "Label", "Left", "Value", "-", "-", "-", "DR Item Desc names CUSTOMER_CD (to confirm)."),
        ("Destination", T_OC, "DESTINATION_CD", "Varchar", "7", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("Detail Item No / Serial Card No", T_OC, "DETAILED_ITEM_NO / SERIAL_NO", "Varchar", "4 / 7", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("Order Qty", T_OC, "ORDER_STATUS_QTY", "Integer", "10", "O", "Label", "Right", "Value", "-", "#,##0", "Equal to cancelled qty (MSG4)", "-"),
    ]),
]

# ---------------------------------------------------------------- Operation Desc
def T_(t): return ("t", t)
def KB(f, v, op="="): return ("kvb", f, op, v)


ops = [
    ("1.", "Open the screen", [
        ("a", [T_("Who: the TMMIN cross dock team. When: a customer order whose cases are already in an ASN is cancelled "
                  "in GTOPAS, and the cases must go to another (replacement) customer order."),
               T_("The user opens Change Order Number from the side menu. The grid is empty (Initial Mode).")])]),
    ("2.", "Search", [
        ("a", [T_("The user fills the criterion (optional) and clicks [Search]:"), KB("ASN No", "contains the typed text")]),
        ("b", [T_("The system shows the case lines that are already in a submitted ASN and whose customer order line is "
                  "cancelled in GTOPAS. Oldest cancelled Order Date first."),
               T_("No line found: the grid shows 'MNSPSTD006E : No Data Found'."),
               T_("DR reviewer note (to confirm): add a filter on re-map status (need re-map / finished / all) and a "
                  "mandatory Created Date from-to with a maximum range.")])]),
    ("3.", "Expand a row", [
        ("a", [T_("The user clicks the arrow of a row. The system shows the customer order lines that can replace the "
                  "cancelled line: lines received / allocated in GTOPAS (status 6) for a part that is on hold."),
               T_("Hold code (to confirm): the DR reads hold '1'; XD10 writes 'Y'.")])]),
    ("4.", "Change Order No", [
        ("a", [T_("The user checks one or more cancelled lines and one replacement line in the expand, then clicks "
                  "[Change Order No]."),
               T_("No line checked: [MSG1]."),
               T_("A checked cancelled line already has a replacement: [MSG2]."),
               T_("The cancelled customer order line is already marked as replaced in the GTOPAS order data: [MSG3]."),
               T_("The total quantity of the checked cancelled lines is not equal to the quantity of the replacement "
                  "line: [MSG4].")]),
        ("b", [T_("Valid: the system writes the replacement order (order date, customer order, destination, detail item, "
                  "serial, quantity) on the cancelled case lines and sets their Status to Already Change."),
               T_("The cancelled customer order line (GTOPAS order data) is marked as replaced. The DR does not mark the "
                  "replacement line, so one replacement line could be used twice (to confirm)."),
               T_("The DR has no confirmation and no success message (a Yes / No confirmation and a success message are "
                  "proposed, to confirm).")]),
        ("c", [T_("DR reviewer note (to confirm): the mapping is replaced up to the next cancelled order no; only lines "
                  "with order date on or after the cancelled order date; the next seq no is skipped."),
               T_("User notes (Sheet8, to confirm): after the change the hold is released and the PO mapping is removed; "
                  "the cases are re-mapped in ASN Cross Dock Creation. Not in the DR operations.")])]),
    ("5.", "Download", [
        ("a", [T_("The user clicks the Download arrow. The system makes an Excel file of the checked rows; when no row is "
                  "checked, of all rows of the search.")])]),
    ("6.", "Clear", [
        ("a", [T_("[Clear] empties the grid.")])]),
    ("7.", "Paging", [
        ("a", [T_("First / Prev / Next / Last / Go and page size move between pages. Refer to Gen Desc 3.")])]),
]

# ---------------------------------------------------------------- Display Message (texts verbatim from the DR)
msgs = [
    ("Click [Change Order No]", "No line checked", "Error", "Please select at least 1 record data!", "Check a line"),
    ("Click [Change Order No]", "Cancelled line already has a replacement", "Error", "Data Already Replacement with Order No {0} and Destination {1}", "Click [OK]"),
    ("Click [Change Order No]", "Cancelled order line already replaced", "Error", "Data Already Use Replacement for Order No {0} and Destination {1}", "Click [OK]"),
    ("Click [Change Order No]", "Quantities not equal", "Error", "Cancellation quantity does not match the replacement quantity", "Click [OK]"),
]

# ---------------------------------------------------------------- Data Structure
D_ROWS = [("ORDER_DT / SHIPPING_PART_NO / SUPPLIER_CD / SUPPLIER_PLANT", "Date / Varchar", "- / 15 / 4 / 1", "NOT NULL", "PK", "Part row of the case"),
          ("CUSTOMER_ORDER_NO / DESTINATION_CD", "Varchar", "8 / 7", "NOT NULL", "PK", "Cancelled customer order and destination"),
          ("DETAILED_ITEM_NO / SERIAL_NO / SEQ_NO", "Varchar", "4 / 7 / 4", "NOT NULL", "PK", "Line of the order and running number"),
          ("ORDER_STATUS_QTY", "Integer", "8", "NULL", "", "Cancelled quantity"),
          ("PO_NO / CASE_NO / ASN_NO", "Varchar", "20 / 8 / 20", "NULL", "", "PO, case and ASN of the line"),
          ("HOLD_STS / ALREADY_SUBMIT_STS", "Varchar", "1 / 1", "NULL", "", "On hold / already in an ASN"),
          ("ORDER_DT_REPLACEMENT", "Date", "", "NULL", "", "Order date of the replacement"),
          ("CUSTOMER_ORDER_NO_REPLACEMENT", "Varchar", "8", "NULL", "", "Replacement customer order"),
          ("DESTINATION_CD_REPLACEMENT", "Varchar", "7", "NULL", "", "Replacement destination"),
          ("DETAILED_ITEM_NO_REPLACEMENT / SERIAL_NO_REPLACEMENT", "Varchar", "4 / 7", "NULL", "", "Replacement order line"),
          ("ORDER_STATUS_QTY_REPLACEMENT", "Integer", "8", "NULL", "", "Replacement quantity"),
          ("REPLACEMENT_STS", "Varchar", "1", "NULL", "", "1 = Already Change (DR: CANCEL_MAPPED_FLAG)"),
          ("CREATED_BY / CREATED_DT", "Varchar / Date", "20", "NOT NULL", "", "User who created the row and when"),
          ("CHANGED_BY / CHANGED_DT", "Varchar / Date", "20", "NULL", "", "User who did the change and when")]
OC_ROWS = [("CUSTOMER_CD / CUSTOMER_ORDER_NO", "Varchar", "7 / 8", "NOT NULL", "PK", "Customer and order number"),
           ("ORDER_DT / ORDER_TIME", "Date / Varchar", "- / 6", "NOT NULL", "PK", "Order date and time"),
           ("DESTINATION_CD", "Varchar", "7", "NOT NULL", "PK", "Destination"),
           ("DETAILED_ITEM_NO / SHIPPING_PART_NO / SERIAL_NO", "Varchar", "4 / 15 / 7", "NOT NULL", "PK", "Order line"),
           ("ORDER_STATUS_QTY", "Integer", "10", "NULL", "", "Quantity of the line"),
           ("ORDER_STATUS", "Varchar", "1", "NULL", "", "Order status from GTOPAS (6 = received / allocated)"),
           ("UPD_STATUS", "Varchar", "1", "NULL", "", "2 = line cancelled"),
           ("CANCEL_MAPPED_FLAG", "Varchar", "1", "NULL", "", "1 = cancelled line already replaced (not in the ERD, to confirm)")]

SH = ["CASE", "KEY", "VALUES", "WHAT IT SHOWS"]
SW = [0.15, 0.27, 0.36, 0.22]
DS = [
    dict(title=f"A. {T_D} - case lines per customer order line (new, filled by XD10 / instruction batch)", rows=D_ROWS,
         note="This screen only fills the replacement columns and the status."),
    dict(title="A1. Sample data - cancelled lines (grid)", heads=SH, widths=SW, rows=[
        ("Two cases, one line", "52383M2026001 / A7501272 / 52119BZV60", "Cases 50111X2N, 50111XB9; cancel 2026-11-11 S1036022 9790110 0001 0000001 qty 4", "Not yet Change"),
        ("Second order", "52383M2026001 / A7501272 / 52119BZV60", "Cases 50111XDZ, 50111XEA; cancel S1036023 qty 4", "Not yet Change"),
        ("Other destination", "52383M2026001 / A7501272 / 52119BZV60", "Case 50111XEB; cancel ID1H6144 9722D88 0006 qty 1", "Not yet Change"),
        ("Shared case", "52383M2026001 / A7501272 / 52119BZV60", "Cases 50111XEB, 50111XEJ; cancel ID1H6171 9722D88 0010 qty 3", "One case on two lines"),
        ("After change", "52383M2026001 / S1036022", "Replacement 2026-11-13 S1036097 9790110 0001 0000001 qty 4; changed 2026-11-24", "Already Change")],
         note="Created by Ali R 2026-11-23 (DR mockup)."),
    dict(title=f"B. {T_OC} - customer order lines from GTOPAS (replicated)", yellow=False, rows=OC_ROWS,
         note="Only the columns used here are listed."),
    dict(title="B1. Sample data - replacement candidates (expand)", heads=SH, widths=SW, rows=[
        ("Good match", "2026-11-13 / S1036097 / 9790110 / 0001 / 0000001", "qty 4 for a cancelled qty 4", "Change saved"),
        ("Quantity too low", "2026-11-13 / S1036098 / 9790110 / 0001 / 5000001", "qty 2 for a cancelled qty 4", "Error MSG4"),
        ("Quantity too high", "2026-11-13 / S1036026 / 9790110 / 0001 / 0000001", "qty 8 for a cancelled qty 4", "Error MSG4 (or check two lines of 4)"),
        ("Already replaced", "Cancelled S1036022 after the first change", "Order line flag 1", "Error MSG2 / MSG3")]),
]

DOC = dict(
    header=dict(phase="UR", project="Cross Dock", block="Transaction", function="XD11 - Change Order Number",
                document="UISS-Screen", version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "", "Newly created (UR): business requirement from DR XD11 rev 0.1")],
    cover_title="Cross Dock",
    objective=["Business owner: TMMIN cross dock team. When an overseas customer order is cancelled in GTOPAS after its "
               "cases were sent with an ASN, the cases must be given to another customer order.",
               "This screen lists the cancelled lines per ASN, shows the order lines that can replace them and saves the "
               "replacement order (Change Order No), so the cases can still be shipped."],
    buttons=[("Search", "Shows the cancelled lines of the ASN."),
             ("Clear", "Empties the grid."),
             ("Download (arrow)", "Downloads the checked rows (or all rows) as Excel."),
             ("Expand (arrow)", "Shows the order lines that can replace the cancelled line."),
             ("Change Order No", "Saves the replacement order on the checked cancelled lines."),
             ("Paging", "First, Prev, Next, Last, Go, page size.")],
    screen_modes=[("Initial", "Enabled, blank", "Grid header, no record"),
                  ("No Data Found", "Enabled, as entered", "'No Data Found' row"),
                  ("Data Found", "Enabled, as entered", "Cancelled lines listed"),
                  ("Expand", "Enabled, as entered", "Replacement lines shown")],
    button_matrix_cols=["Search", "Exp", "Clear", "Downl.", "Change"],
    button_matrix=[("E", "H", "D", "D", "D"),
                   ("E", "H", "D", "D", "D"),
                   ("E", "E", "E", "E", "D"),
                   ("E", "E", "E", "E", "E")],
    button_notes=["SN = screen mode no. H = not shown. Exp = expand arrow (hidden on a row already changed).",
                  "Change = Change Order No. Clear disabled in modes 1-2 as in the DR matrix.",
                  "Mode 4 (Expand) is not in the DR matrix (proposed)."],
    flow=dict(screen="Change Order Number",
              actions=["Search, Clear, Download,", "Expand, Change Order No"],
              next=[("Excel file", "[Download]"),
                    ("ASN Cross Dock Creation (re-map, to confirm)", "after [Change Order No]")]),
    layout=LAYOUT,
    items=items,
    item_notes=["Req.: Y = mandatory, N = optional. Table names refer to sheet Data Structure. Page size 10 (mockup).",
                "Cancel group is titled 'Original' in figure 3 and 'Cancel' in the other figures (to confirm the label)."],
    op_title="Change Order Number - what the user does and what the system does",
    ops=ops,
    messages=msgs,
    message_notes=["Message texts are copied from the DR without change.",
                   "MSG2: {0} / {1} = replacement order no / destination already on the line.",
                   "MSG3: {0} / {1} = cancelled order no / destination.",
                   "The DR has no confirmation and no success message (to confirm)."],
    dm_sources=[("Expand - replacement line (A)", ["Order Date", "Customer Order", "Destination", "Detail Item No",
                                                    "Serial Card No", "Order Qty"]),
                ("Grid - cancelled line (B)", ["ASN No", "PO No", "Part No", "Case No", "Case QTY", "Order Date (Cancel)",
                                               "Customer Order (Cancel)", "Destination (Cancel)", "Detail Item No (Cancel)",
                                               "Serial Card No (Cancel)", "Order Qty (Cancel)"])],
    dm_dests=[
        (T_D, "Update", "Replacement on the cancelled case lines",
         [("A1", "ORDER_DT_REPLACEMENT", "Order date of the replacement"),
          ("A2", "CUSTOMER_ORDER_NO_REPL.", "Replacement customer order"),
          ("A3", "DESTINATION_CD_REPL.", "Replacement destination"),
          ("A4", "DETAILED_ITEM_NO_REPL.", "Replacement detail item"),
          ("A5", "SERIAL_NO_REPL.", "Replacement serial"),
          ("A6", "ORDER_STATUS_QTY_REPL.", "Replacement quantity"),
          ("", "REPLACEMENT_STS", "'1' Already Change"),
          ("", "CHANGED_BY / _DT", "User who clicked / today")],
         [("ASN_NO", "B1"), ("PO_NO", "B2"), ("SHIPPING_PART_NO", "B3"), ("CASE_NO", "B4"), ("ORDER_DT", "B6"),
          ("CUSTOMER_ORDER_NO", "B7"), ("DESTINATION_CD", "B8"), ("DETAILED_ITEM_NO", "B9"), ("SERIAL_NO", "B10")]),
        (T_OC, "Update", "Cancelled order line replaced",
         [("", "CANCEL_MAPPED_FLAG", "'1' replaced"), ("", "CHANGED_BY / _DT", "User who clicked / today")],
         [("SHIPPING_PART_NO", "B3"), ("ORDER_DT", "B6"), ("CUSTOMER_ORDER_NO", "B7"), ("DESTINATION_CD", "B8"),
          ("DETAILED_ITEM_NO", "B9"), ("SERIAL_NO", "B10")]),
    ],
    data_structure=DS,
    ds_title="8. Data Structure (business tables, sample data)",
    ds_notes=["Types and lengths: final ERD. Yellow = new cross dock table.",
              "Status column (to confirm): DR uses CANCEL_MAPPED_FLAG on both tables; the ERD has REPLACEMENT_STS on "
              "TB_R_INSTRUCTION_D and no such flag on TB_R_H0253_ORDER_CONTROL_PRE.",
              "Order line flag (to confirm): the DR marks the cancelled order line, not the replacement line; nothing "
              "stops one replacement line from being used for two cancelled lines.",
              "DR Data Map swaps UPDATE_DT / UPDATE_BY (user and date); this UR writes user and date correctly."],
)
