# XD02 – Cross Dock Part Master Upload Batch

> Converted from the DR UISS `deliverables/dr_uiss/DR_XD02_UISS_Batch_CrossDockPartMasterUpload.xlsx` (edited by the user, 7-Dec). Do not edit by hand: change the DR workbook (or `prepare_code/dr_web_notes/` for the web notes) and run `python3 prepare_code/build_md_dr.py`. Pictures and flow boxes of the workbook are shapes and are not converted: see the web prototype (`app/`, menu Master > Cross Dock Part Master). The last section lists what the web implements and where it differs from the DR.

> The spec-based UISS before the DR is kept in `prepare_code/uiss/before_dr/` (staging write rules in more detail).

| Phase | Project | Block | Function | Version | Created | By | Type |
|---|---|---|---|---|---|---|---|
| DR | NCS | Transaction | XD02_Batch_CrossDockPartMasterUpload |  |  |  | Batch |

## Revision

Revision Historical Record · Revision a.b means "a = official release, b = modification/change"  

| Revision | Author | Revised Date | Reviewed By | Revision Description |
|---|---|---|---|---|
| 0.1 | FID) Zsi Zsi | 2026-11-05 |  | Newly created |

## Gen Desc

**1. General Description**  

**1. OBJECTIVE**

- Cross Dock Part Master Upload is batch process that executed when user click [Upload]  
button in Part Master Cross Dock - Part List Screen  
- · This function can update and insert new data Part List  

**2. OPERATION FLOW**

Operation flow image is from UR's Batch Function Outline document  
**Cross Dock Part Master Upload Batch**  
**Type**  
**CSV**  
**Excel**  
**DB**  
**Screen**  

**3. INPUT/OUTPUT**

**a. Input**  

| No | Data Source Name | Type | Input Item Name List | Description |
|---|---|---|---|---|
| 1 | Cross Dock Part Master.xlxs | Excel |  |  |
| 2 | TB_T_PART_CANDIDATE | DB |  | NSP |
| 3 | TB_M_PART_MASTER | DB |  | NSP |

**b. Output**  

| No | Data Source Name | Type | Input Item Name List | Description |
|---|---|---|---|---|
| 1 | TB_M_PART_CANDIDATE | DB |  | NSP |
| 2 | TB_H_PART_CANDIDATE | DB |  | NSP |

**4. TRIGGER**  
Button [Upload] from Part Master Cross Dock - Part List Screen  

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
 Table:  TB_T_PART_CANDIDATE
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
  System will check data from TB_T_PART_CANDIDATE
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
 Table:  TB_T_PART_CANDIDATE (A)
    TB_M_PART_MASTER (B)
    TB_M_PART_CANDIDATE_DEST (C)
    TB_M_PART_CANDIDATE (D)
 Key Join:
    PART_NO
 Condition: PERIOD = N+1
 If data not exist system will stop process and insert error log
   into TB_R_LOG_D
   (message no 5.a)
  else, system will go to next process
 If D.MAX_CASE_DAY >= SUM(C.CASE_DAY)
  then system will will stop process and insert error log
   into TB_R_LOG_D
   (message no 5Ba)
  else, system will go to next process
5a. Insert info log
 Insert info log into [Log Detail] table
 (Message No 6)
6. Insert into permanet tabel
 System will check data from
 Table:  TB_M_PART_CANDIDATE (A)
    TB_T_PART_CANDIDATE (B)
 Key checking:
    A.PART_NO = B.PART_NO
 If data exist system will update data into
 Table:  TB_M_PART_CANDIDATE (A)
 Key update:
    PART_NO = Param.PartNo
 and insert data into
 Table:  TB_H_PART_CANDIDATE
    TB_H_STG_APPOLE_KANBAN
 for more detail refer sheet [Data Map]
 else, system will inser data into
 Table:  TB_M_PART_CANDIDATE (A)
 Key update:
 and insert data into
 Table:  TB_H_PART_CANDIDATE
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
|  | 1 | PART No | Yes | 12 |  |
|  | 2 | MIN MAD | Yes | Int |  |
|  | 3 | PCS/Case | Yes | Int |  |
|  | 4 | MAX Case/Day | Yes | Int |  |
|  | 5 | Part Status | Yes | 1 |  |
|  | 6 | Action | Yes | 1 |  |
|  | 7 | Effective Start Date | Yes |  | YYYY-MM-DD |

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

