# XD09 Mapping Customer Order PO: build brief for a coding agent

Version: 16-Dec-2026.
Target: .NET Framework 4.8, ASP.NET MVC 5, SQL Server, the project's own JavaScript library.

## 0. How to use this document

This document is written for any AI coding agent or developer. It is self-contained: every rule, table, value and expected result you need is written here. You do not need to open any other document.

Read it in this order:

1. Basic information (section 1)
2. The feature (section 2)
3. The technical limits (section 3)
4. The build steps (section 4)

Do the steps in order. Every step ends with a **Check**. Do not start the next step before the check passes. Report each check in the format of section 4.0.

Rules for you, the agent:

- Follow this document over anything else. Where this document and the existing code disagree, stop and report it; do not choose by yourself.
- When something you need is not in this document and not in the solution (for example a column name of the log table), stop and ask. Do not invent names.
- Do not change anything that section 3.4 lists under "Do not change".
- The decisions in section 2.2 are confirmed by the business analyst; do not change them. The assumptions in section 2.3 are the analyst's best reading of the requirement; build them as written and list them in your final report.

### 0.1 Terms

| Term | Meaning |
|---|---|
| NSP | The TMMIN system this feature runs in (SQL Server database + .NET MVC web application). |
| GTOPAS | The system that holds the overseas customer orders. Its order lines are copied into NSP table TB_R_H0253_ORDER_CONTROL_PRE. |
| Cross dock | Parts that a local supplier delivers on a cross-dock PO and that are shipped to the customer without going to stock. |
| DR | Design Requirement: the Excel specification of the function, written by the analyst. Cell references such as "DR Func Flow BT21" in this document only show where a rule comes from; the rule itself is always written out here. |
| XD08, XD09, XD10, XD11 | Function IDs of the project. XD08 fills the order table, XD09 is this feature, XD10 is the screen ASN Cross Dock Creation, XD11 is the screen Change Order Number. |
| Order line | One row of TB_R_H0253_ORDER_CONTROL_PRE. |
| PO line | One row of TB_R_PRA_DAILY_ORDER_PART on a manifest of TB_R_PRA_DAILY_ORDER_MANIFEST with CROSS_DOCK_FLAG = 'X'. |
| Piece | One unit of quantity. XD09 writes one row in TB_R_INSTRUCTION_D per piece. |
| Unit | One ORDER_DT + SHIPPING_PART_NO + SUPPLIER_CD + SUPPLIER_PLANT. This is the key of TB_R_INSTRUCTION_H. |
| Case | A box of PCS_CASE pieces. Every case has a CASE_NO (case label). |
| Label owner | The supplier whose case labels are used. This is the sub supplier when the manifest has one, otherwise the supplier. |
| Open qty | The quantity of a PO line that is not yet given to any piece. |
| Submitted row | A TB_R_INSTRUCTION_D row with ALREADY_SUBMIT_STS = '1' (already in an ASN). XD09 never changes it. |
| Held row | A TB_R_INSTRUCTION_D row with HOLD_STS = '1' (held by the D/S team on screen XD10). XD09 never changes it. |

---

## 1. Basic information

| Item | Value |
|---|---|
| Function ID | XD09_UISS_Batch_MappingCustomerOrderPO |
| Purpose | Gives every new customer order line a cross-dock PO line of the supplier and a case label. The result (TB_R_INSTRUCTION_H / _D) is the draft that screen XD10 shows, from which the user creates the ASN (delivery note). |
| Trigger | Button **[Re-Map]** on screen XD10 ASN Cross Dock Creation (TMMIN users only; called [Generate Draft] in the first XD09 requirement). There is no scheduler. |
| Parameters | Process ID (the batch ID of the click) and Username (the logged-in user). |
| Users | TMMIN D/S team and supplier users of screen XD10. |
| Data before XD09 | XD08 writes order lines with ORDER_STATUS = '7' (ready to map). When GTOPAS cancels a line, XD08 sets UPD_STATUS = '2' on it. NSP writes the supplier POs into the manifest and part tables. |
| Data after XD09 | XD10 shows _H / _D, lets TMMIN hold a part (TB_R_INSTRUCTION_H.HOLD_STS = '1') or the pieces of one customer order in a case (TB_R_INSTRUCTION_D.HOLD_STS = '1', key CASE_NO + CUSTOMER_ORDER_NO), and submits the ASN: ALREADY_SUBMIT_STS = '1' on the pieces, the label's USED_FLAG = '1', and TB_R_PRA_DAILY_ORDER_PART.REMAIN_QTY reduced by the delivered qty. |

### 1.1 Tables and columns

The aliases A to E are used in the rest of this document. Only the columns XD09 reads or writes are listed. The real tables may have more columns; leave those as they are.

**A. TB_R_H0253_ORDER_CONTROL_PRE** (existing; order lines from GTOPAS; read, and update PO_MAPPED_FLAG)

| Column | Type | Key | Use |
|---|---|---|---|
| CUSTOMER_CD | varchar(7) | PK | |
| CUSTOMER_ORDER_NO | varchar(8) | PK | |
| ORDER_DT | date | PK | Customer order date |
| ORDER_TIME | varchar(6) | PK | |
| DESTINATION_CD | varchar(7) | PK | |
| DETAILED_ITEM_NO | varchar(4) | PK | |
| SHIPPING_PART_NO | varchar(15) | PK | Part number |
| SERIAL_NO | varchar(7) | PK | |
| ORDER_STATUS_QTY | integer | | Ordered pieces |
| ORDER_STATUS | varchar(1) | | '7' = ready to map |
| HOLD_FLAG | varchar(1) | | Not used by XD09 |
| PO_MAPPED_FLAG | varchar(1) | | NULL = not mapped yet; XD09 writes 'Y' |
| UPD_STATUS | varchar(1) | | '2' = cancelled in GTOPAS |
| CHANGED_BY / CHANGED_DT | varchar(20) / date | | XD09 writes these with PO_MAPPED_FLAG |

