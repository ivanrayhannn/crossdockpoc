# XD09 / XD10 business logic: standalone test checklist

Version: 18-Dec-2026.
Derived from: `deliverables/dev_brief/XD09_Dev_Brief_NET48_MVC5.md` and `deliverables/dev_brief/XD10_Dev_Brief_NET48_MVC5.md` (16-Dec-2026). You do not need to open them: every term, decision, rule, data row, formula, message and expected result needed for the tests is written in this document.

## Contents

- Part 0. How to use, glossary, status values
- Part A. Decisions and assumptions (XD09 D1-D5, A1-A11; XD10 D1-D5, A1-A18)
- Part K. Calculation rules with worked examples
- Part T. Test data (prerequisite)
- Part 1. XD09 Mapping Customer Order PO: rules and test cases R1-R10
- Part 2. XD10 ASN Cross Dock Creation: rules, messages and test cases S, E, H, C, L, B
- Part 3. Open items

---

## Part 0. How to use this checklist

### 0.1 Purpose

A summary of the business rules of XD09 (Mapping Customer Order PO, run by button [Re-Map]) and XD10 (screen ASN Cross Dock Creation), and a list of test cases for manual testing by a business tester or another AI model.

### 0.2 How to fill it in

1. Before each test case, load the data named in its **Start data** column (Part T), or keep the state left by the test case it names ("state after R1").
2. Run the **Steps**. Write what you see in **Actual**.
3. Write `Pass` or `Fail` in **Pass/Fail** and tick the case ID in the **Progress** list under the table.
4. An expected result marked *(from rule)* has no number in the source: judge it against the rule named in **Rule ref**. An expected result marked *(computed)* was calculated in this document with the rules of Part K.
5. Do not mark the items of Part 3 (Open items) as pass or fail.

### 0.3 Reading conventions

- "NULL" or "empty" = no value in the column.
- "Not submitted" means `ISNULL(ALREADY_SUBMIT_STS, '') <> '1'`. "Not held" means `ISNULL(HOLD_STS, '') <> '1'`.
- Dates are `YYYY-MM-DD`. "11-NOV" = order date 2026-11-11, "10-NOV" = order date 2026-11-10.
- A case label is written in full (`52383XEY`) or by its 2-character sequence (`EY`) when the prefix `52383X` is clear.
- Rule IDs: `BR-09-nn` (XD09 business rule), `BR-10-nn` (XD10 business rule), `XD09 D1` / `XD09 A1` / `XD10 D1` / `XD10 A1` (Part A), `K1`... (Part K), `F09-n` (XD09 flow step n, 1.2), `L09 n` (XD09 log message n, 1.3), `M01`... (XD10 messages, 2.2).

### 0.4 Glossary

| Term | Meaning |
|---|---|
| NSP | The TMMIN system these functions run in (SQL Server database + .NET MVC web application). |
| TMMIN | The company that receives the parts and ships them to overseas customers. A **TMMIN user** has company code `'1000'`: sees all data and can Hold / Un-Hold and Re-Map. The D/S team is the TMMIN team that uses XD10. |
| Supplier user | A user whose company code is a supplier code (for example `'0005'` or `'5238'`). Sees only the units where that code is the supplier or the sub supplier. |
| Supplier / sub supplier | The PO is given to the supplier (here `0005` plant `X`). The sub supplier (here `5238` plant `3`) is the party that actually delivers and whose case labels are used. Shown as `code-plant`, for example `0005-X`. |
| GTOPAS | The system that holds the overseas customer orders. Its order lines are copied into NSP. |
| XD08 / XD09 / XD10 / XD11 | Function IDs. XD08 fills the order lines; XD09 maps orders to POs (this document, Part 1); XD10 is the screen ASN Cross Dock Creation (Part 2); XD11 is the screen Change Order Number. |
| DR | Design Requirement: the analyst's Excel specification. It is named in Part A only to explain where a decision differs from it. Not needed for testing. |
| Cross dock | Parts a local supplier delivers on a cross-dock PO (manifest CROSS_DOCK_FLAG `'X'`) and that are shipped to the customer without going to stock. |
| Order line | One row of TB_R_H0253_ORDER_CONTROL_PRE (a customer order line from GTOPAS). Key: CUSTOMER_CD, CUSTOMER_ORDER_NO, ORDER_DT, ORDER_TIME, DESTINATION_CD, DETAILED_ITEM_NO, SHIPPING_PART_NO, SERIAL_NO. ORDER_STATUS_QTY = ordered pieces. |
| Manifest | One row of TB_R_PRA_DAILY_ORDER_MANIFEST: a supplier PO document with PO No, PO date, supplier, sub supplier, delivery date, route, rit, dock. |
| PO line | One row of TB_R_PRA_DAILY_ORDER_PART on a cross-dock manifest (key MANIFEST_NO + MANIFEST_ITEM). ORDER_QTY = PO qty; DELIVERY_QTY = delivered so far; REMAIN_QTY = still to deliver. |
| Open qty | The quantity of a PO line not yet given to any piece. Formula in K3. |
| Unit | ORDER_DT + SHIPPING_PART_NO + SUPPLIER_CD + SUPPLIER_PLANT. One row of TB_R_INSTRUCTION_H (**_H**) and one row of the XD10 grid. |
| Piece | One unit of quantity. TB_R_INSTRUCTION_D (**_D**) has one row per piece (ORDER_STATUS_QTY always 1), numbered by SEQ_NO `0001`, `0002`... within its order line. |
| PCS_CASE | Pieces per case, from TB_M_PART_CANDIDATE (PART_NO + PERIOD yyyyMM). |
| Case | A box of up to PCS_CASE pieces with one CASE_NO (case label). One case can hold pieces of two customer orders of the same unit. |
| Label pool | TB_R_CASE_LABEL_LAST_SEQ: the case labels of each owner. Columns SUPPLIER_CD (4), SUPPLIER_PLANT (1), INITIAL_PALETIZE_CD (1, palletize code), CASE_LABEL_LAST_SEQ (2, base 36), USED_FLAG, ASN_LAST_SEQ. |
| CASE_NO | SUPPLIER_CD + SUPPLIER_PLANT + INITIAL_PALETIZE_CD + CASE_LABEL_LAST_SEQ. Example `'5238' + '3' + 'X' + '2N'` = `52383X2N`. |
| Label owner | The supplier whose labels are used: the manifest's sub supplier (SUB_SUPP_CD / SUB_SUPP_PLANT) when filled, else the manifest's supplier. Here always `5238` / `3`. |
| Free label | A label row with USED_FLAG NULL, ASN_LAST_SEQ NULL, and whose CASE_NO is on no _D row. |
| Base 36 | Counting with the 36 digits `0-9` then `A-Z`, always two characters, upper case. Rules in K6. |
| Hold | TMMIN blocks pieces from delivery. **Part hold** = _H.HOLD_STS `'1'` (whole unit; set by [Hold Part]). **Case hold** = _D.HOLD_STS `'1'` on the pieces of one customer order in one case (set by [Hold Case]). A held piece/unit is called **held**. |
| Re-Map | Button on XD10 (TMMIN only) that runs XD09 once. There is no scheduler. |
| ASN | Advance Shipping Notice (delivery note) the supplier creates for the cases it delivers. Header rows in TB_R_DAILY_ORDER_MANIFEST, detail rows in TB_R_DAILY_ORDER_PART. ASN_NO format in K10. |
| Sub manifest | One ASN part of one PO manifest. SUB_MANIFEST_NO = MANIFEST_NO + 2-character base-36 sequence (K11). |
| Submitted | A _D row with ALREADY_SUBMIT_STS `'1'` (already in an ASN). XD09 never changes it. |
| Route / Rit | Delivery route (SUB_ROUTE_CD, for example `SD03`) and run sequence of that route (SUB_ROUTE_SEQ, for example `1`). |
| Process ID | ID of one XD09 run: `yyyyMMddHHmmss` of the click. |
| Expand row | One row of the expand view under a unit on the XD10 grid. |

### 0.5 Status values

| Table.column | Value | Meaning / display |
|---|---|---|
| _H.HOLD_STS (part hold) | `'1'` / NULL | Held / not held. Grid shows `1 - Yes` / `2 - No`. [Hold Part] writes `'1'`, [Un-Hold Part] writes NULL. |
| _D.HOLD_STS (case hold) | `'1'` / NULL | Held / not held. Expand shows `1 - Yes` / `2 - No`. [Hold Case] writes `'1'`, [Un-Hold Case] writes NULL. |
| _D.ALREADY_SUBMIT_STS | `'1'` / NULL | Submitted / not submitted. Written `'1'` by [Submit ASN]. |
| _H.ALREADY_SUBMIT_STS | NULL | Always NULL (XD09 writes NULL; submit does not change _H). |
| _H.SUBMIT_ASN_STS | `'0'` / `'1'` / `'2'` | `0 - Not Yet Ready` (no piece has a PO) / `1 - Ready` (all pieces have a PO) / `2 - Partial Ready` (some). From TB_M_SYSTEM type `SUBMIT_ASN_STS`, shown as "CD - VALUE". |
| _D.PO_STS | `'1'` / `'0'` | `Ready` (has PO) / `Not Ready`. |
| _D.PO_QTY / REMAINING_QTY | 1 / 0 or 0 / 1 | With PO / without PO. |
| Order line ORDER_STATUS | `'7'` | Ready to map (only these are read by XD09). |
| Order line UPD_STATUS | `'2'` | Cancelled in GTOPAS. |
| Order line PO_MAPPED_FLAG | NULL / `'Y'` / `'1'` | NULL = not mapped yet (read by XD09). `'Y'` = all pieces got a PO in XD09. `'1'` = written by XD10 [Submit ASN] on the order lines of the pieces submitted. |
| Order line HOLD_FLAG | any | Not checked by XD09 (XD09 A8). |
| Manifest CROSS_DOCK_FLAG | `'X'` | Cross-dock PO (only these are used). |
| Label USED_FLAG | NULL / `'1'` | Not used / used in an ASN (ASN_LAST_SEQ then holds the ASN No). Any non-NULL value (for example `'Y'` in R7) makes the label not free. |
| XD09 log status | SUCCESS / ERROR | End status of the run in the batch log header. |

---

## Part A. Decisions and assumptions

Decisions (D) were confirmed by the business analyst. Assumptions (A) are the analyst's best reading of the requirement. Both are the expected behaviour for testing.

### A.1 XD09 decisions

| ID | Subject | Text |
|---|---|---|
| XD09 D1 | Held rows | A _D row with HOLD_STS `'1'` is never deleted or mapped again by XD09. It keeps its PO, CASE_NO and SEQ_NO, and its PO_QTY stays counted as used on its PO line. The value of a hold is `'1'`; XD10 [Hold Case] writes `'1'` and [Un-Hold Case] writes NULL. |
| XD09 D2 | Case label | Find the label owner: SUB_SUPP_CD / SUB_SUPP_PLANT of the PO line's manifest when SUB_SUPP_CD is filled, else SUPPLIER_CD / SUPPLIER_PLANT. Then: (a) the owner has a free label (USED_FLAG NULL, ASN_LAST_SEQ NULL, and its CASE_NO on no _D row): use the free label with the lowest CASE_LABEL_LAST_SEQ. (b) The owner has rows in the label pool but none is free: insert a new label (K6). (c) The owner has no row in the label pool at all: error, log message 5.b with the "No Data CaseLable" text of L09, stop the run and roll back. |
| XD09 D3 | No split | An order line is never split over two PO lines. The whole line goes on the first PO line (in the order of F09-4) whose open qty >= ORDER_STATUS_QTY of the line. If no PO line has enough open qty, the line is written without PO. |
| XD09 D4 | Where the logic lives | In one SQL Server stored procedure (`dbo.SP_XD09_MAPPING_CUSTOMER_ORDER_PO`). The web action only calls it and returns its result. |
| XD09 D5 | Order of the order lines | ORDER_DT descending, then CUSTOMER_ORDER_NO, DETAILED_ITEM_NO, SERIAL_NO, DESTINATION_CD ascending. |

