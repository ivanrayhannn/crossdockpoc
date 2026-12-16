# XD10 ASN Cross Dock Creation: build brief for a coding agent

Version: 16-Dec-2026.
Target: .NET Framework 4.8, ASP.NET MVC 5, SQL Server, the project's own JavaScript library.

## 0. How to use this document

This document is written for any AI coding agent or developer. It is self-contained: every rule, table, value, message and expected result you need is written here. You do not need to open any other document.

Read it in this order:

1. Basic information (section 1)
2. The feature (section 2)
3. The technical limits (section 3)
4. The build steps (section 4)

Do the steps in order. Every step ends with a **Check**. Do not start the next step before the check passes. Report each check in the format of section 4.0.

Rules for you, the agent:

- Follow this document over anything else. Where this document and the existing code disagree, stop and report it; do not choose by yourself.
- When something you need is not in this document and not in the solution (for example a column name of an existing table), stop and ask. Do not invent names.
- Do not change anything that section 3.4 lists under "Do not change".
- The decisions in section 2.2 are confirmed by the business analyst; do not change them. The assumptions in section 2.3 are the analyst's best reading of the requirement; build them as written and list them in your final report.

### 0.1 Terms

| Term | Meaning |
|---|---|
| NSP | The TMMIN system this screen runs in (SQL Server database + .NET MVC web application). |
| TMMIN user | A user whose company code is '1000'. Sees all data and can hold / un-hold and re-map. |
| Supplier user | A user whose company code is a supplier code (for example '0005' or '5238'). Sees only the data of that supplier as supplier or as sub supplier. |
| GTOPAS | The system that holds the overseas customer orders. Its order lines are copied into TB_R_H0253_ORDER_CONTROL_PRE. |
| XD09 | The batch "Mapping Customer Order PO". It fills TB_R_INSTRUCTION_H / _D (the draft this screen shows). It is built separately as the stored procedure `dbo.SP_XD09_MAPPING_CUSTOMER_ORDER_PO(@PROCESS_ID, @USER_LOGIN, @DEBUG)`; this screen only calls it (button [Re-Map]). |
| Unit | One ORDER_DT + SHIPPING_PART_NO + SUPPLIER_CD + SUPPLIER_PLANT. This is one row of TB_R_INSTRUCTION_H and one row of the screen grid. |
| Piece | One unit of quantity. TB_R_INSTRUCTION_D has one row per piece. |
| Case | A box of pieces with one CASE_NO (case label). One case can hold pieces of two customer orders of the same unit. |
| Expand row | One row of the expand view under a unit (section 2.4.3). |
| ASN | Advance Shipping Notice (delivery note) the supplier creates for the cases it will deliver. Saved in TB_R_DAILY_ORDER_MANIFEST / _PART. |
| Sub manifest | One ASN part of one PO manifest. SUB_MANIFEST_NO = MANIFEST_NO + a 2-character sequence. |
| Submitted row | A TB_R_INSTRUCTION_D row with ALREADY_SUBMIT_STS = '1' (already in an ASN). |
| Held row | A TB_R_INSTRUCTION_D row with HOLD_STS = '1' (case hold). |
| Held unit | A TB_R_INSTRUCTION_H row with HOLD_STS = '1' (part hold). |
| DR | Design Requirement: the Excel specification written by the analyst. A reference such as "DR Operation Desc X28" only shows where a rule comes from; the rule itself is always written out here. |

---

## 1. Basic information

| Item | Value |
|---|---|
| Function ID | XD10_UISS_Screen_ASNCrossDockCreation |
| Purpose | Shows the draft of XD09 per unit. TMMIN can hold or release a part or a case and re-run the mapping. The supplier selects ready cases, creates the ASN, prints the case labels and submits the ASN. |
| Menu | Side bar menu "ASN Cross Dock Creation". |
| Users | TMMIN D/S team (company '1000') and supplier users. |
| Screens | (1) **Part List**: search criteria, grid of units, expand view per unit. (2) **Create ASN Cross Dock**: header, case grid, expand per case, buttons [Download Case Label], [Generate Case Label], [Submit ASN]. |

### 1.1 Tables and columns

Only the columns this screen reads or writes are listed. The real tables may have more columns; leave those as they are. "Existing" tables already exist in NSP: confirm their real definitions in step 0.

**TB_R_INSTRUCTION_H** (new, one row per unit)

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
| SUB_ROUTE_CD | varchar(4) | Route |
| SUB_ROUTE_SEQ | varchar(1) | Rit |
| SUBMIT_ASN_STS | varchar(1) | '0' Not Yet Ready, '1' Ready, '2' Partial Ready |
| HOLD_STS | varchar(1) | '1' = part on hold, NULL = not |
| CREATED_BY / CREATED_DT / CHANGED_BY / CHANGED_DT | varchar(20) / date | |

**TB_R_INSTRUCTION_D** (new, one row per piece)

| Column | Type | Key |
|---|---|---|
| ORDER_DT, SHIPPING_PART_NO, SUPPLIER_CD, SUPPLIER_PLANT | as _H | PK (unit) |
| CUSTOMER_ORDER_NO | varchar(8) | PK |
| DESTINATION_CD | varchar(7) | PK |
| DETAILED_ITEM_NO | varchar(4) | PK |
| SERIAL_NO | varchar(7) | PK |
| SEQ_NO | varchar(4) | PK |
| SUB_SUPP_CD / SUB_SUPP_PLANT | varchar(4) / varchar(1) | |
| ORDER_STATUS_QTY | integer | Always 1 |
| PO_NO / PO_ITEM / MANIFEST_NO / MANIFEST_ITEM | varchar(20) / varchar(4) / varchar(20) / varchar(4) | NULL = no PO yet |
| PO_QTY / REMAINING_QTY | integer | 1 / 0 with PO, 0 / 1 without |
| CASE_NO | varchar(8) | NULL without PO |
| PO_STS | varchar(1) | '1' Ready (has PO), '0' Not Ready |
| HOLD_STS | varchar(1) | '1' = held, NULL = not |
| ALREADY_SUBMIT_STS | varchar(1) | '1' = submitted |
| ASN_NO / SUB_MANIFEST_NO | varchar(20) | Written by [Submit ASN] |
| TB_R_H0253_ORDER_CONTROL_PRECUSTOMER_CD / ...PREORDER_TIME | varchar(7) / varchar(6) | CUSTOMER_CD / ORDER_TIME of the order line |
| CREATED_BY / CREATED_DT / CHANGED_BY / CHANGED_DT | varchar(20) / date | |

**TB_R_H0253_ORDER_CONTROL_PRE** (existing, order lines). Key: CUSTOMER_CD, CUSTOMER_ORDER_NO, ORDER_DT, ORDER_TIME, DESTINATION_CD, DETAILED_ITEM_NO, SHIPPING_PART_NO, SERIAL_NO. This screen writes PO_MAPPED_FLAG = '1' and CHANGED_BY / CHANGED_DT at submit.

**TB_R_PRA_DAILY_ORDER_MANIFEST** (existing, supplier PO manifests)

| Column | Use |
|---|---|
| MANIFEST_NO (PK) | |
| PO_NO, PO_DT | |
| SUPPLIER_CD, SUPPLIER_PLANT, SUB_SUPP_CD, SUB_SUPP_PLANT, SUPPLIER_NAME | |
| DEPOT_CD, DOCK_CD, COMPANY_CD, RCV_PLANT_CD | Copied into the ASN |
| MAKER_CODE, PO_TRANSPORT_CD, ORDER_TYPE, CROSS_DOCK_FLAG | Copied into the ASN |
| DELIVERY_DT | Original delivery date |
| MANIFEST_LAST_SEQ | varchar(2): last sub manifest sequence |
| TOTAL_QTY, TOTAL_QTY_DELIVERY, TOTAL_QTY_REMAIN | Updated at submit |
| CHANGED_BY / CHANGED_DT | |

