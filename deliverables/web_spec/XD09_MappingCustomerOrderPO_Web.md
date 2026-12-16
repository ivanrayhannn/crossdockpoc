# XD09 Mapping Customer Order PO: web version

This document describes how XD09 works in the web app on 16 December 2026, field by field. It includes the result of a run on the data of the DR sheet Simulasi_v3.

- DR: `deliverables/dr_uiss/DR_XD09_UISS_Batch_MappingCustomerOrderPO.xlsx`
- Code: `app/src/features/asnCrossdock/xd09.ts` (`runXd09`)
- Table types and keys: `app/src/features/asnCrossdock/data.ts`

The web follows the DR Func Flow and Data Map, except where this document marks a choice. The DR is not changed.

## 1. Trigger

| Item | Web |
|---|---|
| Button | ASN Cross Dock Creation (XD10), [Generate Draft]. This runs `runXd09` on the tables of the screen. The modal shows the log and the counts. |
| Parameters | Process ID = Batch ID `yyyymmddhhmmss` of the click. Username = the logged-in user (CREATED_BY / CHANGED_BY of the rows). |
| Inputs | TB_R_H0253_ORDER_CONTROL_PRE (A), TB_R_PRA_DAILY_ORDER_MANIFEST (B), TB_R_PRA_DAILY_ORDER_PART (C), TB_M_PART_CANDIDATE.PCS_CASE (D), TB_R_CASE_LABEL_LAST_SEQ (E) |
| Outputs | TB_R_INSTRUCTION_D, TB_R_INSTRUCTION_H, TB_R_H0253_ORDER_CONTROL_PRE.PO_MAPPED_FLAG, new labels in TB_R_CASE_LABEL_LAST_SEQ |
| Error | The run is all or nothing. On an error the tables stay as before the click. |
| Start data of the app | `asnStore.ts` runs XD09 once, four days before today, on the seed data. The screen therefore opens with a draft. |

## 2. Flow

| Step | DR Func Flow | Web |
|---|---|---|
| 1-2 | Start log (BT14-BT15) | Info 1 'XD09_UISS_Batch_MappingCustomerOrderPO is started.', Info 2 |
| 3 | A with PO_MAPPED_FLAG IS NULL and ORDER_STATUS = '7' (BT19-BT22). None: 3.b, end. | Same. None: Error 3.b, Info 7, end. Otherwise Info 3.a. |
| 4 | Cancel check (BT38-BT62): A = B on ORDER_DT, SHIPPING_PART_NO, CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_CARD_NO; B.UPD_STATUS = '2'; A.ALREADY_SUBMIT_STS <> '1'. Found: delete from TB_R_INSTRUCTION_D. | Same 6-column key. UPD_STATUS is read on H0253 and ALREADY_SUBMIT_STS on _D (the DR has the aliases A / B the other way round, see open point 1). Only rows that are not submitted are deleted. |
| 5 | PO Supplier (BT74-BT85): B.MANIFEST_NO = C.MANIFEST_NO, C.PART_NO = the order part, PO not used up (BT81-BT82), ORDER BY PO_DT ASC, B.CROSS_DOCK_FLAG = 'X'. None: 4.b, end. | Lines of C of the ordered parts on a manifest with CROSS_DOCK_FLAG 'X', sorted by PO_DT, PO_NO, MANIFEST_ITEM. Open qty of a line = REMAIN_QTY minus PO_QTY of the _D rows that stay. No line with open qty > 0: Error 4.b, Info 7, end. Otherwise Info 4.a. |
| 6 | Delete _D / _H rows with ALREADY_SUBMIT_STS <> '1' (BT96-BT101), insert per Data Map (BT105-BT106), error: message 4.b (BT110). Success: PO_MAPPED_FLAG = 'Y' (BT112-BT115), message 4.a (BT119). | Info 5. Delete the not submitted _D rows of the lines read, insert them again (section 3.3). Rebuild _H of each unit touched (section 3.5). PO_MAPPED_FLAG 'Y' only on lines that got a PO (section 3.6). Info 5.a. Error: 5.b (see open point 6). |
| 7 / 8 | End log SUCCESS (message 6) / ERROR (message 7) | Same |

