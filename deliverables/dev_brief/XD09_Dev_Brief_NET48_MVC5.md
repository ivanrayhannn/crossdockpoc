# XD09 Mapping Customer Order PO: developer brief (.NET Framework 4.8, MVC 5)

This brief is the working instruction for a coding agent that builds XD09 in the production application. It has four parts:

1. Basic information about the application
2. The feature to build
3. Technical context and limits
4. Steps, each with a check that must pass before the next step

**Sources**

| Source | Location |
|---|---|
| DR | `DR_XD09_UISS_Batch_MappingCustomerOrderPO_1.xlsx`, version of 16-Dec-2026. It adds Func Flow BY100/BT102 and Data Map C80 to the copy in `deliverables/dr_uiss/`. |
| Web reference | `deliverables/web_spec/XD09_MappingCustomerOrderPO_Web.md` and `app/src/features/asnCrossdock/xd09.ts` |
| Decisions | The user's answers of 16-Dec-2026, listed in section 2.2 |

Where the DR, the web reference and this brief differ, this brief wins.

---

## 1. Basic information about the application

| Item | Value |
|---|---|
| Project | Cross Dock (TMMIN). Parts ordered by overseas customers (GTOPAS orders) are received from local suppliers on a cross-dock PO and shipped without going to stock. |
| System | NSP. XD09 is a batch inside NSP. |
| Function | XD09_UISS_Batch_MappingCustomerOrderPO. It maps each customer order line to a cross-dock PO line of the supplier and builds the draft that the ASN screen shows. |
| Trigger | Button [Generate Draft] on screen XD10 ASN Cross Dock Creation. No scheduler. |
| Users | TMMIN D/S team and supplier users of XD10 |
| Before XD09 | XD08 Order Control Information to NSP fills TB_R_H0253_ORDER_CONTROL_PRE: ORDER_STATUS '7' = ready to map; UPD_STATUS '2' = cancelled in GTOPAS. NSP fills TB_R_PRA_DAILY_ORDER_MANIFEST / _PART (cross-dock PO = CROSS_DOCK_FLAG 'X'). |
| After XD09 | XD10 shows TB_R_INSTRUCTION_H / _D, holds parts ([Hold Part], _H.HOLD_STS) and cases ([Hold Case], _D.HOLD_STS), and submits the ASN: _D.ALREADY_SUBMIT_STS = '1', label USED_FLAG. XD11 changes order numbers of held cases. |

### 1.1 Tables

| Alias | Table | Use in XD09 | Key |
|---|---|---|---|
| A | TB_R_H0253_ORDER_CONTROL_PRE | Read; update PO_MAPPED_FLAG | CUSTOMER_CD, CUSTOMER_ORDER_NO, ORDER_DT, ORDER_TIME, DESTINATION_CD, DETAILED_ITEM_NO, SHIPPING_PART_NO, SERIAL_NO |
| B | TB_R_PRA_DAILY_ORDER_MANIFEST | Read | MANIFEST_NO |
| C | TB_R_PRA_DAILY_ORDER_PART | Read | MANIFEST_NO, MANIFEST_ITEM |
| D | TB_M_PART_CANDIDATE (PCS_CASE) | Read | PART_NO (PERIOD of the order month) |
| E | TB_R_CASE_LABEL_LAST_SEQ | Read; insert new labels | SUPPLIER_CD, SUPPLIER_PLANT, INITIAL_PALETIZE_CD, CASE_LABEL_LAST_SEQ |
| | TB_R_INSTRUCTION_H | Delete / insert | ORDER_DT, SHIPPING_PART_NO, SUPPLIER_CD, SUPPLIER_PLANT ("unit") |
| | TB_R_INSTRUCTION_D | Delete / insert | Unit + CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO, SEQ_NO |
| | TB_R_LOG_H / TB_R_LOG_D | Batch log | PROCESS_ID (+ SEQ_NO) |

The DR Gen Desc names the outputs TB_T_INSTRUCTION_H / _D. The Data Map, Simulasi_v3 and the ERD use TB_R_. Use TB_R_.

---

## 2. The feature to build

### 2.1 Flow