**TB_R_PRA_DAILY_ORDER_PART** (existing, PO lines)

| Column | Use |
|---|---|
| MANIFEST_NO, MANIFEST_ITEM (PK) | |
| PO_NO, PO_ITEM, PART_NO, PART_NAME | |
| ORDER_QTY | PO qty of the line |
| DELIVERY_QTY | Delivered so far; + qty at submit |
| REMAIN_QTY | Still to deliver; − qty at submit |
| QTY_PER_CONTAINER, ORDER_PLAN_QTY_LOT, PLN_PCK_DT, PART_ADDRESS | Copied into the ASN |
| CHANGED_BY / CHANGED_DT | |

**TB_R_CASE_LABEL_LAST_SEQ** (existing, pool of case labels)

| Column | Use |
|---|---|
| SUPPLIER_CD varchar(4), SUPPLIER_PLANT varchar(1), INITIAL_PALETIZE_CD varchar(1), CASE_LABEL_LAST_SEQ varchar(2) (PK) | CASE_NO = these four joined, for example '5238' + '3' + 'X' + 'EY' = '52383XEY' |
| USED_FLAG | NULL = free; '1' = used in an ASN |
| ASN_LAST_SEQ | ASN No that used the label |
| CHANGED_BY / CHANGED_DT | |

**TB_R_DAILY_ORDER_MANIFEST** (existing, ASN header: one row per sub manifest). PK SUB_MANIFEST_NO + MANIFEST_NO. Columns written: see 2.4.7.

**TB_R_DAILY_ORDER_PART** (existing, ASN detail). PK SUB_MANIFEST_NO, MANIFEST_NO, MANIFEST_ITEM, CASE_NO. Columns written: see 2.4.7.

**Other existing tables (read only)**

| Table | Columns used | Use |
|---|---|---|
| TB_M_SYSTEM | SYSTEM_TYPE, SYSTEM_CD, SYSTEM_VALUE | 'SUBMIT_ASN_STS' (0 Not Yet Ready, 1 Ready, 2 Partial Ready); 'CONVERT_MONTH' (month 01-12 to one character) |
| TB_M_H0125_DESTINATION | DESTINATION_CD, DESTINATION_NAME_ENG | Destination name in the expand view |
| TB_R_DRIVER_DATA | RTEGRPCD (route), RUN_SEQ (rit) | Route and rit of the ASN |
| TB_R_ORDER_ASSIGMENT | RTEGRPCD, RUNSEQ, RTEDATE, RCVCOMPDOCKCD, SUPPCD, SUPPPLANTCD (key); UNLOADSTRDATE, UNLOADSTRTIME, UNLOADENDDATE, UNLOADENDTIME | Arrival / departure time at the cross dock |
| TB_M_PART_MASTER | PART_NO, KANBAN_NO, VALID_FROM, VALID_TO | Kanban No of the part |

---

## 2. The feature

### 2.1 Operations

| No | Operation | Who |
|---|---|---|
| 1 | Open the screen (initial mode) | All |
| 2 | [Search] / [Clear] | All |
| 3 | [Hold Part] / [Un-Hold Part] | TMMIN only |
| 4 | Expand a unit | All (TMMIN view or supplier view) |
| 5 | [Hold Case] / [Un-Hold Case] | TMMIN only |
| 6 | [Re-Map]: runs XD09 | TMMIN only (A1) |
| 7 | [Create ASN]: opens the Create ASN screen | All |
| 8 | [Download Case Label] | All |
| 9 | [Generate Case Label] | All |
| 10 | [Submit ASN] | All |

### 2.2 Confirmed decisions

| No | Subject | Decision |
|---|---|---|
| D1 | Hold value | [Hold Part] writes TB_R_INSTRUCTION_H.HOLD_STS = '1'; [Hold Case] writes TB_R_INSTRUCTION_D.HOLD_STS = '1'. [Un-Hold Part] / [Un-Hold Case] write NULL. The screen shows '1 - Yes' for '1' and '2 - No' for NULL. (The DR text says 'Y'; '1' is used so that XD09 and the supplier filter read the same value.) |
| D2 | Hold Case scope | Key CASE_NO + CUSTOMER_ORDER_NO. Only the pieces of that customer order in that case are held. Other pieces of the same case (another customer order) stay free. |
| D3 | Effect of a part hold | A held unit stays visible with Hold Status '1 - Yes' for every user, but none of its cases can be used for [Create ASN] or [Submit ASN] until [Un-Hold Part]. |
| D4 | PO quantity at submit | Cumulative: TB_R_PRA_DAILY_ORDER_PART.DELIVERY_QTY = DELIVERY_QTY + qty and REMAIN_QTY = REMAIN_QTY − qty; the manifest totals the same way. (The DR text "REMAIN_QTY = ORDER_QTY − qty" is only right for the first ASN of a PO line.) XD09 counts only not-submitted rows against REMAIN_QTY. |
| D5 | Where the logic lives | One SQL Server stored procedure per operation (3.2). The MVC actions only call them and return JSON. |

### 2.3 Assumptions

