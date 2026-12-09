# XD03 – Part and Destination Mapping Upload Batch

> Converted from the DR UISS `deliverables/dr_uiss/DR_XD03_UISS_Batch_PartDestinationMappingUpload.xlsx` (edited by the user, 7-Dec). Do not edit by hand: change the DR workbook (or `prepare_code/dr_web_notes/` for the web notes) and run `python3 prepare_code/build_md_dr.py`. Pictures and flow boxes of the workbook are shapes and are not converted: see the web prototype (`app/`, menu Master > Cross Dock Part Master). The last section lists what the web implements and where it differs from the DR.

> The spec-based UISS before the DR is kept in `prepare_code/uiss/before_dr/` (staging write rules in more detail).

| Phase | Project | Block | Function | Version | Created | By | Type |
|---|---|---|---|---|---|---|---|
| DR | NCS | Transaction | XD03_UISS_Batch_PartDestinationMappingUpload |  |  |  | Batch |

## Revision

Revision Historical Record · Revision a.b means "a = official release, b = modification/change"  

| Revision | Author | Revised Date | Reviewed By | Revision Description |
|---|---|---|---|---|
| 0.1 | FID) Zsi Zsi | 2026-11-05 |  | Newly created |

## Gen Desc

**1. General Description**  

**1. OBJECTIVE**

- Part Destination Mapping Upload is batch process that executed when user click [Upload]  
button in Part Master Cross Dock - Destination Mapping  
- · This function can update and insert new data Mapping Destination  

**2. OPERATION FLOW**

Operation flow image is from UR's Batch Function Outline document  
**Part Destination Mapping Upload**  
**Type**  
**CSV**  
**Excel**  
**DB**  
**Screen**  

**3. INPUT/OUTPUT**

**a. Input**  

| No | Data Source Name | Type | Input Item Name List | Description |
|---|---|---|---|---|
| 1 | Part Destination Mapping.xlxs | Excel |  |  |
| 2 | TB_T_PART_CANDIDATE_DEST | DB |  | NSP |
| 3 | TB_M_PART_CANDIDATE | DB |  | NSP |

**b. Output**  

| No | Data Source Name | Type | Input Item Name List | Description |
|---|---|---|---|---|
| 1 | TB_M_PART_CANDIDATE | DB |  | NSP |
| 2 | TB_M_PART_CANDIDATE_DEST | DB |  | NSP |

**4. TRIGGER**  
Button [Upload] from Part Master Cross Dock - Destination Mapping Screen  

## Func Flow