If there is any duplicate record found in file, system will write log error in TB_R_LOG_D and stop process  
For detail of data mapping please refer to sheet PM point no 7  
Else , system will continue to next step  

## Data Map

**3. Data Edit Mapping**  
**1. Insert data into table temp**  
**Tamplate Upload (A)**  

| Input Source | Relation |
|---|---|
| No. | Field |
| 1 | PART No |

**2. MIN MAD**

|   |   |
|---|---|
| 3 | PCS/Case |
| 4 | MAX Case/Day |
| 5 | Part Status |
| 6 | Effective Start Date |
| 7 | Period |

**2. Insert into permanent tabel**  

| DB/File Name : | TB_T_PART_CANDIDATE (B) |   |   |
|---|---|---|---|
| Key |  | No | Field |
| Field | Value |  |  |

**1. PART_NO**

**2. MIN_MAD**

**3. PCS_CASE**

**4. MAX_CASE_DAY**

**5. EFFECTIVE_START_DATE**

**6. PART_STATUS**

**7. PROCESS_ID**

**8. PERIOD**

| DB/File Name : | TB_M_PART_MASTER (C) |   |   |
|---|---|---|---|
| Key |  | No | Field |
| Field | Value |  |  |
| PART_NO | B.1 | 1 | PART_NO |
| GETDATE () | BETWEEN | 2 | PART_NAME |

**VALID FROM AND TO**  

| DB/File Name : | TB_M_PART_CANDIDATE (D) |   |   |
|---|---|---|---|
| Key |  | No | Field |
| Field | Value |  |  |
| PART_NO | B.1 | 1 | SYNC_STS |
| PERIOD | N-1 |  |  |

| DB/File Name : | TB_M_PART_CANDIDATE_DEST (E) |   |   |
|---|---|---|---|
| Key |  | No | Field |
| Field | Value |  |  |
| PART_NO | B.1 | 1 | DEST_CD |
| PERIOD | N-1 |  |  |

**2. Update into permanent tabel**  

**Destination**  

| DB/File Name : |   | TB_T_PART_CANDIDATE |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
|  | PROCESS_ID |  | Generate by system |  |  |  |  |  |
| A.1 | PART_NO |  |  |  |  |  |  |  |
| A.2 | MIN_MAD |  |  |  |  |  |  |  |
| A.3 | PCS_CASE |  |  |  |  |  |  |  |
| A.4 | MAX_CASE_DAY |  |  |  |  |  |  |  |
| A.6 | EFFECTIVE_START_DATE |  |  |  |  |  |  |  |
| A.5 | PART_STATUS |  |  |  |  |  |  |  |
| A.7 | PERIOD |  |  |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | Param.SystemDate |  |  |  |  |  |

**CHANGED_BY**  
**CHANGED_DT**  

| DB/File Name : |   | TB_M_PART_CANDIDATE |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.1 | PART_NO |  |  |  |  |  |  |  |
| C.2 | PART_NAME |  |  |  |  |  |  |  |
| A.8 | PERIOD |  |  |  |  |  |  |  |
| B.2 | MIN_MAD |  |  |  |  |  |  |  |
| B.3 | PCS_CASE |  |  |  |  |  |  |  |
| B.4 | MAX_CASE_DAY |  |  |  |  |  |  |  |
|  | TOTAL_PCS_DAY |  | B.3 * B.4 |  |  |  |  |  |
| B.5 | EFFECTIVE_START_DATE |  |  |  |  |  |  |  |
| B.6 | PART_STATUS |  |  |  |  |  |  |  |
|  | SYNC_STATUS |  | 0 |  |  |  |  |  |
|  | SYNC_DT |  | Null |  |  |  |  |  |
|  | SYNC_MESSAGE |  | Null |  |  |  |  |  |
|  | LAST_SOURCE |  | 'UPLOAD' |  |  |  |  |  |
| B.7 | LAST_UPLOAD_ID |  |  |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | Param.SystemDate |  |  |  |  |  |