| No | Subject | Assumption |
|---|---|---|
| A1 | [Re-Map] | Shown to TMMIN users only (it re-maps the data of all suppliers). It calls the XD09 procedure with a new process ID and shows its log. |
| A2 | Expand QTY | QTY = SUM(PO_QTY) of the rows (Item Desc). A row without PO therefore shows QTY 0 and Remaining QTY = its pieces. (The DR sample screen shows the pieces in QTY.) |
| A3 | Expand rows without case | Pieces without CASE_NO are shown per customer order line in groups of PCS_CASE pieces (the DR sample shows 3 rows of 2 pieces for 6 pieces). PCS_CASE comes from TB_M_PART_CANDIDATE (PART_NO, PERIOD = yyyyMM of ORDER_DT). |
| A4 | Case QTY Readiness | COUNT(DISTINCT CASE_NO) of the not-submitted rows of the unit, held rows included (DR Item Desc has no hold condition). |
| A5 | Create ASN selection | The user ticks expand rows. Ticking a row selects its whole CASE_NO. All selected cases must have the same SUPPLIER_CD, SUPPLIER_PLANT, SUB_SUPP_CD, SUB_SUPP_PLANT and the same route and rit (one ASN = one supplier, one route, one rit). A case is used without its held, submitted and no-PO pieces. |
| A6 | Header route / rit | Route = _H.SUB_ROUTE_CD and Rit = _H.SUB_ROUTE_SEQ of the selected units, shown from TB_R_DRIVER_DATA (RTEGRPCD = route, RUN_SEQ = rit). If TB_R_DRIVER_DATA has no such row, show the _H values. |
| A7 | Header delivery date | The date picker starts with _H.DELIVERY_DATE of the first selected unit in grid order (A18). The user may change it. |
| A8 | Submitted marker | [Submit ASN] writes TB_R_INSTRUCTION_D.ALREADY_SUBMIT_STS = '1'. (The DR names SUBMIT_ASN_STS on _D; that column does not exist on _D in the data model. ALREADY_SUBMIT_STS is what Search and XD09 read.) _H is not changed by submit. |
| A9 | ASN No sequence | ASN_NO = owner code (4) + owner plant (1) + DD + M + YY + SEQ (3 digits). Owner = sub supplier if the unit has one, else supplier. DD / YY = day / 2-digit year of the system date, M = TB_M_SYSTEM.SYSTEM_VALUE with SYSTEM_TYPE 'CONVERT_MONTH' and SYSTEM_CD = 2-digit month. SEQ = number of distinct ASN_NO in TB_R_DAILY_ORDER_MANIFEST that start with the same 10-character prefix, + 1. If CONVERT_MONTH has no row for the month: error "CONVERT_MONTH not set for month {MM}". |
| A10 | Sub manifest sequence | Per manifest: next = (the highest of TB_R_PRA_DAILY_ORDER_MANIFEST.MANIFEST_LAST_SEQ and every TB_R_DAILY_ORDER_MANIFEST.MANIFEST_LAST_SEQ of that MANIFEST_NO) + 1 in base 36, two characters ('00' → '01', '09' → '0A', '0Z' → '10'). SUB_MANIFEST_NO = MANIFEST_NO + next. TB_R_PRA_DAILY_ORDER_MANIFEST.MANIFEST_LAST_SEQ is not changed (the DR maps no update). |
| A11 | Kanban No | TB_M_PART_MASTER.KANBAN_NO of the part (the DR example query names a fixed part number '17177B0030'; read as "the part of the row"), with the system date between VALID_FROM and VALID_TO. NULL if none. |
| A12 | Arrival / departure | FST_X_DOCK_ARRIVAL_DT = UNLOADSTRDATE + UNLOADSTRTIME and FST_X_DOCK_DEPART_DT = UNLOADENDDATE + UNLOADENDTIME of TB_R_ORDER_ASSIGMENT with RTEGRPCD = route, RUNSEQ = rit, RTEDATE = header delivery date, RCVCOMPDOCKCD = manifest DOCK_CD, SUPPCD / SUPPPLANTCD = owner. NULL when there is no row. |
| A13 | Generate Case Label | For every selected case whose label is used (USED_FLAG = '1' and ASN_LAST_SEQ IS NOT NULL), take a free label of the same SUPPLIER_CD and SUPPLIER_PLANT (USED_FLAG IS NULL, ASN_LAST_SEQ IS NULL, and its CASE_NO on no TB_R_INSTRUCTION_D row), lowest CASE_LABEL_LAST_SEQ first. Write it to CASE_NO of the not-submitted rows of the old case. If any case finds no free label: error, nothing changed. No new sequence is generated here. |
| A14 | Recheck at submit | Inside the submit transaction, the rows of the selected cases are read again. If a row is now submitted, held, without PO, or its unit is held, or the case no longer exists: error "Some orders have changed. Please search and create the ASN again." and nothing is saved. |
| A15 | Concurrency of submit | The submit procedure takes `sp_getapplock @Resource = 'XD10_SUBMIT', @LockMode = 'Exclusive', @LockOwner = 'Transaction', @LockTimeout = 10000`. Two submits run one after the other, so ASN and sub manifest numbers are unique. |
| A16 | Case label PDF | One label per distinct CASE_NO of the Create ASN screen, A6 portrait, with: the text "TMMIN - SP EXPORT", a Code 128 barcode of the CASE_NO, the CASE_NO in large text, the manifest DOCK_CD, and "Printed: dd/MM/yyyy HH:mm:ss". |
| A17 | Paging | Grid page size and paging controls as the other NSP screens. Navigation buttons follow 2.4.2. |
| A18 | Search ordering | Grid order: ORDER_DT descending, then SHIPPING_PART_NO, SUPPLIER_CD, SUPPLIER_PLANT (the DR lists "Order Date desc, Destination Code"; a unit has no destination). |

### 2.4 Screen behaviour

#### 2.4.1 Search criteria (Part List)

| Item | Source | Control | Initial | Rule |
|---|---|---|---|---|
| Delivery Date | _H.DELIVERY_DATE | Date picker, YYYY-MM-DD | System date | Equals. Required. |
| Route | _H.SUB_ROUTE_CD | Free text | Blank | Contains (LIKE '%x%') |
| Rit | _H.SUB_ROUTE_SEQ | Dropdown, search, multi select | -All- | SELECT DISTINCT SUB_ROUTE_SEQ FROM TB_R_INSTRUCTION_H |
| Part No | _H.SHIPPING_PART_NO | Free text | Blank | Contains |
| Submit ASN Status | TB_M_SYSTEM 'SUBMIT_ASN_STS' | Dropdown, search, multi select, text "CD - VALUE" | -All- | In the selected codes |

[Search] returns the units (rows of _H) that match the criteria **and** have at least one TB_R_INSTRUCTION_D row with ALREADY_SUBMIT_STS NULL or <> '1' **and**, for a supplier user, SUPPLIER_CD = the company code or SUB_SUPP_CD = the company code. Order: A18. No unit: show "MNSPSTD006E : No Data Found" in the grid.

[Clear] empties the grid and resets the criteria to the initial values.

#### 2.4.2 Grid (Part List), one row per unit

| Column | Value |
|---|---|
| Check box | For [Hold Part], [Un-Hold Part] |
| Action | Expand / collapse |
| Customer Order Date | _H.ORDER_DT (YYYY-MM-DD) |
| Supplier | _H.SUPPLIER_CD + '-' + SUPPLIER_PLANT |
| Sub Supplier | _H.SUB_SUPP_CD + '-' + SUB_SUPP_PLANT, or '-' |
| Part No | _H.SHIPPING_PART_NO |
| Case QTY | _H.CASE |
| Case QTY Readiness | A4 |
| Submit ASN Status | _H.SUBMIT_ASN_STS shown as "CD - VALUE" from TB_M_SYSTEM |
| Hold Status | '1 - Yes' / '2 - No' (D1) |
| Created By / Created Date / Changed By / Changed Date | _H.CREATED_BY / CREATED_DT / CHANGED_BY / CHANGED_DT |

Button state:

| Mode | Hold Part / Un-Hold Part | Search | Clear | Create ASN | Hold Case / Un-Hold Case | Re-Map |
|---|---|---|---|---|---|---|
| Initial, or search with no data | Disabled | Enabled | Enabled | Disabled | Disabled | Enabled (TMMIN) |
| Search with data | Enabled | Enabled | Enabled | Enabled | Enabled | Enabled (TMMIN) |

Hold / Un-Hold / Re-Map buttons are not rendered at all for supplier users.

Paging buttons First / Prev / Next / Last / Go:

- One page only: all disabled.
- First page of several: Next, Last and Go enabled.
- Middle page: all enabled.
- Last page: First, Prev and Go enabled.
- No rows: all disabled.

#### 2.4.3 Expand view

The expand view shows the not-submitted _D rows of the unit.

**TMMIN view (company '1000').** One row per CASE_NO + customer order line. Rows without CASE_NO follow A3. Order: rows with CASE_NO by CASE_NO, then CUSTOMER_ORDER_NO; then rows without CASE_NO by CUSTOMER_ORDER_NO, DETAILED_ITEM_NO, SERIAL_NO.

| Column | Value |
|---|---|
| Check box | For [Hold Case], [Un-Hold Case], [Create ASN] |
| Case No | CASE_NO, or blank |
| QTY | SUM(PO_QTY) (A2) |
| Remaining QTY | SUM(REMAINING_QTY) |
| Destination | DESTINATION_CD + ' - ' + TB_M_H0125_DESTINATION.DESTINATION_NAME_ENG |
| Customer Order No | CUSTOMER_ORDER_NO |
| Order QTY | SUM(ORDER_STATUS_QTY) |
| PO No | PO_NO, or blank |
| PO Status | 'Ready' when PO_STS = '1', else 'Not Ready' |
| Hold Status | '1 - Yes' when HOLD_STS = '1', else '2 - No' |

**Supplier view (other company codes).** Only rows with PO_NO and MANIFEST_NO filled and HOLD_STS NULL or <> '1'. One row per CASE_NO, ordered by CASE_NO.

