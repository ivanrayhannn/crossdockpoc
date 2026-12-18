# XD09 / XD10 business logic: test checklist

Version: 18-Dec-2026.

## How to use this checklist

**Purpose.** A short summary of the business rules of XD09 (Mapping Customer Order PO, button [Re-Map]) and XD10 (ASN Cross Dock Creation), and a checklist of test cases for manual testing by the business system analyst.

**Sources (the only source of truth).** All rules and expected results below come from the two merged build briefs:

- `deliverables/dev_brief/XD09_Dev_Brief_NET48_MVC5.md` (sections 2.1-2.6 and 4)
- `deliverables/dev_brief/XD10_Dev_Brief_NET48_MVC5.md` (sections 2.1-2.5 and 4)

Test against the briefs, not against the web prototype (see Open items, (ii)).

**How to fill it in.**

1. Load the test data named in each part (XD09 section 2.2, XD10 section 3.2) before each group of tests.
2. Run the steps of a test case. Write what you see in **Actual**.
3. Write `Pass` or `Fail` in **Pass/Fail**, and tick the case ID in the **Progress** list under the table when the case is done.
4. An expected result marked *(from rule)* has no number in the brief: judge it against the rule named in **Rule ref**.
5. Do not mark the items under "Open items" as pass or fail.

Short names used below:

- **_H** = TB_R_INSTRUCTION_H (one row per unit = order date + part + supplier + plant; one grid row).
- **_D** = TB_R_INSTRUCTION_D (one row per piece).
- **Order line** = a row of TB_R_H0253_ORDER_CONTROL_PRE. **PO line** = a row of TB_R_PRA_DAILY_ORDER_PART on a cross-dock manifest.
- **Label pool** = TB_R_CASE_LABEL_LAST_SEQ. CASE_NO = owner code + plant + palletize code + 2-character sequence, for example `52383XEY`.
- **Held** = HOLD_STS `'1'`. **Submitted** = ALREADY_SUBMIT_STS `'1'`.

---

## 1. XD09 Mapping Customer Order and PO

### 1.1 Business rules

| ID | Rule | Ref |
|---|---|---|
| BR-09-01 | XD09 runs only from button [Re-Map] on XD10, TMMIN users only. There is no scheduler. | XD09 sec. 1; XD10 A1 |
| BR-09-02 | It reads order lines with ORDER_STATUS `'7'` and PO_MAPPED_FLAG empty. None found: log 3.b "Error found : Data order customer not exist", run ends with ERROR, nothing changes. | XD09 sec. 2.1 step 2 |
| BR-09-03 | Cancel check: when GTOPAS cancelled an order line (UPD_STATUS `'2'`), its pieces are deleted from _D, except submitted or held pieces. | XD09 sec. 2.1 step 3; A1 |
| BR-09-04 | Only cross-dock PO lines (CROSS_DOCK_FLAG `'X'`) of the same part are used, oldest PO first (PO date, then PO No, then manifest item). No PO line with open qty: log 4.b "Error found : Data PO Supplier not exist", run ends with ERROR. | XD09 sec. 2.1 step 4 |
| BR-09-05 | Open qty of a PO line = remaining qty of the PO line minus the pieces already given to it that are not submitted (held pieces count as used). | XD09 sec. 2.4.1; D1 |
| BR-09-06 | Order lines are mapped newest order date first, then customer order no, detailed item no, serial no, destination (ascending). | XD09 D5 |
| BR-09-07 | No split: a whole order line goes to the first PO line with enough open qty. If no PO line has enough, the line is written without PO (Not Ready) and stays unmapped for the next run. | XD09 D3 |
| BR-09-08 | One _D row per piece. With PO: PO qty 1, remaining 0, PO status Ready, case label filled. Without PO: PO qty 0, remaining 1, Not Ready, no case label. | XD09 sec. 2.4.2 |
| BR-09-09 | Cases are filled PCS_CASE pieces at a time per unit, and a case runs on into the next order line of the same unit (example: ID1H6144 and the first piece of ID1H6171 share one case). | XD09 sec. 2.4.2 |
| BR-09-10 | Label owner = the sub supplier of the manifest when there is one, else the supplier. A free label (not used in an ASN and on no _D row) with the lowest sequence is used first. | XD09 D2 (a); A2 |
| BR-09-11 | Owner has labels but none free: a new label is added with the next base-36 sequence (for example EZ to F0, F4 to F5, F9 to FA). | XD09 D2 (b); sec. 2.4.3 |
| BR-09-12 | Owner has no label at all: error 5.b "No Data CaseLable Available for Supplier/Sub Code {code}, Supplier/Sub Plant {plant}, Palletize Code -", whole run rolled back. Sequence past ZZ: error 5.b "Case label sequence is full for ...", rolled back. | XD09 D2 (c); A10; A11 |
| BR-09-13 | PCS_CASE comes from the part candidate master for the month of the order date. Missing, empty or 0: error 5.b "No PCS_CASE for part {part} period {period}", rolled back. | XD09 A6 |
| BR-09-14 | Held pieces (HOLD_STS `'1'`) are never deleted or re-mapped: they keep PO, case label and sequence, and their qty stays counted on the PO line. If a held order line is read again, only the not-held pieces are added. | XD09 D1; A7 |
| BR-09-15 | Submitted pieces are never changed by XD09. | XD09 sec. 0.1; D1 |
| BR-09-16 | _H per unit is rebuilt: total pieces; Case = pieces / PCS_CASE rounded up; Submit ASN Status `'0'` no piece with PO, `'1'` all with PO, `'2'` some; delivery date and route from the manifest with the oldest PO of the unit; a part hold (HOLD_STS) is kept. | XD09 sec. 2.5; A3; A5 |
| BR-09-17 | Order lines whose pieces all got a PO get PO_MAPPED_FLAG `'Y'`. | XD09 sec. 2.1 step 8 |
| BR-09-18 | All or nothing: any error between step 3 and step 8 rolls back every change; the log still shows the error. | XD09 sec. 2.1 step 9 |
| BR-09-19 | Two clicks at the same time: only one runs; the other gets "Re-Map is already running." and writes nothing (no log). | XD09 A9 |
| BR-09-20 | The order line hold flag (HOLD_FLAG) of GTOPAS is not checked. | XD09 A8 |

