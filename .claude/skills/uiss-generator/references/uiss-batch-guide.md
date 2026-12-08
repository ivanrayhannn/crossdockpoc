# UISS-Batch guide (TMAP Standard)

For **batch / interface functions**: data integration between tables, between systems or DBs,
file interfaces (CSV/flat file in or out), staging → base table loads, scheduled jobs. Distilled
from the official UISS-Batch template (callouts, cell comments) and its examples (Ex1: upload of
interface file TRIA013 into a staging table; Ex2: staging → base table with validation and a
parking table for errors). JSON keys are in `spec-schema.md` §4.

Contents: 1 Header · 2 Revision · 3 Gen Desc · 4 Func Flow · 5 Data Map · 6 Func Desc ·
7 Logging Message · 8 Appendix · 9 Typical patterns · 10 Example excerpts ·
11 Screen upload = UISS-Screen + UISS-Batch (best practice) · 12 Tables & Data Map completeness

## 1. Header

Block Name = `Batch`; Function Name = `<Batch ID> <Batch Name>` (e.g. `BELP0110 Supplier Delivery
Schedule Interface`); Document Name fixed by template (`UISS Batch`). Phase `DR` by default.

## 2. Revision

Same as the other UISS: `Revision a.b`, draft `0.1`, first release `1.0`.

## 3. Gen Desc — "1. General Description"

Left column:
1. **OBJECTIVE** — objective of the batch, "To …" sentences (`To upload data from Supplier
   Invoice : Local Part for Production Interface file into the staging table.`). Mention the error
   path when there is one (`In case any error occurs in Pre-Processing, data is inserted into
   Parking Table`).
2. **OPERATION FLOW** — the end-to-end picture (systems, files, tables, process boxes). In the guide
   it comes from the UR's *Batch Function Outline*; if so add the note `Operation flow image is from
   UR's Batch Function Outline document`. Use a short TB flowchart (≤ 8 boxes) or the user's image.

Right column — **3. INPUT/OUTPUT**:
- a. Input — No · Data Source Name · Type (`CSV`, `Excel`, `DB`, `Flatfile`, `Screen`; API/queue if
  the user says so) · Description. The Description column is where **concerns or constraints** go
  (`one file per run`, `only records with status 'N'`).
- b. Output — No · Output Name · Type · Description (`if successful`, `if error occurs`, `Also logs
  necessary information`).
- c., d. … extra tables when needed — the guide uses **Grouping Keys** (No · Field Name). Also good
  for **Execution Schedule** (trigger, frequency, re-run) or **Parameters** when the meeting gave them.
- Remaining concerns/constraints may be listed under the tables.

## 4. Func Flow — "2. Functional Flow"

Lane header: **Input Table / File | Process | Output Table / File | Description**.
Callout rules — the flow must show:
1. events/triggers of the **logging messages** (the messages themselves go to Logging Message),
2. the **data validation flow** (details go to Functional Description),
3. the **field update/insert processes** (details go to Data Edit Mapping, one block per process).

House style (Ex2): START → `Retrieve parameter : File ID` → read config table → decision
`Status = 'A'? (Active)` → retrieve records, group by keys → loop per group: validate record, tag
valid/invalid, counter → decision `all records valid?` → insert to base table **or** insert to
parking table → `All Groups Processed?` → END. Process boxes are numbered; the Description column
repeats the numbers as steps:
```
1. Retrieve the File ID parameter.
2. Retrieve related table name and status from TB_M_INTERFACE_CONFIG by using File id
   - If status is InActive, log error no. 16.
     Stop; Otherwise, proceed.
9. Insert all records of current group to Parking Table.
   - If error occurs during inserting, log error no. 15.
13. Return exit value to calling function. Exit.
```
In the spec: process nodes get `"step": n`; tables/files get `"lane": "input"` or `"output"` so they
are drawn left/right of their process; steps go in `steps` (children = `-` sub-points). Keep the
diagram ≤ ~18 nodes; split very long batches into two functional flows in Func Desc if needed.

## 5. Data Map — "3. Data Edit Mapping"

Same rules as the screen template, but **both sides are DB/File**:
- One block **for each update/insert process** (insert to base, insert to parking, update status
  of staging, insert log…).
