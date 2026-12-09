# XD01 – Cross Dock Part Master Screen

> Converted from the DR UISS `deliverables/dr_uiss/DR_XD01_UISS_Screen_CrossDockPartMaster_1.xls` (edited by the user, 7-Dec). Do not edit by hand: change the DR workbook (or `prepare_code/dr_web_notes/` for the web notes) and run `python3 prepare_code/build_md_dr.py`. Pictures and flow boxes of the workbook are shapes and are not converted: see the web prototype (`app/`, menu Master > Cross Dock Part Master). The last section lists what the web implements and where it differs from the DR.

> The spec-based UISS before the DR is kept in `prepare_code/uiss/before_dr/` (staging write rules in more detail).

| Phase | Project | Block | Function | Version | Created | By | Type |
|---|---|---|---|---|---|---|---|
| DR | Cross Dock | Master | XD01_CrossDockPartMaster_Screen | 0.1 | 2026-11-03 | FID) Zsi Zsi | Screen |

## Revision

Revision Historical Record · Revision a.b means "a = official release, b = modification/change"  

| Revision | Author | Revised Date | Reviewed By | Revision Description |
|---|---|---|---|---|
| 0.1 | FID) Zsi Zsi | 2026-11-03 |  | Newly Created |

## Gen Desc

**1. General Description**  

**1. OBJECTIVE**

- This function is used to view the Part List data and Destination Mapping  
**for Cross Dock Master Parts.**  
- On this screen, users can add new parts and update destination mappings  
either through the upload function or directly from the screen.  
- This screen also provides a DAD Calculation button, which users can use to trigger the  
**DAD calculation process.**  

**2. DISPLAY CONTENTS**

**1. Display Items**  
Refer to 'UI-Item Description (ID)' sheet for more detail.  
**2. Display Order**  

| No. | Field | Order |
|---|---|---|
| 1 | Change Date | Desc |

**3. FUNCTION BUTTONS**

**Part List**  

| No. | Button | Function |
|---|---|---|
| 1 | Browse | Open folder to choose upload file |
| 2 | Upload | Add data with Upload Xlsx |
| 3 | Download Template | Hyperlink download template file |
| 4 | Search | To search data in grid |
| 5 | Clear | To Clear data in gris |
| 6 | Add | To add new data part list |
| 7 | Calc DAD | To Call batch DAD calculation |
| 8 | Edit | To edit data part list |
| 9 | History | To view data history edit or add data part list |

**Mapping Destination**  

| No. | Button | Function |
|---|---|---|
| 1 | Browse | Open folder to choose upload file |
| 2 | Upload | Add data with Upload Xlsx |
| 3 | Download Template | Hyperlink download template file |
| 4 | Search | To search data in grid |
| 5 | Clear | To Clear data in gris |
| 6 | Add | To add new part mapping destination |
| 7 | Expand | To view data part mapping destination |
| 8 | Edit | To edit new part mapping destination |
| 9 | Delete | To delete new part mapping destination |

**4. BUTTONS SETTING**

The following matrix explains button availability according to the following screen modes:  
**1. Screen Mode**  

| SN | Screen Mode | No. | Section | Description |
|---|---|---|---|---|
| 1 | Initial Mode | A | Search Options | Display with all fields are enable |
|  |  | B | Body Section | Grid header is displayed with no record rendered |
| 2 | Search Mode (Data No Found) | A | Search Options | Display with all fields are enable |
|  |  | B | Body Section | Grid header is displayed with no record rendered |
| 3 | Search Mode (Data Found) | A | Search Options | Display with all fields are enable |
|  |  | B | Body Section | Grid header is displayed with record rendered |

**2. Main Button & Input Control**  
**Buttons (E=Enable, D=Disable)**  
**Part List**  

| SN | Browse | Upload | Download Template | Search | Clear | Add | Calc DAD | Edit | History |
|---|---|---|---|---|---|---|---|---|---|
| 1 | E | E | E | E | D | E | E | D | D |
| 2 | E | E | E | E | D | E | E | D | D |
| 3 | E | E | E | E | E | E | E | E | E |

**Mapping Destination**  

| SN | Browse | Upload | Download Template | Search | Clear | Add | Calc DAD | Edit | History |
|---|---|---|---|---|---|---|---|---|---|
| 1 | E | E | E | E | D | E | E | D | D |
| 2 | E | E | E | E | D | E | E | D | D |
| 3 | E | E | E | E | E | E | E | E | E |

**3. Navigation Buttons Control**  
The following matrix explains according to the following  
navigation button availability conditions:  

|   |   |   |
|---|---|---|
| 1. | Total number of records ≤ N record. |  |
|  | a. | Current page is the first page. |
| 2. | Total number of records > N record. |  |
|  | a. | Current page is the first page. |
|  | b. | Current page is in the middle of pages. |
|  | c. | Current page is the last page. |

**Buttons**  

| No. | First | Prev | Next | Last | Go |
|---|---|---|---|---|---|
| 1.a | D | D | D | D | D |
| 2.a. | D | D | E | E | E |
| 2.b. | E | E | E | E | E |
| 2.c. | E | E | D | D | E |

All navigation buttons are disabled if no record displayed in body section.  

## Screen Flow

**2. Screen Flow**  
**A. Part List**  
**B. Mapping Destination**  

## Screen Layout

**3. Screen Design**  
Figure 1.  Initial Mode Screen - Cross Dock Kanban Part Master  
Figure 2.  Search Data No Found Mode Screen - Cross Dock Kanban Part Master  
Figure 3.  Search Data Found Mode Screen - Cross Dock Kanban Part Master  
Figure 4.  Add Mode Screen - Cross Dock Kanban Part Master  
Figure 5.  Edit Mode Screen - Cross Dock Kanban Part Master  
Figure 6.  History Mode Screen - Cross Dock Kanban Part Master  
Figure 7.  Initial Mode Screen - Export Customer Corss Dock Master  
Figure 8.  Search No Data Found Mode Screen - Export Customer Corss Dock Master  
Figure 9.  Search Data Found Mode Screen - Export Customer Corss Dock Master  
Figure 10.  Expand Mode Screen - Export Customer Corss Dock Master  
Figure 11.  Add/Edit Mode Screen - Export Customer Corss Dock Master  

## Item Desc

**4. Item Description**  