### 1.2 Test data (prerequisite)

Part `52119BZV60`, PCS_CASE 2 (period 202611).

| Data | Content |
|---|---|
| Order lines | 10 lines: 7 of 2026-11-11 (ID1H6062 2, ID1H6144 1, ID1H6171 3, OS633334-0005 1, OS633359 5, S1036022 4, S1036023 2 pcs) and 3 of 2026-11-10 (OS633334-0094 6, S1036021 2, S1036022 4 pcs). All ORDER_STATUS `'7'`, PO_MAPPED_FLAG empty. |
| PO lines | Supplier 0005-X, sub supplier 5238-3, route SD03: A7501272 (manifest 3X26W495, 12 pcs, delivery 2026-11-10), A7501275 (3X26W638, 6 pcs, 2026-11-11), A7501286 (3X26WA67, 6 pcs, 2026-11-16). |
| Label pool | 12 free labels of 5238 / 3 / X: 2N, B9, DZ, EA, EB, EJ, EP, ET, EU, EY, F2, F4. |
| Extra PO (R3, R5) | A7501300 (manifest 3X26WD01, 6 pcs, PO date 2026-11-12, delivery 2026-11-18, rit 2). |
| Fresh state | _H and _D empty. |

### 1.3 Test cases

| ID | Scenario | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|
| R1a | Order of reading | Fresh data, run XD09 (debug or check the result order). | Order lines in this order: ID1H6062, ID1H6144, ID1H6171, OS633334 (0005), OS633359, S1036022, S1036023 (11-NOV), then OS633334 (0094), S1036021, S1036022 (10-NOV). PO lines A7501272, A7501275, A7501286 with open qty 12, 6, 6. | BR-09-04, BR-09-06 | | |
| R1b | First mapping: _D | Fresh data, TMMIN clicks [Re-Map]. | 30 _D rows. A7501272 (12) goes to the first five 11-NOV lines (2+1+3+1+5); A7501275 (6) to S1036022 and S1036023; A7501286 (6) to 10-NOV OS633334. 10-NOV S1036021 and S1036022 have no PO (6 pieces, no case). Case labels: ID1H6062 2N 2N; ID1H6144 B9; ID1H6171 B9 DZ DZ; OS633334 EA; OS633359 EA EB EB EJ EJ; S1036022 EP EP ET ET; S1036023 EU EU; 10-NOV OS633334 EY EY F2 F2 F4 F4 (prefix 52383X). No new label in the pool. | BR-09-07 to BR-09-10 | | |
| R1c | First mapping: _H, flags, counts | Same run as R1b. | _H 2026-11-11: 18 pcs, Case 9, delivery 2026-11-10, SD03 / 1, status '1', hold empty. _H 2026-11-10: 12 pcs, Case 6, delivery 2026-11-16, SD03 / 1, status '2', hold empty. PO_MAPPED_FLAG 'Y' on the 7 lines of 11-NOV and 10-NOV OS633334; empty on 10-NOV S1036021 and S1036022. Counts: orders 10, cancelled-deleted 0, deleted 0, inserted 30, with PO 24, without PO 6, mapped 8, new labels 0. Log 1, 2, 3.a, 4, 4.a, 5, 5.a, 6; status SUCCESS. Modal shows the 8 messages; grid shows the 2 units. | BR-09-16, BR-09-17 | | |
| R2 | Cancel from GTOPAS | After R1. Set UPD_STATUS '2' on 11-NOV S1036023. [Re-Map]. | The 2 pieces of 11-NOV S1036023 are deleted (cancelled-deleted 2). Orders read 2 (10-NOV S1036021, S1036022); deleted 6, inserted 6. S1036021 gets A7501275 with case 52383XEU on both pieces (freed by the cancel). S1036022 stays without PO. _H 11-NOV: 16 pcs, Case 8, status '1', delivery 2026-11-10. _H 10-NOV: 12 pcs, Case 6, status '2', delivery 2026-11-11. PO_MAPPED_FLAG 'Y' on S1036021 (mapped 1). Log ends with 6. | BR-09-03, BR-09-05, BR-09-16 | | |
| R3 | New PO arrives | After R2. Add PO A7501300. [Re-Map]. | Orders read 1 (10-NOV S1036022). It gets A7501300 on 4 pieces, cases 52383XF5, F5, F6, F6. New labels F5 and F6 added (new labels 2). _H 10-NOV: 12 pcs, Case 6, status '1', delivery 2026-11-11. PO_MAPPED_FLAG 'Y' (mapped 1). | BR-09-11 | | |
| R4 | Nothing left to map | After R3, no change. [Re-Map]. | Log 1, 2, 3.b, 7; status ERROR; OK 0. No change in _D, _H, order lines or label pool. | BR-09-02 | | |
| R5 | Held case is kept | Fresh data, run R1. Hold the 2 pieces of 11-NOV S1036023 (HOLD_STS '1'), clear PO_MAPPED_FLAG of that line, add PO A7501300. [Re-Map]. | Orders read 3 (S1036023 11-NOV, S1036021 and S1036022 10-NOV). The 2 held pieces unchanged (A7501275, 52383XEU, seq 0001-0002, hold '1'); nothing added for S1036023. S1036021 gets A7501300, case 52383XF5 (2 pcs). S1036022 gets A7501300, cases 52383XF6 F6 F7 F7. Deleted 6, inserted 6, new labels 3. _H 11-NOV: 18 pcs, Case 9, status '1'. _H 10-NOV: 12 pcs, Case 6, status '1', delivery 2026-11-16. PO_MAPPED_FLAG 'Y' on all three (mapped 3). | BR-09-14 | | |
| R6 | No label at all | Fresh data, delete all labels of 5238 / 3. [Re-Map]. | Log 1, 2, 3.a, 4, 4.a, 5, then 5.b "Error found : No Data CaseLable Available for Supplier/Sub Code 5238, Supplier/Sub Plant 3, Palletize Code -", then 7. OK 0. _D, _H, order lines and label pool exactly as before. | BR-09-12, BR-09-18 | | |
| R7 | All labels used | Fresh data, set USED_FLAG 'Y' on all 12 labels. [Re-Map]. | Success, same PO assignment as R1. 12 new labels F5 to FG added (new labels 12). Cases in order: ID1H6062 F5 F5; ID1H6144 F6; ID1H6171 F6 F7 F7; OS633334 F8; OS633359 F8 F9 F9 FA FA; S1036022 FB FB FC FC; S1036023 FD FD; 10-NOV OS633334 FE FE FF FF FG FG (prefix 52383X). | BR-09-11 | | |
| R8 | Two clicks at the same time | Fresh data. Start [Re-Map] in two sessions at the same moment. | One run ends SUCCESS. The other returns OK 0 with "Re-Map is already running." and writes nothing. | BR-09-19 | | |
| R9 | Access and errors of the button | (a) POST without antiforgery token; (b) user without XD10 role; (c) forced SQL error. | (a), (b) refused. (c) ok false, message 7, a process ID, no SQL text on screen. | XD09 sec. 3.3, step 6 | | |
| R10 | Button behaviour | Double click [Re-Map]. | One request only; loading shown; browser console without errors. | XD09 step 7 | | |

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

