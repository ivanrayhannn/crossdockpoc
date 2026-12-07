# XD13 – Destination Master Synch into NSP

> Generated from `deliverables/function_list_v2/specs/XD13_spec.json` (UISS `XD13_UISS_Batch_DestinationMasterSync.xlsx`). Do not edit by hand: change the spec and run `python3 prepare_code/build_md.py`. Document names: GTOPAS / NSP (prototype: G-System / Supplier System).

| Phase | Project | Block | Function | Created | By | Type |
|---|---|---|---|---|---|---|
| DR | Crossdock Optimization | Batch | XD13 Destination Master Synch into NSP | 18-Oct-26 | FID Rayhan | batch |

## Revision

| Rev | Author | Date | Reviewed by | Description |
|---|---|---|---|---|
| 0.1 | FID Rayhan | 18-Oct-26 |  | Initial Draft |
| 0.2 | FID Rayhan | 07-Dec-26 |  | Final ERD (2-Dec) as the reference: tables, column names, types and PK as in the ERD (audit columns CREATED_* / CHANGED_*). |

## 1. General

### Objective

- To replicate TB_M_H0125_DESTINATION from DB Surrounding to the table with the same name in NSP.
- The NSP table is fully replaced every run (delete - insert). In case any error occurs, the run is rolled back and NSP keeps the data of the last successful run.

### Operation flow

```mermaid
flowchart TB
  a>"Scheduler"]
  b["Delete + insert TB_M_H0125_DESTINATION"]
  c["Commit / roll back, Log"]
  a --> b
  b --> c
```

### Input

| Name | Type | Description |
|---|---|---|
| TB_M_H0125_DESTINATION (DB Surrounding) | DB | Destination master (I/F H01-25, DVJO820) |

### Output

| Name | Type | Description |
|---|---|---|
| TB_M_H0125_DESTINATION (NSP) | DB | if successful: same rows as the source |
| Log | DB | One record per run with status SUCCESS / FAILED |

### Parameters

| Name | Description |
|---|---|
| - | No parameter. All rows of the source table are copied. |

### Execution Schedule

| Item | Description |
|---|---|
| Trigger | Scheduler after GTOPAS has provided the data (1 time/week, 21:30); auto retry 3 times. |

## 2. Function flow

```mermaid
flowchart TB
  p1["1. Start (scheduler)"]
  s[("TB_M_H0125_DESTINATION (DB Surrounding)")]
  p2["2. Delete all rows, insert all source rows"]
  d[("TB_M_H0125_DESTINATION (NSP)")]
  p3["3. Commit or roll back, record Log"]
  log[("Log")]
  p1 --> p2
  s --> p2
  p2 --> d
  p2 --> p3
  p3 --> log
```

1. The scheduler starts the batch.
2. Delete all rows of TB_M_H0125_DESTINATION (NSP) and insert all rows of TB_M_H0125_DESTINATION (DB Surrounding) (same columns and values).
3. No error: commit. Error: roll back step 2 (one transaction). Record the result in the Log. Exit.

## 3. Data edit mapping

#### 1. Delete TB_M_H0125_DESTINATION (NSP) – All rows (full replace)
- Source: TB_M_H0125_DESTINATION (NSP)

| Source field | Destination field | Description |
|---|---|---|
|  | DESTINATION_CD | Row is deleted |
|  | CUSTOMER_CD | Row is deleted |
|  | ORDER_TRANSPORTATION_CD | Row is deleted |
|  | BO_INSTRUCTION_CD | Row is deleted |
|  | REGION_CD | Row is deleted |
|  | DESTINATION_NAME_ENG | Row is deleted |
|  | COUNTRY_NAME_ENG | Row is deleted |
|  | POSTAL_CD_ENG | Row is deleted |
|  | STATE_CD_ENG | Row is deleted |
|  | DESTINATION_ADDR1_ENG | Row is deleted |
|  | DESTINATION_ADDR2_ENG | Row is deleted |
|  | CREATED_DT | Row is deleted |
|  | CREATED_BY | Row is deleted |
|  | CHANGED_DT | Row is deleted |
|  | CHANGED_BY | Row is deleted |

#### 2. Insert TB_M_H0125_DESTINATION (NSP) – Every source row
- Source: TB_M_H0125_DESTINATION (DB Surrounding)

