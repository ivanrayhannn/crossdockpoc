"""Example spec for generate-dr-screen: DR Shipping Data Rack (Screen) v0.2.
Build: python3 scripts/screen_engine.py examples/shipping_data_rack_doc.py <inv03.xlsx> DR_UISS_DR_Shipping_Data_Rack_Screen.xlsx
MEDIA = folder with the FO mockup images (image1.png ... image6.png extracted from the FO xlsx)."""
import os
MEDIA = os.environ.get("DR_MEDIA", "/home/claude/work/fo_media")
T_WP, T_H, T_INV, T_CONT = "TB_R_RPM_WITH_PART", "TB_R_RPM_WOP_PART_H", "TB_R_RPM_WOP_PART_INV", "TB_R_RPM_WOP_PART_CONT"

# ---------------------------------------------------------------- Screen Layout: (title, image, callouts)
# callout = ((fx, fy) target as fraction of the image, [text lines], "G" green info | "R" red rule)
LAYOUT = [
    ("Initial Mode / Search Mode - tab With Part", os.path.join(MEDIA, "image1.png"), [
        ((0.68, 0.18), ["Search criteria: Shipment Date or BL Date", "must be filled (MSG1)."], "G"),
        ((0.80, 0.53), ["Upload Data Type + download template,", "[Upload] and [Delete] button."], "G"),
        ((0.75, 0.80), ["Get data from TB_R_RPM_WITH_PART.", "PIB Generated status shown in red."], "G")]),
    ("Search Mode - tab Without Part", os.path.join(MEDIA, "image2.png"), [
        ((0.45, 0.20), ["Shipment Date, Exporter Code and Packing", "Month are disabled. BL Date From required."], "R"),
        ((0.72, 0.49), ["[Cancel PIB] only on tab Without Part."], "G"),
        ((0.80, 0.75), ["Get data from TB_R_RPM_WOP_PART_H / INV /", "CONT. Container No (size), one per line."], "G")]),
    ("Upload Mode - Pop Up file selection", os.path.join(MEDIA, "image3.png"), [
        ((0.62, 0.42), ["Pop-up opens directly after [Upload].", "[Open] runs the upload, [Cancel] = no upload."], "G")]),
    ("Delete Mode - Pop Up confirmation", os.path.join(MEDIA, "image4.png"), [
        ((0.80, 0.30), ["Confirmation shows B/L No, BL Date and", "number of rows (MSG5)."], "G")]),
    ("Cancel PIB Mode - Pop Up confirmation (tab Without Part)", os.path.join(MEDIA, "image5.png"), [
        ((0.60, 0.25), ["Confirmation shows B/L No, BL Date and CAR (MSG10)."], "G"),
        ((0.55, 0.42), ["Reminder in red: PIB must not be submitted", "to Customs yet (no system check)."], "R")]),
    ("Pop Up Success / Pop Up Error", os.path.join(MEDIA, "image6.png"), [
        ((0.25, 0.30), ["Information message (blue icon)."], "G"),
        ((0.72, 0.30), ["Error message (red icon)."], "R")]),
]