## 2. XD10 ASN Cross Dock Creation

### 2.1 Business rules

**Users and access**

| ID | Rule | Ref |
|---|---|---|
| BR-10-01 | TMMIN user = company `'1000'`: sees all data and can Hold / Un-Hold Part and Case and Re-Map. Supplier user sees only units where it is supplier or sub supplier. | XD10 sec. 0.1; sec. 2.1 |
| BR-10-02 | Hold / Un-Hold / Re-Map buttons are not on the page for supplier users, and a direct call of those actions by a supplier is refused. | XD10 sec. 2.4.2; sec. 3.2; step 7 |

**Search**

| ID | Rule | Ref |
|---|---|---|
| BR-10-03 | Criteria: Delivery Date (required, equals, default today), Route (contains), Rit (multi select, default All), Part No (contains), Submit ASN Status (multi select "CD - VALUE", default All). | XD10 sec. 2.4.1 |
| BR-10-04 | A unit is listed only if it has at least one piece not yet submitted. | XD10 sec. 2.4.1 |
| BR-10-05 | Order: customer order date newest first, then part, supplier, plant. No data: "MNSPSTD006E : No Data Found" (M11). [Clear] empties the grid and resets the criteria. | XD10 A18; sec. 2.4.1 |

**Grid and button state**