**B. TB_R_PRA_DAILY_ORDER_MANIFEST** (existing; supplier PO manifests; read only)

| Column | Type | Key | Use |
|---|---|---|---|
| MANIFEST_NO | varchar(20) | PK | |
| PO_NO | varchar(20) | | |
| PO_DT | datetime | | PO date; older POs are used first |
| SUPPLIER_CD | varchar(4) | | |
| SUPPLIER_PLANT | varchar(1) | | |
| SUB_SUPP_CD | varchar(4) | | NULL when there is no sub supplier |
| SUB_SUPP_PLANT | varchar(1) | | |
| DELIVERY_DT | datetime | | |
| SUB_ROUTE_CD | varchar(10) | | |
| SUB_ROUTE_SEQ | varchar(10) | | |
| CROSS_DOCK_FLAG | varchar(10) | | 'X' = cross-dock PO |

**C. TB_R_PRA_DAILY_ORDER_PART** (existing; PO lines; read only)

| Column | Type | Key | Use |
|---|---|---|---|
| MANIFEST_NO | varchar(20) | PK | Joins B |
| MANIFEST_ITEM | varchar(4) | PK | |
| PO_NO | varchar(20) | | |
| PO_ITEM | varchar(4) | | |
| PART_NO | varchar(15) | | = A.SHIPPING_PART_NO |
| ORDER_QTY | numeric | | |
| REMAIN_QTY | numeric | | Quantity of the PO line still to deliver |

**D. TB_M_PART_CANDIDATE** (cross-dock part master; read only)

| Column | Type | Key | Use |
|---|---|---|---|
| PART_NO | varchar(15) | PK | |
| PERIOD | varchar(6) | PK | yyyyMM |
| PCS_CASE | integer | | Pieces per case |

**E. TB_R_CASE_LABEL_LAST_SEQ** (existing; pool of case labels per supplier; read, and insert new labels)

The types below are derived from CASE_NO varchar(8) = 4 + 1 + 1 + 2 characters. Confirm them in step 0.

| Column | Type | Key | Use |
|---|---|---|---|
| SUPPLIER_CD | varchar(4) | PK | Label owner code |
| SUPPLIER_PLANT | varchar(1) | PK | Label owner plant |
| INITIAL_PALETIZE_CD | varchar(1) | PK | Palletize code |
| CASE_LABEL_LAST_SEQ | varchar(2) | PK | Sequence, base 36 ('00' to 'ZZ') |
| USED_FLAG | varchar(1) | | NULL = not used in an ASN yet |
| ASN_LAST_SEQ | varchar(20) | | NULL = not used in an ASN yet |
| CREATED_BY / CREATED_DT | | | |

CASE_NO = SUPPLIER_CD + SUPPLIER_PLANT + INITIAL_PALETIZE_CD + CASE_LABEL_LAST_SEQ. Example: '5238' + '3' + 'X' + '2N' = '52383X2N'.

**TB_R_INSTRUCTION_H** (new; one row per unit; delete and insert)

| Column | Type | Key |
|---|---|---|
| ORDER_DT | date | PK |
| SHIPPING_PART_NO | varchar(15) | PK |
| SUPPLIER_CD | varchar(4) | PK |
| SUPPLIER_PLANT | varchar(1) | PK |
| ORDER_STATUS_QTY | integer | |
| SUB_SUPP_CD | varchar(4) | |
| SUB_SUPP_PLANT | varchar(1) | |
| CASE | integer | |
| DELIVERY_DATE | date | |
| SUB_ROUTE_CD | varchar(4) | |
| SUB_ROUTE_SEQ | varchar(1) | |
| SUBMIT_ASN_STS | varchar(1) | |
| HOLD_STS | varchar(1) | |
| ALREADY_SUBMIT_STS | varchar(1) | |
| CREATED_BY / CREATED_DT / CHANGED_BY / CHANGED_DT | varchar(20) / date | |

**TB_R_INSTRUCTION_D** (new; one row per piece; delete and insert)

| Column | Type | Key |
|---|---|---|
| ORDER_DT, SHIPPING_PART_NO, SUPPLIER_CD, SUPPLIER_PLANT | as _H | PK (unit) |
| CUSTOMER_ORDER_NO | varchar(8) | PK |
| DESTINATION_CD | varchar(7) | PK |
| DETAILED_ITEM_NO | varchar(4) | PK |
| SERIAL_NO | varchar(7) | PK |
| SEQ_NO | varchar(4) | PK |
| SUB_SUPP_CD / SUB_SUPP_PLANT | varchar(4) / varchar(1) | |
| ORDER_STATUS_QTY | integer | |
| PO_NO / PO_ITEM / MANIFEST_NO / MANIFEST_ITEM | varchar(20) / varchar(4) / varchar(20) / varchar(4) | |
| PO_QTY / REMAINING_QTY | integer | |
| CASE_NO | varchar(8) | |
| PO_STS / HOLD_STS / ALREADY_SUBMIT_STS | varchar(1) | |
| ASN_NO / SUB_MANIFEST_NO | varchar(20) | |
| ORDER_DT_REPLACEMENT, CUSTOMER_ORDER_NO_REPLACEMENT, DESTINATION_CD_REPLACEMENT, DETAILED_ITEM_NO_REPLACEMENT, SERIAL_NO_REPLACEMENT, ORDER_STATUS_QTY_REPLACEMENT, REPLACEMENT_STS | | Used by XD11 |
| CREATED_BY / CREATED_DT / CHANGED_BY / CHANGED_DT | varchar(20) / date | |
| TB_R_H0253_ORDER_CONTROL_PRECUSTOMER_CD | varchar(7) | FK to A: holds A.CUSTOMER_CD |
| TB_R_H0253_ORDER_CONTROL_PREORDER_TIME | varchar(6) | FK to A: holds A.ORDER_TIME |
| TB_R_INSTRUCTION_HORDER_DT, ...HSHIPPING_PART_NO, ...HSUPPLIER_CD, ...HSUPPLIER_PLANT | | FK to _H: same values as the unit columns |