## 3. Data map in the web

Unit = one ORDER_DT + SHIPPING_PART_NO + SUPPLIER_CD + SUPPLIER_PLANT, the key of TB_R_INSTRUCTION_H (`hKey`).

Line = one row of H0253, with the 8-column PK CUSTOMER_CD, CUSTOMER_ORDER_NO, ORDER_DT, ORDER_TIME, DESTINATION_CD, DETAILED_ITEM_NO, SHIPPING_PART_NO, SERIAL_NO (`lineKey`).

### 3.1 Read: TB_R_H0253_ORDER_CONTROL_PRE (A)

| Condition | Web | DR |
|---|---|---|
| ORDER_STATUS | '7' | BT22, Data Map K13 |
| PO_MAPPED_FLAG | IS NULL | BT21 (Data Map K14 says 'N') |
| HOLD_FLAG | Not checked | Data Map K15 'N', not in the Func Flow (open point 2) |
| Order of the lines | ORDER_DT descending, then the table order | Simulasi_v3 A2-A11 (the newest order date gets the oldest PO) |

### 3.2 Read: PO lines (B, C)

| Item | Web | DR |
|---|---|---|
| Manifest | B.CROSS_DOCK_FLAG = 'X' | BT85 |
| Part | C.PART_NO = A.SHIPPING_PART_NO | BT80, Data Map K47 |
| Order | B.PO_DT ASC, then PO_NO, MANIFEST_ITEM | BT84 |
| PO already used | Open qty = C.REMAIN_QTY - SUM(PO_QTY) of the _D rows that stay (rows of other lines and submitted rows). A line with open qty 0 is not offered. | BT81-BT82 `C.PO_NO NOT IN (D.PO_NO WHERE SUM(D.PO_QTY) > SUM(A.ORDER_STATUS_QTY) GROUP BY PART_NO)` (open point 3) |
| Choice per order line | The first PO line with open qty >= ORDER_STATUS_QTY. The whole line goes on that PO line; it is never split. | Data Map K48 `REMAIN_QTY >= A.9` |
| No PO line fits | The line is still written, without PO (PO_STS 0) | Simulasi_v3 A58-A63 |

### 3.3 TB_R_INSTRUCTION_D (delete, insert)

The not submitted rows (ALREADY_SUBMIT_STS <> '1') of the lines read are deleted. One row per piece is then inserted (the DR has an update with key PO_NO / MANIFEST_NO Null, AX70-CS82; the web gets the same result by delete + insert).

| Field | Web | DR |
|---|---|---|
| ORDER_DT, SHIPPING_PART_NO | A.ORDER_DT, A.SHIPPING_PART_NO | Data Map AX38 block |
| SUPPLIER_CD / SUPPLIER_PLANT / SUB_SUPP_CD / SUB_SUPP_PLANT | B of the PO line chosen. If there is no PO, B of the first cross-dock PO line of the part. | B.1-B.4 |
| CUSTOMER_ORDER_NO, DESTINATION_CD, DETAILED_ITEM_NO, SERIAL_NO, CUSTOMER_CD, ORDER_TIME | From A | A.2, A.5, A.6, A.7, A.1, A.4 |
| SEQ_NO | 0001, 0002, ... per line | AZ52 `SEQ_NO + 1 (0001) GROUP BY A.3, A.8, A.2, A.5, A.1, A.6, A.7` |
| ORDER_STATUS_QTY | 1 | AZ53 Breakdown A.9 to 1 |
| PO_NO / PO_ITEM / MANIFEST_NO / MANIFEST_ITEM | C of the PO line, or Null | C.1-C.4 |
| PO_QTY | 1 with PO, 0 without | AZ58 Breakdown C.5 to 1 |
| REMAINING_QTY | 0 with PO, 1 without | Not in the Data Map |
| PO_STS | '1' with PO, '0' without | Not in the Data Map |
| CASE_NO | Section 3.4. Null without PO. | AZ59-AZ60 |
| HOLD_STS | Null | AZ61 |
| SUBMIT_ASN_STS, ALREADY_SUBMIT_STS, ASN_NO, SUB_MANIFEST_NO, *_REPLACEMENT, CANCEL_MAPPED_FLAG | Null | Not in the Data Map |
| CREATED_BY / CREATED_DT | User / time of the click | Param.SystemLogin / SystemDate |