| ID | Rule | Ref |
|---|---|---|
| BR-10-06 | Grid shows per unit: order date, supplier, sub supplier (or '-'), part, Case QTY, Case QTY Readiness, Submit ASN Status ("0 - Not Yet Ready", "1 - Ready", "2 - Partial Ready"), Hold Status ('1 - Yes' / '2 - No'). | XD10 sec. 2.4.2; D1 |
| BR-10-07 | Case QTY Readiness = number of distinct case labels on pieces not submitted, held pieces included. | XD10 A4 |
| BR-10-08 | Initial / no data: Hold, Un-Hold, Create ASN, Hold Case disabled; Search, Clear, Re-Map (TMMIN) enabled. With data: all enabled. | XD10 sec. 2.4.2 |
| BR-10-09 | Paging: one page all disabled; first page Next / Last / Go; middle all; last page First / Prev / Go; no rows all disabled. | XD10 sec. 2.4.2; A17 |

**Expand (TMMIN / Supplier)**

| ID | Rule | Ref |
|---|---|---|
| BR-10-10 | Expand shows only pieces not submitted. | XD10 sec. 2.4.3 |
| BR-10-11 | TMMIN view: one row per case + customer order; pieces without case shown per order line in groups of PCS_CASE. Order: rows with case by case then customer order, then rows without case. Columns: Case No, QTY, Remaining QTY, Destination "code - name", Customer Order No, Order QTY, PO No, PO Status, Hold Status. | XD10 sec. 2.4.3; A3 |
| BR-10-12 | QTY = sum of PO qty, so a row without PO shows QTY 0 and Remaining = its pieces. | XD10 A2 |
| BR-10-13 | Supplier view: only pieces with PO and manifest and not held; one row per case, ordered by case. | XD10 sec. 2.4.3 |

**Hold / Un-Hold Part and Case**

| ID | Rule | Ref |
|---|---|---|
| BR-10-14 | Hold writes `'1'`, Un-Hold writes empty (NULL); screen shows '1 - Yes' / '2 - No'. | XD10 D1 |
| BR-10-15 | [Hold Part] / [Un-Hold Part]: needs a ticked unit; confirm M02 / M03 per unit; applies to the order date + part for all suppliers. | XD10 sec. 2.4.4 |
| BR-10-16 | [Hold Case] / [Un-Hold Case]: needs a ticked TMMIN expand row with case; confirm M04 / M05; applies only to the pieces of that customer order in that case, not submitted. Other customer orders in the same case stay free. | XD10 D2; sec. 2.4.4 |
| BR-10-17 | Nothing ticked: M01 "Please select at least 1 record data!". After success: M18 "Data is saved." and search again. | XD10 sec. 2.4.4 |
| BR-10-18 | A held part stays visible ('1 - Yes') for all users but none of its cases can be used in Create ASN or Submit ASN until Un-Hold Part. | XD10 D3 |

**Re-Map**

| ID | Rule | Ref |
|---|---|---|
| BR-10-19 | TMMIN only. Confirm M16 "Are you sure to re-map customer orders and PO?"; on Yes run XD09, show its log and counts in a modal, then search again. Held and submitted pieces are kept. | XD10 A1; sec. 2.4.5 |

**Create ASN**

| ID | Rule | Ref |
|---|---|---|
| BR-10-20 | Needs at least one ticked expand row with a case label (rows without case cannot be used), else M01. Ticking a row selects its whole case. | XD10 sec. 2.4.6; A5 |
| BR-10-21 | Checks in order: (1) no case of a held part, else M12; (2) one supplier / sub supplier and one route / rit, else M13; (3) every case still has a piece with PO, not submitted, not held, else M14; (4) confirm M06. Nothing is saved yet. | XD10 sec. 2.4.6; D3; A5 |
| BR-10-22 | Create ASN header: ASN No blank; supplier; sub supplier; delivery date = delivery date of the first selected unit in grid order (changeable); route / rit; Delivery QTY = pieces used; Case QTY = distinct cases. Grid per case with PCS QTY; expand per case per PO / manifest / item. | XD10 sec. 2.4.6; A6; A7 |
| BR-10-23 | A case is used without its held, submitted and no-PO pieces. | XD10 A5 |

**Generate / Download Case Label**

