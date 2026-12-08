# UISS-Screen guide (TMAP Standard)

Distilled from the official UISS-Screen template: its instruction callouts, cell comments, and
the `Exam_*` example sheets (FISM "6.2 Download Upload Master Data Screen"). Use it to decide
*what* goes in each sheet and *how it is phrased*. The JSON keys are in `spec-schema.md`.

Contents: 1 Header · 2 Revision · 3 Gen Desc · 4 Screen Flow · 5 Screen Layout · 6 Item Desc ·
7 Data Map · 8 Operation Desc · 9 Display Message · 10 Logging Message · 11 Conventions ·
12 Standard messages · 13 Example excerpts

## 1. Header (every sheet, filled by the script)

| Field | What to put |
|---|---|
| Phase | `DR` (template default) unless the user names another phase |
| Project Name | Project/system name, e.g. `ELIPS Enhancement` |
| Block Name | `Screen` |
| Function Name | `<Screen ID> <Screen Name>`, e.g. `WELP0210 Supplier Delivery Schedule Master` |
| Document Name | Fixed by template (`UISS-Screen`) |
| Title | Sheet title, set automatically |
| Created / Updated / By | Date as `dd-mmm-yy` (e.g. `03-Oct-26`) and author |
| Page | `n/N`, automatic |

## 2. Revision

`Revision a.b` — a = official release, b = modification/change. Drafts before the first official
release are `0.1`, `0.2`…; first release `1.0`; changes after release `1.1`, `1.2`…
Columns: Revision · Author · Revised Date (`dd-mmm-yy`) · Reviewed By · Revision Description.
For a draft built from a meeting, describe the source: `Initial draft based on meeting 01-Oct-26`.

## 3. Gen Desc — "1. General Description"

Left column:
1. **OBJECTIVE** — write down the objectives of the screen, one "To …" sentence each
   (`To download contents of a chosen master data table into an excel file`).
2. **DISPLAY CONTENTS**
   - a. Display items → fixed text `Please refer to "Item Description" worksheet for details.`
   - b. Display Order → per *section separated on screen* (Header, Detail, Search Result…),
     the sort fields and their order (`Ascending` / `Descending`).
3. **BUTTON FUNCTION** — No · Button · Function. Standard phrasing:
   - Search: `To retrieve records according to the specified criteria.`
   - Add: `Change the screen into add mode, ready to add a new record.`
   - Edit: `Change the screen into edit mode to modify the selected row.`
   - Clear/Reset: `Clear criteria and reset the screen to its initial value.`

Right column:
4. **BUTTON SETTINGS**
   - a. Screen Mode — describe each screen mode and the sections in that mode (No1 = mode number,
     No2 = section letter). Typical modes: Initial Mode, Search Result Mode, Add Mode, Edit Mode,
     Upload Mode. Description says what the section shows/allows in that mode
     (`no selection criteria selected`, `grid editable for selected row`). Conditions that need
     more words go into *Remarks* (`1) Table/View combo box has a value selected …`).
   - b. Button Control — matrix of every button per mode.section (`1.a`, `1.b`, `2.a` …):
     **E = Enable** (visible / can use), **D = Disable** (invisible or cannot use, grayed out).

## 4. Screen Flow — "2. Screen Flow"

One or more diagrams. Two accepted styles (both appear in the guide):
- **Screen transition diagram** — boxes are screens (`[7-1] Search screen`, `[9-1] Add Header
  screen`), arrows labelled with the button that moves between them (Search, Add, Save, Cancel,
  Prev/Next Page). Detail patterns follow *TMAP GUI Standard / Screen Pattern: Single Record,
  Table Record, Header-Detail Record*.
- **Process flowchart** per operation — `START` → event (`On Click of Preview button`) → process
  boxes → decision diamonds (`Correct?`, `Match?`, Yes/No edges) → DB/file symbols
  (`TB_M_SYS_PARAMETER`, `Excel File`) → `Back to initial State` / `END`.

Give each diagram a title such as `Screen Flow for Download Excel File`. Prefer one diagram per
operation over one giant diagram; keep 6–15 nodes so it stays readable on one page.

## 5. Screen Layout — "3. Screen Layout"

The screen image(s) supplied by the user — one per state worth showing (`On Load Screen`,
`After Search`, `Add Mode`, `Upload Mode`). Caption each image. Never draw or invent a UI; if no
screenshot/mockup was provided, leave the placeholder and list it as an open question.
Item numbers in Item Description should match the order the items appear on the screen
(top-to-bottom, left-to-right, section by section).

## 6. Item Desc — "4. Item Description"

One row per screen item, grouped by section rows `<HEADER Section>`, `<Detail Section>`,
`<Upload Section>`.

| Column | Guidance (template comments) |
|---|---|
| No. | Sequential across the screen |
| Item Name | Label as shown on screen |
| Data Source – Key-in/Table Name | `Key-in` if typed by user; else the **physical table name** |
| Data Source – Field Name | Field name when from a table (`--` / blank for key-in) |
| Type | character, datetime, number… (`Char`, `Varchar`, `Date`, `Number`) |
| Len | Length of the data field |
| I/O | `I` input, `O` output/display only, `I/O` both |
| Attribute – Control Obj | Control object, e.g. `Combo Box`, `Text box`, `CheckBox`, `Date picker`, `Grid`, `Button` |
| Attribute – Justified | `Left`, `Right`, `Center` (numbers usually Right) |
| Initial Value | `<Select>`, `Blank`, `<unchecked>`, `System date`, `Login user plant` |
| Req. (Y/N) | Required/mandatory |
| Format | Display format, see §11 |
| Validation | Short rule; if complex write details in Operation Description and reference it |
| Description | Meaning, list source/condition (`where SYSTEM_CD = 'MASTER_TABLE'`), display-vs-store notes (`use TYPE CODE but display TYPE NAME`) |