| Step | What happens | Log |
|---|---|---|
| 1 | Start the log: TB_R_LOG_H with status PROCESSING | 1, 2 |
| 2 | **Read the order lines.** A with ORDER_STATUS = '7' and PO_MAPPED_FLAG IS NULL. None → error, end. | 3.a / 3.b |
| 3 | **Cancel check.** Delete the _D rows that match a line of A with UPD_STATUS = '2' on ORDER_DT, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO, and that are not submitted (ALREADY_SUBMIT_STS <> '1' or NULL). | — |
| 4 | **Read the cross-dock PO lines.** C joined to B on MANIFEST_NO, B.CROSS_DOCK_FLAG = 'X', C.PART_NO = a part of step 2, ordered by B.PO_DT, C.PO_NO, C.MANIFEST_ITEM. Open qty = C.REMAIN_QTY minus SUM(PO_QTY) of the _D rows on that PO line that stay after step 5. No line with open qty > 0 → error, end. | 4, 4.a / 4.b |
| 5 | **Delete the rows to remap.** _D rows of the lines of step 2 that are not submitted and not held: ALREADY_SUBMIT_STS <> '1' and HOLD_STS <> '1' (NULL counts as not). | 5 |
| 6 | **Map and insert _D.** Section 2.3. | — |
| 7 | **Rebuild _H** for every unit touched in steps 3, 5 and 6. Section 2.4. | — |
| 8 | **Update A.** PO_MAPPED_FLAG = 'Y' on the lines that got a PO in step 6. | 5.a |
| 9 | End the log: SUCCESS (6) or ERROR (7). On any error, roll back steps 3 to 8; the log stays. | 6 / 7 |

### 2.2 Decisions

| No | Subject | Decision | Source |
|---|---|---|---|
| D1 | Held rows | A _D row with HOLD_STS = '1' is not deleted or remapped by XD09. It keeps its PO, CASE_NO and SEQ_NO, and its PO_QTY stays counted as used. **XD10 [Hold Case] must write '1'** (the web prototype writes 'Y'). | DR BY100, user 16-Dec |
| D2 | Case label | The label owner is SUB_SUPP_CD / SUB_SUPP_PLANT of the manifest when filled, else SUPPLIER_CD / SUPPLIER_PLANT. Look the owner up in E: (a) a free label exists (USED_FLAG NULL, ASN_LAST_SEQ NULL, not on any _D row) → use it; (b) the owner has rows in E but none is free → generate a new sequence (B78); (c) the owner has no row in E at all → error C80, stop the run, roll back. | DR K73-K76, B78, C80, user 16-Dec |
| D3 | PO split | Never split. The whole order line goes on the first PO line whose open qty >= ORDER_STATUS_QTY. If none fits, the line is written without PO. | DR K48, Simulasi_v3, user 16-Dec |
| D4 | Logic location | One stored procedure on SQL Server does steps 1-9 in one transaction. The MVC action only calls it and returns the result. | User 16-Dec |

The table below lists assumptions. The DR does not say these explicitly. Build them as written and list them in the PR so they can be confirmed.

| No | Subject | Assumption |
|---|---|---|
| A1 | Cancel check aliases | UPD_STATUS is read on A (H0253) and ALREADY_SUBMIT_STS on _D. DR BT49-BT50 has the aliases the other way round; the columns exist only on these tables. |
| A2 | K74 | SUPPLIER_PLANT of the owner = B.4 (SUB_SUPP_PLANT) when the sub supplier exists. The DR text `IF B.4 EXIST B.3` is a typo. |
| A3 | Order of the lines | ORDER_DT descending, then CUSTOMER_ORDER_NO, DETAILED_ITEM_NO, SERIAL_NO. Simulasi_v3 starts with the newest order date. |
| A4 | CASE in _H | CEILING(ORDER_STATUS_QTY / PCS_CASE). A started case counts. |
| A5 | Insert error message | 5.b (Logging Message sheet). Func Flow BT110 says 4.b. |
| A6 | DELIVERY_DATE / SUB_ROUTE of a unit with more than one manifest | From the manifest of the first _D row with a PO (lowest PO_DT); without any PO, from the first cross-dock manifest of the part. |
| A7 | PO_MAPPED_FLAG | Only lines that got a PO get 'Y'. A line without PO stays NULL and is read again at the next [Generate Draft]. |
| A8 | Held rows on a line read again | Can only happen through a part hold or data fix. Keep the held rows; insert only ORDER_STATUS_QTY minus the held pieces; SEQ_NO continues after the highest kept SEQ_NO. |
| A9 | HOLD_FLAG = 'N' of A (Data Map K15) | Not checked; it is not in the Func Flow. |
| A10 | Concurrency | Two users clicking [Generate Draft] at once: the SP takes `sp_getapplock 'XD09', 'Exclusive'` with a 0 s timeout. When the lock is busy, the SP returns "Generate Draft is already running" and writes nothing. |

### 2.3 TB_R_INSTRUCTION_D (step 6)