| No. | Item Name | Data Source / Key-in/Table Name / Field Name / Type / Len | I/O | Attribute / Control Obj / Justified | Initial Value | Req. (Y/N) | Format | Validation | Description |
|---|---|---|---|---|---|---|---|---|---|
| **Part List** |  |  |  |  |  |  |  |  |  |
| **Searching Criteria** |  |  |  |  |  |  |  |  |  |
| 1 | Part No | TB_M_PART_MASTER<br>PART_NO<br>Varchar<br>15 | I | Dropdown<br>Left | Blank |  |  | DISTINCT, GETDATE () BETWEEN VALID_FROM AND VALID_TO |  |
| 2 | Part Name | TB_M_PART_MASTER<br>PART_NAME<br>Varchar<br>40 | I | Free Text<br>Left | Blank |  |  |  |  |
| 3 | Period | Dateime | I | Datepicker<br>Left | System Date |  | YYYY-MM |  |  |
| 4 | Part Status | TB_M_SYSTEM<br>SYSTEM_CD + - +SYSTEM_VALUE<br>Varchar<br>1 | I | Blank<br>Left |  |  |  |  |  |
| 5 | Last Calc | TB_M_PART_CANDIDATE<br>CALC_DT<br>Dateime | O | Label<br>Left | Value |  |  | MAX (CALC_DT) |  |
| **Grid View** |  |  |  |  |  |  |  |  |  |
| 1 | Action |  |  |  |  |  |  |  |  |
| 2 | Part No | TB_M_PART_CANDIDATE<br>PART_NO<br>Varchar<br>15 | O | Label<br>Left | Value |  |  |  |  |
| 3 | Part Name | TB_M_PART_CANDIDATE<br>PART_NAME<br>Varchar<br>40 | O | Label<br>Left | Value |  |  |  |  |
| 4 | Period | TB_M_PART_CANDIDATE<br>PERIOD<br>Varchar<br>6 | O | Label<br>Center | Value |  | YYYYMM |  |  |
| 5 | Min MAD (PCS) | TB_M_PART_CANDIDATE<br>MIN_MAD<br>Int | O | Label<br>Right | Value |  |  |  |  |
| 6 | PCS/Case | TB_M_PART_CANDIDATE<br>PCS_CASE<br>Int | O | Label<br>Right | Value |  |  |  |  |
| 7 | Max Case/Day | TB_M_PART_CANDIDATE<br>MAX_CASE_DAY<br>Int | O | Label<br>Right | Value |  |  |  |  |
| 8 | Total PCS/Day | TB_M_PART_CANDIDATE<br>TOTAL_PCS_CASE<br>Int | O | Label<br>Right | Value |  |  |  |  |
| 9 | Part Status | TB_M_PART_CANDIDATE<br>PART_STATUS<br>Varchar<br>1 | O | Label<br>Left | Value |  |  | SELECT SYSTEM_CD + - + SYSTEM_VALUE FROM TB_M_SYSTEM WHERE SYSTEM_TYPE = 'XDOCK_PART_STATUS' AND SYSTEM_CD = Param.PartStatus |  |
| 10 | Created By | TB_M_PART_CANDIDATE<br>CREATED_BY<br>Varchar<br>20 | O | Label<br>Right | Value |  | YYYY-MM-DD |  |  |
| 11 | Created Date | TB_M_PART_CANDIDATE<br>CREATED_DT<br>Datetime | O | Label<br>Right | Value |  |  |  |  |
| 12 | Changed By | TB_M_PART_CANDIDATE<br>CHANGED_BY<br>Varchar<br>20 | O | Label<br>Right | Value |  |  |  |  |
| 13 | Changed Date | TB_M_PART_CANDIDATE<br>CHANGED_DT<br>Datetime | O | Label<br>Right | Value |  | YYYY-MM-DD |  |  |
| **Mapping Destination** |  |  |  |  |  |  |  |  |  |
| **Searching Criteria** |  |  |  |  |  |  |  |  |  |
| 1 | Calculation Period | PART_NO<br>Varchar<br>15 | I | datepicker<br>Left | Blank |  |  |  |  |
| 2 | Part No | TB_M_PART_MASTER<br>PART_NAME<br>Varchar<br>40 | I | dropdown<br>Left | Blank |  |  |  |  |
| 3 | Sync Status | TB_M_SYSTEM<br>SYSTEM_CD + - +SYSTEM_VALUE<br>Varchar<br>1 | I | dropdown<br>Left |  |  |  |  |  |
| 4 | Last Sync | TB_M_PART_CANDIDATE<br>SYNC_DT<br>Dateime | O | Label<br>Left | Value |  |  | MAX (SYNC_DT) |  |
| **Grid View** |  |  |  |  |  |  |  |  |  |
| 1 | Action |  |  |  |  |  |  |  |  |
| 2 | Period Calculation | TB_M_PART_CANDIDATE_DEST<br>PERIOD<br>Varchar<br>15 | O | Label<br>Left | Value |  |  |  |  |
| 3 | Part No | TB_M_PART_CANDIDATE_DEST<br>PART_NO<br>Varchar<br>40 | O | Label<br>Left | Value |  |  |  |  |
| 4 | Part Name | TB_M_PART_MASTER<br>PART_NAME<br>Datetime | O | Label<br>Center | Value |  |  |  |  |
| 5 | PCS/Case | TB_M_PART_CANDIDATE<br>PCS_CASE<br>Int | O | Label<br>Right | Value |  |  |  |  |
| 6 | Total Case/Day | TB_M_PART_CANDIDATE<br>MAX_CASE_DAY<br>Int | O | Label<br>Right | Value |  |  |  |  |
| 7 | Used Case/Day | TB_M_PART_CANDIDATE_DEST<br>CASE_DAY<br>Int | O | Label<br>Right | Value |  |  |  | SUM(CASE_DAY) GROUP BY PART_NO |
| 8 | PCS/Day | TB_M_PART_CANDIDATE_DEST<br>PCS_DAY<br>Int | O | Label<br>Right | Value |  |  |  |  |
| 9 | Percentage (%) | TB_M_PART_CANDIDATE_DEST<br>MAX_CASE_DAY<br>Int | O | Label<br>Right | Value |  |  |  | SUM(CASE_DAY)/MAX_CASE_DAY GROUP BY PART_NO |
|  |  | TB_M_PART_CANDIDATE<br>CASE_DAY |  |  |  |  |  |  |  |
| 10 | Sync Status | TB_M_PART_CANDIDATE<br>SYNC_STATUS<br>Varchar<br>1 | O | Label<br>Right | Value |  |  |  | SELECT SYSTEM_CD + - + SYSTEM_VALUE FROM TB_M_SYSTEM WHERE SYSTEM_TYPE = 'XDOCK_SYNC_STATUS' AND SYSTEM_CD = Param.PartStatus |
| 11 | Created By | TB_M_PART_CANDIDATE_DEST<br>CREATED_BY<br>Varchar<br>20 | O | Label<br>Right | Value |  |  |  |  |
| 12 | Created Date | TB_M_PART_CANDIDATE_DEST<br>CREATED_DT<br>Datetime | O | Label<br>Right | Value |  |  |  |  |
| 13 | Changed By | TB_M_PART_CANDIDATE_DEST<br>CHANGED_BY<br>Varchar<br>20 | O | Label<br>Right | Value |  |  |  |  |
| 13 | Changed Date | TB_M_PART_CANDIDATE_DEST<br>CHANGED_DT<br>Datetime | O | Label<br>Right | Value |  |  |  |  |
| **Expand View** |  |  |  |  |  |  |  |  |  |
| 1 | Action |  |  |  |  |  |  |  |  |
| 2 | Destination Code | TB_M_PART_CANDIDATE_DEST<br>DEST_CODE<br>Varchar<br>7 | O | Label<br>Left | Value |  |  |  |  |
| 3 | Dastination Name | TB_M_H0125_DESTINATION<br>DESTINATION_NAME_ENG<br>Varchar<br>50 | O | Label<br>Left | Value |  |  |  | SELECT DISTINCT DESTINATION_NAME_ENG FROM TB_M_H0125_DESTINATION WHERE DEST_CODE = Param.DestCode |
| 4 | Order Type | TB_M_PART_CANDIDATE_DEST<br>ORDER_TYPE<br>Varchar<br>4 | O | Label<br>Center | Value |  |  |  |  |
| 5 | Period | TB_M_PART_CANDIDATE_DEST<br>PERIOD<br>Varchar<br>6 | O | Label<br>Right | Value |  |  |  |  |
| 6 | Case/Day | TB_M_PART_CANDIDATE_DEST<br>CASE_DAY<br>Int | O | Label<br>Right | Value |  |  |  |  |
| 7 | Pcs/Day | TB_M_PART_CANDIDATE_DEST<br>PCS_DAY<br>Int | O | Label<br>Right | Value |  |  |  | SUM(CASE_DAY) GROUP BY PART_NO |
| 8 | Percentage (%) | TB_M_PART_CANDIDATE_DEST<br>PERCENTAGE<br>Int | O | Label<br>Right | Value |  |  |  | SUM(CASE_DAY) GROUP BY PART_NO |
| 9 | Created By | TB_M_PART_CANDIDATE_DEST<br>CREATED_BY<br>Varchar<br>20 | O | Label<br>Right | Value |  |  |  | SUM(CASE_DAY) GROUP BY PART_NO |
| 10 | Created Date | TB_M_PART_CANDIDATE_DEST<br>CREATED_DT<br>Datetime | O | Label<br>Right | Value |  |  |  | SUM(CASE_DAY) GROUP BY PART_NO |
| 11 | Changed By | TB_M_PART_CANDIDATE_DEST<br>CHANGED_BY<br>Varchar<br>20 | O | Label<br>Right | Value |  |  |  | SUM(CASE_DAY) GROUP BY PART_NO |
| 12 | Changed Date | TB_M_PART_CANDIDATE_DEST<br>CHANGED_DT<br>Datetime | O | Label<br>Right | Value |  |  |  | SUM(CASE_DAY) GROUP BY PART_NO |

## Operation Desc

```text
5. Operation Description
No  Process  No  Description
```

#### 1. Initial Mode - Cross Dock Kanban Part Master

```text
a  Screen will display when user click Part Master Cross Dock Screen --> Tab Cross Dock Kanban Part Master from side bar menu for initial mode
```

#### 2. Search Operation - Cross Dock Kanban Part Master

```text
a  Searching criteria for Part List Selected, are:
   -  Part No  =  Dropdown with searching and multiple select
   -  Part Name  =  Freetext with Like
   -  Period  =  Date Picker (YYYY-MM)
   -  Part Status  =  Dropdown with searching and multiple select
   for more detail mapping please refef sheet [Item Desc] section search criteria
b  When user click button search,
    system will get data from TB_M_PART_CANDIDATE, with condition
   -  PART_NO  =  Param.PartNo
   -  PART_NAME  =  Like '%Param.PartName%'
   -  Period  =  Param.Period
   -  PART_STATUS  =  Param.PartStatus
c  if data found system wil display data part list on grid
    for more detail refer sheet [item desc]
    else, system will retrive screen data no found refer sheet [Screen Layout] figure 2.
```

#### 3. Add Operation - Cross Dock Kanban Part Master

```text
a  When user click button [Add], system will retrive screen add mode refer sheet [Screen Layout] figure 4.
b  System will display field criteria, with:
c  When user click button [cancel] or icon [x] system will retrive message 'Are you sure you want to leave this page? Unsaved changes will be lost.'
    if user click [YES] system will close pop-up add mode and retrive previous screen
    if user click [No] system will close pop-up message and stil in add mode
d  When user click button [save] system will check mandatory status if not match system will retrive message 'Param.NameField is required.'
    else, insert into table:
    -  TB_M_PART_CANDIDATE
    -  TB_H_PART_CANDIDATE
    -  TB_H_STG_APPOLE_KANBAN
     for more detail refer sheet [Data Map]
    When system success insert data system will retrive message 'Param.PartNo inserted successfully.'
```

#### 4. Edit Operation - Cross Dock Kanban Part Master

```text
a  When user click button [Edit], system will retrive screen edit mode refer sheet [Screen Layout] figure 5.
c  When user click button [cancel] or icon [x] system will retrive message 'Are you sure you want to leave this page? Unsaved changes will be lost.'
    if user click [YES] system will close pop-up add mode and retrive previous screen
    if user click [No] system will close pop-up message and stil in edit mode
d  When user click button [save] system will check mandatory status if not match system will retrive message 'Param.NameField is required.'
    then, system check field If MAX_CASE_DAY < SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST then system will display message error
    'Max Case/Day must more than total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST)'
    else, update into table:
    -  TB_M_PART_CANDIDATE
    -  If Value Before <> Param.Value system will insert into TB_H_PART_CANDIDATE
    -  TB_H_STG_APPOLE_KANBAN
     for more detail refer sheet [Data Map]
     When system success insert data system will retrive message 'Param.PartNo updated successfully.'
```

#### 5. History Operation - Cross Dock Kanban Part Master

```text
a  When user click button [History], system will retrive screen history mode refer sheet [Screen Layout] figure 5.
b  System will retrive data from table
    -  TB_H_PART_CANDIDATE
c  When user click icon [x] system will retrive message 'Are you sure you want to leave this page? Unsaved changes will be lost.'
    if user click [YES] system will close pop-up add mode and retrive previous screen
    if user click [No] system will close pop-up message and stil in history mode
```

