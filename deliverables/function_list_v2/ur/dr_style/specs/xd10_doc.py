"""UR (business requirement) of XD10 ASN Cross Dock Creation (Screen), in the DR UISS-Screen layout (INV03 / INV19).
Source of truth: DR XD10_UISS_Screen_ASNCrossDockCreation rev 0.1 (FID) Zsi Zsi, 13-Nov-26), incl. its sheets
Item Desc / Operation Desc / Display Message / Data Map / TB_M_SYSTEM / DS (ASN Creation) / DS (ASN Submit), plus the
decision of 8-Dec-26 (cross dock ASN only through XD10).
Build (generate-dr-screen engine):
  python3 screen_engine.py xd10_doc.py 3._DR_UISS_INV03_-_Ready_Cargo_Adjustment_Screen.xlsx \
          UR_UISS_XD10_ASNCrossDockCreation_Screen.xlsx
Mockups: media/xd10/figNN.png next to this file (rendered from the DR Screen Layout)."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ur_ds  # noqa: E402

ur_ds.install()

MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media", "xd10")


def img(n):
    return os.path.join(MEDIA, f"fig{n:02d}.png")


T_H, T_D = "TB_R_INSTRUCTION_H", "TB_R_INSTRUCTION_D"
T_CL, T_SYS = "TB_R_CASE_LABEL_LAST_SEQ", "TB_M_SYSTEM"
T_DM, T_DP = "TB_R_DAILY_ORDER_MANIFEST", "TB_R_DAILY_ORDER_PART"
T_PM, T_PP = "TB_R_PRA_DAILY_ORDER_MANIFEST", "TB_R_PRA_DAILY_ORDER_PART"
T_OC = "TB_R_H0253_ORDER_CONTROL_PRE"

# ---------------------------------------------------------------- Screen Layout: (title, image, callouts)
LAYOUT = [
    ("ASN Cross Dock Creation - Initial Mode", img(1), [
        ((0.12, 0.25), ["Criteria: Delivery Date, Route, Rit, Part No,", "Submit ASN Status (mockup shows two only)."], "G"),
        ((0.92, 0.37), ["Search shows the parts ready for ASN.", "Clear empties the grid."], "G"),
        ((0.55, 0.66), ["Grid empty until Search is clicked", "(the DR uses the same picture as figure 2)."], "G")]),
    ("ASN Cross Dock Creation - Search, no data found", img(2), [
        ((0.50, 0.77), ["Nothing matches: grid shows", "'MNSPSTD006E : No Data Found'."], "R")]),
    ("ASN Cross Dock Creation - Search, data found", img(3), [
        ((0.80, 0.30), ["Hold Part: stop ASN for the checked", "order date and part."], "R"),
        ((0.03, 0.62), ["Check box: choose the rows", "for Hold Part or Create ASN."], "G"),
        ((0.56, 0.66), ["Ready / Partial Ready / Not Ready:", "cases with label and PO vs all cases."], "G"),
        ((0.94, 0.92), ["Create ASN opens the ASN summary", "of the checked rows."], "G")]),
    ("Expand Mode - as TMMIN (all cases of the row)", img(4), [
        ((0.05, 0.47), ["Arrow opens the cases of one row."], "G"),
        ((0.30, 0.64), ["Cases with Case No and PO: Ready.", "Remaining QTY = not yet delivered."], "G"),
        ((0.85, 0.76), ["Cases without PO: Not Ready,", "cannot go into an ASN yet."], "R")]),
    ("Expand Mode - as Supplier (only cases with PO and manifest)", img(5), [
        ((0.40, 0.66), ["A supplier sees only its own cases", "that already have a PO and a manifest."], "G")]),
    ("Create ASN Cross Dock - summary of the ASN before submit", img(6), [
        ((0.30, 0.20), ["ASN No is empty: it is given at Submit."], "G"),
        ((0.30, 0.44), ["Delivery Date and Rit can be chosen;", "Route follows the delivery schedule."], "G"),
        ((0.86, 0.51), ["Generate Case Label: new free label", "when a label is still used."], "R"),
        ((0.45, 0.81), ["Per case: PO, manifest, manifest item,", "PO quantity."], "G"),
        ((0.89, 0.89), ["Submit: saves the ASN and", "its sub manifest."], "G")]),
    ("Case label (PDF from Download Case Label)", img(7), [
        ((0.45, 0.42), ["Barcode label per case: 'TMMIN - SP EXPORT',", "label code, case number, print time."], "G")]),
]

# ---------------------------------------------------------------- Item Desc
items = [
    ("Part List - Search Criteria", [
        ("Delivery Date", T_H, "DELIVERY_DATE", "Date", "-", "I", "Date picker", "Left", "Today's date", "N", "YYYY-MM-DD", "Valid date", "Planned delivery date of the part (to confirm: the mockup does not show it)."),
        ("Route", T_H, "SUB_ROUTE_CD", "Varchar", "4", "I", "Free text", "Left", "Blank", "N", "-", "-", "Contains the typed text."),
        ("Rit", T_H, "SUB_ROUTE_SEQ", "Varchar", "1", "I", "Dropdown (search, multi)", "Left", "-All-", "N", "-", "-", "Trip number of the route on that day."),
        ("Part No", T_H, "SHIPPING_PART_NO", "Varchar", "15", "I", "Free text", "Left", "Blank", "N", "-", "-", "Contains the typed text. Mockup marks it mandatory (to confirm)."),
        ("Submit ASN Status", "Status list", "SUBMIT_ASN_STS", "Varchar", "1", "I", "Dropdown (search, multi)", "Left", "Blank (all)", "N", "code - name", "-", "Ready, Partial Ready, Not Ready."),
    ]),
    ("Part List - Grid (one row per order date, supplier and part)", [
        ("Check box", "-", "-", "-", "-", "I", "Check box", "Center", "Unchecked", "-", "-", "-", "Rows for Hold Part / Create ASN."),
        ("Action", "-", "-", "-", "-", "I", "Expand arrow", "Center", "-", "-", "-", "-", "Shows the cases of the row."),
        ("Customer Order Date", T_H, "ORDER_DT", "Date", "-", "O", "Label", "Center", "Value", "-", "YYYY-MM-DD", "-", "Date of the overseas customer order."),
        ("Supplier", T_H, "SUPPLIER_CD + SUPPLIER_PLANT", "Varchar", "4 + 1", "O", "Label", "Center", "Value", "-", "XXXX-X", "-", "Supplier and plant."),
        ("Sub Supplier", T_H, "SUB_SUPP_CD + SUB_SUPP_PLANT", "Varchar", "4 + 1", "O", "Label", "Center", "Value", "-", "XXXX-X", "-", "'-' when there is none."),
        ("Part No", T_H, "SHIPPING_PART_NO", "Varchar", "15", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("Case QTY", T_H, "CASE", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "Number of cases ordered."),
        ("Case QTY Readiness", T_D, "CASE_NO", "Integer", "-", "O", "Label", "Right", "Value", "-", "#,##0", "-", "Number of different cases that already have a case label."),
        ("Submit ASN Status", T_H, "SUBMIT_ASN_STS", "Varchar", "1", "O", "Label", "Left", "Value", "-", "code - name", "-", "e.g. '1 - Ready'."),
        ("Hold Status", T_H, "HOLD_STS", "Varchar", "1", "O", "Label", "Left", "Value", "-", "code - name", "-", "'1 - Yes' when on hold."),
        ("Created / Changed By, Date", T_H, "CREATED_* / CHANGED_*", "Varchar / Date", "20", "O", "Label", "Left", "Value", "-", "YYYY-MM-DD", "-", "-"),
    ]),
    ("Part List - Expand (cases of a row)", [
        ("Check box", "-", "-", "-", "-", "I", "Check box", "Center", "Unchecked", "-", "-", "-", "Cases for Hold Case (TMMIN only)."),
        ("Case No", T_D, "CASE_NO", "Varchar", "8", "O", "Label", "Center", "Value", "-", "-", "-", "Case label number; empty when no label yet."),
        ("QTY", T_D, "PO_QTY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "Pieces of the case (total per PO)."),
        ("Remaining QTY", T_D, "REMAINING_QTY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "Pieces not yet delivered."),
        ("Destination", T_D + " / destination master", "DESTINATION_CD + name", "Varchar", "7 + 36", "O", "Label", "Left", "Value", "-", "code - name", "-", "TMMIN view only."),
        ("Customer Order No", T_D, "CUSTOMER_ORDER_NO", "Varchar", "8", "O", "Label", "Center", "Value", "-", "-", "-", "TMMIN view only."),
        ("Order QTY", T_D, "ORDER_STATUS_QTY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "TMMIN view only."),
        ("PO No", T_D, "PO_NO", "Varchar", "20", "O", "Label", "Center", "Value", "-", "-", "-", "Empty when no PO yet."),
        ("PO Status", T_D, "PO_STS", "Varchar", "1", "O", "Label", "Left", "Value", "-", "name", "-", "Ready / Not Ready."),
        ("Hold Status", T_D, "HOLD_STS", "Varchar", "1", "O", "Label", "Left", "Value", "-", "name", "-", "TMMIN view only (not in mockup, to confirm)."),
    ]),
    ("Create ASN Cross Dock - Header", [
        ("ASN No", "System", "ASN_NO", "Varchar", "20", "O", "Label", "Left", "Blank", "-", "-", "-", "Given at Submit."),
        ("Supplier / Sub Supplier", T_H, "SUPPLIER / SUB_SUPP", "Varchar", "4 + 1", "O", "Label", "Left", "From the checked rows", "-", "XXXX-X", "-", "-"),
        ("Delivery Date", "Key-in", "-", "Date", "-", "I", "Date picker", "Center", "From the rows", "Y", "YYYY-MM-DD", "Valid date", "Date the cases are delivered."),
        ("Rit", "Delivery schedule", "RUN_SEQ", "Integer", "-", "I", "Dropdown", "Center", "From the schedule", "Y", "-", "-", "Trip of the route (DR: enabled)."),
        ("Route", "Delivery schedule", "RTEGRPCD", "Varchar", "4", "O", "Dropdown (follows)", "Center", "From the schedule", "Y", "-", "-", "Follows the delivery schedule of the supplier, dock and date."),
        ("Delivery QTY", T_D, "PO_QTY", "Integer", "8", "O", "Label", "Right", "Calculated", "-", "#,##0", "-", "Total pieces of the ASN."),
        ("Case QTY", T_D, "CASE_NO", "Integer", "-", "O", "Label", "Right", "Calculated", "-", "#,##0", "-", "Number of cases of the ASN."),
    ]),
    ("Create ASN Cross Dock - Grid and Expand", [
        ("Case No / Part No / PCS QTY", T_D, "CASE_NO / SHIPPING_PART_NO / PO_QTY", "Varchar / Integer", "8 / 15 / 8", "O", "Label", "Left", "Value", "-", "-", "-", "One row per case."),
        ("PO No / Manifest No / Manifest Item No / PO QTY", T_D, "PO_NO / MANIFEST_NO / MANIFEST_ITEM / PO_QTY", "Varchar / Integer", "20 / 20 / 4 / 8", "O", "Label", "Left", "Value", "-", "-", "-", "Expand of a case."),
    ]),
]

# ---------------------------------------------------------------- Operation Desc
def T_(t): return ("t", t)
def KB(f, v, op="="): return ("kvb", f, op, v)


ops = [
    ("1.", "Open the screen", [
        ("a", [T_("Who: the supplier (or sub supplier) of a cross dock part, and the TMMIN cross dock team. When: the cases of "
                  "a customer order have labels and a PO and must be delivered."),
               T_("The user opens ASN Cross Dock Creation from the side menu. The grid is empty (Initial Mode)."),
               T_("Decision 8-Dec-26: in the regular ASN screens (ASN03 / ASN04) the user can NOT create an ASN for a part "
                  "with Cross Dock Flag X. All cross dock ASN goes through this screen.")])]),
    ("2.", "Search", [
        ("a", [T_("The user fills the criteria and clicks [Search]:"),
               KB("Delivery Date", "one date (default today)"), KB("Route", "contains the typed text"),
               KB("Rit", "one or more trips"), KB("Part No", "contains the typed text"),
               KB("Submit ASN Status", "one or more of Ready / Partial Ready / Not Ready")]),
        ("b", [T_("A supplier sees only rows where its company is the supplier or the sub supplier. TMMIN (company 1000) "
                  "sees all rows."),
               T_("Only rows that are not yet fully submitted are shown. Newest Customer Order Date first."),
               T_("No row found: the grid shows 'MNSPSTD006E : No Data Found'.")])]),
    ("3.", "Expand a row", [
        ("a", [T_("The user clicks the arrow of a row. TMMIN sees all cases of the row with destination, customer order, "
                  "order quantity, PO and hold status."),
               T_("A supplier sees only the cases that already have a PO and a manifest.")])]),
    ("4.", "Hold Part", [
        ("a", [T_("The user (TMMIN) checks one or more rows and clicks [Hold Part]. No row checked: [MSG1]."),
               T_("Else the system asks [MSG2]. Yes: the order date and part are put on hold; Hold Status shows Yes. "
                  "A part on hold cannot go into an ASN (proposed). No: nothing changes."),
               T_("The DR has no way to release the hold (to confirm: release happens in XD11 change order).")])]),
    ("5.", "Hold Case", [
        ("a", [T_("In the expand, the user (TMMIN) checks one or more cases and clicks [Hold Case]. No case checked: [MSG3]."),
               T_("Else the system asks [MSG4]. Yes: the case is put on hold. No: nothing changes."),
               T_("The button is not in the mockup (to confirm where it is shown).")])]),
    ("6.", "Create ASN", [
        ("a", [T_("The user checks one or more rows and clicks [Create ASN]. No row checked: [MSG5]."),
               T_("Else the system asks [MSG6]. Yes: the screen Create ASN Cross Dock opens with the checked cases. "
                  "Nothing is saved yet.")]),
        ("b", [T_("Header: ASN No empty, Supplier and Sub Supplier of the rows, Delivery Date, Rit and Route from the "
                  "delivery schedule of the supplier, Delivery QTY (total pieces) and Case QTY (number of cases)."),
               T_("Grid: one row per case (Case No, Part No, PCS QTY); expand shows PO, manifest, manifest item, PO QTY."),
               T_("The DR has no Back / Cancel button on this screen (to confirm).")])]),
    ("7.", "Submit ASN", [
        ("a", [T_("The user checks the summary and clicks [Submit]."),
               T_("If a case label of the ASN is still used on another ASN, the system shows [MSG7] and stops. The user "
                  "generates a new label first (step 8)."),
               T_("Else the system asks [MSG8]. No: nothing is saved.")]),
        ("b", [T_("Yes: the system gives the ASN No = supplier code (4) + plant (1) + day (DD) + month code + year (YY) + "
                  "running number (001). The sub supplier code is used when the part has a sub supplier."),
               T_("The system saves the ASN (delivery manifest and parts) with a sub manifest number per manifest, adds the "
                  "delivered quantity to the daily order, marks the case labels as used on this ASN, marks the cases as "
                  "submitted with the ASN No, and marks the customer order lines as PO mapped."),
               T_("The DR has no success message and does not say where the user goes next (to confirm).")])]),
    ("8.", "Generate Case Label", [
        ("a", [T_("The user clicks [Generate Case Label]. The system takes the next free case label of the supplier."),
               T_("No free label: [MSG9], stop. Else the case gets the new label number and the system shows [MSG10].")])]),
    ("9.", "Download Case Label", [
        ("a", [T_("The user clicks [Download Case Label]. The system makes one PDF with a barcode label per case: "
                  "'TMMIN - SP EXPORT', label code (e.g. E1), case number (e.g. 00034E00), printed date and time."),
               T_("The button is not in the mockup of figure 6 (to confirm its place).")])]),
    ("10.", "Clear", [
        ("a", [T_("[Clear] empties the grid. The criteria go back to the defaults (proposed).")])]),
    ("11.", "Paging", [
        ("a", [T_("First / Prev / Next / Last / Go move between pages. Refer to Gen Desc 3.")])]),
]

# ---------------------------------------------------------------- Display Message (texts verbatim from the DR)
msgs = [
    ("Click [Hold Part]", "No row checked", "Error", "Please select at least 1 record data!", "Check a row"),
    ("Click [Hold Part]", "Rows checked", "Confirm", "Are you sure to hold Order Date {Param.OrderDate} and Part No {Param.PartNo}", "Click [OK] or [Yes]"),
    ("Click [Hold Case]", "No case checked", "Error", "Please select at least 1 record data!", "Check a case"),
    ("Click [Hold Case]", "Cases checked", "Confirm", "Are you sure to hold Case No {Param.CaseNo}", "Click [OK] or [Yes]"),
    ("Click [Create ASN]", "No row checked", "Error", "Please select at least 1 record data!", "Check a row"),
    ("Click [Create ASN]", "Rows checked", "Confirm", "Are you sure to create ASN?", "Click [OK] or [Yes]"),
    ("Click [Submit ASN]", "A case label is still used on another ASN", "Error", "Case Label {Param.CaseNo} still used on ASN No {Param.ASNNo}. Please Generate New Case Label!", "Click [Generate Case Label]"),
    ("Click [Submit ASN]", "All labels free", "Confirm", "Are you sure to submit ASN No from Case No {Param.Case No} and PO No {Param.PONo}?", "Click [OK] or [Yes]"),
    ("Click [Generate Case Label]", "No free case label", "Error", "Case No not available for create ASN Please contact TMMIN team", "Contact TMMIN"),
    ("Click [Generate Case Label]", "New label given", "Info", "Case Lable Already update and available", "-"),
]

# ---------------------------------------------------------------- Data Structure
AUD = [("CREATED_BY / CREATED_DT", "Varchar / Date", "20", "NOT NULL", "", "User who created the row and when"),
       ("CHANGED_BY / CHANGED_DT", "Varchar / Date", "20", "NULL", "", "User who last changed the row and when")]
H_ROWS = [("ORDER_DT", "Date", "", "NOT NULL", "PK", "Customer order date"),
          ("SHIPPING_PART_NO", "Varchar", "15", "NOT NULL", "PK", "Part number"),
          ("SUPPLIER_CD", "Varchar", "4", "NOT NULL", "PK", "Supplier code"),
          ("SUPPLIER_PLANT", "Varchar", "1", "NOT NULL", "PK", "Supplier plant"),
          ("ORDER_STATUS_QTY", "Integer", "8", "NULL", "", "Pieces ordered"),
          ("SUB_SUPP_CD / SUB_SUPP_PLANT", "Varchar", "4 / 1", "NULL", "", "Sub supplier, when the part has one"),
          ("CASE", "Integer", "8", "NULL", "", "Number of cases ordered"),
          ("DELIVERY_DATE", "Date", "", "NULL", "", "Planned delivery date"),
          ("SUB_ROUTE_CD / SUB_ROUTE_SEQ", "Varchar", "4 / 1", "NULL", "", "Route and trip (Rit)"),
          ("SUBMIT_ASN_STS", "Varchar", "1", "NULL", "", "Readiness for ASN: Ready, Partial Ready, Not Ready"),
          ("HOLD_STS", "Varchar", "1", "NULL", "", "Part put on hold by TMMIN"),
          ("ALREADY_SUBMIT_STS", "Varchar", "1", "NULL", "", "1 = all cases already in an ASN (row hidden)")] + AUD
D_ROWS = [("ORDER_DT / SHIPPING_PART_NO / SUPPLIER_CD / SUPPLIER_PLANT", "Date / Varchar", "- / 15 / 4 / 1", "NOT NULL", "PK", "Link to the part row"),
          ("CUSTOMER_ORDER_NO", "Varchar", "8", "NOT NULL", "PK", "Customer order number"),
          ("DESTINATION_CD", "Varchar", "7", "NOT NULL", "PK", "Destination (overseas customer)"),
          ("DETAILED_ITEM_NO / SERIAL_NO", "Varchar", "4 / 7", "NOT NULL", "PK", "Line of the customer order"),
          ("SEQ_NO", "Varchar", "4", "NOT NULL", "PK", "Running number of the case line"),
          ("SUB_SUPP_CD / SUB_SUPP_PLANT", "Varchar", "4 / 1", "NULL", "", "Sub supplier"),
          ("ORDER_STATUS_QTY", "Integer", "8", "NULL", "", "Pieces ordered on the line"),
          ("PO_NO / PO_ITEM", "Varchar", "20 / 4", "NULL", "", "PO given to the supplier"),
          ("MANIFEST_NO / MANIFEST_ITEM", "Varchar", "20 / 4", "NULL", "", "Delivery manifest of the PO"),
          ("PO_QTY / REMAINING_QTY", "Integer", "8", "NULL", "", "Pieces in the case / not yet delivered"),
          ("CASE_NO", "Varchar", "8", "NULL", "", "Case label number"),
          ("PO_STS", "Varchar", "1", "NULL", "", "PO Ready / Not Ready"),
          ("HOLD_STS", "Varchar", "1", "NULL", "", "Case put on hold by TMMIN"),
          ("ALREADY_SUBMIT_STS", "Varchar", "1", "NULL", "", "1 = case already in an ASN"),
          ("ASN_NO / SUB_MANIFEST_NO", "Varchar", "20 / 20", "NULL", "", "ASN and sub manifest given at Submit"),
          ("*_REPLACEMENT / REPLACEMENT_STS", "mixed", "-", "NULL", "", "Used by XD11 Change Order Number")] + AUD
CL_ROWS = [("SUPPLIER_CD / SUPPLIER_PLANT_CD", "Varchar", "TBD", "TBD", "PK", "Supplier of the label"),
           ("INITIAL_PALETIZE_CD", "Varchar", "TBD", "TBD", "PK", "Label code (e.g. E1)"),
           ("CASE_LABEL_LAST_SEQ", "Varchar", "TBD", "TBD", "PK", "Running number of the label"),
           ("USED_FLAG", "Varchar", "1", "NULL", "", "1 = label used on an ASN; empty = free"),
           ("ASN_LAST_SEQ", "Varchar", "TBD", "NULL", "", "ASN No the label is used on")]

SH = ["CASE", "KEY", "VALUES", "WHAT IT SHOWS"]
SW = [0.15, 0.25, 0.38, 0.22]
DS = [
    dict(title=f"A. {T_H} - cross dock part per order date and supplier (new)", rows=H_ROWS,
         note="One row per order date, part and supplier. Filled before this screen (instruction batch); read and held here."),
    dict(title="A1. Sample data - part list (grid)", heads=SH, widths=SW, rows=[
        ("Ready, on hold", "2026-11-11 / 5011-1 / 312500K205", "3 cases, 3 with label, Ready, Hold Yes", "Held part: no ASN"),
        ("Ready", "2026-11-10 / 5011-1 / 312500K205", "3 cases, 3 with label, Ready, Hold No", "Can go into an ASN"),
        ("Not Ready", "2026-11-09 / 5011-1 / 312500K205", "13 cases, 0 with label", "Waits for labels / PO"),
        ("With sub supplier", "2026-11-11 / 0005-X, sub 5238-3 / 52119BZV60", "9 cases, 9 with label, Ready", "Seen by 0005-X and 5238-3"),
        ("Partial Ready", "2026-11-10 / 0005-X, sub 5238-3 / 52119BZV60", "6 cases, 3 with label", "Only 3 cases can be sent")]),
    dict(title=f"B. {T_D} - cases of a part per customer order line (new)", rows=D_ROWS,
         note="One row per customer order line and case. Updated at Hold Case, Generate Case Label and Submit."),
    dict(title="B1. Sample data - cases (expand) and ASN", heads=SH, widths=SW, rows=[
        ("Case ready", "50111XEY / S1036021 / 9790110", "2 pcs, remaining 0, PO A7501286 Ready", "TOYOTA MOTOR CORPORATION"),
        ("Second order", "50111XF2, 50111XF4 / S1036022 / 9790110", "2 pcs each, PO A7501286 Ready", "Same PO, two cases"),
        ("No PO yet", "(no case) / OS633334 / 9104051", "2 pcs, remaining 2, Not Ready", "TOYOTA MOTOR SALES USA; supplier does not see it"),
        ("Create ASN", "0005-X, sub 5238-3, 2026-11-17, Rit 1, Route SD03", "Delivery QTY 6, Case QTY 3, manifest 3X26WA67 item 0003", "Summary before Submit"),
        ("Submitted", "ASN No 5238317B26001 (example)", "5238 + 3 + 17 + B (November) + 26 + 001", "Built from the rule; XD11 sample shows 52383M2026001 (to confirm)")]),
    dict(title=f"C. {T_CL} - case labels of a supplier (existing, to confirm types)", yellow=False, rows=CL_ROWS,
         note="Sample: label 00034E00, code E1, printed 17/11/2026 09:53:39."),
    dict(title="D. Status lists (TB_M_SYSTEM, read only)", heads=["LIST", "CODE", "NAME", "USED FOR"], widths=SW, rows=[
        ("SUBMIT_ASN_STS", "0 / 1 / 2", "Not Yet Ready / Ready / Partial Ready", "Submit ASN Status (mockup shows 3 - Not Ready, to confirm)"),
        ("Hold status", "Y (DR) / 1 - Yes, 2 - No (mockup)", "On hold / not on hold", "Hold Status (to confirm code)"),
        ("CONVERT_MONTH", "1-9, A, B, C", "January ... December", "Month code in the ASN No")]),
    dict(title="E. Other tables written at Submit (existing)", heads=["TABLE", "WHAT IT HOLDS", "WHAT SUBMIT DOES", "NOTE"],
         widths=[0.30, 0.22, 0.30, 0.18], rows=[
             (T_DM, "ASN header per sub manifest", "New row, status '0', ASN No = invoice no", "Existing ASN table"),
             (T_DP, "ASN parts per sub manifest", "New rows per case / part", "Existing ASN table"),
             (T_PM + " / " + T_PP, "Daily order of the supplier", "Delivered quantity added, remaining reduced", "Existing PRA tables"),
             (T_OC, "Customer order lines from GTOPAS", "PO mapped flag set to '1'", "Replicated table")]),
]

DOC = dict(
    header=dict(phase="UR", project="Cross Dock", block="Transaction", function="XD10 - ASN Cross Dock Creation",
                document="UISS-Screen", version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "", "Newly created (UR): business requirement from DR XD10 rev 0.1")],
    cover_title="Cross Dock",
    objective=["Business owner: supplier / sub supplier of cross dock parts and the TMMIN cross dock team. This screen "
               "creates the ASN (delivery notice) for cross dock cases that have a case label and a PO.",
               "The user finds the parts ready for delivery, can hold a part or a case (TMMIN), checks the ASN summary, "
               "makes a new case label when needed and submits the ASN.",
               "Decision 8-Dec-26: parts with Cross Dock Flag X can not get an ASN in ASN03 / ASN04; all cross dock ASN "
               "goes through this screen."],
    buttons=[("Search", "Shows the parts ready for ASN that match the criteria."),
             ("Clear", "Empties the grid."),
             ("Expand (arrow)", "Shows the cases of a row."),
             ("Hold Part", "Puts the checked order date and part on hold (TMMIN)."),
             ("Hold Case", "Puts the checked cases on hold (TMMIN)."),
             ("Create ASN", "Opens the ASN summary of the checked rows."),
             ("Generate Case Label", "Gives a case a new free label."),
             ("Download Case Label", "Gives the PDF barcode labels of the cases."),
             ("Submit", "Saves the ASN and gives the ASN No."),
             ("Paging", "First, Prev, Next, Last, Go.")],
    screen_modes=[("Initial", "Enabled, defaults", "Grid header, no record"),
                  ("No Data Found", "Enabled, as entered", "'No Data Found' row"),
                  ("Data Found", "Enabled, as entered", "Parts listed"),
                  ("Expand", "Enabled, as entered", "Cases of a row shown"),
                  ("Create ASN Cross Dock", "Header: Date / Rit enabled", "Cases of the ASN shown")],
    button_matrix_cols=["Search", "Lbl", "Clear", "Create", "Hold P.", "Hold C.", "Downl.", "Submit"],
    button_matrix=[('E', 'H', 'E', 'D', 'D', 'H', 'H', 'H'), ('E', 'H', 'E', 'D', 'D', 'H', 'H', 'H'), ('E', 'H', 'E', 'E', 'E', 'H', 'H', 'H'), ('E', 'H', 'E', 'E', 'E', 'E', 'H', 'H'), ('H', 'E', 'H', 'H', 'H', 'H', 'E', 'E')],
    button_notes=["SN = screen mode no. H = not on this screen. Hold P. / Hold C. = Hold Part / Hold Case (TMMIN).",
                  "Lbl = Generate Case Label, Downl. = Download Case Label.",
                  "Hold Case in Expand mode and the Hold buttons for suppliers are not in the DR matrix (proposed)."],
    flow=dict(screen="ASN Cross Dock Creation",
              actions=["Search, Clear, Expand,", "Hold Part, Hold Case (TMMIN),", "Create ASN"],
              next=[("Create ASN Cross Dock", "[Create ASN]"),
                    ("Case label PDF / ASN saved", "[Download Case Label] / [Submit]")]),
    layout=LAYOUT,
    items=items,
    item_notes=["Req.: Y = mandatory, N = optional. Table names refer to sheet Data Structure.",
                "Search criteria: Item Desc lists five fields, the mockup only Part No (mandatory) and Submit ASN Status "
                "(to confirm)."],
    op_title="ASN Cross Dock Creation - what the user does and what the system does",
    ops=ops,
    messages=msgs,
    message_notes=["Message texts are copied from the DR (Display Message / Operation Desc) without change, incl. typos.",
                   "Param.OrderDate / PartNo / CaseNo / ASNNo / PONo = values of the checked rows.",
                   "No success message after Hold Part, Hold Case and Submit in the DR (to confirm)."],
    dm_sources=[("Create ASN Cross Dock screen (A)", ["ASN No", "Supplier", "Sub Supplier", "Delivery Date", "Rit", "Route",
                                                       "Delivery QTY", "Case QTY", "Case No", "Part No", "PCS QTY", "PO No",
                                                       "Manifest No", "Manifest Item No", "PO QTY"]),
                ("Part List grid (B)", ["Customer Order Date", "Part No", "Case No (expand)"])],
    dm_dests=[
        (T_H, "Update", "Hold Part",
         [("", "HOLD_STS", "On hold"), ("", "CHANGED_BY / _DT", "User who clicked / today")],
         [("ORDER_DT", "B1"), ("SHIPPING_PART_NO", "B2")]),
        (T_D, "Update", "Hold Case",
         [("", "HOLD_STS", "On hold"), ("", "CHANGED_BY / _DT", "User who clicked / today")], [("CASE_NO", "B3")]),
        (T_D, "Update", "Generate Case Label",
         [("", "CASE_NO", "Next free label of the supplier")], [("CASE_NO", "A9")]),
        (T_DM, "Insert", "Submit: ASN header",
         [("", "ASN_NO / INVOICE_NO", "Supplier (or sub supplier) + plant + DD + month code + YY + 001"),
          ("A2", "SUPPLIER / SUB_SUPP", "Supplier, Sub Supplier of the screen"), ("A13", "MANIFEST_NO", "Manifest of the case"),
          ("", "SUB_MANIFEST_NO", "Manifest No + next running number"), ("A4", "DELIVERY_DT_ADJUST", "Delivery Date (also shipping date)"),
          ("A5", "SUB_ROUTE_SEQ / _CD", "Rit / Route"), ("", "TOTAL_ITEM / TOTAL_QTY", "Count of parts / sum of pieces"),
          ("", "ASN_DATE / STATUS", "Today / '0'"), ("", "CREATED_BY / _DT", "User who clicked Submit / today")], []),
        (T_DP, "Insert", "Submit: ASN parts",
         [("A12", "PO_NO / PO_ITEM", "PO of the case"), ("A9", "CASE_NO", "Case"), ("A10", "PART_NO", "Part"),
          ("A15", "DELIVERY_QTY", "Pieces"), ("", "ASN_NO / SUB_MANIFEST_NO", "As the header"),
          ("", "RECEIVE_PLANT_NAME", "'SUNTER 1'"), ("", "STATUS", "'0'")], []),
        (T_PM + " / " + T_PP, "Update", "Submit: daily order",
         [("A15", "DELIVERY_QTY", "Plus the pieces of the ASN (manifest total too)"),
          ("", "REMAIN_QTY", "Order quantity minus delivered (manifest total too)")], [("MANIFEST_NO", "A13"), ("MANIFEST_ITEM_NO", "A14")]),
        (T_CL, "Update", "Submit: case label used",
         [("", "USED_FLAG", "'1'"), ("", "ASN_LAST_SEQ", "ASN No")], [("label number", "A9")]),
        (T_D, "Update", "Submit: case submitted",
         [("", "SUBMIT STATUS", "Submitted: ALREADY_SUBMIT_STS (DR writes SUBMIT_ASN_STS, to confirm)"), ("", "ASN_NO / SUB_MANIFEST", "As the header"),
          ("", "CHANGED_BY / _DT", "User / today")], [("CASE_NO", "A9"), ("PO_NO", "A12"), ("MANIFEST_NO", "A13")]),
        (T_OC, "Update", "Submit: order line PO mapped",
         [("", "PO_MAPPED_FLAG", "'1'"), ("", "changed by / date", "User / today")], [("customer order line", "B")]),
    ],
    data_structure=DS,
    ds_title="8. Data Structure (business tables, sample data)",
    ds_notes=["Types and lengths: final ERD. Yellow = new cross dock table.",
              "Hold code (to confirm): Operation Desc writes 'Y', the mockup shows '1 - Yes' / '2 - No', XD11 reads '1'.",
              "Submit ASN Status (to confirm): status list 0 Not Yet Ready / 1 Ready / 2 Partial Ready; mockup shows "
              "'3 - Not Ready'.",
              "The cases are not reserved between Create ASN and Submit; two users could pick the same case (to confirm).",
              "When all cases of a part row are submitted the row gets ALREADY_SUBMIT_STS 1 and leaves the grid "
              "(DR Data Map note, to confirm)."],
)