The order lines are processed in the order of A3. For each line:

1. Choose the PO line (D3). Subtract the line qty from its open qty.
2. Insert one row per piece, ORDER_STATUS_QTY rows in all.

| Field | Value |
|---|---|
| ORDER_DT, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO, CUSTOMER_CD, ORDER_TIME | From A |
| SUPPLIER_CD, SUPPLIER_PLANT, SUB_SUPP_CD, SUB_SUPP_PLANT | B of the PO line chosen; with no PO, B of the first cross-dock PO line of the part |
| SEQ_NO | '0001', '0002', ... per order line (A8) |
| ORDER_STATUS_QTY | 1 |
| PO_NO, PO_ITEM, MANIFEST_NO, MANIFEST_ITEM | C of the PO line, or NULL |
| PO_QTY / REMAINING_QTY / PO_STS | 1 / 0 / '1' with PO; 0 / 1 / '0' without |
| CASE_NO | E.SUPPLIER_CD + E.SUPPLIER_PLANT + E.INITIAL_PALETIZE_CD + E.CASE_LABEL_LAST_SEQ (D2). The same CASE_NO is used until PCS_CASE pieces, per unit: a case runs on into the next line of the same unit. NULL without PO. |
| HOLD_STS, ALREADY_SUBMIT_STS, SUBMIT_ASN_STS, ASN_NO, SUB_MANIFEST_NO, *_REPLACEMENT, CANCEL_MAPPED_FLAG | NULL |
| CREATED_BY / CREATED_DT | @USER_LOGIN / GETDATE() |

A new label (D2 b) is inserted into E as follows:

- SUPPLIER_CD, SUPPLIER_PLANT, INITIAL_PALETIZE_CD of the owner's existing rows
- CASE_LABEL_LAST_SEQ = the owner's highest sequence + 1, in base 36, two characters ('EY' → 'EZ', 'EZ' → 'F0')
- USED_FLAG NULL, ASN_LAST_SEQ NULL

The error text of D2 c is: `No Data CaseLable Available for Supplier/Sub Code {0}, Supplier/Sub Plant {0}, Palletize Code {1}`.

### 2.4 TB_R_INSTRUCTION_H (step 7)

Delete and insert one row per touched unit that still has _D rows.

| Field | Value |
|---|---|
| ORDER_DT, SHIPPING_PART_NO, SUPPLIER_CD, SUPPLIER_PLANT, SUB_SUPP_CD, SUB_SUPP_PLANT | Of the unit |
| ORDER_STATUS_QTY | SUM(_D.ORDER_STATUS_QTY) of the unit |
| CASE | A4 |
| DELIVERY_DATE, SUB_ROUTE_CD, SUB_ROUTE_SEQ | A6 |
| SUBMIT_ASN_STS | '0' no row with PO; '1' all rows with PO; '2' some |
| HOLD_STS | The value of the deleted _H row (keep a [Hold Part]); NULL for a new unit |
| CREATED_BY / CREATED_DT | @USER_LOGIN / GETDATE() |

### 2.5 Log messages (TB_R_LOG_D)

| No | Type | Text |
|---|---|---|
| 1 | Info | XD09_UISS_Batch_MappingCustomerOrderPO is started. |
| 2 | Info | Executing Get Data Customer Order process |
| 3.a / 3.b | Info / Error | Executing Data order customer exist process / Error found : Data order customer not exist |
| 4 | Info | Executing Get data PO Supplier process |
| 4.a / 4.b | Info / Error | Executing Data PO Supplier exist process / Error found : Data PO Supplier not exist |
| 5 | Info | Executing Insert data into table temporary process |
| 5.a / 5.b | Info / Error | Executing Succesfully Insert data into table temporary process / Error found : {error text} (D2 c text, or the SQL error) |
| 6 / 7 | Info | {PROCESS_ID} is ended with success / {PROCESS_ID} is ended with error |

---

## 3. Technical context and limits