| Source field | Destination field | Description |
|---|---|---|
| DESTINATION_CD | DESTINATION_CD | Same value as the source |
| CUSTOMER_CD | CUSTOMER_CD | Same value as the source |
| ORDER_TRANSPORTATION_CD | ORDER_TRANSPORTATION_CD | Same value as the source |
| BO_INSTRUCTION_CD | BO_INSTRUCTION_CD | Same value as the source |
| REGION_CD | REGION_CD | Same value as the source |
| DESTINATION_NAME_ENG | DESTINATION_NAME_ENG | Same value as the source |
| COUNTRY_NAME_ENG | COUNTRY_NAME_ENG | Same value as the source |
| POSTAL_CD_ENG | POSTAL_CD_ENG | Same value as the source |
| STATE_CD_ENG | STATE_CD_ENG | Same value as the source |
| DESTINATION_ADDR1_ENG | DESTINATION_ADDR1_ENG | Same value as the source |
| DESTINATION_ADDR2_ENG | DESTINATION_ADDR2_ENG | Same value as the source |
| CREATE_DT | CREATED_DT | Same value as the source |
| CREATE_BY | CREATED_BY | Same value as the source |
| UPDATE_DT | CHANGED_DT | Same value as the source |
| UPDATE_BY | CHANGED_BY | Same value as the source |

#### 3. Insert Log – One record per run
- Source: Result of this run

| Source field | Destination field | Description |
|---|---|---|
|  | BATCH_ID | 'H0125_SYNC' |
|  | STATUS | SUCCESS / FAILED |
|  | ROW_COUNT | Rows inserted (0 when FAILED) |
|  | MESSAGE | Error message when FAILED |
|  | START_DT | Start date and time |
|  | END_DT | End date and time |

## 4. Function description

- Full replace (delete - insert); all columns are copied as they are, no conversion.
- Delete and insert run in one transaction (all-or-nothing). When the run fails, NSP keeps the data of the last successful run.
- Schedule is set in the system master (TBC). Table structure: see Appendix.

## 5. Logging messages

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Batch start | Batch is called | Info | H0125 sync started. | system: Write the log.; user: - |
| LOG2 | Batch end | Batch finishes | Info | H0125 sync ended. Status <STATUS>, rows <ROW_COUNT>. | system: Write the log.; user: - |
| LOG3 | Copy table | Read from DB Surrounding or insert into NSP fails | Error | Cannot replicate TB_M_H0125_DESTINATION: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED.; user: User contact PIC |
| LOG4 | Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED.; user: User contact PIC |

## 7. Tables

#### TB_M_H0125_DESTINATION (master, existing)
Destination master (I/F H01-25, DVJO820) replicated from DB Surrounding. Structure from the GTOPAS I/F layout; physical names follow the existing table. Key (PK) = unique key of the I/F layout.

| Column | Type | PK | Null | Description |
|---|---|---|---|---|
| DESTINATION_CD | varchar(7) | Y | N | Used by Crossdock (destination list, upload check, DEST_CODE). No.1 Destination Code |
| CUSTOMER_CD | varchar(7) |  | N | No.2 Customer Code |
| ORDER_TRANSPORTATION_CD | varchar(1) |  | N | No.4 Order Transportation Code: 1':AIR '2':SEA '3':LAND |
| BO_INSTRUCTION_CD | varchar(1) |  | N | No.5 B/O Instruction Code: 'K': B/O Cancel, 'F': Follow-up, 'M': Follow-up(S/O only) |
| DESTINATION_NAME_ENG | varchar(50) |  | N | Used by Crossdock (shown with the code). No.18 Destination Name |
| REGION_CD | varchar(2) |  | N | No.9 Region Code |
| COUNTRY_NAME_ENG | varchar(36) |  | Y | No.20 Country Name |
| POSTAL_CD_ENG | varchar(10) |  | Y | No.22 Postal Code |
| STATE_CD_ENG | varchar(6) |  | Y | No.24 State Code |
| DESTINATION_ADDR1_ENG | varchar(50) |  | N | No.26 Destination Address1 |
| DESTINATION_ADDR2_ENG | varchar(50) |  | Y | No.27 Destination Address2 |
| CREATED_BY | varchar(20) |  | Y | Created by (NSP) (named CREATE_BY before the final ERD) |
| CREATED_DT | date |  | Y | Created date and time (NSP) (named CREATE_DT before the final ERD) |
| CHANGED_BY | varchar(20) |  | Y | Updated by (NSP) (named UPDATE_BY before the final ERD) |
| CHANGED_DT | date |  | Y | Updated date and time (NSP) (named UPDATE_DT before the final ERD) |
