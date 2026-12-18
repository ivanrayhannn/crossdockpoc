# XD11 Change Order Number business logic: standalone test checklist

Version: 18-Dec-2026.
Derived from: DR `XD11_UISS_Screen_ChangeOrderNumber` (UISS-Screen, version 0.1, created and updated 2026-11-20), sheets Gen_Desc, Screen_Layout, Item_Desc, Operation_Desc, Display_Message, Data_Map, DS, DB and TB_M_SYSTEM; checked against the web prototype and the final ERD. You do not need to open any of them: every term, decision, rule, data row, formula, message and expected result needed for the tests is written in this document. A reference such as `Operation_Desc:Y21-AR23` only names the place in the DR a rule came from (sheet:cells), for the analyst.

## Contents

- Part 0. How to use, glossary, status values
- Part A. Decisions and assumptions (D1-D4, A1-A19)
- Part 1. Business rules (BR-11-01 to BR-11-33)
- Part K. Calculation rules with worked examples (K1-K6)
- Part T. Test data (prerequisite)
- Part 2. Messages (M01-M05)
- Part 3. Test cases: Search and grid (S), Expand (E), Change Order No (C), Download (L)
- Part 4. Open items

---

## Part 0. How to use this checklist

### 0.1 Purpose

A summary of the business rules of XD11 (screen Change Order Number) and a list of test cases for manual testing by a business tester or another AI model.

XD11 is used by the TMMIN D/S team after an ASN was submitted. When GTOPAS cancels a customer order whose pieces are already in a submitted ASN, the pieces cannot be taken out of the ASN. XD11 records, on those submitted pieces, which other customer order line (a held one) replaces the cancelled one. It only writes the "replacement" columns and a flag; it does not change the ASN, the PO or any hold.

### 0.2 How to fill it in

1. Before each test case, load the data named in its **Start data** column (Part T), or keep the state left by the test case it names ("state after C5").
2. Run the **Steps**. Write what you see in **Actual**.
3. Write `Pass` or `Fail` in **Pass/Fail** and tick the case ID in the **Progress** list under the table.
4. An expected result with no mark comes from the DR (its sample screens in sheet DS, its messages or its rules). An expected result marked *(computed)* was calculated in this document with the rules of Part K from the data of Part T. An expected result marked *(from rule)* has no value in the source: judge it against the rule named in **Rule ref**.
5. Do not mark the items of Part 4 (Open items) as pass or fail.

### 0.3 Reading conventions

- "NULL" or "empty" = no value in the column. "(blank)" = an empty cell on screen.
- Dates are `YYYY-MM-DD`.
- **A** = table TB_R_INSTRUCTION_D (instruction piece rows). **B** = table TB_R_H0253_ORDER_CONTROL_PRE (customer order lines). The DR uses these two aliases in every query.
- Grid rows of the Part T data are called **G1** to **G4**, candidate order lines **R1** to **R3** (Part T).
- Rule IDs: `BR-11-nn` (Part 1), `D1`... and `A1`... (Part A), `K1`... (Part K), `M01`... (Part 2). Test case IDs: `S` search and grid, `E` expand, `C` change, `L` download.

### 0.4 Glossary

| Term | Meaning |
|---|---|
| NSP | The TMMIN system the function runs in (SQL Server database + .NET MVC web application). |
| TMMIN / D/S team | The company that receives the parts and ships them to overseas customers; the D/S team runs XD11. |
| GTOPAS | The system that holds the overseas customer orders. Its order lines are copied into B. |
| XD08 / XD09 / XD10 / XD11 | Function IDs. XD08 fills the order lines; XD09 maps customer orders to POs (run by button [Re-Map]); XD10 is the screen ASN Cross Dock Creation (Hold Case, Create ASN, Submit ASN); XD11 is this screen. |
| DR | Design Requirement: the analyst's Excel specification of XD11. Named only to show where a rule came from. |
| Order line | One row of B: one customer order line from GTOPAS. Key columns used by XD11: ORDER_DT, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO (plus CUSTOMER_CD and ORDER_TIME, which are the same for all rows of the test data). ORDER_STATUS_QTY = ordered pieces. |
| Piece row | One row of A. XD09 writes one row per piece (ORDER_STATUS_QTY 1) of an order line, numbered by SEQ_NO. Each row carries the PO No, the case label (CASE_NO) and, after submit, the ASN No. |
| Cancelled order line | A B row with UPD_STATUS `'2'` (cancelled in GTOPAS). |
| Submitted | An A row with ALREADY_SUBMIT_STS `'1'`: it was put into an ASN by XD10 [Submit ASN]; its ASN_NO is filled. |
| Held | An A row with HOLD_STS `'1'`, set by XD10 [Hold Case] (D1). |
| Grid row | One row of the XD11 result grid: the submitted A rows of one cancelled order line in one ASN and one PO. The case labels of those rows are shown stacked in one cell (A6, K1). |
| Candidate | One B row shown in the Expand view: an order line received in GTOPAS (ORDER_STATUS `'6'` or UPD_STATUS `'6'`) whose A rows are held. The user picks one as the replacement order (K5). |
| Replacement | The six columns of A that store the picked candidate: ORDER_DT_REPLACEMENT, CUSTOMER_ORDER_NO_REPLACEMENT, DESTINATION_CD_REPLACEMENT, DETAILED_ITEM_NO_REPLACEMENT, SERIAL_NO_REPLACEMENT, ORDER_STATUS_QTY_REPLACEMENT. |
| CANCEL_MAPPED_FLAG | Flag on A and on B. On A: `'1'` = this piece already has a replacement. On B: `'1'` = this cancelled order line was already used in a change (D2). |
| Expand | Button [Expand] on a grid row; opens the candidate list with button [Change Order No] under it. |
| Re-Map | XD10 button that runs XD09. Releasing holds and mapping the held orders again is done there, not in XD11 (D3). |

### 0.5 Status values

| Table.column | Value | Meaning / display |
|---|---|---|
| A.ALREADY_SUBMIT_STS | `'1'` / NULL | Submitted / not submitted. Only `'1'` rows are searched. |
| A.HOLD_STS | `'1'` / NULL | Held / not held (D1). Only order lines with held A rows are candidates. XD11 never changes it (D3). |
| A.CANCEL_MAPPED_FLAG | `'1'` | Grid Status `Already Change` (TB_M_SYSTEM type CANCEL_MAPPED_FLAG, code 1). Written by [Change Order No]. |
| A.CANCEL_MAPPED_FLAG | `'0'` or NULL | Grid Status `Not yet Change` (TB_M_SYSTEM code 0; NULL shown the same, A14). |
| B.UPD_STATUS | `'2'` | Order line cancelled in GTOPAS: its submitted pieces are shown in the grid. |
| B.ORDER_STATUS / B.UPD_STATUS | `'6'` | Order line received in GTOPAS: may be a candidate (with held A rows). |
| B.CANCEL_MAPPED_FLAG | `'1'` / NULL | Cancelled order line already used in a change / not used. Written `'1'` by [Change Order No] on the cancelled (old) line (D2). |