| Item | Rule |
|---|---|
| Runtime | .NET Framework 4.8. Do not use .NET Core / .NET 5+ APIs, packages that need netstandard2.1, or C# features above the compiler of the solution (check `LangVersion` in the .csproj). |
| Web | ASP.NET MVC 5: a controller action, Razor views (.cshtml), bundles in `BundleConfig`. No Web API, no SignalR, unless the solution already uses them. |
| Front end | The project's **own custom JS library**. Call the server, show the loading state, the modal and messages with that library, in the same way an existing screen does (find one with a button that starts a batch). Do not add jQuery plugins, npm packages, React/Vue, or a new CSS framework. |
| Database | SQL Server (NSP). The logic is the stored procedure `SP_XD09_MAPPING_CUSTOMER_ORDER_PO` (D4). Set-based SQL where possible; a cursor or loop is allowed only for the piece / case assignment of step 6. |
| Data access | The data access helper the solution already uses (ADO.NET `SqlCommand`, Dapper or EF6 `Database.SqlQuery`). Parameters only, never string concatenation. Command timeout set explicitly (e.g. 300 s). |
| Transaction | Inside the SP: `SET XACT_ABORT ON`, `BEGIN TRAN` after the start log, `TRY/CATCH`, `ROLLBACK` on error, then the error log and status ERROR outside the transaction. No `TransactionScope` in C#. |
| Log | TB_R_LOG_H / TB_R_LOG_D with the column names of the existing NSP log (`SP_XD05_LOG` in `prepare_code/sql/crossdock_xd05_dad_calculation.sql` is a draft with columns TBD). PROCESS_ID = `yyyyMMddHHmmss` of the click (+ user suffix if the existing log needs it to be unique). |
| User | Username of the login session, passed as @USER_LOGIN. Never trust a user name sent by the browser. |
| Security | `[Authorize]` with the role / function check used by the other XD screens, `[ValidateAntiForgeryToken]` on the POST, and no SQL error text sent to the browser (log it; show message 7 and the PROCESS_ID). |
| Response | JSON `{ ok, processId, messages: [{no, type, text}], stats: {orders, cancelledDeleted, deleted, inserted, withPo, withoutPo, mapped, newLabels} }`. After `ok`, the XD10 screen refreshes its search. |
| Do not change | The DR files; the tables of other functions apart from the columns listed in section 2; XD08 / XD10 / XD11 logic, except the HOLD_STS value '1' of D1 (a separate change on XD10 [Hold Case] / its display code). |

---

## 4. Steps and checks

Do the steps in order. Each step ends with a check. Do not start the next step until the check passes. Report each check result (query output or screenshot) in the PR.

### Step 0: Read the solution

1. Find:
   - the XD10 controller and view
   - one screen that already starts a batch from a button
   - the data access helper
   - the log table definitions
   - the JS library calls (ajax, loading, modal, message)
2. Write down their names and paths in the PR description.

**Check:**

- The PR description lists:
  - the controller / view file of XD10
  - the example screen
  - the helper class
  - the exact TB_R_LOG_H / _D columns
  - the JS functions used for ajax, modal and message
- Nothing is changed yet.

### Step 1: Test data

1. Make a SQL script `XD09_test_data.sql` that clears and inserts the data of DR Simulasi_v3 (section 5 of `XD09_MappingCustomerOrderPO_Web.md`):
   - Part 52119BZV60, PCS_CASE 2
   - Supplier 0005-X, sub supplier 5238-3
   - 10 order lines
   - PO lines A7501272 (12), A7501275 (6), A7501286 (6)
   - In E: labels 2N, B9, DZ, EA, EB, EJ, EP, ET, EU, EY, F2, F4 for owner 5238 / 3 / X

**Check:**

- The script runs twice without error.
- `SELECT COUNT(*)` gives:
  - A: 10
  - B: 3
  - C: 3
  - E: 12
  - _H / _D of the part: 0

### Step 2: Stored procedure, read part (steps 1-4)

1. Write `SP_XD09_MAPPING_CUSTOMER_ORDER_PO(@PROCESS_ID, @USER_LOGIN)` up to the PO lines. Use temp tables #ORDER and #PO_LINE.
2. Add a debug parameter `@DEBUG = 1` that selects the temp tables and returns without writing _D / _H.

**Check (on the step 1 data):**

- #ORDER has 10 rows in the order of A3.
- #PO_LINE has 3 rows in the order A7501272, A7501275, A7501286, with open qty 12, 6, 6.
- The log has 1, 2, 3.a, 4, 4.a.

### Step 3: Stored procedure, mapping (steps 5-6)

1. Add the delete (step 5) and the piece / case assignment.

**Check (first run, expected = DR Simulasi_v3):**