#### 6. Clear Operation - Cross Dock Kanban Part Master

```text
a  When user click button search, system will clear grid from data Part List.
```

#### 7. Download Operation - Cross Dock Kanban Part Master

```text
a  When user click button download,
    if data exist on grid system will download xls data on grid based on searching criteria refer sheet [Item Desc],
    else system will display pop up message
    'No data found to download file'
```

#### 8. Download Template - Operation - Cross Dock Kanban Part Master

```text
a  When user click hyperlink download tamplate, system will download template for upload data Part List for more detail refer
    sheet [Template Part List].
    System will mapping data Tamplate upload from TB_M_PART_CANIDATE
```

#### 9. Browse Operation - Cross Dock Kanban Part Master

```text
a.  When user cilck button browse system will display pop up for user select, file to upload data part list.
```

#### 10. Upload Operation - Cross Dock Kanban Part Master

```text
a.  When user click button upload system will call function Part List Batch Upload refer document DR - X002 - Cross Dock Part Master Upload Batch
```

#### 11. Calc MAD Operation - Cross Dock Kanban Part Master

```text
a.  System will call batch
    -  XD05 MAD Volume Calculation Batch
```

#### 12. Initial Mode - Export Customer Corss Dock Master

```text
a  Screen will display when user click Part Master Cross Dock Screen --> Tab Export Customer Corss Dock Master from side bar menu for initial mode
```

#### 13. Search Operation - Export Customer Corss Dock Master

```text
a  Searching criteria for Part List Selected, are:
   -  Calculation Period  =  Date Picker (MM-YYYY)
   -  Part No  =  Dropdown with searching and multiple select
   -  Sync Status  =  Dropdown with searching and multiple select
   for more detail mapping please refef sheet [Item Desc] section search criteria
b  When user click button search,
    system will get data from TB_M_PART_CANDIDATE_DEST, with condition
   -  Calculation Period  =  Param.CalculationPeriod
   -  Part No  =  Param.PartNo
   -  Sync Status  =  Param.SyncStatus
c  if data found system wil display data destination mapping on grid
    for more detail refer sheet [item desc]
    else, system will retrive screen data no found refer sheet [Screen Layout] figure 8.
```

#### 14. Expand Operation - Export Customer Corss Dock Master

```text
a  When user click button [expand], system will retrive screen add mode refer sheet [Screen Layout] figure 10.
b  System will retrive data from table
    -  TB_M_PART_CANDIDATE_DEST
```

#### 15. Add Operation - Export Customer Corss Dock Master

```text
a  When user click button [Add], system will retrive screen add mode refer sheet [Screen Layout] figure 11.
b  System will display field criteria, with:
c  When user click button [cancel] or icon [x] system will retrive message 'Are you sure you want to leave this page? Unsaved changes will be lost.'
    if user click [YES] system will close pop-up add mode and retrive previous screen
    if user click [No] system will close pop-up message and stil in add mode
d  When user click button [save] system will check mandatory status if not match system will retrive message 'Param.NameField is required.'
    then, system check field If MAX_CASE_DAY.TB_M_PART_CANDIDATE < SUM(CASE_DAY).TB_M_PART_CANDIDATE_DEST then system will display message error
    'Total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST) must less than Allocate Case/Day '
    else, insert into table:
    - TB_M_PART_CANDIDATE_DEST
   -  TB_H_STG_APPOLE_EXPORT
   -  TB_H_STG_GTOPAS
    for more detail refer sheet [Data Map]
    When system success insert data system will retrive message 'Param.PartNo, Param.DestCode and Param.Period insert successfully.'
```

#### 16. Edit Operation - Export Customer Corss Dock Master

```text
a  When user click button [Edit], system will check data from
    Table:  TB_M_PART_CANDIDATE_DEST
    Condition:  PERIOD < N
    if data exist system will retrive error message 'Cannot edit data back date'
    else,
    system will retrive screen edit mode refer sheet [Screen Layout] figure 5.
b  When user click icon [x] system will retrive previous screen
c  When user click button [save] system will check mandatory status if not match system will retrive message 'Param.NameField is required.'
    then, system check field If MAX_CASE_DAY.TB_M_PART_CANDIDATE < SUM(CASE_DAY).TB_M_PART_CANDIDATE_DEST then system will display message error
    'Total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST) must less than Max Case/Day '
    else, update into table:
    - TB_M_PART_CANDIDATE_DEST
   -  TB_H_STG_APPOLE_EXPORT
   -  TB_H_STG_GTOPAS
    for more detail refer sheet [Data Map]
    When system success update data system will retrive message 'Param.PartNo, Param.DestCode and Param.Period update successfully.'
```

#### 17. Delete Operation - Export Customer Corss Dock Master

```text
a  When user click button [delete], system will check data from
    Table:  TB_M_PART_CANDIDATE_DEST
    Condition:  PERIOD < N
    if data exist system will retrive error message 'Cannot delete data back date'
    else,
    system will delete data from table
    - TB_M_PART_CANDIDATE_DEST
    Key delete
    -  PART_NO  =  Param.PartNo
    -  PERIOD  =  Param.Period
    -  DEST_CODE  =  Param.DestCode
    -  ORDER_TYPE  =  Param.OrderType
    When system success delete data system will retrive message 'Param.PartNo, Param.DestCode, Param.OrderType and Param.Period delete successfully.'
```

#### 18. Clear Operation - Export Customer Corss Dock Master

```text
a  When user click button search, system will clear grid from data Mapping Destination.
```

#### 19. Download Operation - Export Customer Corss Dock Master

```text
a  When user click button download,
    if data exist on grid system will download xls data on grid based on searching criteria refer sheet [Item Desc expand view],
    else system will display pop up message
    'No data found to download file'
```

#### 20. Download Template - Operation - Export Customer Corss Dock Master

```text
a  When user click hyperlink download tamplate, system will download template for upload data mapping destination for more detail refer
    sheet [Template Mapping Destination].
    System will mapping data Tamplate upload from TB_M_PART_CANIDATE_DEST
```

#### 21. Browse Operation - Export Customer Corss Dock Master

```text
a.  When user cilck button browse system will display pop up for user select, file to upload data mapping destiantion
```

#### 22. Upload Operation - Export Customer Corss Dock Master

```text
a.  When user click button upload system will call function Mapping Destination Upload refer document DR - X003 - Part and Destination Mapping Upload Batch
```

#### 22. Sycn Operation - Export Customer Corss Dock Master

```text
a  System will call batch
    -  XD08 IF Part Master to APPole
    -  XD07 IF Part Master Destination to GTOPAS
```

## DS (Mapping)

**Cross Dock Part Master**  
**Upload**  
**Download Tamplate**  

| Calculation Period* |   |   |   |   | Part No |   | Sync Status |   |   |   |   |   |   |   |   |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|  | Action | Period Calculation | Part No | Part Name |  | PCS/Case | Max Case/Day | Allocated Case/Day | PCS/Day | Percentage (%) | Sync Status | Created By | Created Date | Changed By | Changed Date |
|  |  | 202611 | 04000081B0 | SETFUEL PUMP SA GASKET CLAMP |  | 10 | 20 | 20 | 200 | 100 | 0 - Not Sync | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | 202611 | 04009111B0 | COMPUTER ASSY AIR BAG SET |  | 20 | 100 | 10 | 200 | 10 | 2 - Failed | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | 202611 | 04003082BZ | MOUNTING DISC BRAKE 1 CYLINDER RH KIT |  | 45 | 100 | 25 | 450 | 25 | 2 - Failed | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | 202611 | 04003064BZ | WEATHERSTRIP KIT FR DOOR GLASS |  | 12 | 2 | 2 | 24 | 100 | 3 - Success | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | 202611 | 04111B1A00 | GASKET KIT ENGINE OVERHAUL |  | 4 | 3 | 3 | 12 | 100 | 3 - Success | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |

**Cross Dock Part Master**  
Cross Dock Kanban Part Master · Export Customer Corss Dock Master  
**Upload**  
**Download Tamplate**  

| Calculation Period* |   |   |   |   | Part No |   | Sync Status |   |   |   |   |   |   |   |   |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|  | Action | Period Calculation | Part No | Part Name |  | PCS/Case | Max Case/Day | Allocated Case/Day | Total PCS/Day | Percentage (%) | Sync Status | Created By | Created Date | Changed By | Changed Date |
|  |  | 202611 | 04000081B0 | SETFUEL PUMP SA GASKET CLAMP |  | 10 | 20 | 20 | 200 | 100 | 0 - Not Sync | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | Action | Destination Code | Destination Name |  |  | Order Type | Period | Case/Day | Pcs/Day | Percentage (%) | Created By | Created Date | Changed By | Changed Date |
|  |  |  | 9718264 | TOYOTA MOTOR ASIA (SINGAPORE) PTE.LTD. |  |  | ** | 202611 | 20 | 200 | 100 | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | 202611 | 04009111B0 | COMPUTER ASSY AIR BAG SET |  | 20 | 100 | 10 | 200 | 90 | 1 - Waiting | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | 202611 | 04003082BZ | MOUNTING DISC BRAKE 1 CYLINDER RH KIT |  | 45 | 100 | 10 | 450 | 85 | 2 - Failed | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | 202611 | 04003064BZ | WEATHERSTRIP KIT FR DOOR GLASS |  | 12 | 2 | 2 | 24 | 100 | 3 - Success | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | 202611 | 04111B1A00 | GASKET KIT ENGINE OVERHAUL |  | 4 | 3 | 3 | 12 | 100 | 3 - Success | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |

**Cross Dock Part Master**  
Cross Dock Kanban Part Master · Export Customer Corss Dock Master  
**Upload**  
**Download Tamplate**  

