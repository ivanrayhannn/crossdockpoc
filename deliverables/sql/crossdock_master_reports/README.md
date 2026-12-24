# Crossdock Master Reports: LLM9Q880 / LLM9Q910 queries

T-SQL (SQL Server) that fills the two AP POLE templates from the **AP POLE staging tables** of the final ERD
(`deliverables/function_list_v2/erd/final/erd_final.json`). One query per file, one sync run (XD07) per call.

| File | Template | Source (staging) |
|---|---|---|
| `LLM9Q880_Export_Customer_Cross_Dock_Master_Report.sql` | LLM9Q880 Export Customer Cross Dock Master Report (.xls) | `TB_H_STG_APPOLE_EXPORT` (+ `TB_M_PART_CANDIDATE` for 3 values, see below) |
| `LLM9Q910_Kanban_Report.sql` | LLM9Q910 Cross Dock Kanban Part Master Report (TemplateUpload .xlsx) | `TB_H_STG_APPOLE_KANBAN` only |

Layout of both templates: Sheet1, row 1 = title, row 2 empty, row 3 = header, data from row 4.
Column aliases are the header text of row 3 exactly, in the same order (checked by script).

## 1. User decisions

1. Source = staging only; the master queries (old query A) are removed. Both templates come from the AP POLE staging
   (user decision after T-30 check: LLM9Q910 matches `TB_H_STG_APPOLE_KANBAN`, XD07 lists LLM9Q910 as AP POLE
   output "KANBAN, order 2"; `TB_H_STG_GTOPAS` has none of the Kanban columns). No GTOPAS report.
2. Inactive parts are shown with the stored value (Max Shipping Box (RCS) / Max Shipping Box Qty as in the staging),
   not 0. The old rule "Inactive = 0" is removed.
3. Transport Code is always the constant `'2'` (the staging column `TRANSPORT_CODE` is not used).
4. PART_STATUS uses the DR codes C / A / I (Candidate parts are left out: they are not in AP POLE). Part No. is shown
   with "-" (5-5, e.g. `31210-02050`, as in both template samples): staging `PART_NO` (stored with "-", XD07);
   `NSP_PART_NO` (without "-") is not used.

## 2. Parameters