| ID | Rule | Ref |
|---|---|---|
| BR-10-24 | [Generate Case Label]: for every case whose label is already used in an ASN, take a free label of the same supplier / plant (lowest sequence) and move the not-submitted pieces to it. Success M10; no free label M09, nothing changed; nothing to change M17. No new sequence is created here. | XD10 A13; sec. 2.4.6 |
| BR-10-25 | [Download Case Label]: one PDF, one A6 label per case, with "TMMIN - SP EXPORT", Code 128 barcode of the case, case no in large text, dock code, "Printed: dd/MM/yyyy HH:mm:ss". | XD10 A16 |

**Submit ASN**

| ID | Rule | Ref |
|---|---|---|
| BR-10-26 | Label check first: a case whose label is used in another ASN gives M07 (first case in case order) and stops. Then confirm M08 with the list of cases and PO numbers. | XD10 sec. 2.4.7 |
| BR-10-27 | Recheck at save: if any piece became submitted, held, without PO, its part held, or the case is gone: M14, nothing saved. | XD10 A14 |
| BR-10-28 | ASN No = owner code + plant + DD + month letter + YY + 3-digit sequence (owner = sub supplier if any). One ASN per submit. | XD10 A9 |
| BR-10-29 | One sub manifest per PO manifest: manifest no + next base-36 sequence (01, 02 ...). | XD10 A10 |
| BR-10-30 | Delivered qty is cumulative: PO line delivered += qty, remaining -= qty; manifest totals the same. | XD10 D4 |
| BR-10-31 | Labels used get USED_FLAG '1' and the ASN No; pieces get submitted '1', ASN No and sub manifest; order lines get PO_MAPPED_FLAG '1'. _H is not changed. | XD10 sec. 2.4.7; A8 |
| BR-10-32 | Two submits at the same time run one after the other: ASN and sub manifest numbers stay unique. | XD10 A15 |
| BR-10-33 | After save: M15 "ASN {ASN No} is submitted.", back to Part List, search again. | XD10 sec. 2.4.7 |

### 2.2 Messages

| Id | Type | Text |
|---|---|---|
| M01 | Error | Please select at least 1 record data! |
| M02 | Confirm | Are you sure to hold Order Date {OrderDate} and Part No {PartNo} |
| M03 | Confirm | Are you sure to un-hold Order Date {OrderDate} and Part No {PartNo} |
| M04 | Confirm | Are you sure to hold Case No {CaseNo} |
| M05 | Confirm | Are you sure to un-hold Case No {CaseNo} |
| M06 | Confirm | Are you sure to create ASN? |
| M07 | Error | Case Label {CaseNo} still used on ASN No {ASNNo}. Please Generate New Case Label! |
| M08 | Confirm | Are you sure to submit ASN No from Case No {CaseNo} and PO No {PONo}? |
| M09 | Error | Case No not available for create ASN Please contact TMMIN team |
| M10 | Info | Case Lable Already update and available |
| M11 | Info | MNSPSTD006E : No Data Found |
| M12 | Error | Part No {PartNo} Order Date {OrderDate} is on hold. Please select other records. |
| M13 | Error | One ASN is for one Supplier / Sub Supplier and one Route / Rit. Please select other records. |
| M14 | Error | Some orders have changed. Please search and create the ASN again. |
| M15 | Info | ASN {ASNNo} is submitted. |
| M16 | Confirm | Are you sure to re-map customer orders and PO? |
| M17 | Info | All case labels are available. |
| M18 | Info | Data is saved. |

### 2.3 Test data (prerequisite)

Fresh XD10 test data = the state after XD09 R1 (see 1.3), with a few extra master rows:

| Data | Content |
|---|---|
| Units (_H) | 2026-11-11: 18 pcs, Case 9, delivery 2026-11-10, status '1'. 2026-11-10: 12 pcs, Case 6, delivery 2026-11-16, status '2'. Both 0005-X / 5238-3, part 52119BZV60, SD03 / 1, not held. |
| Pieces (_D) | 30 pieces exactly as XD09 R1b (24 with PO). None held or submitted. |
| PO lines | A7501272 / 3X26W495 / 0001 (12), A7501275 / 3X26W638 / 0003 (6), A7501286 / 3X26WA67 / 0003 (6). Delivered 0, manifest last seq '00', dock E1. |
| Label pool | 12 labels of 5238 / 3 / X (2N ... F4), all free in the pool but all on _D rows. |
| Masters | PCS_CASE 2; Kanban K521; CONVERT_MONTH 11 = 'B'; destinations 9790110 TOYOTA MOTOR CORPORATION, 9104051 TOYOTA MOTOR SALES USA, 9722D88 TOYOTA MOTOR ASIA PACIFIC; driver data SD03 / 1; order assignment SD03 / 1 / 2026-11-16 / E1 / 5238-3 unload 08:00-08:30. |
| Logins | TMMIN (1000), supplier 5238 (sub supplier), supplier 0005 (supplier), supplier 5011 (no data). |
| System date for C cases | 2026-11-15 10:00:00. |

