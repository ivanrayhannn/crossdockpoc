"""UR (business requirement) of XD01 Cross Dock Part Master (Screen), in the DR UISS-Screen layout (INV03 / INV19).
Source of truth: DR XD01_CrossDockPartMaster_Screen rev 0.1 (FID) Zsi Zsi, 03-Nov-26), incl. its sheets Validation_PL /
Validation_MD / DB / TB_M_SYSTEM / DS and the mockups of its Screen Layout.
Build (generate-dr-screen engine):
  python3 screen_engine.py xd01_doc.py 3._DR_UISS_INV03_-_Ready_Cargo_Adjustment_Screen.xlsx \
          UR_UISS_XD01_CrossDockPartMaster_Screen.xlsx
Mockups: media/xd01/figNN.png next to this file (rendered from the DR Screen Layout)."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ur_ds  # noqa: E402

ur_ds.install()

MEDIA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "media", "xd01")


def img(n):
    return os.path.join(MEDIA, f"fig{n:02d}.png")


T_PC, T_PD, T_H = "TB_M_PART_CANDIDATE", "TB_M_PART_CANDIDATE_DEST", "TB_H_PART_CANDIDATE"
T_SK, T_SE, T_SG = "TB_H_STG_APPOLE_KANBAN", "TB_H_STG_APPOLE_EXPORT", "TB_H_STG_GTOPAS"

# ---------------------------------------------------------------- Screen Layout: (title, image, callouts)
LAYOUT = [
    ("Tab Cross Dock Kanban Part Master - Initial Mode", img(1), [
        ((0.19, 0.26), ["Upload a part list file: Browse, Upload.", "Download Template gives the empty file."], "G"),
        ((0.21, 0.41), ["Search by Part No, Part Name, Period,", "Part Status. No field is mandatory."], "G"),
        ((0.90, 0.55), ["Calc MAD starts the MAD / DAD calculation.", "Add opens the Add pop-up. Arrow = Download."], "G"),
        ((0.50, 0.72), ["Grid empty until Search is clicked."], "G")]),
    ("Tab Cross Dock Kanban Part Master - Search, no data found", img(2), [
        ((0.50, 0.72), ["Nothing matches: grid shows", "'MNSPSTD006E : No Data Found'."], "R")]),
    ("Tab Cross Dock Kanban Part Master - Search, data found", img(3), [
        ((0.05, 0.78), ["Per row: pencil = Edit, clock = History."], "G"),
        ((0.40, 0.78), ["One row per part and period, newest change", "first. Status Candidate / Active / Inactive."], "G"),
        ((0.90, 0.58), ["Last Calc = time of the latest calculation."], "G")]),
    ("Add Mode - pop-up 'Add Part Candidate Crossdock'", img(4), [
        ((0.39, 0.45), ["Part Status fixed '0 - Candidate'."], "G"),
        ((0.39, 0.51), ["Part No: only parts not yet in this master."], "G"),
        ((0.39, 0.64), ["Part Name filled by the system.", "Period = next month, cannot be changed."], "G"),
        ((0.62, 0.64), ["Total PCS/Day = PCS/Case x Max Case/Day", "(calculated, read only)."], "G"),
        ((0.50, 0.73), ["All fields mandatory. Save / Cancel."], "R")]),
    ("Edit Mode - pop-up 'Edit Part Candidate Crossdock'", img(5), [
        ((0.39, 0.45), ["Part Status can be changed."], "G"),
        ((0.39, 0.55), ["Part No, Part Name, Period locked."], "G"),
        ((0.62, 0.58), ["Max Case/Day may not go below the total", "Case/Day already given to destinations."], "R")]),
    ("History Mode - pop-up 'Setting History'", img(6), [
        ((0.62, 0.52), ["Every change of the part: field, event", "(Add / Edit), source, value before / after."], "G")]),
    ("Tab Export Customer Cross Dock Master - Initial Mode", img(7), [
        ((0.20, 0.27), ["Upload a destination split file.", "Download Template gives the empty file."], "G"),
        ((0.15, 0.38), ["Calculation Period is mandatory.", "Part No and Sync Status are optional."], "R"),
        ((0.93, 0.57), ["Sync sends the changes to AP POLE and", "GTOPAS. Arrow = Download."], "G")]),
    ("Tab Export Customer Cross Dock Master - Search, no data found", img(8), [
        ((0.50, 0.73), ["Nothing matches: 'MNSPSTD006E : No Data Found'."], "R")]),
    ("Tab Export Customer Cross Dock Master - Search, data found", img(9), [
        ((0.05, 0.78), ["Per part: + = add destination,", "arrow = expand the destinations."], "G"),
        ((0.62, 0.78), ["Allocated Case/Day = total given to the", "destinations; % = Allocated / Max Case/Day."], "G"),
        ((0.82, 0.78), ["Sync Status of the part towards", "AP POLE / GTOPAS."], "G")]),
    ("Expand Mode - destinations of one part", img(10), [
        ((0.07, 0.74), ["Destination row: blue = Edit, red = Delete.", "Only current or future month."], "G"),
        ((0.45, 0.71), ["Destination, Order Type, Case/Day,", "Pcs/Day and % of the part."], "G")]),
    ("Add / Edit destination (inline row)", img(11), [
        ((0.11, 0.69), ["Choose Destination Code and Order Type,", "key in Case/Day. Blue = Save, red = Cancel."], "G"),
        ((0.62, 0.66), ["Pcs/Day and % are calculated.", "Total Case/Day may not exceed Max Case/Day."], "R")]),
]

# ---------------------------------------------------------------- Item Desc
# row = (Item Name, Table/Key-in, Field, Type, Len, I/O, Control Obj, Justified, Initial Value, Req, Format, Validation, Description)
items = [
    ("Tab Cross Dock Kanban Part Master - Upload and Search Criteria", [
        ("Upload file", "Key-in", "-", "File", "-", "I", "Browse + Upload", "Left", "Blank", "N", ".xlsx", "Template layout", "Part list file; processed by XD02 Part Master Upload."),
        ("Download Template", "-", "-", "-", "-", "O", "Link", "Left", "-", "-", "-", "-", "Empty part list template with an example and a legend."),
        ("Part No", T_PC, "PART_NO", "Varchar", "15", "I", "Dropdown (search, multi)", "Left", "Blank (all)", "N", "-", "Part valid today", "Parts of the part master that are valid today."),
        ("Part Name", T_PC, "PART_NAME", "Varchar", "40", "I", "Free text", "Left", "Blank", "N", "-", "-", "Contains the typed text."),
        ("Period", T_PC, "PERIOD", "Varchar", "6", "I", "Month picker", "Left", "Current month", "N", "YYYY-MM", "Valid month", "Month the part setting applies to."),
        ("Part Status", "Status list", "PART_STATUS", "Varchar", "1", "I", "Dropdown (search, multi)", "Left", "Blank (all)", "N", "code - name", "-", "0 Candidate, 1 Inactive, 2 Active."),
        ("Last Calc", T_PC, "CALC_DT", "Datetime", "-", "O", "Label", "Left", "Value", "-", "YYYY-MM-DD HH:MM:SS", "-", "Time of the latest MAD / DAD calculation (latest of all parts)."),
    ]),
    ("Tab Cross Dock Kanban Part Master - Grid", [
        ("Check box / Action", "-", "-", "-", "-", "I", "Check box, icons", "Center", "-", "-", "-", "-", "Pencil = Edit, clock = History."),
        ("Part No", T_PC, "PART_NO", "Varchar", "15", "O", "Label", "Left", "Value", "-", "-", "-", "Cross dock part."),
        ("Part Name", T_PC, "PART_NAME", "Varchar", "50", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("Period", T_PC, "PERIOD", "Varchar", "6", "O", "Label", "Center", "Value", "-", "YYYYMM", "-", "Month of the setting."),
        ("Min MAD (PCS)", T_PC, "MIN_MAD", "Numeric", "-", "O", "Label", "Right", "Value", "-", "#,##0", "-", "Minimum monthly average demand to be cross dock."),
        ("PCS/Case", T_PC, "PCS_CASE", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "Pieces in one case."),
        ("Max Case/Day", T_PC, "MAX_CASE_DAY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "Cases per day the cross dock can take."),
        ("Total PCS/Day", T_PC, "TOTAL_PCS_DAY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "PCS/Case x Max Case/Day."),
        ("Part Status", T_PC, "PART_STATUS", "Varchar", "1", "O", "Label", "Left", "Value", "-", "code - name", "-", "e.g. '2 - Active'."),
        ("Created By / Date", T_PC, "CREATED_BY / CREATED_DT", "Varchar / Date", "20", "O", "Label", "Left", "Value", "-", "YYYY-MM-DD", "-", "User (or batch) that created the row."),
        ("Changed By / Date", T_PC, "CHANGED_BY / CHANGED_DT", "Varchar / Date", "20", "O", "Label", "Left", "Value", "-", "YYYY-MM-DD", "-", "Last change, e.g. MAD.CALC by the calculation."),
    ]),
    ("Pop-up Add / Edit Part Candidate Crossdock", [
        ("Part Status", "Status list", "PART_STATUS", "Varchar", "1", "I", "Dropdown", "Left", "Add: 0 - Candidate", "Y", "code - name", "-", "Add: locked on Candidate. Edit: can be changed."),
        ("Part No", "Part master", "PART_NO", "Varchar", "15", "I", "Dropdown (search)", "Left", "Blank", "Y", "-", "Not yet in this master", "Add only; locked in Edit."),
        ("Part Name", "Part master", "PART_NAME", "Varchar", "40", "O", "Label", "Left", "From Part No", "Y", "-", "-", "Filled by the system."),
        ("Period", "System", "PERIOD", "Varchar", "6", "O", "Month picker (locked)", "Left", "Next month (N+1)", "Y", "YYYY-MM", "-", "Locked in Add and Edit."),
        ("Min MAD", "Key-in", "MIN_MAD", "Number", "-", "I", "Text box", "Right", "Blank", "Y", "Number", "Number", "-"),
        ("PCS/Case", "Key-in", "PCS_CASE", "Number", "8", "I", "Text box", "Right", "Blank", "Y", "Number", "Number", "-"),
        ("Max Case/Day", "Key-in", "MAX_CASE_DAY", "Number", "8", "I", "Text box", "Right", "Blank", "Y", "Number", "Edit: >= total Case/Day of destinations (MSG4)", "-"),
        ("Total PCS/Day", "System", "TOTAL_PCS_DAY", "Number", "8", "O", "Label", "Right", "Calculated", "Y", "Number", "-", "PCS/Case x Max Case/Day."),
        ("Cancel / Save", "-", "-", "-", "-", "-", "Button", "Center", "-", "-", "-", "-", "Refer to Operation Desc 3 and 4."),
    ]),
    ("Pop-up Setting History", [
        ("Part No", T_H, "PART_NO", "Varchar", "15", "O", "Label", "Left", "Selected part", "-", "-", "-", "-"),
        ("Field Name", T_H, "FIELD_NAME", "Varchar", "50", "O", "Label", "Left", "Value", "-", "-", "-", "Field that changed, e.g. Max Case/Day."),
        ("Event Type", T_H, "EVENT_TYPE", "Varchar", "10", "O", "Label", "Left", "Value", "-", "-", "-", "Add or Edit."),
        ("Source", T_H, "SOURCE", "Varchar", "10", "O", "Label", "Left", "Value", "-", "-", "-", "Screen, Upload or Batch."),
        ("Value Before / After", T_H, "OLD_VALUE / NEW_VALUE", "Varchar", "255", "O", "Label", "Left", "Value", "-", "-", "-", "Before is empty for Add."),
        ("Create By / Create Date", T_H, "CREATED_BY / CREATED_DT", "Varchar / Date", "20", "O", "Label", "Left", "Value", "-", "YYYY-MM-DD", "-", "Who changed and when."),
    ]),
    ("Tab Export Customer Cross Dock Master - Upload and Search Criteria", [
        ("Upload file", "Key-in", "-", "File", "-", "I", "Browse + Upload", "Left", "Blank", "N", ".xlsx", "Template layout", "Destination mapping file; processed by XD03 Part and Destination Mapping Upload."),
        ("Download Template", "-", "-", "-", "-", "O", "Link", "Left", "-", "-", "-", "-", "Empty mapping template (Part No, Dest Code, Case/Day)."),
        ("Calculation Period", T_PD, "PERIOD", "Varchar", "6", "I", "Month picker", "Left", "Blank", "Y", "MM-YYYY", "Mandatory", "Month of the destination split."),
        ("Part No", T_PD, "PART_NO", "Varchar", "15", "I", "Dropdown (search, multi)", "Left", "Blank (all)", "N", "-", "-", "-"),
        ("Sync Status", "Status list", "SYNC_STATUS", "Varchar", "1", "I", "Dropdown (search, multi)", "Left", "Blank (all)", "N", "code - name", "-", "0 No Sync, 1 Waiting, 2 Success, 3 Failed."),
        ("Last Sync", T_PC, "SYNC_DT", "Datetime", "-", "O", "Label", "Left", "Value", "-", "YYYY-MM-DD HH:MM:SS", "-", "Time of the latest send to AP POLE / GTOPAS."),
    ]),
    ("Tab Export Customer Cross Dock Master - Grid and Expand", [
        ("Action", "-", "-", "-", "-", "I", "Icons", "Center", "-", "-", "-", "-", "+ = add destination, arrow = expand."),
        ("Period Calculation", T_PD, "PERIOD", "Varchar", "6", "O", "Label", "Left", "Value", "-", "YYYYMM", "-", "-"),
        ("Part No / Part Name", T_PD + " / part master", "PART_NO / PART_NAME", "Varchar", "15 / 40", "O", "Label", "Left", "Value", "-", "-", "-", "-"),
        ("PCS/Case / Max Case/Day", T_PC, "PCS_CASE / MAX_CASE_DAY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "From the Kanban tab."),
        ("Allocated Case/Day", T_PD, "CASE_DAY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "Total Case/Day of all destinations of the part."),
        ("Total PCS/Day", T_PD, "PCS_DAY", "Integer", "8", "O", "Label", "Right", "Value", "-", "#,##0", "-", "-"),
        ("Percentage (%)", "Calculated", "-", "Integer", "3", "O", "Label", "Right", "Value", "-", "0", "-", "Allocated Case/Day / Max Case/Day x 100."),
        ("Sync Status", T_PC, "SYNC_STATUS", "Varchar", "1", "O", "Label", "Left", "Value", "-", "code - name", "-", "-"),
        ("Expand: Destination Code / Name", T_PD + " / destination master", "DEST_CODE / DESTINATION_NAME_ENG", "Varchar", "7 / 50", "I/O", "Dropdown (search) / Label", "Left", "Value", "Y", "-", "Existing destination", "Locked in Edit."),
        ("Expand: Order Type", T_PD, "ORDER_TYPE", "Varchar", "2", "I", "Dropdown", "Center", "'**'", "Y", "-", "Order type list (9, 3, **)", "-"),
        ("Expand: Period", T_PD, "PERIOD", "Varchar", "6", "O", "Label", "Right", "Current month (N)", "Y", "YYYYMM", "-", "Locked."),
        ("Expand: Case/Day", T_PD, "CASE_DAY", "Number", "8", "I", "Text box", "Right", "Blank", "Y", "Number", "Total <= Max Case/Day (MSG9)", "-"),
        ("Expand: Pcs/Day", T_PD, "PCS_DAY", "Number", "8", "O", "Label", "Right", "Calculated", "Y", "Number", "-", "PCS/Case x Case/Day."),
        ("Expand: Percentage (%)", T_PD, "PERCENTAGE", "Number", "3", "O", "Label", "Right", "Calculated", "Y", "Number", "-", "Pcs/Day / Total PCS/Day x 100, rounded up."),
        ("Expand: Created / Changed By, Date", T_PD, "CREATED_* / CHANGED_*", "Varchar / Date", "20", "O", "Label", "Left", "Value", "-", "YYYY-MM-DD", "-", "-"),
    ]),
]

# ---------------------------------------------------------------- Operation Desc
def T_(t): return ("t", t)
def B_(t): return ("b", t)
def KB(f, v, op="="): return ("kvb", f, op, v)

LEAVE = ("Cancel or [x]: the system asks [MSG1]. Yes = the pop-up closes, nothing is saved. "
         "No = the user stays in the pop-up.")
ops = [
    ("1.", "Open the screen", [
        ("a", [T_("Who: the Procurement / Cross Dock team. When: when a part must become cross dock, when its capacity changes "
                  "or when the destination split of the month must be set."),
               T_("The user opens Cross Dock Part Master from the side menu. Tab Cross Dock Kanban Part Master is active, the "
                  "grid is empty (Initial Mode). Last Calc shows the time of the latest calculation.")])]),
    ("2.", "Search parts (Kanban tab)", [
        ("a", [T_("The user fills the criteria (all optional) and clicks [Search]:"),
               KB("Part No", "one or more parts"), KB("Part Name", "contains the typed text"),
               KB("Period", "month (YYYY-MM)"), KB("Part Status", "one or more of Candidate / Active / Inactive")]),
        ("b", [T_("Parts found: one row per part and period, newest change first, 10 rows per page (mockup)."),
               T_("No part found: the grid shows 'MNSPSTD006E : No Data Found'.")])]),
    ("3.", "Add a new candidate part", [
        ("a", [T_("The user clicks [Add]; the pop-up 'Add Part Candidate Crossdock' opens."),
               T_("Part Status is fixed on '0 - Candidate'. Part No lists only parts of the part master that are valid today and "
                  "are not yet in this master. Part Name follows the Part No. Period is next month and cannot be changed."),
               T_("The user keys in Min MAD, PCS/Case and Max Case/Day. Total PCS/Day = PCS/Case x Max Case/Day.")]),
        ("b", [T_(LEAVE)]),
        ("c", [T_("[Save]: every field is mandatory; an empty field gives [MSG2]."),
               T_("Valid: the system saves the part, writes one history line per field (event Add, source Screen) and prepares "
                  "an 'ADD' line for AP POLE (Kanban part, sent later with [Sync]). Sync Status of the part = 0 No Sync."),
               T_("Success: [MSG3]; the pop-up closes and the grid is refreshed.")])]),
    ("4.", "Edit a part", [
        ("a", [T_("The user clicks the pencil icon of a row; the pop-up 'Edit Part Candidate Crossdock' opens with the current "
                  "values. Part No, Part Name and Period are locked. Part Status, Min MAD, PCS/Case and Max Case/Day can be changed.")]),
        ("b", [T_(LEAVE)]),
        ("c", [T_("[Save]: an empty field gives [MSG2]."),
               T_("Max Case/Day may not be lower than the total Case/Day already given to the destinations of the part, else [MSG4]."),
               T_("Valid: the system saves the change, writes one history line per changed field (value before / after, event "
                  "Edit), sets Sync Status back to 0 No Sync and prepares an 'EDIT' line for AP POLE."),
               T_("The AP POLE line carries the reason of the change (Operation Type): 1 PCS/Case lower, 2 PCS/Case higher, "
                  "3 same PCS/Case but other period, 4 the part was Candidate before, 5 only the destinations changed."),
               T_("Success: [MSG5]; the pop-up closes and the grid is refreshed.")])]),
    ("5.", "View history", [
        ("a", [T_("The user clicks the clock icon of a row; the pop-up 'Setting History' shows every change of the part: "
                  "field, event (Add / Edit), source (Screen / Upload / Batch), value before and after, user and date."),
               T_("[x] closes the pop-up [MSG1]. Nothing can be changed here.")])]),
    ("6.", "Clear (Kanban tab)", [
        ("a", [T_("[Clear] empties the grid (and the criteria, proposed) and returns to Initial Mode.")])]),
    ("7.", "Download (Kanban tab)", [
        ("a", [T_("The user clicks the download arrow. Rows in the grid: an Excel file with the grid of the current criteria."),
               T_("Grid empty: [MSG6].")])]),
    ("8.", "Template / Upload (Kanban tab)", [
        ("a", [T_("[Download Template] gives the empty part list file: PART No, MIN MAD, PCS/Case, MAX Case/Day, Part Status, "
                  "Effective Start Date, with a legend (1 Inactive, 2 Active; E Edit, N New)."),
               T_("[Browse] selects the filled file; [Upload] starts XD02 Cross Dock Part Master Upload. The checks and the "
                  "result messages of the upload are in the UR of XD02.")])]),
    ("9.", "Calc MAD (Kanban tab)", [
        ("a", [T_("[Calc MAD] starts the XD05 DAD (MAD) Volume Calculation batch at once instead of waiting for its schedule. "
                  "Last Calc shows the new time when the batch ends. Rules: refer to the UR of XD05.")])]),
    ("10.", "Search destination split (Export tab)", [
        ("a", [T_("The user opens tab Export Customer Cross Dock Master, fills the criteria and clicks [Search]:"),
               KB("Calculation Period", "mandatory (MM-YYYY)"), KB("Part No", "optional, one or more"),
               KB("Sync Status", "optional, one or more of No Sync / Waiting / Success / Failed")]),
        ("b", [T_("Found: one row per part with Max Case/Day, Allocated Case/Day, Total PCS/Day, % and Sync Status."),
               T_("Not found: 'MNSPSTD006E : No Data Found'.")])]),
    ("11.", "Expand a part", [
        ("a", [T_("The user clicks the arrow of a part row; the destinations of that part and period are shown: Destination "
                  "Code and Name, Order Type, Period, Case/Day, Pcs/Day, %, created / changed by and date.")])]),
    ("12.", "Add a destination", [
        ("a", [T_("The user clicks + on a part row; a new destination row opens. The user picks Destination Code (Name follows) "
                  "and Order Type (default '**') and keys in Case/Day. Period = current month."),
               T_("Pcs/Day = PCS/Case x Case/Day. % = Pcs/Day / Total PCS/Day x 100, rounded up.")]),
        ("b", [T_("Save: an empty field gives [MSG7]. The total Case/Day of all destinations may not be more than the Max "
                  "Case/Day of the part, else [MSG9]."),
               T_("Valid: the system saves the destination and prepares an 'ADD' line for AP POLE (export part per "
                  "destination) and for GTOPAS (part master per destination), sent later with [Sync]."),
               T_("Success: [MSG8]. Cancel: the row is removed, nothing is saved.")])]),
    ("13.", "Edit a destination", [
        ("a", [T_("The user clicks the blue icon of a destination row. A row of a past period cannot be changed: [MSG10]."),
               T_("Else the row opens: Destination Code locked; Order Type and Case/Day can be changed.")]),
        ("b", [T_("Save: same checks as Add ([MSG11], [MSG13])."),
               T_("Valid: the system saves the change and prepares 'EDIT' lines for AP POLE and GTOPAS. Success: [MSG12].")])]),
    ("14.", "Delete a destination", [
        ("a", [T_("The user clicks the red icon of a destination row. A row of a past period cannot be deleted: [MSG14]."),
               T_("Else the destination is deleted and 'DELETE' lines are prepared for AP POLE and GTOPAS. Success: [MSG15]."),
               T_("No confirmation is asked in the DR (a Yes / No confirmation is proposed, to confirm).")])]),
    ("15.", "Clear, Download, Upload (Export)", [
        ("a", [T_("[Clear] empties the grid. Download arrow: Excel file of the grid incl. destinations; grid empty: [MSG6]."),
               T_("[Download Template] gives the empty mapping file (PART NO, DEST CODE, CASE/DAY). [Browse] + [Upload] start "
                  "XD03 Part and Destination Mapping Upload (rules in the UR of XD03).")])]),
    ("16.", "Sync", [
        ("a", [T_("[Sync] sends all prepared lines (Sync Status 0) to AP POLE (XD07) and GTOPAS (XD06). Sync Status of the "
                  "parts moves to Waiting, then Success or Failed. Last Sync shows the time of the send."),
               T_("The DR names the jobs 'XD08 IF Part Master to APPole' and 'XD07 IF Part Master Destination to GTOPAS' "
                  "(to confirm: XD07 AP POLE / XD06 GTOPAS).")])]),
    ("17.", "Paging", [
        ("a", [T_("First / Prev / Next / Last / Go move between pages. Refer to Gen Desc 3.")])]),
]

# ---------------------------------------------------------------- Display Message (texts verbatim from the DR)
msgs = [
    ("Cancel or [x] in a pop-up", "User leaves Add / Edit / History", "Confirm", "Are you sure you want to leave this page? Unsaved changes will be lost.", "Click Yes or No"),
    ("Click [Save] (Add / Edit part)", "A mandatory field is empty", "Error", "Param.NameField is required.", "Fill the field"),
    ("Click [Save] (Add part)", "Part saved", "Info", "Param.PartNo inserted successfully.", "-"),
    ("Click [Save] (Edit part)", "Max Case/Day lower than total Case/Day of the destinations", "Error", "Max Case/Day must more than total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST)", "Raise Max Case/Day or reduce the destinations"),
    ("Click [Save] (Edit part)", "Part saved", "Info", "Param.PartNo updated successfully.", "-"),
    ("Click Download", "Grid has no row", "Info", "No data found to download file", "Search first"),
    ("Save destination (Add)", "A mandatory field is empty", "Error", "Param.NameField is required.", "Fill the field"),
    ("Save destination (Add)", "Destination saved", "Info", "Param.PartNo and Param.DestCode insert successfully", "-"),
    ("Save destination (Add)", "Total Case/Day of destinations above Max Case/Day", "Error", "Total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST) must less than Allocate Case/Day", "Reduce Case/Day"),
    ("Click Edit (destination)", "Row of a past period", "Error", "Cannot edit data back date", "-"),
    ("Save destination (Edit)", "A mandatory field is empty", "Error", "Param.NameField is required", "Fill the field"),
    ("Save destination (Edit)", "Destination saved", "Info", "Param.PartNo and Param.DestCode update successfully", "-"),
    ("Save destination (Edit)", "Total Case/Day of destinations above Max Case/Day", "Error", "Total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST) must less than Max Case/Day", "Reduce Case/Day"),
    ("Click Delete (destination)", "Row of a past period", "Error", "Cannot delete data back date", "-"),
    ("Click Delete (destination)", "Destination deleted", "Info", "Param.PartNo, Param.DestCode and Param.Period delete successfully.", "-"),
]

# ---------------------------------------------------------------- Data Structure
# (field, type, length, nullable, key, meaning); types / lengths of the final ERD, nullable of the DR DB sheet
AUD = [("CREATED_BY / CREATED_DT", "Varchar / Date", "20", "NOT NULL", "", "User who created the row and when"),
       ("CHANGED_BY / CHANGED_DT", "Varchar / Date", "20", "NULL", "", "User who last changed the row and when")]
SYNC = [("SOURCE / SYNC_STATUS / SYNC_DT", "Varchar / Varchar / Date", "20 / 1", "NULL", "",
         "Where the line comes from; 0 not sent yet, 2 sent, 3 failed; time of the send")]
PC_ROWS = [("PART_NO", "Varchar", "15", "NOT NULL", "PK", "Part number"),
           ("PERIOD", "Varchar", "6", "NOT NULL", "PK", "Month the values are valid for (YYYYMM)"),
           ("PART_NAME", "Varchar", "50", "NOT NULL", "", "Part name from the part master"),
           ("MIN_MAD", "Numeric", "30,15", "NOT NULL", "", "Minimum monthly average demand (pieces)"),
           ("PCS_CASE", "Integer", "8", "NOT NULL", "", "Pieces in one case"),
           ("MAX_CASE_DAY", "Integer", "8", "NOT NULL", "", "Most cases per day that may go through cross dock"),
           ("TOTAL_PCS_DAY", "Integer", "8", "NOT NULL", "", "PCS_CASE x MAX_CASE_DAY"),
           ("PART_STATUS", "Varchar", "1", "NULL", "", "0 Candidate, 1 Inactive, 2 Active"),
           ("SYNC_STATUS", "Varchar", "1", "NULL", "", "0 No Sync, 1 Waiting, 2 Success, 3 Failed"),
           ("SYNC_DT", "Date", "", "NULL", "", "Last time the part was sent to AP POLE / GTOPAS"),
           ("SYNC_MESSAGE", "Varchar", "500", "NULL", "", "Answer of the last send (error text when failed)"),
           ("LAST_SOURCE", "Varchar", "50", "NULL", "", "Screen, Upload or MAD calculation"),
           ("LAST_UPLOAD_ID", "Bigint", "19", "NULL", "", "Run number of the last XD02 upload"),
           ("CALC_DT", "Date", "", "NULL", "", "Date of the last MAD / DAD calculation")] + AUD
PD_ROWS = [("PART_NO", "Varchar", "15", "NOT NULL", "PK", "Part number"),
           ("DEST_CODE", "Varchar", "7", "NOT NULL", "PK", "Destination (overseas customer) code"),
           ("PERIOD", "Varchar", "6", "NOT NULL", "PK", "Month (YYYYMM)"),
           ("ORDER_TYPE", "Varchar", "2", "NOT NULL", "PK", "Order type, default '**' (all)"),
           ("CASE_DAY", "Integer", "8", "NOT NULL", "", "Cases per day given to this destination"),
           ("PCS_DAY", "Integer", "8", "NOT NULL", "", "PCS_CASE x CASE_DAY"),
           ("PERCENTAGE", "Integer", "8", "NOT NULL", "", "Share of the part's total pieces per day, rounded up")] + AUD
H_ROWS = [("PART_NO", "Varchar", "15", "NOT NULL", "PK", "Part number"),
          ("PERIOD", "Varchar", "6", "NOT NULL", "PK", "Month (YYYYMM)"),
          ("EVENT_TYPE", "Varchar", "10", "NOT NULL", "PK", "Add or Edit"),
          ("SOURCE", "Varchar", "10", "NOT NULL", "", "Screen or Upload"),
          ("UPLOAD_ID", "Bigint", "19", "NULL", "", "Run number when the change came from an upload"),
          ("DEST_CODE", "Varchar", "7", "NULL", "", "Destination, when the change is on a destination"),
          ("FIELD_NAME", "Varchar", "50", "NOT NULL", "", "Label of the changed field"),
          ("OLD_VALUE", "Varchar", "255", "NULL", "", "Value before (empty for Add)"),
          ("NEW_VALUE", "Varchar", "255", "NOT NULL", "", "Value after"),
          ("REMARK", "Varchar", "255", "NULL", "", "Free remark"),
          AUD[0]]
SK_ROWS = [("PART_NO", "Varchar", "15", "NOT NULL", "PK", "Part number"),
           ("PERIOD", "Varchar", "6", "NOT NULL", "PK", "Month (YYYYMM)"),
           ("ACTION", "Varchar", "10", "NOT NULL", "PK", "ADD or EDIT"),
           ("PART_STATUS", "Varchar", "1", "NOT NULL", "", "Status of the part"),
           ("OPERATOR_ID", "Varchar", "20", "NULL", "", "Fixed 'P6'"),
           ("PART_NAME", "Varchar", "50", "NULL", "", "Part name"),
           ("SHIPPING_BOX_QTY", "Integer", "8", "NULL", "", "Pieces per box (= PCS/Case)"),
           ("MAX_SHIPPING_BOX_QTY", "Integer", "8", "NULL", "", "Boxes per day (= Max Case/Day)"),
           ("MAX_ALLOWANCE_QTY", "Integer", "8", "NULL", "", "Pieces per day (= Total PCS/Day)"),
           ("OPERATION_TYPE", "Varchar", "1", "NULL", "", "Kind of change 1-5 (see Operation Desc 4)")] + SYNC
SE_ROWS = [("PERIOD", "Varchar", "6", "NOT NULL", "PK", "Month (YYYYMM)"),
           ("PART_NO", "Varchar", "15", "NOT NULL", "PK", "Part number"),
           ("DEST_CODE", "Varchar", "7", "NOT NULL", "PK", "First 5 characters of the destination"),
           ("BUYER_PD", "Varchar", "2", "NOT NULL", "PK", "Last 2 characters of the destination"),
           ("ORDER_TYPE", "Varchar", "2", "NOT NULL", "PK", "Order type"),
           ("ACTION", "Varchar", "10", "NOT NULL", "PK", "ADD, EDIT or DELETE"),
           ("NSP_PART_NO", "Varchar", "20", "NULL", "", "Part number written XXXXX-XXXXX-XX"),
           ("TRANSPORT_CODE", "Varchar", "4", "NULL", "", "Fixed '2'"),
           ("MAX_SHIPPING_BOX_PCS", "Integer", "8", "NULL", "", "Pieces per day for the destination")] + SYNC
SG_ROWS = [("PERIOD", "Varchar", "6", "NOT NULL", "PK", "Month (YYYYMM)"),
           ("P_NO", "Varchar", "15", "NOT NULL", "PK", "Part number"),
           ("DESTINATION_CODE", "Varchar", "7", "NOT NULL", "PK", "Destination code"),
           ("ACTION", "Varchar", "10", "NOT NULL", "PK", "ADD, EDIT or DELETE"),
           ("DEPOT_CODE / MAKER_CODE", "Varchar", "4", "NULL", "", "Fixed '01' / 'A'"),
           ("DOMESTIC_OVERSEAS / TOPAS_ORDER_TYPE", "Varchar", "4", "NULL", "", "Fixed '2' / '3'"),
           ("ORDER_TRANSPORTATION_CODE", "Integer", "10", "NULL", "", "Fixed '2'")] + SYNC

SH = ["CASE", "KEY", "VALUES", "WHAT IT SHOWS"]
SW = [0.15, 0.25, 0.38, 0.22]
DS = [
    dict(title=f"A. {T_PC} - cross dock part per period (new)", rows=PC_ROWS,
         note="One row per part and period. Written by this screen, XD02 upload and XD05 calculation."),
    dict(title="A1. Sample data - part per period", heads=SH, widths=SW, rows=[
        ("Candidate", "04000081B0 / 202611", "SETFUEL PUMP SA GASKET CLAMP, MAD 546, 21 pcs/case, 17 case/day, 357 pcs/day", "Status 0, added on screen"),
        ("Active", "04009111B0 / 202611", "COMPUTER ASSY AIR BAG SET, MAD 395, 18 pcs/case, 39 case/day, 702 pcs/day", "Status 2, sync 2 Success"),
        ("Inactive", "04003082BZ / 202611", "MOUNTING DISC BRAKE 1 CYLINDER RH KIT, 29 pcs/case, 44 case/day", "Status 1, no new cross dock"),
        ("Changed by calc", "04003064BZ / 202611", "WEATHERSTRIP KIT FR DOOR GLASS, Changed By MAD.CALC 2026-11-03", "Calc MAD updated MAD"),
        ("Edited, not sent", "04111B1A00 / 202611", "GASKET KIT ENGINE OVERHAUL, 20 pcs/case, 25 case/day", "Sync 0 No Sync until [Sync]")],
         note="Values from the DR mockup; status codes as in the status list (mockup labels differ, see note)."),
    dict(title=f"B. {T_PD} - destination split per part (new)", rows=PD_ROWS,
         note="Total CASE_DAY of a part and period may not exceed MAX_CASE_DAY."),
    dict(title="B1. Sample data - destination split", heads=SH, widths=SW, rows=[
        ("One destination, full", "04000081B0 / 9718264 / 202611 / **", "20 case/day, 200 pcs/day, 100 %", "Whole capacity to Singapore"),
        ("Partly allocated", "04000081B0 / 9718264 / 202611 / **", "5 case/day, 50 pcs/day, 25 %", "Room left for others"),
        ("Two destinations", "PART-009 / 9722D10 + 9811110", "7 + 7 case/day from the upload template", "Split over destinations"),
        ("Rejected", "04003064BZ, Max 2 case/day", "Destination of 3 case/day", "Error MSG9 / MSG13"),
        ("Past period", "any row of 202610 when today is 202611", "Edit / Delete clicked", "Error MSG10 / MSG14")]),
    dict(title=f"C. {T_H} - change history of a part (new)", rows=H_ROWS,
         note="One line per field per change. Shown in the Setting History pop-up."),
    dict(title="C1. Sample data - history", heads=SH, widths=SW, rows=[
        ("Add on screen", "04000081B0 / Add", "Field Min MAD, before -, after 546, source Screen", "New part"),
        ("Edit on screen", "04000081B0 / Edit", "Min MAD 546 -> 600, Ali. R, 2026-10-31", "Value changed"),
        ("Edit on screen", "04000081B0 / Edit", "Max Case/Day 17 -> 20; Total PCS/Day 357 -> 600", "Two fields, two lines"),
        ("Upload", "PART-010 / Add", "source Upload, UPLOAD_ID of the XD02 run", "Change from a file")]),
    dict(title=f"D. {T_SK} - lines for AP POLE, Kanban part (new)", rows=SK_ROWS,
         note="SOURCE 'BATCH', SYNC_STATUS 0 until [Sync]."),
    dict(title="D1. Sample data - AP POLE Kanban lines", heads=SH, widths=SW, rows=[
        ("New part", "04000081B0 / 202612 / ADD", "21 pcs/box, 17 boxes, status 0", "Waiting for Sync (0)"),
        ("PCS/Case lower", "04009111B0 / 202612 / EDIT", "Operation Type 1", "Sent: Success (2)"),
        ("PCS/Case higher", "04003064BZ / 202612 / EDIT", "Operation Type 2", "Send failed (3)")]),
    dict(title=f"E. {T_SE} - lines for AP POLE, export part (new)", rows=SE_ROWS),
    dict(title=f"F. {T_SG} - lines for GTOPAS part master (new)", rows=SG_ROWS),
    dict(title="E1 / F1. Sample data - export and GTOPAS lines", heads=SH, widths=SW, rows=[
        ("Destination added", "202611 / 04000081B0 / 97182 / 64 / ** / ADD", "NSP 04000-081B0, transport 2", "AP POLE export, sync 0"),
        ("Destination edited", "202611 / 04000081B0 / 9718264 / EDIT", "GTOPAS depot 01, maker A", "GTOPAS, sync 0"),
        ("Destination deleted", "202611 / 04003082BZ / 9718264 / DELETE", "-", "Both systems, sync 0")]),
    dict(title="G. Status lists (TB_M_SYSTEM, read only)", heads=["LIST", "CODE", "NAME", "USED FOR"], widths=SW, rows=[
        ("XDOCK_PART_STATUS", "0 / 1 / 2", "Candidate / Inactive / Active", "Part Status"),
        ("XDOCK_SYNC_STATUS", "0 / 1 / 2 / 3", "No Sync / Waiting / Success / Failed", "Sync Status"),
        ("XDOCK_ORDER_TYPE", "9 / 3 / **", "order types", "Destination Order Type")]),
    dict(title="H. TB_M_H0125_DESTINATION (read only, kept by XD13)", yellow=False, rows=[
        ("DESTINATION_CD", "Varchar", "7", "NOT NULL", "PK", "Destination code"),
        ("CUSTOMER_CD", "Varchar", "7", "NOT NULL", "", "Customer code"),
        ("DESTINATION_NAME_ENG", "Varchar", "50", "NOT NULL", "", "Destination name shown on screen"),
        ("COUNTRY_NAME_ENG", "Varchar", "36", "NOT NULL", "", "Country")],
         note="Sample: 9718264 TOYOTA MOTOR ASIA (SINGAPORE) PTE.LTD."),
]

DOC = dict(
    header=dict(phase="UR", project="Cross Dock", block="Master", function="XD01 - Cross Dock Part Master",
                document="UISS-Screen", version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "", "Newly created (UR): business requirement from DR XD01 rev 0.1")],
    cover_title="Cross Dock",
    objective=["Business owner: Procurement / Cross Dock team. This screen keeps the list of parts handled by cross dock and "
               "how much of each part may go through cross dock per day.",
               "Tab Cross Dock Kanban Part Master: add a candidate part, change its capacity (Min MAD, PCS/Case, Max Case/Day) "
               "and status (Candidate / Active / Inactive), view its history, upload a part list and start the MAD calculation.",
               "Tab Export Customer Cross Dock Master: split the Max Case/Day of a part over export destinations per month, "
               "upload a split file and send the changes to AP POLE and GTOPAS with [Sync]."],
    buttons=[("Tab Kanban / Export", "Switches between the part list and the destination split."),
             ("Browse / Upload", "Selects a file and uploads it (XD02 part list, XD03 destination split)."),
             ("Download Template", "Gives the empty Excel file of the active tab."),
             ("Search", "Shows the rows that match the criteria."),
             ("Clear", "Empties the grid."),
             ("Add (Kanban)", "Opens the pop-up to add a candidate part."),
             ("Edit (pencil)", "Opens the pop-up to change a part."),
             ("History (clock)", "Shows the change history of a part."),
             ("Calc MAD", "Starts the XD05 MAD / DAD calculation now."),
             ("Download (arrow)", "Downloads the grid as Excel."),
             ("Sync (Export)", "Sends the waiting changes to AP POLE and GTOPAS."),
             ("+ / Expand (Export)", "Adds a destination / shows the destinations of a part."),
             ("Edit / Delete destination", "Changes or removes a destination of the current or a future month."),
             ("Save / Cancel", "Saves or leaves a pop-up or a destination row."),
             ("Paging", "First, Prev, Next, Last, Go.")],
    screen_modes=[("Kanban - Initial", "Enabled, blank", "Grid header, no record"),
                  ("Kanban - No Data Found", "Enabled, as entered", "'No Data Found' row"),
                  ("Kanban - Data Found", "Enabled, as entered", "Parts listed"),
                  ("Add / Edit pop-up", "Disabled behind the pop-up", "Add or Edit pop-up shown"),
                  ("History pop-up", "Disabled behind the pop-up", "Setting History shown"),
                  ("Export - Initial", "Enabled, Calc. Period required", "Grid header, no record"),
                  ("Export - No Data Found", "Enabled, as entered", "'No Data Found' row"),
                  ("Export - Data Found", "Enabled, as entered", "Parts listed"),
                  ("Export - Expand", "Enabled, as entered", "Destinations of a part shown"),
                  ("Export - Add / Edit row", "Enabled, as entered", "One destination row in edit")],
    button_matrix_cols=['Upload', 'Add', 'Search', 'Clear', 'Edit', 'History', 'Sync', 'Downl.', 'Calc', 'Expand', 'Delete'],
    button_matrix=[('E', 'E', 'E', 'D', 'D', 'D', 'H', 'E', 'E', 'H', 'H'),
                   ('E', 'E', 'E', 'D', 'D', 'D', 'H', 'E', 'E', 'H', 'H'),
                   ('E', 'E', 'E', 'E', 'E', 'E', 'H', 'E', 'E', 'H', 'H'),
                   ('D', 'D', 'D', 'D', 'D', 'D', 'H', 'D', 'D', 'H', 'H'),
                   ('D', 'D', 'D', 'D', 'D', 'D', 'H', 'D', 'D', 'H', 'H'),
                   ('E', 'D', 'E', 'D', 'D', 'H', 'E', 'E', 'H', 'D', 'D'),
                   ('E', 'D', 'E', 'D', 'D', 'H', 'E', 'E', 'H', 'D', 'D'),
                   ('E', 'E', 'E', 'E', 'D', 'H', 'E', 'E', 'H', 'E', 'D'),
                   ('E', 'E', 'E', 'E', 'E*', 'H', 'E', 'E', 'H', 'E', 'E*'),
                   ('D', 'D', 'D', 'D', 'D', 'H', 'D', 'D', 'H', 'D', 'D')],
    button_notes=["SN = screen mode no. H = not on this tab. Upload includes Browse and Download Template. Calc = Calc MAD.",
                  "E* = only for a destination row of the current or a future month.",
                  "Sync and Download availability are not in the DR matrix (proposed)."],
    flow=dict(screen="Cross Dock Part Master",
              actions=["Tab Kanban: Search, Clear, Add, Edit, History,", "Download, Template, Upload, Calc MAD",
                       "Tab Export: Search, Clear, Expand, Add / Edit /", "Delete destination, Download, Template, Upload, Sync"],
              next=[("XD02 / XD03 Upload, XD05 Calculation", "[Upload] / [Calc MAD]"),
                    ("XD07 AP POLE / XD06 GTOPAS sync", "[Sync]")]),
    layout=LAYOUT,
    items=items,
    item_notes=["Req.: Y = mandatory, N = optional. Table names refer to sheet Data Structure. Page size 10 (mockup)."],
    op_title="Cross Dock Part Master - what the user does and what the system does",
    ops=ops,
    messages=msgs,
    message_notes=["Message texts are copied from the DR (Display Message / Operation Desc) without change.",
                   "Param.NameField = label of the empty field; Param.PartNo / DestCode / Period = values of the row.",
                   "MSG8 / MSG12: the DR Operation Desc adds 'and Param.Period' to the text (to confirm which text).",
                   "MSG9 says 'Allocate Case/Day' and MSG13 'Max Case/Day' for the same rule (to confirm)."],
    dm_sources=[("Add / Edit part pop-up (A)", ["Part Status", "Part No", "Part Name", "Period", "Min MAD", "PCS/Case",
                                                "Max Case/Day", "Total PCS/Day"]),
                ("Destination row (B)", ["Part No", "Destination Code", "Order Type", "Period", "Case/Day", "Pcs/Day",
                                         "Percentage (%)"])],
    dm_dests=[
        (T_PC, "Insert", "Add part",
         [("A2", "PART_NO", "From the pop-up"), ("A4", "PERIOD", "Next month"), ("A3", "PART_NAME", "From the part master"),
          ("A5-A7", "MIN_MAD, PCS_CASE, MAX_CASE_DAY", "Keyed in by the user"), ("A8", "TOTAL_PCS_DAY", "PCS/Case x Max Case/Day"),
          ("A1", "PART_STATUS", "'0' Candidate"), ("", "SYNC_STATUS", "'0' No Sync"), ("", "LAST_SOURCE", "'SCREEN'"),
          ("", "CREATED_BY / CREATED_DT", "User who clicked Save / today")], []),
        (T_PC, "Update", "Edit part",
         [("A5-A8", "MIN_MAD, PCS_CASE, MAX_CASE_DAY, TOTAL_PCS_DAY", "New values"), ("A1", "PART_STATUS", "New status"),
          ("", "SYNC_STATUS / SYNC_DT", "Back to '0' / empty"), ("", "CHANGED_BY / CHANGED_DT", "User who clicked Save / today")],
         [("PART_NO", "A2"), ("PERIOD", "A4")]),
        (T_H, "Insert", "History, one line per field",
         [("A2", "PART_NO", "Part of the pop-up"), ("", "EVENT_TYPE", "'Add' or 'Edit'"), ("", "SOURCE", "'Screen'"),
          ("", "FIELD_NAME", "Label of the field"), ("", "OLD_VALUE", "Value before (empty for Add)"),
          ("", "NEW_VALUE", "Value after"), ("", "CREATED_BY / CREATED_DT", "User / today")], []),
        (T_SK, "Insert", "Line for AP POLE (Kanban)",
         [("A4", "PERIOD", "Period of the part"), ("", "ACTION", "'ADD' from Add, 'EDIT' from Edit"),
          ("A1", "PART_STATUS", "Status of the part"), ("", "OPERATOR_ID", "'P6'"), ("A2 / A3", "PART_NO / PART_NAME", "Part"),
          ("A6 / A7 / A8", "SHIPPING_BOX_QTY / MAX_SHIPPING_BOX_QTY / MAX_ALLOWANCE_QTY", "PCS/Case, Max Case/Day, Total PCS/Day"),
          ("", "OPERATION_TYPE", "Reason 1-5 (Operation Desc 4c)"), ("", "SOURCE / SYNC_STATUS", "'BATCH' / '0' waiting")], []),
        (T_PD, "Insert / Update / Delete", "Destination row",
         [("B1", "PART_NO", "Part of the row"), ("B2", "DEST_CODE", "Chosen destination"), ("B4", "PERIOD", "Current month"),
          ("B3", "ORDER_TYPE", "Chosen order type"), ("B5", "CASE_DAY", "Keyed in"), ("B6", "PCS_DAY", "PCS/Case x Case/Day"),
          ("B7", "PERCENTAGE", "Pcs/Day / Total PCS/Day x 100, rounded up"), ("", "CREATED_* / CHANGED_*", "User / today")],
         [("PART_NO", "B1"), ("PERIOD", "B4"), ("DEST_CODE", "B2"), ("ORDER_TYPE", "B3")]),
        (T_SE, "Insert", "Line for AP POLE (export part)",
         [("B4", "PERIOD", "Period of the row"), ("B1", "NSP_PART_NO", "Part No as XXXXX-XXXXX-XX"),
          ("B2", "DEST_CODE / BUYER_PD", "First 5 / last 2 characters of the destination"), ("", "ACTION", "'ADD' / 'EDIT' / 'DELETE'"),
          ("B3", "ORDER_TYPE", "Order type"), ("", "TRANSPORT_CODE", "'2'"), ("", "SOURCE / SYNC_STATUS", "'BATCH' / '0'")], []),
        (T_SG, "Insert", "Line for GTOPAS",
         [("", "PERIOD", "Current month"), ("", "ACTION", "'ADD' / 'EDIT' / 'DELETE'"), ("B1", "P_NO", "Part No as XXXXX-XXXXX-XX"),
          ("B2", "DESTINATION_CODE", "Destination"), ("", "DEPOT_CODE / MAKER_CODE", "'01' / 'A'"),
          ("", "DOMESTIC_OVERSEAS / TOPAS_ORDER_TYPE / ORDER_TRANSPORTATION_CODE", "'2' / '3' / '2'"),
          ("", "SOURCE / SYNC_STATUS", "'BATCH' / '0'")], []),
    ],
    data_structure=DS,
    ds_title="8. Data Structure (business tables, sample data)",
    ds_notes=["Types and lengths: final ERD. Nullable: DR DB sheet. Yellow = new cross dock table.",
              "Status labels (to confirm): the mockup shows '1 - Active', '2 - Inactive' and sync '2 - Failed', '3 - Success'; "
              "the DR status list says 1 Inactive, 2 Active and 2 Success, 3 Failed. This UR follows the status list.",
              "Upload template header has Effective Start Date; the table keeps PERIOD (to confirm)."],
)