### 3.4 CASE_NO (TB_R_CASE_LABEL_LAST_SEQ, E)

| Item | Web | DR |
|---|---|---|
| Label owner | SUB_SUPP_CD / SUB_SUPP_PLANT of the manifest if filled, else SUPPLIER_CD / SUPPLIER_PLANT | K73 `IF B.3 EXIST B.3 ELSE B.1`, K74 `IF B.4 EXIST B.3 ELSE B.2` (open point 4) |
| Free label | USED_FLAG Null and ASN_LAST_SEQ Null and not yet on another _D row | K75-K76 |
| CASE_NO | SUPPLIER_CD + SUPPLIER_PLANT + INITIAL_PALETIZE_CD + CASE_LABEL_LAST_SEQ | AZ59 E.1+E.2+E.3+E.4 |
| Fill | Same CASE_NO until PCS_CASE pieces, per unit. The case runs on over the next line of the same unit. | AZ60 `USE SAME CASE_NO UNTIL MOD D.2`; Simulasi_v3 Q40-Q41 (ID1H6144 + ID1H6171 in one case) |
| No free label | A new label is added to the pool: CASE_LABEL_LAST_SEQ = highest sequence of the owner + 1 in base 36, INITIAL_PALETIZE_CD 'X' | B78 `IF DATA CASE_NO NOT EXIST SYSTEM WILL GENERATE NEW SEQ` |
| USED_FLAG | Not written by XD09. It is written by XD10 [Submit ASN]. | Not in the Data Map |

### 3.5 TB_R_INSTRUCTION_H (rebuild)

The _H row of every unit touched by the run is deleted and inserted again from its _D rows. The units touched are those of the lines read, the cancelled rows, and the new rows.

| Field | Web | DR |
|---|---|---|
| ORDER_DT, SHIPPING_PART_NO, SUPPLIER_CD, SUPPLIER_PLANT, SUB_SUPP_CD, SUB_SUPP_PLANT | Of the unit | A.3, A.8, B.1-B.4 |
| ORDER_STATUS_QTY | Sum of the _D rows of the unit | AZ15 `SUM(A.9) GROUP BY A.8, A.3` |
| CASE | ceil(ORDER_STATUS_QTY / PCS_CASE) | AZ20 `SUM(A.9) ... / D.2` (open point 5) |
| DELIVERY_DATE, SUB_ROUTE_CD, SUB_ROUTE_SEQ | B of the first _D row with a manifest | B.10, B.11, B.12 |
| SUBMIT_ASN_STS | '0' no row has a PO, '1' all rows have a PO, '2' some rows have a PO | AZ25-BA27 |
| HOLD_STS, ALREADY_SUBMIT_STS | Null | Not in the Data Map |
| CREATED_BY / CREATED_DT | User / time of the click | Param.SystemLogin / SystemDate |

### 3.6 TB_R_H0253_ORDER_CONTROL_PRE (update)

| Field | Web | DR |
|---|---|---|
| PO_MAPPED_FLAG | 'Y' on the lines that got a PO. A line without PO stays Null and is read again at the next [Generate Draft]. | AZ91 'Y' (BT112-BT115: after a successful insert) |
| CHANGED_BY / CHANGED_DT | User / time of the click | AZ92-AZ93 |

## 4. Logging Message

