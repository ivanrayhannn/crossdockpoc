# UISS-Report guide (TMAP Standard)

Distilled from the official UISS-Report template (callouts, cell comments) and its `Exam_*`
sheets (FISM "Daily Receive/Supply Report"). JSON keys are in `spec-schema.md`.

Contents: 1 Header · 2 Revision · 3 Gen Desc · 4 Layout · 5 Item Desc · 6 Operation Desc ·
7 Logging Message · 8 Conventions · 9 Example excerpts

## 1. Header

Same as UISS-Screen, except Block Name = `Report`, Function Name = `<Report ID> <Report Name>`,
Document Name fixed by template (`UISS-Report` / `UISS Report`).

## 2. Revision

`Revision a.b` (a = official release, b = modification). Draft = `0.1`, first release `1.0`.

## 3. Gen Desc — "1. General Description"

Left column:
1. **OBJECTIVE** — objective of the report (`To describe the layout and data source of Daily
   Receive/Supply Report.`).
2. **REPORT INFORMATION**
   - a. General Information → fixed text `Please refer to "Report Layout" worksheet for details.`
   - b. Report items → fixed text `Please refer to "Item Description" worksheet for details.`
   - c. Printing Order → per report section (e.g. `Daily Part Receiving Report`), the sort fields
     with `Ascending` / `Descending`.
   - d. Report Calling Screen → Screen ID of each screen that calls the report and a description of
     that screen (`WFIS0150` · `Daily Receive/ Supply Part`; `Report Print Screen`).
   - e. Report File → Report File Name (must follow TMAP naming convention, e.g.
     `Daily Part Receiving Report_YYYYMMDDHHMISS.xls`), Report Path, Report File Keeping Period
     (when the report is generated as a file: how long it is kept, e.g. `Report will be kept for
     one month.`).

Right column:
- f. **Report Generation Keys** — the keys/parameters used to retrieve data for the report, per
  report section: Field + Description (`Part Receive Date From` · `Starting Date of Part Receiving
  Date criteria.`; `Supplier Code` · `valid if Account Type = 'AP'`).

## 4. Layout — "2. Report Layout"

Attribute row (information comes from the UR's *Report List*), one row per report ID:

| Key | Column | Allowed values |
|---|---|---|
| report_id | Report ID | |
| report_name | Report Name | |
| paper_size | Paper Size | A3, A4 |
| form_type | Form Type | Pre-print, Blank |
| paper_layout | Paper Layout | Landscape, Portrait |
| printer_type | Printer Type | Laser, Dot Matrix |
| template_type | Report Template – Template Type | Dynamic, Fixed |
| template_by_user | Report Template – Prov. by User (Y/N) | Y, N |
| type_application | Report Types – Application | Online, Scheduled, On-demand |
| type_business | Report Types – Business | Transaction, Summary, Master Dump, Status Check |
| need_screen | Need Screen (Y/N) | Y, N |
| file_type | File Report Type | Excel, PDF |
| preview | Preview (Y/N) | Y, N |
| direct_print | Direct Print – Support (Y/N) | Y, N |
| copies | Direct Print – # of Copies | number |
| signature | Signature Type | Hand Writing, Electronic |

Below the row: the report layout drawing(s) supplied by the user, each with a figure caption
(`Figure 1  Daily Part Receive Report Template`). The guide's example annotates zones such as
`Header – will display every page`, `Body`, `Footer – display on first page`; put such notes in the
figure `notes`. Never draw a layout yourself; without an image keep the placeholder and raise an
open question.

## 5. Item Desc — "3. Item Description"

Grouped by `<HEADER>`, `<<Print Criteria>>`, `<BODY>`, `<FOOTER>` rows.

| Column | Guidance |
|---|---|
| No. / Item Name | Sequential; label as printed |
| Attribute – Type / Len / Justified | Type (character, datetime…); Len = how long the item is shown on the report; Left/Right/Center |
| Format | Format of data shown (`X..40..X`, `DD/MM/YYYY`, `CC of TT` for page x of y) |
| Data Source – Table/File Name / Field Name / Retrieval Condition | Source table, field, and the condition used to retrieve it; system values as `System Date`, `System Page` |
| Calculation/Remarks | Calculation or remarks; conditional text (`If Inventory Type is 'Receive', Display "List of Daily Part Receive Report"`). Long logic → Operation Description |

## 6. Operation Desc — "4. Operation Description"

Free format detailed design of the report generation. Example structure:
```
1. Get Parameters
   This function will be called with sending of parameters described earlier in General
   Description "Report Generation Key".
[Operation Overview flowchart: START → Get Parameters → Receive/Supply? → Retrieve list … →
 >64000 records? → Generate Excel file → Delete lock file → END]
2. Create Report
   2.1 Connect to database
       CONNECTED TO THE SERVER.  - Go to next step 2.2
       CANNOT CONNECT TO SERVER. - Log an error refer item No.1 in Logging Message Table.
                                 - Return 'False' to 5.1 Report Print Screen
   2.3 Retrieve data
       a. If Inventory Type = 'Receive' → retrieve … Note > … >> Document Type = 'INV' and Cancel Flag = 'N'
       b. If no resulted data then - Return 'False' … Otherwise - Go to next step 3
3. Generate Excel Report File
   3.1 If … generate using template in Figure 1 of Report Layout. Note > Report header : …
REMARK >> If record is greater than 64000 generate new file
       >> Log messages (1 to 6) depending on cause
```

## 7. Logging Message — "5. Logging Message (File/DB)"

Columns: NO · EVENT · CAUSE · TYPE (Critical, Warning, Error, Info, Confirm, Debug) · MSG ID ·
LOG MESSAGE · Exception (Y/N) · SYSTEM & USER ACTION written as `System : …` and `User : …`
(e.g. `System : send email` / `User : update Master Data`).
Typical batch/report events: Connect to database server, Open database, Report Generated,
No arguments / incomplete arguments passed, Failure in generation of report, Failure in deletion of
lock file, System Error. Unknown MSG IDs → `TBD`.

## 8. Conventions

Same format notation as UISS-Screen (`X..n..X`, `9999`, `ZZ9.99`, `DD/MM/YYYY HH:MI:SS`). Page
number item uses `CC of TT` (CC = current page, TT = total pages).

## 9. Example excerpts

- Item: `Report Heading` · Char · 40 · Center · `X..40..X` · `If Account Type is 'AP', Display "AP
  Invoice and Withholding Tax Report".`
- Item: `Plant Name` · `TB_M_CUST_PLANT` · `PLANT_NAME` · `Plant Name (retrieved by received Plant Code).`
- Logging: `Exception` · `Failure in deletion of lock file` · `Unable to delete report lock file {0}` · `Y`