**CHANGED_BY**  
**CHANGED_DT**  

| DB/File Name : |   | TB_H_PART_CANDIDATE |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
|  | HIST_ID |  | Null |  |  |  |  |  |
| B.1 | PART_NO |  |  |  |  |  |  |  |
| A.8 | PERIOD |  |  |  |  |  |  |  |
|  | EVENT_TYPE |  | Add |  |  |  |  |  |
|  | SOURCE |  | Upload |  |  |  |  |  |
| B.7 | UPLOAD_ID |  |  |  |  |  |  |  |
|  | DEST_CODE |  | Null |  |  |  |  |  |
| A.1-A.6 | FIELD_NAME |  |  |  |  |  |  |  |
|  | OLD_VALUE |  | Null |  |  |  |  |  |
| A.1-A.7 | NEW_VALUE |  | Value |  |  |  |  |  |

**REMARK**  

| CREATED_BY | Param.UserLogin |
|---|---|
| CREATED_DT | Param.SystemDate |

| DB/File Name : |   | TB_H_STG_APPOLE_KANBAN |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.8 | PERIOD |  |  |  |  |  |  |  |
|  | ACTION |  | 'ADD' |  |  |  |  |  |
| B.5 | PART_STATUS |  |  |  |  |  |  |  |
|  | OPERATOR_ID |  | 'P6' |  |  |  |  |  |
| B.1 | PART_NO |  |  |  |  |  |  |  |
| C.2 | PART_NAME |  |  |  |  |  |  |  |
| B.3 | SHIPPING_BOX_QTY |  |  |  |  |  |  |  |
| B.4 | MAX_SHIPPING_BOX_QTY |  |  |  |  |  |  |  |
|  | MAX_ALLOWANCE_QTY |  | B.3*B.4 |  |  |  |  |  |
|  | OPERATION_TYPE |  | IF B.4 N-1 > B.4  THAN '1' |  |  |  |  |  |

**IF B.4 N-1 < B.4  THAN '2'**  
IF B.4 N.1 = B.4 AND B.3 N-1 <> B.3 THAN '3'  
**IF B.1 N-1 = 0 THAN '4'**  
IF B.4, B.3 N-1 = B.4, B.3 AND D.1 N-1 <> D.1 THAN 5  

| SOURCE | 'UPLOAD' |
|---|---|
| SYNC_STATUS | '0' |
| SYNC_DT | NULL |
| CREATED_BY | Param.UserLogin |
| CREATED_DT | SystemDate |
| CHANGED_BY | NULL |
| CHANGED_DT | NULL |

| DB/File Name : |   | TB_M_PART_CANDIDATE |   | Update/Insert | Update | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.2 | MIN_MAD |  |  |  |  |  | PART_NO | B.1 |
| B.3 | PCS_CASE |  |  |  |  |  | PERIOD | A.7 |
| B.4 | MAX_CASE_DAY |  |  |  |  |  |  |  |
|  | TOTAL_PCS_DAY |  | B.3 * B.4 |  |  |  |  |  |

| B.6 | PART_STATUS |   |
|---|---|---|
| B.7 | LAST_UPLOAD_ID |  |
|  | CHANGED_BY | Param.UserLogin |
|  | CHANGED_DT | Param.SystemDate |