---

## Part A. Decisions and assumptions

Decisions (D) were confirmed by the user. Assumptions (A) are the analyst's best reading of the DR. Both are the expected behaviour for testing.

### A.1 Decisions

| ID | Subject | Text |
|---|---|---|
| D1 | Hold value | A held piece has A.HOLD_STS `'1'` (as written in the DR, `Operation_Desc:AC34`), not `'Y'`. XD10 [Hold Case] writes `'1'`. The Expand candidate list reads `'1'`. |
| D2 | "Already Use" check | The check B.CANCEL_MAPPED_FLAG = `'1'` is done on the B row of the **old (cancelled)** customer order line of the ticked grid row, not on the candidate. The same B row is the one [Change Order No] sets to `'1'` (Data_Map keys CF30-CF35). |
| D3 | Hold after a change | XD11 does not change HOLD_STS (of any A row). The hold of the candidate's pieces and their new mapping are handled by XD09 Re-Map (run from XD10). XD11 also does not change the original order columns, the PO, the case label or the ASN of any row. |
| D4 | Candidate filter | The Expand list is not filtered by the part, ASN, PO or order line of the expanded grid row. It shows every order line that meets the DR condition (K5). Whether a candidate fits is checked only by the quantity check at [Change Order No] (K2). |

### A.2 Assumptions