The four FK columns with long names were added by the ERD tool. If the real table names them differently, use the real names and report it.

**TB_R_LOG_H / TB_R_LOG_D** (existing NSP batch log). The column names are not known to the analyst. Find them in step 0.

---

## 2. The feature

### 2.1 Flow

The whole flow runs in one stored procedure (section 3.2). Steps 3 to 8 run in one transaction. The log of step 1 and step 9 is written outside the transaction so that it survives a rollback.

| Step | What happens | Log message (2.6) |
|---|---|---|
| 1 | Write the start log: TB_R_LOG_H with status "processing". | 1, 2 |
| 2 | **Read the order lines.** All rows of A with ORDER_STATUS = '7' and PO_MAPPED_FLAG IS NULL. If there are none: message 3.b, then step 9 with error. | 3.a / 3.b |
| 3 | **Cancel check.** Delete every _D row that is not submitted and not held, and that has the same ORDER_DT, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO and SERIAL_NO as any row of A with UPD_STATUS = '2' (any ORDER_STATUS, any PO_MAPPED_FLAG). | none |
| 4 | **Read the PO lines.** Rows of C joined to B on MANIFEST_NO, with B.CROSS_DOCK_FLAG = 'X' and C.PART_NO in the parts of step 2. Sort them by B.PO_DT, C.PO_NO, C.MANIFEST_ITEM (ascending). Compute the open qty of every PO line (2.4.1). If no PO line has open qty > 0: message 4.b, then step 9 with error. | 4, 4.a / 4.b |
| 5 | **Delete the rows to map again.** Delete every _D row of the order lines of step 2 that is not submitted and not held. | 5 |
| 6 | **Map and insert _D** (2.4). | |
| 7 | **Rebuild _H** of every unit touched in steps 3, 5 and 6 (2.5). | |
| 8 | **Update A.** PO_MAPPED_FLAG = 'Y' (and CHANGED_BY / CHANGED_DT) on every order line of step 2 whose _D rows all have a PO after step 6. | 5.a |
| 9 | Write the end log: status SUCCESS with message 6, or status ERROR with message 7. On any error in steps 3 to 8, roll back all of steps 3 to 8 first. | 6 / 7 |

"Not submitted" means ISNULL(ALREADY_SUBMIT_STS, '') <> '1'. "Not held" means ISNULL(HOLD_STS, '') <> '1'.

### 2.2 Confirmed decisions

| No | Subject | Decision |
|---|---|---|
| D1 | Held rows | A _D row with HOLD_STS = '1' is never deleted or mapped again by XD09. It keeps its PO, CASE_NO and SEQ_NO, and its PO_QTY stays counted as used on its PO line. The value of a hold is '1'; XD10 [Hold Case] writes '1' and [Un-Hold Case] writes NULL. |
| D2 | Case label | Find the label owner: B.SUB_SUPP_CD / B.SUB_SUPP_PLANT of the PO line's manifest when SUB_SUPP_CD is filled, else B.SUPPLIER_CD / B.SUPPLIER_PLANT. Then: (a) the owner has a free label in E (USED_FLAG IS NULL, ASN_LAST_SEQ IS NULL, and its CASE_NO is on no _D row): use the free label with the lowest CASE_LABEL_LAST_SEQ. (b) The owner has rows in E but none is free: insert a new label (2.4.3). (c) The owner has no row in E at all: error, message 5.b with the text of 2.6, stop the run and roll back. |
| D3 | No split | An order line is never split over two PO lines. The whole line goes on the first PO line (in the order of step 4) whose open qty >= ORDER_STATUS_QTY of the line. If no PO line has enough open qty, the line is written without PO. |
| D4 | Where the logic lives | In one SQL Server stored procedure. The MVC action only calls it and returns its result. |
| D5 | Order of the order lines | ORDER_DT descending, then CUSTOMER_ORDER_NO, DETAILED_ITEM_NO, SERIAL_NO, DESTINATION_CD ascending. |

### 2.3 Assumptions

| No | Subject | Assumption |
|---|---|---|
| A1 | Cancel check | UPD_STATUS is read on A and ALREADY_SUBMIT_STS on _D. (The DR writes the two aliases the other way round; those columns exist only on these tables.) |
| A2 | Plant of the label owner | When the sub supplier exists, the plant is B.SUB_SUPP_PLANT. (The DR text says "IF B.4 EXIST B.3", read as a typo for B.4.) |
| A3 | CASE in _H | CEILING(ORDER_STATUS_QTY / PCS_CASE). A started case counts as a case. |
| A4 | Message of an insert error | 5.b. |
| A5 | DELIVERY_DATE / SUB_ROUTE of _H | From the manifest of the _D row of the unit with a PO, taking the lowest B.PO_DT, then C.PO_NO, then C.MANIFEST_ITEM. If no row of the unit has a PO: from the first PO line (order of step 4) of the part with the same SUPPLIER_CD / SUPPLIER_PLANT. |
| A6 | PCS_CASE | From D with PART_NO = the part and PERIOD = yyyyMM of the ORDER_DT. If there is no row or PCS_CASE is NULL or 0: error 5.b "No PCS_CASE for part {part} period {period}", stop and roll back. |
| A7 | Held rows on an order line that is read again | It only happens when someone resets PO_MAPPED_FLAG. Keep the held rows. Insert only ORDER_STATUS_QTY minus the held pieces (nothing if all pieces are held). SEQ_NO continues after the highest SEQ_NO of the kept rows. |
| A8 | HOLD_FLAG of A | Not checked. (The DR Data Map lists HOLD_FLAG = 'N'; the DR flow does not.) |
| A9 | Two clicks at the same time | The procedure takes `sp_getapplock @Resource = 'XD09', @LockMode = 'Exclusive', @LockOwner = 'Session', @LockTimeout = 0`. If the lock is not granted, return ok = 0 with the text "Re-Map is already running." and write nothing (no log). |
| A10 | Palletize code in the C80 message | When the owner has no row in E the palletize code is unknown; print '-'. |
| A11 | Sequence overflow | If a new label would go past 'ZZ': error 5.b "Case label sequence is full for {code} / {plant} / {palletize}", stop and roll back. |