# ---------------------------------------------------------------- Item Desc
# row = (Item Name, Table/Key-in, Field, Type, Len, I/O, Control Obj, Justified, Initial Value, Req, Format, Validation, Description)
items = [
    ("Shipping Data Rack Screen - Search Criteria", [
        ("B/L No", "Screen", "BL_NO", "Varchar", "30", "I", "Textbox", "Left", "Blank", "N", "-", "-", "Exact match. Needed for Delete / Cancel PIB."),
        ("Shipment Date", "Screen", "SHIPMENT_DT", "Date", "-", "I", "Date picker", "Left", "Blank", "C", "DD/MM/YYYY", "Valid date", "Tab With Part only. Shipment Date or BL Date must be filled (MSG1)."),
        ("Invoice No", "Screen", "INV_NO", "Varchar", "30", "I", "Textbox", "Left", "Blank", "N", "-", "-", "Exact match."),
        ("Invoice Date", "Screen", "INV_DT", "Date", "-", "I", "Date picker", "Left", "Blank", "N", "DD/MM/YYYY", "Valid date", "-"),
        ("Container No", "Screen", "CONTAINER_NO", "Varchar", "17", "I", "Textbox", "Left", "Blank", "N", "-", "-", "Exact match. With Part: containers of the invoice in Shipping Data (table TBD)."),
        ("Record/Page", "Screen", "-", "Number", "3", "I", "Textbox", "Right", "13", "Y", "-", "Number > 0", "Rows per page."),
        ("Exporter Code", "Exporter master (TBD)", "EXPORTER_CD", "Varchar", "TBD", "I", "Dropdown", "Left", "Blank (All)", "N", "code - name", "-", "Tab With Part only. Blank = all."),
        ("Packing Month", "Shipping Data (TBD)", "PACKING_MONTH", "Varchar", "6", "I", "Month picker", "Left", "Blank", "N", "MM/YYYY", "Valid month", "Tab With Part only."),
        ("R/Package Type", "Screen", "RR_TYPE", "Varchar", "20", "I", "Textbox", "Left", "Blank", "N", "-", "-", "Exact match."),
        ("BL Date From", "Screen", "BL_DT", "Date", "-", "I", "Date picker", "Left", "Blank", "C", "DD/MM/YYYY", "Valid date", "Required on tab Without Part (MSG2). Needed for Delete / Cancel PIB."),
        ("BL Date To", "Screen", "BL_DT", "Date", "-", "I", "Date picker", "Left", "Blank", "N", "DD/MM/YYYY", "To >= From (MSG3)", "Blank = same as From."),
    ]),
    ("Shipping Data Rack Screen - Upload / Action", [
        ("Upload Data Type", "Screen", "-", "-", "-", "I", "Radio", "Left", "With Part", "Y", "-", "-", "With Part / Without Part."),
        ("download template", "-", "-", "-", "-", "O", "Link", "Left", "-", "-", "-", "-", "Template of the selected type."),
        ("Search", "-", "-", "-", "-", "-", "Button", "Center", "-", "-", "-", "-", "Refer to Operation Desc 2."),
        ("Clear", "-", "-", "-", "-", "-", "Button", "Center", "-", "-", "-", "-", "Refer to Operation Desc 3."),
        ("Upload", "-", "-", "-", "-", "-", "Button", "Center", "-", "-", "-", "-", "Refer to Operation Desc 6."),
        ("Delete", "-", "-", "-", "-", "-", "Button", "Center", "-", "-", "-", "-", "Refer to Operation Desc 7."),
        ("Cancel PIB", "-", "-", "-", "-", "-", "Button", "Center", "-", "-", "-", "-", "Tab Without Part only. Refer to Operation Desc 8."),
    ]),
    ("Shipping Data Rack Screen - Grid Tab With Part", [
        ("Status", "TB_M_SYSTEM", "label of STATUS", "Varchar", "1", "O", "Label", "Left", "Value", "-", "-", "-", "N = PIB Not Generated, Y = PIB Generated (red). SYSTEM_TYPE 'RPM_WITH_PART' (proposed)."),
        ("B/L No", T_WP, "BL_NO", "Varchar", "20", "O", "Label", "Left", "Value", "-", "-", "-", "PK"),
        ("BL Date", T_WP, "BL_DT", "Date", "-", "O", "Label", "Center", "Value", "-", "DD/MM/YYYY", "-", "From Shipping Data (filled by upload)."),
        ("Shipment Date", T_WP, "SHIPMENT_DT", "Date", "-", "O", "Label", "Center", "Value", "-", "DD/MM/YYYY", "-", "From Shipping Data (filled by upload)."),
        ("Invoice No", T_WP, "INV_NO", "Varchar", "25", "O", "Label", "Left", "Value", "-", "-", "-", "PK. Rack invoice (Seller Invoice No + R)."),
        ("Doc code", "-", "-", "Varchar", "3", "O", "Label", "Center", "380", "-", "-", "-", "Fixed '380' (invoice)."),
        ("Invoice Date", T_WP, "INV_DT", "Date", "-", "O", "Label", "Center", "Value", "-", "DD/MM/YYYY", "-", "-"),
        ("Seller Invoice No", T_WP, "SELLER_INV_NO", "Varchar", "20", "O", "Label", "Left", "Value", "-", "-", "-", "From Shipping Data (filled by upload)."),
        ("RR Type", T_WP, "RR_TYPE", "Varchar", "20", "O", "Label", "Left", "Value", "-", "-", "-", "PK"),
        ("RR Qty", T_WP, "RR_QTY", "Number", "6", "O", "Label", "Right", "Value", "-", "#,##0", "-", "-"),
        ("Kep Code", "TB_M_RR_SKEP", "RR_SKEP_CD", "Varchar", "TBD", "O", "Label", "Center", "Value", "-", "-", "-", "Join by RR_TYPE."),
        ("Created By / Date", T_WP, "CREATED_BY / CREATED_DT", "Varchar / Date", "20", "O", "Label", "Left", "Value", "-", "DD/MM/YY HH:MI", "-", "User and time of the upload."),
        ("Changed By / Date", T_WP, "CHANGED_BY / CHANGED_DT", "Varchar / Date", "20", "O", "Label", "Left", "Value", "-", "DD/MM/YY HH:MI", "-", "'-' if never changed."),
    ]),
    ("Shipping Data Rack Screen - Grid Tab Without Part (proposed)", [
        ("Status", T_H, "STATUS", "Varchar", "1", "O", "Label", "Left", "Value", "-", "-", "-", "Same labels as With Part."),
        ("B/L No", T_H, "BL_NO", "Varchar", "30", "O", "Label", "Left", "Value", "-", "-", "-", "PK"),
        ("BL Date", T_H, "BL_DT", "Date", "-", "O", "Label", "Center", "Value", "-", "DD/MM/YYYY", "-", "PK"),
        ("Vessel", T_H, "VESSEL", "Varchar", "17", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("Voyage", T_H, "VOYAGE", "Varchar", "7", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("POL", T_H, "POL", "Varchar", "5", "O", "Label", "Center", "Value", "-", "-", "-", "Port of loading."),
        ("POD", T_H, "POD", "Varchar", "5", "O", "Label", "Center", "Value", "-", "-", "-", "Port of discharge."),
        ("ETA", T_H, "ETA", "Date", "-", "O", "Label", "Center", "Value", "-", "DD/MM/YYYY", "-", "Arrival date."),
        ("Company Code", T_H, "COMPANY_CD", "Varchar", "4", "O", "Label", "Center", "Value", "-", "-", "-", "Shipper of the PIB (RP Importer Master)."),
        ("Invoice No", T_INV, "INV_NO", "Varchar", "30", "O", "Label", "Left", "Value", "-", "-", "-", "PK"),
        ("Invoice Date", T_INV, "INV_DT", "Date", "-", "O", "Label", "Center", "Value", "-", "DD/MM/YYYY", "-", "-"),
        ("RR Type", T_INV, "RR_TYPE", "Varchar", "20", "O", "Label", "Left", "Value", "-", "-", "-", "PK"),
        ("RR Qty", T_INV, "RR_QTY", "Number", "6", "O", "Label", "Right", "Value", "-", "#,##0", "-", "-"),
        ("Kep Code", "TB_M_RR_SKEP", "RR_SKEP_CD", "Varchar", "TBD", "O", "Label", "Center", "Value", "-", "-", "-", "Join by RR_TYPE."),
        ("Container No (Size)", T_CONT, "CONTAINER_NO / CONT_SIZE", "Varchar", "17 / 2", "O", "Label", "Left", "Value", "-", "-", "-", "All containers of the B/L, one per line."),
    ]),
]

# ---------------------------------------------------------------- Operation Desc (INV19 style)
def T_(t): return ("t", t)
def B_(t): return ("b", t)
def KV(f, v, op="="): return ("kv", f, op, v)
def KB(f, v, op="="): return ("kvb", f, op, v)
def TB(t, a): return ("tbl", t, a)
UI = "specified value [USER INPUT]"

ops = [
    ("1.", "Initial Mode", [
        ("a", [T_("All items in the search criteria are blank. Record/Page = 13, Upload Data Type = With Part."),
               T_("Tab With Part is active and the grid shows the header with no record.")]),
        ("b", [T_("Button status: refer to Gen Desc 4 (Delete and Cancel PIB disabled, Cancel PIB hidden on tab With Part).")])]),
    ("2.", "Search Mode", [
        ("a", [T_("User specified the criteria and click [Search] button, then system will retrieve record of the active tab based on specified criteria:"),
               T_("Text Box criteria condition:"),
               KB("B/L No", UI), KB("Shipment Date", "Date picker (tab With Part only)"), KB("Invoice No", UI),
               KB("Invoice Date", "Date picker"), KB("Container No", UI), KB("Record/Page", UI + ", default 13"),
               KB("Exporter Code", "Combobox (tab With Part only)"), KB("Packing Month", "Month picker (tab With Part only)"),
               KB("R/Package Type", UI), KB("BL Date From", "Date picker"), KB("BL Date To", "Date picker"),
               T_(""), T_("Condition:"),
               T_("Tab With Part: Shipment Date or BL Date From is mandatory, else display message [MSG1]."),
               T_("Tab Without Part: BL Date From is mandatory, else display message [MSG2]."),
               T_("BL Date To must be blank or >= BL Date From, else display message [MSG3]."),
               T_("Other fields are not mandatory. B/L No, Invoice No, Container No and R/Package Type: exact match.")]),
        ("b", [T_("Tab With Part:"), T_("Table:"),
               TB(T_WP, "A"), TB("TB_M_RR_SKEP", "B"), TB("TB_M_SYSTEM", "C"), T_(""), T_("Condition:"),
               KV("A.BL_NO", "param.B/L No (if filled)"), KV("A.SHIPMENT_DT", "param.Shipment Date (if filled)"),
               KV("A.INV_NO", "param.Invoice No (if filled)"), KV("A.INV_DT", "param.Invoice Date (if filled)"),
               KV("A.RR_TYPE", "param.R/Package Type (if filled)"),
               KV("A.BL_DT", "param.BL Date From AND param.BL Date To (blank = From)", op="BETWEEN"),
               KV("B.RR_TYPE", "A.RR_TYPE (left join)"), KV("C.SYSTEM_TYPE", "'RPM_WITH_PART'"), KV("C.SYSTEM_VALUE", "A.STATUS"),
               T_("Container No, Exporter Code and Packing Month are filtered through Shipping Data (table and join key TBD)."),
               T_("Order by A.BL_NO, A.INV_NO, A.RR_TYPE.")]),
        ("c", [T_("Tab Without Part:"), T_("Table:"),
               TB(T_H, "A"), TB(T_INV, "B"), TB(T_CONT, "C"), TB("TB_M_RR_SKEP", "D"), T_(""), T_("Condition:"),
               KV("B.BL_NO, B.BL_DT", "A.BL_NO, A.BL_DT"), KV("C.BL_NO, C.BL_DT", "A.BL_NO, A.BL_DT"),
               KV("A.BL_DT", "param.BL Date From AND param.BL Date To (blank = From)", op="BETWEEN"),
               KV("A.BL_NO", "param.B/L No (if filled)"), KV("B.INV_NO", "param.Invoice No (if filled)"),
               KV("B.INV_DT", "param.Invoice Date (if filled)"), KV("B.RR_TYPE", "param.R/Package Type (if filled)"),
               KV("C.CONTAINER_NO", "param.Container No (if filled)"), KV("D.RR_TYPE", "B.RR_TYPE (left join)"),
               T_("One row per B/L + Invoice No + RR Type. Container No = all containers of the B/L with size, one per line."),
               T_("Order by A.BL_NO, B.INV_NO, B.RR_TYPE.")]),
        ("d", [T_("If no record is found, system will display message [MSG4]."),
               T_("Else the grid shows the records (rows per page = Record/Page); status PIB Generated is shown in red.")])]),
    ("3.", "Clear Mode", [
        ("a", [T_("All items in the search criteria and the grid are cleared, triggered by [Clear] button. Record/Page back to 13.")])]),
    ("4.", "Switch Tab", [
        ("a", [T_("User clicks tab With Part or Without Part; system shows the grid of that tab (empty until Search)."),
               T_("Search criteria stay as filled. On tab Without Part, Shipment Date, Exporter Code and Packing Month are disabled.")])]),
    ("5.", "Download Template", [
        ("a", [T_("User clicks [download template]; system downloads the empty template of the selected Upload Data Type."),
               T_("Template layout: Appendix 1 of FO Upload (With Part / Without Part). File name and location: TBD.")])]),
    ("6.", "Upload Mode", [
        ("a", [T_("User selects Upload Data Type and clicks [Upload] button, then system opens the file selection pop-up."),
               T_("User selects the .xlsx file and clicks [Open], then system runs the upload function:"),
               KB("Upload Data Type With Part", "Upload Shipping Data and Rack Mapping (With Part)"),
               KB("Upload Data Type Without Part", "Upload Shipping Data without Part"),
               T_("User clicks [Cancel]: the pop-up closes, nothing is uploaded.")]),
        ("b", [T_("Upload success: system displays the information message [MSG9]; the grid shows the uploaded B/L."),
               T_("Upload error: system displays the error message [MSG9]; nothing is saved."),
               T_("Validation and save rules: refer to FO Upload (With Part / Without Part).")])]),
    ("7.", "Delete Mode", [
        ("a", [T_("User specified trigger [Delete] button."), T_("Delete button criteria condition:"),
               KB("B/L No", UI + " (mandatory)"), KB("BL Date From", "Date picker (mandatory); BL Date To blank or same date"),
               T_("Table:"), TB(T_WP + " (tab With Part)", "A"), TB(T_H + " (tab Without Part)", "A"), T_(""),
               T_("Condition:"),
               KV("A.BL_NO", "param.B/L No"), KV("A.BL_DT", "param.BL Date From"),
               T_("No record found: system displays message [MSG6]."),
               KV("A.STATUS", "'Y' (PIB Generated) for all rows, else system displays message [MSG7]", op="!="),
               T_("Valid: system displays the confirmation [MSG5] with B/L No, BL Date and number of rows.")]),
        ("b", [T_("User click [Yes] button."), T_("Tab With Part - Table:"), TB(T_WP, "A"),
               T_("Condition:"), KV("A.BL_NO", "param.B/L No"), KV("A.BL_DT", "param.BL Date From"),
               T_("System deletes all rows of the B/L (refer to Data Map)."), T_(""),
               T_("Tab Without Part - Table:"), TB(T_CONT, "A"), TB(T_INV, "B"), TB(T_H, "C"),
               T_("Condition:"), KV("A / B / C.BL_NO", "param.B/L No"), KV("A / B / C.BL_DT", "param.BL Date From"),
               T_("System deletes A, then B, then C in one transaction (refer to Data Map)."),
               T_("Success: system displays message [MSG8] and refreshes the grid. Error: rollback.")]),
        ("c", [T_("User click [No] button: the pop-up closes, nothing changes.")])]),
    ("8.", "Cancel PIB Mode", [
        ("a", [T_("User specified trigger [Cancel PIB] button (tab Without Part only)."), T_("Cancel PIB button criteria condition:"),
               KB("B/L No", UI + " (mandatory)"), KB("BL Date From", "Date picker (mandatory); BL Date To blank or same date"),
               T_("Table:"), TB(T_H, "A"), T_(""), T_("Condition:"),
               KV("A.BL_NO", "param.B/L No"), KV("A.BL_DT", "param.BL Date From"),
               T_("No record found: system displays message [MSG12]."),
               KV("A.STATUS", "'Y' (PIB Generated), else system displays message [MSG11]"),
               T_("Valid: system displays the confirmation [MSG10] with B/L No, BL Date, CAR and the reminder in red."),
               T_("No system check of submission to Customs (IPMS has no link to CEISA Hub).")]),
        ("b", [T_("User click [Yes] button."), T_("Table:"), TB("PIB data of the B/L (table TBD)", "A"), TB(T_H, "B"),
               T_("Condition:"), KV("A key", "TBD (refer to PIB Creation Without Part)"),
               KV("B.BL_NO", "param.B/L No"), KV("B.BL_DT", "param.BL Date From"),
               T_("System deletes A and updates B in one transaction (refer to Data Map):"),
               KV("B.STATUS", "'N' (PIB Not Generated)"), KV("B.CHANGED_BY", "Generate by System (User Login)"),
               KV("B.CHANGED_DT", "Generate by System (Sys Date)"),
               T_("The CAR is kept for the B/L and reused when the PIB is generated again (CAR column: TBD)."),
               T_("Success: system displays message [MSG13] and refreshes the grid. Error: rollback.")]),
        ("c", [T_("User click [No] button: the pop-up closes, nothing changes.")]),
        ("d", [T_("With Part has no Cancel PIB on this screen: cancel invoice on the calling screen of PIB Interface (existing)."),
               T_("Cancel per invoice or per CAR: TBD.")])]),
    ("9.", "Paging", [
        ("a", [T_("System moves to the selected page; rows per page = Record/Page. Navigation buttons: refer to Gen Desc 3.")])]),
]

# ---------------------------------------------------------------- Display Message: (event, cause, type, message, user action)
msgs = [
    ("Click [Search] button", "Tab With Part: Shipment Date and BL Date From = blank", "Error", "Shipment Date or BL Date must be filled.", "Fill Shipment Date or BL Date"),
    ("Click [Search] button", "Tab Without Part: BL Date From = blank", "Error", "BL Date must be filled.", "Fill BL Date"),
    ("Click [Search] button", "BL Date To < BL Date From", "Error", "BL Date To must be the same as or later than BL Date From.", "Reinput BL Date To"),
    ("Click [Search] button", "No record found", "Info", "No data found.", "Change the criteria"),
    ("Click [Delete] button", "B/L found, no row PIB Generated", "Confirm", "Delete all rack data of B/L No {0} (BL Date {1})? {2} rows will be deleted.", "Click Yes or No"),
    ("Click [Delete] button", "B/L not on the active tab", "Error", "B/L No {0} (BL Date {1}) is not found.", "Check B/L No / BL Date and tab"),
    ("Click [Delete] button", "A row of the B/L is PIB Generated", "Error", "B/L No {0} (BL Date {1}) is already PIB Generated and cannot be deleted.", "Cancel the PIB first"),
    ("Click [Yes] on Delete", "Delete success", "Info", "Delete completed: B/L No {0}, {1} rows deleted.", "Next Process"),
    ("Select file on [Upload]", "Upload result", "Info / Error", "Upload result messages: refer to Appendix 2 of FO Upload (With Part / Without Part).", "Fix the file and upload again (error)"),
    ("Click [Cancel PIB] button", "B/L is PIB Generated", "Confirm", "Cancel PIB of B/L No {0} (BL Date {1})? CAR {2}. Status will be PIB Not Generated. Make sure this PIB has not been submitted to Customs.", "Click Yes or No"),
    ("Click [Cancel PIB] button", "B/L is PIB Not Generated", "Error", "B/L No {0} (BL Date {1}) is PIB Not Generated. Nothing to cancel.", "Check the B/L"),
    ("Click [Cancel PIB] button", "B/L not on tab Without Part", "Error", "B/L No {0} (BL Date {1}) is not found.", "Check B/L No / BL Date"),
    ("Click [Yes] on Cancel PIB", "Cancel PIB success", "Info", "Cancel PIB completed: B/L No {0}. Status: PIB Not Generated.", "Next Process"),
]

# ---------------------------------------------------------------- Data Structure rows: (field, type, length, mandatory, key)
T_WP_ROWS = [("BL_NO", "Varchar", "20", "NOT NULL", "PK"), ("INV_NO", "Varchar", "25", "NOT NULL", "PK"),
             ("RR_TYPE", "Varchar", "20", "NOT NULL", "PK"), ("INV_DT", "Date", "", "NOT NULL", ""),
             ("RR_QTY", "Numeric", "6", "NOT NULL", ""), ("BL_DT", "Date", "", "NULL", ""), ("SHIPMENT_DT", "Date", "", "NULL", ""),
             ("SELLER_INV_NO", "Varchar", "20", "NULL", ""), ("STATUS", "Varchar", "1", "NOT NULL", ""),
             ("CREATED_BY", "Varchar", "20", "NOT NULL", ""), ("CREATED_DT", "Datetime", "", "NOT NULL", ""),
             ("CHANGED_BY", "Varchar", "20", "NULL", ""), ("CHANGED_DT", "Datetime", "", "NULL", "")]
T_H_ROWS = [("BL_NO", "Varchar", "30", "NOT NULL", "PK"), ("BL_DT", "Date", "", "NOT NULL", "PK"),
            ("VESSEL", "Varchar", "17", "NOT NULL", ""), ("VOYAGE", "Varchar", "7", "NOT NULL", ""),
            ("POL", "Varchar", "5", "NOT NULL", ""), ("POD", "Varchar", "5", "NOT NULL", ""), ("ETA", "Date", "", "NOT NULL", ""),
            ("COMPANY_CD", "Varchar", "4", "NOT NULL", ""), ("STATUS", "Varchar", "1", "NOT NULL", ""),
            ("CREATED_BY", "Varchar", "20", "NOT NULL", ""), ("CREATED_DT", "Datetime", "", "NOT NULL", ""),
            ("CHANGED_BY", "Varchar", "20", "NULL", ""), ("CHANGED_DT", "Datetime", "", "NULL", "")]
T_INV_ROWS = [("BL_NO", "Varchar", "30", "NOT NULL", "PK"), ("BL_DT", "Date", "", "NOT NULL", "PK"),
              ("INV_NO", "Varchar", "30", "NOT NULL", "PK"), ("RR_TYPE", "Varchar", "20", "NOT NULL", "PK"),
              ("INV_DT", "Date", "", "NOT NULL", ""), ("RR_QTY", "Numeric", "6", "NOT NULL", "")]
T_CONT_ROWS = [("BL_NO", "Varchar", "30", "NOT NULL", "PK"), ("BL_DT", "Date", "", "NOT NULL", "PK"),
               ("CONTAINER_NO", "Varchar", "17", "NOT NULL", "PK"), ("CONT_SIZE", "Varchar", "2", "NOT NULL", "")]

WP_COLS = ["BL_NO", "INV_NO", "RR_TYPE", "INV_DT", "RR_QTY", "BL_DT", "SHIPMENT_DT", "SELLER_INV_NO", "STATUS",
           "CREATED_BY", "CREATED_DT", "CHANGED_BY", "CHANGED_DT"]
H_COLS = [r[0] for r in T_H_ROWS]
DEL = "Row deleted"
UPD = {"STATUS": "Default Value 'N' (PIB Not Generated)", "CHANGED_BY": "Generate by System (User Login)",
       "CHANGED_DT": "Generate by System (Sys Date)"}

DOC = dict(
    header=dict(phase="DR", project="IPMS - Returnable Package Management (RPM)", block="RPM - Shipping Data Rack",
                function="Shipping Data Rack (With Part / Without Part) (Screen)", document="UISS-Screen",
                version="0.2", created="07-Dec-26", updated="07-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "07-Dec-26", "", "Initial Created (from FO Screen Shipping Data Rack v0.3, 06-Dec-26)"),
               ("0.2", "FID) Bagus T", "07-Dec-26", "", "Revised from review: objective made general; author FID) Bagus T; one font "
                "standard (Arial 8); Screen Flow, Screen Layout (callouts), Operation Desc and Data Map follow INV19 style; new "
                "sheet Data Structure; file renamed DR_UISS_DR_Shipping_Data_Rack_Screen")],
    cover_title="IPMS - RPM",
    objective=["This function is used to search, upload and maintain the shipping data of returnable racks (RR) for the PIB "
               "import declaration, separated into two tabs: With Part and Without Part.",
               "Main functions: search data, download template, upload data, delete data per B/L and cancel PIB (Without Part)."],
    buttons=[("Search", "Shows the rack data of the active tab that match the criteria."),
             ("Clear", "Clears all criteria and the grid. Record/Page back to 13."),
             ("Upload Data Type", "Radio With Part / Without Part: file type to upload and template to download."),
             ("download template", "Downloads the empty Excel template of the selected Upload Data Type."),
             ("Upload", "Opens the file selection pop-up; upload runs right after the file is selected."),
             ("Delete", "Deletes all rack data of one B/L (B/L No + BL Date) on the active tab, after confirmation."),
             ("Cancel PIB", "Tab Without Part only. Cancels the PIB of one B/L with status PIB Generated."),
             ("Tab With / Without Part", "Switches the grid. Search criteria stay as filled."),
             ("Paging", "Moves between pages. Rows per page = Record/Page.")],
    screen_modes=[("Initial Mode", "Fields enabled, tab With Part active", "Grid header shown, no record"),
                  ("Search Mode - tab With Part", "Fields enabled", "Grid With Part with records"),
                  ("Search Mode - tab Without Part", "Some criteria disabled (see Item Desc)", "Grid Without Part with records"),
                  ("Clear Mode", "Fields cleared and enabled", "Grid header shown, no record"),
                  ("Upload Mode (file pop-up)", "Disabled behind the pop-up", "File selection pop-up shown"),
                  ("Delete Mode (confirmation)", "Disabled behind the pop-up", "Confirmation pop-up shown"),
                  ("Cancel PIB Mode (confirmation)", "Disabled behind the pop-up", "Confirmation pop-up shown")],
    button_matrix_cols=["Search", "Clear", "Upload", "Delete", "Cancel PIB"],
    button_matrix=[("E", "E", "E", "D", "H"), ("E", "E", "E", "E*", "H"), ("E", "E", "E", "E*", "E*"), ("E", "E", "E", "D", "D"),
                   ("D", "D", "D", "D", "D"), ("D", "D", "D", "D", "D"), ("D", "D", "D", "D", "D")],
    button_notes=["SN = Screen Mode no. above. Cancel PIB is hidden (H) on tab With Part.",
                  "E* = enabled only when B/L No and BL Date From are filled and BL Date To is empty or the same date (proposed); otherwise disabled."],
    flow=dict(screen="Shipping Data Rack Screen",
              actions=["Search Data, Clear Data, Switch Tab, Download Template,",
                       "Upload Data, Delete Data, Cancel PIB (tab Without Part)"],
              next=[]),
    layout=LAYOUT,
    items=items,
    item_notes=["Req.: Y = mandatory, N = optional, C = conditional. Table / column names of the Without Part tables are proposed "
                "(FO Data Structure 7.2); Exporter master and Shipping Data table: TBD."],
    op_title="Shipping Data Rack - Screen",
    ops=ops,
    messages=msgs,
    message_notes=["{0}, {1}, {2}: parameters of the message. MSG1-MSG13 are references inside this DR; Message ID in the message master: TBD.",
                   "MSG10: the sentence 'Make sure this PIB has not been submitted to Customs.' is shown in red (proposed)."],
    dm_sources=[("Shipping Data Rack Screen (A)", ["B/L No", "BL Date From", "Active tab"]),
                (f"{T_WP} (B)", ["BL_NO", "BL_DT", "STATUS"]),
                (f"{T_H} (C)", ["BL_NO", "BL_DT", "STATUS"]),
                ("PIB data of the B/L - table TBD (D)", ["Key - TBD"])],
    # dest = (table, Update/Insert, description, [(No., Field, Edit/Calculation Description)], [(Key Field, Key Value)])
    dm_dests=[
        (T_WP, "Delete", "Delete B/L - tab With Part",
         [("B1" if c == "BL_NO" else "", c, DEL if c == "BL_NO" else "") for c in WP_COLS],
         [("BL_NO", "A1"), ("BL_DT", "A2"), ("STATUS (B3)", "not 'Y'")]),
        (T_CONT, "Delete", "Delete B/L - tab Without Part (1)",
         [("", c, DEL if c == "BL_NO" else "") for c in ["BL_NO", "BL_DT", "CONTAINER_NO", "CONT_SIZE"]],
         [("BL_NO", "A1"), ("BL_DT", "A2")]),
        (T_INV, "Delete", "Delete B/L - tab Without Part (2)",
         [("", c, DEL if c == "BL_NO" else "") for c in ["BL_NO", "BL_DT", "INV_NO", "RR_TYPE", "INV_DT", "RR_QTY"]],
         [("BL_NO", "A1"), ("BL_DT", "A2")]),
        (T_H, "Delete", "Delete B/L - tab Without Part (3)",
         [("", c, DEL if c == "BL_NO" else "") for c in H_COLS],
         [("BL_NO", "A1"), ("BL_DT", "A2"), ("STATUS (C3)", "not 'Y'")]),
        ("PIB data of the B/L (table TBD)", "Delete", "Cancel PIB - delete PIB data",
         [("D1", "TBD", "Refer to PIB Creation Without Part")], [("Key", "TBD")]),
        (T_H, "Update", "Cancel PIB - status back",
         [("", c, UPD.get(c, "")) for c in H_COLS] + [("", "CAR (column TBD)", "No change - reused when generated again")],
         [("BL_NO", "A1"), ("BL_DT", "A2"), ("STATUS (C3)", "'Y'")]),
    ],
    data_structure=[
        dict(title=f"A. {T_WP}", rows=T_WP_ROWS, note="BL_DT may become part of the PK (TBD)."),
        dict(title=f"B. {T_H}", rows=T_H_ROWS, note="CAR column for Cancel PIB / re-generate: TBD."),
        dict(title=f"C. {T_INV}", rows=T_INV_ROWS),
        dict(title=f"D. {T_CONT}", rows=T_CONT_ROWS),
        dict(title="E. TB_M_SYSTEM (new rows, proposed)", heads=["SYSTEM_TYPE", "SYSTEM_CD", "VALUE", "LABEL"],
             rows=[("RPM_WITH_PART", "STATUS_N", "N", "PIB Not Generated"), ("RPM_WITH_PART", "STATUS_Y", "Y", "PIB Generated")],
             note="Tab Without Part uses the same labels (proposed)."),
    ],
    ds_notes=["Column names, types and lengths are proposed (FO Data Structure 7.1 / 7.2); yellow = new table / rows."],
)