| Calculation Period* |   |   |   |   | Part No |   | Sync Status |   |   |   |   |   |   |   |   |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|  | Action | Period Calculation | Part No | Part Name |  | PCS/Case | Max Case/Day | Allocated Case/Day | Total PCS/Day | Percentage (%) | Sync Status | Created By | Created Date | Changed By | Changed Date |
|  |  | 202611 | 04000081B0 | SETFUEL PUMP SA GASKET CLAMP |  | 10 | 20 | 20 | 200 | 100 | 0 - Not Sync | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
|  |  | Action | Destination Code | Destination Name |  |  | Order Type | Period | Case/Day | Pcs/Day | Percentage (%) | Created By | Created Date | Changed By | Changed Date |
|  |  |  | 9718264 | TOYOTA MOTOR ASIA (SINGAPORE) PTE.LTD. |  |  | ** | 202611 | 5 | 50 | 25 | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |

|   |   |   |   |   |   |   |   |   |   |   |   |   |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 202611 | 04009111B0 | COMPUTER ASSY AIR BAG SET | 20 | 100 | 10 | 200 | 90 | 1 - Waiting | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
| 202611 | 04003082BZ | MOUNTING DISC BRAKE 1 CYLINDER RH KIT | 45 | 100 | 10 | 450 | 85 | 2 - Failed | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
| 202611 | 04003064BZ | WEATHERSTRIP KIT FR DOOR GLASS | 12 | 2 | 2 | 24 | 100 | 3 - Success | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |
| 202611 | 04111B1A00 | GASKET KIT ENGINE OVERHAUL | 4 | 3 | 3 | 12 | 100 | 3 - Success | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |

**Cross Dock Part Master**  
Cross Dock Kanban Part Master · Export Customer Corss Dock Master  
**Upload**  
**Download Tamplate**  

| Calculation Period* |   |   |   |   | Part No |   | Sync Status |   |   |   |   |   |   |   |   |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|  | Action | Period Calculation | Part No | Part Name |  | PCS/Case | Max Case/Day | Allocated Case/Day | PCS/Day | Percentage (%) | Sync Status | Created By | Created Date | Changed By | Changed Date |

**MNSPSTD006E : No Data Found**  
Cross Dock Kanban Part Master · Export Customer Corss Dock Master  

## Validation MD

**Action**  

| Field Screen | Table | Column | Condition |
|---|---|---|---|
| Destination Code | TB_M_PART_CANDIDATE_DEST | DEST_CODE | Param.PartNo, Period |
| Destination Name | TB_M_H0125_DESTINATION | DESTINATION_NAME_ENG | Param.DestinationCode |
| Period | TB_M_PART_CANDIDATE_DEST | PERIOD | Param.PartNo, Period |
| Order Type | TB_M_PART_CANDIDATE_DEST | ORDER_TYPE | Param.PartNo, Period |
| Case/Day | TB_M_PART_CANDIDATE_DEST | CASE_DAY | Param.PartNo, Period |
| Pcs/Day | TB_M_PART_CANDIDATE_DEST | PCS_DAY | Param.PartNo, Period |
| Percentage (%) | TB_M_PART_CANDIDATE_DEST | PERCENTAGE | Param.PartNo, Period |
| Created By | TB_M_PART_CANDIDATE_DEST | CREATED_BY | Param.PartNo, Period |
| Created Date | TB_M_PART_CANDIDATE_DEST | CREATED_DT | Param.PartNo, Period |
| Changed By | TB_M_PART_CANDIDATE_DEST | CHANGED_BY | Param.PartNo, Period |
| Changed Date | TB_M_PART_CANDIDATE_DEST | CHANGED_DT | Param.PartNo, Period |

**Action**  

| Field | Type | Disable/Anable | Value | Format | Mandatory Status |
|---|---|---|---|---|---|
| Destination Code | Dropdown with searching | Enable | SELECT DISTINCT DEST_CODE FROM TB_M_H0125_DESTINATION | Varchar (7) | Yes |
| Destination Name | Free Text | Disable | SELECT DISTINCT DESTINATION_NAME_ENG FROM TB_M_H0125_DESTINATION WHERE DEST_CODE = Param.DestCode | Varchar (50) | Yes |
| Period | Datepicker | Disable | N | Varchar (6) | Yes |
| Order Type | Dropdown with searching | Enable | ** | Varchar (4) | Yes |
| Case/Day | Free Text | Enable |  | Number | Yes |
| Pcs/Day | Free Text | Disable | SELECT PCS_CASE * Param.CaseDay FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Number | Yes |
| Percentage (%) | Free Text | Disable | SELECT ROUNDUP (Param.PCSDay/TOTAL_PCS_DAY*100) FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Number | Yes |
| Created By | Free Text | Disable |  | Varchar (20) | Yes |
| Created Date | Free Text | Disable |  | datetime | Yes |
| Changed By | Free Text | Disable |  | Varchar (20) | Yes |
| Changed Date | Free Text | Disable |  | datetime | Yes |

| Filed | Value |
|---|---|
| PART_NO | Param.PartNo |
| PERIOD | System.Month |
| DEST_CODE | Param.DestCode |
| CASE_DAY | Param.CaseDay |
| PCS_DAY | Param.PcsDay |
| PERCENTAGE | Param.Percentage |
| CREATED_BY | Param.UserLogin |
| CREATED_DT | System.Date |
| CHANGED_BY | Null |
| CHANGED_DT | Null |

**Action**  

| Field | Type | Disable/Anable | Value | Intial Value | Format | Mandatory Status |
|---|---|---|---|---|---|---|
| Destination Code | Dropdown with searching | Disable | SELECT DISTINCT DEST_CODE FROM TB_M_H0125_DESTINATION | SELECT DEST_CODE FROM TB_M_PART_CANDIDATE_DEST WHERE PART_NO = Param.PartNo and DEST_CD = Param.DestCode | Varchar (7) | Yes |
| Destination Name | Free Text | Disable | SELECT DISTINCT DESTINATION_NAME_ENG FROM TB_M_H0125_DESTINATION WHERE DEST_CODE = Param.DestCode | SELECT DISTINCT DESTINATION_NAME_ENG FROM TB_M_H0125_DESTINATION WHERE DEST_CODE = Param.DestCode | Varchar (50) | Yes |
| Period | Datepicker | Disable | N | Varchar (6) | Yes | Yes |
| Order Type | Dropdown with searching | Enable | SELECT SYSTEM VALUE FROM TB_M_SYSTEM WHERE SYSTEM_TYPE = XDOCK_ORDER_TYPE | Varchar (4) | Yes | Yes |
| Case/Day | Free Text | Enable |  | SELECT CASE_DAY FROM TB_M_PART_CANDIDATE_DEST WHERE PART_NO = Param.PartNo and DEST_CD = Param.DestCode | Number | Yes |
| Pcs/Day | Free Text | Disable | SELECT PCS_CASE * Param.CaseDay FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | SELECT PCS_DAY FROM TB_M_PART_CANDIDATE_DEST WHERE PART_NO = Param.PartNo and DEST_CD = Param.DestCode | Number | Yes |
| Percentage (%) | Free Text | Disable | SELECT ROUNDUP (Param.PCSDay/TOTAL_PCS_DAY*100) FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | SELECT PERCENTAGE FROM TB_M_PART_CANDIDATE_DEST WHERE PART_NO = Param.PartNo and DEST_CD = Param.DestCode | Number | Yes |
| Created By | Free Text | Disable |  | SELECT CREATED_BY FROM TB_M_PART_CANDIDATE_DEST WHERE PART_NO = Param.PartNo and DEST_CD = Param.DestCode | Varchar (20) | Yes |
| Created Date | Free Text | Disable |  | SELECT CREATED_DT FROM TB_M_PART_CANDIDATE_DEST WHERE PART_NO = Param.PartNo and DEST_CD = Param.DestCode | datetime | Yes |
| Changed By | Free Text | Disable |  | SELECT CHANGED_BY FROM TB_M_PART_CANDIDATE_DEST WHERE PART_NO = Param.PartNo and DEST_CD = Param.DestCode | Varchar (20) | Yes |
| Changed Date | Free Text | Disable |  | SELECT CHANGED_DT FROM TB_M_PART_CANDIDATE_DEST WHERE PART_NO = Param.PartNo and DEST_CD = Param.DestCode | datetime | Yes |

| Filed | Value | Remark |
|---|---|---|
| PART_NO |  | Key Update |
| PERIOD |  | Key Update |
| DEST_CODE |  | Key Update |
| CASE_DAY | Param.CaseDay |  |
| PCS_DAY | Param.PcsDay |  |
| PERCENTAGE | Param.Percentage |  |
| CHANGED_BY | Param.UserLogin |  |
| CHANGED_DT | System.Date |  |

| Field Upload | Table | Field Source | Format |
|---|---|---|---|
| PART NO | TB_M_PART_CANDIDATE_DEST | PART_NO |  |
| DEST CODE | TB_M_PART_CANDIDATE_DEST | DEST_CD |  |
| CASE/DAY | TB_M_PART_CANDIDATE_DEST | CASE_DAY |  |

## Display Message

**6. Exception & Message**  