### 2.4 Mapping and TB_R_INSTRUCTION_D (step 6)

#### 2.4.1 Open qty of a PO line

Open qty = C.REMAIN_QTY − SUM(_D.PO_QTY) of the **not submitted** _D rows with the same MANIFEST_NO and MANIFEST_ITEM that remain after step 5: the held rows and the rows of order lines not read in step 2. Submitted rows are not counted, because XD10 [Submit ASN] already took their quantity off REMAIN_QTY (REMAIN_QTY = REMAIN_QTY − delivered qty).

#### 2.4.2 Algorithm

```
openCase = empty map: unit -> (CASE_NO, pieces in it)      -- lives for this run only
for each order line L of step 2, in the order of D5:
    lines = PO lines of step 4 with PART_NO = L.SHIPPING_PART_NO
    if lines is empty: skip L (it stays unmapped; no _D row, no supplier known)
    keptHeld = number of held _D rows of L                   -- A7, normally 0
    need = L.ORDER_STATUS_QTY - keptHeld
    if need <= 0: continue
    P = first PO line in lines with open qty >= need          -- D3
    if P exists: open qty of P -= need
    M = manifest of P, or manifest of lines[0] when P is missing
    unit = (L.ORDER_DT, L.SHIPPING_PART_NO, M.SUPPLIER_CD, M.SUPPLIER_PLANT)
    pcsCase = PCS_CASE of the part (A6)
    startSeq = highest SEQ_NO of the held rows of L, or 0
    for i = 1 .. need:
        caseNo = NULL
        if P exists:
            if openCase[unit] exists and its pieces < pcsCase:
                caseNo = openCase[unit].CASE_NO; openCase[unit].pieces += 1
            else:
                caseNo = take a label of the owner of M (D2); openCase[unit] = (caseNo, 1)
        insert one _D row (columns below) with SEQ_NO = right('0000' + (startSeq + i), 4)
```

A case runs on over the next order line of the same unit. Example: ID1H6144 (1 piece) and the first piece of ID1H6171 share one case.

| Column | Value |
|---|---|
| ORDER_DT, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO | From L |
| TB_R_H0253_ORDER_CONTROL_PRECUSTOMER_CD / ...PREORDER_TIME | L.CUSTOMER_CD / L.ORDER_TIME |
| SUPPLIER_CD, SUPPLIER_PLANT, SUB_SUPP_CD, SUB_SUPP_PLANT | From M |
| TB_R_INSTRUCTION_H* FK columns | Same as the unit columns |
| ORDER_STATUS_QTY | 1 |
| PO_NO, PO_ITEM, MANIFEST_NO, MANIFEST_ITEM | From P, or NULL |
| PO_QTY / REMAINING_QTY / PO_STS | With P: 1 / 0 / '1'. Without P: 0 / 1 / '0'. |
| CASE_NO | caseNo |
| HOLD_STS, ALREADY_SUBMIT_STS, ASN_NO, SUB_MANIFEST_NO, all *_REPLACEMENT, REPLACEMENT_STS | NULL |
| CREATED_BY / CREATED_DT | @USER_LOGIN / GETDATE() |

A cursor or WHILE loop is allowed for this step only. Steps 2 to 5, 7 and 8 must be set-based.

#### 2.4.3 New label (D2 b)

Insert one row into E with:

- SUPPLIER_CD, SUPPLIER_PLANT, INITIAL_PALETIZE_CD = those of the owner's row with the highest CASE_LABEL_LAST_SEQ
- CASE_LABEL_LAST_SEQ = that highest sequence + 1 in base 36
- USED_FLAG = NULL, ASN_LAST_SEQ = NULL
- CREATED_BY / CREATED_DT = @USER_LOGIN / GETDATE()

Then use it as the label.

Base 36 uses the digits 0-9 then A-Z, always two characters, upper case. Examples: '09' → '0A', '0Z' → '10', 'EY' → 'EZ', 'EZ' → 'F0', 'F4' → 'F5', 'F9' → 'FA'. Past 'ZZ': A11.

### 2.5 TB_R_INSTRUCTION_H (step 7)

For every unit touched in steps 3, 5 or 6, delete its _H row and insert it again if the unit still has _D rows. Remember HOLD_STS of the deleted row first.

| Column | Value |
|---|---|
| ORDER_DT, SHIPPING_PART_NO, SUPPLIER_CD, SUPPLIER_PLANT | The unit |
| SUB_SUPP_CD, SUB_SUPP_PLANT | From the unit's _D rows |
| ORDER_STATUS_QTY | SUM(_D.ORDER_STATUS_QTY) of the unit |
| CASE | A3 |
| DELIVERY_DATE, SUB_ROUTE_CD, SUB_ROUTE_SEQ | A5 (B.DELIVERY_DT as date, B.SUB_ROUTE_CD, B.SUB_ROUTE_SEQ) |
| SUBMIT_ASN_STS | '0' when no _D row of the unit has a PO, '1' when all have a PO, '2' when some have |
| HOLD_STS | The value of the deleted row (keeps a part hold); NULL for a new unit |
| ALREADY_SUBMIT_STS | NULL |
| CREATED_BY / CREATED_DT | @USER_LOGIN / GETDATE() |