### 2.4 Test cases: Search and grid

| ID | Scenario | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|
| S1 | TMMIN search | Login TMMIN, Delivery Date 2026-11-16, [Search]. | 1 unit: 2026-11-10, 0005-X, 5238-3, 52119BZV60, Case QTY 6, Readiness 3, '2 - Partial Ready', Hold '2 - No'. | BR-10-03, BR-10-06, BR-10-07 | | |
| S2 | TMMIN other date | Delivery Date 2026-11-10. | 1 unit: 2026-11-11, Case QTY 9, Readiness 9, '1 - Ready', '2 - No'. | BR-10-06, BR-10-07 | | |
| S3 | Sub supplier sees its data | Login 5238, Delivery Date 2026-11-16. | Same as S1. | BR-10-01 | | |
| S4 | Supplier sees its data | Login 0005, Delivery Date 2026-11-16. | Same as S1. | BR-10-01 | | |
| S5 | Other supplier sees nothing | Login 5011, Delivery Date 2026-11-16. | No data: M11. | BR-10-01, BR-10-05 | | |
| S6 | Filter Submit ASN Status | TMMIN, Delivery Date 2026-11-16, status '1 - Ready' only. | No data: M11. | BR-10-03 | | |
| S7 | Route contains | TMMIN, Delivery Date 2026-11-16, Route 'D0'. | 1 unit (SD03 contains D0). | BR-10-03 | | |
| S8 | Supplier buttons | Login 5238, any search. | Hold / Un-Hold / Re-Map buttons are not on the page. | BR-10-02 | | |
| S9 | Button state and Clear | Open screen; search with data; search with no data; [Clear]. | *(from rule)* Initial / no data: Hold Part, Un-Hold Part, Create ASN, Hold Case, Un-Hold Case disabled; with data enabled. [Clear] empties grid and resets Delivery Date to today, other criteria blank / All. | BR-10-05, BR-10-08 | | |
| S10 | Paging | Search with enough units for several pages. | *(from rule)* Paging buttons enabled per BR-10-09. | BR-10-09 | | |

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

### 2.5 Test cases: Expand

| ID | Scenario | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|
| E1 | TMMIN expand, unit 2026-11-10 | TMMIN, expand unit 2026-11-10. | 6 rows in this order:<br>1. 52383XEY, QTY 2, Rem 0, 9104051 - TOYOTA MOTOR SALES USA, OS633334, Order QTY 2, A7501286, Ready, 2 - No<br>2. 52383XF2, same values<br>3. 52383XF4, same values<br>4. (blank), QTY 0, Rem 2, 9790110 - TOYOTA MOTOR CORPORATION, S1036021, 2, (blank), Not Ready, 2 - No<br>5. (blank), 0, 2, 9790110 - TOYOTA MOTOR CORPORATION, S1036022, 2, (blank), Not Ready, 2 - No<br>6. same as row 5 | BR-10-11, BR-10-12 | | |
| E2 | TMMIN expand, unit 2026-11-11 | TMMIN, expand unit 2026-11-11. | 11 rows (Case / Customer Order / QTY): 2N / ID1H6062 / 2; B9 / ID1H6144 / 1; B9 / ID1H6171 / 1; DZ / ID1H6171 / 2; EA / OS633334 / 1; EA / OS633359 / 1; EB / OS633359 / 2; EJ / OS633359 / 2; EP / S1036022 / 2; ET / S1036022 / 2; EU / S1036023 / 2 (all prefix 52383X). | BR-10-11 | | |
| E3 | Supplier expand | Login 5238, expand both units. | Unit 2026-11-10: 3 rows, 52383XEY, 52383XF2, 52383XF4, each QTY 2, Rem 0, A7501286, Ready. Unit 2026-11-11: 9 rows, one per case; 52383XB9 and 52383XEA QTY 2. | BR-10-13 | | |

Progress:

- [ ] E1
- [ ] E2
- [ ] E3

### 2.6 Test cases: Hold, un-hold, re-map

Run on fresh test data, in order H1 to H8.