| NO. | EVENT | CAUSE | TYPE | MSG ID | DISPLAY MESSAGE | USER ACTION |
|---|---|---|---|---|---|---|
| **Add Operation - Part List** |  |  |  |  |  |  |
| 1 | Button Cancel or Icon [x] | Click button or icon [x] | Confirm |  | Are you sure you want to leave this page? Unsaved changes will be lost. | Click button [OK] or [Yes] |
| 2 | Button [Save] | Click button [save] | Error |  | Param.NameField is required |  |
| 3 | Button [Save] | Click button [save] | Info |  | Param.PartNo inserted successfully. |  |
| **Edit Operation - Part List** |  |  |  |  |  |  |
| 1 | Button Cancel or Icon [x] | Click button or icon [x] | Confirm |  | Are you sure you want to leave this page? Unsaved changes will be lost. | Click button [OK] or [Yes] |
| 2 | Button [Save] | Click button [save] | Error |  | Param.NameField is required |  |
| 3 | Button [Save] | Click button [save] | Info |  | Param.PartNo updated successfully. |  |
| 4 | Button [Save] | Click button [save] | Error |  | Max Case/Day must more than total CASE/DAY mapping destination (Value SUM(CASE_DAY) FROM TB_M_PART_CANDIDATE_DEST) |  |
| **History Mode - Part List** |  |  |  |  |  |  |
| 1 | Icon [x] | Click icon [x] | Confirm |  | Are you sure you want to leave this page? Unsaved changes will be lost.' |  |
| **Add Operation - Mapping Destination** |  |  |  |  |  |  |
| 1 | Button [Save] | Click button [save] | Info |  | Param.PartNo and Param.DestCode insert successfully |  |
| 2 | Button [Save] | Click button [save] | Error |  | Param.NameField is required. |  |
| **Edit Operation - Mapping Destination** |  |  |  |  |  |  |
| 1 | Button [Save] | Click button [save] | Error |  | Param.NameField is required |  |
| 2 | Button [Save] | Click button [save] | Info |  | Param.PartNo and Param.DestCode update successfully |  |
| **Delete Operation - Mapping Destination** |  |  |  |  |  |  |
| 1 | Button [Delete] | Click button [delete] | Info |  | Param.PartNo, Param.DestCode and Param.Period delete successfully. |  |

## Data Map

**7. Data Mapping**  
**1. Save Mode (Part List)**  
**Key-in from screen (A)**  

| Input Source | Relation |
|---|---|
| No. | Field |
| 1 | Part Status |
| 2 | Part No |
| 3 | Part name |
| 4 | Period |
| 5 | Min MAD |
| 6 | PCS/Case |
| 7 | Max Case/Day |
| 8 | Total Pcs/Day |

**2. Save Mode (Mapping Destination)**  
**Key-in from screen (B)**  

| Input Source | Relation |
|---|---|
| No. | Field |
| 1 | Destination Code |
| 2 | Case/Day |
| 3 | Pcs/Day |
| 4 | Percentage (%) |
| 5 | Part No |
| 6 | Period |
| 7 | Order Type |
| 8 | PCS/Case |

**Destination**  

| DB/File Name : |   | TB_M_PART_CANDIDATE |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| A.2 | PART_NO |  |  |  |  |  |  |  |
| A.3 | PART_NAME |  |  |  |  |  |  |  |
| A.5 | MIN_MAD |  |  |  |  |  |  |  |
| A.6 | PCS_CASE |  |  |  |  |  |  |  |
| A.7 | MAX_CASE_DAY |  |  |  |  |  |  |  |
| A.8 | TOTAL_PCS_DAY |  |  |  |  |  |  |  |
| A.4 | EFFECTIVE_START_DATE |  |  |  |  |  |  |  |
| A.1 | PART_STATUS |  |  |  |  |  |  |  |
|  | SYNC_STATUS |  | 0 |  |  |  |  |  |
|  | SYNC_DT |  | Null |  |  |  |  |  |
|  | SYNC_MESSAGE |  | Null |  |  |  |  |  |
|  | LAST_SOURCE |  | 'SCREEN' |  |  |  |  |  |
|  | LAST_UPLOAD_ID |  | Null |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | SystemDate |  |  |  |  |  |
|  | CHANGED_BY |  | Null |  |  |  |  |  |
|  | CHANGED_DT |  | Null |  |  |  |  |  |

| DB/File Name : |   | TB_H_PART_CANDIDATE |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| A.2 | PART_NO |  |  |  |  |  |  |  |
|  | PERIOD |  | Null |  |  |  |  |  |
|  | EVENT_TYPE |  | Add |  |  |  |  |  |
|  | SEQ_NO |  | 0001+1 |  |  |  |  |  |
|  | SOURCE |  | Screen |  |  |  |  |  |
|  | UPLOAD_ID |  | Null |  |  |  |  |  |
|  | DEST_CODE |  | Null |  |  |  |  |  |
|  | FIELD_NAME |  | Param.LabelField |  |  |  |  |  |
|  | OLD_VALUE |  | Null |  |  |  |  |  |
|  | NEW_VALUE |  | Param.Field |  |  |  |  |  |
|  | REMARK |  | Null |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | SystemDate |  |  |  |  |  |

| DB/File Name : |   | TB_M_PART_CANDIDATE |   | Update/Insert | Update | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| A.5 | MIN_MAD |  |  |  |  |  | PART_NO | A.1 |
| A.6 | PCS_CASE |  |  |  |  |  | PERIOD | A.4 |
| A.7 | MAX_CASE_DAY |  |  |  |  |  |  |  |
| A.8 | TOTAL_PCS_DAY |  |  |  |  |  |  |  |
| A.1 | PART_STATUS |  |  |  |  |  |  |  |
|  | SYNC_STATUS |  | 0 |  |  |  |  |  |
|  | SYNC_DT |  | Null |  |  |  |  |  |
|  | CHANGED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CHANGED_DT |  | SystemDate |  |  |  |  |  |

| DB/File Name : |   | TB_H_PART_CANDIDATE |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| A.2 | PART_NO |  |  |  |  |  |  |  |
|  | PERIOD |  | Null |  |  |  |  |  |
|  | EVENT_TYPE |  | Edit |  |  |  |  |  |
|  | SOURCE |  | Screen |  |  |  |  |  |
|  | UPLOAD_ID |  | Null |  |  |  |  |  |
|  | DEST_CODE |  | Null |  |  |  |  |  |
|  | FIELD_NAME |  | Param.LabelField |  |  |  |  |  |
|  | OLD_VALUE |  | Param.FieldBefore |  |  |  |  |  |
|  | NEW_VALUE |  | Param.Field |  |  |  |  |  |
|  | REMARK |  | Null |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | SystemDate |  |  |  |  |  |

| DB/File Name : |   | TB_H_STG_APPOLE_KANBAN |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| A.4 | PERIOD |  |  |  |  |  |  |  |
|  | ACTION |  | IF TRIGGRE FROM BUTTON ADD THAN 'ADD' ELSE 'EDIT' |  |  |  |  |  |
| A.1 | PART_STATUS |  |  |  |  |  |  |  |
|  | OPERATOR_ID |  | 'P6' |  |  |  |  |  |
| A.2 | PART_NO |  |  |  |  |  |  |  |
| A.3 | PART_NAME |  |  |  |  |  |  |  |
| A.6 | SHIPPING_BOX_QTY |  |  |  |  |  |  |  |
| A.7 | MAX_SHIPPING_BOX_QTY |  |  |  |  |  |  |  |
| A.8 | MAX_ALLOWANCE_QTY |  |  |  |  |  |  |  |
|  | OPERATION_TYPE |  | IF A.6 N-1 > A.6  THAN '1' |  |  |  |  |  |

**IF A.6 N-1 < A.6  THAN '2'**  
IF A.6 N.1 = A.6 AND A.4 N-1 <> A.4 THAN '3'  
**IF A.9 N-1 = 0 THAN '4'**  
IF A.6, A.4 N-1 = A.6. A.4 AND D.2 N-1 <> D.2 THAN 5  

| SOURCE | 'BATCH' |
|---|---|
| SYNC_STATUS | '0' |
| SYNC_DT | NULL |
| CREATED_BY | Param.UserLogin |
| CREATED_DT | SystemDate |
| CHANGED_BY | NULL |
| CHANGED_DT | NULL |

| DB/File Name : |   | TB_M_PART_CANDIDATE_DEST |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.5 | PART_NO |  |  |  |  |  |  |  |
|  | PERIOD |  | System.Month (YYYYMM) |  |  |  |  |  |
| B.1 | DEST_CODE |  |  |  |  |  |  |  |
| B.2 | CASE_DAY |  |  |  |  |  |  |  |
| B.3 | PCS_DAY |  |  |  |  |  |  |  |
| B.4 | PERCENTAGE |  |  |  |  |  |  |  |
| B.6 | PERIOD |  |  |  |  |  |  |  |
| B.7 | ORDER_TYPE |  |  |  |  |  |  |  |
|  | CREATED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CREATED_DT |  | System.Date |  |  |  |  |  |
|  | CHANGED_BY |  | Null |  |  |  |  |  |
|  | CHANGED_DT |  | Null |  |  |  |  |  |

| DB/File Name : |   | TB_M_PART_CANDIDATE_DEST |   | Update/Insert | Update | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.2 | CASE_DAY |  |  |  |  |  | PART_NO | B.5 |
| B.3 | PCS_DAY |  |  |  |  |  | PERIOD | B.6 |
| B.4 | PERCENTAGE |  |  |  |  |  | DEST_CODE | B.1 |
| B.6 | PERIOD |  |  |  |  |  | ORDER_TYPE | B.7 |
| B.7 | ORDER_TYPE |  |  |  |  |  |  |  |
|  | CHANGED_BY |  | Param.UserLogin |  |  |  |  |  |
|  | CHANGED_DT |  | System.Date |  |  |  |  |  |

| DB/File Name : |   | TB_H_STG_APPOLE_EXPORT |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
| B.6 | PERIOD |  |  |  |  |  |  |  |
| B.5 | NSP_PART_NO |  | XXXX-XXXX-XX (Separate per 5 digit) |  |  |  |  |  |
| B.1 | DEST_CODE |  | LEFT (B.1,5) |  |  |  |  |  |
|  | ACTION |  | 'ADD': TRIGGRE FROM BUTTON ADD |  |  |  |  |  |

**'EDIT': TRIGGRE FROM BUTTON EDIT**  
**'DELETE': TRIGGRE FROM BUTTON DELETE**  

