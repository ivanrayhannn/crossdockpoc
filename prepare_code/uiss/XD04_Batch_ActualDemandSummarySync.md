# XD04 – Actual Demand Summary Synch to NSP

> Generated from `deliverables/function_list_v2/specs/XD04_spec.json` (UISS `XD04_UISS_Batch_ActualDemandSummarySync.xlsx`). Do not edit by hand: change the spec and run `python3 prepare_code/build_md.py`. Document names: GTOPAS / NSP (prototype: G-System / Supplier System).

| Phase | Project | Block | Function | Created | By | Type |
|---|---|---|---|---|---|---|
| DR | Crossdock Optimization | Batch | XD04 Actual Demand Summary Synch to NSP | 18-Oct-26 | FID Rayhan | batch |

## Revision

| Rev | Author | Date | Reviewed by | Description |
|---|---|---|---|---|
| 0.1 | FID Rayhan | 18-Oct-26 |  | Initial Draft |
| 0.2 | FID Rayhan | 07-Dec-26 |  | Final ERD (2-Dec) as the reference: tables, column names, types and PK as in the ERD (audit columns CREATED_* / CHANGED_*). |

## 1. General

### Objective

- To replicate TB_R_ACTUAL_DEMAND_SUMMARY from DB Surrounding to the table with the same name in NSP, so the XD05 DAD Volume Calculation (process 1 and 2) reads the actual demand inside NSP.
- Only the new rows since the last successful run are read (CREATE_DT > watermark) and upserted per key; the whole table is not read every run. The source never deletes rows: new data always comes as new rows (decided 6-Nov).
- In case any error occurs, the run is rolled back and the watermark is not changed, so the next run reads the same rows again. A failed run is retried automatically up to 3 times.
- All columns are replicated as they are, including DAD (not used by the calculation) (decided 19-Oct).

### Operation flow

```mermaid
flowchart TB
  a>"Scheduler (monthly) / auto retry"]
  b["Read new rows (CREATE_DT > watermark)"]
  c["Upsert per key"]
  d{"Success?"}
  e["Commit, new watermark, Log SUCCESS"]
  f["Roll back, watermark not changed, Log FAILED, retry"]
  a --> b
  b --> c
  c --> d
  d -->|Yes| e
  d -->|No| f
```

### Input

| Name | Type | Description |
|---|---|---|
| TB_R_ACTUAL_DEMAND_SUMMARY (DB Surrounding) | DB | Rows with CREATE_DT > watermark |
| Log | DB | Watermark of the last successful run |

### Output

| Name | Type | Description |
|---|---|---|
| TB_R_ACTUAL_DEMAND_SUMMARY (NSP) | DB | if successful: changed rows inserted (new key) or updated (existing key) |
| Log | DB | One record per run attempt (SUCCESS / FAILED); new watermark only when SUCCESS |

### Parameters

| Name | Description |
|---|---|
| Watermark | Last CREATE_DT taken by the previous successful run of this batch (kept in the Log); first run: all rows |

### Execution Schedule

| Item | Description |
|---|---|
| Trigger | Monthly scheduler (set in the system master; not detailed in this document). |
| Auto retry | A failed run is retried automatically up to 3 times. After the 3rd failed retry the run is handled manually outside NSP (no screen in NSP, not part of this function) (decided 6-Nov). |
| Order | Runs before XD05. XD05 is started by its trigger when the NSP table has new rows (CREATED_DT later than the last XD05 run), also after a manual run outside NSP. When XD04 still fails, there is no new data and XD05 is not started (decided 6-Nov). |

## 2. Function flow

```mermaid
flowchart TB
  p1["1. Start (scheduler / retry)"]
  p2["2. Get watermark"]
  logi[("Log")]
  src[("TB_R_ACTUAL_DEMAND_SUMMARY (DB Surrounding)")]
  p3["3. Read new rows"]
  p4["4. Upsert per key"]
  dst[("TB_R_ACTUAL_DEMAND_SUMMARY (NSP)")]
  d{"5. Any error?"}
  p6["6. Commit, new watermark"]
  p7["7. Roll back, retry"]
  p8["8. Record result in Log"]
  log[("Log")]
  p1 --> p2
  logi --> p2
  p2 --> p3
  src --> p3
  p3 --> p4
  p4 --> dst
  p4 --> d
  d -->|No| p6
  d -->|Yes| p7
  p6 --> p8
  p7 --> p8
  p8 --> log
```

1. The scheduler starts the batch (monthly, set in the system master) or an automatic retry starts it. Write LOG1.
2. Get the watermark: WATERMARK of the latest SUCCESS record of this batch in the Log.
  - No SUCCESS record yet (first run): all rows are read.
3. Read the rows of TB_R_ACTUAL_DEMAND_SUMMARY (DB Surrounding) with CREATE_DT > watermark.
  - No row: nothing to upsert; the run ends with SUCCESS, 0 rows, and the watermark stays the same.