### A.2 XD09 assumptions

| ID | Subject | Text |
|---|---|---|
| XD09 A1 | Cancel check | UPD_STATUS is read on the order line and ALREADY_SUBMIT_STS on _D. (The DR writes the two table aliases the other way round; those columns exist only on these tables.) |
| XD09 A2 | Plant of the label owner | When the sub supplier exists, the plant is the manifest's SUB_SUPP_PLANT. (The DR text points to another column here; read as a typo.) |
| XD09 A3 | CASE in _H | CEILING(ORDER_STATUS_QTY / PCS_CASE). A started case counts as a case. |
| XD09 A4 | Message of an insert error | Log message 5.b. |
| XD09 A5 | DELIVERY_DATE / route of _H | From the manifest of the _D row of the unit with a PO, taking the lowest PO_DT, then PO_NO, then MANIFEST_ITEM. If no row of the unit has a PO: from the first PO line (order of F09-4) of the part with the same SUPPLIER_CD / SUPPLIER_PLANT. |
| XD09 A6 | PCS_CASE | From TB_M_PART_CANDIDATE with PART_NO = the part and PERIOD = yyyyMM of the ORDER_DT. If there is no row or PCS_CASE is NULL or 0: error 5.b "No PCS_CASE for part {part} period {period}", stop and roll back. |
| XD09 A7 | Held rows on an order line that is read again | It only happens when someone resets PO_MAPPED_FLAG. Keep the held rows. Insert only ORDER_STATUS_QTY minus the held pieces (nothing if all pieces are held). SEQ_NO continues after the highest SEQ_NO of the kept rows. |
| XD09 A8 | HOLD_FLAG of the order line | Not checked. (The DR data map lists HOLD_FLAG = 'N'; the DR flow does not.) |
| XD09 A9 | Two clicks at the same time | The procedure takes an exclusive application lock named `'XD09'` without waiting. If the lock is not granted, it returns OK 0 with the text "Re-Map is already running." and writes nothing (no log). |
| XD09 A10 | Palletize code in the "no label" message | When the owner has no row in the label pool the palletize code is unknown; print `-`. |
| XD09 A11 | Sequence overflow | If a new label would go past `ZZ`: error 5.b "Case label sequence is full for {code} / {plant} / {palletize}", stop and roll back. |

### A.3 XD10 decisions

| ID | Subject | Text |
|---|---|---|
| XD10 D1 | Hold value | [Hold Part] writes _H.HOLD_STS `'1'`; [Hold Case] writes _D.HOLD_STS `'1'`. [Un-Hold Part] / [Un-Hold Case] write NULL. The screen shows `1 - Yes` for `'1'` and `2 - No` for NULL. (The DR text says 'Y'; '1' is used so that XD09 and the supplier filter read the same value.) |
| XD10 D2 | Hold Case scope | Key CASE_NO + CUSTOMER_ORDER_NO. Only the pieces of that customer order in that case are held. Other pieces of the same case (another customer order) stay free. |
| XD10 D3 | Effect of a part hold | A held unit stays visible with Hold Status `1 - Yes` for every user, but none of its cases can be used for [Create ASN] or [Submit ASN] until [Un-Hold Part]. |
| XD10 D4 | PO quantity at submit | Cumulative: PO line DELIVERY_QTY = DELIVERY_QTY + qty and REMAIN_QTY = REMAIN_QTY − qty; the manifest totals the same way. (The DR text "REMAIN_QTY = ORDER_QTY − qty" is only right for the first ASN of a PO line.) XD09 counts only not-submitted rows against REMAIN_QTY. |
| XD10 D5 | Where the logic lives | One SQL Server stored procedure per operation. The web actions only call them and return the result. |

### A.4 XD10 assumptions

