"""UR (UISS-Batch, business level) XD13 Destination Master Sync.
Source of truth: DR XD13_UISS_Batch_DestinationMasterSync rev 0.1 (FID) Zsi Zsi, 09-Nov-26).
Build: python3 engine.py xd13_doc.py <RC01 base.xlsx> UR_UISS_XD13_DestinationMasterSync_Batch.xlsx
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


patch_engine("User : Check the log, run the batch again")


# ---------------------------------------------------------------- operation flow (Gen Desc)
def opflow(cv, X0, Y0, W):
    gw = int(W * 0.30)
    lx, rx = X0 + 8, X0 + W - gw - 8
    mx, mw = lx + gw + 22, rx - (lx + gw) - 44
    y = Y0 + 12
    cv.group(lx, y, gw, [["Destination Master", "(H0125)"]], "GTOPAS (Surrounding DB)", item_h=28)
    cv.shape("rect", mx, y + 18, mw, 36, ["XD13 Destination", "Master Sync (batch)"], sz=700)
    cv.group(rx, y, gw, [["Destination Master", "(H0125)"]], "NSP", item_h=28)
    cv.line([(lx + gw, y + 36), (mx, y + 36)])
    cv.line([(mx + mw, y + 36), (rx, y + 36)])
    cv.text(mx, y - 2, mw, 18, ["Scheduler (timing TBD)"], sz=600, align="ctr")
    cv.text(mx, y + 56, mw, 22, ["New code = add", "Existing code = update"], sz=600, align="ctr")
    y2 = y + 92
    cv.shape("rect", rx - 6, y2, gw + 12, 44, ["Used by: XD01 destination list,", "XD03 upload check,",
                                               "XD10 destination name"], sz=600, dashed=True)
    cv.line([(rx + gw / 2, y + 66), (rx + gw / 2, y2)])
    return y2 + 56


# ---------------------------------------------------------------- sample data (web prototype seed)
DEST_SAMPLE_COLS = spans((3, "No"), (8, "Destination"), (8, "Customer"), (4, "Trans"), (4, "B/O"), (28, "Destination Name"),
                         (5, "Region"), (11, "Country"), (26, "Case in this run"))
SURR_ROWS = [
    (1, "9722D10", "9722D00", "2", "1", "TOYOTA MOTOR CORPORATION MOTOMACHI PLANT", "JP", "JAPAN",
     "Already in NSP, no change: row is updated with the same values"),
    (2, "9811110", "9811100", "2", "1", "KUOZUI MOTORS LTD. (TAIWAN)", "TW", "TAIWAN", "Already in NSP, no change"),
    (3, "9724310", "9724300", "2", "1", "TOYOTA MOTOR PHILIPPINES CORP. (STA. ROSA)", "PH", "PHILIPPINES",
     "Name changed in GTOPAS: NSP name is updated"),
    (4, "9719510", "9719500", "2", "1", "TOYOTA MOTOR VIETNAM CO., LTD.", "VN", "VIETNAM", "New in GTOPAS: added to NSP"),
    (5, "9733110", "9733100", "2", "1", "TOYOTA ARGENTINA S.A.", "AR", "ARGENTINA", "New in GTOPAS: added to NSP"),
]
NSP_COLS = spans((3, "No"), (8, "Destination"), (30, "Destination Name"), (12, "Created By"), (14, "Created Date"),
                 (12, "Changed By"), (18, "Changed Date"))
NSP_ROWS = [
    (1, "9722D10", "TOYOTA MOTOR CORPORATION MOTOMACHI PLANT", "Dest.Sync", "2026-11-08 05:00", "Dest.Sync", "run date"),
    (2, "9811110", "KUOZUI MOTORS LTD. (TAIWAN)", "Dest.Sync", "2026-11-08 05:00", "Dest.Sync", "run date"),
    (3, "9724310", "TOYOTA MOTOR PHILIPPINES CORP. (STA. ROSA)", "Dest.Sync", "2026-11-08 05:00", "Dest.Sync", "run date"),
    (4, "9719510", "TOYOTA MOTOR VIETNAM CO., LTD.", "Dest.Sync", "run date", "(empty)", "(empty)"),
    (5, "9733110", "TOYOTA ARGENTINA S.A.", "Dest.Sync", "run date", "(empty)", "(empty)"),
    (6, "9716110", "TOYOTA MOTOR THAILAND CO., LTD.", "Dest.Sync", "2026-11-08 05:00", "(empty)", "(empty)"),
]

DEST_TABLE = [
    ("DESTINATION_CD", "varchar", "7", "No", "PK", "Destination code, e.g. 9722D10 (buyer code 5 + PD code 2)"),
    ("CUSTOMER_CD", "varchar", "7", "Yes", "", "Customer code of the destination"),
    ("ORDER_TRANSPORTATION_CD", "varchar", "1", "Yes", "", "Order transportation code"),
    ("BO_INSTRUCTION_CD", "varchar", "1", "Yes", "", "Back order instruction code"),
    ("DESTINATION_NAME_ENG", "varchar", "50", "Yes", "", "Destination name (shown in XD01 and XD10)"),
    ("REGION_CD", "varchar", "2", "Yes", "", "Region code"),
    ("COUNTRY_NAME_ENG", "varchar", "36", "Yes", "", "Country name"),
    ("POSTAL_CD_ENG", "varchar", "10", "Yes", "", "Postal code"),
    ("STATE_CD_ENG", "varchar", "6", "Yes", "", "State code"),
    ("DESTINATION_ADDR1_ENG", "varchar", "50", "Yes", "", "Address line 1"),
    ("DESTINATION_ADDR2_ENG", "varchar", "50", "Yes", "", "Address line 2"),
    ("CREATED_BY", "varchar", "20", "No", "", "'Dest.Sync' when the batch added the row"),
    ("CREATED_DT", "date", "-", "No", "", "Date and time the batch added the row"),
    ("CHANGED_BY", "varchar", "20", "Yes", "", "'Dest.Sync' when the batch updated the row; empty for a new row"),
    ("CHANGED_DT", "date", "-", "Yes", "", "Date and time of the last update by the batch"),
]

SRC_FIELDS = [(str(i), c) for i, c in enumerate(
    ["Destination Code", "Customer Code", "Order Transportation Code", "B/O Instruction Code", "Destination Name",
     "Region Code", "Country Name", "Postal Code", "State Code", "Address 1", "Address 2"], 1)]

DOC = dict(
    header=dict(phase="UR", project="NCS", block="Transaction", function="XD13 - Destination Master Sync",
                document="UISS-Batch", version="0.1", created="08-Dec-26", updated="08-Dec-26", by="FID) Bagus T"),
    revisions=[("0.1", "FID) Bagus T", "08-Dec-26", "",
                "Newly created (UR): business requirement from DR XD13 rev 0.1")],
    objective=[
        "- Keep the destination master in NSP the same as the destination master in GTOPAS (H0125).",
        "- The batch copies every destination from the Surrounding DB into NSP: a new destination code is added, "
        "an existing code is updated with the latest GTOPAS values. Nothing is deleted.",
        "- Why: Cross Dock screens and uploads only accept destinations that exist in this master "
        "(XD01 destination list, XD03 mapping upload check, XD10 destination name).",
    ],
    opflow_title="Destination Master Sync",
    opflow=opflow,
    inputs=[("Destination master (GTOPAS H0125)", "DB", "Refer to Data Map", "Surrounding DB, all rows, no filter")],
    outputs=[("Destination master in NSP", "DB", "Refer to Data Map", "NSP, added / updated per destination code"),
             ("Batch log", "DB", "Log header / detail", "Start, steps, end status")],
    trigger_intro="Destination Master Sync batch is triggered by:",
    trigger=[("Scheduler", "Timing TBD (to confirm)"), ("Process ID", "Given by the scheduler"),
             ("Username", "Dest.Sync")],
    notes=[
        "- Full copy each run: the batch reads all GTOPAS destinations, there is no 'since last run' filter.",
        "- A destination removed in GTOPAS stays in NSP (the batch never deletes). Is this acceptable? (to confirm)",
        "- If GTOPAS returns no destination at all, the batch stops and ends as ERROR (DR rule).",
        "- Should run before XD05 / XD03 use the destinations; timing TBD (to confirm).",
        "- Column names follow the final ERD (CREATED_* / CHANGED_*); the DR uses CREATE_* / UPDATE_*.",
    ],
    slots=[
        dict(kind="start", label="Start", desc=[("h", "1. Start log"),
                                                ("t", "The batch starts and writes a start record in the batch log."),
                                                ("m", "(Message No 1, 2)")]),
        dict(kind="proc", badge="2", label=["Read destination master", "from GTOPAS"],
             inp=("Surrounding DB", [["Destination Master", "(H0125)"]]),
             desc=[("h", "2. Read destinations from GTOPAS"),
                   ("t", "The batch reads all destinations of the GTOPAS destination master in the Surrounding DB."),
                   ("t", "There is no filter: every run reads the whole list.")]),
        dict(kind="dec", label=["Data", "found?"], side="error",
             desc=[("t", "If no destination is found: stop, write an error in the log and end as ERROR."),
                   ("m", "(Message No 3.b)"),
                   ("t", "Else: write 'data exist' in the log and continue."), ("m", "(Message No 3.a)")]),
        dict(kind="proc", badge="3", label=["Add new / update existing", "destination in NSP"],
             out=("NSP", [["Destination Master", "(H0125)"]]),
             desc=[("h", "3. Save into the NSP destination master"), ("m", "(Message No 4)"),
                   ("t", "Per destination code:"),
                   ("t", "- Code not yet in NSP: add the destination (created by Dest.Sync, today)."),
                   ("t", "- Code already in NSP: overwrite all fields with the GTOPAS values (changed by Dest.Sync, today)."),
                   ("t", "- Destinations in NSP that are not in GTOPAS are kept as they are."),
                   ("t", "See sheet [Data Map].")]),
        dict(kind="dec", label=["Saved", "OK?"], side="error",
             desc=[("t", "If saving fails: stop, write the system error in the log and end as ERROR."),
                   ("m", "(Message No 4.b)"),
                   ("t", "Else: write 'successfully saved' in the log."), ("m", "(Message No 4.a)")]),
        dict(kind="end", label="End", desc=[("h", "4. End log as SUCCESS"),
                                            ("t", "Write the end message and set the batch log status to SUCCESS."),
                                            ("m", "(Message No 5)")]),
        dict(kind="jstart", label="E", newpage=False),
        dict(kind="end", label="End", desc=[("h", "5. End log as ERROR"),
                                            ("t", "Write the end message and set the batch log status to ERROR."),
                                            ("t", "Nothing is rolled back or retried automatically (DR); retry rule (to confirm)."),
                                            ("m", "(Message No 6)")]),
    ],
    func_desc=[
        ("sec", "A. Business rules"),
        ("grid", spans((4, "No"), (22, "Rule"), (71, "Description")), [
            ("BR1", "Source", "GTOPAS destination master (H0125) in the Surrounding DB. All rows are read every run."),
            ("BR2", "Key", "Destination Code (7 characters, e.g. 9722D10 = buyer code 9722D + PD code 10)."),
            ("BR3", "New destination", "Code not in NSP: the row is added with all GTOPAS fields. Created By = Dest.Sync, "
                                       "Created Date = run date and time."),
            ("BR4", "Existing destination", "Code already in NSP: all fields are overwritten with GTOPAS values, even when "
                                            "nothing changed. Changed By = Dest.Sync, Changed Date = run date and time."),
            ("BR5", "No delete", "A destination that disappeared from GTOPAS stays in NSP and is still accepted by XD01 / "
                                 "XD03. (to confirm)"),
            ("BR6", "Empty source", "No row in GTOPAS = the batch ends as ERROR (message 3.b)."),
            ("BR7", "Error", "Any save error stops the batch and it ends as ERROR (message 4.b). No automatic retry "
                             "in the DR. (to confirm)"),
        ]),
        ("sec", "B. Tables"),
        ("bold", "B.1 Destination master in NSP (TB_M_H0125_DESTINATION) - written by this batch; the GTOPAS table has the "
                 "same business columns"),
        ("grid", TABLE_COLS, table_rows(DEST_TABLE)),
        ("italic", "Type and length follow the final ERD. Nullable of the descriptive columns follows the GTOPAS source "
                   "(to confirm)."),
        ("sec", "C. Sample data"),
        ("bold", "C.1 GTOPAS destination master read by the run (Surrounding DB)"),
        ("grid", DEST_SAMPLE_COLS, SURR_ROWS),
        ("bold", "C.2 NSP destination master after the run"),
        ("grid", NSP_COLS, NSP_ROWS),
        ("italic", "Row 6 (9716110) exists only in NSP: it is not in the GTOPAS sample, so the batch leaves it untouched."),
        ("sec", "D. Acceptance criteria (UAT)"),
        ("grid", spans((4, "No"), (34, "Scenario"), (59, "Expected result")), [
            ("T1", "GTOPAS has a destination code not yet in NSP", "Destination is added in NSP with Created By Dest.Sync; "
                                                                   "it can be chosen in XD01 and used in the XD03 upload."),
            ("T2", "GTOPAS changed the name of an existing destination", "NSP name is updated; Changed By Dest.Sync."),
            ("T3", "Destination exists in NSP but not in GTOPAS", "NSP row is kept unchanged."),
            ("T4", "GTOPAS destination master is empty", "Batch ends as ERROR with message 3.b; NSP data unchanged."),
            ("T5", "Normal run", "Batch log shows messages 1, 2, 3.a, 4, 4.a, 5 and status SUCCESS."),
        ]),
    ],
    data_map=[
        dict(title="1. Add a new destination", src="GTOPAS destination master (Surrounding DB)",
             dst="Destination master in NSP", op="Insert", desc="Code not yet in NSP",
             keys=[("Destination Code", "Not in NSP")], src_fields=SRC_FIELDS,
             dest=[(str(i), f, "Copied from GTOPAS") for i, f in
                   enumerate(["Destination Code", "Customer Code", "Order Transportation Code", "B/O Instruction Code",
                              "Destination Name", "Region Code", "Country Name", "Postal Code", "State Code",
                              "Address 1", "Address 2"], 1)]
             + [("-", "Created By", "Dest.Sync (batch user)"), ("-", "Created Date", "Date and time of the run"),
                ("-", "Changed By", "Empty"), ("-", "Changed Date", "Empty")]),
        dict(title="2. Update an existing destination", src="GTOPAS destination master (Surrounding DB)",
             dst="Destination master in NSP", op="Update", desc="Code already in NSP",
             keys=[("Destination Code", "Exists in NSP")], src_fields=SRC_FIELDS,
             dest=[(str(i), f, "Overwritten with the GTOPAS value") for i, f in
                   enumerate(["Customer Code", "Order Transportation Code", "B/O Instruction Code", "Destination Name",
                              "Region Code", "Country Name", "Postal Code", "State Code", "Address 1", "Address 2"], 2)]
             + [("-", "Changed By", "Dest.Sync (batch user)"), ("-", "Changed Date", "Date and time of the run")],
             dkeys=[("Destination Code", "Same code")]),
    ],
    logs=[
        ("1", "Start log", "Info", ["{0} is started.", "{0} : Function name"]),
        ("2", "Read GTOPAS destination master", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert data into table temp"]),
        ("3.a", "Destinations found in GTOPAS", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Data exist from surrounidng"]),
        ("3.b", "No destination in GTOPAS", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Data not exist from surrounding"]),
        ("4", "Save into NSP destination master", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Executing Insert or Update into permanet tabel"]),
        ("4.a", "Saved successfully", "Info",
         ["Executing {0} process", "{0} : Process name", "Exp : Succesfully Insert or Update into permanet tabel"]),
        ("4.b", "Save failed", "Error",
         ["Error found : {0}", "{0} : System error message", "Exp : Error Insert or Update into permanet tabel"]),
        ("5", "Batch is ended with success", "Info", ["{0} is ended with success", "{0} : Batch ID"]),
        ("6", "Batch is ended with error", "Info", ["{0} is ended with error", "{0} : Batch ID"]),
    ],
)