- _D has 30 rows: 24 with PO and 6 without.
- The pieces per PO line and their CASE_NO suffixes are:

  | Order line | PO line | CASE_NO suffixes |
  |---|---|---|
  | 11-NOV S1036022 | A7501272 | 2N, 2N, B9, B9 |
  | 11-NOV S1036023 | A7501272 | DZ, DZ |
  | 11-NOV ID1H6144 | A7501272 | EA |
  | 11-NOV ID1H6171 | A7501272 | EA, EB, EB |
  | 11-NOV ID1H6062 | A7501272 | EJ, EJ |
  | 11-NOV OS633359 | A7501275 | EP, EP, ET, ET, EU |
  | 11-NOV OS633334 | A7501275 | EU |
  | 10-NOV S1036021 | A7501286 | EY, EY |
  | 10-NOV S1036022 | A7501286 | F2, F2, F4, F4 |
  | 10-NOV OS633334 0094 | None | 6 rows, no case |

- Every CASE_NO starts with `52383X`.
- No new label is inserted into E.

### Step 4: Stored procedure, _H, A, end log (steps 7-9)

**Check (first run):**

- _H 2026-11-11: ORDER_STATUS_QTY 18, CASE 9, SUBMIT_ASN_STS '1'.
- _H 2026-11-10: ORDER_STATUS_QTY 12, CASE 6, SUBMIT_ASN_STS '2'.
- 9 lines of A have PO_MAPPED_FLAG 'Y'; 10-NOV OS633334 0094 is NULL.
- The log has 1, 2, 3.a, 4, 4.a, 5, 5.a, 6 and status SUCCESS.

### Step 5: Stored procedure, follow-up runs and error cases

Run these in order on the result of step 4. Each row must give the expected result.

| Case | Change before the run | Expected |
|---|---|---|
| R2 cancel | S1036023 (11-NOV) UPD_STATUS = '2' | Its 2 _D rows are deleted. The 10-NOV OS633334 line is deleted and inserted again: 6 rows without PO. _H 11-NOV: 16 pcs, CASE 8. Log ends with 6. |
| R3 new PO | Add PO A7501300, 6 pcs, PO_DT 2026-11-12, manifest 3X26WD01 (cross-dock, owner 5238-3) | 10-NOV OS633334 gets A7501300 on 6 pieces. CASE_NO suffixes DZ, DZ (freed in R2), F5, F5, F6, F6. F5 and F6 are new rows in E. _H 10-NOV SUBMIT_ASN_STS '1'. PO_MAPPED_FLAG 'Y'. |
| R4 nothing left | None | Error 3.b, log 7, status ERROR. No table changed. |
| R5 hold (D1) | Reset to the step 1 data and run once. Set HOLD_STS = '1' on the 2 rows of 10-NOV S1036021 and set PO_MAPPED_FLAG NULL on that line. Run. | The 2 held rows stay (same SEQ_NO, PO, CASE_NO). No new row for S1036021 (A8: all pieces held). The PO qty of A7501286 stays used. |
| R6 no label at all (D2 c) | Reset to the step 1 data and delete all rows of owner 5238-3 from E | Error 5.b with the C80 text for 5238 / 3. Log 7. _D, _H, A and E are as before the run. |
| R7 pool empty (D2 b) | Reset to the step 1 data and set USED_FLAG = 'Y' on all 12 labels | The run succeeds. 12 new labels are inserted, F5 to FG: F5 … F9 (5 labels), FA … FG (7 labels). The CASE_NOs use them in that order. |
| R8 two clicks | Run the SP in two sessions at the same time | One run works. The other returns "already running" and writes nothing (A10). |

**Check:** a table with case, expected and actual, all equal, attached to the PR.

### Step 6: MVC action

1. Add `XD10Controller.GenerateDraft()` (POST, `[Authorize]`, `[ValidateAntiForgeryToken]`).
2. It calls the SP with the session user and returns the JSON of section 3.

**Check:**

- A request without the antiforgery token is refused.
- A request as a user without the XD10 role is refused.
- A normal request on the step 1 data returns `ok = true`, the 8 messages and stats `{orders 10, inserted 30, withPo 24, withoutPo 6, mapped 9}`.
- A forced SQL error returns `ok = false`, message 7 and no SQL text.

### Step 7: Button on XD10

1. Wire [Generate Draft] with the custom JS library:
   - disable the button and show the loading state while it runs
   - show the result modal with the log messages and the counts
   - refresh the search on success

**Check (in the browser):**

- One click gives one request (a double click does not send two).
- The modal shows the messages of the run.
- The grid shows the _H / _D of step 4.
- The browser console has no errors.
- It behaves the same in the browsers the users use (IE11 / Edge mode if the solution supports it).

### Step 8: Hand-over

**Check:**

- The PR contains:
  - the SP script
  - the test data script
  - the results of steps 2-7
  - the list of assumptions A1-A10 with "built as written"
  - the note that XD10 [Hold Case] must write '1' (D1)