| No | Type | Text | When |
|---|---|---|---|
| 1 | Info | XD09_UISS_Batch_MappingCustomerOrderPO is started. | Start |
| 2 | Info | Executing Get Data Customer Order process | Step 3 |
| 3.a / 3.b | Info / Error | Executing Data order customer exist process / Error found : Data order customer not exist | Lines found / none |
| 4 | Info | Executing Get data PO Supplier process | Step 5 |
| 4.a / 4.b | Info / Error | Executing Data PO Supplier exist process / Error found : Data PO Supplier not exist | PO lines found / none |
| 5 | Info | Executing Insert data into table temporary process | Step 6 |
| 5.a / 5.b | Info / Error | Executing Succesfully Insert data into table temporary process / Error found : Error Insert data into table temporary | Insert done / failed |
| 6 / 7 | Info | {Batch ID} is ended with success / with error | End |

## 5. Run on the DR Simulasi_v3 data

Input, as on the DR sheet:

- Part 52119BZV60, PCS_CASE 2.
- Supplier 0005-X, sub supplier 5238-3.
- 10 order lines: 7 on 11-NOV-26 (18 pcs) and 3 on 10-NOV-26 (12 pcs).
- PO lines:
  - A7501272 (12 pcs, PO_DT 05-NOV)
  - A7501275 (6 pcs, 06-NOV)
  - A7501286 (6 pcs, manifest 3X26WA67, PO_DT 11-NOV as on sheet Simulasi)
- The label pool was filled with the sequences of the DR result (2N, B9, DZ, EA, EB, EJ, EP, ET, EU, EY, F2, F4) for the owner 5238-3.

### 5.1 Result

| Order date | Order line | Pcs | PO | Case (web) | Case suffix (DR) |
|---|---|---|---|---|---|
| 11-NOV | S1036022 0001 | 4 | A7501272 | X2N, X2N, XB9, XB9 | Same (Q34-Q37) |
| 11-NOV | S1036023 0001 | 2 | A7501272 | XDZ, XDZ | Same (Q38-Q39) |
| 11-NOV | ID1H6144 0006 | 1 | A7501272 | XEA | Same (Q40) |
| 11-NOV | ID1H6171 0010 | 3 | A7501272 | XEA, XEB, XEB | Same (Q41-Q43) |
| 11-NOV | ID1H6062 0002 | 2 | A7501272 | XEJ, XEJ | Same (Q44-Q45) |
| 11-NOV | OS633359 0094 | 5 | A7501275 | XEP, XEP, XET, XET, XEU | Same (Q46-Q50) |
| 11-NOV | OS633334 0005 | 1 | A7501275 | XEU | Same (Q51) |
| 10-NOV | S1036021 0001 | 2 | A7501286 | XEY, XEY | Same (Q52-Q53) |
| 10-NOV | S1036022 0001 | 4 | A7501286 | XF2, XF2, XF4, XF4 | Same (Q54-Q57) |
| 10-NOV | OS633334 0094 | 6 | None | None | Same (A58-A63, no PO, no case) |

| Table | Web | DR Simulasi_v3 |
|---|---|---|
| TB_R_INSTRUCTION_D | 30 rows: 24 with PO, 6 without | 30 rows, same split |
| TB_R_INSTRUCTION_H 11-NOV | ORDER_STATUS_QTY 18, CASE 9, SUBMIT_ASN_STS '1' | 18, 9, 'Y' |
| TB_R_INSTRUCTION_H 10-NOV | ORDER_STATUS_QTY 12, CASE 6, SUBMIT_ASN_STS '2' | 12, 6, 'N' |
| H0253 PO_MAPPED_FLAG | 'Y' on 9 lines; Null on 10-NOV OS633334 | Not on the sheet |
| Log | 1, 2, 3.a, 4, 4.a, 5, 5.a, 6 | Not on the sheet |

The differences are only in how the values are written:

| Item | Web | DR Simulasi_v3 | Reason |
|---|---|---|---|
| CASE_NO prefix | 52383X (sub supplier 5238, plant 3) | 50111X | The DR sheet copied the case numbers of Simulasi_v2 (supplier 5011-1). By K73-K74, the label owner here is the sub supplier 5238-3. |
| SUBMIT_ASN_STS | '1' / '2' | 'Y' / 'N' | The Data Map AZ25-BA27 uses 0 / 1 / 2 |
| HOLD_STS | Null | 'x' on R38 | The Data Map AZ61 says Null; R38 looks like a marker on the sheet |
| DELIVERY_DATE of 11-NOV | 2026-11-10 (manifest of the first row, 3X26W495) | Not on the sheet | The unit has two manifests (3X26W495, 3X26W638); see open point 7 |