| Column | Value |
|---|---|
| Check box | For [Create ASN] |
| Case No | CASE_NO |
| QTY | SUM(PO_QTY) of the case's visible rows |
| Remaining QTY | SUM(REMAINING_QTY) of the case's visible rows |
| PO No | PO_NO |
| PO Status | 'Ready' / 'Not Ready' |

#### 2.4.4 Hold and un-hold

| Button | Needs | Confirmation | Update |
|---|---|---|---|
| [Hold Part] | At least one unit ticked | "Are you sure to hold Order Date {ORDER_DT} and Part No {SHIPPING_PART_NO}" (one line per ticked unit) | _H.HOLD_STS = '1', CHANGED_BY / CHANGED_DT, key ORDER_DT + SHIPPING_PART_NO (all suppliers of that date and part) |
| [Un-Hold Part] | At least one unit ticked | "Are you sure to un-hold Order Date {ORDER_DT} and Part No {SHIPPING_PART_NO}" | _H.HOLD_STS = NULL, same key |
| [Hold Case] | At least one TMMIN expand row with CASE_NO ticked | "Are you sure to hold Case No {CASE_NO}" (list of the ticked cases) | _D.HOLD_STS = '1', CHANGED_BY / CHANGED_DT, key CASE_NO + CUSTOMER_ORDER_NO, only not-submitted rows |
| [Un-Hold Case] | Same | "Are you sure to un-hold Case No {CASE_NO}" | _D.HOLD_STS = NULL, same key |

Nothing ticked: error "Please select at least 1 record data!".

After a successful update, show an info message and run the search again.

#### 2.4.5 Re-Map

[Re-Map] (TMMIN only, A1):

1. Ask "Are you sure to re-map customer orders and PO?".
2. On Yes, call `dbo.SP_XD09_MAPPING_CUSTOMER_ORDER_PO` with:
   - a new process ID (yyyyMMddHHmmss)
   - the login user
   - @DEBUG = 0
3. Show its log lines and counts in a modal, then run the search again.

XD09 keeps held rows (HOLD_STS '1') and submitted rows as they are.

#### 2.4.6 Create ASN

[Create ASN] needs at least one ticked expand row with a CASE_NO; otherwise show the error "Please select at least 1 record data!".

Then the screen checks, in this order:

1. **Part hold.** No selected case may belong to a held unit (D3). Otherwise show the error "Part No {SHIPPING_PART_NO} Order Date {ORDER_DT} is on hold. Please select other records."
2. **One supplier, one route and rit (A5).** Otherwise show the error "One ASN is for one Supplier / Sub Supplier and one Route / Rit. Please select other records."
3. **Pieces left to deliver.** Every selected case must still have at least one piece with a PO that is not submitted and not held. Otherwise show the error "Some orders have changed. Please search and create the ASN again."
4. **Confirmation.** Ask "Are you sure to create ASN?". On Yes, open the Create ASN Cross Dock screen. Nothing is written to the database yet.

Create ASN Cross Dock screen:

| Area | Item | Value |
|---|---|---|
| Header | ASN No | Blank (created at submit) |
| Header | Supplier | SUPPLIER_CD + '-' + SUPPLIER_PLANT |
| Header | Sub Supplier | SUB_SUPP_CD + '-' + SUB_SUPP_PLANT, or '-' |
| Header | Delivery Date | Date picker YYYY-MM-DD (A7) |
| Header | Rit / Route | A6 |
| Header | Delivery QTY | SUM(PO_QTY) of the pieces used (A5) |
| Header | Case QTY | Number of distinct CASE_NO |
| Grid | Action | Expand / collapse |
| Grid | Case No | CASE_NO, ordered by CASE_NO |
| Grid | Part No | SHIPPING_PART_NO |
| Grid | PCS QTY | SUM(PO_QTY) of the case |
| Expand per case | PO No / Manifest No / Manifest Item No / PO Qty | One row per PO_NO + MANIFEST_NO + MANIFEST_ITEM of the case; PO Qty = SUM(PO_QTY) |
| Buttons | | [Download Case Label], [Generate Case Label], [Submit ASN], [Back] |

[Download Case Label] creates the PDF of A16 for the cases on the screen.

[Generate Case Label] follows A13:

- Success: show the info "Case Lable Already update and available". Show the new CASE_NO on the screen.
- No free label: show the error "Case No not available for create ASN Please contact TMMIN team". Nothing is changed.
- No case with a used label: show the info "All case labels are available."

#### 2.4.7 Submit ASN

[Submit ASN] runs these checks in order:

1. **Label check.** If any case on the screen has a label with USED_FLAG = '1' and ASN_LAST_SEQ IS NOT NULL, show the error "Case Label {CASE_NO} still used on ASN No {ASN_LAST_SEQ}. Please Generate New Case Label!" and stop. Report the first such case in CASE_NO order.
2. **Confirmation.** Ask "Are you sure to submit ASN No from Case No {list of CASE_NO} and PO No {list of distinct PO_NO}?". On No, stop.
3. **Save.** Run the submit procedure in one transaction (A14, A15).

The submit procedure writes the following.

**Pieces used.** The rows of the selected CASE_NOs that have a PO, are not submitted and not held, and whose unit is not held.

**ASN_NO.** Created as A9. One ASN_NO per submit.

**Sub manifest.** One per distinct MANIFEST_NO of the pieces (A10).

**TB_R_DAILY_ORDER_PART** (insert). One row per SUB_MANIFEST_NO + MANIFEST_ITEM + CASE_NO.

| Column | Value |
|---|---|
| SUB_MANIFEST_NO | A10 |
| SUB_MANIFEST_ITEM | '0001', '0002', … per sub manifest, in order of MANIFEST_ITEM, CASE_NO |
| MANIFEST_NO / MANIFEST_ITEM / CASE_NO / PO_NO / PO_ITEM | From the pieces |
| ASN_NO | ASN_NO |
| ASN_DATE | System date |
| PART_NO | SHIPPING_PART_NO |
| PART_NAME | PRA part PART_NAME |
| PO_QTY | PRA part ORDER_QTY |
| DELIVERY_QTY | SUM(PO_QTY) of the pieces of the row |
| DELIVERY_QTY_ACTUAL | NULL |
| QTY_PER_CONTAINER / ORDER_PLAN_QTY_LOT / PLN_PCK_DT / PART_ADDRESS | PRA part |
| DELIVERY_DT_ORI | PRA manifest DELIVERY_DT |
| DELIVERY_DT_ADJUST | Header delivery date |
| KANBAN_NO | A11 |
| PART_BARCODE | MANIFEST_NO + MANIFEST_ITEM |
| RECEIVE_PLANT_NAME | 'SUNTER 1' |
| SUPPLIER_INFO1-3, IMPORTIR_INFO-4 | NULL |
| MOD_DST_CD | '0' |
| STATUS | '0' |
| CREATED_BY / CREATED_DT | User / system date-time |
| CHANGED_BY / CHANGED_DT | NULL |

**TB_R_DAILY_ORDER_MANIFEST** (insert). One row per sub manifest.