| ID | Scenario | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|
| H1 | Supplier cannot hold | Supplier 5238 calls the Hold Case action directly. | Refused (not TMMIN); nothing changed. | BR-10-02 | | |
| H2 | Hold one customer order in a shared case | TMMIN ticks 52383XEA / OS633334 of unit 2026-11-11, [Hold Case], Yes. | M04, then M18. Exactly 1 piece changes: 2026-11-11 OS633334 0005 seq 0001 gets hold '1'. TMMIN expand: that row '1 - Yes', 52383XEA / OS633359 '2 - No'. Supplier expand: 52383XEA QTY 1. Grid Readiness stays 9. | BR-10-14, BR-10-16, BR-10-07, BR-10-13 | | |
| H3 | Nothing ticked | TMMIN [Hold Case] with nothing ticked. | M01. | BR-10-17 | | |
| H4 | Hold Part | TMMIN ticks unit 2026-11-11, [Hold Part], Yes. | _H 2026-11-11 hold '1'; grid Hold '1 - Yes' for TMMIN and supplier. *(from rule)* confirm M02, then M18. | BR-10-15, BR-10-18 | | |
| H5 | Create ASN on held part | Supplier 5238 ticks 52383X2N of unit 2026-11-11, [Create ASN]. | M12 "Part No 52119BZV60 Order Date 2026-11-11 is on hold. Please select other records." | BR-10-18, BR-10-21 | | |
| H6 | Un-Hold Part | TMMIN [Un-Hold Part] on unit 2026-11-11. | Hold empty (NULL); H5 now opens the Create ASN screen. *(from rule)* confirm M03. | BR-10-15 | | |
| H7 | Re-Map keeps held piece | TMMIN [Re-Map], Yes. | M16 asked. XD09 runs; log shows 4.b "Data PO Supplier not exist" (every PO line fully used). The held piece of H2 is unchanged. | BR-10-19, BR-09-14 | | |
| H8 | Un-Hold Case | TMMIN [Un-Hold Case] on 52383XEA / OS633334. | That piece hold empty (NULL). *(from rule)* confirm M05, then M18. | BR-10-16 | | |

Progress:

- [ ] H1
- [ ] H2
- [ ] H3
- [ ] H4
- [ ] H5
- [ ] H6
- [ ] H7
- [ ] H8

### 2.7 Test cases: Create ASN, labels, submit

Fresh test data, system date 2026-11-15 10:00:00.

| ID | Scenario | Steps | Expected result | Rule ref | Actual | Pass/Fail |
|---|---|---|---|---|---|---|
| C1 | Two units, same supplier and route | Supplier 5238 ticks 52383X2N (unit 2026-11-11) and 52383XEY (unit 2026-11-10), [Create ASN]. | Create ASN screen opens: Supplier 0005-X, Sub Supplier 5238-3, Delivery Date 2026-11-10 (first unit), Rit 1, Route SD03, Delivery QTY 4, Case QTY 2. | BR-10-21, BR-10-22 | | |
| C2 | Only rows without case | Supplier 5238 ticks only (blank) rows. | M01. | BR-10-20 | | |
| C3 | Create ASN screen content | Supplier 5238 ticks 52383XEY, 52383XF2, 52383XF4 of unit 2026-11-10, [Create ASN], Yes. | Header: Delivery Date 2026-11-16, Rit 1, Route SD03, Delivery QTY 6, Case QTY 3. Grid: 52383XEY 2, 52383XF2 2, 52383XF4 2. Expand of each: A7501286 / 3X26WA67 / 0003 / 2. | BR-10-22 | | |
| C4 | Label used in another ASN | On C3, set label EY to USED_FLAG '1', ASN_LAST_SEQ '5238301B26001' (SQL), [Submit ASN]. | M07 "Case Label 52383XEY still used on ASN No 5238301B26001. Please Generate New Case Label!"; nothing saved. | BR-10-26 | | |
| C5 | No free label | On C4, [Generate Case Label]. | M09; nothing changed (all 12 labels are on _D rows). | BR-10-24 | | |
| C6 | Generate new label | Insert free label F5 (5238 / 3 / X) in SQL, [Generate Case Label]. | M10. The 2 pieces of 52383XEY now have case 52383XF5. Screen shows 52383XF5 instead of 52383XEY. | BR-10-24 | | |
| C7 | Submit ASN | On C6, [Submit ASN], Yes. | M08 asked. ASN No 5238315B26001. ASN header: 1 row, sub manifest 3X26WA6701, manifest 3X26WA67, ASN / invoice 5238315B26001, PO A7501286, 0005 / X / 5238 / 3, total item 3, total qty 6, delivery ori 2026-11-16, delivery adjust / shipping / sub route date 2026-11-16, SD03 / 1, arrival 2026-11-16 08:00, depart 08:30, FTP 0, status 0, send ASN flag M, last seq 01, case / item / qty delivered 3 / 3 / 6. ASN detail: 3 rows (0001 52383XF2, 0002 52383XF4, 0003 52383XF5), each manifest item 0003, PO item 0003, PO qty 6, delivery qty 2, Kanban K521, barcode 3X26WA670003, SUNTER 1, status 0. PO line 3X26WA67 / 0003: delivered 6, remaining 0. Manifest: delivered 6, remaining 0. Labels F2, F4, F5: used '1', ASN 5238315B26001; EY stays as in C4. The 6 pieces of 10-NOV OS633334: submitted '1', ASN 5238315B26001, sub manifest 3X26WA6701. Order line 10-NOV OS633334 0094: PO_MAPPED_FLAG '1'. _H unchanged. Screen: M15 "ASN 5238315B26001 is submitted." | BR-10-28 to BR-10-31, BR-10-33 | | |
| C8 | Part List after submit | TMMIN, Delivery Date 2026-11-16. | Unit 2026-11-10 still listed: Case QTY 6, Readiness 0, '2 - Partial Ready'. TMMIN expand shows only the 3 blank rows. | BR-10-04, BR-10-07, BR-10-10 | | |
| C9 | Re-Map after submit | TMMIN [Re-Map]. | XD09 ends with 4.b. Open qty of A7501286 is 0. | BR-09-05, BR-10-30 | | |
| C10 | First ASN on a PO line | Fresh data. Supplier 5238 submits case 52383X2N (unit 2026-11-11). | ASN 5238315B26001, sub manifest 3X26W49501. PO line 3X26W495 / 0001: delivered 2, remaining 10. Manifest 3X26W495: delivered 2, remaining 10. | BR-10-28 to BR-10-30 | | |
| C11 | Second ASN, same PO line | Then supplier 5238 submits case 52383XB9. | ASN 5238315B26002, sub manifest 3X26W49502 (last seq 02). PO line: delivered 4, remaining 8. Manifest: delivered 4, remaining 8. | BR-10-29, BR-10-30 | | |
| C12 | Two submits at once | Two sessions submit different cases of the same manifest at the same time. | Both succeed with different ASN No and sub manifest no. | BR-10-32 | | |
| C13 | Hold after Create ASN | Session 1 opens Create ASN with 52383XEP; TMMIN then holds 52383XEP / S1036022; session 1 [Submit ASN], Yes. | M14; nothing saved. | BR-10-27 | | |
| C14 | One ASN, one supplier / route | Tick cases of units with different supplier or route / rit, [Create ASN]. | *(from rule)* M13. (No test data in the brief; build your own.) | BR-10-21 | | |
| C15 | Nothing to regenerate | On a Create ASN screen where all labels are free, [Generate Case Label]. | *(from rule)* M17 "All case labels are available." | BR-10-24 | | |
| L1 | Download Case Label | On the C3 screen, [Download Case Label]. | One PDF with 3 labels (52383XEY, 52383XF2, 52383XF4), each A6 with "TMMIN - SP EXPORT", Code 128 barcode, case no, dock E1, printed date-time. Scanner reads the case no back. | BR-10-25 | | |
| B1 | Browser checks | All cases above from the screen. | Double click on a write button sends one request; no console errors; suppliers never see Hold / Un-Hold / Re-Map; direct POST of a TMMIN action by a supplier is refused. | BR-10-02 | | |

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