### 5.2 Next runs on the same data

| Run | Change before the run | Web result |
|---|---|---|
| 2 | S1036023 (11-NOV) gets UPD_STATUS '2' (cancelled in GTOPAS) | 1 line read (10-NOV OS633334). Cancel check deletes the 2 rows of S1036023. The line is deleted and inserted again: 6 rows, still without PO, because A7501272 has 2 pcs open and the line needs 6. _H 11-NOV: 16 pcs, CASE 8. Log ends with 6. |
| 3 | New cross-dock PO A7501300, 6 pcs, PO_DT 12-NOV | OS633334 gets A7501300 on all 6 pieces. Cases XDZ (freed by the cancel in run 2), XF5, XF6 (new labels). _H 10-NOV: SUBMIT_ASN_STS '1'. PO_MAPPED_FLAG 'Y'. |
| 4 | None | No line with PO_MAPPED_FLAG Null: Error 3.b, Info 7 |

## 6. Open points

| No | Point | DR | Web now |
|---|---|---|---|
| 1 | Aliases of the cancel check | BT49 `B.UPD_STATUS = '2'` and BT50 `A.ALREADY_SUBMIT_STS <> '1'`, with A = H0253 and B = _D. UPD_STATUS is a column of H0253 and ALREADY_SUBMIT_STS of _D (Design DB). | Read as H0253.UPD_STATUS and _D.ALREADY_SUBMIT_STS |
| 2 | HOLD_FLAG = 'N' on input A | Data Map K15, not in Func Flow BT21-BT22. Data Map K14 says PO_MAPPED_FLAG 'N', Func Flow says IS NULL. | Func Flow: PO_MAPPED_FLAG IS NULL, HOLD_FLAG not checked |
| 3 | "PO already used" rule | BT81-BT82 compares SUM(PO_QTY) with SUM(ORDER_STATUS_QTY) per part, not per PO line | Open qty per PO line (REMAIN_QTY - PO_QTY of the rows that stay) |
| 4 | SUPPLIER_PLANT of the label owner | K74 `IF B.4 EXIST B.3 ELSE B.2` | Read as B.4 (SUB_SUPP_PLANT); B.3 is a code, not a plant |
| 5 | CASE rounding | AZ20 SUM / PCS_CASE | ceil (a started case counts: 5 pcs with PCS_CASE 2 = 3 cases) |
| 6 | Message of an insert error | Func Flow BT110 says 4.b and BT119 says 4.a; Logging Message has 5.a / 5.b for the insert | 5.a / 5.b |
| 7 | DELIVERY_DATE / SUB_ROUTE of a unit with more than one manifest | AZ28 GROUP BY A.3, A.8, B.1, B.2 does not choose a manifest | Manifest of the first _D row with a PO |
| 8 | Output table names | Gen Desc: TB_T_INSTRUCTION_H / _D; Data Map and Simulasi_v3: TB_R_ | TB_R_ (ERD) |
| 9 | Order of the order lines | Not in the Func Flow; Simulasi_v3 starts with the newest ORDER_DT | ORDER_DT descending, then the table order |
| 10 | Split of an order line over two PO lines | K48 REMAIN_QTY >= A.9; Simulasi_v2 splits a line over two POs (A45-A47) | Never split: the whole line goes on one PO line or has no PO (as Simulasi_v3) |
| 11 | PO_MAPPED_FLAG of a line without PO | BT112-BT115: after the insert, no condition on PO | Stays Null, so the line is read again when a new PO arrives (run 3 above) |
| 12 | Labels freed by a cancel | USED_FLAG is not written by XD09 | A label of a deleted row is free again and can be reused (XDZ in run 3) |