| DB/File Name : |   | TB_H_PART_CANDIDATE |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
|  | HIST_ID |  | Null |  |  |  |  |  |
| B.1 | PART_NO |  |  |  |  |  |  |  |
| A.7 | PERIOD |  | Null |  |  |  |  |  |
|  | EVENT_TYPE |  | Edit |  |  |  |  |  |
|  | SOURCE |  | Upload |  |  |  |  |  |
| B.7 | UPLOAD_ID |  |  |  |  |  |  |  |
|  | DEST_CODE |  | Null |  |  |  |  |  |
| A.1-A.6 | FIELD_NAME |  |  |  |  |  |  |  |
|  | OLD_VALUE |  | GET (VALUE) FROM TB_M_PART_CANDIDATE |  |  |  |  |  |

**WHERE PART_NO = Param.PartNo**  
**REMARK**  

| CREATED_BY | Param.UserLogin |
|---|---|
| CREATED_DT | Param.SystemDate |

| DB/File Name : |   | TB_H_STG_APPOLE_KANBAN |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.8 | PERIOD |  |  |  |  |  |  |  |
|  | ACTION |  | 'EDIT' |  |  |  |  |  |
| B.5 | PART_STATUS |  |  |  |  |  |  |  |
|  | OPERATOR_ID |  | 'P6' |  |  |  |  |  |
| B.1 | PART_NO |  |  |  |  |  |  |  |
| C.2 | PART_NAME |  |  |  |  |  |  |  |
| B.3 | SHIPPING_BOX_QTY |  |  |  |  |  |  |  |
| B.4 | MAX_SHIPPING_BOX_QTY |  |  |  |  |  |  |  |
|  | MAX_ALLOWANCE_QTY |  | B.3*B.4 |  |  |  |  |  |
|  | OPERATION_TYPE |  | IF B.4 N-1 > B.4  THAN '1' |  |  |  |  |  |

**IF B.4 N-1 < B.4  THAN '2'**  
IF B.4 N.1 = B.4 AND B.3 N-1 <> B.3 THAN '3'  
**IF B.1 N-1 = 0 THAN '4'**  
IF B.4, B.3 N-1 = B.4, B.3 AND D.1 N-1 <> D.1 THAN 5  

| SOURCE | 'UPLOAD' |
|---|---|
| SYNC_STATUS | '0' |
| SYNC_DT | NULL |
| CREATED_BY | Param.UserLogin |
| CREATED_DT | SystemDate |
| CHANGED_BY | NULL |
| CHANGED_DT | NULL |

| DB/File Name : |   | TB_H_STG_APPOLE_KANBAN |   | Update/Insert | Update | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.5 | PART_STATUS |  |  |  |  |  | PERIOD | B.8 |
|  | OPERATOR_ID |  | 'P6' |  |  |  | ACTION | EDIT |
| C.2 | PART_NAME |  |  |  |  |  | PART_NO | B.1 |
| B.3 | SHIPPING_BOX_QTY |  |  |  |  |  |  |  |
| B.4 | MAX_SHIPPING_BOX_QTY |  |  |  |  |  |  |  |
|  | MAX_ALLOWANCE_QTY |  | B.3*B.4 |  |  |  |  |  |
|  | OPERATION_TYPE |  | IF B.4 N-1 > B.4  THAN '1' |  |  |  |  |  |

**IF B.4 N-1 < B.4  THAN '2'**  
IF B.4 N.1 = B.4 AND B.3 N-1 <> B.3 THAN '3'  
**IF B.1 N-1 = 0 THAN '4'**  
IF B.4, B.3 N-1 = B.4, B.3 AND D.1 N-1 <> D.1 THAN 5  

| SOURCE | 'UPLOAD' |
|---|---|
| SYNC_STATUS | '0' |
| SYNC_DT | NULL |
| CREATED_BY | Param.UserLogin |
| CREATED_DT | SystemDate |
| CHANGED_BY | NULL |
| CHANGED_DT | NULL |