| Column | Value |
|---|---|
| SUB_MANIFEST_NO / MANIFEST_NO | |
| DEPOT_CD, SUPPLIER_NAME, PO_NO, MAKER_CODE, PO_TRANSPORT_CD, ORDER_TYPE, CROSS_DOCK_FLAG, COMPANY_CD, RCV_PLANT_CD, DOCK_CD | PRA manifest |
| PO_DATE | PRA manifest PO_DT |
| SUPPLIER_CD / SUPPLIER_PLANT / SUB_SUPP_CD / SUB_SUPP_PLANT | Of the unit |
| ASN_NO / INVOICE_NO | ASN_NO |
| ASN_DATE | System date |
| TOTAL_ITEM / CASE_DELIVERED / ITEM_DELIVERED | Number of TB_R_DAILY_ORDER_PART rows of the sub manifest |
| TOTAL_QTY / QTY_DELIVERED | SUM(DELIVERY_QTY) of the sub manifest |
| DELIVERY_DT_ORI | PRA manifest DELIVERY_DT |
| DELIVERY_DT_ADJUST / SHIPPING_DT / SUB_ROUTE_DT | Header delivery date |
| SUB_ROUTE_CD / SUB_ROUTE_SEQ | Header route / rit |
| FST_X_DOCK_ARRIVAL_DT / FST_X_DOCK_DEPART_DT | A12 |
| DELIVERY_DT_ACTUAL, SHIPPING_DOCK, SUPP_REFF_1-2, FST_X_DOC_CD, FST_X_PLANT_CD, FST_X_SHIPPING_DOCK_CD, FST_X_DOCK_ROUTE_GRP_CD, FST_X_DOCK_SEQ_NO, FST_X_ROUTE_DT, REMARK, SEND_ASN_DATE, SEND_GR_ADM_FLAG, SEND_GR_ADM_DATE, CASE_RECEIVED, ITEM_RECEIVED, QTY_RECEIVED, COMPLETE_DATE | NULL |
| FTP_FLAG / STATUS | '0' / '0' |
| SEND_ASN_FLAG | 'M' |
| MANIFEST_LAST_SEQ | The new sequence of A10 |
| CREATED_BY / CREATED_DT | User / system date-time |

**Updates.**

| Table | Update |
|---|---|
| TB_R_PRA_DAILY_ORDER_PART | Per MANIFEST_NO + MANIFEST_ITEM: DELIVERY_QTY += q, REMAIN_QTY −= q, CHANGED_BY / CHANGED_DT (D4) |
| TB_R_PRA_DAILY_ORDER_MANIFEST | Per MANIFEST_NO: TOTAL_QTY_DELIVERY += q, TOTAL_QTY_REMAIN −= q, CHANGED_BY / CHANGED_DT (D4) |
| TB_R_CASE_LABEL_LAST_SEQ | Labels of the CASE_NOs: USED_FLAG = '1', ASN_LAST_SEQ = ASN_NO, CHANGED_BY / CHANGED_DT |
| TB_R_INSTRUCTION_D | The pieces used: ALREADY_SUBMIT_STS = '1', ASN_NO, SUB_MANIFEST_NO of their manifest, CHANGED_BY / CHANGED_DT (A8) |
| TB_R_H0253_ORDER_CONTROL_PRE | Order lines of the pieces used: PO_MAPPED_FLAG = '1', CHANGED_BY / CHANGED_DT |

After the save, show the info "ASN {ASN_NO} is submitted." and go back to the Part List. Run the search again.

### 2.5 Messages

| Id | Type | Text | When |
|---|---|---|---|
| M01 | Error | Please select at least 1 record data! | Hold / Un-Hold / Create ASN without a tick |
| M02 | Confirm | Are you sure to hold Order Date {OrderDate} and Part No {PartNo} | [Hold Part] |
| M03 | Confirm | Are you sure to un-hold Order Date {OrderDate} and Part No {PartNo} | [Un-Hold Part] (new; DR text has a typo) |
| M04 | Confirm | Are you sure to hold Case No {CaseNo} | [Hold Case] |
| M05 | Confirm | Are you sure to un-hold Case No {CaseNo} | [Un-Hold Case] |
| M06 | Confirm | Are you sure to create ASN? | [Create ASN] |
| M07 | Error | Case Label {CaseNo} still used on ASN No {ASNNo}. Please Generate New Case Label! | [Submit ASN] label check |
| M08 | Confirm | Are you sure to submit ASN No from Case No {CaseNo} and PO No {PONo}? | [Submit ASN] |
| M09 | Error | Case No not available for create ASN Please contact TMMIN team | [Generate Case Label] without a free label |
| M10 | Info | Case Lable Already update and available | [Generate Case Label] done (spelling as DR) |
| M11 | Info | MNSPSTD006E : No Data Found | Search without data |
| M12 | Error | Part No {PartNo} Order Date {OrderDate} is on hold. Please select other records. | D3 (new) |
| M13 | Error | One ASN is for one Supplier / Sub Supplier and one Route / Rit. Please select other records. | A5 (new) |
| M14 | Error | Some orders have changed. Please search and create the ASN again. | A14 (new) |
| M15 | Info | ASN {ASNNo} is submitted. | Submit done (new) |
| M16 | Confirm | Are you sure to re-map customer orders and PO? | [Re-Map] (new) |
| M17 | Info | All case labels are available. | [Generate Case Label] with nothing to change (new) |
| M18 | Info | Data is saved. | Hold / Un-Hold done (new) |

---

## 3. Technical context and limits

### 3.1 Platform

| Item | Rule |
|---|---|
| Runtime | .NET Framework 4.8. Do not use .NET Core / .NET 5+ APIs or packages that need netstandard2.1. Use only C# features that the compiler of the solution accepts. |
| Web | ASP.NET MVC 5: one controller for the screen, Razor views (.cshtml), bundles in `BundleConfig`. Do not add Web API, SignalR or OWIN pieces unless the solution already uses them. |
| Front end | The project's own JavaScript library for grids, expand rows, date picker, multi select dropdown, modal, confirmation and messages, server calls and loading state, exactly as existing NSP screens use it. Do not add jQuery plugins, npm packages, React / Vue / Angular, or a new CSS framework. |
| PDF / barcode | The PDF and barcode library the solution already uses. If there is none, stop and ask; do not add a package by yourself. |
| Database | SQL Server. Logic in stored procedures (3.2). |
| Data access | The helper the solution already uses. Always parameters. Command timeout 120 s (submit 300 s). |
| Company code | From the login session (the same claim / session value other NSP screens use). Never from the request. |

### 3.2 Stored procedures

Every procedure takes `@USER_LOGIN VARCHAR(20)` and `@COMPANY_CD VARCHAR(4)` from the session. The ones that write data also check `@COMPANY_CD = '1000'` where 2.1 says TMMIN only, and return an error if not.

The test cases need a fixed date. So every procedure that uses the system date also takes `@SYSTEM_DATE DATETIME = NULL` and uses GETDATE() when it is NULL.

Lists of keys are passed as table-valued parameters, or as a JSON string read with `OPENJSON` if the SQL Server version is 2016 or later. Use whichever the solution already uses.

| Procedure | Input | Output |
|---|---|---|
| SP_XD10_SEARCH | Criteria of 2.4.1, page number, page size | Units of 2.4.2 + total count |
| SP_XD10_EXPAND | Unit key, view ('TMMIN' / 'SUPPLIER') | Rows of 2.4.3 with the key columns needed for ticking (CASE_NO, CUSTOMER_ORDER_NO, the order line key) |
| SP_XD10_HOLD_PART | List of ORDER_DT + SHIPPING_PART_NO, @HOLD BIT (1 hold, 0 un-hold) | Rows changed |
| SP_XD10_HOLD_CASE | List of CASE_NO + CUSTOMER_ORDER_NO, @HOLD BIT | Rows changed |
| SP_XD10_CREATE_ASN_CHECK | List of CASE_NO | OK or message id M12 / M13 / M14 with values; on OK the header, grid and expand data of 2.4.6 |
| SP_XD10_GENERATE_CASE_LABEL | List of CASE_NO | Pairs old CASE_NO → new CASE_NO, or M09 / M17 |
| SP_XD10_SUBMIT_ASN | List of CASE_NO, delivery date, route, rit, @SYSTEM_DATE | OK + ASN_NO + sub manifests, or M07 / M14 with values |
| SP_XD10_CASE_LABEL_DATA | List of CASE_NO | CASE_NO, DOCK_CD for the PDF |