```text
2. Functional Flow
Input Table / File  Process  Output Table / File  Description
1. Start log
 Insert info log into [Log Header] and [Log Detail] table
 (Message No 1)
2. Insert info log
 Insert info log into [Log Detail] table
 (Message No 2)
3. Insert data into table temp
 System will check file excel from user upload
 If file extention file upload <> .xlsx
 system will stop process and insert error log
  into TB_R_LOG_D
  (message no 3.b)
 else, system if data exist system will delete data
 else, will insert data from excel into
 Table:  TB_T_PART_CANDIDATE_DEST
 for more detail refer sheet [Data Map]
 If data successfully insert system will
  go to next process no. 4
  and insert data info log into TB_R_LOG_D
  (message no 3.a)
3a. Insert info log
 Insert info log into [Log Detail] table
 (Message No 4)
4. Checking Basic Validation
 System will check data type and duplicate validation
 a. Data Type Validation
  System will check data from TB_T_PART_CANDIDATE_DEST
  Value from table must same with
  If value not same system will stop process and insert error log
   into TB_R_LOG_D
   (message no 4.a)
  else, system will go to next process
 b. Duplication Validation  Duplication Checking
  Key to check duplicate record in file:
  If there is any duplicate record found in file,
  system will stop process and insert error log
   into TB_R_LOG_D
   (message no 4.b)
  Else , system will continue to next step
4a. Insert info log
 Insert info log into [Log Detail] table
 (Message No 5)
5. Business  Validation
 System will check data from
 Table:  TB_T_PART_CANDIDATE_DEST (A)
    TB_M_PART_CANDIDATE (B)
    TB_M_H0125_DESTINATION (C)
    TB_M_PART_CANDIDATE_DEST (D)
 Key Join:
    A.PART_NO  =  B.PART_NO
    A.DEST_CODE  =  C.DESTINATION_CD
 Condition:
    Period = N
 If data A and B not exist system will stop process and insert error
   log into TB_R_LOG_D
   (message no 5.a)
  else, system will go to next process
 If data A and C not exist
   log into TB_R_LOG_D
   (message no 5.b)
  else, system will go to next process
 If B.MAX_CASE_DAY =< SUM(D.CASE_DAY).
 system will stop process and insert error
   log into TB_R_LOG_D
   (message no 5.C)
  else, system will go to next process
 If ORDER_TYPE not in (SELECT SYSTEM VALUE FROM
 TB_M_SYSTEM WHERE SYSTEM_CODE = XDOCK_ORDER_TYPE)
 system will stop process and insert error
   log into TB_R_LOG_D
   (message no 5.D)
  else, system will go to next process
5a. Insert info log
 Insert info log into [Log Detail] table
 (Message No 6)
6. Insert into permanet tabel
 System will check data from
 Table:  TB_M_PART_CANDIDATE_DEST (A)
    TB_T_PART_CANDIDATE_DEST (B)
 Key checking:
    A.PART_NO = B.PART_NO
 If data exist system will update data into
 Table:  TB_M_PART_CANDIDATE_DEST (A)
 Key update:
    A.PART_NO = B.PART_NO
    A.DEST_CD  = B.DEST_CD
    A.PERIOD  =  B.PERIOD
    A.ORDER_TYPE  =  B.ORDER_TYPE
 for more detail refer sheet [Data Map]
 else, system will inser tdata into
 Table:  TB_M_PART_CANDIDATE_DEST (A)
 for more detail refer sheet [Data Map]
 If data successfully inser or update system will go to next process
  and insert log detail
  (message no 5.a)
 else, system will stop process and insert log detail into
  (message no 5.b)
7. End log as SUCCESS
 Insert info log into [Log Detail] table
 (Message No 6)
 Update Log Status as SUCCESS process into
 [Log Header] table
8. End log as ERROR
 Insert info log into [Log Detail] table
 (Message No 7)
 Update Log Status as SUCCESS process into
 [Log Header] table
```

## Func Desc

**4. Functional Description**  
**4. Checking Basic Validation**  

|   |   |   |   |   |   |
|---|---|---|---|---|---|
| a. | Mandatory , Length and Format Checking |  |  |  |  |
|  | SN | Field | Mandatory | Length | Format |
|  | 1 | PART NO | Yes | 12 |  |
|  | 2 | DEST CODE | Yes | 7 |  |
|  | 3 | CASE/DAY | Yes | Int |  |
|  | 4 | PERIOD | Yes | 6 |  |
|  | 5 | ORDER_TYPE | Yes | 4 |  |

If there is any error found during mandatory checking, system will write log error in TB_R_LOG_D and stop process  
For detail of data mapping please refer to sheet PM point no 4  
If there is any error found during length checking, system will write log error in TB_R_LOG_D and stop process  
For detail of data mapping please refer to sheet PM point no 5  
If there is any error found during format checking, system will write log error in TB_R_LOG_D and stop process  
For detail of data mapping please refer to sheet PM point no 6  
b. · Duplication Checking  
**Key to check duplicate record in file:**  
SN · Field  

**1. PART_NO**

**2. DEST CODE**

**3. ORDER_TYPE**

**4. PERIOD**

If there is any duplicate record found in file, system will write log error in TB_R_LOG_D and stop process  
For detail of data mapping please refer to sheet PM point no 7  
Else , system will continue to next step  

## Data Map

**3. Data Edit Mapping**  
**1. Insert data into table temp**  
**Tamplate Upload (A)**  
Input Source · Relation  
No. · Field  

**1. PART NO**

**2. DEST CODE**

**3. CASE/DAY**

**4. ORDER_TYPE**

2. Insert or Update into permanent tabel  

| DB/File Name : | TB_T_PART_CANDIDATE_DEST (B) |   |   |
|---|---|---|---|
| Key |  | No | Field |
| Field | Value |  |  |

**1. PART_NO**

**2. DEST_CODE**

**3. CASE_DAY**