### 2.6 Log messages (TB_R_LOG_D)

| No | Type | Text |
|---|---|---|
| 1 | Info | XD09_UISS_Batch_MappingCustomerOrderPO is started. |
| 2 | Info | Executing Get Data Customer Order process |
| 3.a | Info | Executing Data order customer exist process |
| 3.b | Error | Error found : Data order customer not exist |
| 4 | Info | Executing Get data PO Supplier process |
| 4.a | Info | Executing Data PO Supplier exist process |
| 4.b | Error | Error found : Data PO Supplier not exist |
| 5 | Info | Executing Insert data into table temporary process |
| 5.a | Info | Executing Succesfully Insert data into table temporary process |
| 5.b | Error | Error found : {text}. {text} is one of: `No Data CaseLable Available for Supplier/Sub Code {code}, Supplier/Sub Plant {plant}, Palletize Code {palletize}` (D2 c); the A6 or A11 text; or ERROR_MESSAGE() of SQL Server. |
| 6 | Info | {PROCESS_ID} is ended with success |
| 7 | Info | {PROCESS_ID} is ended with error |

The texts, including the spelling "Succesfully" and "CaseLable", are copied from the DR. Keep them as they are.

---

## 3. Technical context and limits

### 3.1 Platform

| Item | Rule |
|---|---|
| Runtime | .NET Framework 4.8. Do not use .NET Core / .NET 5+ APIs or packages that need netstandard2.1. Use only C# features that the compiler of the solution accepts (check `LangVersion` and the compiler package in the .csproj). |
| Web | ASP.NET MVC 5: controller, Razor view (.cshtml), bundles in `BundleConfig`. Do not add Web API, SignalR or OWIN pieces unless the solution already uses them. |
| Front end | The project's own JavaScript library. Do the server call, the loading state, the modal and the messages with that library, exactly as an existing screen that starts a batch from a button does (find it in step 0). Do not add jQuery plugins, npm packages, React / Vue / Angular, or a new CSS framework. |
| Database | SQL Server. All logic is in the stored procedure of 3.2. |
| Data access | Use the helper the solution already uses (ADO.NET `SqlCommand`, Dapper or EF6 `Database.SqlQuery`). Always parameters, never string concatenation. Set the command timeout to 300 s. |

### 3.2 Stored procedure contract

```sql
CREATE PROCEDURE dbo.SP_XD09_MAPPING_CUSTOMER_ORDER_PO
    @PROCESS_ID  VARCHAR(20),   -- batch ID, yyyyMMddHHmmss of the click (format of the existing log if it differs)
    @USER_LOGIN  VARCHAR(20),   -- user of the login session
    @DEBUG       BIT = 0        -- 1: return the work tables after step 4 and stop, writing nothing but the log
```

The procedure returns two result sets:

1. One row: `OK BIT, PROCESS_ID VARCHAR(20), ORDERS INT, CANCELLED_DELETED INT, DELETED INT, INSERTED INT, WITH_PO INT, WITHOUT_PO INT, MAPPED INT, NEW_LABELS INT, ERROR_TEXT NVARCHAR(4000)`
2. The log lines of this run: `MSG_NO VARCHAR(5), MSG_TYPE VARCHAR(10), MSG_TEXT NVARCHAR(4000)` in the order written.

Required structure:

- `SET NOCOUNT ON; SET XACT_ABORT ON;`
- The applock of A9.
- The start log outside the transaction.
- `BEGIN TRY` with `BEGIN TRAN` … `COMMIT`. In `BEGIN CATCH`: `IF @@TRANCOUNT > 0 ROLLBACK`, then the error log and the end log.
- Temp tables `#ORDER` (step 2, with a sort column from D5) and `#PO_LINE` (step 4, with OPEN_QTY).

### 3.3 MVC action and response

- `POST ReMap` on the controller of screen XD10 (the XD10 brief names it `AsnCrossDockCreationController.ReMap`); TMMIN users only
- `[Authorize]` with the same role / function check as the other XD10 actions
- `[ValidateAntiForgeryToken]`
- The user comes from the login session, never from the request.

JSON response:

```json
{
  "ok": true,
  "processId": "20261112080000",
  "messages": [{ "no": "1", "type": "Info", "text": "XD09_UISS_Batch_MappingCustomerOrderPO is started." }],
  "stats": { "orders": 10, "cancelledDeleted": 0, "deleted": 0, "inserted": 30, "withPo": 24, "withoutPo": 6, "mapped": 8, "newLabels": 0 },
  "errorText": null
}
```

On an unexpected exception in C#:

- Log it with the solution's logger.
- Return `ok = false`, message 7 and the process ID.
- Never send SQL or stack text to the browser.

On the screen:

- Show the messages and counts in a modal.
- After `ok = true`, run the screen's search again.

### 3.4 Do not change

- Tables and procedures of other functions, apart from the columns listed in section 1.1.
- The logic of XD08, XD10 and XD11, except one separate change that D1 needs: XD10 [Hold Case] writes HOLD_STS = '1', and its display treats '1' as held. Report this change separately.
- The requirement documents.

---

## 4. Build steps

### 4.0 Report format for every step

```
Step n: <title>
Done: <what was created or changed, file names>
Check: <each check item> -> PASS / FAIL, with the query and its output or a screenshot
Open: <anything not clear, or a difference with this document>
```

Stop after a FAIL and report it. Do not change the expected results to make a check pass.

### Step 0: Read the solution