4. Upsert into TB_R_ACTUAL_DEMAND_SUMMARY (NSP) per key (GROUPING_BUYER_CD + GROUPING_PD_CD + ORDER_TYPE_GROUP + DEMAND_MONTH_YEAR + PART_NO):
  - New key: insert the row with all source columns.
  - Existing key: update all other columns with the source values.
5. Check whether any error occurred during steps 2 to 4.
6. No error: commit. The new watermark = max CREATE_DT of the rows read. The new rows are picked up by the trigger of XD05.
7. Error: roll back step 4; the watermark is not changed, so the next run reads the same rows again.
  - The scheduler retries automatically up to 3 times (RUN_TYPE = RETRY, RETRY_NO 1-3).
  - After the 3rd failed retry: LOG6; the run is handled manually outside NSP. Without new rows XD05 is not started.
8. Record the result (SUCCESS / FAILED, inserted / updated rows, watermark, error message) in the Log. Exit.

## 3. Data edit mapping

#### 1. Insert / Update TB_R_ACTUAL_DEMAND_SUMMARY (NSP) – Upsert per key (insert when the key is new, else update)
- Source: TB_R_ACTUAL_DEMAND_SUMMARY (DB Surrounding) (keys: CREATE_DT = > watermark)
- Destination keys: GROUPING_BUYER_CD + GROUPING_PD_CD + ORDER_TYPE_GROUP + DEMAND_MONTH_YEAR + PART_NO = Key of the source row

| Source field | Destination field | Description |
|---|---|---|
| GROUPING_BUYER_CD | GROUPING_BUYER_CD | Same value as the source (key: insert only) |
| GROUPING_PD_CD | GROUPING_PD_CD | Same value as the source (key: insert only) |
| ORDER_TYPE_GROUP | ORDER_TYPE_GROUP | Same value as the source (key: insert only) |
| DEMAND_MONTH_YEAR | DEMAND_MONTH_YEAR | Same value as the source (key: insert only) |
| PART_NO | PART_NO | Same value as the source (key: insert only) |
| MAD | MAD | Same value as the source (insert and update) |
| DAD | DAD | Same value as the source (insert and update) |
| CREATE_DT | CREATED_DT | Same value as the source (insert and update) |
| CREATE_BY | CREATED_BY | Same value as the source (insert and update) |
| UPDATE_DT | CHANGED_DT | Same value as the source (insert and update) |
| UPDATE_BY | CHANGED_BY | Same value as the source (insert and update) |
| N01_QTY | N01_QTY | Same value as the source (insert and update) |
| N02_QTY | N02_QTY | Same value as the source (insert and update) |
| N03_QTY | N03_QTY | Same value as the source (insert and update) |
| N04_QTY | N04_QTY | Same value as the source (insert and update) |
| N05_QTY | N05_QTY | Same value as the source (insert and update) |
| N06_QTY | N06_QTY | Same value as the source (insert and update) |
| NUM_OF_OLD_PART_NO | NUM_OF_OLD_PART_NO | Same value as the source (insert and update) |
| NUM_OF_WORKINGDAY_6M | NUM_OF_WORKINGDAY_6M | Same value as the source (insert and update) |
| EM_MS_FLAG | EM_MS_FLAG | Same value as the source (insert and update) |

#### 2. Insert Log – One record per run attempt
- Source: Result of this run

| Source field | Destination field | Description |
|---|---|---|
|  | BATCH_ID | 'ADS_SYNC' |
|  | RUN_TYPE | SCHEDULE / RETRY |
|  | RETRY_NO | 0 for the scheduled run, 1-3 for the auto retries |
|  | STATUS | SUCCESS / FAILED |
|  | ROW_COUNT | Rows inserted / updated (0 when FAILED) |
|  | WATERMARK | Max CREATE_DT read in this run (next watermark; only when SUCCESS, else NULL) |
|  | MESSAGE | Error message when FAILED |
|  | START_DT / END_DT | Start and end date-time |

## 4. Function description

This batch copies the actual demand summary from DB Surrounding into NSP once a month. The schedule is set in the system master (not explained in this document).

- Delta: only the rows with CREATE_DT later than the watermark (max CREATE_DT taken by the last successful run) are read; the whole table is not read.
- Upsert per key (GROUPING_BUYER_CD + GROUPING_PD_CD + ORDER_TYPE_GROUP + DEMAND_MONTH_YEAR + PART_NO): a new key is inserted, an existing key is updated. All columns are copied with the same names and values; no conversion is done.
- Upsert runs in one transaction (all-or-nothing). When the run fails it is rolled back and the watermark is not changed, so no changed row is skipped.
- Auto retry up to 3 times. After that the run is handled manually outside NSP (no NSP screen).
- XD05 DAD Volume Calculation is started by its own trigger when the NSP table has new data (CREATED_DT later than the last XD05 run). XD04 failed after the retries: no new data, so XD05 is not started.
- The source never deletes rows; its data is updated daily / weekly by adding new rows, so only rows not taken before are read (decided 6-Nov).