**4. PERIOD**

**5. ORDER_TYPE**

| DB/File Name : | TB_M_PART_CANDIDATE (C) |   |   |
|---|---|---|---|
| Key |  | No | Field |
| Field | Value |  |  |
| PART_NO | B.1 | 1 | PCS_CASE |

**2. TOTAL_PCS_DAY**

**Destination**  

| DB/File Name : |   | TB_T_PART_CANDIDATE_DEST |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
|  | PROCESS_ID |  | Generate by system |  |  |  |  |  |
| A.1 | PART_NO |  |  |  |  |  |  |  |
| A.2 | DEST_CODE |  |  |  |  |  |  |  |
| A.3 | CASE_DAY |  |  |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | Param.SystemDate |  |  |  |  |  |
|  | PERIOD |  | Param.SystemMonth |  |  |  |  |  |
| A.4 | ORDER_TYPE |  |  |  |  |  |  |  |

| DB/File Name : |   | TB_M_PART_CANDIDATE_DEST |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.1 | PART_NO |  |  |  |  |  |  |  |
| B.2 | DEST_CODE |  |  |  |  |  |  |  |
| B.3 | CASE_DAY |  |  |  |  |  |  |  |
|  | PCS_DAY |  | C.1 * B.3 |  |  |  |  |  |
|  | PERCENTAGE |  | ROUNDUP (PCS_DAY/C.2*100) |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | Param.SystemDate |  |  |  |  |  |

**CHANGED_BY**  
**CHANGED_DT**  

|   | PERIOD |   | Param.SystemMonth |   |   |   |   |   |
|---|---|---|---|---|---|---|---|---|
| DB/File Name : |  | TB_M_PART_CANDIDATE_DEST |  | Update/Insert | Update | Description |  |  |
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.3 | CASE_DAY |  |  |  |  |  | PART_NO | B.1 |
|  | PCS_DAY |  | C.1 * B.3 |  |  |  | DEST_CODE | B.2 |
|  | PERCENTAGE |  | ROUNDUP (PCS_DAY/C.2*100) |  |  |  | PERIOD | B.4 |
|  | CHANGED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CHANGED_DT |  | Param.SystemDate |  |  |  |  |  |

| DB/File Name : |   | TB_H_STG_APPOLE_EXPORT |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.4 | PERIOD |  |  |  |  |  |  |  |
| B.1 | NSP_PART_NO |  | XXXX-XXXX-XX (Separate per 5 digit) |  |  |  |  |  |
| B.2 | DEST_CODE |  | LEFT (B.2,5) |  |  |  |  |  |
|  | ACTION |  | EDIT' |  |  |  |  |  |
| B.1 | PART_NO |  |  |  |  |  |  |  |
| B.2 | BUYER_PD |  | RIGHT (B.2,2) |  |  |  |  |  |
| B.5 | ORDER_TYPE |  |  |  |  |  |  |  |
|  | TRANSPORT_CODE |  | '2' |  |  |  |  |  |
| C.1 | MAX_SHIPPING_BOX_RCS |  |  |  |  |  |  |  |
|  | SOURCE |  | 'BATCH' |  |  |  |  |  |
|  | SYNC_STATUS |  | '0' |  |  |  |  |  |
|  | SYNC_DT |  | SystemDate |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | SystemDate |  |  |  |  |  |
|  | CHANGED_BY |  | NULL |  |  |  |  |  |
|  | CHANGED_DT |  | NULL |  |  |  |  |  |

| DB/File Name : |   | TB_H_STG_GTOPAS |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.4 | PERIOD |  |  |  |  |  |  |  |
|  | ACTION |  | EDIT' |  |  |  |  |  |
|  | DEPOT_CODE |  | '01' |  |  |  |  |  |
| B.1 | P_NO |  | XXXX-XXXX-XX (Separate per 5 digit) |  |  |  |  |  |
| B.2 | DESTINATION_CODE |  |  |  |  |  |  |  |
|  | MAKER_CODE |  | 'A' |  |  |  |  |  |
|  | DOMESTIC_OVERSEAS |  | '2' |  |  |  |  |  |
|  | TOPAS_ORDER_TYPE |  | '3' |  |  |  |  |  |
|  | ORDER_TRANSPORTATION_CODE |  | '2' |  |  |  |  |  |
|  | SOURCE |  | 'BATCH |  |  |  |  |  |
|  | SYNC_STATUS |  | '0' |  |  |  |  |  |
|  | SYNC_DT |  | NULL |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | SystemDate |  |  |  |  |  |
|  | CHANGED_BY |  | NULL |  |  |  |  |  |
|  | CHANGED_DT |  | NULL |  |  |  |  |  |