Find and write down:

1. The controller, view and script file of screen XD10.
2. One screen that starts a batch from a button, and how it calls the server, shows loading, a modal and messages with the project JS library (function names).
3. The data access helper class and how it calls a stored procedure.
4. The real column names of TB_R_LOG_H and TB_R_LOG_D, and how existing procedures write them.
5. The real definitions of the tables of section 1.1, especially E, the four long FK columns of _D, and all NOT NULL columns without a default.
6. The SQL Server version and the compiler / `LangVersion` of the web project.

**Check:** all six items are listed with file names or DDL. Nothing is changed yet.

### Step 1: Test data script

Create `XD09_test_data.sql`. It deletes and inserts the data below. Fill the other NOT NULL columns found in step 0 with neutral values and list them.

The script must:

1. Delete:
   - rows of _D and _H with SHIPPING_PART_NO = '52119BZV60'
   - rows of A with that part
   - B / C rows with MANIFEST_NO in ('3X26W495', '3X26W638', '3X26WA67', '3X26WD01')
   - E rows of owner '5238' / '3'
2. Insert:

D (TB_M_PART_CANDIDATE): PART_NO '52119BZV60', PERIOD '202611', PCS_CASE 2.

A (TB_R_H0253_ORDER_CONTROL_PRE), all with:

- SHIPPING_PART_NO '52119BZV60', SERIAL_NO '0000001'
- ORDER_STATUS '7'
- HOLD_FLAG, PO_MAPPED_FLAG and UPD_STATUS NULL

| # | CUSTOMER_CD | CUSTOMER_ORDER_NO | ORDER_DT | ORDER_TIME | DESTINATION_CD | DETAILED_ITEM_NO | ORDER_STATUS_QTY |
|---|---|---|---|---|---|---|---|
| 1 | 9718210 | S1036022 | 2026-11-11 | 200511 | 9790110 | 0001 | 4 |
| 2 | 9718210 | S1036023 | 2026-11-11 | 200511 | 9790110 | 0001 | 2 |
| 3 | 9722D10 | ID1H6144 | 2026-11-11 | 200511 | 9722D88 | 0006 | 1 |
| 4 | 9722D10 | ID1H6171 | 2026-11-11 | 200511 | 9722D88 | 0010 | 3 |
| 5 | 9722D10 | ID1H6062 | 2026-11-11 | 200511 | 9722D88 | 0002 | 2 |
| 6 | 9718210 | OS633359 | 2026-11-11 | 200511 | 9104051 | 0094 | 5 |
| 7 | 9718210 | OS633334 | 2026-11-11 | 200511 | 9104051 | 0005 | 1 |
| 8 | 9718210 | S1036021 | 2026-11-10 | 200409 | 9790110 | 0001 | 2 |
| 9 | 9718210 | S1036022 | 2026-11-10 | 200409 | 9790110 | 0001 | 4 |
| 10 | 9718210 | OS633334 | 2026-11-10 | 200409 | 9104051 | 0094 | 6 |

B (TB_R_PRA_DAILY_ORDER_MANIFEST), all with:

- SUPPLIER_CD '0005', SUPPLIER_PLANT 'X', SUB_SUPP_CD '5238', SUB_SUPP_PLANT '3'
- CROSS_DOCK_FLAG 'X', SUB_ROUTE_CD 'SD03'

| MANIFEST_NO | PO_NO | PO_DT | DELIVERY_DT | SUB_ROUTE_SEQ |
|---|---|---|---|---|
| 3X26W495 | A7501272 | 2026-11-05 | 2026-11-10 | 1 |
| 3X26W638 | A7501275 | 2026-11-06 | 2026-11-11 | 1 |
| 3X26WA67 | A7501286 | 2026-11-11 | 2026-11-16 | 1 |

C (TB_R_PRA_DAILY_ORDER_PART), PART_NO '52119BZV60':

| MANIFEST_NO | MANIFEST_ITEM | PO_NO | PO_ITEM | ORDER_QTY | REMAIN_QTY |
|---|---|---|---|---|---|
| 3X26W495 | 0001 | A7501272 | 0001 | 12 | 12 |
| 3X26W638 | 0003 | A7501275 | 0003 | 6 | 6 |
| 3X26WA67 | 0003 | A7501286 | 0003 | 6 | 6 |

E (TB_R_CASE_LABEL_LAST_SEQ):

- 12 rows with SUPPLIER_CD '5238', SUPPLIER_PLANT '3', INITIAL_PALETIZE_CD 'X'
- USED_FLAG NULL, ASN_LAST_SEQ NULL
- CASE_LABEL_LAST_SEQ: '2N', 'B9', 'DZ', 'EA', 'EB', 'EJ', 'EP', 'ET', 'EU', 'EY', 'F2', 'F4'

Also add a second script `XD09_test_new_po.sql`. It inserts the extra PO used in R3 and R5:

- **B:** MANIFEST_NO '3X26WD01' with the common B values above, plus:
  - PO_NO 'A7501300', PO_DT 2026-11-12
  - DELIVERY_DT 2026-11-18, SUB_ROUTE_SEQ '2'
- **C:** MANIFEST_NO '3X26WD01', MANIFEST_ITEM '0001', PO_NO 'A7501300', PO_ITEM '0001', PART_NO '52119BZV60', ORDER_QTY 6, REMAIN_QTY 6.

**Check:**

- Both scripts run twice without error.
- After `XD09_test_data.sql`, the counts for this data are A 10, B 3, C 3, D 1, E 12, and _H / _D 0.

### Step 2: Procedure, steps 1 to 4

Write the procedure up to step 4, with `@DEBUG = 1` returning #ORDER and #PO_LINE.

**Check, on the test data:**