| ID | Subject | Text |
|---|---|---|
| A1 | CANCEL_MAPPED_FLAG columns | CANCEL_MAPPED_FLAG VARCHAR(1) exists on A and on B, as the DR says (DB sheet G50, Data_Map AO19 and AO30, Item_Desc AB33). The final ERD does not have this column on either table yet (gap, Part 4 item 1). |
| A2 | Swapped cells in the DR | The DR swaps two pairs of values; this document follows the column names. Data_Map AZ20-AZ21 (and AZ31-AZ32): the change date column gets the **system date** and the change user column gets the **login user**. Item_Desc AB34-AB37: Created By = CREATE_BY (user), Created Date = CREATE_DT, Changed By = UPDATE_BY (user), Changed Date = UPDATE_DT. |
| A3 | Audit column names | The DR names the audit columns CREATE_BY / CREATE_DT / UPDATE_BY / UPDATE_DT; the final ERD names them CREATED_BY / CREATED_DT / CHANGED_BY / CHANGED_DT on A and CREATE_BY / CREATE_DT / CHANGED_BY / CHANGED_DT on B. Tests check the "changed by" and "changed date" columns, whatever their final name. |
| A4 | Column name typo | The Expand condition "B.UPDATE_STS = '6'" (`Operation_Desc:AC33`) means B.UPD_STATUS (no column UPDATE_STS exists). |
| A5 | Join of A and B | A and B are joined on the order line key: ORDER_DT, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO, CUSTOMER_CD, ORDER_TIME. |
| A6 | Grid row | One grid row per ASN_NO + PO_NO + SHIPPING_PART_NO + cancelled order line. The case labels of its A rows are listed in one cell (as DS rows 38-44). Order Qty (Cancel) = SUM(A.ORDER_STATUS_QTY) of its rows; Case QTY = SUM(A.PO_QTY) of its rows (K1). |
| A7 | ASN No search | ASN No is optional free text, matched with LIKE `'%value%'` (Item_Desc BZ11, Operation_Desc AL14 "Freetext with Like"; the "=" in Operation_Desc AP23 is read as this LIKE). Blank = all submitted pieces of cancelled order lines. |
| A8 | Selection for [Change Order No] | The user ticks one or more grid rows (check box of the grid) and exactly one candidate (check box of the Expand list; ticking another candidate unticks the first). M01 is shown when no grid row or no candidate is ticked. |
| A9 | Quantity check scope | SUM(A.ORDER_STATUS_QTY) covers all A rows of all ticked grid rows; it is compared with B.ORDER_STATUS_QTY of the ticked candidate (K2). |
| A10 | Validation order and message values | Checks run in the DR order: no selection (M01), Already Replacement (M02), Already Use (M03), quantity (M04). Each check looks at all ticked grid rows before the next check starts. When several rows fail one check, the message names the first failing row in grid order. |
| A11 | All or nothing | When any check fails, nothing is written. A successful change writes all its rows in one transaction. |
| A12 | Rows updated | A: every A row of every ticked grid row (Data_Map keys CF13-CF21: ASN_NO, CASE_NO, PO_NO, SHIPPING_PART_NO, ORDER_DT, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO, taken for every case of the row). B: the B row of each cancelled (old) order line of the ticked rows (keys CF30-CF35). The candidate's B row and A rows are not changed. |
| A13 | Expand list | One list row per candidate B row (no duplicates when it has several held A rows). Column "Customer Order" shows B.CUSTOMER_ORDER_NO (Item_Desc AB42 names CUSTOMER_CD, but the DS shows order numbers such as S1036097). The DR gives no sort order for the list; the order is not tested. |
| A14 | NULL flag | A row with CANCEL_MAPPED_FLAG NULL shows Status `Not yet Change`, the same as `'0'`. The test data starts with NULL. |
| A15 | After a successful change | The DR has no confirmation and no success message. After success the grid is shown again with the same criteria: the changed rows show the replacement values, Status `Already Change`, Changed By = login user, Changed Date = system date (DS rows 95-103, figure "Already change order no"). Ticks are cleared. |
| A16 | [Clear] | Empties the grid and the ASN No field and returns to initial mode. (Operation_Desc Y64 says "click button search"; read as [Clear].) |
| A17 | [Download] | Excel file with the grid columns 3-24 (ASN No to Changed Date, Part 1 BR-11-12) of the current search: only the ticked rows when at least one is ticked, else all rows of the search. File name and sheet name are not defined. |
| A18 | Expand without candidate | When no order line meets K5, the Expand list shows M05 (the DR says "data no found" without a text; the screen's no-data text is used). |
| A19 | Piece rows | A has one row per piece (ORDER_STATUS_QTY 1, PO_QTY 1 for a piece with PO), as XD09 writes it. The DS shows only the totals per grid row; the split of pieces over cases in Part T is a tester choice and does not change any expected value except the stacked case list. |

---

## Part 1. Business rules

### 1.1 Screen modes and buttons

| ID | Rule | Ref |
|---|---|---|
| BR-11-01 | The screen opens from the side bar menu "Change Order Number" in initial mode: search field ASN No enabled and empty; grid header shown with no row. | Gen_Desc AY13-BX14; Operation_Desc X10 |
| BR-11-02 | Header buttons by mode: initial mode: [Download] disabled, [Search] enabled, [Clear] disabled. Search with no data: same as initial. Search with data: all three enabled. | Gen_Desc AW24-BG29 |
| BR-11-03 | Button [Change Order No] (under the Expand list) is enabled only in mode "search with data". | Gen_Desc AW30-AY36 |
| BR-11-04 | Paging buttons (First / Prev / Next / Last / Go): with total rows <= page size, all disabled. With more rows: first page: First and Prev disabled, Next, Last, Go enabled; middle page: all enabled; last page: Next and Last disabled, First, Prev, Go enabled. All disabled when the grid has no row. | Gen_Desc AX41-AX54 |

### 1.2 Search and grid

| ID | Rule | Ref |
|---|---|---|
| BR-11-05 | Search criterion: ASN No, free text, LIKE `'%value%'`; optional. | Item_Desc BZ11; Operation_Desc X14; A7 |
| BR-11-06 | [Search] reads A joined to B with: A.ALREADY_SUBMIT_STS = `'1'` AND B.UPD_STATUS = `'2'` AND A.ASN_NO LIKE the criterion. | Operation_Desc Y19-AR23; A5 |
| BR-11-07 | A submitted piece whose order line is not cancelled is not shown. A piece of a cancelled order line that is not submitted is not shown. | BR-11-06 |
| BR-11-08 | Rows are grouped into grid rows (one per ASN + PO + part + cancelled order line, cases stacked). | A6; K1 |
| BR-11-09 | Grid order: Order Date (Cancel) ascending. The order of rows with the same date is not defined. | Gen_Desc E17-T17 |
| BR-11-10 | No row found: message M05 and the grid header with no row (mode "search with no data"). | DS C16; Operation_Desc Y27 |
| BR-11-11 | Each grid row has a check box and an [Expand] action. | Item_Desc B14-B15 |
| BR-11-12 | Grid columns (3-24): ASN No (A.ASN_NO), PO No (A.PO_NO), Part No (A.SHIPPING_PART_NO), Case No (A.CASE_NO), Case QTY (A.PO_QTY, K1), Order Date (Cancel) (A.ORDER_DT), Customer Order (Cancel) (A.CUSTOMER_ORDER_NO), Destination (Cancel) (A.DESTINATION_CD), Detail Item No (Cancel) (A.DETAILED_ITEM_NO), Serial Card No (Cancel) (A.SERIAL_NO), Order Qty (Cancel) (A.ORDER_STATUS_QTY, K1), the six Replacement columns (Order Date, Customer Order, Destination, Detail Item No, Serial Card No, Order Qty), Status (A.CANCEL_MAPPED_FLAG, K6), Created By, Created Date, Changed By, Changed Date. | Item_Desc B16-B37; A2 |
| BR-11-13 | Replacement columns are blank until a change is made. | DS rows 38-44 |
| BR-11-14 | Status: `'1'` shows `Already Change`; `'0'` or NULL shows `Not yet Change`. | TB_M_SYSTEM; A14; K6 |

### 1.3 Expand

| ID | Rule | Ref |
|---|---|---|
| BR-11-15 | [Expand] on a grid row shows the candidate list: B rows with (B.ORDER_STATUS = `'6'` OR B.UPD_STATUS = `'6'`) that have at least one A row with HOLD_STS = `'1'`. | Operation_Desc Y29-AC34; D1; A4; K5 |
| BR-11-16 | The list is the same for every grid row: not filtered by part, ASN, PO or order line of the expanded row. | D4 |
| BR-11-17 | List columns: check box, Order Date (B.ORDER_DT), Customer Order (B.CUSTOMER_ORDER_NO), Destination (B.DESTINATION_CD), Detail Item No (B.DETAILED_ITEM_NO), Serial Card No (B.SERIAL_NO), Order Qty (B.ORDER_STATUS_QTY). | Item_Desc B40-B46; A13 |
| BR-11-18 | No candidate found: the list shows M05. | Operation_Desc Y38; A18 |

### 1.4 Change Order No

Checks run in this order; the first failing check shows its message and stops; nothing is written (A10, A11).

| ID | Rule | Ref |
|---|---|---|
| BR-11-19 | Check a. No grid row ticked or no candidate ticked: M01. | Operation_Desc Y40; A8 |
| BR-11-20 | Check c. Any A row of the ticked grid rows has CANCEL_MAPPED_FLAG `'1'`: M02 with {0} = its CUSTOMER_ORDER_NO_REPLACEMENT and {1} = its DESTINATION_CD_REPLACEMENT. | Operation_Desc U48-AB50 |
| BR-11-21 | Check d. The B row of the cancelled (old) order line of any ticked grid row has CANCEL_MAPPED_FLAG `'1'`: M03 with {0} = the old CUSTOMER_ORDER_NO and {1} = the old DESTINATION_CD. | Operation_Desc U52-AB54; D2 |
| BR-11-22 | Check e. SUM(A.ORDER_STATUS_QTY) of all A rows of the ticked grid rows <> B.ORDER_STATUS_QTY of the ticked candidate: M04. | Operation_Desc U56-Y57; A9; K2 |
| BR-11-23 | All checks pass: update every A row of the ticked grid rows (A12) with the values of K4: the six Replacement columns from the candidate, CANCEL_MAPPED_FLAG `'1'`, changed date = system date, changed by = login user. | Data_Map B13-CQ21; A2; K4 |
| BR-11-24 | And update the B row of each cancelled (old) order line: CANCEL_MAPPED_FLAG `'1'`, changed date = system date, changed by = login user. | Data_Map AM27-CQ35; D2; A2 |
| BR-11-25 | Not changed by XD11: A.HOLD_STS (any row), A.ALREADY_SUBMIT_STS, A.ASN_NO, A.PO_NO, A.CASE_NO, the original order columns of A (ORDER_DT, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO, ORDER_STATUS_QTY), the candidate's B row and A rows, B.UPD_STATUS. | D3; A12 |
| BR-11-26 | Replacement Order Qty written on each A row = B.ORDER_STATUS_QTY of the candidate (the total of the candidate line, not a per-piece value). | Data_Map A.6; K4 |
| BR-11-27 | A grid row can be changed only once: a second change of the same row stops at check c (M02). | BR-11-20 |
| BR-11-28 | After success the grid is shown again (A15). No confirmation or success message. | A15 |

### 1.5 Clear and Download

| ID | Rule | Ref |
|---|---|---|
| BR-11-29 | [Clear] empties the grid and the ASN No field and returns to initial mode. | Operation_Desc B64-Y64; A16 |
| BR-11-30 | [Download] creates an Excel file of the current search result. | Operation_Desc Y66 |
| BR-11-31 | With at least one grid row ticked: only the ticked rows. With no tick: all rows of the search. | Operation_Desc Y67; A17 |
| BR-11-32 | File columns = grid columns 3-24 (BR-11-12) with the same values as the grid. | A17 |
| BR-11-33 | [Download] is disabled in initial mode and after a search with no data. | BR-11-02 |

---

## Part K. Calculation rules with worked examples

All examples use the data of Part T.

### K1. Grid row values (A6, A19)

```
Grid row  = A rows with the same ASN_NO + PO_NO + SHIPPING_PART_NO + cancelled order line
Case No   = distinct CASE_NO of those rows, listed in one cell
Case QTY  = SUM(A.PO_QTY) of those rows
Order Qty (Cancel) = SUM(A.ORDER_STATUS_QTY) of those rows
```

| Grid row | A rows (Part T, T3) | Case No | Case QTY | Order Qty (Cancel) |
|---|---|---|---|---|
| G1 S1036022 | #1-#4 | 50111X2N, 50111XB9 | 4 *(computed)* | 4 |
| G2 S1036023 | #5-#8 | 50111XDZ, 50111XEA | 4 *(computed)* | 4 |
| G3 ID1H6144 | #9 | 50111XEB | 1 *(computed)* | 1 |
| G4 ID1H6171 | #10-#12 | 50111XEB, 50111XEJ | 3 *(computed)* | 3 |

Order Qty (Cancel) and the case lists are the DS values; Case QTY is not in the DS sample screens and is computed.

### K2. Quantity check (BR-11-22, A9)

```
Pass when  SUM(A.ORDER_STATUS_QTY of all A rows of all ticked grid rows)  =  B.ORDER_STATUS_QTY of the ticked candidate
Else M04
```

| Ticked grid rows | Sum | Candidate | Candidate qty | Result |
|---|---|---|---|---|
| G1 | 4 | R1 S1036097 | 4 | pass (DS rows 97: change done) |
| G1 | 4 | R2 S1036098 | 2 | M04 *(computed)* |
| G1 | 4 | R3 S1036026 | 8 | M04 *(computed)* |
| G1 + G2 | 4 + 4 = 8 | R3 S1036026 | 8 | pass *(computed)* |
| G3 + G4 | 1 + 3 = 4 | R1 S1036097 | 4 | pass *(computed)* |
| G3 | 1 | R2 S1036098 | 2 | M04 *(computed)* |

### K3. Order of the checks (A10)

```
1. no grid row ticked OR no candidate ticked            -> M01, stop
2. any ticked A row has CANCEL_MAPPED_FLAG '1'           -> M02 (replacement order / destination of that row), stop
3. any old B line of the ticked rows has the flag '1'    -> M03 (old order / destination of that line), stop
4. sum check of K2 fails                                 -> M04, stop
5. write K4 (all rows in one transaction)
```

Example: after G1 was changed to S1036097, ticking G1 with R2 S1036098 (qty 2, which would also fail the sum) shows M02, not M04, because check 2 runs first.

### K4. Values written by a successful change (BR-11-23, BR-11-24)

On every A row of every ticked grid row:

| A column | Value | Example G1 + R1 |
|---|---|---|
| ORDER_DT_REPLACEMENT | candidate B.ORDER_DT | 2026-11-13 |
| CUSTOMER_ORDER_NO_REPLACEMENT | candidate B.CUSTOMER_ORDER_NO | S1036097 |
| DESTINATION_CD_REPLACEMENT | candidate B.DESTINATION_CD | 9790110 |
| DETAILED_ITEM_NO_REPLACEMENT | candidate B.DETAILED_ITEM_NO | 0001 |
| SERIAL_NO_REPLACEMENT | candidate B.SERIAL_NO | 0000001 |
| ORDER_STATUS_QTY_REPLACEMENT | candidate B.ORDER_STATUS_QTY | 4 |
| CANCEL_MAPPED_FLAG | `'1'` | 1 |
| changed date (UPDATE_DT / CHANGED_DT) | system date | 2026-11-24 when run on that date (DS Y97) |
| changed by (UPDATE_BY / CHANGED_BY) | login user | Ali R (DS X97) |

On the B row of each cancelled (old) order line: CANCEL_MAPPED_FLAG `'1'`, changed date = system date, changed by = login user. Example: B row O1 (S1036022, 9790110, 0001, 0000001, 2026-11-11).

### K5. Candidate list (BR-11-15, D1, D4)

```
B rows where (B.ORDER_STATUS = '6' OR B.UPD_STATUS = '6')
  AND EXISTS an A row of that order line with A.HOLD_STS = '1'
one row per B row; same list for every grid row
```

Example (Part T): R1, R2, R3 are shown. X1 (ORDER_STATUS `'6'` but no held A row) and X2 (held A rows but ORDER_STATUS `'7'`, UPD_STATUS NULL) are not shown *(computed)*.

### K6. Status display (BR-11-14)

| A.CANCEL_MAPPED_FLAG | Status shown |
|---|---|
| `'1'` | Already Change |
| `'0'` | Not yet Change |
| NULL | Not yet Change (A14) |

---

## Part T. Test data (prerequisite)

Data set **DS-11** = T1 + T2 + T3. Values in bold columns come from the DR sample screens (sheet DS); rows or values marked *tester-made* are added by this document to test a rule and are not in the DR.

**Prerequisite state (how DS-11 would be reached in the real flow).** The pieces of G1-G4 were mapped by XD09 to PO A7501272 and submitted by XD10 [Submit ASN] into ASN 52383M2026001 (ALREADY_SUBMIT_STS `'1'`) on 2026-11-23 by user Ali R. Then GTOPAS cancelled their four order lines (UPD_STATUS `'2'`). The pieces of the candidate order lines R1-R3 (received in GTOPAS, ORDER_STATUS `'6'`) were held by XD10 [Hold Case] (HOLD_STS `'1'`) and are not submitted. For testing, load the rows below directly.

**Login and date.** Run the C test cases as user `Ali R`. The DS shows Changed Date 2026-11-24 after the change; when run on another day, expect the run date.

### T1. Master data

**TB_M_SYSTEM**

| SYSTEM_TYPE | SYSTEM_CD | SYSTEM_VALUE | REMARK |
|---|---|---|---|
| CANCEL_MAPPED_FLAG | 1 | Already Change | CANCEL_MAPPED_FLAG |
| CANCEL_MAPPED_FLAG | 0 | Not yet Change | CANCEL_MAPPED_FLAG |

### T2. Order lines (B = TB_R_H0253_ORDER_CONTROL_PRE)

All rows: SHIPPING_PART_NO `52119BZV60`; CUSTOMER_CD and ORDER_TIME: one fixed value of your choice, the same on all A and B rows (not checked); CANCEL_MAPPED_FLAG NULL; other columns any value (not checked).

| ID | ORDER_DT | CUSTOMER_ORDER_NO | DESTINATION_CD | DETAILED_ITEM_NO | SERIAL_NO | ORDER_STATUS_QTY | ORDER_STATUS | UPD_STATUS | Role |
|---|---|---|---|---|---|---|---|---|---|
| O1 | **2026-11-11** | **S1036022** | **9790110** | **0001** | **0000001** | **4** | any | `'2'` | cancelled, G1 |
| O2 | **2026-11-11** | **S1036023** | **9790110** | **0001** | **0000001** | **4** | any | `'2'` | cancelled, G2 |
| O3 | **2026-11-11** | **ID1H6144** | **9722D88** | **0006** | **0000001** | **1** | any | `'2'` | cancelled, G3 |
| O4 | **2026-11-11** | **ID1H6171** | **9722D88** | **0010** | **0000001** | **3** | any | `'2'` | cancelled, G4 |
| R1 | **2026-11-13** | **S1036097** | **9790110** | **0001** | **0000001** | **4** | `'6'` | NULL | candidate |
| R2 | **2026-11-13** | **S1036098** | **9790110** | **0001** | **5000001** | **2** | `'6'` | NULL | candidate |
| R3 | **2026-11-13** | **S1036026** | **9790110** | **0001** | **0000001** | **8** | `'6'` | NULL | candidate |
| N1 | 2026-11-11 | OS633359 | 9104051 | 0094 | 0000001 | 1 | `'7'` | NULL | *tester-made*: submitted, not cancelled |
| N2 | 2026-11-11 | S1036021 | 9790110 | 0001 | 0000001 | 1 | any | `'2'` | *tester-made*: cancelled, not submitted |
| X1 | 2026-11-13 | S1036030 | 9790110 | 0001 | 0000001 | 4 | `'6'` | NULL | *tester-made*: received, no held piece |
| X2 | 2026-11-13 | S1036031 | 9790110 | 0001 | 0000001 | 4 | `'7'` | NULL | *tester-made*: held pieces, not received |

ORDER_STATUS `'6'` for R1-R3 is a tester choice: the DR shows these lines in the Expand list but not their status; any of ORDER_STATUS `'6'` or UPD_STATUS `'6'` meets K5.

### T3. Piece rows (A = TB_R_INSTRUCTION_D)

**Submitted rows of the cancelled lines (12 rows).** All: ASN_NO **`52383M2026001`**, PO_NO **`A7501272`**, SHIPPING_PART_NO **`52119BZV60`**, SERIAL_NO **`0000001`**, ORDER_DT **2026-11-11**, ORDER_STATUS_QTY 1, PO_QTY 1, REMAINING_QTY 0, PO_STS `'1'`, ALREADY_SUBMIT_STS `'1'`, HOLD_STS NULL, CANCEL_MAPPED_FLAG NULL, the six Replacement columns NULL, created by / changed by **`Ali R`**, created date / changed date **2026-11-23**. SUPPLIER_CD `5011`, SUPPLIER_PLANT `1`, PO_ITEM, MANIFEST_NO, MANIFEST_ITEM, SUB_MANIFEST_NO: any value (not shown, not checked).

| # | Grid row | CUSTOMER_ORDER_NO | DESTINATION_CD | DETAILED_ITEM_NO | SEQ_NO | CASE_NO |
|---|---|---|---|---|---|---|
| 1 | G1 | S1036022 | 9790110 | 0001 | 0001 | 50111X2N |
| 2 | G1 | S1036022 | 9790110 | 0001 | 0002 | 50111X2N |
| 3 | G1 | S1036022 | 9790110 | 0001 | 0003 | 50111XB9 |
| 4 | G1 | S1036022 | 9790110 | 0001 | 0004 | 50111XB9 |
| 5 | G2 | S1036023 | 9790110 | 0001 | 0001 | 50111XDZ |
| 6 | G2 | S1036023 | 9790110 | 0001 | 0002 | 50111XDZ |
| 7 | G2 | S1036023 | 9790110 | 0001 | 0003 | 50111XEA |
| 8 | G2 | S1036023 | 9790110 | 0001 | 0004 | 50111XEA |
| 9 | G3 | ID1H6144 | 9722D88 | 0006 | 0001 | 50111XEB |
| 10 | G4 | ID1H6171 | 9722D88 | 0010 | 0001 | 50111XEB |
| 11 | G4 | ID1H6171 | 9722D88 | 0010 | 0002 | 50111XEJ |
| 12 | G4 | ID1H6171 | 9722D88 | 0010 | 0003 | 50111XEJ |

The split of pieces over the two cases of G1, G2 and G4 is a tester choice (A19); the DS gives only the case list and the total.

**Held rows of the candidate lines (14 rows + X2).** All: SHIPPING_PART_NO `52119BZV60`, ORDER_DT 2026-11-13, ORDER_STATUS_QTY 1, HOLD_STS `'1'`, ALREADY_SUBMIT_STS NULL, ASN_NO NULL, CANCEL_MAPPED_FLAG NULL; PO_NO, CASE_NO and other columns any value (not checked).

| Order line | Rows (SEQ_NO) |
|---|---|
| R1 S1036097 | 4 rows, 0001-0004 |
| R2 S1036098 | 2 rows, 0001-0002 |
| R3 S1036026 | 8 rows, 0001-0008 |
| X2 S1036031 (*tester-made*) | 4 rows, 0001-0004 |

**Negative rows (*tester-made*).**

| Order line | Row |
|---|---|
| N1 OS633359 | 1 row, SEQ_NO 0001, ASN_NO 52383M2026001, PO_NO A7501272, CASE_NO 50111XEJ, ALREADY_SUBMIT_STS `'1'`, HOLD_STS NULL |
| N2 S1036021 | 1 row, SEQ_NO 0001, ASN_NO NULL, PO_NO A7501272, ALREADY_SUBMIT_STS NULL, HOLD_STS NULL |
| X1 S1036030 | 4 rows, SEQ_NO 0001-0004, HOLD_STS NULL, ALREADY_SUBMIT_STS NULL |

Check before testing: B 11 rows; A 12 + 14 + 4 + 1 + 1 + 4 = 36 rows; A rows with ALREADY_SUBMIT_STS `'1'` = 13; A rows with HOLD_STS `'1'` = 18.

### T4. Variants

| ID | Build from | Change | Used by |
|---|---|---|---|
| DS-11U | DS-11 | *tester-made*: set B.CANCEL_MAPPED_FLAG `'1'` on O2 (S1036023). A rows #5-#8 stay NULL. This is the state left when the same cancelled order line was already used from another ASN or PO grid row. | C7 |
| DS-11N | DS-11 | *tester-made*: set HOLD_STS NULL on all A rows (no held piece left). | E4 |
| DS-11P | DS-11 | *tester-made*: add more cancelled, submitted grid rows (copy O1 and A rows #1-#4 with other CUSTOMER_ORDER_NO values) until the grid has more rows than one page. | S10 |

### T5. Expected grid of DS-11 (search ASN `52383M2026001`)

DS rows 38-44. Replacement columns (blank) on all rows.

| Row | ASN No | PO No | Part No | Case No | Case QTY | Order Date (Cancel) | Customer Order (Cancel) | Destination (Cancel) | Detail Item No (Cancel) | Serial Card No (Cancel) | Order Qty (Cancel) | Status | Created By | Created Date | Changed By | Changed Date |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| G1 | 52383M2026001 | A7501272 | 52119BZV60 | 50111X2N, 50111XB9 | 4 *(computed)* | 2026-11-11 | S1036022 | 9790110 | 0001 | 0000001 | 4 | Not yet Change | Ali R | 2026-11-23 | Ali R | 2026-11-23 |
| G2 | 52383M2026001 | A7501272 | 52119BZV60 | 50111XDZ, 50111XEA | 4 *(computed)* | 2026-11-11 | S1036023 | 9790110 | 0001 | 0000001 | 4 | Not yet Change | Ali R | 2026-11-23 | Ali R | 2026-11-23 |
| G3 | 52383M2026001 | A7501272 | 52119BZV60 | 50111XEB | 1 *(computed)* | 2026-11-11 | ID1H6144 | 9722D88 | 0006 | 0000001 | 1 | Not yet Change | Ali R | 2026-11-23 | Ali R | 2026-11-23 |
| G4 | 52383M2026001 | A7501272 | 52119BZV60 | 50111XEB, 50111XEJ | 3 *(computed)* | 2026-11-11 | ID1H6171 | 9722D88 | 0010 | 0000001 | 3 | Not yet Change | Ali R | 2026-11-23 | Ali R | 2026-11-23 |

### T6. Expected Expand list of DS-11

DS rows 68-71 (order not tested, A13).

| Candidate | Order Date | Customer Order | Destination | Detail Item No | Serial Card No | Order Qty |
|---|---|---|---|---|---|---|
| R1 | 2026-11-13 | S1036097 | 9790110 | 0001 | 0000001 | 4 |
| R2 | 2026-11-13 | S1036098 | 9790110 | 0001 | 5000001 | 2 |
| R3 | 2026-11-13 | S1036026 | 9790110 | 0001 | 0000001 | 8 |

---

## Part 2. Messages

Texts are exact (the DR texts of M02 and M03 end with a space; ignore trailing spaces). The DR gives no message IDs for M01-M04; the IDs here are for this document.

| Id | Type | Text | When |
|---|---|---|---|
| M01 | Error | Please select at least 1 record data! | [Change Order No] with no grid row or no candidate ticked (BR-11-19) |
| M02 | Error | Data Already Replacement with Order No {0} and Destination {1} | {0} = CUSTOMER_ORDER_NO_REPLACEMENT, {1} = DESTINATION_CD_REPLACEMENT of the ticked row already changed (BR-11-20). User action: click [OK]. |
| M03 | Error | Data Already Use Replacement for Order No {0} and Destination {1} | {0} = CUSTOMER_ORDER_NO, {1} = DESTINATION_CD of the cancelled (old) order line already used (BR-11-21). User action: click [OK]. |
| M04 | Error | Cancellation quantity does not match the replacement quantity | Sum check fails (BR-11-22). User action: click [OK]. |
| M05 | Info | MNSPSTD006E : No Data Found | Search with no row (BR-11-10); Expand with no candidate (BR-11-18, A18) |

---

## Part 3. Test cases

### 3.1 Search and grid

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| S1 | Search by full ASN No | DS-11 | Open the screen, ASN No `52383M2026001`, [Search]. | 4 grid rows exactly as T5 (G1-G4). | BR-11-05, BR-11-06, BR-11-08, BR-11-12, BR-11-13; K1 | | |
| S2 | Search by part of the ASN No | DS-11 | ASN No `M2026`, [Search]. | Same 4 rows as S1 *(computed: LIKE '%M2026%')*. | BR-11-05; A7 | | |
| S3 | Search with blank ASN No | DS-11 | ASN No empty, [Search]. | Same 4 rows as S1 *(computed)*. | BR-11-05; A7 | | |
| S4 | Search with no match | DS-11 | ASN No `52383M2099999`, [Search]. | M05 "MNSPSTD006E : No Data Found"; grid header with no row; [Download] and [Clear] disabled. | BR-11-10, BR-11-02 | | |
| S5 | Rows that must not appear | DS-11 | ASN No empty, [Search]. | No row for OS633359 (submitted, order not cancelled) and no row for S1036021 (cancelled, not submitted); no row for the held candidate pieces R1-R3, X1, X2 *(computed)*. | BR-11-06, BR-11-07 | | |
| S6 | Sort order | DS-11 | ASN No `52383M2026001`, [Search]. | All rows have Order Date (Cancel) 2026-11-11, so ascending order holds; the DS shows them as G1, G2, G3, G4 (order of equal dates not defined: any order passes). | BR-11-09 | | |
| S7 | Button states by mode | DS-11 | (a) Open the screen. (b) Search `52383M2099999`. (c) Search `52383M2026001` and expand G1. | (a) and (b): [Download] disabled, [Search] enabled, [Clear] disabled; no row; paging all disabled. (c): [Download], [Search], [Clear] enabled; [Change Order No] enabled. | BR-11-01 to BR-11-04 | | |
| S8 | Status display | State after C5 | Search `52383M2026001`. | G1 Status `Already Change`; G2, G3, G4 `Not yet Change` (their flag is NULL). | BR-11-14; K6; A14 | | |
| S9 | Clear | DS-11 | Search `52383M2026001`, then [Clear]. | Grid empty (header only), ASN No field empty, [Download] and [Clear] disabled (initial mode). | BR-11-29; A16 | | |
| S10 | Paging | DS-11P | Search with ASN No empty; move First / Prev / Next / Last / Go. | *(from rule)* Button states as BR-11-04 on the first, a middle and the last page. | BR-11-04 | | |

Progress:

- [ ] S1
- [ ] S2
- [ ] S3
- [ ] S4
- [ ] S5
- [ ] S6
- [ ] S7
- [ ] S8
- [ ] S9
- [ ] S10

### 3.2 Expand

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| E1 | Expand G1 | DS-11 | Search `52383M2026001`, [Expand] on G1. | 3 candidates exactly as T6 (R1 S1036097 qty 4, R2 S1036098 qty 2, R3 S1036026 qty 8). | BR-11-15, BR-11-17; K5 | | |
| E2 | Same list for another row | DS-11 | Search `52383M2026001`, [Expand] on G3 (ID1H6144, destination 9722D88). | The same 3 candidates as E1 *(computed: no filter by row, D4)*. | BR-11-16; D4 | | |
| E3 | Lines that are not candidates | DS-11 | As E1. | X1 S1036030 (received, no held piece) and X2 S1036031 (held pieces, not received) are not in the list; the cancelled lines O1-O4 are not in the list *(computed)*. | BR-11-15; K5 | | |
| E4 | No candidate | DS-11N | Search `52383M2026001`, [Expand] on G1. | List shows M05 "MNSPSTD006E : No Data Found" *(from rule)*. | BR-11-18; A18 | | |

Progress:

- [ ] E1
- [ ] E2
- [ ] E3
- [ ] E4

### 3.3 Change Order No

For every C case that ends in an error: after closing the message, check that A and B are exactly as before the click (A11).

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| C1 | No grid row ticked | DS-11 | Search `52383M2026001`, [Expand] on G1, tick R1, no grid row ticked, [Change Order No]. | M01 "Please select at least 1 record data!". Nothing written. | BR-11-19; A8 | | |
| C2 | No candidate ticked | DS-11 | Search, tick G1, [Expand] on G1, no candidate ticked, [Change Order No]. | M01 "Please select at least 1 record data!" *(from rule, A8)*. Nothing written. | BR-11-19; A8 | | |
| C3 | Qty mismatch, candidate smaller | DS-11 | Tick G1, [Expand] on G1, tick R2 S1036098 (qty 2), [Change Order No]. | M04 "Cancellation quantity does not match the replacement quantity" *(computed: 4 <> 2)*. Nothing written. | BR-11-22; K2 | | |
| C4 | Qty mismatch, candidate bigger | DS-11 | Tick G1, [Expand] on G1, tick R3 S1036026 (qty 8), [Change Order No]. | M04 *(computed: 4 <> 8)*. Nothing written. | BR-11-22; K2 | | |
| C5 | Change succeeds | DS-11 | Login `Ali R`. Tick G1, [Expand] on G1, tick R1 S1036097 (qty 4), [Change Order No]. | No message (A15). Grid shown again; G1 as in table C5 below (DS row 97). A rows #1-#4 and B row O1 as table C5. G2, G3, G4 unchanged. | BR-11-23, BR-11-24, BR-11-26, BR-11-28; K2, K4 | | |
| C6 | Second change of the same row | State after C5 | Tick G1, [Expand] on G1, tick R1 S1036097, [Change Order No]. | M02 "Data Already Replacement with Order No S1036097 and Destination 9790110" *(computed from C5 values)*. Nothing written; G1 still shows S1036097. | BR-11-20, BR-11-27 | | |
| C7 | Already Use | DS-11U | Tick G2 (S1036023), [Expand] on G2, tick R1 S1036097 (qty 4), [Change Order No]. | M03 "Data Already Use Replacement for Order No S1036023 and Destination 9790110" *(computed)*. Nothing written; G2 stays `Not yet Change`. | BR-11-21; D2 | | |
| C8 | Two rows, one candidate | DS-11 | Tick G1 and G2, [Expand] on G1, tick R3 S1036026 (qty 8), [Change Order No]. | Success *(computed: 4 + 4 = 8)*. A rows #1-#8: replacement 2026-11-13 / S1036026 / 9790110 / 0001 / 0000001 / **8**, flag `'1'`. Grid G1 and G2: Replacement Order Qty 8, Status `Already Change`. B rows O1 and O2: flag `'1'`. G3, G4 unchanged. | BR-11-22 to BR-11-26; K2, K4; A9, A12 | | |
| C9 | Mixed rows, one already changed | State after C5 | Tick G1 and G2, [Expand] on G2, tick R3 S1036026, [Change Order No]. | M02 "Data Already Replacement with Order No S1036097 and Destination 9790110" *(computed)*. G2 not changed (A rows #5-#8 and O2 as in DS-11). | BR-11-20; A10, A11 | | |
| C10 | Check order: Already Replacement before qty | State after C5 | Tick G1, [Expand] on G1, tick R2 S1036098 (qty 2), [Change Order No]. | M02 (not M04) *(computed, K3)*. | K3; A10 | | |
| C11 | Hold and original columns not changed | State after C5 | Query A and B. | A rows of R1 S1036097 (4 rows): HOLD_STS still `'1'`, ALREADY_SUBMIT_STS NULL, CANCEL_MAPPED_FLAG NULL. B row R1: CANCEL_MAPPED_FLAG NULL. A rows #1-#4: HOLD_STS NULL, ALREADY_SUBMIT_STS `'1'`, ASN_NO 52383M2026001, PO_NO A7501272, CASE_NO and the original order columns as in T3. B row O1: UPD_STATUS `'2'`. | BR-11-25; D3 | | |
| C12 | Two small rows to one candidate | DS-11 | Tick G3 and G4, [Expand] on G3, tick R1 S1036097 (qty 4), [Change Order No]. | Success *(computed: 1 + 3 = 4)*. A rows #9-#12: replacement 2026-11-13 / S1036097 / 9790110 / 0001 / 0000001 / 4, flag `'1'`. B rows O3, O4: flag `'1'`. | BR-11-22 to BR-11-24; K2 | | |

**Table C5: values before and after (G1 + R1, run by `Ali R` on 2026-11-24).**

| Table / rows | Column | Before (DS-11) | After |
|---|---|---|---|
| A #1-#4 | ORDER_DT_REPLACEMENT | NULL | 2026-11-13 |
| A #1-#4 | CUSTOMER_ORDER_NO_REPLACEMENT | NULL | S1036097 |
| A #1-#4 | DESTINATION_CD_REPLACEMENT | NULL | 9790110 |
| A #1-#4 | DETAILED_ITEM_NO_REPLACEMENT | NULL | 0001 |
| A #1-#4 | SERIAL_NO_REPLACEMENT | NULL | 0000001 |
| A #1-#4 | ORDER_STATUS_QTY_REPLACEMENT | NULL | 4 |
| A #1-#4 | CANCEL_MAPPED_FLAG | NULL | 1 |
| A #1-#4 | changed by | Ali R | Ali R (login user) |
| A #1-#4 | changed date | 2026-11-23 | 2026-11-24 (system date) |
| A #1-#4 | created by / created date | Ali R / 2026-11-23 | unchanged |
| A #1-#4 | HOLD_STS, ALREADY_SUBMIT_STS, ASN_NO, PO_NO, CASE_NO, ORDER_DT, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO, ORDER_STATUS_QTY | as T3 | unchanged |
| B O1 (S1036022) | CANCEL_MAPPED_FLAG | NULL | 1 |
| B O1 (S1036022) | changed by / changed date | any | Ali R / 2026-11-24 |
| Grid G1 | Replacement columns | (blank) | 2026-11-13, S1036097, 9790110, 0001, 0000001, 4 |
| Grid G1 | Status | Not yet Change | Already Change |
| Grid G1 | Changed By / Changed Date | Ali R / 2026-11-23 | Ali R / 2026-11-24 |

The "After" values of the grid are the DS values (rows 97-98); the A and B column values follow from them and K4.

Progress:

- [ ] C1
- [ ] C2
- [ ] C3
- [ ] C4
- [ ] C5
- [ ] C6
- [ ] C7
- [ ] C8
- [ ] C9
- [ ] C10
- [ ] C11
- [ ] C12

### 3.4 Download

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| L1 | Download without tick | DS-11 | Search `52383M2026001`, no tick, [Download]. | Excel file with the 22 grid columns (ASN No to Changed Date) and 4 rows = T5 (G1-G4) *(from rule, A17)*. | BR-11-30 to BR-11-32 | | |
| L2 | Download with ticks | DS-11 | Search `52383M2026001`, tick G1 and G3, [Download]. | Excel file with 2 rows: G1 and G3, values as T5 *(from rule)*. | BR-11-31 | | |
| L3 | Download after a change | State after C5 | Search `52383M2026001`, no tick, [Download]. | 4 rows; G1 has the replacement values 2026-11-13, S1036097, 9790110, 0001, 0000001, 4, Status `Already Change`, Changed Date 2026-11-24 (same as the grid). | BR-11-32 | | |
| L4 | Download disabled | DS-11 | Open the screen; then search `52383M2099999`. | [Download] disabled in both states. | BR-11-33 | | |

Progress:

- [ ] L1
- [ ] L2
- [ ] L3
- [ ] L4

---

## Part 4. Open items (not yet decided: do not test as pass/fail)

1. **ERD gap: CANCEL_MAPPED_FLAG.** The DR writes CANCEL_MAPPED_FLAG on TB_R_INSTRUCTION_D and on TB_R_H0253_ORDER_CONTROL_PRE. The final ERD has neither. On TB_R_INSTRUCTION_D the ERD has a column REPLACEMENT_STS (the DR DB sheet lists both REPLACEMENT_STS and, on B only, CANCEL_MAPPED_FLAG; its A column list has no CANCEL_MAPPED_FLAG although Data_Map and Item_Desc use it). To decide: add CANCEL_MAPPED_FLAG to both tables, or use REPLACEMENT_STS on A. Tests here assume A1.
2. **ERD gap: audit column names.** DR UPDATE_DT / UPDATE_BY / CREATE_DT / CREATE_BY versus ERD CHANGED_DT / CHANGED_BY / CREATED_DT / CREATED_BY (A3).
3. **Web prototype differs from the DR.**
   - The prototype Expand list reads held pieces with HOLD_STS `'Y'`; the DR and this document use `'1'` (D1). With data built as Part T, the prototype shows no candidate.
   - The DR has swapped values (Data_Map AZ20-AZ21 and AZ31-AZ32: UPDATE_DT = user, UPDATE_BY = date; Item_Desc AB34-AB37: Created By = CREATE_DT and so on). The prototype already follows the column names, like A2.
   Test against this document, not against the prototype; prototype results on Expand are not valid for pass/fail until it reads `'1'`.
4. **Unexplained sheets in the DR.** Sheet6 has no title or note (user / company `JMT.Rizky` / `JMT`, `Ilham` / `1000`, a list of `doc_type_create_inv` codes in, tx, po, dn, ot, and a TB_M_SUPPLIER SUPP_CD to SUPP_CD_SAP list); it does not match any XD11 rule. Sheet8 has an untitled table "asn no / seq_no / order no / replacement / after / hold flag" that looks like a sketch of how held orders shift to later sequences; it is not referenced by any XD11 rule. Sheets Header, Sheet1-5, Sheet7, Simulasi_PPV, Operation_Desc_OLD and Screen_Layout_OLD are copies from other screens (Arrival-Departure Inquiry, Selling Price Master, Invoice, System Master). None of them is used in this document; the analyst should confirm they can be removed.
5. **A candidate can be used more than once.** The B row of the candidate is not flagged and the Expand list does not hide used candidates, so the same replacement order line can be given to several cancelled lines (and its quantity counted more than once). To decide whether this is allowed.
6. **Case QTY** (Item_Desc B20) is in the grid column list but not in the DS sample screens; its value (SUM PO_QTY, K1) is computed, not from the DR.
7. **Expand "Customer Order" source.** Item_Desc AB42 names B.CUSTOMER_CD (VARCHAR 7) but the DS shows customer order numbers; A13 uses CUSTOMER_ORDER_NO. The Expand item numbers also skip number 5.
8. **No sort order and no message ID** for the Expand list and for M01-M04; no success message and no confirmation before [Change Order No] (A15).
9. **Selection rules.** The DR does not say which check box check a. means (grid or Expand), whether several candidates can be ticked, or what happens when the ticked grid rows are not the expanded row (A8, A9).
10. **Data_Map key names** ORDER_DATE and DETAIL_ITEM_NO do not exist as columns; read as ORDER_DT and DETAILED_ITEM_NO. The Data_Map title "1. Submit ASN" is a leftover; the mapping is the [Change Order No] update.
11. **Small DR text issues** (no effect on tests): Operation_Desc numbers two steps "e" and jumps from 4 to 9 and 10; Operation_Desc 10 is titled "Download Case Label" but describes the result download; the DS second sample header says "Original" where the others say "Cancel"; the Gen_Desc objective reads "change order no cancel".
