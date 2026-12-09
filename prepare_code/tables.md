# Tables (XD01–XD15)

One definition per table (the most complete one among the UISS); "Used by" = functions that define it.

| Table | Kind | New / existing | Used by |
|---|---|---|---|
| TB_H_CROSSDOCK_ORDER_CHANGE | history | proposed | XD11 |
| TB_H_PART_CANDIDATE | history | proposed | XD01, XD02, XD03, XD05 |
| TB_H_STG_APPOLE_EXPORT | history | proposed | XD01, XD02, XD03, XD05, XD07 |
| TB_H_STG_APPOLE_KANBAN | history | proposed | XD01, XD02, XD03, XD05, XD07 |
| TB_H_STG_GTOPAS | history | proposed | XD01, XD02, XD03, XD05, XD06 |
| TB_M_H0125_DESTINATION | master | existing | XD03, XD05, XD13 |
| TB_M_PART_CANDIDATE | transaction | existing | XD02, XD03, XD05 |
| TB_M_PART_CANDIDATE_DEST | transaction | existing | XD03, XD05 |
| TB_M_PART_MASTER | master | existing | XD10 |
| TB_R_ACTUAL_DEMAND_SUMMARY | transaction | existing | XD04, XD05 |
| TB_R_CASE_LABEL_LAST_SEQ | transaction | existing | XD10 |
| TB_R_CROSSDOCK_CASE_HOLD | transaction | proposed | XD09, XD10 |
| TB_R_CROSSDOCK_PART_HOLD | transaction | proposed | XD09, XD10 |
| TB_R_DAILY_ORDER_MANIFEST | transaction | existing | XD10, XD15 |
| TB_R_DAILY_ORDER_PART | transaction | existing | XD10, XD15 |
| TB_R_H0253_ORDER_CONTROL_PRE | transaction | existing | XD08 |
| TB_R_INSTRUCTION | transaction | proposed | XD08, XD10, XD11 |
| TB_R_PART_DAD_RESULT | transaction | proposed | XD05 |
| TB_R_PRA_DAILY_ORDER_PART | transaction | existing | XD08, XD09, XD10, XD11 |
| TB_T_INSTRUCTION_D | transaction | proposed | XD09, XD10 |
| TB_T_INSTRUCTION_H | transaction | proposed | XD09, XD10 |
| V_APPOLE_UPLOAD_EXPORT | view | proposed | XD07 |
| V_APPOLE_UPLOAD_KANBAN | view | proposed | XD07 |
| V_GTOPAS_CROSSDOCK | view | proposed | XD06 |

#### TB_H_CROSSDOCK_ORDER_CHANGE (history, proposed)
Used by: XD11

New history table (replaces TB_R_CROSSDOCK_CANCEL_RESULT): one record per moved piece of qty (ASN case x cancelled line x replacement line) of Change Order Number (XD11). Name and columns proposed.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| HIST_ID | BIGINT | Y | N | Running number |
| ASN_NO | VARCHAR(15) |  | N | ASN of the case |
| CASE_NO | VARCHAR(9) |  | N | Case of the moved qty |
| PART_NO | VARCHAR(15) |  | N | Part number |
| FROM_CUSTOMER_CD | VARCHAR(7) |  | N | Cancelled line: CUSTOMER_CD |
| FROM_CUSTOMER_ORDER_NO | VARCHAR(8) |  | N | Cancelled line: CUSTOMER_ORDER_NO |
| FROM_ORDER_DT | DATE |  | N | Cancelled line: ORDER_DT |
| FROM_DESTINATION_CD | VARCHAR(7) |  | N | Cancelled line: DESTINATION_CD |
| FROM_DETAILED_ITEM_NO | VARCHAR(4) |  | N | Cancelled line: DETAILED_ITEM_NO |
| FROM_SERIAL_NO | VARCHAR(7) |  | N | Cancelled line: SERIAL_NO of the status 2 row |
| TO_CUSTOMER_CD | VARCHAR(7) |  | N | Replacement line: CUSTOMER_CD |
| TO_CUSTOMER_ORDER_NO | VARCHAR(8) |  | N | Replacement line: CUSTOMER_ORDER_NO |
| TO_ORDER_DT | DATE |  | N | Replacement line: ORDER_DT |
| TO_DESTINATION_CD | VARCHAR(7) |  | N | Replacement line: DESTINATION_CD (may differ from the cancelled line) |
| TO_DETAILED_ITEM_NO | VARCHAR(4) |  | N | Replacement line: DETAILED_ITEM_NO |
| TO_SERIAL_NO | VARCHAR(7) |  | N | Replacement line: SERIAL_NO |
| QTY | NUMBER(8) |  | N | Moved qty |
| FROM_INSTRUCTION_ID | BIGINT |  | N | Row of TB_R_INSTRUCTION the qty was taken from |
| TO_INSTRUCTION_ID | BIGINT |  | N | Row of TB_R_INSTRUCTION of the replacement (same row when the whole row moved) |
| CREATED_BY | VARCHAR(20) |  | N | Login user ID (D/S team) |
| CREATED_DT | DATETIME |  | N | Server system date-time |

#### TB_H_PART_CANDIDATE (history, proposed)
Used by: XD01, XD02, XD03, XD05