| B.5 | PART_NO |   |
|---|---|---|
| B.1 | BUYER_PD | RIGHT (B.1,2) |
| B.7 | ORDER_TYPE |  |
|  | TRANSPORT_CODE | '2' |
| A.9 | MAX_SHIPPING_BOX_RCS |  |
|  | SOURCE | 'BATCH' |
|  | SYNC_STATUS | '0' |
|  | SYNC_DT | SystemDate |
|  | CREATED_BY | Param.UserLogin |
|  | CREATED_DT | SystemDate |
|  | CHANGED_BY | NULL |
|  | CHANGED_DT | NULL |

| DB/File Name : |   | TB_H_STG_GTOPAS |   | Update/Insert | Insert | Description |   |   |
|---|---|---|---|---|---|---|---|---|
| No. | Field |  | Edit/Calculation Description |  |  |  | Key |  |
|  |  |  |  |  |  |  | Field | Value |
|  | PERIOD |  | Param.SystemMonth (YYYYMM) |  |  |  |  |  |
|  | ACTION |  | 'ADD': TRIGGRE FROM BUTTON ADD |  |  |  |  |  |

**'EDIT': TRIGGRE FROM BUTTON EDIT**  
**'DELETE': TRIGGRE FROM BUTTON DELETE**  

|   | DEPOT_CODE | '01' |
|---|---|---|
| B.5 | P_NO | XXXX-XXXX-XX (Separate per 5 digit) |
| B.1 | DESTINATION_CODE |  |
|  | MAKER_CODE | 'A' |
|  | DOMESTIC_OVERSEAS | '2' |
|  | TOPAS_ORDER_TYPE | '3' |
|  | ORDER_TRANSPORTATION_CODE | '2' |
|  | SOURCE | 'BATCH |
|  | SYNC_STATUS | '0' |
|  | SYNC_DT | NULL |
|  | CREATED_BY | Param.UserLogin |
|  | CREATED_DT | SystemDate |
|  | CHANGED_BY | NULL |
|  | CHANGED_DT | NULL |

## TB_M_SYSTEM

| SYSTEM_TYPE | SYSTEM_CD | SYSTEM_VALUE | REMARK | CREATED_BY | CREATED_DT | CHANGED_BY | CHANGED_DT |   |
|---|---|---|---|---|---|---|---|---|
| XDOCK_PART_STATUS | 0 | Candidate | XDOCK_PART_STATUS | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL | SELECT SYSTEM_CD+ - +SYSTEM_VALUE  FROM TB_M_SYSTEM WHERE SYSTEM_TYPE = XDOCK_PART_STATUS AND SYSTEM_CD = 0 |
| XDOCK_PART_STATUS | 1 | Inactive | XDOCK_PART_STATUS | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |
| XDOCK_PART_STATUS | 2 | Active | XDOCK_PART_STATUS | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |
| XDOCK_SYNC_STATUS | 0 | No Sync | XDOCK_SYNC_STATUS | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |
| XDOCK_SYNC_STATUS | 1 | Waiting | XDOCK_SYNC_STATUS | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |
| XDOCK_SYNC_STATUS | 2 | Success | XDOCK_SYNC_STATUS | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |
| XDOCK_SYNC_STATUS | 3 | Failed | XDOCK_SYNC_STATUS | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |
| XDOCK_ORDER_TYPE | XDOCK_ORDER_TYPE | 9 | XDOCK_ORDER_TYPE | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |
| XDOCK_ORDER_TYPE | XDOCK_ORDER_TYPE | 3 | XDOCK_ORDER_TYPE | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |
| XDOCK_ORDER_TYPE | XDOCK_ORDER_TYPE | ** | XDOCK_ORDER_TYPE | nsp.admin | 2024-08-09 16:21:41.667 | NULL | NULL |  |

## DB

| TB_M_H0125_DESTINATION |   |   |   | TB_M_PART_CANDIDATE |   |   |   | TB_H_PART_CANDIDATE |   |   |   | TB_M_PART_CANDIDATE_DEST |   |   |   | TB_H_STG_APPOLE_KANBAN |   |   |   | TB_H_STG_APPOLE_EXPORT |   |   |   | TB_H_STG_GTOPAS |   |   |   |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| DESTINATION_CD | VARCHAR(7) | PK | Not null | PART_NO | VARCHAR(15) | PK, FK | Not Null | PART_NO | VARCHAR(TBD) | FK | Not Null | PART_NO | VARCHAR(15) | PK, FK | Not Null | PERIOD | VARCHAR (6) | PK | Not Null | PERIOD | VARCHAR (6) | PK | Not Null | PERIOD | VARCHAR (6) | PK | Not Null |
| CUSTOMER_CD | VARCHAR(7) |  | Not null | PART_NAME | VARCHAR(50) |  | Not Null | PERIOD | VARCHAR (6) |  | Not Null | DEST_CODE | CHAR(7) | PK, FK | Not Null | ACTION | VARCHAR(10) | PK | Not Null | NSP_PART_NO | VARCHAR(20) |  | Null | ACTION | VARCHAR(5) | PK | Not Null |
| ORDER_TRANSPORTATION_CD | VARCHAR(1) |  | Not null | MIN_MAD | INT |  | Not Null | EVENT_TYPE | VARCHAR(10) |  | Not Null | PERIOD | VARCHAR (6) | PK | Not Null | PART_STATUS | VARCHAR(1) |  | Not Null | DEST_CODE | VARCHAR(7) | PK | Not Null | DEPOT_CODE | VARCHAR(4) |  | Null |
| BO_INSTRUCTION_CD | VARCHAR(1) |  | Not null | PCS_CASE | INT |  | Not Null | SOURCE | VARCHAR(10) |  | Not Null | ORDER_TYPE | VARCHAR (4) | PK | Not Null | OPERATOR_ID | VARCHAR(20) |  | Null | ACTION | VARCHAR(5) | PK | Not Null | P_NO | VARCHAR(15) | PK | Not Null |
| DESTINATION_NAME_ENG | VARCHAR(50) |  | Not null | MAX_CASE_DAY | INT |  | Not Null | UPLOAD_ID | BIGINT |  | Null | CASE_DAY | INT |  | Not Null | PART_NO | VARCHAR(15) | PK | Not Null | PART_NO | VARCHAR(15) | PK | Not Null | DESTINATION_CODE | VARCHAR(15) | PK | Not Null |
| REGION_CD | VARCHAR(2) |  | Not null | TOTAL_PCS_DAY | INT |  | Not Null | DEST_CODE | CHAR(7) |  | Null | PCS_DAY | INT |  | Not Null | PART_NAME | VARCHAR(50) |  | Null | BUYER_PD | VARCHAR(5) | PK | Not Null | MAKER_CODE | VARCHAR(4) |  | Null |
| COUNTRY_NAME_ENG | VARCHAR(36) |  | Not null | PERIOD | VARCHAR (6) | PK | Not Null | FIELD_NAME | VARCHAR(50) |  | Not Null | PERCENTAGE | INT |  | Not Null | SHIPPING_BOX_QTY | INT |  | Null | ORDER_TYPE | VARCHAR (4) | PK | Null | DOMESTIC_OVERSEAS | VARCHAR(4) |  | Null |
| POSTAL_CD_ENG | VARCHAR(10) |  | Null | PART_STATUS | VARCHAR(1) |  | Null | OLD_VALUE | VARCHAR(255) |  | Null | CREATED_BY | VARCHAR(20) |  | Not Null | MAX_SHIPPING_BOX_QTY | INT |  | Null | TRANSPORT_CODE | VARCHAR (4) |  | Null | TOPAS_ORDER_TYPE | VARCHAR(4) |  | Null |
| STATE_CD_ENG | VARCHAR(6) |  | Null | SYNC_STATUS | VARCHAR(1) |  | Null | NEW_VALUE | VARCHAR(255) |  | Not Null | CREATED_DT | DATETIME |  | Not Null | MAX_ALLOWANCE_QTY | INT |  | Null | MAX_SHIPPING_BOX_PCS | INT |  | Null | ORDER_TRANSPORTATION_CODE | VARCHAR(4) |  | Null |
| DESTINATION_ADDR1_ENG | VARCHAR(50) |  | Not null | SYNC_DT | DATETIME |  | Null | REMARK | VARCHAR(500) |  | Null | CHANGED_BY | VARCHAR(20) |  | Not Null | OPERATION_TYPE | VARCHAR(1) |  | Null | SOURCE | VARCHAR(20) |  | Null | SOURCE | VARCHAR(20) |  | Null |
| DESTINATION_ADDR2_ENG | VARCHAR(50) |  | Null | SYNC_MESSAGE | VARCHAR(500) |  | Null | CREATED_BY | VARCHAR(20) |  | Not Null | CHANGED_DT | DATETIME |  | Not Null | SOURCE | VARCHAR(20) |  | Null | SYNC_STATUS | VARCHAR(1) |  | Null | SYNC_STATUS | VARCHAR(1) |  | Null |
| CREATED_BY | VARCHAR(20) |  | Not null | LAST_SOURCE | VARCHAR(20) |  | Null | CREATED_DT | DATETIME |  | Not Null | CHANGED_BY | VARCHAR(20) |  | Null | SYNC_STATUS | VARCHAR(1) |  | Null | SYNC_DT | DATETIME |  | Null | SYNC_DT | DATETIME |  | Null |
| CREATED_DT | TIMESTAMP |  | Not null | LAST_UPLOAD_ID | BIGINT |  | Null |  |  |  |  | CHANGED_DT | TIMESTAMP |  | Null | SYNC_DT | DATETIME |  | Null | CREATED_BY | VARCHAR(20) |  | Not Null | CREATED_BY | VARCHAR(20) |  | Not Null |
| CHANGED_BY | VARCHAR(20) |  | Null | CALC_DT | DATETIME |  | Null |  |  |  |  |  |  |  |  | CREATED_BY | VARCHAR(20) |  | Not Null | CREATED_DT | DATETIME |  | Not Null | CREATED_DT | DATETIME |  | Not Null |
| CHANGED_DT | TIMESTAMP |  | Null | CREATED_BY | VARCHAR(20) |  | Not Null |  |  |  |  |  |  |  |  | CREATED_DT | DATETIME |  | Not Null | CHANGED_BY | VARCHAR(20) |  | Null | CHANGED_BY | VARCHAR(20) |  | Null |
|  |  |  |  | CREATED_DT | DATETIME |  | Not Null |  |  |  |  |  |  |  |  | CHANGED_BY | VARCHAR(20) |  | Null | CHANGED_DT | DATETIME |  | Null | CHANGED_DT | DATETIME |  | Null |
|  |  |  |  | CHANGED_BY | VARCHAR(20) |  | Null |  |  |  |  |  |  |  |  | CHANGED_DT | DATETIME |  | Null |  |  |  |  |  |  |  |  |
|  |  |  |  | CHANGED_DT | DATETIME |  | Null |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |  |