| Parameter | Default | Meaning |
|---|---|---|
| `@SYNC_DT` | NULL | SYNC_DT of the run. NULL = last run: `MAX(SYNC_DT)` of the Export and Kanban staging with `SYNC_STATUS = '1'` (same run for both reports; = [Re-send last Sync] of XD07) |
| `@FILE_NO` (LLM9Q880 only) | NULL | NULL = all; 1 = EXPORT_PRE (part's Kanban row of the run has OPERATION_TYPE 1), 3 = EXPORT_POST |
| `@PART_NO` | NULL | NULL = all; with "-", LIKE pattern allowed |
| `@STATUS_CANDIDATE` | `'C'` | Status left out |
| `@TRANSPORT_CODE` (LLM9Q880 only) | `'2'` | Decision 3 |

The staging has no PROCESS_ID / UPLOAD_ID (final ERD: PK = business key + ACTION), so the run is chosen by `SYNC_DT`.
Rows not sent yet (`SYNC_STATUS = '0'`, SYNC_DT NULL) are never returned.

## 3. LLM9Q880 Export Customer Cross Dock Master Report

| Col | Template column | Table.column | Rule |
|---|---|---|---|
| A | Effective Month | `TB_H_STG_APPOLE_EXPORT.PERIOD` | `SUBSTRING(PERIOD,5,2)` |
| B | Effective Year | `TB_H_STG_APPOLE_EXPORT.PERIOD` | `LEFT(PERIOD,4)` |
| C | Part No. | `TB_H_STG_APPOLE_EXPORT.PART_NO` | As stored, with "-" |
| D | Shipping Box Qty | `TB_M_PART_CANDIDATE.PCS_CASE` | Master join (reason below) |
| E | Max Shipping Box by Part No. | `TB_M_PART_CANDIDATE.MAX_CASE_DAY` | Master join (reason below) |
| F | Buyer-PD | `TB_H_STG_APPOLE_EXPORT.DEST_CODE` | `CONCAT(LEFT(DEST_CODE,5),'-',SUBSTRING(DEST_CODE,6,2))`, e.g. 9715352 -> 97153-52 (sample format; `BUYER_PD` is only the 2-char PD) |
| G | Order Type | `TB_H_STG_APPOLE_EXPORT.ORDER_TYPE` | As stored (`**`, C, 9, V) |
| H | Transport Code | constant | `'2'` (decision 3) |
| I | Max Shipping Box (RCS) | `TB_H_STG_APPOLE_EXPORT.MAX_SHIPPING_BOX_PCS` | Stored value, also for an Inactive part (decision 2); 0 for `ACTION = 'DELETE'` (XD07 upload rule: the destination is removed) |
| J | Max Allowance Qty | `PCS_CASE x RCS` | `ISNULL(p.PCS_CASE,0) x I` (sample: J = D x I on all 795 rows with I) |
| K | Packing/Pallet Type | not in ERD | NULL, `-- TODO: not in ERD` |

Joins:
- `LEFT JOIN TB_M_PART_CANDIDATE p ON p.PART_NO = e.PART_NO AND p.PERIOD = e.PERIOD`. **Why:** the Export staging has no
  Pcs/Case, Max Case/Day or part status; the Kanban staging has them only for parts whose Kanban row changed in the
  run, so it cannot fill D / E for every Export row. LEFT, so an Export row is never lost; D / E are then NULL.
- `LEFT JOIN` derived `kd` on `TB_H_STG_APPOLE_KANBAN` (same PART_NO, PERIOD, SYNC_DT) to know EXPORT_PRE / POST.

Order: file (PRE, POST), Effective Year DESC, Effective Month DESC (as in the sample), Part No., ACTION
(DELETE, EDIT, ADD), DEST_CODE, Order Type.

## 4. LLM9Q910 Cross Dock Kanban Part Master Report

| Col | Template column | Table.column | Rule |
|---|---|---|---|
| A | Effective Month | `TB_H_STG_APPOLE_KANBAN.PERIOD` | `SUBSTRING(PERIOD,5,2)` |
| B | Effective Year | `TB_H_STG_APPOLE_KANBAN.PERIOD` | `LEFT(PERIOD,4)` |
| C | Operator ID | `TB_H_STG_APPOLE_KANBAN.OPERATOR_ID` | As stored (`P6`, XD07) |
| D | Part No. | `TB_H_STG_APPOLE_KANBAN.PART_NO` | As stored, with "-" |
| E | Part Name | `TB_H_STG_APPOLE_KANBAN.PART_NAME` | |
| F | Shipping Box Qty | `TB_H_STG_APPOLE_KANBAN.SHIPPING_BOX_QTY` | |
| G | Max Shipping Box Qty | `TB_H_STG_APPOLE_KANBAN.MAX_SHIPPING_BOX_QTY` | Stored value, also for an Inactive part (decision 2) |
| H | Max Allowance Qty | `TB_H_STG_APPOLE_KANBAN.MAX_ALLOWANCE_QTY` | When NULL: `SHIPPING_BOX_QTY x MAX_SHIPPING_BOX_QTY` (sample 6 x 20 = 120) |
| I | Packing/Pallet Type | not in ERD | NULL, `-- TODO: not in ERD` |
| J | Recv Area Code | not in ERD | NULL, `-- TODO: not in ERD` |
| L | Recv Contain Box Code | not in ERD | NULL, `-- TODO: not in ERD` |
| M | Store | not in ERD | NULL, `-- TODO: not in ERD` |
| N | Inner 1-PKG Part No. | not in ERD | NULL, `-- TODO: not in ERD` |
| O | Inner 1-Location | not in ERD | NULL, `-- TODO: not in ERD` |
| P | Inner 1-Qty | not in ERD | NULL, `-- TODO: not in ERD` |
| Q | Inner 2-PKG Part No. | not in ERD | NULL, `-- TODO: not in ERD` |
| R | Inner 2-Location | not in ERD | NULL, `-- TODO: not in ERD` |
| S | Inner 2-Qty | not in ERD | NULL, `-- TODO: not in ERD` |
| T | Inner 3-PKG Part No. | not in ERD | NULL, `-- TODO: not in ERD` |
| U | Inner 3-Location | not in ERD | NULL, `-- TODO: not in ERD` |
| V | Inner 3-Qty | not in ERD | NULL, `-- TODO: not in ERD` |
| W | Inner M-PKG Part No. | not in ERD | NULL, `-- TODO: not in ERD` |
| X | Inner M-Location | not in ERD | NULL, `-- TODO: not in ERD` |
| Y | Inner M-Qty | not in ERD | NULL, `-- TODO: not in ERD` |
| Z | Outer-PKG Part No. | not in ERD | NULL, `-- TODO: not in ERD` |
| AA | Outer-Location | not in ERD | NULL, `-- TODO: not in ERD` |
| AB | Outer-Qty | not in ERD | NULL, `-- TODO: not in ERD` |

No master join: every filled column is in the staging. Filter: `SYNC_STATUS = '1'`, run, `OPERATION_TYPE <> '5'`
(header row KEEP, only destinations changed, is not uploaded), `PART_STATUS <> 'C'`. Order: Effective Year DESC,
Effective Month DESC, Part No.

## 5. Assumptions

1. `PERIOD` is `YYYYMM`; Effective Month / Year are returned as text (`'05'`, `'2025'`), as in the templates.
2. `DEST_CODE` is 7 characters (5 + 2); Buyer-PD = DEST_CODE as 5-2.
3. Both reports read one sync run; the last run is the newest SYNC_DT over both staging tables, so both files belong
   to the same [Sync] click. Two [Sync] on one day cannot be told apart while SYNC_DT is `date` (open point of XD07).
4. The XD07 upload rules that are not about Inactive stay: ACTION DELETE gives RCS 0 in LLM9Q880; OPERATION_TYPE 5 rows
   are not in LLM9Q910.
5. The sample export also has Transport Code 1 rows (each Buyer-PD with 1 and 2); the query returns one row with '2'.
6. Empty template cells are returned as NULL.
7. Validation (T-30): every table / column checked against `erd_final.json` (pass; `kd` and `r` are derived aliases).
   Both files parse with sqlglot (`tsql`). Both queries run on SQLite with DDL from the ERD and dummy rows (two runs,
   unsent row, Active / Inactive / Candidate, ACTION DELETE, OPERATION_TYPE 5): the default picks the last run,
   Candidate and KEEP rows are left out, Inactive keeps its stored value, Transport Code '2'; column aliases and
   order equal row 3 of the templates (11 and 28 columns).

## 6. Columns not in the ERD

- LLM9Q880 (1): Packing/Pallet Type.
- LLM9Q910 (20): Packing/Pallet Type, Recv Area Code, Location No, Recv Contain Box Code, Store,
  Inner 1 / 2 / 3 / M (PKG Part No., Location, Qty), Outer (PKG Part No., Location, Qty).