[Re-Map] calls the existing procedure `dbo.SP_XD09_MAPPING_CUSTOMER_ORDER_PO`.

Rules for every procedure that writes:

- `SET XACT_ABORT ON`
- `BEGIN TRAN` / `COMMIT`
- `ROLLBACK` in `CATCH`
- Return `ERROR_MESSAGE()` to C# for the log, never to the browser.

### 3.3 MVC actions

Use one controller for the screen, for example `AsnCrossDockCreationController`.

- GET actions: `Index`, `Search`, `Expand`, `DownloadCaseLabel` (returns the PDF file).
- POST actions: `HoldPart`, `HoldCase`, `ReMap`, `CreateAsn`, `GenerateCaseLabel`, `SubmitAsn`.
- All actions: `[Authorize]` with the role / function check of this menu.
- POST actions: also `[ValidateAntiForgeryToken]`.

JSON responses have this shape:

```json
{ "ok": true, "messageId": "M18", "message": "Data is saved.", "data": { } }
```

On an exception:

- Log it with the solution's logger.
- Return `ok: false` with a general error text.
- Never send SQL or stack text to the browser.

### 3.4 Do not change

- The XD09 procedure (call it only).
- Tables and procedures of other functions, apart from the columns listed in 2.4.4 and 2.4.7.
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

1. An existing NSP screen with search, paged grid, expand rows and a modal, and how it uses the project JS library (function names).
2. How the login user and company code are read on the server.
3. The data access helper and how it calls a stored procedure with a list parameter.
4. The PDF / barcode library, if any.
5. The real definitions of every table in 1.1, including the existing ones: TB_R_DAILY_ORDER_MANIFEST, TB_R_DAILY_ORDER_PART, TB_R_ORDER_ASSIGMENT, TB_R_DRIVER_DATA, TB_M_PART_MASTER, TB_M_H0125_DESTINATION and TB_M_SYSTEM. List all NOT NULL columns without a default.
6. Whether `dbo.SP_XD09_MAPPING_CUSTOMER_ORDER_PO` exists.
7. Whether TB_M_SYSTEM has 'CONVERT_MONTH' rows, and their values.

**Check:** all seven items listed with file names or DDL. Nothing changed yet.

### Step 1: Test data script

Create `XD10_test_data.sql`. It deletes and inserts the data below. Use fixed values; fill other NOT NULL columns found in step 0 with neutral values and list them.

The script must:

1. Delete:
   - the _D and _H rows of part '52119BZV60'
   - the H0253 rows of that part
   - the PRA manifests '3X26W495', '3X26W638', '3X26WA67' and their parts
   - the label rows of owner '5238' / '3'
   - TB_R_DAILY_ORDER_MANIFEST / _PART rows of those manifests
2. Insert the data in the tables below.

**TB_M_PART_CANDIDATE:** PART_NO '52119BZV60', PERIOD '202611', PCS_CASE 2.

**TB_M_SYSTEM:** if missing, insert the 'SUBMIT_ASN_STS' rows (0 Not Yet Ready, 1 Ready, 2 Partial Ready) and 'CONVERT_MONTH' with SYSTEM_CD '11' and SYSTEM_VALUE 'B'.

**TB_M_H0125_DESTINATION** (insert if missing):

- '9790110' TOYOTA MOTOR CORPORATION
- '9104051' TOYOTA MOTOR SALES USA
- '9722D88' TOYOTA MOTOR ASIA PACIFIC

**TB_R_DRIVER_DATA:** RTEGRPCD 'SD03', RUN_SEQ 1.

**TB_R_ORDER_ASSIGMENT:**

- Key: RTEGRPCD 'SD03', RUNSEQ 1, RTEDATE 2026-11-16, RCVCOMPDOCKCD 'E1', SUPPCD '5238', SUPPPLANTCD '3'
- UNLOADSTRDATE 2026-11-16, UNLOADSTRTIME '08:00'
- UNLOADENDDATE 2026-11-16, UNLOADENDTIME '08:30'

**TB_M_PART_MASTER:** PART_NO '52119BZV60', KANBAN_NO 'K521', VALID_FROM 2026-01-01, VALID_TO 9999-12-31.

**TB_R_PRA_DAILY_ORDER_MANIFEST.** All rows have:

- SUPPLIER_CD '0005', SUPPLIER_PLANT 'X', SUB_SUPP_CD '5238', SUB_SUPP_PLANT '3', SUPPLIER_NAME 'SUPPLIER 0005'
- CROSS_DOCK_FLAG 'X', DOCK_CD 'E1', DEPOT_CD 'SP1', ORDER_TYPE '3'
- MANIFEST_LAST_SEQ '00', TOTAL_QTY_DELIVERY 0

| MANIFEST_NO | PO_NO | PO_DT | DELIVERY_DT | TOTAL_QTY | TOTAL_QTY_REMAIN |
|---|---|---|---|---|---|
| 3X26W495 | A7501272 | 2026-11-05 | 2026-11-10 | 12 | 12 |
| 3X26W638 | A7501275 | 2026-11-06 | 2026-11-11 | 6 | 6 |
| 3X26WA67 | A7501286 | 2026-11-11 | 2026-11-16 | 6 | 6 |

**TB_R_PRA_DAILY_ORDER_PART.** All rows have PART_NO '52119BZV60', PART_NAME 'BRACKET', DELIVERY_QTY 0 and QTY_PER_CONTAINER 2.

| MANIFEST_NO | MANIFEST_ITEM | PO_NO | PO_ITEM | ORDER_QTY | REMAIN_QTY |
|---|---|---|---|---|---|
| 3X26W495 | 0001 | A7501272 | 0001 | 12 | 12 |
| 3X26W638 | 0003 | A7501275 | 0003 | 6 | 6 |
| 3X26WA67 | 0003 | A7501286 | 0003 | 6 | 6 |

**TB_R_H0253_ORDER_CONTROL_PRE.** All rows have:

- SHIPPING_PART_NO '52119BZV60', SERIAL_NO '0000001', ORDER_STATUS '7'
- UPD_STATUS NULL

PO_MAPPED_FLAG is 'Y' on the first 8 rows and NULL on the last 2.

| CUSTOMER_CD | CUSTOMER_ORDER_NO | ORDER_DT | ORDER_TIME | DESTINATION_CD | DETAILED_ITEM_NO | ORDER_STATUS_QTY | PO_MAPPED_FLAG |
|---|---|---|---|---|---|---|---|
| 9722D10 | ID1H6062 | 2026-11-11 | 200511 | 9722D88 | 0002 | 2 | Y |
| 9722D10 | ID1H6144 | 2026-11-11 | 200511 | 9722D88 | 0006 | 1 | Y |
| 9722D10 | ID1H6171 | 2026-11-11 | 200511 | 9722D88 | 0010 | 3 | Y |
| 9718210 | OS633334 | 2026-11-11 | 200511 | 9104051 | 0005 | 1 | Y |
| 9718210 | OS633359 | 2026-11-11 | 200511 | 9104051 | 0094 | 5 | Y |
| 9718210 | S1036022 | 2026-11-11 | 200511 | 9790110 | 0001 | 4 | Y |
| 9718210 | S1036023 | 2026-11-11 | 200511 | 9790110 | 0001 | 2 | Y |
| 9718210 | OS633334 | 2026-11-10 | 200409 | 9104051 | 0094 | 6 | Y |
| 9718210 | S1036021 | 2026-11-10 | 200409 | 9790110 | 0001 | 2 | NULL |
| 9718210 | S1036022 | 2026-11-10 | 200409 | 9790110 | 0001 | 4 | NULL |