## Tamplate Part List

| PART No | MIN MAD | PCS/Case | MAX Case/Day | Part Status | Effective Start Date | Lagend: |   |
|---|---|---|---|---|---|---|---|
| PART-009 | 691 | 5 | 19 | 2 | 2026-06-02 | Part Status | 1: Inactive |
| PART-010 | 162 | 28 | 28 | 1 | 2026-06-24 |  | 2: Active |
| PART-011 | 122 | 50 | 38 | 2 | 2026-06-25 |  |  |
| PART-012 | 112 | 54 | 40 | 2 | 2026-06-26 | Action | E: Edit data |
| PART-013 | 873 | 56 | 47 | 2 | 2026-06-27 |  | N: New data |
| PART-014 | 308 | 29 | 44 | 2 | 2026-06-01 |  |  |
| PART-015 | 841 | 27 | 45 | 2 | 2026-06-02 |  |  |
| PART-016 | 626 | 39 | 33 | 2 | 2026-06-03 |  |  |
| PART-017 | 359 | 24 | 23 | 1 | 2026-06-04 |  |  |

## Tamplate Mapping Destination

| PART NO | DEST CODE | CASE/DAY |
|---|---|---|
| PART-009 | 9722D10 | 7 |
| PART-009 | 9811110 | 7 |
| PART-009 | 9715310 | 5 |
| PART-011 | 9811110 | 28 |
| PART-012 | 9722D10 | 40 |
| PART-014 | 9811110 | 21 |
| PART-014 | 9715310 | 23 |
| PART-016 | 9722D10 | 17 |
| PART-016 | 9715310 | 16 |
| PART-018 | 9722D10 | 26 |
| PART-020 | 9715310 | 17 |
| PART-020 | 9811110 | 21 |

## DS (Part List)

| Cross Dock Part Master |   | Add Part Candidate Crossdock |   |   | Setting History |   |
|---|---|---|---|---|---|---|
| Cross Dock Kanban Part Master | Export Customer Corss Dock Master |  |  |  |  |  |
|  |  | Part Status | 0 - Candidate | Min MAD | Part  No | 04000081B0 |

|   |   |   | Part No | PCS/Case | Field Name | Event Type | Source | Value |   | Create By | Create Date |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Upload |  |  |  |  |  |  |  | Before | After |  |  |
|  | Download Tamplate |  | Part Name | Max Case/Day | Effective Date | Edit | Screen | 2026-08-17 | 2026-10-31 | Ali. R | 2026-10-31 |
|  |  |  |  |  | Min MAD | Edit | Screen | 546 | 600 | Ali. R | 2026-10-31 |
| Part No |  | Period | Period | Total PCS/Day | PCS/Case | Edit | Screen | 21 | 30 | Ali. R | 2026-10-31 |
|  |  |  |  |  | Max Case/Day | Edit | Screen | 17 | 20 | Ali. R | 2026-10-31 |
| Part Name |  | Part Status |  |  | Total PCS/Day | Edit | Screen | 357 | 600 | Ali. R | 2026-10-31 |

| Action | Part No | Part Name | Period | Min MAD (PCS) | PCS/Case | Max Case/Day | Total PCS/Day | Part Status | Created By | Created Date | Changed By | Changed Date | Edit Part Candidate Crossdock |   |   |   |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
|  | 04000081B0 | SETFUEL PUMP SA GASKET CLAMP | 202611 | 546 | 21 | 17 | 357 | 0 - Candidate | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |  |  |  |  |
|  | 04009111B0 | COMPUTER ASSY AIR BAG SET | 202611 | 395 | 18 | 39 | 702 | 1 - Active | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 | Part Status | 1 - Active | Min MAD | 546 |
|  | 04003082BZ | MOUNTING DISC BRAKE 1 CYLINDER RH KIT | 202611 | 308 | 29 | 44 | 1276 | 2 - Inactive | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |  |  |  |  |
|  | 04003064BZ | WEATHERSTRIP KIT FR DOOR GLASS | 202611 | 449 | 40 | 41 | 1640 | 1 - Active | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 | Part No | 04000081B0 | PCS/Case | 21 |
|  | 04111B1A00 | GASKET KIT ENGINE OVERHAUL | 202611 | 244 | 20 | 25 | 500 | 1 - Active | Ali. R | 2026-09-24 | MAD.CALC | 2026-11-03 |  |  |  |  |
|  |  |  |  |  |  |  |  |  |  |  |  |  | Part Name | SETFUEL PUMP SA GASKET CLAMP | Max Case/Day | 17 |

**Cross Dock Part Master**  
Period · 202611 · Total PCS/Day · 357  
**Upload**  
**Download Tamplate**  

| Cross Dock Kanban Part Master | Export Customer Corss Dock Master |
|---|---|
| Part No | Period |
| Part Name | Part Status |

**MNSPSTD006E : No Data Found**  
Action · Part No · Part Name · Period · Min MAD (PCS) · PCS/Case · Max Case/Day · Total PCS/Day · Part Status · Created By · Created Date · Changed By · Changed Date  

## Validation PL

| Field | Type | Disable/Anable | Value | Format | Mandatory Status |
|---|---|---|---|---|---|
| Part Status | Dropdown with searching | Disable | SELECT SYSTEM_CD+ - +SYSTEM_VALUE  FROM TB_M_SYSTEM WHERE SYSTEM_TYPE = XDOCK_PART_STATUS AND SYSTEM_CD = 0 | Varchar (1) | Yes |
| Part No | Dropdown with searching | Enable | SELECT DISTINCT PART_NO FROM TB_M_PART_MASTER WHERE GETDATE () BETWEEN VALID_FROM AND VALID_TO AND PART_NO NOT IN (SELECT DISTINCT PART_NO FROM TB_M_PART_CANDIDATE) | Varchar (15) | Yes |
| Part Name | Free Text | Disable | SELECT DISTINCT LEFT(PART_NAME,40) FROM TB_M_PART_MASTER WHERE PART_NO = Param.PartNo | Varchar (40) | Yes |
| Period | Datepicker | Disable | N+1 | YYYY-MM | Yes |
| Min MAD | Free Text | Enable |  | Number | Yes |
| PCS/Case | Free Text | Enable |  | Number | Yes |
| Max Case/Day | Free Text | Enable |  | Number | Yes |
| Total Pcs/Day | Free Text | Disable | PCS/Case * Max Case/Day | Number | Yes |

| Filed | Value |
|---|---|
| PART_NO | Param.PartNo |
| PART_NAME | Param.PartName |
| MIN_MAD | Param.MinMad |
| PCS_CASE | Param.PcsCase |
| MAX_CASE_DAY | Param.MaxCaseDay |
| TOTAL_PCS_DAY | Param.TotalPcsDay |
| EFFECTIVE_START_DATE | Param.EffectiveDate |
| PART_STATUS | Param.PartStatus |
| SYNC_STATUS | Null |
| SYNC_DT | Null |
| SYNC_MESSAGE | Null |
| LAST_SOURCE | Null |
| LAST_UPLOAD_ID | Null |
| CREATED_BY | Param.UserLogin |
| CREATED_DT | SystemDate |
| CHANGED_BY | Null |
| CHANGED_DT | Null |

| Filed | Value |
|---|---|
| PART_NO | Param.PartNo |
| PERIOD | Null |
| EVENT_TYPE | Add |
| SOURCE | Screen |
| UPLOAD_ID | Null |
| DEST_CODE | Null |
| FIELD_NAME | Param.LabelField |
| OLD_VALUE | Null |
| NEW_VALUE | Param.Field |
| REMARK | Null |
| CREATED_BY | Param.UserLogin |
| CREATED_DT | SystemDate |

| Field | Type | Disable/Anable | Value | Intial Value | Format | Mandatory Status |
|---|---|---|---|---|---|---|
| Part Status | Dropdown with searching | Enable | SELECT SYSTEM_CD+ - +SYSTEM_VALUE  FROM TB_M_SYSTEM WHERE SYSTEM_TYPE = XDOCK_PART_STATUS | SELECT PART_STATUS FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Varchar (1) | Yes |
| Part No | Dropdown with searching | Disable | SELECT DISTINCT PART_NO FROM TB_M_PART_MASTER WHERE GETDATE () BETWEEN VALID_FROM AND VALID_TO AND PART_NO NOT IN (SELECT DISTINCT PART_NO FROM TB_M_PART_CANDIDATE) | SELECT PART_NO FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Varchar (15) | Yes |
| Part Name | Free Text | Disable | SELECT DISTINCT LEFT(PART_NAME,40) FROM TB_M_PART_MASTER WHERE PART_NO = Param.PartNo | SELECT PART_NAME FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Varchar (40) | Yes |
| Period | Datepicker | Disable | N+1 | SELECT EFFECTIVE_START_DATE FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | YYYY-MM | Yes |
| Min MAD | Free Text | Enable |  | SELECT MIN_MAD FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Number | Yes |
| PCS/Case | Free Text | Enable |  | SELECT PCS_CASE FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Number | Yes |
| Max Case/Day | Free Text | Enable |  | SELECT MAX_CASE_DAY FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Number | Yes |
| Total Pcs/Day | Free Text | Disable | PCS/Case * Max Case/Day | SELECT TOTAL_PCS_DAY FROM TB_M_PART_CANDIDATE WHERE PART_NO = Param.PartNo | Number | Yes |