### Columns used by Crossdock

| Column | Used by |
|---|---|
| GROUPING_BUYER_CD + GROUPING_PD_CD | XD05 process 2 (mapping destination) (7-digit destination code) |
| ORDER_TYPE_GROUP | N and S are summed |
| DEMAND_MONTH_YEAR | Range of months (system master) |
| PART_NO | Join to TB_M_PART_CANDIDATE |
| MAD | XD05 DAD Volume Calculation (process 1 and 2) |

## 5. Logging messages

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Batch start | Batch is called | Info | Actual demand summary sync started (<RUN_TYPE>, retry <RETRY_NO>). Watermark <WATERMARK>. | system: Write the log.; user: - |
| LOG2 | Batch end | Batch finishes | Info | Actual demand summary sync ended. Status <STATUS>, inserted <INS>, updated <UPD>, new watermark <WATERMARK>. | system: Write the log.; user: - |
| LOG3 | Read source | DB Surrounding cannot be reached or read | Error | Cannot read TB_R_ACTUAL_DEMAND_SUMMARY from DB Surrounding: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Watermark not changed. Retry.; user: - |
| LOG4 | Upsert | Insert / update of the NSP table fails | Error | Cannot save TB_R_ACTUAL_DEMAND_SUMMARY into NSP: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Watermark not changed. Retry.; user: - |
| LOG5 | Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Watermark not changed. Retry.; user: - |
| LOG6 | Retry exhausted | Scheduled run and 3 retries failed | Warning | Actual demand summary sync failed 3 times. Handle the run manually outside NSP. | system: Write the log. No new data for XD05.; user: PIC handles the run manually outside NSP; XD05 then starts by its trigger. |

## 6. Appendix

Sample rows and scenarios: see sheet Sample Input.

## 7. Tables

#### TB_R_ACTUAL_DEMAND_SUMMARY (transaction, existing)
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

## Sample Input

**Sample data - Actual Demand Summary Sync to NSP**

- Rows taken from the reference file 20261013_tb_r_actual_demand_summary_since_january-2026.xlsx (part 52119BZV60); CREATE_DT shown as example values.
- Watermark of the last successful run = 2026-09-01 02:15:00: only rows with a later CREATE_DT are read and upserted.

### A. Source rows in DB Surrounding (excerpt)

| GROUPING_BUYER_CD | GROUPING_PD_CD | ORDER_TYPE_GROUP | DEMAND_MONTH_YEAR | PART_NO | MAD | DAD | CREATE_DT | Read? |
|---|---|---|---|---|---|---|---|---|
| 9722D | 10 | N | 202604 | 52119BZV60 | 239 | - | 2026-10-01 01:10:00 | Yes: new key -> insert |
| 98111 | 10 | N | 202604 | 52119BZV60 | 156.17 | - | 2026-10-01 01:10:00 | Yes: new key -> insert |
| 96182 | 01 | N | 202604 | 52119BZV60 | 77.33 | - | 2026-10-01 01:10:00 | Yes: new key -> insert |
| 97153 | 10 | N | 202604 | 52119BZV60 | 23.17 | - | 2026-10-01 01:10:00 | Yes: key exists -> update |
| 98111 | 10 | S | 202604 | 52119BZV60 | 2 | - | 2026-08-01 01:05:00 | No (not changed since watermark) |
| 9722D | 10 | S | 202604 | 52119BZV60 | 1 | - | 2026-08-01 01:05:00 | No (not changed since watermark) |

### B. Scenarios

| No | Scenario | Expected result |
|---|---|---|
| N1 | Monthly run, 4 new rows since the watermark 2026-09-01 02:15:00 | 4 rows read: 3 inserted, 1 updated. Log SUCCESS, new watermark 2026-10-01 01:10:00. XD05 trigger finds new data. |
| N2 | First run (no SUCCESS record in the Log) | All rows of the source are read and inserted. Log SUCCESS with the max CREATE_DT as watermark. |
| N3 | No new row since the watermark | 0 rows. Log SUCCESS, watermark unchanged. XD05 trigger finds no new data: XD05 is not started. |
| E1 | DB Surrounding cannot be reached | Rolled back, watermark unchanged. Log FAILED, auto retry (max 3). |
| E2 | Upsert fails in the middle of the run | Rolled back (one transaction), watermark unchanged; the retry reads the same rows again. |
| E3 | Scheduled run and 3 retries failed | LOG6: PIC handles the run manually outside NSP; when it succeeds, the XD05 trigger finds the new rows and starts XD05. |