**TB_R_CASE_LABEL_LAST_SEQ:**

- 12 rows, all with SUPPLIER_CD '5238', SUPPLIER_PLANT '3', INITIAL_PALETIZE_CD 'X', USED_FLAG NULL, ASN_LAST_SEQ NULL
- CASE_LABEL_LAST_SEQ: '2N', 'B9', 'DZ', 'EA', 'EB', 'EJ', 'EP', 'ET', 'EU', 'EY', 'F2', 'F4'

**TB_R_INSTRUCTION_H.** Both rows have SHIPPING_PART_NO '52119BZV60', SUPPLIER_CD '0005', SUPPLIER_PLANT 'X', SUB_SUPP_CD '5238', SUB_SUPP_PLANT '3', SUB_ROUTE_CD 'SD03', SUB_ROUTE_SEQ '1', HOLD_STS NULL, ALREADY_SUBMIT_STS NULL, CREATED_BY 'Ali R', CREATED_DT 2026-11-12.

| ORDER_DT | ORDER_STATUS_QTY | CASE | DELIVERY_DATE | SUBMIT_ASN_STS |
|---|---|---|---|---|
| 2026-11-11 | 18 | 9 | 2026-11-10 | 1 |
| 2026-11-10 | 12 | 6 | 2026-11-16 | 2 |

**TB_R_INSTRUCTION_D.** All rows have:

- SHIPPING_PART_NO '52119BZV60', SUPPLIER_CD '0005', SUPPLIER_PLANT 'X', SUB_SUPP_CD '5238', SUB_SUPP_PLANT '3'
- SERIAL_NO '0000001', ORDER_STATUS_QTY 1
- HOLD_STS, ALREADY_SUBMIT_STS, ASN_NO and SUB_MANIFEST_NO NULL
- CREATED_BY 'Ali R'
- The two FK columns: CUSTOMER_CD and ORDER_TIME of the H0253 row

Rows with a PO have PO_QTY 1, REMAINING_QTY 0, PO_STS '1'. Rows with "-" have PO_NO, PO_ITEM, MANIFEST_NO, MANIFEST_ITEM and CASE_NO NULL, PO_QTY 0, REMAINING_QTY 1, PO_STS '0'.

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

**Check:**

- The script runs twice without error.
- Counts: _H 2, _D 30 (24 with PO), H0253 10, labels 12, PRA manifests 3, PRA parts 3.

### Step 2: Search and grid

**Check (procedure, then screen):**

| Case | Login | Criteria | Expected |
|---|---|---|---|
| S1 | TMMIN (1000) | Delivery Date 2026-11-16 | 1 unit: 2026-11-10, 0005-X, 5238-3, 52119BZV60, Case QTY 6, Readiness 3, '2 - Partial Ready', Hold '2 - No' |
| S2 | TMMIN | Delivery Date 2026-11-10 | 1 unit: 2026-11-11, Case QTY 9, Readiness 9, '1 - Ready', '2 - No' |
| S3 | Supplier 5238 | Delivery Date 2026-11-16 | Same as S1 (sub supplier) |
| S4 | Supplier 0005 | Delivery Date 2026-11-16 | Same as S1 (supplier) |
| S5 | Supplier 5011 | Delivery Date 2026-11-16 | No data: M11 |
| S6 | TMMIN | Delivery Date 2026-11-16, Submit ASN Status '1 - Ready' only | No data: M11 |
| S7 | TMMIN | Delivery Date 2026-11-16, Route 'D0' | 1 unit (contains) |
| S8 | Supplier 5238 | Any | Hold / Un-Hold / Re-Map buttons are not on the page |

### Step 3: Expand view

**Check, TMMIN view of unit 2026-11-10 (6 rows, in this order):**

| Case No | QTY | Remaining QTY | Destination | Customer Order No | Order QTY | PO No | PO Status | Hold Status |
|---|---|---|---|---|---|---|---|---|
| 52383XEY | 2 | 0 | 9104051 - TOYOTA MOTOR SALES USA | OS633334 | 2 | A7501286 | Ready | 2 - No |
| 52383XF2 | 2 | 0 | 9104051 - TOYOTA MOTOR SALES USA | OS633334 | 2 | A7501286 | Ready | 2 - No |
| 52383XF4 | 2 | 0 | 9104051 - TOYOTA MOTOR SALES USA | OS633334 | 2 | A7501286 | Ready | 2 - No |
| (blank) | 0 | 2 | 9790110 - TOYOTA MOTOR CORPORATION | S1036021 | 2 | (blank) | Not Ready | 2 - No |
| (blank) | 0 | 2 | 9790110 - TOYOTA MOTOR CORPORATION | S1036022 | 2 | (blank) | Not Ready | 2 - No |
| (blank) | 0 | 2 | 9790110 - TOYOTA MOTOR CORPORATION | S1036022 | 2 | (blank) | Not Ready | 2 - No |

**Check, TMMIN view of unit 2026-11-11.** It has 11 rows, in this order:

| Case No | Customer Order No | QTY |
|---|---|---|
| 52383X2N | ID1H6062 | 2 |
| 52383XB9 | ID1H6144 | 1 |
| 52383XB9 | ID1H6171 | 1 |
| 52383XDZ | ID1H6171 | 2 |
| 52383XEA | OS633334 | 1 |
| 52383XEA | OS633359 | 1 |
| 52383XEB | OS633359 | 2 |
| 52383XEJ | OS633359 | 2 |
| 52383XEP | S1036022 | 2 |
| 52383XET | S1036022 | 2 |
| 52383XEU | S1036023 | 2 |

**Check, supplier view (login 5238):**

- Unit 2026-11-10: 3 rows. Each case 52383XEY, 52383XF2 and 52383XF4 has QTY 2, Remaining 0, PO A7501286, Ready.
- Unit 2026-11-11: 9 rows, one per case. 52383XB9 and 52383XEA have QTY 2.

### Step 4: Hold, un-hold, re-map

Run on fresh test data, in order.

| Case | Action | Expected |
|---|---|---|
| H1 | Supplier 5238 calls the HoldCase action directly | Refused (not TMMIN); nothing changed |
| H2 | TMMIN ticks expand row 52383XEA / OS633334 of unit 2026-11-11 and clicks [Hold Case], Yes | Message M04, then M18. Exactly 1 _D row changes: 2026-11-11 OS633334 0005 SEQ 0001 gets HOLD_STS '1'. TMMIN expand: that row Hold '1 - Yes', row 52383XEA / OS633359 '2 - No'. Supplier expand: 52383XEA QTY 1. Grid Readiness stays 9 (A4). |
| H3 | TMMIN clicks [Hold Case] with nothing ticked | M01 |
| H4 | TMMIN ticks unit 2026-11-11 and clicks [Hold Part], Yes | _H 2026-11-11 HOLD_STS '1'; grid Hold '1 - Yes' for TMMIN and supplier |
| H5 | Supplier 5238 ticks case 52383X2N of unit 2026-11-11 and clicks [Create ASN] | M12 "Part No 52119BZV60 Order Date 2026-11-11 is on hold. Please select other records." |
| H6 | TMMIN [Un-Hold Part] on unit 2026-11-11 | HOLD_STS NULL; H5 now opens the Create ASN screen |
| H7 | TMMIN [Re-Map], Yes | XD09 runs. Its log shows 4.b "Data PO Supplier not exist", because every PO line is fully used. The held row of H2 is unchanged. |
| H8 | TMMIN [Un-Hold Case] on 52383XEA / OS633334 | That row HOLD_STS NULL |