- Input Source: `DB/File Name` + Key (filter used to select the source records, e.g.
  `FILE_ID = parameter`, `PROCESS_STS = 'N'`).
- Destination: `DB/File Name`, `Update` / `Insert`, short description of when it happens; Key =
  filter to select the record to update (blank for insert).
- Fields: straight copy needs no description; everything else (default value, conversion,
  system date, batch ID as user, sequence/format like `<Interface File Name>_99999`, possible
  values list) **must** be described.
- When source and destination field lists are long and not one-to-one (staging → base with
  different structure), list the source columns independently with `source_fields` (Ex2 style).

## 6. Func Desc — "4. Functional Description"

Free format detailed design. Typical content (Ex2):
```
4. DESCRIPTION — what the batch does and its prerequisites
4.1 Validations for <process>
  4.1.1 Master Data Validation
    1. System Parameter Master Validation
       - Values in following fields of Staging Table should exist in TB_M_SYS_PARAMETER.
         - In case Party Category doesn't exist in TB_M_SYS_PARAMETER, log error no. 4.
  4.1.2 Mandatory Fields  (list)
  4.1.3 Duplicate Records (PK/UK rule)
  4.1.4 Amount / cross-field checks (with a small worked example table)
```
Every validation names its logging message number.

## 7. Logging Message — "5. Logging Message (File/DB)"

Columns: NO · EVENT · CAUSE · TYPE (`Critical`, `Warning`, `Error`, `Info`, `Confirm`, `Debug`) ·
MSG ID (naming convention of the Development Standard; unknown → `TBD`) · LOG MESSAGE (placeholders
like `<COMPANY_CD>`, `<Record data PK/UK>`) · SYSTEM & USER ACTION written as `System : …` /
`User : …` (e.g. `System : Inform system Owner by E-Mail.` / `User : Correct Data then Move from
Parking table`). No Exception column in the batch template.
Always cover: batch start/end, DB connection error, config/parameter error, file not found /
invalid format (file interfaces), each validation failure, insert/update failure, unexpected system
error.

## 8. Appendix (optional)

Free-format pages after Logging Message titled `Appendix` (Ex1): interface identifiers (FILE ID,
control file, input path, archive paths for success/error/warning), path variables, possible
company values, example interface data. Use `appendix` blocks in the spec; omit if nothing to add.

## 9. Typical patterns (to recognise from a meeting)

| Pattern | Inputs → outputs | Usual blocks in Data Map |
|---|---|---|
| File upload interface | File (CSV/flat) → staging table | staging insert; log |
| Staging → base with validation | staging → base / parking | base insert or update; parking insert; staging status update |
| Table-to-table sync (same DB) | source table → target table | target insert/update; source flag update |
| System-to-system / DB link | remote DB/API → local table | local insert/update; sync status update |
| Outbound file | table → file | file record layout as Data Map destination fields; sent flag update |

## 10. Example excerpts

- Output description: `if successful` / `if error occurs` / `if Process Start and End`.
- Data Map description: `Default : 'TH'`; `Possible Values IN = Invoice, CN = Credit Note`;
  `Login Name of user who created the record`.
- Logging: EVENT `Record validation` · CAUSE `Company Code not in master table` · `Error` ·
  `Company Code <COMPANY_CD> not in Company Master table on <Record data PK/UK>` ·
  `System : Inform system Owner by E-Mail.` / `User : Correct Data then Move from Parking table`.

## 11. Screen upload = UISS-Screen + UISS-Batch (best practice)

When a screen has an Excel/CSV upload, split the documentation:
- **UISS-Screen** keeps the user-facing part: the modal/page layout, template guide, buttons,
  processing indicator, result display (counts or error list) and the screen Display Messages.
  Its Operation Description says only what the user sees and refers to the batch document
  (`refer UISS-Batch "<function> - Upload"`). No upload block in the screen's Data Map.
- **UISS-Batch** holds the backend: template definition, temp table, validation, saving, history,
  logging. Function Name `<screen function> - <X> Upload`.

Recommended backend pattern (mark items the meeting/FSD did not decide as *(Proposed)*):
1. **Upload ID + upload log** created first (status Processing → Success/Error, counts, start/end,
   user, file name). The screen reads the result from it; it is also the audit trail.