## 3. Open items (not yet decided: do not test as pass/fail)

### (i) Proposed validation of Hold Case on button [Create ASN]

**Background.** A held case can be at the first, a middle or the last sequence of an order. When the held case is at the first or a middle sequence, the READY rows above and below it can still be used for Create ASN, while their order number mapping is no longer valid (Re-Map is needed). If the ASN is still created, the D/S team has extra work on D+1 to change the order number (XD11 Change Order No).

**Example (3 rows).**

| Seq | Case | Mapped to order | After hold of CASE-02 |
|---|---|---|---|
| 1 | CASE-01 | ORD-1 | READY, mapping still valid |
| 2 | CASE-02 | ORD-2 | HELD |
| 3 | CASE-03 | ORD-3 | READY, but should now go to ORD-2: mapping not valid |

**Proposal.** On [Create ASN], block when the same PO No has a row with:

```sql
ISNULL(PO_NO, '') <> '' AND HOLD_STS = '1' AND ISNULL(ALREADY_SUBMIT_STS, '') <> '1'
```

If such a row exists, Re-Map has not been run yet. (Values follow the briefs: hold `'1'`, submitted `'1'`. The scope is per related PO No, not the whole table.)

**Not decided yet.**

- Whether a hold at the last sequence (where no later READY row is affected) is also blocked.
- What releases the block: Re-Map or Un-Hold. Today XD09 D1 says Re-Map does not change held rows: a held row keeps its PO No, so with this rule as written Re-Map alone would not release the block.
- Message text and message ID.

### (ii) Web prototype does not follow the briefs yet

- `app/src/features/asnCrossdock/xd10.ts` writes and reads hold as `'Y'`; the briefs use `'1'` (XD09 D1, XD10 D1).
- `app/src/features/asnCrossdock/xd09.ts` deletes held rows on Re-Map; the brief keeps them (XD09 D1, A7).

So test against the briefs (this checklist), not against the web prototype. Results from the prototype on hold and re-map are not valid for pass/fail.