| Filed | Value | Remark |
|---|---|---|
| PART_NO |  | Key Update |
| MIN_MAD | Param.MinMad |  |
| PCS_CASE | Param.PcsCase |  |
| MAX_CASE_DAY | Param.MaxCaseDay |  |
| TOTAL_PCS_DAY | Param.TotalPcsDay |  |
| EFFECTIVE_START_DATE | Param.EffectiveDate |  |
| PART_STATUS | Param.PartStatus |  |
| CHANGED_BY | Param.UserLogin |  |
| CHANGED_DT | SystemDate |  |

| Filed | Value |
|---|---|
| PART_NO | Param.PartNo |
| PERIOD | Null |
| EVENT_TYPE | Edit |
| SOURCE | Screen |
| UPLOAD_ID | Null |
| DEST_CODE | Null |
| FIELD_NAME | Param.LabelField |
| OLD_VALUE | Param.FieldBefore |
| NEW_VALUE | Param.Field |
| REMARK | Null |
| CREATED_BY | Param.UserLogin |
| CREATED_DT | SystemDate |

| Filed | Value |
|---|---|
| Part No | Param.PartNo |
| Event Type | SELECT  EVENT_TYPE FROM TB_B_H_PART_CANDIDATE WHERE PART_NO = Param.PartNo |
| Source | SELECT  SOURCE FROM TB_B_H_PART_CANDIDATE WHERE PART_NO = Param.PartNo |
| Field Name | SELECT  FIELD_NAME FROM TB_B_H_PART_CANDIDATE WHERE PART_NO = Param.PartNo |
| Value Before | SELECT  OLD_VALUE FROM TB_B_H_PART_CANDIDATE WHERE PART_NO = Param.PartNo |
| Value After | SELECT  NEW_VALUE FROM TB_B_H_PART_CANDIDATE WHERE PART_NO = Param.PartNo |
| Created By | SELECT  CREATED_BY FROM TB_B_H_PART_CANDIDATE WHERE PART_NO = Param.PartNo |
| Created Date | SELECT  CREATED_DT FROM TB_B_H_PART_CANDIDATE WHERE PART_NO = Param.PartNo |

| Field Upload | Table | Field Source | Format |
|---|---|---|---|
| PART No | TB_M_PART_CANDIDATE | PART_NO |  |
| MIN MAD | TB_M_PART_CANDIDATE | MIN_MAD |  |
| PCS/Case | TB_M_PART_CANDIDATE | PCS_CASE |  |
| MAX Case/Day | TB_M_PART_CANDIDATE | MAX_DAY |  |
| Part Status | TB_M_PART_CANDIDATE | PART_STATUS |  |
| Effective Start Date | TB_M_PART_CANDIDATE | EFFECTIVE_START_DATE | YYYY-MM_DD |

## Web prototype: implemented and differences from the DR

Source: `app/src/features/crossdock/` (commit 456c037, 7-Dec, and later). Menu Master > Cross Dock Part Master.
Where the DR and the final ERD (2-Dec) differ, the web follows the ERD. Open points are in `HANDOVER.md` (point 7).

### Implemented as in the DR

| Area | Web behaviour |
|---|---|
| Screen | One screen "Cross Dock Part Master" with two tabs: Cross Dock Kanban Part Master (Part List) and Export Customer Cross Dock Master (Mapping Destination). No role choice. |
| Codes | TB_M_SYSTEM values shown as "code - value": XDOCK_PART_STATUS 0 Candidate, 1 Inactive, 2 Active; XDOCK_SYNC_STATUS 0 No Sync, 1 Waiting, 2 Success, 3 Failed; XDOCK_ORDER_TYPE `**`, 9, 3. |
| Part List criteria | Part No (multi-select with search, from TB_M_PART_MASTER valid today), Part Name (contains), Period (month picker, YYYYMM, default system month), Part Status (multi-select). Label Last Calc = MAX(CALC_DT). |
| Part List buttons | Browse, Upload, Download Template, Search, Clear, Add, Calc DAD, Download. Edit and History per row. Enable matrix of Gen Desc: Clear, Edit and History only when the grid has rows. |
| Part List grid | Columns of Item Desc (Action, Part No, Part Name, Period, Min MAD (PCS), PCS/Case, Max Case/Day, Total PCS/Day, Part Status, Created / Changed By / Date). Order: Change Date desc (rows never changed last), then Created Date desc, then Part No. Empty result: "MNSPSTD006E : No Data Found". Pagination First / Prev / Next / Last / Go per the navigation matrix. |
| Add / Edit part | Fields per Validation PL. Add: Part No from TB_M_PART_MASTER not yet registered, Part Name = LEFT(PART_NAME, 40), Period N+1 (disabled), Total PCS/Day = PCS/Case x Max Case/Day. Edit: Part No, Part Name and Period disabled. Mandatory message "Param.NameField is required". Edit refuses Max Case/Day below SUM(CASE_DAY): "Max Case/Day must more than total CASE/DAY mapping destination (n)". Messages "Param.PartNo inserted successfully." / "updated successfully.". Cancel or [x] asks "Are you sure you want to leave this page? Unsaved changes will be lost.". |
| History | TB_H_PART_CANDIDATE of the part, newest first: Field Name, Event Type, Source, Value Before / After, Created By / Date. Add writes one row per field (OLD_VALUE null); Edit writes one row per changed field. |
| Download | Grid of the active search as .xlsx; no rows: "No data found to download file". |
| Calc DAD | Calls XD05 (simulated: stamps CALC_DT on the rows of period N, moves Last Calc). |
| Mapping criteria | Calculation Period (mandatory, month picker), Part No (multi-select), Sync Status (multi-select). Label Last Sync = MAX(SYNC_DT). |
| Mapping grid | One parent row per part + period with destinations: PCS/Case, Max Case/Day, Allocated Case/Day = SUM(CASE_DAY), PCS/Day, Percentage = ROUNDUP(SUM(CASE_DAY) / MAX_CASE_DAY x 100), Sync Status, Created / Changed. Expand shows the destination rows (Destination Code, Destination Name, Order Type, Period, Case/Day, Pcs/Day, Percentage, Created / Changed). |
| Mapping Add / Edit / Delete | Per Validation MD. Period is N. Pcs/Day = PCS_CASE x Case/Day; Percentage = ROUNDUP(Pcs/Day / TOTAL_PCS_DAY x 100). Edit or Delete of a past period: "Cannot edit data back date" / "Cannot delete data back date". Over-allocation: "Total CASE/DAY mapping destination (n) must less than Max Case/Day". Messages "Param.PartNo, Param.DestCode and Param.Period insert / update successfully." and "... delete successfully.". |
| Sync | [Sync] calls the interface for period N (XD06 GTOPAS, then XD07 AP POLE): parts with No Sync go to 1 Waiting, SYNC_DT = time of the click; the answer sets 2 Success or 3 Failed with SYNC_MESSAGE. |
| Upload | [Browse] + [Upload] run XD02 (Part List) or XD03 (Mapping) in the browser with the Logging Message texts. See the XD02 / XD03 md. |

### Where the web differs from the DR (the web follows the final ERD)

| DR | Web | Reason |
|---|---|---|
| EFFECTIVE_START_DATE in Validation PL, Data Map and the template | Not used. PERIOD (YYYYMM, N+1 on Add) is the key with PART_NO. | Final ERD has no Effective Start Date. |
| TB_H_PART_CANDIDATE: SEQ_NO 0001+1, PERIOD Null | No SEQ_NO / HIST_ID. PERIOD is written. | Final ERD PK PART_NO, PERIOD, EVENT_TYPE. |
| ORDER_TYPE Varchar(4) | Length 2 | Final ERD. |
| SYNC_DT = SystemDate on the EXPORT staging insert | SYNC_DT null until [Sync] | SYNC_DT is the time of the [Sync] click (run key). |
| MAX_SHIPPING_BOX_RCS | MAX_SHIPPING_BOX_PCS | Final ERD column name. |
| KANBAN staging on every Save (ACTION ADD / EDIT) | Only for an Active part: Candidate -> Active = ADD; PCS/Case or Max Case/Day changed = EDIT; Active -> Inactive = EXPORT DELETE + GTOPAS DELETE per destination. SOURCE SCREEN / UPLOAD. | A Candidate is not sent to AP POLE. OPERATION_TYPE 1-5 per the staging rules (`prepare_code/sql/crossdock_staging_sync.sql`, `Operation_Type_Matrix.xlsx`). |
| Over-allocation check written as `MAX_CASE_DAY < SUM` (Add / Edit mapping) | Refused when SUM(CASE_DAY) > MAX_CASE_DAY (equal is allowed) | Same rule on screen and upload. |
| Parent grid PCS/Day (DS sample suggests PCS_CASE x Allocated) | PCS/Day = TOTAL_PCS_DAY of the part | To confirm with the user. |
| Item Desc Part No of the search from TB_M_PART_MASTER | Same, the seed master also holds the candidate parts | Prototype data. |
| Part Status codes in DS (1 Active, 2 Inactive) | TB_M_SYSTEM of the DR: 1 Inactive, 2 Active | TB_M_SYSTEM sheet wins. |
