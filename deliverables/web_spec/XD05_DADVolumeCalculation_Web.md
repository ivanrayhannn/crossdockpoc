# XD05 DAD Volume Calculation: web version

How XD05 works in the web app on 16 December 2026 (after PR #227), field by field, with the result of a run on the data of the DR sheet Simulation. The DR is `deliverables/dr_uiss/DR_XD05_UISS_Batch_DADVolumeCalculation.xlsx`; the code is `app/src/features/crossdock/calcBatch.ts` (`runXd05`, `runCalcBatch`) and `app/src/features/crossdock/staging.ts` (`gtopasRollover`).

The web follows the DR Data Map, except where this document marks a decision. The DR is not changed.

## 1. Trigger

| Item | Web |
|---|---|
| Button | Part List tab, [Calc DAD]: runs XD04 Actual Demand Summary Sync, then XD05 (`runCalcBatch`) |
| Scheduler | Every month (DR Gen_Desc), simulated by the same button |
| Param.SystemMonth (N) | `CUR_PER` of the app (202609 in the sample data) |
| Param.UserLogin | `DADCalc` (CREATED_BY / CHANGED_BY of the result, master, history and destination rows); the staging rows carry the user who clicked |
| XD04 fails | XD05 still runs on the actual demand already in NSP (the DR has no dependency) |
| Log | Log Monitoring: XD04 and XD05 runs; messages 2, 3.a / 3.b, 4, 4.a / 4.b of the DR Logging Message |

## 2. Flow

| Step | DR | Web |
|---|---|---|
| 2 | Start log | Info 2 'Executing Insert data into table temp' |
| 3 | TB_M_PART_CANDIDATE with PERIOD = SystemMonth | Every part of PERIOD N, all statuses. None: error 3.b, end |
| 4 (part) | TB_R_ACTUAL_DEMAND_SUMMARY, DEMAND_MONTH_YEAR from N-6 to N, ORDER_TYPE_GROUP in TB_M_SYSTEM DAD_CALCULATION ORDER_TYPE (N;S;) | Same: 7 months (N-6 to N), order types N and S |
| 4 (part) | TOTAL_MAD, AVG_MAD, NEW_STATUS; insert TB_R_PART_MAD_RESULT, TB_H_PART_CANDIDATE; TB_M_PART_CANDIDATE N+1 | Same (section 3) |
| 4 (destination) | Per part and GROUPING_BUYER_CD + GROUPING_PD_CD: share of the MAD | Same; all order types of the 7 months (the DR Func Flow BY92-BY93 has no order type condition here) |
| 4 (destination) | Delete TB_M_PART_CANDIDATE_DEST of PERIOD = SystemMonth, insert N+1 rows | Same: the N rows of the part are deleted (see open point 5) |
| 4 (staging) | Insert Kanban, Export, GTOPAS staging | Kanban and Export as the DR; no GTOPAS row (decision 15-Dec) |
| 5 / 6 | End log SUCCESS / ERROR | Same |

## 3. Data map in the web

### 3.1 TB_R_PART_MAD_RESULT (insert)

| Field | Web | DR |
|---|---|---|
| PERIOD | N | AZ13 |
| PART_NO | PART_NO of the part | AZ14 |
| MONTH_FROM / MONTH_TO | N-6 / N | AZ15 / AZ17 |
| NUM_OF_MONTH | PERIOD_ACT_DEMAND (6) | AZ18 |
| TOTAL_MAD | SUM(MAD) of the rows of the part (N and S) | AZ20 |
| AVG_MAD | **TOTAL_MAD / number of rows** (AVG of the rows) | AZ21 AVG(B.6) |
| MIN_MAD / OLD_STATUS | From the N row | AM22 / AM23 |
| NEW_STATUS | AVG_MAD >= MIN_MAD: '2' Active, else '1' Inactive | AZ24 |
| CREATED_BY / CREATED_DT | DADCalc / run time | AZ25 / AZ26 |

### 3.2 TB_M_PART_CANDIDATE, PERIOD N+1

| Case | Web | DR |
|---|---|---|
| N+1 row exists | Update PART_STATUS (NEW_STATUS), LAST_SOURCE 'CALC', CHANGED_BY DADCalc, CHANGED_DT | BT31, AZ35-AZ38 |
| No N+1 row | Insert a copy of the N row with PERIOD N+1, PART_STATUS NEW_STATUS, LAST_SOURCE 'CALC', CREATED_BY DADCalc | AO41-AO57, AZ47 |
| SYNC_STATUS of the insert | Copied from the N row | No rule (open point 9) |

### 3.3 TB_H_PART_CANDIDATE (insert)

PERIOD N+1, EVENT_TYPE 'CALC', SOURCE 'BATCH', FIELD_NAME 'PART_STATUS', OLD_VALUE = N status, NEW_VALUE = NEW_STATUS, CREATED_BY DADCalc (DR AZ65-AZ77).

### 3.4 TB_M_PART_CANDIDATE_DEST, PERIOD N+1

| Field | Web | DR |
|---|---|---|
| Rows | One per GROUPING_BUYER_CD + GROUPING_PD_CD with demand in the 7 months, every destination | AZ86 |
| PERIOD / ORDER_TYPE | N+1 / '**' | AZ87 / AZ88 |
| PERCENTAGE | SUM(MAD) of the destination / SUM(MAD) of the part * 100, no rounding | AZ91 |
| CASE_DAY | PERCENTAGE * MAX_CASE_DAY / 100, no rounding | AZ89 |
| PCS_DAY | CASE_DAY * PCS_CASE, no rounding | AZ90 |
| Before the insert | The rows of the part with PERIOD N are deleted; N+1 rows with the same key are replaced | Func Flow BT104-BT109, CA106 |

### 3.5 TB_H_STG_APPOLE_KANBAN (insert)

| Field | Web | DR |
|---|---|---|
| PERIOD | N+1 | AZ104 |
| ACTION | 'ADD'; 'edit' when the part had an N+1 row | AZ105 |
| PART_STATUS | NEW_STATUS | AZ106 |
| OPERATOR_ID | 'P6' | AZ107 |
| SHIPPING_BOX_QTY / MAX_SHIPPING_BOX_QTY / MAX_ALLOWANCE_QTY | PCS_CASE / MAX_CASE_DAY / TOTAL_PCS_DAY | AM110-AM112 |
| OPERATION_TYPE | N-1 row vs N row, first rule that holds: TOTAL_PCS_DAY down '1', up '2', same with another PCS_CASE '3', SYNC_STATUS of N-1 = 0 '4', same values with other destinations '5'; else NULL (also when there is no N-1 row) | AZ113-AZ117 |
| SOURCE / SYNC_STATUS / SYNC_DT | 'BATCH' / 0 / NULL | AZ118-AZ121 |

### 3.6 TB_H_STG_APPOLE_EXPORT (insert)

| Field | Web | DR |
|---|---|---|
| Rows | One ADD per destination, also for an Inactive part | AZ138 |
| PERIOD | N+1 | AZ135 |
| NSP_PART_NO | PART_NO split per 5 digits (04000-081B0) | AZ136 |
| DEST_CODE / BUYER_PD | GROUPING_BUYER_CD / GROUPING_PD_CD | AM137 / AM140 |
| ORDER_TYPE | '**' | AZ141 |
| Case/Day | CASE_DAY of the destination | No field (MAX_SHIPPING_BOX_RCS = A.2, open point 6) |
| SYNC_DT / SYNC_RUN_ID | Run time / batch id (filled) | AZ147 / AZ148 |

### 3.7 TB_H_STG_GTOPAS

| | Web | DR |
|---|---|---|
| XD05 | **No row** | AZ162-AZ179: ADD per destination, PERIOD SystemMonth (typo for +1, confirmed 15-Dec) |
| Month change | The end-of-month job (XD06 / XD07 RUN_TYPE SCHEDULE) compares the destinations of each Active part (Case/Day > 0) in N and N+1: only in N+1 = ADD, only in N = DELETE, PERIOD N+1 (`gtopasRollover`) | Not in the DR |

An Inactive part has no destination in GTOPAS:

| Case | GTOPAS in the web |
|---|---|
| XD05 makes the part Inactive for N+1 | Month change: DELETE for every destination the part has in N |
| XD01 / XD02 Active to Inactive on PERIOD N | DELETE per destination at the save, sent by [Sync] |
| XD01 / XD02 Active to Inactive on PERIOD N+1 | No row at the save; month change: DELETE for every destination of N |
| Inactive back to Active | ADD per destination: at the save on PERIOD N, at the month change for N+1 |

Rule of the month change, per part and destination code (a destination is kept while one of its ORDER_TYPE rows has Case/Day > 0; GTOPAS has no ORDER_TYPE and no Case/Day):

| N | N+1 | Row in TB_H_STG_GTOPAS |
|---|---|---|
| Case/Day > 0 | Part Inactive | DELETE |
| Case/Day > 0 | Case/Day 0, or no row (for example no demand in the 7 months read by XD05) | DELETE |
| Case/Day 0 or no row | Case/Day > 0, part Active | ADD |
| Case/Day > 0 | Case/Day > 0 (value changed or not) | none |

Example, month change December (N) to January (N+1):

| Part | Status N+1 | DESTINATION_CODE | Case/Day N | Case/Day N+1 | Row |
|---|---|---|---|---|---|
| A | Active | 9722D10 | 10 | 12 | none |
| A | Active | 9811110 | 8 | 0 | DELETE |
| A | Active | 9715310 | none | 5 | ADD |
| B | Inactive | 9722D10 | 10 | 0 | DELETE |
| B | Inactive | 9811110 | 6 | 0 | DELETE |

Rows inserted (the constant fields DEPOT_CODE '01', MAKER_CODE 'A', DOMESTIC_OVERSEAS '2', TOPAS_ORDER_TYPE '3', ORDER_TRANSPORTATION_CODE '2' as the DR AZ164-AZ170):

| PERIOD | ACTION | P_NO | DESTINATION_CODE | SOURCE | SYNC_STATUS | SYNC_DT |
|---|---|---|---|---|---|---|
| 202701 | DELETE | Part A | 9811110 | BATCH | 0 | NULL |
| 202701 | ADD | Part A | 9715310 | BATCH | 0 | NULL |
| 202701 | DELETE | Part B | 9722D10 | BATCH | 0 | NULL |
| 202701 | DELETE | Part B | 9811110 | BATCH | 0 | NULL |

The end-of-month job sends them in the same run, after the GTOPAS rows of N that were still waiting. A row already sent for the same part, destination and ACTION is not written again when the job runs twice.

Decision 15-Dec: GTOPAS keeps one row per part + destination without PERIOD, so it follows the destinations of the period in use. The comparison step has no function in the DR yet.

### 3.8 How the XD05 rows are sent

| Rows | [Sync] (Current) | End-of-month job (Next) |
|---|---|---|
| Kanban N+1, OPERATION_TYPE 4 | Yes (decision 15-Dec: AP POLE keeps PERIOD + PART_NO) | Yes, when [Sync] did not send it |
| Kanban N+1, OPERATION_TYPE 1, 2, 3, 5 or NULL | No | No (only after the month change, when N+1 is Current: types 1-5 by [Sync]; NULL never) |
| Export N+1 | No: SYNC_DT is filled | No |
| GTOPAS | Rows of the Current period | Current rows first, then the month-change rows |

## 4. Run on the DR Simulation data

Input (DR sheet Simulation): part 04000081B0, MIN_MAD 40, PCS_CASE 10, MAX_CASE_DAY 25, Active; TB_M_SYSTEM PERIOD_ACT_DEMAND 6, ORDER_TYPE N;S;; 31 rows of TB_R_ACTUAL_DEMAND_SUMMARY; N = 202611.

MAD per destination and month (N and S):

| Destination | 202605 | 202606 | 202607 | 202608 | 202609 | 202610 | 202611 | Total |
|---|---|---|---|---|---|---|---|---|
| 9715310 | 0 | 0 | 0 | 0 | 0 | 6.67 | 6.67 | 13.34 |
| 9722D10 | 3.5 | 0 | 0 | 0 | 0 | 0 | 0 | 3.5 |
| 9811110 | 22.83 | 26.17 | 34.83 | 41 | 45.33 | 48.17 | 37.17 | 255.5 |
| Total | 26.33 | 26.17 | 34.83 | 41 | 45.33 | 54.84 | 43.84 | 272.34 |
| Rows | 4 | 4 | 4 | 4 | 5 | 5 | 5 | 31 |

Result:

| Output | Web | DR Simulation |
|---|---|---|
| TOTAL_MAD | 272.34 | 272.34 |
| AVG_MAD | 8.79 (272.34 / 31 rows) | 45.39 (272.34 / 6) |
| NEW_STATUS (N+1) | 1 Inactive | 2 Active |
| Destinations N+1 | 9715310, 9722D10, 9811110 | Note G51-G52: only 9811110 (the active destination) |
| PERCENTAGE | 4.898 / 1.285 / 93.817 | 4.9 / 1.2 / 93.9 |
| CASE_DAY | 1.225 / 0.321 / 23.454 | 1.225 / 0.3 / 24 |
| PCS_DAY | 12.25 / 3.21 / 234.54 | 10 / 0 / 240 |
| Kanban staging | ADD, PART_STATUS 1, 10 / 25 / 250, OPERATION_TYPE NULL | - |
| Export staging | 3 rows ADD (97153, 9722D, 98111 with BUYER_PD 10), SYNC_DT filled | - |
| GTOPAS staging | none | 3 rows ADD, PERIOD 202611 |
| Destinations of 202611 | Deleted | - |

The field-by-field table is in the workbook XD05_Web_vs_DR.xlsx (shared on 16-Dec).

## 5. Open points

| No | Topic | Web now | To decide |
|---|---|---|---|
| 1 | AVG_MAD (Q9) | Average of the rows, as the Data Map | The DR Simulation divides by 6 months and gives the opposite status on its own data. Kept as the DR for now (15-Dec). |
| 2 | Months read | 7 months (N-6 to N), NUM_OF_MONTH 6 | 6 or 7 months |
| 3 | Active destinations | Every destination with demand | The Simulation note registers only the active destinations and splits the percentage among them |
| 4 | Rounding | None | Whole case for CASE_DAY? Rounding of PERCENTAGE? |
| 5 | Destinations of N deleted | Deleted, as the Func Flow | Typo for N+1? |
| 6 | Case/Day in the Export staging | CASE_DAY of the destination | The DR map has no Case/Day field; MAX_SHIPPING_BOX_RCS = A.2 |
| 7 | OPERATION_TYPE and SYNC_DT (Q5) | NULL type, SYNC_DT filled: no run sends the rows | Type and SYNC_DT of the XD05 rows |
| 8 | Inactive part (Q1) | Export ADD with the split Case/Day | Decision 1: Case/Day 0 on every destination (not built in XD05 yet) |
| 9 | SYNC_STATUS of the inserted N+1 row | Copied from N | 0 (not sent)? |