| ID | Subject | Text |
|---|---|---|
| XD10 A1 | [Re-Map] | Shown to TMMIN users only (it re-maps the data of all suppliers). It calls the XD09 procedure with a new process ID and shows its log. |
| XD10 A2 | Expand QTY | QTY = SUM(PO_QTY) of the rows. A row without PO therefore shows QTY 0 and Remaining QTY = its pieces. (The DR sample screen shows the pieces in QTY.) |
| XD10 A3 | Expand rows without case | Pieces without CASE_NO are shown per customer order line in groups of PCS_CASE pieces (6 pieces with PCS_CASE 2 = 3 rows of 2). PCS_CASE comes from TB_M_PART_CANDIDATE (PART_NO, PERIOD = yyyyMM of ORDER_DT). |
| XD10 A4 | Case QTY Readiness | COUNT(DISTINCT CASE_NO) of the not-submitted rows of the unit, held rows included. |
| XD10 A5 | Create ASN selection | The user ticks expand rows. Ticking a row selects its whole CASE_NO. All selected cases must have the same SUPPLIER_CD, SUPPLIER_PLANT, SUB_SUPP_CD, SUB_SUPP_PLANT and the same route and rit (one ASN = one supplier, one route, one rit). A case is used without its held, submitted and no-PO pieces. |
| XD10 A6 | Header route / rit | Route = _H.SUB_ROUTE_CD and Rit = _H.SUB_ROUTE_SEQ of the selected units, shown from TB_R_DRIVER_DATA (RTEGRPCD = route, RUN_SEQ = rit). If TB_R_DRIVER_DATA has no such row, show the _H values. |
| XD10 A7 | Header delivery date | The date picker starts with _H.DELIVERY_DATE of the first selected unit in grid order (XD10 A18). The user may change it. |
| XD10 A8 | Submitted marker | [Submit ASN] writes _D.ALREADY_SUBMIT_STS `'1'`. (The DR names another column that does not exist on _D.) _H is not changed by submit. |
| XD10 A9 | ASN No | ASN_NO = owner code (4) + owner plant (1) + DD + M + YY + SEQ (3 digits). Owner = sub supplier if the unit has one, else supplier. DD / YY = day / 2-digit year of the system date; M = TB_M_SYSTEM.SYSTEM_VALUE with SYSTEM_TYPE `CONVERT_MONTH` and SYSTEM_CD = 2-digit month. SEQ = number of distinct ASN_NO in TB_R_DAILY_ORDER_MANIFEST that start with the same 10-character prefix, + 1. If CONVERT_MONTH has no row for the month: error "CONVERT_MONTH not set for month {MM}". Worked example in K10. |
| XD10 A10 | Sub manifest sequence | Per manifest: next = (the highest of the PO manifest's MANIFEST_LAST_SEQ and every TB_R_DAILY_ORDER_MANIFEST.MANIFEST_LAST_SEQ of that MANIFEST_NO) + 1 in base 36, two characters (`00` → `01`, `09` → `0A`, `0Z` → `10`). SUB_MANIFEST_NO = MANIFEST_NO + next. The PO manifest's MANIFEST_LAST_SEQ is not changed. Worked example in K11. |
| XD10 A11 | Kanban No | TB_M_PART_MASTER.KANBAN_NO of the part, with the system date between VALID_FROM and VALID_TO. NULL if none. |
| XD10 A12 | Arrival / departure | FST_X_DOCK_ARRIVAL_DT = UNLOADSTRDATE + UNLOADSTRTIME and FST_X_DOCK_DEPART_DT = UNLOADENDDATE + UNLOADENDTIME of TB_R_ORDER_ASSIGMENT with RTEGRPCD = route, RUNSEQ = rit, RTEDATE = header delivery date, RCVCOMPDOCKCD = manifest DOCK_CD, SUPPCD / SUPPPLANTCD = owner. NULL when there is no row. |
| XD10 A13 | Generate Case Label | For every selected case whose label is used (USED_FLAG `'1'` and ASN_LAST_SEQ filled), take a free label of the same SUPPLIER_CD and SUPPLIER_PLANT, lowest CASE_LABEL_LAST_SEQ first. Write it to CASE_NO of the not-submitted rows of the old case. If any case finds no free label: error, nothing changed. No new sequence is generated here. |
| XD10 A14 | Recheck at submit | Inside the submit transaction, the rows of the selected cases are read again. If a row is now submitted, held, without PO, or its unit is held, or the case no longer exists: error M14 and nothing is saved. |
| XD10 A15 | Concurrency of submit | Submit takes an exclusive lock `'XD10_SUBMIT'` (waits up to 10 seconds). Two submits run one after the other, so ASN and sub manifest numbers are unique. |
| XD10 A16 | Case label PDF | One label per distinct CASE_NO of the Create ASN screen, A6 portrait, with: the text "TMMIN - SP EXPORT", a Code 128 barcode of the CASE_NO, the CASE_NO in large text, the manifest DOCK_CD, and "Printed: dd/MM/yyyy HH:mm:ss". |
| XD10 A17 | Paging | Grid page size and paging controls as the other NSP screens. Navigation buttons follow BR-10-09. |
| XD10 A18 | Search ordering | Grid order: ORDER_DT descending, then SHIPPING_PART_NO, SUPPLIER_CD, SUPPLIER_PLANT. (The DR lists "Order Date desc, Destination Code"; a unit has no destination.) |

---

## Part K. Calculation rules with worked examples

All examples use the data of Part T.

### K1. Order of the order lines (XD09 D5)

Sort the order lines read in F09-2 by: ORDER_DT **descending**, then CUSTOMER_ORDER_NO, DETAILED_ITEM_NO, SERIAL_NO, DESTINATION_CD **ascending** (character order: digits before letters, `I` < `O` < `S`).

Example (data set DS-09): 2026-11-11 first: ID1H6062, ID1H6144, ID1H6171, OS633334 (item 0005), OS633359, S1036022, S1036023; then 2026-11-10: OS633334 (item 0094), S1036021, S1036022.

### K2. Order of the PO lines (F09-4)

PO lines = PO lines of the same part on manifests with CROSS_DOCK_FLAG `'X'`, sorted by manifest PO_DT, then PO_NO, then MANIFEST_ITEM (ascending).

Example: A7501272 (PO date 2026-11-05), A7501275 (2026-11-06), A7501286 (2026-11-11), and when present A7501300 (2026-11-12).

### K3. Open qty of a PO line (BR-09-05)

```
Open qty = PO line REMAIN_QTY
           − SUM(_D.PO_QTY) of the _D rows on that PO line (same MANIFEST_NO + MANIFEST_ITEM)
             that are NOT submitted and that stay after F09-5
             (= held rows + rows of order lines not read in F09-2)
```

Submitted rows are not counted, because [Submit ASN] already took their qty off REMAIN_QTY (XD10 D4).

| Example | A7501272 | A7501275 | A7501286 | A7501300 |
|---|---|---|---|---|
| R1 (DS-09, _D empty) | 12 − 0 = 12 | 6 − 0 = 6 | 6 − 0 = 6 | not present |
| R2 (after R1, S1036023 11-NOV cancelled and deleted in F09-3) | 12 − 12 = 0 | 6 − 4 = 2 | 6 − 6 = 0 | not present |
| R5 (R1 + 2 held pieces of S1036023 on A7501275 + new PO) | 12 − 12 = 0 | 6 − (4 + 2 held) = 0 | 6 − 6 = 0 | 6 − 0 = 6 |
| H7 (DS-10) | 12 − 12 = 0 | 6 − 6 = 0 | 6 − 6 = 0 | not present |
| C9 (after C7: A7501286 REMAIN_QTY 0, its 6 pieces submitted) | 0 | 0 | 0 − 0 = 0 | not present |

If no PO line has open qty > 0, the run stops with 4.b (BR-09-04).

### K4. Choosing the PO line: no split (XD09 D3)

Take the order lines in K1 order. For each line, need = ORDER_STATUS_QTY − held pieces of that line (XD09 A7). Give the whole line to the **first** PO line in K2 order with open qty >= need, and reduce that open qty by need. If no PO line has enough, the line gets no PO (its pieces are Not Ready, supplier taken from the first PO line of the part).

Worked example R1 (open qty shown as A7501272 / A7501275 / A7501286):

| # | Order line | Need | Open before | PO line chosen | Open after |
|---|---|---|---|---|---|
| 1 | 11-NOV ID1H6062 | 2 | 12 / 6 / 6 | A7501272 | 10 / 6 / 6 |
| 2 | 11-NOV ID1H6144 | 1 | 10 / 6 / 6 | A7501272 | 9 / 6 / 6 |
| 3 | 11-NOV ID1H6171 | 3 | 9 / 6 / 6 | A7501272 | 6 / 6 / 6 |
| 4 | 11-NOV OS633334 | 1 | 6 / 6 / 6 | A7501272 | 5 / 6 / 6 |
| 5 | 11-NOV OS633359 | 5 | 5 / 6 / 6 | A7501272 | 0 / 6 / 6 |
| 6 | 11-NOV S1036022 | 4 | 0 / 6 / 6 | A7501275 | 0 / 2 / 6 |
| 7 | 11-NOV S1036023 | 2 | 0 / 2 / 6 | A7501275 | 0 / 0 / 6 |
| 8 | 10-NOV OS633334 | 6 | 0 / 0 / 6 | A7501286 | 0 / 0 / 0 |
| 9 | 10-NOV S1036021 | 2 | 0 / 0 / 0 | none (Not Ready) | 0 / 0 / 0 |
| 10 | 10-NOV S1036022 | 4 | 0 / 0 / 0 | none (Not Ready) | 0 / 0 / 0 |

Result: 24 pieces with PO, 6 without.

### K5. Choosing the case label and filling cases (XD09 D2, BR-09-09 to BR-09-12)

1. Owner = sub supplier of the PO line's manifest when filled (here `5238` / `3`), else the supplier.
2. Cases are filled per **unit**, PCS_CASE pieces each (here 2). The current case of a unit carries on into the next order line of the same unit. The "current case" is kept only during one run; a new run always starts a new case.
3. A new case takes a label: (a) the **free** label of the owner with the lowest sequence (order `0-9` then `A-Z`); (b) if the owner has labels but none is free, a new label = highest sequence of the owner + 1 in base 36 (K6), inserted in the pool; (c) if the owner has no label row: error 5.b, rollback.
4. A piece without PO gets no case label.

Worked example R1 (12 free labels 2N, B9, DZ, EA, EB, EJ, EP, ET, EU, EY, F2, F4):

| Unit | Pieces in K1 order | Labels |
|---|---|---|
| 11-NOV | ID1H6062 ×2, ID1H6144 ×1, ID1H6171 ×3, OS633334 ×1, OS633359 ×5, S1036022 ×4, S1036023 ×2 | 2N 2N · B9 · B9 DZ DZ · EA · EA EB EB EJ EJ · EP EP ET ET · EU EU |
| 10-NOV | OS633334 ×6 (S1036021, S1036022 have no PO) | EY EY F2 F2 F4 F4 |

So ID1H6144 (1 piece) and the first piece of ID1H6171 share case B9; OS633334 and the first piece of OS633359 share EA.

Worked example R3: no free label left, highest is F4 → new F5, then F6.
Worked example R7: all 12 labels have USED_FLAG `'Y'` (not free) → 12 new labels F5, F6, F7, F8, F9, FA, FB, FC, FD, FE, FF, FG.

### K6. Base-36 next sequence

Digits in order: `0 1 2 3 4 5 6 7 8 9 A B C ... Z` (values 0 to 35). A 2-character sequence `xy` has value x × 36 + y. Next = value + 1, written back as 2 upper-case characters. The highest is `ZZ`; going past it is an error (XD09 A11).

| Current | Next |
|---|---|
| 00 | 01 |
| 09 | 0A |
| 0Z | 10 |
| EY | EZ |
| EZ | F0 |
| F4 | F5 |
| F9 | FA |

Used for new case labels (K5) and sub manifest sequences (K11).

### K7. Rebuilding _H (BR-09-16)

For each unit touched by the run, _H is deleted and inserted again (if the unit still has _D rows):

| Column | Rule | R1 11-NOV | R1 10-NOV |
|---|---|---|---|
| ORDER_STATUS_QTY | Number of _D rows (pieces) of the unit | 18 | 12 |
| CASE | CEILING(pieces / PCS_CASE) (XD09 A3) | 18 / 2 = 9 | 12 / 2 = 6 |
| SUBMIT_ASN_STS | `'0'` no piece with PO, `'1'` all with PO, `'2'` some | `'1'` (18 of 18) | `'2'` (6 of 12) |
| DELIVERY_DATE, route, rit | Manifest of the unit's piece with PO having the lowest PO_DT, then PO_NO, then MANIFEST_ITEM; no piece with PO: first PO line of the part (XD09 A5) | A7501272 → 3X26W495 → 2026-11-10, SD03 / 1 | A7501286 → 3X26WA67 → 2026-11-16, SD03 / 1 |
| HOLD_STS | Value of the deleted row (part hold kept); NULL for a new unit | NULL | NULL |

Further examples: R2 10-NOV has pieces on A7501275 (PO date 2026-11-06) and A7501286 (2026-11-11) → 3X26W638 → 2026-11-11. R5 10-NOV has pieces on A7501286 (2026-11-11) and A7501300 (2026-11-12) → 3X26WA67 → 2026-11-16.

### K8. PO_MAPPED_FLAG (BR-09-17, BR-10-31)

- XD09 writes `'Y'` on each order line read in the run whose _D rows **all** have a PO after the run. Lines left with a piece without PO stay NULL and are read again next run.
- XD10 [Submit ASN] writes `'1'` on the order lines of the pieces submitted.

### K9. XD10 grid and expand quantities

| Value | Rule | Example (DS-10) |
|---|---|---|
| Case QTY (grid) | _H.CASE | 11-NOV 9; 10-NOV 6 |
| Case QTY Readiness (grid) | COUNT(DISTINCT CASE_NO) of the not-submitted pieces of the unit, held pieces included, NULL not counted (XD10 A4) | 11-NOV: 2N B9 DZ EA EB EJ EP ET EU = 9; 10-NOV: EY F2 F4 = 3 |
| Expand QTY | SUM(PO_QTY) of the row's pieces (XD10 A2) | case EY / OS633334: 2; blank row: 0 |
| Expand Remaining QTY | SUM(REMAINING_QTY) | case EY: 0; blank row of 2 pieces: 2 |
| Expand Order QTY | SUM(ORDER_STATUS_QTY) = number of pieces in the row | 2 |
| Rows without case (TMMIN) | Per customer order line, groups of PCS_CASE pieces (XD10 A3) | S1036021 (2 pcs) → 1 row; S1036022 (4 pcs) → 2 rows |
| Supplier expand QTY | SUM(PO_QTY) of the case's pieces with PO, manifest and not held | B9 = 1 (ID1H6144) + 1 (ID1H6171) = 2 |
| Create ASN Delivery QTY | SUM(PO_QTY) of the pieces used (no held, submitted or no-PO pieces) | C3: 2 + 2 + 2 = 6 |
| Create ASN Case QTY | Number of distinct CASE_NO selected | C3: 3 |

### K10. ASN_NO format (XD10 A9)

```
ASN_NO = owner code (4) + owner plant (1) + DD (2) + M (1) + YY (2) + SEQ (3, zero-padded)
prefix = first 10 characters
SEQ    = (number of distinct ASN_NO in TB_R_DAILY_ORDER_MANIFEST starting with prefix) + 1
M      = TB_M_SYSTEM.SYSTEM_VALUE where SYSTEM_TYPE = 'CONVERT_MONTH' and SYSTEM_CD = 2-digit month
```

Example, system date 2026-11-15, owner 5238 / 3, CONVERT_MONTH '11' = 'B':
`5238` + `3` + `15` + `B` + `26` = prefix `5238315B26`. No ASN with that prefix yet → SEQ `001` → `5238315B26001`. A second submit on the same day → 1 existing → `5238315B26002`.

### K11. Sub manifest number (XD10 A10)

```
next            = MAX(PO manifest MANIFEST_LAST_SEQ, every ASN header MANIFEST_LAST_SEQ of that MANIFEST_NO) + 1 (base 36, K6)
SUB_MANIFEST_NO = MANIFEST_NO + next
```

One sub manifest per distinct MANIFEST_NO of the submitted pieces. The PO manifest's MANIFEST_LAST_SEQ stays `00`; the new ASN header row stores `next` in its MANIFEST_LAST_SEQ.

Example: first ASN on 3X26WA67: MAX(`00`) + 1 = `01` → `3X26WA6701`. First ASN on 3X26W495 → `3X26W49501`; second → MAX(`00`, `01`) + 1 = `02` → `3X26W49502`.

### K12. ASN detail rows and item numbers

- One ASN detail row (TB_R_DAILY_ORDER_PART) per SUB_MANIFEST_NO + MANIFEST_ITEM + CASE_NO.
- SUB_MANIFEST_ITEM = `0001`, `0002`... per sub manifest, in order of MANIFEST_ITEM, then CASE_NO.
- DELIVERY_QTY of a detail row = SUM(PO_QTY) of its pieces. PO_QTY of a detail row = the PO line ORDER_QTY. PART_BARCODE = MANIFEST_NO + MANIFEST_ITEM.
- ASN header (TB_R_DAILY_ORDER_MANIFEST), one row per sub manifest: TOTAL_ITEM = CASE_DELIVERED = ITEM_DELIVERED = number of its detail rows; TOTAL_QTY = QTY_DELIVERED = SUM(detail DELIVERY_QTY).

Example C7: cases F2, F4, F5, all on 3X26WA67 item 0003 → 3 detail rows: 0001 F2, 0002 F4, 0003 F5, each DELIVERY_QTY 2, PO_QTY 6, PART_BARCODE `3X26WA670003`. Header: TOTAL_ITEM 3, TOTAL_QTY 6.

### K13. DELIVERY_QTY / REMAIN_QTY at submit (XD10 D4)

```
q = SUM(PO_QTY) of the submitted pieces on that PO line (or manifest)
PO line:   DELIVERY_QTY       = DELIVERY_QTY + q        REMAIN_QTY       = REMAIN_QTY − q
Manifest:  TOTAL_QTY_DELIVERY = TOTAL_QTY_DELIVERY + q  TOTAL_QTY_REMAIN = TOTAL_QTY_REMAIN − q
```

| Example | PO line before (delivered / remain) | q | After |
|---|---|---|---|
| C7, 3X26WA67 / 0003 | 0 / 6 | 6 | 6 / 0 |
| C10, 3X26W495 / 0001 (case 2N) | 0 / 12 | 2 | 2 / 10 |
| C11, 3X26W495 / 0001 (case B9) | 2 / 10 | 2 | 4 / 8 |

The manifest totals change the same way (one PO line per manifest in this data).

### K14. Other ASN values

| Value | Rule | Example C7 |
|---|---|---|
| Arrival / departure | TB_R_ORDER_ASSIGMENT row with route, rit, header delivery date, manifest DOCK_CD, owner (XD10 A12) | SD03 / 1 / 2026-11-16 / E1 / 5238-3 → 2026-11-16 08:00 / 2026-11-16 08:30 |
| Kanban No | TB_M_PART_MASTER of the part valid on the system date (XD10 A11) | K521 |
| Fixed values | RECEIVE_PLANT_NAME `SUNTER 1`; detail STATUS `0`, MOD_DST_CD `0`; header FTP_FLAG `0`, STATUS `0`, SEND_ASN_FLAG `M`; ASN_NO = INVOICE_NO | |
| Dates | ASN_DATE = system date; DELIVERY_DT_ORI = PO manifest DELIVERY_DT; DELIVERY_DT_ADJUST = SHIPPING_DT = SUB_ROUTE_DT = header delivery date | 2026-11-16 / 2026-11-16 |

---

## Part T. Test data (prerequisite)

Part `52119BZV60` only. Load the master data (T1) once, then one data set (T2 to T4) before the test cases that name it.

### T1. Master data (all tests)

**TB_M_PART_CANDIDATE**

| PART_NO | PERIOD | PCS_CASE |
|---|---|---|
| 52119BZV60 | 202611 | 2 |

**TB_M_SYSTEM**

| SYSTEM_TYPE | SYSTEM_CD | SYSTEM_VALUE |
|---|---|---|
| SUBMIT_ASN_STS | 0 | Not Yet Ready |
| SUBMIT_ASN_STS | 1 | Ready |
| SUBMIT_ASN_STS | 2 | Partial Ready |
| CONVERT_MONTH | 11 | B |

**TB_M_H0125_DESTINATION**

| DESTINATION_CD | DESTINATION_NAME_ENG |
|---|---|
| 9790110 | TOYOTA MOTOR CORPORATION |
| 9104051 | TOYOTA MOTOR SALES USA |
| 9722D88 | TOYOTA MOTOR ASIA PACIFIC |

**TB_R_DRIVER_DATA**

| RTEGRPCD | RUN_SEQ |
|---|---|
| SD03 | 1 |

**TB_R_ORDER_ASSIGMENT**

| RTEGRPCD | RUNSEQ | RTEDATE | RCVCOMPDOCKCD | SUPPCD | SUPPPLANTCD | UNLOADSTRDATE | UNLOADSTRTIME | UNLOADENDDATE | UNLOADENDTIME |
|---|---|---|---|---|---|---|---|---|---|
| SD03 | 1 | 2026-11-16 | E1 | 5238 | 3 | 2026-11-16 | 08:00 | 2026-11-16 | 08:30 |

**TB_M_PART_MASTER**

| PART_NO | KANBAN_NO | VALID_FROM | VALID_TO |
|---|---|---|---|
| 52119BZV60 | K521 | 2026-01-01 | 9999-12-31 |

**PO manifests (TB_R_PRA_DAILY_ORDER_MANIFEST).** All rows: SUPPLIER_CD `0005`, SUPPLIER_PLANT `X`, SUB_SUPP_CD `5238`, SUB_SUPP_PLANT `3`, CROSS_DOCK_FLAG `X`, SUB_ROUTE_CD `SD03`, SUB_ROUTE_SEQ `1`, SUPPLIER_NAME `SUPPLIER 0005`, DOCK_CD `E1`, DEPOT_CD `SP1`, ORDER_TYPE `3`, MANIFEST_LAST_SEQ `00`, TOTAL_QTY_DELIVERY 0.

| MANIFEST_NO | PO_NO | PO_DT | DELIVERY_DT | TOTAL_QTY | TOTAL_QTY_REMAIN |
|---|---|---|---|---|---|
| 3X26W495 | A7501272 | 2026-11-05 | 2026-11-10 | 12 | 12 |
| 3X26W638 | A7501275 | 2026-11-06 | 2026-11-11 | 6 | 6 |
| 3X26WA67 | A7501286 | 2026-11-11 | 2026-11-16 | 6 | 6 |

**PO lines (TB_R_PRA_DAILY_ORDER_PART).** All rows: PART_NO `52119BZV60`, PART_NAME `BRACKET`, DELIVERY_QTY 0, QTY_PER_CONTAINER 2.

| MANIFEST_NO | MANIFEST_ITEM | PO_NO | PO_ITEM | ORDER_QTY | REMAIN_QTY |
|---|---|---|---|---|---|
| 3X26W495 | 0001 | A7501272 | 0001 | 12 | 12 |
| 3X26W638 | 0003 | A7501275 | 0003 | 6 | 6 |
| 3X26WA67 | 0003 | A7501286 | 0003 | 6 | 6 |

**ASN tables.** TB_R_DAILY_ORDER_MANIFEST and TB_R_DAILY_ORDER_PART have no rows for manifests 3X26W495, 3X26W638, 3X26WA67 (and 3X26WD01).

**Label pool (TB_R_CASE_LABEL_LAST_SEQ).** 12 rows, all SUPPLIER_CD `5238`, SUPPLIER_PLANT `3`, INITIAL_PALETIZE_CD `X`, USED_FLAG NULL, ASN_LAST_SEQ NULL. No other rows of owner 5238 / 3.

| CASE_LABEL_LAST_SEQ | 2N | B9 | DZ | EA | EB | EJ | EP | ET | EU | EY | F2 | F4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CASE_NO | 52383X2N | 52383XB9 | 52383XDZ | 52383XEA | 52383XEB | 52383XEJ | 52383XEP | 52383XET | 52383XEU | 52383XEY | 52383XF2 | 52383XF4 |

**Order lines (TB_R_H0253_ORDER_CONTROL_PRE).** 10 rows, all SHIPPING_PART_NO `52119BZV60`, SERIAL_NO `0000001`, ORDER_STATUS `7`, HOLD_FLAG NULL, UPD_STATUS NULL. PO_MAPPED_FLAG depends on the data set (last column).

| # | CUSTOMER_CD | CUSTOMER_ORDER_NO | ORDER_DT | ORDER_TIME | DESTINATION_CD | DETAILED_ITEM_NO | ORDER_STATUS_QTY | PO_MAPPED_FLAG in DS-09 | PO_MAPPED_FLAG in DS-10 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 9722D10 | ID1H6062 | 2026-11-11 | 200511 | 9722D88 | 0002 | 2 | NULL | Y |
| 2 | 9722D10 | ID1H6144 | 2026-11-11 | 200511 | 9722D88 | 0006 | 1 | NULL | Y |
| 3 | 9722D10 | ID1H6171 | 2026-11-11 | 200511 | 9722D88 | 0010 | 3 | NULL | Y |
| 4 | 9718210 | OS633334 | 2026-11-11 | 200511 | 9104051 | 0005 | 1 | NULL | Y |
| 5 | 9718210 | OS633359 | 2026-11-11 | 200511 | 9104051 | 0094 | 5 | NULL | Y |
| 6 | 9718210 | S1036022 | 2026-11-11 | 200511 | 9790110 | 0001 | 4 | NULL | Y |
| 7 | 9718210 | S1036023 | 2026-11-11 | 200511 | 9790110 | 0001 | 2 | NULL | Y |
| 8 | 9718210 | OS633334 | 2026-11-10 | 200409 | 9104051 | 0094 | 6 | NULL | Y |
| 9 | 9718210 | S1036021 | 2026-11-10 | 200409 | 9790110 | 0001 | 2 | NULL | NULL |
| 10 | 9718210 | S1036022 | 2026-11-10 | 200409 | 9790110 | 0001 | 4 | NULL | NULL |

**Logins**

| Login | Company code | Role in the data |
|---|---|---|
| TMMIN | 1000 | TMMIN user (has the XD10 role) |
| Supplier 5238 | 5238 | Sub supplier of all units |
| Supplier 0005 | 0005 | Supplier of all units |
| Supplier 5011 | 5011 | No data |

### T2. DS-09: XD09 fresh data

T1 with PO_MAPPED_FLAG NULL on all 10 order lines (column "DS-09"). _H and _D have no rows for the part. Manifest 3X26WD01 does not exist.

Check before testing: order lines 10, PO manifests 3, PO lines 3, part candidate 1, labels 12, _H 0, _D 0.

### T3. NEWPO: extra PO add-on (R3, R5)

Insert on top of the current state:

| Table | Row |
|---|---|
| PO manifest | MANIFEST_NO `3X26WD01`, PO_NO `A7501300`, PO_DT 2026-11-12, DELIVERY_DT 2026-11-18, SUB_ROUTE_SEQ `2`; SUPPLIER_CD `0005`, SUPPLIER_PLANT `X`, SUB_SUPP_CD `5238`, SUB_SUPP_PLANT `3`, CROSS_DOCK_FLAG `X`, SUB_ROUTE_CD `SD03` |
| PO line | MANIFEST_NO `3X26WD01`, MANIFEST_ITEM `0001`, PO_NO `A7501300`, PO_ITEM `0001`, PART_NO `52119BZV60`, ORDER_QTY 6, REMAIN_QTY 6 |

### T4. DS-10: XD10 fresh data (= state after R1)

T1 with PO_MAPPED_FLAG `'Y'` on order lines 1 to 8 and NULL on 9 and 10 (column "DS-10"), plus the _H and _D rows below. No ASN rows.

**TB_R_INSTRUCTION_H.** Both rows: SHIPPING_PART_NO `52119BZV60`, SUPPLIER_CD `0005`, SUPPLIER_PLANT `X`, SUB_SUPP_CD `5238`, SUB_SUPP_PLANT `3`, SUB_ROUTE_CD `SD03`, SUB_ROUTE_SEQ `1`, HOLD_STS NULL, ALREADY_SUBMIT_STS NULL, CREATED_BY `Ali R`, CREATED_DT 2026-11-12.

| ORDER_DT | ORDER_STATUS_QTY | CASE | DELIVERY_DATE | SUBMIT_ASN_STS |
|---|---|---|---|---|
| 2026-11-11 | 18 | 9 | 2026-11-10 | 1 |
| 2026-11-10 | 12 | 6 | 2026-11-16 | 2 |

**TB_R_INSTRUCTION_D: table T-D30.** All 30 rows: SHIPPING_PART_NO `52119BZV60`, SUPPLIER_CD `0005`, SUPPLIER_PLANT `X`, SUB_SUPP_CD `5238`, SUB_SUPP_PLANT `3`, SERIAL_NO `0000001`, ORDER_STATUS_QTY 1, HOLD_STS / ALREADY_SUBMIT_STS / ASN_NO / SUB_MANIFEST_NO NULL, CREATED_BY `Ali R`, customer code and order time of the order line. Rows with a PO: PO_QTY 1, REMAINING_QTY 0, PO_STS `1`. Rows with `-`: PO_NO, PO_ITEM, MANIFEST_NO, MANIFEST_ITEM, CASE_NO NULL, PO_QTY 0, REMAINING_QTY 1, PO_STS `0`.

| # | ORDER_DT | CUSTOMER_ORDER_NO | DESTINATION_CD | DETAILED_ITEM_NO | SEQ_NO | PO_NO | PO_ITEM | MANIFEST_NO | MANIFEST_ITEM | CASE_NO |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2026-11-11 | ID1H6062 | 9722D88 | 0002 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383X2N |
| 2 | 2026-11-11 | ID1H6062 | 9722D88 | 0002 | 0002 | A7501272 | 0001 | 3X26W495 | 0001 | 52383X2N |
| 3 | 2026-11-11 | ID1H6144 | 9722D88 | 0006 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XB9 |
| 4 | 2026-11-11 | ID1H6171 | 9722D88 | 0010 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XB9 |
| 5 | 2026-11-11 | ID1H6171 | 9722D88 | 0010 | 0002 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XDZ |
| 6 | 2026-11-11 | ID1H6171 | 9722D88 | 0010 | 0003 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XDZ |
| 7 | 2026-11-11 | OS633334 | 9104051 | 0005 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEA |
| 8 | 2026-11-11 | OS633359 | 9104051 | 0094 | 0001 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEA |
| 9 | 2026-11-11 | OS633359 | 9104051 | 0094 | 0002 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEB |
| 10 | 2026-11-11 | OS633359 | 9104051 | 0094 | 0003 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEB |
| 11 | 2026-11-11 | OS633359 | 9104051 | 0094 | 0004 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEJ |
| 12 | 2026-11-11 | OS633359 | 9104051 | 0094 | 0005 | A7501272 | 0001 | 3X26W495 | 0001 | 52383XEJ |
| 13 | 2026-11-11 | S1036022 | 9790110 | 0001 | 0001 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XEP |
| 14 | 2026-11-11 | S1036022 | 9790110 | 0001 | 0002 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XEP |
| 15 | 2026-11-11 | S1036022 | 9790110 | 0001 | 0003 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XET |
| 16 | 2026-11-11 | S1036022 | 9790110 | 0001 | 0004 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XET |
| 17 | 2026-11-11 | S1036023 | 9790110 | 0001 | 0001 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XEU |
| 18 | 2026-11-11 | S1036023 | 9790110 | 0001 | 0002 | A7501275 | 0003 | 3X26W638 | 0003 | 52383XEU |
| 19 | 2026-11-10 | OS633334 | 9104051 | 0094 | 0001 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XEY |
| 20 | 2026-11-10 | OS633334 | 9104051 | 0094 | 0002 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XEY |
| 21 | 2026-11-10 | OS633334 | 9104051 | 0094 | 0003 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XF2 |
| 22 | 2026-11-10 | OS633334 | 9104051 | 0094 | 0004 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XF2 |
| 23 | 2026-11-10 | OS633334 | 9104051 | 0094 | 0005 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XF4 |
| 24 | 2026-11-10 | OS633334 | 9104051 | 0094 | 0006 | A7501286 | 0003 | 3X26WA67 | 0003 | 52383XF4 |
| 25 | 2026-11-10 | S1036021 | 9790110 | 0001 | 0001 | - | - | - | - | - |
| 26 | 2026-11-10 | S1036021 | 9790110 | 0001 | 0002 | - | - | - | - | - |
| 27 | 2026-11-10 | S1036022 | 9790110 | 0001 | 0001 | - | - | - | - | - |
| 28 | 2026-11-10 | S1036022 | 9790110 | 0001 | 0002 | - | - | - | - | - |
| 29 | 2026-11-10 | S1036022 | 9790110 | 0001 | 0003 | - | - | - | - | - |
| 30 | 2026-11-10 | S1036022 | 9790110 | 0001 | 0004 | - | - | - | - | - |

All 12 labels are free in the pool (USED_FLAG NULL) but each is on a _D row, so none is "free" in the sense of the glossary.

Check before testing: _H 2, _D 30 (24 with PO), order lines 10, labels 12, PO manifests 3, PO lines 3.

**Which search shows which unit (DS-10):** Delivery Date 2026-11-10 shows unit 2026-11-11; Delivery Date 2026-11-16 shows unit 2026-11-10.

**System date for the C test cases:** 2026-11-15 10:00:00 (run on that date, or pass it as the fixed system date of the procedures).

---

## Part 1. XD09 Mapping Customer Order PO

### 1.1 Business rules

| ID | Rule | Ref |
|---|---|---|
| BR-09-01 | XD09 runs only from button [Re-Map] on XD10, TMMIN users only. There is no scheduler. | XD10 A1 |
| BR-09-02 | It reads order lines with ORDER_STATUS `'7'` and PO_MAPPED_FLAG NULL. None found: log 3.b "Error found : Data order customer not exist", run ends with ERROR, nothing changes. | F09-2 |
| BR-09-03 | Cancel check: when GTOPAS cancelled an order line (UPD_STATUS `'2'`, any status, any PO_MAPPED_FLAG), its pieces are deleted from _D, except submitted or held pieces. | F09-3; XD09 A1 |
| BR-09-04 | Only cross-dock PO lines of the same part are used, in K2 order. No PO line with open qty > 0: log 4.b "Error found : Data PO Supplier not exist", run ends with ERROR. | F09-4; K2 |
| BR-09-05 | Open qty of a PO line: formula K3 (held pieces count as used; submitted pieces are not counted). | K3; XD09 D1 |
| BR-09-06 | Order lines are mapped in K1 order. | XD09 D5; K1 |
| BR-09-07 | No split: a whole order line goes to the first PO line with enough open qty. If none has enough, the line is written without PO (Not Ready) and stays unmapped for the next run. | XD09 D3; K4 |
| BR-09-08 | One _D row per piece. With PO: PO_QTY 1, REMAINING_QTY 0, PO_STS `'1'`, case label filled. Without PO: PO_QTY 0, REMAINING_QTY 1, PO_STS `'0'`, no case label. SEQ_NO `0001`, `0002`... per order line. | K5 |
| BR-09-09 | Cases are filled PCS_CASE pieces at a time per unit, and a case runs on into the next order line of the same unit. | K5 |
| BR-09-10 | Label owner = sub supplier of the manifest when there is one, else the supplier. The free label with the lowest sequence is used first. | XD09 D2 (a); XD09 A2; K5 |
| BR-09-11 | Owner has labels but none free: a new label is added with the next base-36 sequence. | XD09 D2 (b); K6 |
| BR-09-12 | Owner has no label at all: error 5.b "No Data CaseLable Available for Supplier/Sub Code {code}, Supplier/Sub Plant {plant}, Palletize Code -", whole run rolled back. Sequence past ZZ: error 5.b "Case label sequence is full for ...", rolled back. | XD09 D2 (c); XD09 A10; XD09 A11 |
| BR-09-13 | PCS_CASE comes from the part candidate master for the month of the order date. Missing, NULL or 0: error 5.b "No PCS_CASE for part {part} period {period}", rolled back. | XD09 A6 |
| BR-09-14 | Held pieces are never deleted or re-mapped: they keep PO, case label and SEQ_NO, and their qty stays counted on the PO line. If a held order line is read again, only the not-held pieces are added (none if all are held). | XD09 D1; XD09 A7 |
| BR-09-15 | Submitted pieces are never changed by XD09. | XD09 D1; glossary "Submitted" |
| BR-09-16 | _H per unit is rebuilt by K7; a part hold is kept. | K7; XD09 A3; XD09 A5 |
| BR-09-17 | Order lines whose pieces all got a PO get PO_MAPPED_FLAG `'Y'`. | F09-8; K8 |
| BR-09-18 | All or nothing: any error in F09-3 to F09-8 rolls back every change of those steps; the log still shows the error. | F09-9 |
| BR-09-19 | Two clicks at the same time: only one runs; the other gets "Re-Map is already running." and writes nothing (no log). | XD09 A9 |
| BR-09-20 | The order line HOLD_FLAG of GTOPAS is not checked. | XD09 A8 |
| BR-09-21 | The [Re-Map] web action is POST only, needs the antiforgery token and the XD10 role/function access, and takes the user from the login session. On an unexpected error it returns ok false, log message 7 and the process ID, and never shows SQL or stack text. | XD09 D4 |
| BR-09-22 | The [Re-Map] button is disabled with a loading state while the request runs (a double click sends one request), shows the log messages and counts in a modal, and runs the screen search again when ok is true. | XD10 A1 |

### 1.2 XD09 flow (F09)

Steps 3 to 8 run in one transaction. The log of steps 1 and 9 survives a rollback.

| Step | What happens | Log (L09) |
|---|---|---|
| F09-1 | Start log, status "processing". | 1, 2 |
| F09-2 | Read the order lines: ORDER_STATUS `'7'` and PO_MAPPED_FLAG NULL. None: 3.b, then F09-9 with error. | 3.a / 3.b |
| F09-3 | Cancel check: delete every not-submitted, not-held _D row with the same ORDER_DT, part, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO and SERIAL_NO as an order line with UPD_STATUS `'2'`. | none |
| F09-4 | Read the PO lines (K2) and compute open qty (K3). None with open qty > 0: 4.b, then F09-9 with error. | 4, 4.a / 4.b |
| F09-5 | Delete every not-submitted, not-held _D row of the order lines of F09-2. | 5 |
| F09-6 | Map and insert _D (K4, K5). | |
| F09-7 | Rebuild _H of every unit touched in F09-3, F09-5, F09-6 (K7). | |
| F09-8 | PO_MAPPED_FLAG `'Y'` on every order line of F09-2 whose _D rows all have a PO. | 5.a |
| F09-9 | End log: SUCCESS with 6, or ERROR with 7 (after rollback of F09-3 to F09-8 on an error in those steps). | 6 / 7 |

Debug mode: the procedure can be run with debug on; it then returns the order lines (with their sort order) and the PO lines (with open qty) after F09-4 and stops, writing nothing but the log.

Result counts returned by a run: OK, PROCESS_ID, ORDERS (lines read in F09-2), CANCELLED_DELETED (rows deleted in F09-3), DELETED (rows deleted in F09-5), INSERTED, WITH_PO, WITHOUT_PO, MAPPED (lines set to `'Y'`), NEW_LABELS, ERROR_TEXT.

### 1.3 XD09 log messages (L09)

The spelling "Succesfully" and "CaseLable" is intended.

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
| 5.b | Error | Error found : {text}. {text} is one of: `No Data CaseLable Available for Supplier/Sub Code {code}, Supplier/Sub Plant {plant}, Palletize Code {palletize}` (XD09 D2 c); `No PCS_CASE for part {part} period {period}` (XD09 A6); `Case label sequence is full for {code} / {plant} / {palletize}` (XD09 A11); or the SQL Server error text. |
| 6 | Info | {PROCESS_ID} is ended with success |
| 7 | Info | {PROCESS_ID} is ended with error |

### 1.4 Test cases

Order of runs: R1 → R2 → R3 → R4 on the same data; R5, R6, R7, R8 each start from DS-09.

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| R1a | Order of reading | DS-09 | Run XD09 in debug mode (or check the result order). | Order lines in this order: ID1H6062, ID1H6144, ID1H6171, OS633334 (0005), OS633359, S1036022, S1036023 (11-NOV), then OS633334 (0094), S1036021, S1036022 (10-NOV). PO lines A7501272, A7501275, A7501286 with open qty 12, 6, 6. Log 1, 2, 3.a, 4, 4.a. | BR-09-04, BR-09-06; K1, K2, K3 | | |
| R1b | First mapping: _D | DS-09 | TMMIN clicks [Re-Map], Yes. | _D equals table T-D30 exactly (30 rows; values except CREATED_BY, which is the user who clicked). PO assignment as K4: A7501272 (12) to the first five 11-NOV lines (2+1+3+1+5); A7501275 (6) to S1036022 and S1036023 11-NOV; A7501286 (6) to 10-NOV OS633334; 10-NOV S1036021 and S1036022 without PO (6 pieces, no case). Case labels as K5. No new label in the pool (still 12 rows). | BR-09-07 to BR-09-10 | | |
| R1c | First mapping: _H, flags, counts | Same run as R1b | Check _H, order lines, counts, log. | _H 2026-11-11: 18 pcs, CASE 9, delivery 2026-11-10, SD03 / 1, SUBMIT_ASN_STS `'1'`, HOLD_STS NULL. _H 2026-11-10: 12 pcs, CASE 6, delivery 2026-11-16, SD03 / 1, `'2'`, NULL. PO_MAPPED_FLAG `'Y'` on the 7 lines of 11-NOV and 10-NOV OS633334; NULL on 10-NOV S1036021 and S1036022. Counts: ORDERS 10, CANCELLED_DELETED 0, DELETED 0, INSERTED 30, WITH_PO 24, WITHOUT_PO 6, MAPPED 8, NEW_LABELS 0. Log 1, 2, 3.a, 4, 4.a, 5, 5.a, 6; status SUCCESS. Modal shows the 8 messages; grid shows the 2 units. | BR-09-16, BR-09-17; K7, K8 | | |
| R2 | Cancel from GTOPAS | State after R1 | Set UPD_STATUS `'2'` on order line 11-NOV S1036023. [Re-Map]. | The 2 pieces of 11-NOV S1036023 are deleted (CANCELLED_DELETED 2). ORDERS 2 (10-NOV S1036021, S1036022); DELETED 6, INSERTED 6. S1036021 gets A7501275 (open qty 2, K3) with case 52383XEU on both pieces (label freed by the cancel). S1036022 stays without PO. _H 11-NOV: 16 pcs, CASE 8, `'1'`, delivery 2026-11-10. _H 10-NOV: 12 pcs, CASE 6, `'2'`, delivery 2026-11-11 (K7). PO_MAPPED_FLAG `'Y'` on S1036021 (MAPPED 1). Log ends with 6. | BR-09-03, BR-09-05, BR-09-16 | | |
| R3 | New PO arrives | State after R2 | Load NEWPO (T3). [Re-Map]. | ORDERS 1 (10-NOV S1036022). It gets A7501300 on 4 pieces, cases 52383XF5, F5, F6, F6. New labels F5 and F6 added to the pool (NEW_LABELS 2). _H 10-NOV: 12 pcs, CASE 6, `'1'`, delivery 2026-11-11. PO_MAPPED_FLAG `'Y'` (MAPPED 1). | BR-09-11; K5, K6 | | |
| R4 | Nothing left to map | State after R3 | No change. [Re-Map]. | Log 1, 2, 3.b, 7; status ERROR; OK 0. No change in _D, _H, order lines or label pool. | BR-09-02 | | |
| R5 | Held case is kept | DS-09, then run R1 | Set HOLD_STS `'1'` on the 2 _D rows of 11-NOV S1036023, set PO_MAPPED_FLAG NULL on that order line, load NEWPO (T3). [Re-Map]. | ORDERS 3 (S1036023 11-NOV, S1036021 and S1036022 10-NOV). The 2 held pieces unchanged (A7501275, 52383XEU, SEQ 0001-0002, HOLD_STS `'1'`); nothing added for S1036023. S1036021 gets A7501300, case 52383XF5 (2 pcs). S1036022 gets A7501300, cases 52383XF6 F6 F7 F7. DELETED 6, INSERTED 6, NEW_LABELS 3. _H 11-NOV: 18 pcs, CASE 9, `'1'`. _H 10-NOV: 12 pcs, CASE 6, `'1'`, delivery 2026-11-16. PO_MAPPED_FLAG `'Y'` on all three (MAPPED 3). | BR-09-14; K3, K7 | | |
| R6 | No label at all | DS-09 | Delete all label rows of 5238 / 3. [Re-Map]. | Log 1, 2, 3.a, 4, 4.a, 5, then 5.b "Error found : No Data CaseLable Available for Supplier/Sub Code 5238, Supplier/Sub Plant 3, Palletize Code -", then 7. OK 0. _D, _H, order lines and label pool exactly as before the run. | BR-09-12, BR-09-18 | | |
| R7 | All labels used | DS-09 | Set USED_FLAG `'Y'` on all 12 labels. [Re-Map]. | Success, same PO assignment as R1. 12 new labels F5 to FG added (NEW_LABELS 12). Cases: ID1H6062 F5 F5; ID1H6144 F6; ID1H6171 F6 F7 F7; OS633334 F8; OS633359 F8 F9 F9 FA FA; S1036022 FB FB FC FC; S1036023 FD FD; 10-NOV OS633334 FE FE FF FF FG FG (prefix 52383X). | BR-09-11; K5, K6 | | |
| R8 | Two clicks at the same time | DS-09 | Start [Re-Map] in two sessions at the same moment (for a reliable test, add a temporary 5-second wait after the lock in the procedure). | One run ends SUCCESS. The other returns OK 0 with "Re-Map is already running." and writes nothing. | BR-09-19 | | |
| R9 | Access and errors of the action | DS-09 | (a) POST without antiforgery token; (b) user without XD10 role; (c) forced SQL error (for example the procedure renamed for the test). | (a), (b) refused. (c) ok false, message 7, a process ID, no SQL text on screen. | BR-09-21 | | |
| R10 | Button behaviour | DS-09 | Double click [Re-Map]. | One request only; loading shown; modal with the 8 messages of R1; browser console without errors. | BR-09-22 | | |

Progress:

- [ ] R1a
- [ ] R1b
- [ ] R1c
- [ ] R2
- [ ] R3
- [ ] R4
- [ ] R5
- [ ] R6
- [ ] R7
- [ ] R8
- [ ] R9
- [ ] R10

---

## Part 2. XD10 ASN Cross Dock Creation

Screens: (1) **Part List**: search criteria, grid of units, expand view per unit. (2) **Create ASN Cross Dock**: header, case grid, expand per case, buttons [Download Case Label], [Generate Case Label], [Submit ASN], [Back].

### 2.1 Business rules

**Users and access**

| ID | Rule | Ref |
|---|---|---|
| BR-10-01 | TMMIN user (company `'1000'`) sees all data and can Hold / Un-Hold Part and Case and Re-Map. A supplier user sees only units where its code is SUPPLIER_CD or SUB_SUPP_CD. The company code comes from the login session. | Glossary; XD10 A1 |
| BR-10-02 | Hold / Un-Hold / Re-Map buttons are not on the page for supplier users, and a direct call of those actions by a supplier is refused. All write actions are POST with the antiforgery token. | XD10 A1 |

**Search**

| ID | Rule | Ref |
|---|---|---|
| BR-10-03 | Criteria: Delivery Date (_H.DELIVERY_DATE, required, equals, default today), Route (_H.SUB_ROUTE_CD, contains), Rit (_H.SUB_ROUTE_SEQ, multi select, default All), Part No (contains), Submit ASN Status (multi select shown "CD - VALUE", default All). | |
| BR-10-04 | A unit is listed only if it has at least one piece not yet submitted. | |
| BR-10-05 | Order: XD10 A18. No data: M11 "MNSPSTD006E : No Data Found". [Clear] empties the grid and resets the criteria to the initial values. | XD10 A18 |

**Grid and button state**

| ID | Rule | Ref |
|---|---|---|
| BR-10-06 | Grid shows per unit: Customer Order Date, Supplier (`code-plant`), Sub Supplier (`code-plant` or `-`), Part No, Case QTY, Case QTY Readiness, Submit ASN Status ("0 - Not Yet Ready", "1 - Ready", "2 - Partial Ready"), Hold Status (`1 - Yes` / `2 - No`), Created By / Date, Changed By / Date. | XD10 D1; K9 |
| BR-10-07 | Case QTY Readiness = number of distinct case labels on pieces not submitted, held pieces included. | XD10 A4; K9 |
| BR-10-08 | Initial or search with no data: Hold Part, Un-Hold Part, Create ASN, Hold Case, Un-Hold Case disabled; Search, Clear, Re-Map (TMMIN) enabled. Search with data: all enabled. | |
| BR-10-09 | Paging buttons First / Prev / Next / Last / Go: one page all disabled; first page of several Next / Last / Go; middle page all; last page First / Prev / Go; no rows all disabled. | XD10 A17 |

**Expand**

| ID | Rule | Ref |
|---|---|---|
| BR-10-10 | Expand shows only pieces not submitted. | |
| BR-10-11 | TMMIN view: one row per case + customer order line; pieces without case shown per order line in groups of PCS_CASE. Order: rows with case by case then customer order, then rows without case by customer order, detailed item, serial. Columns: Case No, QTY, Remaining QTY, Destination "code - name", Customer Order No, Order QTY, PO No, PO Status (Ready / Not Ready), Hold Status. | XD10 A3; K9 |
| BR-10-12 | QTY = sum of PO_QTY, so a row without PO shows QTY 0 and Remaining = its pieces. | XD10 A2 |
| BR-10-13 | Supplier view: only pieces with PO and manifest and not held; one row per case, ordered by case. Columns: Case No, QTY, Remaining QTY, PO No, PO Status. | K9 |

**Hold / Un-Hold Part and Case**

| ID | Rule | Ref |
|---|---|---|
| BR-10-14 | Hold writes `'1'`, Un-Hold writes NULL; screen shows `1 - Yes` / `2 - No`. | XD10 D1 |
| BR-10-15 | [Hold Part] / [Un-Hold Part]: needs a ticked unit; confirm M02 / M03 (one line per ticked unit); applies to ORDER_DT + part for all suppliers. | |
| BR-10-16 | [Hold Case] / [Un-Hold Case]: needs a ticked TMMIN expand row with case; confirm M04 / M05; applies only to the not-submitted pieces of that customer order in that case. Other customer orders in the same case stay free. | XD10 D2 |
| BR-10-17 | Nothing ticked: M01. After success: M18 and search again. | |
| BR-10-18 | A held part stays visible (`1 - Yes`) for all users but none of its cases can be used in Create ASN or Submit ASN until Un-Hold Part. | XD10 D3 |

**Re-Map**

| ID | Rule | Ref |
|---|---|---|
| BR-10-19 | TMMIN only. Confirm M16; on Yes run XD09 (new process ID, login user), show its log and counts in a modal, then search again. Held and submitted pieces are kept. | XD10 A1; BR-09-14, BR-09-15 |

**Create ASN**

| ID | Rule | Ref |
|---|---|---|
| BR-10-20 | Needs at least one ticked expand row with a case label (rows without case cannot be used), else M01. Ticking a row selects its whole case. | XD10 A5 |
| BR-10-21 | Checks in order: (1) no selected case belongs to a held unit, else M12; (2) one supplier / sub supplier and one route / rit, else M13; (3) every selected case still has a piece with PO, not submitted, not held, else M14; (4) confirm M06. Nothing is saved yet. | XD10 D3; XD10 A5 |
| BR-10-22 | Create ASN header: ASN No blank; Supplier; Sub Supplier; Delivery Date = _H.DELIVERY_DATE of the first selected unit in grid order (changeable); Route / Rit; Delivery QTY; Case QTY. Grid per case (Case No, Part No, PCS QTY); expand per case per PO No / Manifest No / Manifest Item / PO Qty. | XD10 A6; XD10 A7; K9 |
| BR-10-23 | A case is used without its held, submitted and no-PO pieces. | XD10 A5 |

**Generate / Download Case Label**

| ID | Rule | Ref |
|---|---|---|
| BR-10-24 | [Generate Case Label]: for every case whose label is used in an ASN, take a free label of the same supplier / plant (lowest sequence) and move the not-submitted pieces to it. Success M10 and the new case shown; no free label M09, nothing changed; nothing to change M17. No new sequence is created here. | XD10 A13 |
| BR-10-25 | [Download Case Label]: one PDF, one A6 label per case. | XD10 A16 |

**Submit ASN**

| ID | Rule | Ref |
|---|---|---|
| BR-10-26 | Label check first: a case whose label has USED_FLAG `'1'` and ASN_LAST_SEQ filled gives M07 (first such case in case order) and stops. Then confirm M08 with the list of cases and distinct PO numbers. | |
| BR-10-27 | Recheck at save: if any piece became submitted, held, without PO, its unit held, or the case is gone: M14, nothing saved. | XD10 A14 |
| BR-10-28 | ASN No by K10. One ASN per submit. | XD10 A9 |
| BR-10-29 | One sub manifest per PO manifest of the pieces, numbered by K11. ASN detail rows by K12. | XD10 A10; K11; K12 |
| BR-10-30 | Delivered qty is cumulative (K13). | XD10 D4 |
| BR-10-31 | Labels used get USED_FLAG `'1'` and ASN_LAST_SEQ = ASN No; pieces get ALREADY_SUBMIT_STS `'1'`, ASN_NO and their SUB_MANIFEST_NO; their order lines get PO_MAPPED_FLAG `'1'`. _H is not changed. | XD10 A8; K8 |
| BR-10-32 | Two submits at the same time run one after the other: ASN and sub manifest numbers stay unique. | XD10 A15 |
| BR-10-33 | After save: M15, back to Part List, search again. | |
| BR-10-34 | Every write button sends one request per click (double click safe); the browser console shows no errors. | |

### 2.2 Messages

| Id | Type | Text | When |
|---|---|---|---|
| M01 | Error | Please select at least 1 record data! | Hold / Un-Hold / Create ASN without a tick |
| M02 | Confirm | Are you sure to hold Order Date {OrderDate} and Part No {PartNo} | [Hold Part] |
| M03 | Confirm | Are you sure to un-hold Order Date {OrderDate} and Part No {PartNo} | [Un-Hold Part] |
| M04 | Confirm | Are you sure to hold Case No {CaseNo} | [Hold Case] |
| M05 | Confirm | Are you sure to un-hold Case No {CaseNo} | [Un-Hold Case] |
| M06 | Confirm | Are you sure to create ASN? | [Create ASN] |
| M07 | Error | Case Label {CaseNo} still used on ASN No {ASNNo}. Please Generate New Case Label! | [Submit ASN] label check |
| M08 | Confirm | Are you sure to submit ASN No from Case No {CaseNo} and PO No {PONo}? | [Submit ASN] |
| M09 | Error | Case No not available for create ASN Please contact TMMIN team | [Generate Case Label] without a free label |
| M10 | Info | Case Lable Already update and available | [Generate Case Label] done (spelling intended) |
| M11 | Info | MNSPSTD006E : No Data Found | Search without data |
| M12 | Error | Part No {PartNo} Order Date {OrderDate} is on hold. Please select other records. | Create ASN on a held unit (XD10 D3) |
| M13 | Error | One ASN is for one Supplier / Sub Supplier and one Route / Rit. Please select other records. | Create ASN across suppliers or route / rit (XD10 A5) |
| M14 | Error | Some orders have changed. Please search and create the ASN again. | Create ASN check 3, or submit recheck (XD10 A14) |
| M15 | Info | ASN {ASNNo} is submitted. | Submit done |
| M16 | Confirm | Are you sure to re-map customer orders and PO? | [Re-Map] |
| M17 | Info | All case labels are available. | [Generate Case Label] with nothing to change |
| M18 | Info | Data is saved. | Hold / Un-Hold done |

### 2.3 Test cases: Search and grid

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| S1 | TMMIN search | DS-10 | Login TMMIN, Delivery Date 2026-11-16, [Search]. | 1 unit: 2026-11-10, 0005-X, 5238-3, 52119BZV60, Case QTY 6, Readiness 3, "2 - Partial Ready", Hold "2 - No". | BR-10-03, BR-10-06, BR-10-07; K9 | | |
| S2 | TMMIN other date | DS-10 | Login TMMIN, Delivery Date 2026-11-10, [Search]. | 1 unit: 2026-11-11, Case QTY 9, Readiness 9, "1 - Ready", "2 - No". | BR-10-06, BR-10-07; K9 | | |
| S3 | Sub supplier sees its data | DS-10 | Login 5238, Delivery Date 2026-11-16. | Same as S1. | BR-10-01 | | |
| S4 | Supplier sees its data | DS-10 | Login 0005, Delivery Date 2026-11-16. | Same as S1. | BR-10-01 | | |
| S5 | Other supplier sees nothing | DS-10 | Login 5011, Delivery Date 2026-11-16. | No data: M11. | BR-10-01, BR-10-05 | | |
| S6 | Filter Submit ASN Status | DS-10 | TMMIN, Delivery Date 2026-11-16, Submit ASN Status "1 - Ready" only. | No data: M11 (the unit is "2"). | BR-10-03 | | |
| S7 | Route contains | DS-10 | TMMIN, Delivery Date 2026-11-16, Route `D0`. | 1 unit (SD03 contains D0). | BR-10-03 | | |
| S8 | Supplier buttons | DS-10 | Login 5238, any search. | Hold Part / Un-Hold Part / Hold Case / Un-Hold Case / Re-Map buttons are not on the page. | BR-10-02 | | |
| S9 | Button state and Clear | DS-10 | TMMIN: open screen; search 2026-11-16 (data); search 2026-11-17 (no data); [Clear]. | *(from rule)* Initial and no data: Hold Part, Un-Hold Part, Create ASN, Hold Case, Un-Hold Case disabled; Search, Clear, Re-Map enabled. With data: all enabled. [Clear] empties grid and resets Delivery Date to today, other criteria blank / All. | BR-10-05, BR-10-08 | | |
| S10 | Paging | DS-10 plus extra units (see note) | Search a delivery date with more units than one page; move First / Prev / Next / Last / Go. | *(from rule)* Paging buttons enabled as BR-10-09. | BR-10-09 | | |

Note S10: the page size is the standard of the other NSP screens and is not in the source. Build enough units by copying the _H row of 2026-11-10 (and its _D rows) with other ORDER_DT values and the same DELIVERY_DATE 2026-11-16. Only button states are checked, so no other numbers are needed.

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

### 2.4 Test cases: Expand

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| E1 | TMMIN expand, unit 2026-11-10 | DS-10 | TMMIN, Delivery Date 2026-11-16, expand the unit. | 6 rows in this order (Case / QTY / Rem / Destination / Cust. Order / Order QTY / PO / PO Status / Hold):<br>1. 52383XEY / 2 / 0 / 9104051 - TOYOTA MOTOR SALES USA / OS633334 / 2 / A7501286 / Ready / 2 - No<br>2. 52383XF2, same values<br>3. 52383XF4, same values<br>4. (blank) / 0 / 2 / 9790110 - TOYOTA MOTOR CORPORATION / S1036021 / 2 / (blank) / Not Ready / 2 - No<br>5. (blank) / 0 / 2 / 9790110 - TOYOTA MOTOR CORPORATION / S1036022 / 2 / (blank) / Not Ready / 2 - No<br>6. same as row 5 | BR-10-11, BR-10-12; K9 | | |
| E2 | TMMIN expand, unit 2026-11-11 | DS-10 | TMMIN, Delivery Date 2026-11-10, expand the unit. | 11 rows (Case / Customer Order / QTY): 2N / ID1H6062 / 2; B9 / ID1H6144 / 1; B9 / ID1H6171 / 1; DZ / ID1H6171 / 2; EA / OS633334 / 1; EA / OS633359 / 1; EB / OS633359 / 2; EJ / OS633359 / 2; EP / S1036022 / 2; ET / S1036022 / 2; EU / S1036023 / 2 (prefix 52383X). | BR-10-11 | | |
| E3 | Supplier expand | DS-10 | Login 5238, expand both units (two searches). | Unit 2026-11-10: 3 rows, 52383XEY, 52383XF2, 52383XF4, each QTY 2, Rem 0, A7501286, Ready. Unit 2026-11-11: 9 rows, one per case (2N, B9, DZ, EA, EB, EJ, EP, ET, EU); 52383XB9 and 52383XEA QTY 2. | BR-10-13; K9 | | |

Progress:

- [ ] E1
- [ ] E2
- [ ] E3

### 2.5 Test cases: Hold, un-hold, re-map

Start from DS-10 and run H1 to H8 in order on the same data. Unit 2026-11-11 is found with Delivery Date 2026-11-10.

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| H1 | Supplier cannot hold | DS-10 | Supplier 5238 sends the HoldCase action directly (POST with its own session) for 52383XEA / OS633334. | Refused (not TMMIN); nothing changed. | BR-10-02 | | |
| H2 | Hold one customer order in a shared case | State after H1 | TMMIN ticks 52383XEA / OS633334 of unit 2026-11-11, [Hold Case], Yes. | M04, then M18. Exactly 1 _D row changes: 2026-11-11 OS633334 item 0005 SEQ 0001 gets HOLD_STS `'1'`. TMMIN expand: that row `1 - Yes`, 52383XEA / OS633359 `2 - No`. Supplier expand: 52383XEA QTY 1. Grid Readiness stays 9. | BR-10-14, BR-10-16, BR-10-07, BR-10-13 | | |
| H3 | Nothing ticked | State after H2 | TMMIN [Hold Case] with nothing ticked. | M01. | BR-10-17 | | |
| H4 | Hold Part | State after H3 | TMMIN ticks unit 2026-11-11, [Hold Part], Yes. | _H 2026-11-11 HOLD_STS `'1'`; grid Hold `1 - Yes` for TMMIN and supplier. *(from rule)* confirm M02 "Are you sure to hold Order Date 2026-11-11 and Part No 52119BZV60", then M18. | BR-10-15, BR-10-18 | | |
| H5 | Create ASN on held part | State after H4 | Supplier 5238 ticks 52383X2N of unit 2026-11-11, [Create ASN]. | M12 "Part No 52119BZV60 Order Date 2026-11-11 is on hold. Please select other records." | BR-10-18, BR-10-21 | | |
| H6 | Un-Hold Part | State after H5 | TMMIN ticks unit 2026-11-11, [Un-Hold Part], Yes. Then repeat H5. | HOLD_STS NULL; H5 now opens the Create ASN screen (leave it with [Back]; nothing is saved). *(from rule)* confirm M03, then M18. | BR-10-15 | | |
| H7 | Re-Map keeps held piece | State after H6 | TMMIN [Re-Map], Yes. | M16 asked. XD09 runs; log shows 4.b "Error found : Data PO Supplier not exist" (every PO line has open qty 0, K3). *(computed)* Log 1, 2, 3.a, 4, 4.b, 7. The held piece of H2 is unchanged. | BR-10-19, BR-09-14 | | |
| H8 | Un-Hold Case | State after H7 | TMMIN ticks 52383XEA / OS633334, [Un-Hold Case], Yes. | That piece HOLD_STS NULL. *(from rule)* confirm M05, then M18. | BR-10-16 | | |

Progress:

- [ ] H1
- [ ] H2
- [ ] H3
- [ ] H4
- [ ] H5
- [ ] H6
- [ ] H7
- [ ] H8

### 2.6 Test cases: Create ASN, labels, submit

System date 2026-11-15 10:00:00 for all cases. C3 → C9 run in order on the same data; C10 → C11 in order; the others start from DS-10.

| ID | Scenario | Start data | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|---|
| C1 | Two units, same supplier and route | DS-10 | Supplier 5238 ticks 52383X2N (unit 2026-11-11) and 52383XEY (unit 2026-11-10), [Create ASN], Yes. (See Part 3 (iii).) | Both units are 0005-X / 5238-3, SD03 / 1, so the Create ASN screen opens: Supplier 0005-X, Sub Supplier 5238-3, Delivery Date 2026-11-10 (unit 2026-11-11 is first in grid order), Rit 1, Route SD03, Delivery QTY 4, Case QTY 2. | BR-10-21, BR-10-22; K9 | | |
| C2 | Only rows without case | DS-10 | Delivery Date 2026-11-16, tick only (blank) rows of unit 2026-11-10, [Create ASN]. The source names supplier 5238, but the supplier view has no rows without case (BR-10-13): use the TMMIN view (see Part 3 (iii)). | M01. | BR-10-20 | | |
| C3 | Create ASN screen content | DS-10 | Supplier 5238, Delivery Date 2026-11-16, ticks 52383XEY, 52383XF2, 52383XF4 of unit 2026-11-10, [Create ASN], Yes. | Header: ASN No blank, Supplier 0005-X, Sub Supplier 5238-3, Delivery Date 2026-11-16, Rit 1, Route SD03, Delivery QTY 6, Case QTY 3. Grid: 52383XEY 2, 52383XF2 2, 52383XF4 2 (part 52119BZV60). Expand of each: A7501286 / 3X26WA67 / 0003 / 2. | BR-10-22; K9 | | |
| C4 | Label used in another ASN | State after C3 (screen open) | In SQL set label 5238/3/X/`EY` to USED_FLAG `'1'`, ASN_LAST_SEQ `5238301B26001`. [Submit ASN]. | M07 "Case Label 52383XEY still used on ASN No 5238301B26001. Please Generate New Case Label!"; nothing saved. | BR-10-26 | | |
| C5 | No free label | State after C4 | [Generate Case Label]. | M09; nothing changed (all 12 labels are on _D rows, so none is free). | BR-10-24 | | |
| C6 | Generate new label | State after C5 | In SQL insert a free label: 5238 / 3 / X / `F5`, USED_FLAG NULL, ASN_LAST_SEQ NULL. [Generate Case Label]. | M10. The 2 _D rows of 52383XEY now have CASE_NO 52383XF5. Screen shows 52383XF5 instead of 52383XEY. | BR-10-24 | | |
| C7 | Submit ASN | State after C6 | [Submit ASN], Yes. | M08 asked with cases 52383XF2, 52383XF4, 52383XF5 and PO A7501286. ASN No 5238315B26001 (K10). **ASN header** (1 row): SUB_MANIFEST_NO 3X26WA6701 (K11), MANIFEST_NO 3X26WA67, ASN_NO / INVOICE_NO 5238315B26001, PO_NO A7501286, 0005 / X / 5238 / 3, TOTAL_ITEM 3, TOTAL_QTY 6, DELIVERY_DT_ORI 2026-11-16, DELIVERY_DT_ADJUST / SHIPPING_DT / SUB_ROUTE_DT 2026-11-16, SD03 / 1, arrival 2026-11-16 08:00, depart 2026-11-16 08:30, FTP_FLAG 0, STATUS 0, SEND_ASN_FLAG M, MANIFEST_LAST_SEQ 01, CASE / ITEM / QTY delivered 3 / 3 / 6. **ASN detail** (3 rows): 0001 52383XF2, 0002 52383XF4, 0003 52383XF5; each MANIFEST_ITEM 0003, PO_NO A7501286, PO_ITEM 0003, PO_QTY 6, DELIVERY_QTY 2, KANBAN_NO K521, PART_BARCODE 3X26WA670003, RECEIVE_PLANT_NAME SUNTER 1, STATUS 0 (K12, K14). **Updates:** PO line 3X26WA67 / 0003 DELIVERY_QTY 6, REMAIN_QTY 0; manifest 3X26WA67 TOTAL_QTY_DELIVERY 6, TOTAL_QTY_REMAIN 0 (K13). Labels F2, F4, F5: USED_FLAG `'1'`, ASN_LAST_SEQ 5238315B26001; EY stays as set in C4. The 6 pieces of 10-NOV OS633334: ALREADY_SUBMIT_STS `'1'`, ASN_NO 5238315B26001, SUB_MANIFEST_NO 3X26WA6701. Order line 10-NOV OS633334 0094: PO_MAPPED_FLAG `'1'`. _H unchanged. Screen: M15 "ASN 5238315B26001 is submitted.", back to Part List. | BR-10-28 to BR-10-31, BR-10-33 | | |
| C8 | Part List after submit | State after C7 | TMMIN, Delivery Date 2026-11-16, [Search], expand. | Unit 2026-11-10 still listed (S1036021 / S1036022 not submitted): Case QTY 6, Readiness 0, "2 - Partial Ready". TMMIN expand shows only the 3 blank rows. | BR-10-04, BR-10-07, BR-10-10; K9 | | |
| C9 | Re-Map after submit | State after C8 | TMMIN [Re-Map], Yes. | XD09 ends with 4.b. Open qty of A7501286 is 0 (REMAIN_QTY 0 − not-submitted PO_QTY 0, K3). | BR-09-05, BR-10-30 | | |
| C10 | First ASN on a PO line | DS-10 | Supplier 5238, Delivery Date 2026-11-10, ticks 52383X2N (unit 2026-11-11), [Create ASN], Yes, [Submit ASN], Yes. | ASN 5238315B26001, SUB_MANIFEST_NO 3X26W49501. PO line 3X26W495 / 0001: DELIVERY_QTY 2, REMAIN_QTY 10. Manifest 3X26W495: TOTAL_QTY_DELIVERY 2, TOTAL_QTY_REMAIN 10. | BR-10-28 to BR-10-30; K10, K11, K13 | | |
| C11 | Second ASN, same PO line | State after C10 | Supplier 5238 submits case 52383XB9 the same way. | ASN 5238315B26002, SUB_MANIFEST_NO 3X26W49502 (MANIFEST_LAST_SEQ 02). PO line: DELIVERY_QTY 4, REMAIN_QTY 8. Manifest: TOTAL_QTY_DELIVERY 4, TOTAL_QTY_REMAIN 8. | BR-10-29, BR-10-30; K10, K11, K13 | | |
| C12 | Two submits at once | DS-10 | Session 1 opens Create ASN with 52383X2N, session 2 with 52383XB9 (both manifest 3X26W495); both click [Submit ASN], Yes at the same time. | Both succeed with different ASN No and SUB_MANIFEST_NO. *(computed, K10/K11)* In either order: one gets 5238315B26001 / 3X26W49501, the other 5238315B26002 / 3X26W49502; PO line 3X26W495 / 0001 ends with DELIVERY_QTY 4, REMAIN_QTY 8. | BR-10-32 | | |
| C13 | Hold after Create ASN | DS-10 | Session 1 (supplier 5238) opens Create ASN with 52383XEP; TMMIN then holds 52383XEP / S1036022 ([Hold Case]); session 1 [Submit ASN], Yes. | M14; nothing saved. | BR-10-27 | | |
| C14 | One ASN, one supplier / route | DS-10 + setup | Test setup (tester-built, not in the source): in SQL set _H 2026-11-10 SUB_ROUTE_SEQ to `2`. Supplier 5238 ticks 52383X2N (unit 2026-11-11) and 52383XEY (unit 2026-11-10), [Create ASN]. | *(from rule)* M13 "One ASN is for one Supplier / Sub Supplier and one Route / Rit. Please select other records." | BR-10-21 | | |
| C15 | Nothing to regenerate | DS-10 | Open the C3 screen (all labels USED_FLAG NULL), [Generate Case Label]. | *(from rule)* M17 "All case labels are available."; nothing changed. | BR-10-24 | | |
| L1 | Download Case Label | DS-10 | On the C3 screen, [Download Case Label]. | One PDF with 3 labels (52383XEY, 52383XF2, 52383XF4), each A6 portrait with "TMMIN - SP EXPORT", Code 128 barcode of the case no, the case no in large text, dock E1, "Printed: dd/MM/yyyy HH:mm:ss". A scanner reads the case no back. | BR-10-25 | | |
| B1 | Browser checks | Any | Run the cases above from the screen. | Double click on a write button sends one request; no console errors; suppliers never see Hold / Un-Hold / Re-Map; direct POST of a TMMIN action by a supplier is refused. | BR-10-02, BR-10-34 | | |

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
- [ ] C13
- [ ] C14
- [ ] C15
- [ ] L1
- [ ] B1

---

## Part 3. Open items (not yet decided: do not test as pass/fail)

### (i) Proposed validation of Hold Case on button [Create ASN]

**Background.** A held case can be at the first, a middle or the last sequence of an order. When the held case is at the first or a middle sequence, the READY rows above and below it can still be used for Create ASN, while their order number mapping is no longer valid (Re-Map is needed). If the ASN is still created, the D/S team has extra work on D+1 to change the order number (XD11 Change Order No).

**Example (3 rows).**

| Seq | Case | Mapped to order | After hold of CASE-02 |
|---|---|---|---|
| 1 | CASE-01 | ORD-1 | READY, mapping still valid |
| 2 | CASE-02 | ORD-2 | HELD |
| 3 | CASE-03 | ORD-3 | READY, but should now go to ORD-2: mapping not valid |

**Proposal.** On [Create ASN], block when the same PO No has a _D row with:

```sql
ISNULL(PO_NO, '') <> '' AND HOLD_STS = '1' AND ISNULL(ALREADY_SUBMIT_STS, '') <> '1'
```

If such a row exists, Re-Map has not been run yet. (Values follow this document: hold `'1'`, submitted `'1'`. The scope is per related PO No, not the whole table.)

**Not decided yet.**

- Whether a hold at the last sequence (where no later READY row is affected) is also blocked.
- What releases the block: Re-Map or Un-Hold. Today XD09 D1 says Re-Map does not change held rows: a held row keeps its PO No, so with this rule as written Re-Map alone would not release the block.
- Message text and message ID.

### (ii) Web prototype does not follow this logic yet

- `app/src/features/asnCrossdock/xd10.ts` writes and reads hold as `'Y'`; this document uses `'1'` (XD09 D1, XD10 D1).
- `app/src/features/asnCrossdock/xd09.ts` deletes held rows on Re-Map; this document keeps them (XD09 D1, XD09 A7).

So test against this document, not against the web prototype. Results from the prototype on hold and re-map are not valid for pass/fail.

### (iii) Test data notes

- C1 and C14 tick cases of two units whose delivery dates differ (unit 2026-11-11 has 2026-11-10, unit 2026-11-10 has 2026-11-16), while the search shows one delivery date at a time. The source does not say how both are ticked in one screen. If the screen cannot hold both, run the Create ASN check of these cases directly on the Create ASN check procedure with the two case numbers, and note it in **Actual**.
- C2: the source runs it as supplier 5238, but the supplier view shows no rows without case, so the rows can only be ticked in the TMMIN view.
- C14 and S10 need data that the source does not give; the setup written in those rows is a tester choice and has no effect on other test cases (start them from DS-10).