### Step 5: Create ASN, labels, submit

Run on fresh test data. Use `@SYSTEM_DATE = 2026-11-15 10:00:00` for every procedure call, or run the tests on that date.

| Case | Action | Expected |
|---|---|---|
| C1 | Supplier 5238 ticks 52383X2N (unit 2026-11-11) and 52383XEY (unit 2026-11-10), [Create ASN] | Both units are 0005-X / 5238-3, SD03 / 1, so the Create ASN screen opens: Supplier 0005-X, Sub Supplier 5238-3, Delivery Date 2026-11-10 (first unit), Rit 1, Route SD03, Delivery QTY 4, Case QTY 2 |
| C2 | Supplier 5238 ticks only (blank) rows | M01 (rows without CASE_NO cannot be ticked for Create ASN) |
| C3 | Supplier 5238 ticks 52383XEY, 52383XF2, 52383XF4 of unit 2026-11-10, [Create ASN], Yes | Header: Delivery Date 2026-11-16, Rit 1, Route SD03, Delivery QTY 6, Case QTY 3. Grid: 52383XEY 2, 52383XF2 2, 52383XF4 2. Expand of each: A7501286 / 3X26WA67 / 0003 / 2. |
| C4 | On C3, set label 'EY' to USED_FLAG '1', ASN_LAST_SEQ '5238301B26001' in SQL, then [Submit ASN] | M07 "Case Label 52383XEY still used on ASN No 5238301B26001. Please Generate New Case Label!"; nothing saved |
| C5 | On C4, [Generate Case Label] | M09; nothing changed (no free label: all 12 are on _D rows) |
| C6 | Insert a free label 'F5' (owner 5238 / 3 / X) in SQL, [Generate Case Label] | M10. The 2 _D rows of 52383XEY now have CASE_NO 52383XF5. The screen shows 52383XF5 instead of 52383XEY. |
| C7 | On C6, [Submit ASN], Yes | See the expected result below |
| C8 | Back on the Part List, TMMIN, Delivery Date 2026-11-16 | Unit 2026-11-10 still listed (S1036021 / S1036022 not submitted): Case QTY 6, Readiness 0, '2 - Partial Ready'. TMMIN expand shows only the 3 blank rows. |
| C9 | TMMIN [Re-Map] | XD09 ends with 4.b. The open qty of A7501286 is 0 (REMAIN_QTY 0 − not-submitted PO_QTY 0). |

Expected result of C7. ASN_NO = '5238315B26001' ('5238' + '3' + '15' + 'B' + '26' + '001').

TB_R_DAILY_ORDER_MANIFEST (1 row):

| Column | Value |
|---|---|
| SUB_MANIFEST_NO | 3X26WA6701 |
| MANIFEST_NO | 3X26WA67 |
| ASN_NO / INVOICE_NO | 5238315B26001 |
| PO_NO | A7501286 |
| SUPPLIER_CD / SUPPLIER_PLANT / SUB_SUPP_CD / SUB_SUPP_PLANT | 0005 / X / 5238 / 3 |
| TOTAL_ITEM | 3 |
| TOTAL_QTY | 6 |
| DELIVERY_DT_ORI | 2026-11-16 |
| DELIVERY_DT_ADJUST / SHIPPING_DT / SUB_ROUTE_DT | 2026-11-16 |
| SUB_ROUTE_CD / SUB_ROUTE_SEQ | SD03 / 1 |
| FST_X_DOCK_ARRIVAL_DT / FST_X_DOCK_DEPART_DT | 2026-11-16 08:00 / 2026-11-16 08:30 |
| FTP_FLAG / STATUS / SEND_ASN_FLAG | 0 / 0 / M |
| MANIFEST_LAST_SEQ | 01 |
| CASE_DELIVERED / ITEM_DELIVERED / QTY_DELIVERED | 3 / 3 / 6 |

TB_R_DAILY_ORDER_PART (3 rows):

- All rows have SUB_MANIFEST_NO 3X26WA6701, MANIFEST_NO 3X26WA67, MANIFEST_ITEM 0003, PO_NO A7501286, PO_ITEM 0003.
- All rows have PO_QTY 6, DELIVERY_QTY 2, KANBAN_NO K521, PART_BARCODE 3X26WA670003, RECEIVE_PLANT_NAME SUNTER 1, STATUS 0.

| SUB_MANIFEST_ITEM | CASE_NO |
|---|---|
| 0001 | 52383XF2 |
| 0002 | 52383XF4 |
| 0003 | 52383XF5 |

Updates:

| Table | Expected |
|---|---|
| TB_R_PRA_DAILY_ORDER_PART 3X26WA67 / 0003 | DELIVERY_QTY 6, REMAIN_QTY 0 |
| TB_R_PRA_DAILY_ORDER_MANIFEST 3X26WA67 | TOTAL_QTY_DELIVERY 6, TOTAL_QTY_REMAIN 0 |
| TB_R_CASE_LABEL_LAST_SEQ | F2, F4, F5 have USED_FLAG '1' and ASN_LAST_SEQ 5238315B26001. EY stays as set in C4. |
| TB_R_INSTRUCTION_D | The 6 rows of OS633334 (2026-11-10) have ALREADY_SUBMIT_STS '1', ASN_NO 5238315B26001, SUB_MANIFEST_NO 3X26WA6701 |
| TB_R_H0253_ORDER_CONTROL_PRE | 2026-11-10 OS633334 0094: PO_MAPPED_FLAG '1' |
| TB_R_INSTRUCTION_H | Unchanged |
| Screen | M15 "ASN 5238315B26001 is submitted." |

**Second ASN on the same PO line (D4):**

| Case | Action | Expected |
|---|---|---|
| C10 | Fresh test data. Supplier 5238 submits case 52383X2N (unit 2026-11-11) | ASN 5238315B26001, SUB_MANIFEST_NO 3X26W49501. PRA part 3X26W495 / 0001: DELIVERY_QTY 2, REMAIN_QTY 10. PRA manifest 3X26W495: TOTAL_QTY_DELIVERY 2, TOTAL_QTY_REMAIN 10. |
| C11 | Then supplier 5238 submits case 52383XB9 | ASN 5238315B26002, SUB_MANIFEST_NO 3X26W49502 (MANIFEST_LAST_SEQ 02). PRA part: DELIVERY_QTY 4, REMAIN_QTY 8. Manifest: TOTAL_QTY_DELIVERY 4, TOTAL_QTY_REMAIN 8. |
| C12 | Two sessions submit different cases of the same manifest at the same time | Both succeed with different ASN_NO and SUB_MANIFEST_NO (A15) |
| C13 | Session 1 opens Create ASN with 52383XEP; TMMIN then holds 52383XEP / S1036022; session 1 clicks [Submit ASN], Yes | M14; nothing saved (A14) |

**Check:** a table of C1 to C13 with expected and actual values, all equal.

### Step 6: Download case label

**Check:** on the C3 screen, [Download Case Label] returns one PDF with 3 labels (52383XEY, 52383XF2, 52383XF4), each with the content of A16. A barcode scanner, or a barcode reader library in a test, reads the CASE_NO back.

### Step 7: Browser checks

**Check:**

1. All cases of steps 2 to 6 work from the screen (not only from SQL).
2. A double click on any write button sends one request.
3. The browser console has no errors.
4. Supplier users never see Hold / Un-Hold / Re-Map.
5. A direct POST of a TMMIN action by a supplier user is refused.
6. It works in every browser the users have (including Edge IE mode if the solution supports it).

### Step 8: Final report

Hand over:

- The procedure scripts and the test data script.
- The reports of steps 0 to 7.
- The list of assumptions A1 to A18 marked "built as written" (or the difference).