| DB/File Name : |   | TB_H_STG_APPOLE_EXPORT |   | Update/Insert | Update | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.1 | NSP_PART_NO |  | XXXX-XXXX-XX (Separate per 5 digit) |  |  |  | PERIOD | B.4 |
|  | TRANSPORT_CODE |  | '2' |  |  |  | PART_NO | B.1 |
| C.1 | MAX_SHIPPING_BOX_RCS |  |  |  |  |  | DEST_CODE | LEFT (B.2,5) |
|  | SOURCE |  | 'BATCH' |  |  |  | BUYER_PD | RIGHT (B.2,2) |
|  | SYNC_STATUS |  | '0' |  |  |  | ORDER_TYPE | B.5 |
|  | SYNC_DT |  | SystemDate |  |  |  | ACTION | EDIT |
|  | CHANGED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CHANGED_DT |  | SystemDate |  |  |  |  |  |

| DB/File Name : |   | TB_H_STG_GTOPAS |   | Update/Insert | Update | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
|  | DEPOT_CODE |  | '01' |  |  |  | PERIOD | B.4 |
|  | MAKER_CODE |  | 'A' |  |  |  | ACTION | EDIT |
|  | DOMESTIC_OVERSEAS |  | '2' |  |  |  | P_NO | B.1 |
|  | TOPAS_ORDER_TYPE |  | '3' |  |  |  | DESTINATION_CODE | B.12 |
|  | ORDER_TRANSPORTATION_CODE |  | '2' |  |  |  |  |  |
|  | SOURCE |  | 'BATCH |  |  |  |  |  |
|  | SYNC_STATUS |  | '0' |  |  |  |  |  |
|  | SYNC_DT |  | NULL |  |  |  |  |  |
|  | CHANGED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CHANGED_DT |  | SystemDate |  |  |  |  |  |

## Logging Message

**5. Logging Message (File/DB)**  