- #ORDER has 10 rows in this order: ID1H6062, ID1H6144, ID1H6171, OS633334 (0005), OS633359, S1036022, S1036023 (all 2026-11-11), then OS633334 (0094), S1036021, S1036022 (2026-11-10).
- #PO_LINE has 3 rows in the order A7501272, A7501275, A7501286, with OPEN_QTY 12, 6, 6.
- The log of the run has 1, 2, 3.a, 4, 4.a.

### Step 3: Procedure, steps 5 and 6

**Check, run R1 on fresh test data:**

- _D has exactly these 30 rows.
- Every row has ORDER_STATUS_QTY 1 and CREATED_BY = the user.
- Every row has SUPPLIER_CD '0005', SUPPLIER_PLANT 'X', SUB_SUPP_CD '5238', SUB_SUPP_PLANT '3'.
- In the table, PO columns "-" mean NULL. Rows with a PO have PO_QTY 1, REMAINING_QTY 0, PO_STS '1'. Rows without a PO have PO_QTY 0, REMAINING_QTY 1, PO_STS '0' and CASE_NO NULL.

| ORDER_DT | CUSTOMER_ORDER_NO | DESTINATION_CD | DETAILED_ITEM_NO | SEQ_NO | PO_NO | PO_ITEM | MANIFEST_NO | MANIFEST_ITEM | CASE_NO |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-11 | ID1H6062 | 9722D88 | 0002 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383X2N |
| 2026-11-11 | ID1H6062 | 9722D88 | 0002 | 0002 | A7501272 | 0001 | 3X26W495 | 0001 | 52383X2N |
| 2026-11-11 | ID1H6144 | 9722D88 | 0006 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XB9 |
| 2026-11-11 | ID1H6171 | 9722D88 | 0010 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XB9 |
| 2026-11-11 | ID1H6171 | 9722D88 | 0010 | 0002 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XDZ |
| 2026-11-11 | ID1H6171 | 9722D88 | 0010 | 0003 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XDZ |
| 2026-11-11 | OS633334 | 9104051 | 0005 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEA |
| 2026-11-11 | OS633359 | 9104051 | 0094 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEA |
| 2026-11-11 | OS633359 | 9104051 | 0094 | 0002 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEB |
| 2026-11-11 | OS633359 | 9104051 | 0094 | 0003 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEB |
| 2026-11-11 | OS633359 | 9104051 | 0094 | 0004 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEJ |
| 2026-11-11 | OS633359 | 9104051 | 0094 | 0005 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEJ |
| 2026-11-11 | S1036022 | 9790110 | 0001 | 0001 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XEP |
| 2026-11-11 | S1036022 | 9790110 | 0001 | 0002 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XEP |
| 2026-11-11 | S1036022 | 9790110 | 0001 | 0003 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XET |
| 2026-11-11 | S1036022 | 9790110 | 0001 | 0004 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XET |
| 2026-11-11 | S1036023 | 9790110 | 0001 | 0001 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XEU |
| 2026-11-11 | S1036023 | 9790110 | 0001 | 0002 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XEU |
| 2026-11-10 | OS633334 | 9104051 | 0094 | 0001 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XEY |
| 2026-11-10 | OS633334 | 9104051 | 0094 | 0002 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XEY |
| 2026-11-10 | OS633334 | 9104051 | 0094 | 0003 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XF2 |
| 2026-11-10 | OS633334 | 9104051 | 0094 | 0004 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XF2 |
| 2026-11-10 | OS633334 | 9104051 | 0094 | 0005 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XF4 |
| 2026-11-10 | OS633334 | 9104051 | 0094 | 0006 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XF4 |
| 2026-11-10 | S1036021 | 9790110 | 0001 | 0001 | - | - | - | - | - |
| 2026-11-10 | S1036021 | 9790110 | 0001 | 0002 | - | - | - | - | - |
| 2026-11-10 | S1036022 | 9790110 | 0001 | 0001 | - | - | - | - | - |
| 2026-11-10 | S1036022 | 9790110 | 0001 | 0002 | - | - | - | - | - |
| 2026-11-10 | S1036022 | 9790110 | 0001 | 0003 | - | - | - | - | - |
| 2026-11-10 | S1036022 | 9790110 | 0001 | 0004 | - | - | - | - | - |

Also check:

- No row was inserted into E.
- The FK columns hold CUSTOMER_CD and ORDER_TIME of the order line.

How to read this result:

- A7501272 (12 pieces) is used by the first five lines of 11-NOV (2 + 1 + 3 + 1 + 5 = 12).
- A7501275 (6 pieces) is used by S1036022 and S1036023.
- On 10-NOV, OS633334 (6 pieces) takes A7501286 (6).
- S1036021 and S1036022 of 10-NOV find no PO line with enough open qty.
- Cases are filled 2 pieces at a time per unit, across order lines.

### Step 4: Procedure, steps 7 to 9

**Check, R1 continued:**

| _H unit | ORDER_STATUS_QTY | CASE | DELIVERY_DATE | SUB_ROUTE_CD / SEQ | SUBMIT_ASN_STS | HOLD_STS |
|---|---|---|---|---|---|---|
| 2026-11-11 / 52119BZV60 / 0005 / X | 18 | 9 | 2026-11-10 | SD03 / 1 | 1 | NULL |
| 2026-11-10 / 52119BZV60 / 0005 / X | 12 | 6 | 2026-11-16 | SD03 / 1 | 2 | NULL |

- A: PO_MAPPED_FLAG = 'Y' on the 7 lines of 2026-11-11 and on 2026-11-10 OS633334. It is NULL on 2026-11-10 S1036021 and S1036022.
- Result set 1: OK 1, ORDERS 10, CANCELLED_DELETED 0, DELETED 0, INSERTED 30, WITH_PO 24, WITHOUT_PO 6, MAPPED 8, NEW_LABELS 0.
- Log: 1, 2, 3.a, 4, 4.a, 5, 5.a, 6, and TB_R_LOG_H status SUCCESS.