## 7. Data Map — "5. Data Edit Mapping"

Write one block **for each update/insert process**.
- Input Source: `Key-in from screen` (fields typed on the screen) **or** a source DB/File with the
  key/filter used to select the source record.
- Destination: DB/File name, `Update` / `Insert`, description of when it happens.
- Key (destination side): key/filter used to select the record to update. For insert there is no
  key (leave blank).
- Fields: list all destination fields. When a field is a straight copy from the source, no
  description is needed. Anything else (set blank/default, calculation, system date, login user)
  **must** have an Edit/Calculation Description (`Oracle sysdate`, `Login user ID`).
If the screen never writes data (inquiry only), leave the blocks empty and add the note
`Not applicable - this screen does not insert/update data.`

## 8. Operation Desc — "5. Operation Description"

Free format page for the detailed design description of the screen. House style from the examples:

```
5.1 Download Process                          (heading, level 0)
  5.1.1 Initial Display                        (bold text, level 1)
    a. 'Table/View' combo box lists all available Master Tables from System Parameter
       Table (TB_M_SYS_PARAMETER) by using System Code 'MASTER_TABLE'. Display '<Select>' as default.
    b. Table on the detail area for 'Download' function will not be displayed.
  5.1.2 Button Operation
    a. User clicks 'Clear' button.
       1. Display page on initial state.
    b. User clicks 'Preview' button.
       1. Call common Download function passing all the criteria specified by user.
       2. If there is no data retrieved, display information message no. 6. Otherwise …
```
Typical sub-sections: Initial Display, Specifying criteria, Business scenario / selection behaviour,
Button Operation (one item per button, numbered steps, validations referencing **Display Message
numbers**), common functions called, notes (`- The logging for this function is handled by the
Common Download Function.`). Small data examples can be shown as tables; process logic can be a
flowchart block.

## 9. Display Message — "6. Display Message (Screen)"

Grouped by operation rows (`Search Operation`, `Add Operation`, `Edit Operation`,
`Delete Operation`, `Upload Operation` …). Columns: NO · EVENT (`Click [Save] button`) · CAUSE
(trigger) · TYPE (`Critical`, `Warning`, `Error`, `Info`, `Confirm`) · MSG ID (naming convention of
the Development Standard) · DISPLAY MESSAGE (may contain `{field name}` placeholders) · USER ACTION
(what the user must do, e.g. `Fill all mandatory field and click save`).
Number messages sequentially; Operation Description refers to them as "message no. N".

## 10. Logging Message — "7. Logging Message (File/DB)"

Columns: NO · EVENT · CAUSE · TYPE (adds `Debug`) · MSG ID · LOG MESSAGE · Exception (Y/N) · USER
ACTION. Exception `Y` means there is a corresponding *Screen Message* the screen must show — then
write `Show [Corresponding Screen Message] on screen` (or `Display Message`) in ACTION.

## 11. Conventions

| Notation | Meaning |
|---|---|
| `X..40..X` | character, max length 40 |
| `XXX` / `X` | fixed-length character (3 / 1) |
| `99999` | numeric, 5 digits |
| `ZZ,ZZ9.99` | numeric with suppressed leading zeros, 2 decimals |
| `DD/MM/YYYY`, `DD/MM/YYYY HH:MI:SS` | date / datetime |
| `<Select>` | combo box default entry |
| `[Button]` | a button name inside EVENT text |
| `'Item'` | a screen item name inside descriptions |

## 12. Standard messages (from the template — reuse when the situation matches)

| Event / cause | Type | MSG ID | Message |
|---|---|---|---|
| Mandatory field not filled | Error | MSTD0075AERR | Mandatory Field Not Entered |
| Invalid format | Error | MSTD0050AERR | Invalid format for {field name}. The format must be {field format} |
| Invalid character | Error | MSTD0043AERR | Invalid {field name} |
| Duplicate data | Error | MSTD0039AERR | Duplication found for {Data} |
| Edit: no record / multiple records selected | Info | MSTD0106AINF | Select one record to be modified. |
| Save: concurrency on update | Error | MSTD0114AERR | Error in Update because of concurrency check. |
| Delete: confirmation | Confirm | MSTD0001ACFM | Are you sure you want to delete the record ? |
| Delete: concurrency on delete | Error | MSTD0115AERR | Error in Delete because of concurrency check. |
| Delete: no record / multiple records selected | Info | MSTD0105AINF | Select one record to be deleted. |
| No data found (example) | Info | STD090001AINF | No Data Found |
| File not found (example) | Error | MSTD0013AERR | File <File Name> does not exists. |

Function-specific messages need an ID from the project's message master: put `TBD` and raise it as
an open question rather than inventing an ID.

## 13. Example excerpts (tone calibration)

- Objective: `To upload data into a chosen master data table`
- Screen mode description: `no selection criteria selected`; `refer below 1)` with Remarks
  `1) Table/View combo box under Download Section or Bookmark have a value selected`
- Item description: `Contains the default and/or previous search criteria used by the current user
  for the given Table (V_ROLE_ID is equal to role ID of Current user)`
- Validation flow: `- If file is not in csv/excel format, display error message no. 4. Stop.`
  `- Otherwise, proceed.`
- Logging: EVENT `File Checking` · CAUSE `Field sequence has changed` · TYPE `Error` ·
  LOG MESSAGE `File <File Name> can not be uploaded as the field sequence has changed.` · Exception `Y`
  · ACTION `Display Message`