A.1-A.7 · NEW_VALUE · Value  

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
| 4.a | Event information | Checking Basic Validation | Error |  | Error checking basic validation for Part No{1}, {2} must {3}. | System : Inform user through log message |
|  |  |  |  |  | {1}: Part No |  |
|  |  |  |  |  | {2}: Field Name |  |
|  |  |  |  |  | {3}: Data type or mandatory checking |  |
| 4.b | Event information | Duplication validation | Error |  | Error duplication from Part No {0} | System : Inform user through log message |
|  |  |  |  |  | {0}: Part No |  |
| 5 | Event information | Business Validation | Info |  | Executing {0} process | System : Inform user through log message |
|  |  |  |  |  | {0} : Process name |  |
|  |  |  |  |  | Exp : Executing Business Validation |  |
| 5.a | Event information | Business Validation | Error |  | Part No {0} not exist in table Part Master | System : Inform user through log message |
|  |  |  |  |  | {0}: PART_NO |  |
| 5.b | Event information | Business Validation | Error |  | Part No {0} Max Case/Day must more than total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST)' | System : Inform user through log message |
|  |  |  |  |  | {0}: PART_NO |  |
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

| PART No | PERIOD | MIN MAD | PCS/Case | MAX Case/Day | Part Status | Effective Start Date | Lagend: |   |
|---|---|---|---|---|---|---|---|---|
| PART-009 |  | 691 | 5 | 19 | 2 | 2026-06-02 | Part Status | 1: Inactive |
| PART-010 |  | 162 | 28 | 28 | 1 | 2026-06-24 |  | 2: Active |
| PART-011 |  | 122 | 50 | 38 | 2 | 2026-06-25 |  | 0: Candidate |
| PART-012 |  | 112 | 54 | 40 | 2 | 2026-06-26 |  |  |
| PART-013 |  | 873 | 56 | 47 | 2 | 2026-06-27 |  |  |
| PART-014 |  | 308 | 29 | 44 | 2 | 2026-06-01 |  |  |
| PART-015 |  | 841 | 27 | 45 | 2 | 2026-06-02 |  |  |
| PART-016 |  | 626 | 39 | 33 | 2 | 2026-06-03 |  |  |
| PART-017 |  | 359 | 24 | 23 | 1 | 2026-06-04 |  |  |

## Design DB

| TB_M_PART_CANDIDATE |   |   |   | TB_T_PART_CANDIDATE |   |   | TB_H_PART_CANDIDATE |   |   |   |
|---|---|---|---|---|---|---|---|---|---|---|
| PART_NO | VARCHAR(15) | PK, FK | Not Null | PROCESS_ID | BIGINT | Null | HIST_ID | BIGINT | PK | Null |
| PART_NAME | VARCHAR(50) |  | Not Null | PART_NO | VARCHAR(MAX) | Null | PART_NO | VARCHAR(TBD) | FK | Not Null |
| MIN_MAD | INT |  | Not Null | PERIOD | VARCHAR(MAX) | Null | PERIOD | CHAR(6) |  | Not Null |
| PCS_CASE | INT |  | Not Null | MIN_MAD | VARCHAR(MAX) | Null | EVENT_TYPE | VARCHAR(10) |  | Not Null |
| MAX_CASE_DAY | INT |  | Not Null | PCS_CASE | VARCHAR(MAX) | Null | SOURCE | VARCHAR(10) |  | Not Null |
| TOTAL_PCS_DAY | INT |  | Not Null | MAX_CASE_DAY | VARCHAR(MAX) | Null | UPLOAD_ID | VARCHAR(500) |  | Null |
| EFFECTIVE_START_DATE | DATE |  | Not Null | PERIOD | VARCHAR(MAX) | Null | DEST_CODE | CHAR(7) |  | Null |
| PART_STATUS | VARCHAR(1) |  | Not Null | PART_STATUS | VARCHAR(MAX) | Null | FIELD_NAME | VARCHAR(30) |  | Not Null |
| SYNC_STATUS | VARCHAR(1) |  | Not Null | CREATED_BY | VARCHAR(20) | Null | OLD_VALUE | VARCHAR(255) |  | Null |
| SYNC_DT | DATETIME |  | Null | CREATED_DT | DATETIME | Null | NEW_VALUE | VARCHAR(255) |  | Not Null |
| SYNC_MESSAGE | VARCHAR(500) |  | Null | CHANGED_BY | VARCHAR(20) | Null | REMARK | VARCHAR(500) |  | Null |
| LAST_SOURCE | VARCHAR(20) |  | Null | CHANGED_DT | DATETIME | Null | CREATED_BY | VARCHAR(20) |  | Not Null |
| LAST_UPLOAD_ID | VARCHAR(500) |  | Null |  |  |  | CREATED_DT | DATETIME |  | Not Null |
| CREATED_BY | VARCHAR(20) |  | Not Null |  |  |  |  |  |  |  |
| CREATED_DT | DATETIME |  | Not Null |  |  |  |  |  |  |  |
| CHANGED_BY | VARCHAR(20) |  | Null |  |  |  |  |  |  |  |
| CHANGED_DT | DATETIME |  | Null |  |  |  |  |  |  |  |