2. **Lock**: one running upload per user (or per function) — reject a second submit.
3. **File check before any DB write**: extension, size, header = template columns in order, row
   count limits. One message per file; stop.
4. **Load every row into a temp table as text** with Upload ID and Excel row number — never write
   straight into the master/transaction table. Type conversion happens only after validation.
5. **Validate in layers and collect all errors of every row** (format/mandatory per Add/Edit flag →
   business rules against masters → duplicates inside the file), so the user fixes the file once.
   Store status + error message per temp row.
6. **Commit all-or-nothing in one transaction** for master data (alternative: partial commit, only
   when the business explicitly accepts it — then the result must list saved and rejected rows).
   Roll back on any DB error.
7. **Edit rows**: key cannot change; blank cell = keep current value; status-dependent rules
   (e.g. date only while Candidate) are validation errors, not silent ignores. Optional optimistic
   lock with a hidden last_update column in the export used as base file.
8. **History + log**: change history per changed field; Logging Message covers start, lock, each
   file check, each row rule, rejected summary, DB error/rollback, end, unexpected error.
9. **Result to screen**: Success = counts; Error = Row No / Column / Error Message (first N rows on
   screen, full list downloadable).
10. **Housekeeping**: delete temp rows after success; keep failed ones N days for the error list.

## 12. Tables written by the batch, and Data Map completeness

Every upload/interface batch defines **all tables it writes** and maps **every column** of them.

1. **Which tables** (prefixes are the usual TMMIN convention; follow the project's own if different):
   - **Transaction** `TB_R_...`: the target table filled when the run succeeds (the business result).
   - **Temp/staging** `TB_T_...` / `TB_S_...`: raw rows of the file per run + validation result.
   - **History** `TB_H_...`: change history, when the screen shows a history (old/new value per field).
   - **Log** `TB_R_..._LOG` / `TB_L_...`: one record per run (status, counts, start/end), read by the screen.
   - Parking `TB_P_...` only when invalid rows must be kept for later reprocessing.
   Masters that are only read (part master, destination master) are listed as inputs, not defined.
2. **Standard columns**
   - Transaction: business key(s) + business values + status/flags + `LAST_UPLOAD_ID` (traceability) +
     audit `CREATED_BY`, `CREATED_DT`, `CHANGED_BY`, `CHANGED_DT`.
   - Temp: `UPLOAD_ID` + `ROW_NO` (PK), one raw text column per template column, `VALIDATION_STATUS`
     (N/V/E), `ERROR_MSG`, `CREATED_BY`, `CREATED_DT`.
   - Log: `UPLOAD_ID`, `FUNCTION_ID`, `FILE_NAME`, `STATUS`, `TOTAL/ADDED/UPDATED/ERROR_ROWS`, `MESSAGE`,
     `START_DT`, `END_DT`, `CREATED_BY`.
   - History: `HIST_ID`, key, `EVENT_TITLE`, `FIELD_NAME`, `OLD_VALUE`, `NEW_VALUE`, `SOURCE`
     (UPLOAD/SCREEN), `UPLOAD_ID`, `CREATED_BY`, `CREATED_DT`.
3. **Data Map completeness**
   - Every **Insert** block lists every column of its destination table (defaults, conversions, identity,
     server date-time and user described).
   - **Update/Delete** blocks on a transaction table also list every column; untouched ones say
     `Not changed`, keys say `Key, not changed`.
   - Status updates on a temp table may list only the columns they change.
   - A replace (e.g. all destinations of a part) is a Delete block followed by an Insert block.
4. **Names not given by the user** → propose them with the convention, set `"proposed": true`, and add a
   constraint line ("Table names are proposed; align them with the project naming convention").
   Lengths that follow a master table → `VARCHAR(TBD)` with the master named in the description.
5. **Write the definitions in the spec key `tables`** (see `spec-schema.md` §4): the generator adds an
   Appendix "Table definitions" (Column, Type, PK, Null, Description) and reports in its JSON output
   `data_map_missing_columns` for any block that misses a column. Fix the spec until that key is absent.
6. **Same names everywhere**: a UISS-Screen that writes the same table (e.g. Add/Edit on the screen and
   the upload batch) must use the same table and column names in its Item Description and Data Map.