### Step 5: Procedure, follow-up runs and error cases

Run R2, R3 and R4 one after the other on the result of R1. Start R5, R6 and R7 from fresh test data as written.

| Case | Start and change before the run | Expected result |
|---|---|---|
| R2 cancel | After R1. Set UPD_STATUS = '2' on A 2026-11-11 S1036023. | The 2 _D rows of 2026-11-11 S1036023 are deleted (CANCELLED_DELETED 2). Order lines read: 2026-11-10 S1036021 and S1036022 (ORDERS 2). Their 6 rows are deleted and inserted again (DELETED 6, INSERTED 6). S1036021 gets A7501275 (2 pieces freed by the cancel) with CASE_NO 52383XEU on both pieces (label freed by the cancel). S1036022 stays without PO. _H 2026-11-11: 16 pcs, CASE 8, SUBMIT_ASN_STS '1', DELIVERY_DATE 2026-11-10. _H 2026-11-10: 12 pcs, CASE 6, SUBMIT_ASN_STS '2', DELIVERY_DATE 2026-11-11 (manifest 3X26W638, lowest PO_DT, A5). PO_MAPPED_FLAG 'Y' on S1036021 (MAPPED 1). Log ends with 6. |
| R3 new PO | After R2. Run `XD09_test_new_po.sql`. | Order line read: 2026-11-10 S1036022 (ORDERS 1). It gets A7501300 on 4 pieces with CASE_NO 52383XF5, 52383XF5, 52383XF6, 52383XF6. New labels F5 and F6 are inserted into E (NEW_LABELS 2). _H 2026-11-10: 12 pcs, CASE 6, SUBMIT_ASN_STS '1', DELIVERY_DATE 2026-11-11. PO_MAPPED_FLAG 'Y' (MAPPED 1). |
| R4 nothing left | After R3, no change. | Log 1, 2, 3.b, 7; TB_R_LOG_H status ERROR; OK 0. No row of _D, _H, A or E changes. |
| R5 hold | Fresh test data, run R1. Then set HOLD_STS = '1' on the 2 _D rows of 2026-11-11 S1036023, set PO_MAPPED_FLAG = NULL on that A line, and run `XD09_test_new_po.sql`. | Order lines read: S1036023 (11-NOV), S1036021 and S1036022 (10-NOV) (ORDERS 3). The 2 held rows stay unchanged (PO A7501275, CASE_NO 52383XEU, SEQ_NO 0001-0002, HOLD_STS '1') and nothing is inserted for S1036023 (A7). S1036021 gets A7501300 with CASE_NO 52383XF5 (2 pieces). S1036022 gets A7501300 with 52383XF6, 52383XF6, 52383XF7, 52383XF7. DELETED 6, INSERTED 6, NEW_LABELS 3. _H 2026-11-11: 18 pcs, CASE 9, SUBMIT_ASN_STS '1'. _H 2026-11-10: 12 pcs, CASE 6, SUBMIT_ASN_STS '1', DELIVERY_DATE 2026-11-16. PO_MAPPED_FLAG 'Y' on all three lines (MAPPED 3). |
| R6 no label at all | Fresh test data, then delete all E rows of owner '5238' / '3'. | Log 1, 2, 3.a, 4, 4.a, 5, then 5.b with text "Error found : No Data CaseLable Available for Supplier/Sub Code 5238, Supplier/Sub Plant 3, Palletize Code -", then 7. OK 0. _D, _H, A and E are exactly as before the run. |
| R7 all labels used | Fresh test data, then set USED_FLAG = 'Y' on all 12 E rows. | Run succeeds with the same PO assignment as R1. 12 new labels F5, F6, F7, F8, F9, FA, FB, FC, FD, FE, FF, FG are inserted (NEW_LABELS 12). The cases of R1 get them in order: ID1H6062 F5 F5; ID1H6144 F6; ID1H6171 F6 F7 F7; OS633334 F8; OS633359 F8 F9 F9 FA FA; S1036022 FB FB FC FC; S1036023 FD FD; 10-NOV OS633334 FE FE FF FF FG FG (all with prefix 52383X). |
| R8 two clicks | Fresh test data. Start the procedure in two SQL sessions at the same moment (for example with `WAITFOR DELAY '00:00:05'` added temporarily after the applock). | One run ends with SUCCESS. The other returns OK 0 with "Re-Map is already running." and writes nothing. |

**Check:** a table of R2 to R8 with expected and actual values, all equal.

### Step 6: MVC action

Add the action of 3.3.

**Check:**

1. A POST without the antiforgery token is refused.
2. A user without the XD10 role is refused.
3. On fresh test data, a normal POST returns `ok: true`, the 8 messages of R1 and the stats of step 4.
4. A forced SQL error (for example the procedure renamed for the test) returns `ok: false`, message 7, a process ID, and no SQL text.

### Step 7: Button on screen XD10

Wire [Re-Map] with the project JS library, in the same way as the example screen of step 0:

- Disable the button and show the loading state while the request runs.
- Show the modal with the messages and counts.
- On `ok: true`, refresh the search of the screen.

**Check, in the browser on fresh test data:**

1. A double click sends one request.
2. The modal shows the 8 messages of R1.
3. The screen shows the two units of step 4.
4. The browser console has no errors.
5. The same works in every browser the users have (including Edge IE mode if the solution supports it).

### Step 8: Final report

Hand over:

- The procedure script and the test data scripts.
- The reports of steps 0 to 7.
- The list of assumptions A1 to A11 marked "built as written" (or the difference).
- The separate note of the XD10 change of D1 (HOLD_STS '1').