History of every change of a crossdock part for the History setting of XD01 (Add / Edit by screen or upload, mapping changes, status changes and mappings made by the calculation batches). The sync to GTOPAS / AP POLE is not recorded here: it is in the staging tables. PK as in the final ERD: PART_NO, PERIOD, EVENT_TYPE (one row per event type of a part + period: to confirm).

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PART_NO | varchar(15) | Y | N | Part number; PK; FK (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE |
| PERIOD | varchar(6) | Y | N | Calculation period YYYYMM of the changed row; PK; FK |
| EVENT_TYPE | varchar(10) | Y | N | ADD / EDIT / MAPPING / CALC; PK |
| SOURCE | varchar(10) |  | N | SCREEN / UPLOAD / BATCH |
| UPLOAD_ID | bigint(19) |  | Y | Upload of the change (PROCESS_ID of the upload); NULL when not from an upload |
| DEST_CODE | varchar(7) |  | Y | Destination code (7 digits) for MAPPING; NULL for other events |
| FIELD_NAME | varchar(50) |  | N | Changed field: PCS_CASE, MAX_CASE_DAY, MIN_MAD, PART_STATUS, CASE_DAY |
| OLD_VALUE | varchar(255) |  | Y | Value before the change; NULL for ADD or an added destination |
| NEW_VALUE | varchar(255) |  | Y | Value after the change; NULL for a removed destination |
| REMARK | varchar(255) |  | Y | Free text |
| CREATED_BY | varchar(20) |  | N | User who made the change (batch user ID for BATCH) |
| CREATED_DT | date |  | N | Date and time of the change |
| CHANGED_BY | varchar(20) |  | Y | User who last changed the record |
| CHANGED_DT | date |  | Y | Last changed date |

#### TB_H_STG_APPOLE_EXPORT (history, proposed)
Used by: XD01, XD02, XD03, XD05, XD07

AP POLE Export rows in the format of the upload file LLM9Q880: one row per part + period + destination + order type + ACTION. Written by SP_STG_WRITE (XD01, XD03, XD05); SYNC_STATUS / SYNC_DT set by SP_STG_SYNC. Final ERD (2-Dec, decision 7-Dec): PK = business key + ACTION, no running number. One row per PK: a new change of the key writes the row of its PK again (also a sent row: SYNC_STATUS back to 0, the sent values are gone); an unsent row of the key with another ACTION is deleted (one unsent row per key); a change back to the values of the sent row of the PK deletes the unsent row.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PERIOD | varchar(6) | Y | N | Calculation period YYYYMM; PK; FK (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE. File column Effective Month / Year = MM/YYYY of PERIOD, made by the view |
| PART_NO | varchar(15) | Y | N | Part number with "-" (NSP format); PK; FK -> TB_M_PART_CANDIDATE |
| DEST_CODE | varchar(7) | Y | N | Destination code, 7 digits; PK; FK -> TB_M_PART_CANDIDATE_DEST (a DELETE row points to a destination removed from the master) |
| BUYER_PD | varchar(2) | Y | N | DEST_CODE in 5-2 format (e.g. 9722D-10); PK. File / screen column: Buyer-PD. ERD type varchar(2) (the value has 8 characters: to confirm) |
| ORDER_TYPE | varchar(2) | Y | N | Order Type ('**', 'C', '9', 'V'); PK; FK -> TB_M_PART_CANDIDATE_DEST. File / screen column: Order Type |
| ACTION | varchar(10) | Y | N | PK. ADD (no value of the key sent for the period yet) / EDIT (a value of the period was sent) / DELETE (Max Shipping Box 0: destination removed) |
| NSP_PART_NO | varchar(20) |  | N | Part number without "-" as written in the file (assumed from the ERD). File / screen column: Part No. |
| TRANSPORT_CODE | varchar(4) |  | N | Always 2. File / screen column: Transport Code. Default '2' |
| MAX_SHIPPING_BOX_PCS | integer(8) |  | N | Case/Day of the destination; 0 = delete the destination. File / screen column: Max Shipping Box (RCS) |
| SOURCE | varchar(20) |  | N | SCREEN / UPLOAD / BATCH (XD05) of the save that wrote the row |
| SYNC_STATUS | varchar(1) |  | N | 0 = to send, 1 = sent. Written 0 by SP_STG_WRITE at a save, set 1 by SP_STG_SYNC at [Sync] (SP_STG_ROLLOVER for GTOPAS). One row per PK: a new change of the key writes the row of its PK again with 0, also a sent row (its sent values are gone). Default '0' |
| SYNC_DT | date |  | Y | Time of the [Sync] click (or of the Period Rollover), one value for every row of that click: the run the RPA reads; [Re-send last Sync] = MAX(SYNC_DT). NULL while SYNC_STATUS is 0. ERD type date (the time is needed to tell two [Sync] of one day apart: to confirm) |
| CREATED_BY | varchar(20) |  | N | User of the save / upload that inserted the row, or XD05BATCH |
| CREATED_DT | date |  | N | Time of the insert |
| CHANGED_BY | varchar(20) |  | Y | User of the last save that wrote the row again, of [Sync], or XD05BATCH (Period Rollover) |
| CHANGED_DT | date |  | Y | Time of that change |

#### TB_H_STG_APPOLE_KANBAN (history, proposed)
Used by: XD01, XD02, XD03, XD05, XD07

AP POLE Kanban rows in the format of the upload file LLM9Q910: one row per part + period + ACTION, plus the header row (ACTION KEEP, OPERATION_TYPE 5) when only the destinations changed. Written by SP_STG_WRITE (XD01, XD02, XD03, XD05); SYNC_STATUS / SYNC_DT set by SP_STG_SYNC. Final ERD (2-Dec, decision 7-Dec): PK = business key + ACTION, no running number. One row per PK: a new change of the key writes the row of its PK again (also a sent row: SYNC_STATUS back to 0, the sent values are gone); an unsent row of the key with another ACTION is deleted (one unsent row per key); a change back to the values of the sent row of the PK deletes the unsent row.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PART_NO | varchar(15) | Y | N | Part number with "-" (NSP format); PK; FK (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE. File / screen column: Part No. |
| PERIOD | varchar(6) | Y | N | Calculation period YYYYMM; PK; FK. File column Effective Month / Year = MM/YYYY of PERIOD, made by the view (not stored) |
| ACTION | varchar(10) | Y | N | PK. ADD (no row sent for the period yet) / EDIT (a row of the period was sent) / KEEP (header written by an Export save, Kanban unchanged) |
| PART_STATUS | varchar(1) |  | N | Status code of the part in the period when the row is written (TB_M_SYSTEM XDOCK_PART_STATUS): 2 = Active, 1 = Inactive (an Inactive part stays in the AP POLE Kanban) |
| OPERATOR_ID | varchar(20) |  | N | Always P6. File / screen column: Operator ID. Default 'P6' |
| PART_NAME | varchar(50) |  | N | From TB_M_PART_CANDIDATE at the save. File / screen column: Part Name |
| SHIPPING_BOX_QTY | integer(8) |  | N | Pcs/Case. File / screen column: Shipping Box Qty |
| MAX_SHIPPING_BOX_QTY | integer(8) |  | N | Max Case/Day. File / screen column: Max Shipping Box Qty |
| MAX_ALLOWANCE_QTY | integer(8) |  | Y | Shipping Box Qty x Max Shipping Box Qty. Not sent: the Max Allowance Qty of the file is left empty (open point: remove or keep) |
| OPERATION_TYPE | varchar(1) |  | N | Header of the part, set by SP_STG_WRITE at the save against the Max of the row before the save (the sent row of the PK, the unsent row of the key, else the last row sent for the part): 1 = Max down, 2 = Max up, 3 = Max same, 4 = never sent, 5 = Kanban unchanged, only the destinations changed (ACTION KEEP). Upload: 1 -> the Export rows of the part in EXPORT_PRE before KANBAN; 2, 3, 4 -> KANBAN then EXPORT_POST; 5 -> EXPORT_POST only, the row is not in the KANBAN file |
| SOURCE | varchar(20) |  | N | SCREEN / UPLOAD / BATCH (XD05) of the save that wrote the row |
| SYNC_STATUS | varchar(1) |  | N | 0 = to send, 1 = sent. Written 0 by SP_STG_WRITE at a save, set 1 by SP_STG_SYNC at [Sync] (SP_STG_ROLLOVER for GTOPAS). One row per PK: a new change of the key writes the row of its PK again with 0, also a sent row (its sent values are gone). Default '0' |
| SYNC_DT | date |  | Y | Time of the [Sync] click (or of the Period Rollover), one value for every row of that click: the run the RPA reads; [Re-send last Sync] = MAX(SYNC_DT). NULL while SYNC_STATUS is 0. ERD type date (the time is needed to tell two [Sync] of one day apart: to confirm) |
| CREATED_BY | varchar(20) |  | N | User of the save / upload that inserted the row, or XD05BATCH |
| CREATED_DT | date |  | N | Time of the insert |
| CHANGED_BY | varchar(20) |  | Y | User of the last save that wrote the row again, of [Sync], or XD05BATCH (Period Rollover) |
| CHANGED_DT | date |  | Y | Time of that change |

#### TB_H_STG_GTOPAS (history, proposed)
Used by: XD01, XD02, XD03, XD05, XD06

GTOPAS WVJA5204 rows: a part + destination to add or delete, written by SP_STG_WRITE only when the destination appears or disappears for the part (any order type) and GTOPAS does not have that state yet. Sent by [Sync] (Current period) or the Period Rollover (new Current period). Final ERD (2-Dec, decision 7-Dec): PK = business key + ACTION, no running number. One row per PK: a new change of the key writes the row of its PK again (also a sent row: SYNC_STATUS back to 0, the sent values are gone); an unsent row of the key with another ACTION is deleted (one unsent row per key); a change back to the values of the sent row of the PK deletes the unsent row.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PERIOD | varchar(6) | Y | N | Calculation period YYYYMM (GTOPAS has no period: [Sync] sends the Current period, the Period Rollover the new Current); PK; FK |
| P_NO | varchar(15) | Y | N | Part number with "-"; PK; FK (P_NO, PERIOD) -> TB_M_PART_CANDIDATE. Screen column: P/No. |
| DESTINATION_CODE | varchar(7) | Y | N | 7-digit code, the same in NSP and GTOPAS; PK; FK -> TB_M_PART_CANDIDATE_DEST. Screen column: Destination Code |
| ACTION | varchar(10) | Y | N | PK. ADD / DELETE (screen MT = DEL): the destination appears or disappears for the part (any order type). No row for a Case/Day change or a state GTOPAS already has |
| DEPOT_CODE | varchar(4) |  | N | Always 01. Screen column: Depot Code |
| MAKER_CODE | varchar(4) |  | N | Always A. Screen column: Maker Code |
| DOMESTIC_OVERSEAS | varchar(4) |  | N | Always 2. Screen column: Domestic/Overseas |
| TOPAS_ORDER_TYPE | varchar(4) |  | N | Always 3 (3 or *: open point). Screen column: TOPAS Order Type |
| ORDER_TRANSPORTATION_CODE | integer(10) |  | N | Always 2. Screen column: Order Transportation Code |
| SOURCE | varchar(20) |  | N | SCREEN / UPLOAD / BATCH (XD05) of the save that wrote the row |
| SYNC_STATUS | varchar(1) |  | N | 0 = to send, 1 = sent. Written 0 by SP_STG_WRITE at a save, set 1 by SP_STG_SYNC at [Sync] (SP_STG_ROLLOVER for GTOPAS). One row per PK: a new change of the key writes the row of its PK again with 0, also a sent row (its sent values are gone). Default '0' |
| SYNC_DT | date |  | Y | Time of the [Sync] click (or of the Period Rollover), one value for every row of that click: the run the RPA reads; [Re-send last Sync] = MAX(SYNC_DT). NULL while SYNC_STATUS is 0. ERD type date (the time is needed to tell two [Sync] of one day apart: to confirm) |
| CREATED_BY | varchar(20) |  | N | User of the save / upload that inserted the row, or XD05BATCH |
| CREATED_DT | date |  | N | Time of the insert |
| CHANGED_BY | varchar(20) |  | Y | User of the last save that wrote the row again, of [Sync], or XD05BATCH (Period Rollover) |
| CHANGED_DT | date |  | Y | Time of that change |
| TB_M_PART_CANDIDATE_DESTORDER_TYPE | varchar(2) |  | Y | Order Type of the Export Customer Cross Dock Master row that wrote the row. Added by the ERD tool (Visual Paradigm) as the foreign key of TB_M_PART_CANDIDATE_DEST; in the final ERD as it is (to confirm with the team) |

#### TB_M_H0125_DESTINATION (master, existing)
Used by: XD03, XD05, XD13

Destination Master (existing NSP table, read only). Only the listed columns are relevant; full structure: XD13 Destination Master (H0125) Sync.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| DESTINATION_CD | varchar(7) | Y | N | Destination code, e.g. 123. Used by Crossdock: destination list, upload check 2, DEST_CODE |
| CUSTOMER_CD | varchar(7) |  | N | Customer code (reference only) |
| ORDER_TRANSPORTATION_CD | varchar(1) |  | N | Order transportation code (reference only) |
| BO_INSTRUCTION_CD | varchar(1) |  | N | B/O instruction code (reference only) |
| DESTINATION_NAME_ENG | varchar(50) |  | N | Destination name, e.g. Japan. Used by Crossdock: shown with the code ('9722D10 - Japan') and in Export Excel |
| REGION_CD | varchar(2) |  | N | Region code (reference only) |
| COUNTRY_NAME_ENG | varchar(36) |  | Y | Country name (reference only) |
| POSTAL_CD_ENG | varchar(10) |  | Y | Postal code (reference only) |
| STATE_CD_ENG | varchar(6) |  | Y | State code (reference only) |
| DESTINATION_ADDR1_ENG | varchar(50) |  | N | Destination address 1 (reference only) |
| DESTINATION_ADDR2_ENG | varchar(50) |  | Y | Destination address 2 (reference only) |
| CREATED_BY | varchar(20) |  | Y | User who created the record (named CREATE_BY before the final ERD) |
| CREATED_DT | date |  | Y | Created date and time (named CREATE_DT before the final ERD) |
| CHANGED_BY | varchar(20) |  | Y | User who last updated the record (named UPDATE_BY before the final ERD) |
| CHANGED_DT | date |  | Y | Last updated date and time (named UPDATE_DT before the final ERD) |

#### TB_M_PART_CANDIDATE (transaction, existing)
Used by: XD02, XD03, XD05

Cross Dock Kanban Part Master: one record per part and calculation period (19-Nov; before: one record per part).

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PART_NO | varchar(15) | Y | N | Part number; length follows TB_M_PART_MASTER |
| PERIOD | varchar(6) | Y | N | Calculation period YYYYMM: one row per part and period. The first row of a part is the period it is registered in (Add Part: the ongoing period or the next one); the part takes effect from it. Current: screen and upload; Next: made by XD05 on day D, view only until day 1; Past: view only |
| PART_NAME | varchar(50) |  | N | Retrieved from TB_M_PART_MASTER by PART_NO |
| MIN_MAD | numeric(30, 15) |  | N | Minimum MAD (mandatory); reference compared with the MAD result of the calculation |
| PCS_CASE | integer(8) |  | N | Pieces per case (> 0) |
| MAX_CASE_DAY | integer(8) |  | N | Total Case/Day of the part (> 0) |
| TOTAL_PCS_DAY | integer(8) |  | N | PCS_CASE x MAX_CASE_DAY |
| PART_STATUS | varchar(1) |  | N | Status code (TB_M_SYSTEM XDOCK_PART_STATUS, DR XD01): 0 = Candidate, 1 = Inactive, 2 = Active. Candidate -> Active: XD05 (new period) or Procurement on the screen (ongoing period). Active <-> Inactive: XD05 or Procurement (screen, upload). No part goes back to Candidate |
| SYNC_STATUS | varchar(1) |  | Y | Code of TB_M_SYSTEM XDOCK_SYNC_STATUS (DR XD01): 0 = No Sync, 1 = Waiting, 2 = Success, 3 = Failed. A save writes 0; [Sync] writes 1. 2 / 3 need a result from the RPA, which today sends only an e-mail (to confirm with the team) |
| SYNC_DT | date |  | Y | Time of the [Sync] click that took the part (DR XD01: Last Sync = MAX(SYNC_DT)); NULL after a save |
| SYNC_MESSAGE | varchar(500) |  | Y | In the final ERD. Not written: the RPA sends no result back to NSP, the result is an e-mail (to confirm with the team) |
| LAST_SOURCE | varchar(50) |  | N | CALC / SCREEN / UPLOAD |
| LAST_UPLOAD_ID | bigint(19) |  | Y | Upload (PROCESS_ID of the upload) that last changed the record |
| CALC_DT | date |  | Y | Date of the last calculation (XD05) of the part + period |
| CREATED_BY | varchar(20) |  | N | User who created the record |
| CREATED_DT | date |  | N | Created date and time |
| CHANGED_BY | varchar(20) |  | N | User who last changed the record |
| CHANGED_DT | date |  | N | Last changed date and time |

#### TB_M_PART_CANDIDATE_DEST (transaction, existing)
Used by: XD03, XD05

Export Customer Cross Dock Master: one record per part, calculation period, destination and order type.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PART_NO | varchar(15) | Y | N | Part number; FK to TB_M_PART_CANDIDATE |
| DEST_CODE | varchar(7) | Y | N | Destination code (buyer code + PD code, 7 digits); exists in TB_M_H0125_DESTINATION (Destination Master) |
| PERIOD | varchar(6) | Y | N | Calculation period, YYYYMM e.g. 202609; displayed as Sep 2026 |
| ORDER_TYPE | varchar(2) | Y | N | Order Type of the row (system master: '**', 'C', '9', 'V'; default '**'). One row per part, period, destination and order type (19-Nov) |
| CASE_DAY | integer(8) |  | N | Allocated Case/Day of the destination (> 0). Every add / change / removal calls SP_STG_WRITE (Export staging row) in the same transaction |
| PCS_DAY | integer(8) |  | Y | CASE_DAY x PCS_CASE of the part (pcs per day of the destination) |
| PERCENTAGE | integer(8) |  | Y | Share of the destination in the MAD of the part (XD05 mapping), in % |
| CREATED_BY | varchar(20) |  | N | User who created the record |
| CREATED_DT | date |  | N | Created date and time |
| CHANGED_BY | varchar(20) |  | N | User who last changed the record |
| CHANGED_DT | date |  | N | Last changed date and time |
| TB_M_PART_CANDIDATEPART_NO | varchar(15) |  | Y | Added by the ERD tool (Visual Paradigm) as the foreign key of TB_M_PART_CANDIDATE (PART_NO); in the final ERD as it is (to confirm with the team) |
| TB_M_PART_CANDIDATEPERIOD | varchar(6) |  | Y | Added by the ERD tool (Visual Paradigm) as the foreign key of TB_M_PART_CANDIDATE (PERIOD); in the final ERD as it is (to confirm with the team) |

#### TB_M_PART_MASTER (master, existing)
Used by: XD10

Existing part master (MST-03); only PART_NAME is used (by PART_NO).

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PART_NO | VARCHAR(15) | Y | N | Part No |
| PART_NAME | VARCHAR(100) |  | N | Part Name |
| SUPPLIER_CD | VARCHAR(4) | Y | N | Supplier Code |
| SUPPLIER_PLANT_CD | VARCHAR(1) | Y | N | Supplier Plabt Code |
| DOCK_CD | VARCHAR(2) | Y | N | Dock Code |
| VALID_FROM | DATETIME | Y | N | Valid From |
| VALID_TO | DATETIME |  | Y | Valid To |

#### TB_R_ACTUAL_DEMAND_SUMMARY (transaction, existing)
Used by: XD04, XD05

Actual demand summary replicated from DB Surrounding to NSP (same columns). Key (PK) proposed from the data; types follow the source table.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| GROUPING_BUYER_CD | varchar(5) | Y | N | Grouping buyer code, e.g. 9722D. With GROUPING_PD_CD it forms the 7-digit destination code |
| GROUPING_PD_CD | varchar(2) | Y | N | Grouping PD code, e.g. 10 |
| ORDER_TYPE_GROUP | varchar(1) | Y | N | Order type group: N / S (both are summed by Crossdock) |
| DEMAND_MONTH_YEAR | varchar(6) | Y | N | Demand month YYYYMM, e.g. 202604 |
| PART_NO | varchar(15) | Y | N | Part number |
| MAD | numeric(30, 15) |  | Y | Monthly average demand of the row; used by Crossdock |
| DAD | numeric(30, 15) |  | Y | Daily average demand (not used by Crossdock) |
| N01_QTY | integer(9) |  | Y | Quantity month N-1 (not used by Crossdock) |
| N02_QTY | integer(9) |  | Y | Quantity month N-2 (not used by Crossdock) |
| N03_QTY | integer(9) |  | Y | Quantity month N-3 (not used by Crossdock) |
| N04_QTY | integer(9) |  | Y | Quantity month N-4 (not used by Crossdock) |
| N05_QTY | integer(9) |  | Y | Quantity month N-5 (not used by Crossdock) |
| N06_QTY | integer(9) |  | Y | Quantity month N-6 (not used by Crossdock) |
| NUM_OF_OLD_PART_NO | integer(9) |  | Y | Number of old part numbers (not used by Crossdock) |
| NUM_OF_WORKINGDAY_6M | integer(9) |  | Y | Working days in 6 months (not used by Crossdock) |
| EM_MS_FLAG | varchar(1) |  | Y | EM / MS flag (not used by Crossdock) |
| CREATED_BY | varchar(20) |  | Y | Created by (from source) (named CREATE_BY before the final ERD) |
| CREATED_DT | date |  | Y | Created date and time (from source) (named CREATE_DT before the final ERD) |
| CHANGED_BY | varchar(20) |  | Y | Updated by (from source) (named UPDATE_BY before the final ERD) |
| CHANGED_DT | date |  | Y | Updated date and time (from source) (named UPDATE_DT before the final ERD) |
| TB_R_PART_MAD_RESULTPERIOD | varchar(6) |  | Y | Added by the ERD tool (Visual Paradigm) as the foreign key of TB_R_PART_MAD_RESULT (PERIOD); in the final ERD as it is (to confirm with the team) |
| TB_R_PART_MAD_RESULTPART_NO | varchar(15) |  | Y | Added by the ERD tool (Visual Paradigm) as the foreign key of TB_R_PART_MAD_RESULT (PART_NO); in the final ERD as it is (to confirm with the team) |

#### TB_R_CASE_LABEL_LAST_SEQ (transaction, existing)
Used by: XD10

Existing last sequence per supplier + plant (TR-06): the case number (case label) and the ASN number are auto generated from it and the new last sequence is saved here.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| SUPPLIER_CD | VARCHAR(5) | Y | N | Supplier Code |
| SUPPLIER_PLANT_CD | VARCHAR(1) | Y | N | Supplier Plant Code |
| CASE_LABEL_LAST_SEQ | VARCHAR(3) |  | Y | Case Label Last Seq No |
| ASN_LAST_SEQ | VARCHAR(3) |  | Y | ASN Last Seq No |
| CHANGED_BY | VARCHAR(20) |  | Y | Changed By |
| CHANGED_DT | DATETIME |  | Y | Changed Date |

#### TB_R_CROSSDOCK_CASE_HOLD (transaction, proposed)
Used by: XD09, XD10

New table: customer order lines (pcs) of a supplier case held by the D/S team with the Hold check box (decided 14-Nov). The held pcs leave the unit before the PO pouring of XD09: they take no PO, the PO qty goes on to the next orders, the other cases stay Ready with their own PO. Released (unticked) = HOLD_FLAG N, kept until the line is fully in an ASN or cancelled (FB-183). Name and columns proposed.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PART_NO | VARCHAR(15) | Y | N | Part number (H0253.SHIPPING_PART_NO) |
| ORDER_DT | DATE | Y | N | Customer Order Date of the unit |
| SUPPLIER_CD | VARCHAR(TBD) | Y | N | Supplier code of the unit |
| SUPPLIER_PLANT | VARCHAR(TBD) | Y | N | Supplier plant of the unit |
| CUSTOMER_CD | VARCHAR(TBD) | Y | N | Customer order line key (H0253) |
| CUSTOMER_ORDER_NO | VARCHAR(TBD) | Y | N | Customer order line key (H0253) |
| DESTINATION_CD | VARCHAR(7) | Y | N | Customer order line key (H0253) |
| DETAILED_ITEM_NO | VARCHAR(TBD) | Y | N | Customer order line key (H0253) |
| SERIAL_NO | VARCHAR(TBD) | Y | N | Customer order line key (H0253) |
| HOLD_QTY | INT |  | N | Held pcs of the line (sum of the line pcs in the held cases); not more than the open qty of the line |
| HOLD_FLAG | CHAR(1) |  | N | 'Y' on hold / 'N' released: the line goes to the end of its Customer Order Date in the PO pouring (FB-183) |
| CREATED_BY | VARCHAR(20) |  | N | Login user (D/S team) who created the record |
| CREATED_DT | DATETIME |  | N | Created date and time |
| CHANGED_BY | VARCHAR(20) |  | N | Login user (D/S team) who last changed the record |
| CHANGED_DT | DATETIME |  | N | Last changed date and time |

#### TB_R_CROSSDOCK_PART_HOLD (transaction, proposed)
Used by: XD09, XD10

New table: Part Number put on hold by the D/S team on ASN Crossdock Creation (sub screen Hold per Part). HOLD_FLAG Y = no ASN can be created for the part, whatever the Customer Order Date. Name and columns proposed.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PART_NO | VARCHAR(15) | Y | N | Part number (H0253.SHIPPING_PART_NO) |
| SUPPLIER_CD | VARCHAR(TBD) | Y | N | Supplier code of the unit |
| SUPPLIER_PLANT | VARCHAR(TBD) | Y | N | Supplier plant of the unit |
| HOLD_FLAG | CHAR(1) |  | N | 'Y' on hold / 'N' released (no row = 'N') |
| CREATED_BY | VARCHAR(20) |  | N | Login user (D/S team) who created the record |
| CREATED_DT | DATETIME |  | N | Created date and time |
| CHANGED_BY | VARCHAR(20) |  | N | Login user (D/S team) who last changed the record |
| CHANGED_DT | DATETIME |  | N | Last changed date and time |

#### TB_R_DAILY_ORDER_MANIFEST (transaction, existing)
Used by: XD10, XD15

Existing ASN manifest (GTOPAS SPS DB structure TR-01). Submit ASN: one row per Pra Daily Order manifest of the cases, all with the same ASN_NO. Only the columns used are listed.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| DEPOT_CD | VARCHAR(20) |  | Y | Depot Code |
| SUPPLIER_CD | VARCHAR(4) |  | N | Supplier Code |
| SUPPLIER_PLANT | VARCHAR(1) |  | N | Supplier Plant Code |
| SUB_SUPP_CD | VARCHAR(4) |  | Y | Sub Supplier Code |
| SUB_SUPP_PLANT | VARCHAR(1) |  | Y | Sub Supplier Plant Code |
| SUPPLIER_NAME | VARCHAR(50) |  | Y | Supplier Name |
| PO_NO | VARCHAR(20) |  | N | PO Number |
| ASN_NO | VARCHAR(15) |  | N | ASN Number |
| PO_DATE | DATETIME |  | N | PO Date |
| ASN_DATE | DATETIME |  | N | ASN Date |
| SUB_MANIFEST_NO | VARCHAR(20) | Y | N | Sub Manifest Number |
| MANIFEST_NO | VARCHAR(16) | Y | N | Manifest Number |
| ORDER_TYPE | VARCHAR(1) |  | Y | Order Type |
| CROSS_DOCK_FLAG | VARCHAR(3) |  | Y | Cross Dock Flag |
| DOCK_CD | VARCHAR(2) |  | Y | Dock Code |
| TOTAL_ITEM | NUMERIC |  | N | Total Item |
| TOTAL_QTY | NUMERIC |  | N | Total Quantity |
| DELIVERY_DT_ORI | DATETIME |  | Y | Delivery Date Original |
| SUB_ROUTE_CD | VARCHAR(10) |  | N | Sub Route Code |
| SUB_ROUTE_SEQ | VARCHAR(2) |  | N | Sub Route Seq |
| SUB_ROUTE_DT | DATETIME |  | Y | Sub Route Date |
| STATUS | VARCHAR(3) |  | N | Status |
| CREATED_BY | VARCHAR(20) |  | N | Created By |
| CREATED_DT | DATETIME |  | N | Created Date |

#### TB_R_DAILY_ORDER_PART (transaction, existing)
Used by: XD10, XD15

Existing ASN part (TR-02). Submit ASN: one row per manifest item and case (a case can hold several manifest items). Only the columns used are listed.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PO_NO | VARCHAR(20) |  | N | PO Number |
| PO_ITEM | VARCHAR(4) |  | N | PO Item |
| SUB_MANIFEST_NO | VARCHAR(20) | Y | N | Sub Manifest Number |
| MANIFEST_NO | VARCHAR(16) | Y | N | Manifest Number |
| MANIFEST_ITEM | NUMERIC | Y | N | Manifest Item |
| CASE_NO | VARCHAR(9) | Y | N | Case Number |
| ASN_NO | VARCHAR(15) |  | N | ASN Number |
| ASN_DATE | DATETIME |  | N | ASN Date |
| PART_NO | VARCHAR(20) |  | N | Part Number |
| PART_NAME | VARCHAR(50) |  | N | Part Name |
| PO_QTY | NUMERIC |  | N | PO Quantity |
| DELIVERY_QTY | NUMERIC |  | N | Delivery Quantity |
| QTY_PER_CONTAINER | NUMERIC |  | N | Quantity Per Container |
| DELIVERY_DT_ORI | DATETIME |  | Y | Delivery Date Original |
| KANBAN_NO | VARCHAR(4) |  | Y | Kanban Number |
| PART_BARCODE | VARCHAR(25) |  | Y | Part Barcode |
| STATUS | VARCHAR(3) |  | N | Status |
| CREATED_BY | VARCHAR(20) |  | N | Created By |
| CREATED_DT | DATETIME |  | N | Created Date |

#### TB_R_H0253_ORDER_CONTROL_PRE (transaction, existing)
Used by: XD08

Order control data, pre-order picking info (I/F H02-53, DVJO950) replicated from DB Surrounding by XD08. Structure from the GTOPAS I/F layout; physical names follow the existing table. Key (PK) = unique key of the I/F layout. Rows with UPD_STATUS 6 / 2 are kept for tracking, without retention limit (no housekeeping, decided 5-Nov). UPD_STATUS is a new NSP column (proposed).

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| CUSTOMER_CD | varchar(7) | Y | N | No.1 Customer Code |
| CUSTOMER_ORDER_NO | varchar(8) | Y | N | No.2 Customer Order No. |
| ORDER_DT | date | Y | N | No.3 Order Date |
| ORDER_TIME | varchar(6) | Y | N | No.4 Order Time |
| DESTINATION_CD | varchar(7) | Y | N | No.5 Destination Code |
| DETAILED_ITEM_NO | varchar(4) | Y | N | No.6 Detailed Item No. |
| SHIPPING_PART_NO | varchar(15) | Y | N | No.11 Shipping P/No. |
| SERIAL_NO | varchar(7) | Y | N | No.7 Serial No., Card No. Part of the key; distinguishes split records of the same order line. Added to the source table by the DB Surrounding team (decided 19-Oct). |
| TOPAS_ORDER_TYPE | varchar(1) |  | Y | No.8 TOPAS Order Type: '1': VOR, '2': E/O, '3': S/O, 'F': F/O |
| DEMAND_HISTORY_UPDATE_DT | date |  | Y | No.9 Demand History Update Date |
| SHIPPING_MAKER_CD | varchar(1) |  | Y | No.10 Shipping Maker Code |
| ORIGINAL_SHIPPING_QTY | integer(10) |  | Y | No.12 Original Shipping Qty or Estimated Shipping Qty |
| ORDER_STATUS_QTY | integer(10) |  | Y | No.13 Order Status Qty |
| ORDER_STATUS | varchar(1) |  | Y | No.14 Order Status: '1': Pending '2': Reject/Cancel '3': B/O '4': Firm Order '5': Vender Direct '6': Allocation '7': Cross Dock In NSP: value of the first replication (normally '7'); a later change is written to UPD_STATUS |
| BO_INSTRUCTION_CD | varchar(1) |  | Y | No.15 B/O Instruction Code: '1': B/O Cancel, '9': Follow-up |
| BO_RELEASE_DT | date |  | Y | No.16 B/O Release Date |
| ORDER_GROUP | varchar(2) |  | Y | No.17 Order Group |
| DIRECT_DELIVERY_CD | varchar(1) |  | Y | No.18 Direct Delivery Code: Blank: Not vendor direct delivery '1': Vendor direct delivery |
| DIRECT_DELIVERY_FLAG | varchar(1) |  | Y | No.19 Direct Delivery Flag: '0': Not direct delivery, '1': Direct delivery |
| CURRENCY_CD | varchar(3) |  | Y | No.20 Currency Code |
| LANDED_COST | numeric(14, 3) |  | Y | No.21 Landed Cost: Constant '0' |
| NET_PRICE | numeric(14, 3) |  | Y | No.22 Nett Price |
| SALES_PRICE | numeric(14, 3) |  | Y | No.23 Sales Price |
| EXPORT_SALES_PRICE | numeric(14, 3) |  | Y | No.24 Export Sales Price |
| SPECIAL_PRICE_CD | varchar(1) |  | Y | No.25 Special Price Code: '1': Special price, Blank: Not applicable |
| ORDER_DISCOUNT_CD | varchar(4) |  | Y | No.26 Order Discount Code |
| ITEM_DISCOUNT_RATE | numeric(6, 1) |  | Y | No.27 Item Discount Rate |
| FIRST_ALLOCATION_DT | date |  | Y | No.28 1st Allocation Date |
| BO_HISTORY_CD | varchar(1) |  | Y | No.29 B/O History Code: '0': Default, '1': B/O |
| ORDER_ERROR_CD | varchar(2) |  | Y | No.30 Order Error Code |
| RA_CD | varchar(2) |  | Y | No.31 R/A Code |
| PENDING_ORDER_CD | varchar(2) |  | Y | No.32 Pending Order Code |
| ORDER_PORTION_CD | varchar(1) |  | Y | No.33 Order Portion Code: '1': Reject '2': Alteration '3': Process '4': Amendment |
| ORDER_STATUS_DT | date |  | Y | No.34 Order Status Date |
| SHIPPING_PROCESS_CTRL_CD | varchar(1) |  | Y | No.35 Shipping Process Control Code: Blank: No change '1': Higher priority to B/O |
| PROCUREMENT_PROCESS_CTRL_CD | varchar(1) |  | Y | No.36 Procurement Process Control Code: '1': Skip substitution check '2': Skip large order division (including skipping irregular order check) '3': '2' + skip order taking check '4 |
| DANGEROUS_GOODS_CLASS | varchar(4) |  | Y | No.37 Dangerous Goods Class |
| CREATE_DEMAND_FLAG | varchar(1) |  | Y | No.38 Created Demand Flag: '0': Not created demand, '1': Created demand |
| SPECIAL_CUSTOMER_FLAG | varchar(1) |  | Y | No.39 Special Customer Flag: '0': Regular, '1': Special |
| POSS_TRANSMISSION_JUDG_FLAG | varchar(1) |  | Y | No.40 POSS Transmission Judgment Flag: '0': Out of target, '1': Transmission target |
| REGISTRANT_ID | varchar(13) |  | Y | No.41 Registrant ID |
| UPDATE_JOB_ID | varchar(8) |  | Y | No.42 Update Job ID |
| UPDATE_OPERATION_ID | varchar(13) |  | Y | No.43 Update Operator ID |
| INTF_UPDATE_DT | date |  | Y | No.44 Update Date & Time |
| HOLD_FLAG | varchar(1) |  | N | NSP column: hold by the D/S team in ASN Cross Dock Creation (XD10) ('Y' / 'N'); 'N' on insert, never changed by XD08 |
| PO_MAPPED_FLAG | varchar(1) |  | N | NSP column: 'Y' when the whole line is in TB_R_INSTRUCTION ([Create ASN] XD10, Change Order Number XD11); 'N' on insert; set back to 'N' by XD08 when a draft of the line is released |
| UPD_STATUS | varchar(1) |  | Y | NSP column: status change in GTOPAS after the first replication: NULL = no change (status 7) / '6' = received or allocated (source ORDER_STATUS 6) / '2' = cancelled (source ORDER_STATUS 2). Set by XD08; lines with UPD_STATUS are not taken by XD09 |
| CREATE_DT | date |  | Y | Created date and time (NSP) |
| CREATE_BY | varchar(20) |  | Y | Created by (NSP) |
| CHANGED_DT | date |  | Y | Updated date and time (NSP) (named UPDATE_DT before the final ERD) |
| CHANGED_BY | varchar(20) |  | Y | Updated by (NSP) (named UPDATE_BY before the final ERD) |

#### TB_R_INSTRUCTION (transaction, proposed)
Used by: XD08, XD10, XD11

Real mapping made by [Create ASN]: one row per supplier case x customer order line x PO of the chosen blocks (case and line sequence of XD09). Rows are deleted by [Back] / [Cancel] on the Case List; [Submit ASN] (5.7) fills ASN_NO and CASE_NO. Columns proposed. Rows without ASN_NO are a draft: every run of XD08 releases all drafts (decided 23-Oct); a cancelled line in a submitted ASN is moved to other lines in Change Order Number (XD11).

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| INSTRUCTION_ID | BIGINT | Y | N | Running number (identity) |
| SUPPLIER_CD | VARCHAR(TBD) |  | N | Supplier code (one ASN = one Supplier Code + Plant) |
| SUPPLIER_PLANT | VARCHAR(TBD) |  | N | Supplier plant |
| CASE_SEQ | NUMBER(4) |  | N | Case sequence of the Create ASN (Case 1, 2, ...) |
| LINE_SEQ | NUMBER(4) |  | N | Order line x PO within the case |
| PART_NO | VARCHAR(15) |  | N | Part number of the case |
| ORDER_DT | DATE |  | N | Customer Order Date of the case |
| DESTINATION_CD | VARCHAR(7) |  | N | Destination of the case |
| CUSTOMER_CD | VARCHAR(7) |  | N | Customer code |
| CUSTOMER_ORDER_NO | VARCHAR(8) |  | N | Customer order number |
| DETAILED_ITEM_NO | VARCHAR(4) |  | N | Detailed item number |
| SERIAL_NO | VARCHAR(7) |  | N | Serial number |
| QTY | NUMBER(8) |  | N | Qty of the line mapped to the PO in this case |
| PO_NO | VARCHAR(TBD) |  | N | PO number |
| MANIFEST_NO | VARCHAR(TBD) |  | N | Manifest number of the Pra Daily Order |
| MANIFEST_ITEM | VARCHAR(TBD) |  | N | Manifest item number |
| ORDER_QTY | NUMBER(TBD) |  | N | PO qty |
| DELIVERY_DT | DATE |  | N | Delivery Date of the Search |
| RIT_CYCLE | VARCHAR(TBD) |  | N | Rit of the Search (route master, existing) |
| ROUTE | VARCHAR(TBD) |  | N | Route of the Rit (route master, existing) |
| DRAFT_ID | VARCHAR(20) |  | Y | Draft of one [Create ASN] (all rows of the creation); NULL after [Submit ASN] is not needed (ASN_NO filled). Every run of XD08 deletes the rows with ASN_NO NULL |
| ASN_NO | VARCHAR(TBD) |  | Y | ASN number; NULL until the ASN is submitted (5.7) |
| CASE_NO | VARCHAR(TBD) |  | Y | Case number; NULL until submitted (auto generated with the existing last sequence) |
| CREATED_BY | VARCHAR(TBD) |  | N | User who created the record |
| CREATED_DT | DATETIME |  | N | Created date and time |
| CHANGED_BY | VARCHAR(TBD) |  | N | User who last changed the record |
| CHANGED_DT | DATETIME |  | N | Last changed date and time |

#### TB_R_PART_DAD_RESULT (transaction, proposed)
Used by: XD05

Result of the DAD Volume Calculation, one record per calculated part and period. Name and columns proposed.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| PERIOD | CHAR(6) | Y | N | Period of the result = the new (Next) period, month after the run month (19-Nov) |
| PART_NO | VARCHAR(TBD) | Y | N | Part number |
| MONTH_FROM | CHAR(6) |  | N | First month of the range, YYYYMM |
| MONTH_TO | CHAR(6) |  | N | Last month of the range, YYYYMM |
| NUM_OF_MONTH | INT |  | N | Number of months of the range (divisor of the average) |
| TOTAL_MAD | NUMBER(TBD,2) |  | N | Sum of MAD of the part over the range |
| AVG_MAD | NUMBER(TBD,2) |  | N | TOTAL_MAD / NUM_OF_MONTH |
| MIN_MAD | INT |  | N | Min MAD of the part at calculation time (snapshot) |
| OLD_STATUS | VARCHAR(TBD) |  | N | Part status before the calculation |
| NEW_STATUS | VARCHAR(TBD) |  | N | Active (AVG_MAD >= MIN_MAD) / Inactive (AVG_MAD < MIN_MAD) |
| CREATED_BY | VARCHAR(TBD) |  | N | Batch user ID |
| CREATED_DT | DATETIME |  | N | Date and time of the calculation |

#### TB_R_PRA_DAILY_ORDER_PART (transaction, existing)
Used by: XD08, XD09, XD10, XD11

Existing Pra Daily Order part (one row per manifest item). Crossdock uses ORDER_QTY and REMAIN_QTY of the parts of the manifests with CROSS_DOCK_FLAG = 'X': open PO qty = REMAIN_QTY (no new mapped-qty table, decided 16-Nov).

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| MANIFEST_NO | VARCHAR(10+) | Y | N | Manifest number (TB_R_PRA_DAILY_ORDER_MANIFEST) |
| MANIFEST_ITEM | VARCHAR(4+) | Y | N | Item of the manifest |
| PO_NO | VARCHAR(8+) |  | N | PO number |
| PO_ITEM | VARCHAR(4+) |  | N | Item of the PO |
| PART_NO | VARCHAR(12+) |  | N | Part number |
| ORDER_QTY | NUMERIC |  | N | PO qty (pcs) |
| REMAIN_QTY | NUMERIC |  | N | Qty of the PO part not yet in an ASN: open PO qty of XD09; reduced by [Create ASN] (XD10), added back on Back / Cancel, submit error and XD08 release |
| CHANGED_BY | VARCHAR(20) |  | Y | Last change user |
| CHANGED_DT | DATETIME |  | Y | Last change date-time |

#### TB_T_INSTRUCTION_D (transaction, proposed)
Used by: XD09, XD10

Draft of ASN Crossdock, detail (DR XD09 (11-Nov)): one row per pc. The customer order line is broken down to 1 pc per row (ORDER_STATUS_QTY = 1) and the PO qty is broken down to 1 (PO_QTY = 1). The pcs of a supplier case share one CASE_NO. Columns marked (added) are not in the DR but needed by the rules of 4.1-4.3.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| ORDER_DT | DATE | Y | N | Customer Order Date (H0253.ORDER_DT) |
| SHIPPING_PART_NO | VARCHAR(15) | Y | N | Part Number (H0253.SHIPPING_PART_NO) |
| SUPPLIER_CD | VARCHAR(4) | Y | N | Supplier of the crossdock PO (TB_R_PRA_DAILY_ORDER_MANIFEST.SUPPLIER_CD) |
| SUPPLIER_PLANT | VARCHAR(1) | Y | N | Supplier plant (TB_R_PRA_DAILY_ORDER_MANIFEST.SUPPLIER_PLANT) |
| SUB_SUPP_CD | VARCHAR(4) |  | Y | Sub supplier (TB_R_PRA_DAILY_ORDER_MANIFEST.SUB_SUPP_CD) |
| SUB_SUPP_PLANT | VARCHAR(1) |  | Y | Sub supplier plant (TB_R_PRA_DAILY_ORDER_MANIFEST.SUB_SUPP_PLANT) |
| SEQ_NO | NUMBER(6) | Y | N | (added) Sequence of the pc in the unit in the H0253 order of 4.1; key of the row |
| CUSTOMER_CD | VARCHAR(7) |  | N | (added) H0253.CUSTOMER_CD (order key 1, needed for the H0253 order and TB_R_INSTRUCTION) |
| CUSTOMER_ORDER_NO | VARCHAR(8) |  | N | H0253.CUSTOMER_ORDER_NO |
| DESTINATION_CD | VARCHAR(7) |  | N | H0253.DESTINATION_CD |
| DETAILED_ITEM_NO | VARCHAR(4) |  | N | H0253.DETAILED_ITEM_NO |
| SERIAL_NO | VARCHAR(7) |  | N | H0253.SERIAL_NO (DR simulation: SERIAL_CARD_NO, refer FB-193) |
| ORDER_STATUS_QTY | NUMBER(8) |  | N | Always 1 (customer order line broken down to 1 pc) |
| PO_NO | VARCHAR(20) |  | Y | PO of the pc (pouring of 4.2: oldest PO first); NULL when no PO is left or the pc is held |
| PO_ITEM | VARCHAR(4) |  | Y | TB_R_PRA_DAILY_ORDER_PART.PO_ITEM |
| MANIFEST_NO | VARCHAR(20) |  | Y | TB_R_PRA_DAILY_ORDER_PART.MANIFEST_NO |
| MANIFEST_ITEM | VARCHAR(4) |  | Y | TB_R_PRA_DAILY_ORDER_PART.MANIFEST_ITEM |
| PO_QTY | NUMBER(8) |  | N | 1 when the pc has a PO (PO qty broken down to 1); 0 when PO_NO is NULL |
| CASE_NO | VARCHAR(8) |  | Y | Supplier case (case label) of the pc: supplier (sub supplier when it exists) + plant + initial palletize code + next CASE_LABEL_LAST_SEQ of TB_R_CASE_LABEL_LAST_SEQ; the same CASE_NO for PCS_CASE pcs in H0253 order (DR); NULL for a held pc |
| CUT_FLAG | VARCHAR(1) |  | Y | (added) 'Y' on the pcs of a case after which the ASN may stop (every destination of the unit a multiple of PCS_CASE, 4.3) |
| GROUP_SEQ | NUMBER(4) |  | Y | (added) Case Group: the cases up to and including a valid cut; sent together |
| CROSSDOCK_STATUS | VARCHAR(1) |  | Y | (added) '6' Ready / '7' Not Ready / '8' On Hold (D/S) of the case group |
| HOLD_STS | CHAR(1) |  | Y | 'Y' pc held by the D/S team (Hold per case, Part Number on hold): no PO, no CASE_NO; NULL otherwise |
| CREATE_DT | TIMESTAMP |  | N | System date-time of the run |
| CREATE_BY | VARCHAR(20) |  | N | Login user; LEFT(CREATE_BY, 4) = company code of the user (rows of the company) |
| UPDATE_DT | TIMESTAMP |  | Y | Last update date-time |
| UPDATE_BY | VARCHAR(20) |  | Y | Last update user |

#### TB_T_INSTRUCTION_H (transaction, proposed)
Used by: XD09, XD10

Draft of ASN Crossdock, header (DR XD09 (11-Nov)): one row per unit = Customer Order Date + Part Number + supplier. Written by XD09 at [Search] of XD10 for the company of the login user: its rows (LEFT(CREATE_BY, 4) = company code) are deleted and inserted again; company 1000 (TMMIN, D/S team) sees every supplier.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| ORDER_DT | DATE | Y | N | Customer Order Date (H0253.ORDER_DT) |
| SHIPPING_PART_NO | VARCHAR(15) | Y | N | Part Number (H0253.SHIPPING_PART_NO) |
| SUPPLIER_CD | VARCHAR(4) | Y | N | Supplier of the crossdock PO (TB_R_PRA_DAILY_ORDER_MANIFEST.SUPPLIER_CD) |
| SUPPLIER_PLANT | VARCHAR(1) | Y | N | Supplier plant (TB_R_PRA_DAILY_ORDER_MANIFEST.SUPPLIER_PLANT) |
| SUB_SUPP_CD | VARCHAR(4) |  | Y | Sub supplier (TB_R_PRA_DAILY_ORDER_MANIFEST.SUB_SUPP_CD) |
| SUB_SUPP_PLANT | VARCHAR(1) |  | Y | Sub supplier plant (TB_R_PRA_DAILY_ORDER_MANIFEST.SUB_SUPP_PLANT) |
| ORDER_STATUS_QTY | NUMBER(8) |  | N | Open qty of the unit = SUM(H0253.ORDER_STATUS_QTY) of the lines not on hold and not yet in TB_R_INSTRUCTION |
| CASE | NUMBER(8) |  | N | Case Qty of the unit = number of supplier cases (CEILING(ORDER_STATUS_QTY / TB_M_PART_CANDIDATE.PCS_CASE)) |
| SUBMIT_ASN_STS | VARCHAR(1) |  | Y | 'Y' the unit has Ready cases that can go into an ASN / 'N' not (DR; also named GENERATE_ASN_STS in the DR Data Map, refer FB-193) |
| CREATE_DT | TIMESTAMP |  | N | System date-time of the run |
| CREATE_BY | VARCHAR(20) |  | N | Login user; LEFT(CREATE_BY, 4) = company code of the user (rows of the company) |
| UPDATE_DT | TIMESTAMP |  | Y | Last update date-time |
| UPDATE_BY | VARCHAR(20) |  | Y | Last update user |

#### V_APPOLE_UPLOAD_EXPORT (view, proposed)
Used by: XD07

View (Files 1 EXPORT_PRE and 3 EXPORT_POST (LLM9Q880) of XD07). Export rows of a run. FROM TB_H_STG_APPOLE_EXPORT e (SYNC_STATUS '1') JOIN the Kanban row of the part (same SYNC_DT, PERIOD, PART_NO). The robot filters WHERE SYNC_DT = :sync_dt AND FILE_NO = 1 or 3 ORDER BY PERIOD, PART_NO, ROW_ORDER, DEST_CODE.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| SYNC_DT | date |  | Y | Helper, not written: Run filter. Source: e.SYNC_DT |
| FILE_NO | integer |  | Y | Helper, not written: 1 = EXPORT_PRE (before KANBAN), 3 = EXPORT_POST (after KANBAN). Source: CASE WHEN k.OPERATION_TYPE = '1' THEN 1 ELSE 3 END |
| FILE_NAME | varchar(11) |  | Y | Helper, not written: Name part of the file. Source: CASE WHEN k.OPERATION_TYPE = '1' THEN 'EXPORT_PRE' ELSE 'EXPORT_POST' END |
| ROW_ORDER | integer |  | Y | Helper, not written: DELETE first, then EDIT, then ADD; inside an ACTION by DEST_CODE. The value sent before is not kept (final ERD), so a destination going down and another going up (both EDIT) follow DEST_CODE: AP POLE can reject the file. Source: CASE e.ACTION WHEN 'DELETE' THEN 1 WHEN 'EDIT' THEN 2 ELSE 3 END |
| PERIOD | varchar(6) |  | Y | Helper, not written: Sort key. Source: e.PERIOD |
| PART_NO | varchar(15) |  | Y | Helper, not written: Part with "-"; sort key. Source: e.PART_NO |
| DEST_CODE | varchar(7) |  | Y | Helper, not written: Last sort key. Source: e.DEST_CODE |
| ACTION | varchar(10) |  | Y | Helper, not written: ADD / EDIT / DELETE. Source: e.ACTION |
| EFFECTIVE_MONTH_YEAR | varchar(7) |  | Y | Effective Month, Effective Year: MM/YYYY of PERIOD, not stored; the robot splits it. Source: SUBSTRING(PERIOD, 5, 2) + '/' + LEFT(PERIOD, 4) |
| NSP_PART_NO | varchar(20) |  | Y | Part No.: Without "-". Source: e.NSP_PART_NO |
| BUYER_PD | varchar(2) |  | Y | Buyer-PD: DEST_CODE as 5-2. Source: e.BUYER_PD |
| ORDER_TYPE | varchar(2) |  | Y | Order Type: Source: e.ORDER_TYPE |
| TRANSPORT_CODE | varchar(4) |  | Y | Transport Code: '2'. Source: e.TRANSPORT_CODE |
| MAX_SHIPPING_BOX_PCS | integer(8) |  | Y | Max Shipping Box (RCS): 0 = delete the destination. Source: e.MAX_SHIPPING_BOX_PCS |

#### V_APPOLE_UPLOAD_KANBAN (view, proposed)
Used by: XD07

View (File 2 KANBAN (LLM9Q910) of XD07). Kanban rows of a run with OPERATION_TYPE 1 to 4. FROM TB_H_STG_APPOLE_KANBAN k WHERE k.SYNC_STATUS = '1' AND k.OPERATION_TYPE <> '5' (5 = header, not uploaded). The robot filters WHERE SYNC_DT = :sync_dt ORDER BY PERIOD, PART_NO.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| SYNC_DT | date |  | Y | Helper, not written: Run filter (time of the [Sync] click). Source: k.SYNC_DT |
| FILE_NO | integer |  | Y | Helper, not written: Upload order of the file: 2 = KANBAN. Source: 2 (constant) |
| PERIOD | varchar(6) |  | Y | Helper, not written: Calculation period YYYYMM; sort key. Source: k.PERIOD |
| PART_NO | varchar(15) |  | Y | Part No.: With "-" (kept for now, 26-Nov). Source: k.PART_NO |
| ACTION | varchar(10) |  | Y | Helper, not written: ADD / EDIT (part of the PK). Source: k.ACTION |
| OPERATION_TYPE | varchar(1) |  | Y | Helper, not written: 1 Max down, 2 Max up, 3 Max same, 4 never sent (5 is left out). Source: k.OPERATION_TYPE |
| EFFECTIVE_MONTH_YEAR | varchar(7) |  | Y | Effective Month, Effective Year: MM/YYYY of PERIOD, not stored; the robot splits it into the two template columns. Source: SUBSTRING(PERIOD, 5, 2) + '/' + LEFT(PERIOD, 4) |
| OPERATOR_ID | varchar(20) |  | Y | Operator ID: 'P6'. Source: k.OPERATOR_ID |
| PART_NAME | varchar(50) |  | Y | Part Name: Source: k.PART_NAME |
| SHIPPING_BOX_QTY | integer(8) |  | Y | Shipping Box Qty: Pcs/Case. Source: k.SHIPPING_BOX_QTY |
| MAX_SHIPPING_BOX_QTY | integer(8) |  | Y | Max Shipping Box Qty: Max Case/Day. Source: k.MAX_SHIPPING_BOX_QTY |
| MAX_ALLOWANCE_QTY | integer(8) |  | Y | (not written): Max Allowance Qty of the file is left empty (26-Nov). Source: k.MAX_ALLOWANCE_QTY |

#### V_GTOPAS_CROSSDOCK (view, proposed)
Used by: XD06

View (Rows of the GTOPAS screen Crossdock Master (WVJA5204) of XD06). GTOPAS rows of a run. FROM TB_H_STG_GTOPAS g WHERE g.SYNC_STATUS = '1'. The robot filters WHERE SYNC_DT = :sync_dt ORDER BY P_NO, DESTINATION_CODE; the parent flow counts the same rows (scenario 1 when > 0).

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| SYNC_DT | date |  | Y | Helper, not written: Run filter ([Sync] or Period Rollover). Source: g.SYNC_DT |
| PERIOD | varchar(6) |  | Y | Helper, not written: Period of the row (GTOPAS has no period). Source: g.PERIOD |
| P_NO | varchar(15) |  | Y | P/No.: With "-". Source: g.P_NO |
| DESTINATION_CODE | varchar(7) |  | Y | Destination Code: 7 digits. Source: g.DESTINATION_CODE |
| ACTION | varchar(10) |  | Y | MT (DELETE = DEL): ADD = register the row, DELETE = MT DEL on the row. Source: g.ACTION |
| DEPOT_CODE | varchar(4) |  | Y | Depot Code: '01' (also the search condition). Source: g.DEPOT_CODE |
| MAKER_CODE | varchar(4) |  | Y | Maker Code: 'A'. Source: g.MAKER_CODE |
| DOMESTIC_OVERSEAS | varchar(4) |  | Y | Domestic/Overseas: '2'. Source: g.DOMESTIC_OVERSEAS |
| TOPAS_ORDER_TYPE | varchar(4) |  | Y | TOPAS Order Type: '3'. Source: g.TOPAS_ORDER_TYPE |
| ORDER_TRANSPORTATION_CODE | integer(10) |  | Y | Order Transportation Code: 2. Source: g.ORDER_TRANSPORTATION_CODE |