## Web prototype: implemented and differences from the DR

Source: `app/src/features/crossdock/uploadBatch.ts` (`runPartUpload`). Runs in the browser on the .xlsx chosen with [Browse] on the
Part List tab, then [Upload]. The modal shows the log lines (TB_R_LOG_D) while the batch runs. The batch stops at the first failing
step and ends with message 8.

### Steps as implemented

| Step | Web behaviour | Log |
|---|---|---|
| 1 | Start log | 1 `{function} is started.` |
| 2-3 | Read sheet 1, header row matched by title. File not .xlsx: `Invalid file format. Only .xlsx files are allowed`. Missing column or no data row: error. Rows go to TB_T_PART_CANDIDATE with PROCESS_ID. Blank PERIOD = N+1. | 2, 3.a, 3.b |
| 4.a | Mandatory, length, format per field: PART No max 12, PERIOD YYYYMM and = N+1, MIN MAD / PCS/Case / MAX Case/Day Int, Part Status 0 / 1 / 2. Every failing field of every row is logged. | 4, 4.a `Error checking basic validation for Part No{n}, {field} must {rule}.` |
| 4.b | Duplicate PART_NO in the file | 4.b `Error duplication from Part No {n}` |
| 5.a | Part not in TB_M_PART_MASTER (valid today) | 5, 5.a `Part No {n} not exist in table Part Master` |
| 5.b | Existing candidate of the period: Max Case/Day below SUM(CASE_DAY) | 5.b `Part No {n} Max Case/Day must more than total CASE/DAY mapping destination ({sum})` |
| 6 | Insert or update TB_M_PART_CANDIDATE (update: MIN_MAD, PCS_CASE, MAX_CASE_DAY, TOTAL_PCS_DAY, PART_STATUS, LAST_UPLOAD_ID, CHANGED_*); TB_H_PART_CANDIDATE per field (SOURCE Upload, UPLOAD_ID = PROCESS_ID); KANBAN staging for an Active part (SOURCE UPLOAD). | 6, 6.a, 6.b |
| 7 / 8 | End with success / error | 7 `{batch id} is ended with success`, 8 `... is ended with error` |

### Where the web differs from the DR

| DR | Web | Reason |
|---|---|---|
| Template columns PART No, MIN MAD, PCS/Case, MAX Case/Day, Part Status, Effective Start Date (+ Action legend E / N) | PART No, PERIOD, MIN MAD, PCS/Case, MAX Case/Day, Part Status. No Action column: insert or update follows whether PART_NO + PERIOD exists. | Final ERD has no Effective Start Date; PERIOD is the key. |
| Func Desc PART No length 12 | Kept 12 in the check; the table column is 15 | DR and ERD differ: to confirm. |
| Func Flow 5: `If D.MAX_CASE_DAY >= SUM(C.CASE_DAY)` stops | Stops when Max Case/Day < SUM(CASE_DAY) | The DR condition reads inverted; the web uses the screen rule. |
| TB_H_PART_CANDIDATE PERIOD Null | PERIOD written | Final ERD PK. |
| KANBAN staging with SOURCE BATCH on every row | Only for an Active part, SOURCE UPLOAD | Same rule as the screen. |