| NO. | EVENT | CAUSE | TYPE | MSG ID | LOG MESSAGE | SYSTEM & USER ACTION |
|---|---|---|---|---|---|---|
| 1 | Event information | Start log | Info |  | {0} is started. | System : Inform user through log message |
|  |  |  |  |  | {0} : Function name |  |
| 2 | Event information | Insert data into table temp | Info |  | Executing {0} process | System : Inform user through log message |
|  |  |  |  |  | {0} : Process name |  |
|  |  |  |  |  | Exp : Executing Insert data into table temp |  |
| 3.a | Event information | Insert data into table temp | Info |  | Executing {0} process | System : Inform user through log message |
|  |  |  |  |  | {0} : Process name |  |
|  |  |  |  |  | Exp : Succesfully Insert data into table temp |  |
| 3.b | Event information | Insert data into table temp | Error |  | Error found : {0} | System : Inform user through log message |
|  |  |  |  |  | {0} : System error message |  |
|  |  |  |  |  | Exp : Invalid file format. Only .xlsx files are allowed |  |
| 4 | Event information | Checking Basic Validation | Info |  | Executing {0} process | System : Inform user through log message |
|  |  |  |  |  | {0} : Process name |  |
|  |  |  |  |  | Exp : Executing Checking Basic Validation |  |
| 4.a | Event information | Checking Basic Validation | Error |  | Error checking basic validation for Part No{1} and Dest Code {4}, {2} must {3}. | System : Inform user through log message |
|  |  |  |  |  | {1}: Part No |  |
|  |  |  |  |  | {2}: Field Name |  |
|  |  |  |  |  | {3}: Data type or mandatory checking |  |
|  |  |  |  |  | {4}: Dest Code |  |
| 4.b | Event information | Duplication validation | Error |  | Error duplication from Part No {0} and Dest Code {1} | System : Inform user through log message |
|  |  |  |  |  | {0}: Part No |  |
|  |  |  |  |  | {1}: Dest Code |  |
| 5 | Event information | Business Validation | Info |  | Executing {0} process | System : Inform user through log message |
|  |  |  |  |  | {0} : Process name |  |
|  |  |  |  |  | Exp : Executing Business Validation |  |
| 5.a | Event information | Business Validation | Error |  | Part No {0} not exist in table Part Master Candidate | System : Inform user through log message |
|  |  |  |  |  | {0}: PART_NO |  |
| 5.b | Event information | Business Validation | Error |  | Part No {0} not exist in table Destination Master {1} | System : Inform user through log message |
|  |  |  |  |  | {0}: PART_NO |  |
|  |  |  |  |  | {1}: DESTINATION_CD |  |
| 5.C | Event information | Business Validation | Error |  | Part No {0} Total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST) must less than Max Case/Day ' | System : Inform user through log message |
|  |  |  |  |  | {0}: PART_NO |  |
| 5.D | Event information | Business Validation | Error |  | ORDER TYPE MUST {0} | System : Inform user through log message |
|  |  |  |  |  | {0}: SELECT SYSTEM_VALUE FROM TB_M_SYSTEM |  |
|  |  |  |  |  | TB_M_SYSTEM WHERE SYSTEM_CODE = XDOCK_ORDER_TYPE |  |
| 6 | Event information | Insert or Update into permanet tabel | Info |  | Executing {0} process | System : Inform user through log message |
|  |  |  |  |  | {0} : Process name |  |
|  |  |  |  |  | Exp : Executing Insert or Update into permanet tabel |  |
| 6.a | Event information | Insert or Update into permanet tabel | Info |  | Executing {0} process | System : Inform user through log message |
|  |  |  |  |  | {0} : Process name |  |
|  |  |  |  |  | Exp : Succesfully Insert or Update into permanet tabel |  |
| 6.b | Event information | Insert or Update into permanet tabel | Error |  | Error found : {0} | System : Inform user through log message |
|  |  |  |  |  | {0} : System error message |  |
|  |  |  |  |  | Exp : Error Insert or Update into permanet tabel |  |
| 7 | Event information | Batch is ended with success | Info |  | {0} is ended with success | System : Inform user through log message |
|  |  |  |  |  | {0} : Batch ID |  |
| 8 | Event information | Batch is ended with error | Info |  | {0} is ended with error | System : Inform user through log message |
|  |  |  |  |  | {0} : Batch ID |  |
|  |  |  | Type | Y/N |  |  |
|  |  |  | Critical | Y |  |  |
|  |  |  | Warning | N |  |  |
|  |  |  | Error |  |  |  |
|  |  |  | Info |  |  |  |
|  |  |  | Confirm |  |  |  |
|  |  |  | Debug |  |  |  |

## Template Upload

| PART NO | DEST CODE | CASE/DAY | ORDER_TYPE |
|---|---|---|---|
| PART-009 | 9722D10 | 7 | ** |
| PART-009 | 9811110 | 7 | ** |
| PART-009 | 9715310 | 5 | ** |
| PART-011 | 9811110 | 28 | ** |
| PART-012 | 9722D10 | 40 | ** |
| PART-014 | 9811110 | 21 | ** |
| PART-014 | 9715310 | 23 | ** |
| PART-016 | 9722D10 | 17 | ** |
| PART-016 | 9715310 | 16 | ** |
| PART-018 | 9722D10 | 26 | ** |
| PART-020 | 9715310 | 17 | ** |
| PART-020 | 9811110 | 21 | ** |

## TB_M_SYSTEM

| SYSTEM_TYPE | SYSTEM_CD | SYSTEM_VALUE | REMARK | CREATED_BY | CREATED_DT | CHANGED_BY | CHANGED_DT |
|---|---|---|---|---|---|---|---|
| XDOCK_ORDER_TYPE | XDOCK_ORDER_TYPE | 9 | XDOCK_ORDER_TYPE | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |
| XDOCK_ORDER_TYPE | XDOCK_ORDER_TYPE | 3 | XDOCK_ORDER_TYPE | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |
| XDOCK_ORDER_TYPE | XDOCK_ORDER_TYPE | ** | XDOCK_ORDER_TYPE | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |

## Design DB

| TB_M_PART_CANDIDATE_DEST |   |   |   | TB_T_PART_CANDIDATE_DEST |   |   |
|---|---|---|---|---|---|---|
| PART_NO | VARCHAR(15) | PK, FK | Not Null | PROCESS_ID | BIGINT | Not Null |
| DEST_CODE | CHAR(7) | PK, FK | Not Null | PART_NO | VARCHAR(MAX) | Null |
| PERIOD | DATETIME | PK | Not Null | DEST_CODE | VARCHAR(MAX) | Null |
| CASE_DAY | INT |  | Not Null | PERIOD | VARCHAR(MAX) | Null |
| PCS_DAY | INT |  | Not Null | ORDER_TYPE | VARCHAR(MAX) | Null |
| PERCENTAGE | INT |  | Not Null | CASE_DAY | VARCHAR(MAX) | Null |
| CREATED_BY | VARCHAR(20) |  | Not Null | CREATED_BY | VARCHAR(20) | Null |
| CREATED_DT | DATETIME |  | Not Null | CREATED_DT | DATETIME | Null |
| CHANGED_BY | VARCHAR(20) |  | Null |  |  |  |
| CHANGED_DT | DATETIME |  | Null |  |  |  |

## Web prototype: implemented and differences from the DR

Source: `app/src/features/crossdock/uploadBatch.ts` (`runMappingUpload`). Runs in the browser on the .xlsx chosen with [Browse] on the
Mapping Destination tab, then [Upload]. Period of the rows = N (system month). The batch stops at the first failing step and ends
with message 8.

### Steps as implemented

| Step | Web behaviour | Log |
|---|---|---|
| 1 | Start log | 1 `{function} is started.` |
| 2-3 | Read sheet 1, columns PART NO, DEST CODE, CASE/DAY, ORDER_TYPE into TB_T_PART_CANDIDATE_DEST with PROCESS_ID; PERIOD = N. | 2, 3.a, 3.b |
| 4.a | PART NO max 12, DEST CODE max 7, CASE/DAY Int, PERIOD YYYYMM, ORDER_TYPE max 2 | 4, 4.a `Error checking basic validation for Part No{n} and Dest Code {d}, {field} must {rule}.` |
| 4.b | Duplicate PART_NO + DEST CODE + ORDER_TYPE + PERIOD in the file | 4.b `Error duplication from Part No {n} and Dest Code {d}` |
| 5.a | No candidate of period N for the part | 5.a `Part No {n} not exist in table Part Master Candidate` |
| 5.b | DEST CODE not in the destination master | 5.b `Part No {n} not exist in table Destination Master {d}` |
| 5.C | SUM(CASE_DAY) per part, the file values replacing the rows of the same key, above Max Case/Day | 5.C `Part No {n} Total CASE/DAY mapping destination ({sum}) must less than Max Case/Day` |
| 5.D | ORDER_TYPE not in `**`, 9, 3 | 5.D `ORDER TYPE MUST **, 9, 3` |
| 6 | Insert or update TB_M_PART_CANDIDATE_DEST (PCS_DAY = PCS_CASE x CASE_DAY, PERCENTAGE = ROUNDUP(PCS_DAY / TOTAL_PCS_DAY x 100)); EXPORT and GTOPAS staging per added / changed destination (SOURCE BATCH). No TB_H_PART_CANDIDATE row. | 6, 6.a, 6.b |
| 7 / 8 | End with success / error | 7, 8 |

### Where the web differs from the DR

| DR | Web | Reason |
|---|---|---|
| ORDER_TYPE Varchar(4) | Length 2 | Final ERD. |
| Func Flow 5: `If B.MAX_CASE_DAY =< SUM(D.CASE_DAY)` stops (a full allocation is refused) | Refused only when SUM(CASE_DAY) > Max Case/Day (a full allocation is allowed) | Same rule as the screen. |
| SYNC_DT = SystemDate on the staging insert | SYNC_DT null until [Sync] | SYNC_DT is the time of the [Sync] click. |
| MAX_SHIPPING_BOX_RCS | MAX_SHIPPING_BOX_PCS | Final ERD column name. |
