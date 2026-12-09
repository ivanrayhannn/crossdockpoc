# Messages (XD01–XD15)

## XD01 – Cross Dock Part Master Screen

Messages of the DR UISS: sheets Display Message / Logging Message in [uiss/XD01_Screen_CrossDockPartMaster.md](uiss/XD01_Screen_CrossDockPartMaster.md).

## XD02 – Cross Dock Part Master Upload Batch

Messages of the DR UISS: sheets Display Message / Logging Message in [uiss/XD02_Batch_CrossDockPartMasterUpload.md](uiss/XD02_Batch_CrossDockPartMasterUpload.md).

## XD03 – Part and Destination Mapping Upload Batch

Messages of the DR UISS: sheets Display Message / Logging Message in [uiss/XD03_Batch_PartDestinationMappingUpload.md](uiss/XD03_Batch_PartDestinationMappingUpload.md).

## XD04 – Actual Demand Summary Synch to NSP

### Logging

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Batch start | Batch is called | Info | Actual demand summary sync started (<RUN_TYPE>, retry <RETRY_NO>). Watermark <WATERMARK>. | system: Write the log.; user: - |
| LOG2 | Batch end | Batch finishes | Info | Actual demand summary sync ended. Status <STATUS>, inserted <INS>, updated <UPD>, new watermark <WATERMARK>. | system: Write the log.; user: - |
| LOG3 | Read source | DB Surrounding cannot be reached or read | Error | Cannot read TB_R_ACTUAL_DEMAND_SUMMARY from DB Surrounding: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Watermark not changed. Retry.; user: - |
| LOG4 | Upsert | Insert / update of the NSP table fails | Error | Cannot save TB_R_ACTUAL_DEMAND_SUMMARY into NSP: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Watermark not changed. Retry.; user: - |
| LOG5 | Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Watermark not changed. Retry.; user: - |
| LOG6 | Retry exhausted | Scheduled run and 3 retries failed | Warning | Actual demand summary sync failed 3 times. Handle the run manually outside NSP. | system: Write the log. No new data for XD05.; user: PIC handles the run manually outside NSP; XD05 then starts by its trigger. |

## XD05 – DAD Volume Calculation Batch

### Logging

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Process 1: Batch start | Batch is called | Info | DAD volume calculation started (<RUN_TYPE>, retry <RETRY_NO>). Range <MONTH_FROM> - <MONTH_TO>. | system: Write the log.; user: - |
| LOG2 | Process 1: Batch end | Batch finishes | Info | DAD volume calculation ended. Status <STATUS>, calculated <COUNT>, status changed <CHANGED>. | system: Write the log.; user: - |
| LOG3 | Process 1: Range of months | Range is not set in the system master | Error | Range of months for the DAD volume calculation is not set. | system: Stop. STATUS = FAILED.; user: User contact PIC |
| LOG4 | Process 1: Part skipped | Part registered for a later period | Info | Part No <PART_NO> skipped: registered for period <PERIOD>. | system: Continue.; user: - |
| LOG5 | Process 1: Save | Insert / update fails | Error | Cannot save the calculation of Part No <PART_NO>: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Retry.; user: User contact PIC |
| LOG6 | Process 1: Retry exhausted | Scheduled run and 3 retries failed | Warning | DAD volume calculation failed 3 times. Manual run is enabled on Kanban Crossdock Master. | system: Enable [Run calculation] on Kanban Crossdock Master.; user: Check the cause, then click [Run calculation]. |
| LOG7 | Process 1: Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Retry.; user: User contact PIC |
| LOG8 | Process 2: Batch start | Batch is called | Info | Mapping destination calculation started (<RUN_TYPE>, retry <RETRY_NO>). Period <PERIOD>, range <MONTH_FROM> - <MONTH_TO>. | system: Write the log.; user: - |
| LOG9 | Process 2: Batch end | Batch finishes | Info | Mapping destination calculation ended. Status <STATUS>, parts <COUNT>, mapping changed <CHANGED>. | system: Write the log.; user: - |
| LOG10 | Process 2: Range of months | Range is not set in the system master | Error | Range of months for the mapping destination calculation is not set. | system: Stop. STATUS = FAILED.; user: User contact PIC |
| LOG11 | Process 2: Destination check | Destination code not in TB_M_H0125_DESTINATION | Error | Destination code <DEST_CODE> of Part No <PART_NO> not found in TB_M_H0125_DESTINATION. | system: Roll back. STATUS = FAILED. Retry.; user: Register the destination in TB_M_H0125_DESTINATION, then run again. |
| LOG12 | Process 2: Destinations limited | More destinations than Max Case/Day | Info | Part No <PART_NO>: <COUNT> destinations, limited to Max Case/Day <MAX>. | system: Continue.; user: - |
| LOG13 | Process 2: Save | Insert / update fails | Error | Cannot save the mapping of Part No <PART_NO>, period <PERIOD>: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Retry.; user: User contact PIC |
| LOG14 | Process 2: Retry exhausted | Scheduled run and 3 retries failed | Warning | Mapping destination calculation failed 3 times. Manual run is enabled on Export Crossdock Master. | system: Enable [Run calculation] on Export Crossdock Master.; user: Check the cause, then click [Run calculation]. |
| LOG15 | Process 2: Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED. Retry.; user: User contact PIC |

## XD06 – IF Cross Dock Master to GTOPAS

### Logging

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Batch start | Parent flow: scenario 1 or Period Rollover | Info | RPA cross dock master to GTOPAS started. Run <SYNC_DT>, <n> row(s). | system: Write the log.; user: - |
| LOG2 | Batch end | Bot finishes | Info | RPA cross dock master to GTOPAS ended. Run <SYNC_DT>, added <a>, deleted <d>, already done <k>, failed <f>, status <STATUS>. | system: Write the log.; user: - |
| LOG3 | Row changed | Add / Delete on WVJA5204 | Info | <ADD / DELETE> <P_NO> <DEST_CODE>. | system: Write the log.; user: - |
| LOG4 | Row failed / error (try-catch) | Login, screen, timeout or GTOPAS error message | Error | RPA to GTOPAS failed at <STEP> <P_NO> <DEST_CODE>: <ERROR_DETAIL>. | system: Row error: list the row and go to the next row. Login or screen error: stop. STATUS FAILED; in scenario 1 the parent flow does not start XD07.; user: Click [Re-send last Sync]; contact PIC if it persists. |
| LOG5 | Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Stop. STATUS = ERROR.; user: User contact PIC |
| LOG6 | Notification email | End of the run (SUCCESS / FAILED) | Info | Notification email <SUCCESS / FAILED> of run <SYNC_DT> sent to <recipients>. | system: Write the log.; user: Read the email; FAILED: click [Re-send last Sync]. |

## XD07 – IF Cross Dock Master to AP POLE

### Logging

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Batch start | Parent flow: scenario 1 after GTOPAS OK, or scenario 2 | Info | RPA cross dock master to AP POLE started. Run <SYNC_DT>, <n> file(s). | system: Write the log.; user: - |
| LOG2 | Batch end | Bot finishes | Info | RPA cross dock master to AP POLE ended. Run <SYNC_DT>, files uploaded <f>, rows <r>, status <STATUS>. | system: Write the log.; user: - |
| LOG3 | File uploaded | AP POLE accepted the file | Info | <FILE_NAME> uploaded: <n> row(s). | system: Write the log.; user: - |
| LOG4 | Error (try-catch) | Login, upload screen, AP POLE error of a row, timeout | Error | RPA to AP POLE stopped at <FILE_NAME> row <n>: <ERROR_DETAIL>. Files not uploaded: <list>. | system: Stop the bot. STATUS FAILED; the next files are not uploaded.; user: Click [Re-send last Sync]; contact PIC if it persists. |
| LOG5 | Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Stop. STATUS = ERROR.; user: User contact PIC |
| LOG6 | Notification email | End of the run (SUCCESS / FAILED) | Info | Notification email <SUCCESS / FAILED> of run <SYNC_DT> sent to <recipients>. | system: Write the log.; user: Read the email; FAILED: click [Re-send last Sync]. |

## XD08 – Order Control Information to NSP Batch

### Logging

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Batch start | Batch is called | Info | H0253 sync started. Watermark <WATERMARK>. | system: Write the log.; user: - |
| LOG2 | Batch end | Batch finishes | Info | H0253 sync ended. Status <STATUS>, inserted <INS>, updated <UPD> (UPD_STATUS 6: <N6>, 2: <N2>), drafts released <DRAFTS>. | system: Write the log; save the new watermark when SUCCESS.; user: - |
| LOG5 | Cancel after ASN | A line with UPD_STATUS '2' has qty in a submitted ASN | Warning | <CUSTOMER_ORDER_NO> <PART_NO>: <QTY> pcs cancelled in <ASN_NO>; listed in Change Order Number (XD11). | system: Write the log; nothing is changed in the ASN.; user: D/S team: Change Order Number (XD11). |
| LOG6 | Cancel qty check | Cancelled qty of a line in a submitted ASN is not a multiple of pcs/case (should not happen in GTOPAS) | Error | <CUSTOMER_ORDER_NO> <PART_NO>: cancelled qty <QTY> is not a multiple of pcs/case <PCS>. | system: Write the log (abnormality); the line is still listed in XD11.; user: D/S team checks with GTOPAS. |
| LOG7 | Serial split | A line in TB_R_INSTRUCTION is split into a new SERIAL_NO by GTOPAS | Info | <CUSTOMER_ORDER_NO> item <DETAILED_ITEM_NO> split into serial <SERIAL_NO>: <QTY> pcs of <ASN_NO> moved to the new serial. | system: Write the log.; user: - |
| LOG3 | Upsert | Read from DB Surrounding, insert / update in NSP or draft release fails | Error | Cannot replicate H0253 rows: <ERROR_DETAIL>. | system: Roll back; watermark not changed (rows taken again next run). STATUS = FAILED.; user: User contact PIC |
| LOG4 | Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED.; user: User contact PIC |

## XD09 – Mapping Customer Order and PO Batch

### Logging

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Mapping Customer Order and PO | Read or insert fails | Error | Mapping Customer Order and PO failed for Delivery Date <DELIVERY_DT> <RIT>: <ERROR_DETAIL>. | system: Clear the temporary table.; user: Retry; contact PIC if it persists. |
| LOG2 | Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Clear the temporary table.; user: User contact PIC |

## XD10 – ASN Cross Dock Creation Screen

### Display

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| **Delivery Plan (tooltip of disabled check box)** |  |  |  |  |  |
| MSG1 | Hover on disabled check box | Unit is On Hold (D/S) | Info | All destinations are on hold | Release a destination. |
| MSG2 | Hover on disabled check box | Unit is Not Ready | Info | Not Ready: case {n} of {Part No} / {Customer Order Date} (or an earlier case) is not assigned to a PO yet ({k} of {c} cases assigned) | Wait for the next PO. |
| MSG12 | Hover on disabled check box | Part Number on hold (D/S) | Info | {Part No} is on hold by the D/S team | Contact the D/S team. |
| MSG14 | Hover on a held line | Customer order line held by the D/S team (Hold per case) | Info | On hold by the D/S team: {Customer Order No} of {Part No} / {Customer Order Date}, {n} pcs; its PO qty is used by the next orders | Contact the D/S team. |
| MSG15 | Click [Save] of a hold (case grid or sub screen) | Hold changed | Confirmation | Simpan hold {Part No} / {Customer Order Date}? Yang disimpan: hold case {n} ({Customer Order No}, {qty} pcs); lepas hold {Customer Order No} ({qty} pcs). Pcs yang di-hold tidak dapat PO; PO-nya dipakai order berikutnya. (Sub screen: Simpan hold {Part No}? {Part No} di-hold: belum bisa dibuat ASN untuk semua Customer Order Date sampai hold dilepas. / Hold {Part No} dilepas: case-nya bisa dikirim lagi.) | [Ya, simpan] / [Tidak] |
| MSG16 | After [Ya, simpan] | Hold saved | Info | Tersimpan: Hold {Part No} / {Customer Order Date} sudah disimpan. Delivery plan sudah di-refresh. | [OK] |
| MSG17 | Click the ASN status (Partially Ready / Not Ready / Short PO) | Not all cases have a PO, or PO qty < order qty | Info | Info PO · {Part No} / {Customer Order Date}: Order customer tanggal {date}: {n} pcs (semua destinasi). PO reguler {PO No}: {qty} pcs, terbit {date}. [Split PO {PO No}: {qty} pcs, terbit {date}.] PO kurang dari order (Short PO): {n} pcs masih menunggu split PO. {a} dari {b} case sudah dapat PO dan siap dikirim; case lainnya menunggu PO. [{n} pcs di-hold tim D/S; PO-nya dipakai order berikutnya.] | [OK] |
| MSG18 | Click the Hold chip next to the ASN status | The unit has a hold | Info | Info hold · {Part No} / {Customer Order Date}: [Part Number {Part No} di-hold tim D/S: belum bisa dibuat ASN untuk semua Customer Order Date.] [{n} pcs di-hold tim D/S, PO-nya dilepas dan dipakai order berikutnya. {Customer Order No} · {Destination} (D/S team): {qty} pcs] [{n} destinasi di-hold (Hold Flag Y). (D/S team)] | [OK] |
| **Search** |  |  |  |  |  |
| MSG3 | Click [Search] / change filter | No unit | Info | No customer order matches this filter. | Change the Delivery Date, Rit or filter. |
| MSG5 | Change [Delivery Date] | No rit on the date (Sunday) | Info | No rit cycle available for {Delivery Date}. Choose another delivery date. | Choose another Delivery Date. |
| **Create ASN / Case List** |  |  |  |  |  |
| MSG7 | Click [Create ASN] | A chosen block is no longer Ready | Error | {Part No} / {Customer Order Date} is no longer Ready. The delivery plan is refreshed. | Select again. |
| MSG4 | Click [Submit ASN] button | Confirmation | Confirm | Submit ASN? {n} cases ({q} pcs) will be created into {ASN No}, delivery {Delivery Date} · {Rit}. | Click [Yes, submit] or [No]. |
| MSG6 | Click [Yes, submit] | Submit handed to the submit process (5.7) | Info | Submit ID {Submit ID} is sent to the ASN submit batch. The result is written to Log Monitoring. | Check Log Monitoring. |
| MSG8 | Click [Create ASN] | A ticked unit has an order put on hold by the D/S team after it was ticked | Error | Some order has been already hold, please select other records. The delivery plan has been refreshed. | Click [OK]; the delivery plan is already refreshed and all units are unticked; select again. |
| MSG9 | Click [Create ASN] | Ticked units are of more than one Supplier Code + Supplier Plant (D/S team) | Error | One ASN is for one Supplier Code and Supplier Plant. Please select units of one supplier. | Click [OK]; untick the units of the other supplier. |
| MSG10 | Tick a case that belongs together with later cases | Cases that belong together (Case Group) are sent together | Info | Cases {a}-{b} are sent together. Cases 1-{b} of {Part No} / {Customer Order Date} are selected. | Keep the selection or untick. |
| MSG11 | Click [Submit ASN] / [Yes] | The draft was released by XD08 or a line changed in GTOPAS (UPD_STATUS, qty) | Error | Some orders have changed. The draft is released; please Search and create the ASN again. | Click [OK]; back to the delivery plan. |

### Logging

| ID | Event | Cause | Type | Message | Action | Exception |
|---|---|---|---|---|---|---|
| LOG1 | Click [Create ASN] | Database error on mapping / draft | Error | Failed to create the ASN (TB_R_INSTRUCTION): <DB error message>. | Roll back; show [Corresponding Screen Message] on screen (TBD) | Y |
| LOG2 | Submit ASN (5.7): Batch start | [Submit ASN] Yes | Info | ASN submit started. Submit ID <SUBMIT_ID>, <n> cases. | System: Write the log. User: - | N |
| LOG3 | Submit ASN (5.7): Save | ASN saved | Info | <ASN_NO> submitted with status Created. <n> cases are saved. Delivery <DELIVERY_DT> · <RIT>. The ASN is shown in ASN Inquiry. | System: Write the log. User: - | N |
| LOG4 | Submit ASN (5.7): Batch end | Batch finishes | Info | ASN submit ended. Status <STATUS>. | System: Write the log. User: - | N |
| LOG5 | Submit ASN (5.7): Error | Numbering or insert fails / any system error | Error | Failed to submit ASN, Submit ID <SUBMIT_ID>: <ERROR_DETAIL>. | System: Roll back; release the mapping. STATUS = ERROR. User: Create the ASN again; contact PIC if it persists. | Y |

## XD11 – Change Order Number Screen

### Display

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| **List** |  |  |  |  |  |
| MSG1 | Open the screen | No cancelled qty in a submitted ASN | Info | No cancelled qty in a submitted ASN. | - |
| **Change Order Number** |  |  |  |  |  |
| MSG2 | Tick candidates | Ticked qty differs from the cancelled qty | Info | Selected {n} of {q} pcs: the qty must add up to {q}. | Tick other candidates. |
| MSG3 | Click [Change Order Number] | Confirmation | Confirmation | {q} pcs of {Customer Order} in {ASN No} ({cases}) will be moved to {replacement lines}. | Yes / No. |
| MSG4 | Click [Yes] | A candidate was taken in the meantime | Error | {Customer Order} is no longer available. The candidates are refreshed. | Tick again. |

### Logging

_None._

## XD13 – Destination Master Synch into NSP

### Logging

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| LOG1 | Batch start | Batch is called | Info | H0125 sync started. | system: Write the log.; user: - |
| LOG2 | Batch end | Batch finishes | Info | H0125 sync ended. Status <STATUS>, rows <ROW_COUNT>. | system: Write the log.; user: - |
| LOG3 | Copy table | Read from DB Surrounding or insert into NSP fails | Error | Cannot replicate TB_M_H0125_DESTINATION: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED.; user: User contact PIC |
| LOG4 | Unexpected error | Any other system error | Critical | Unexpected error: <ERROR_DETAIL>. | system: Roll back. STATUS = FAILED.; user: User contact PIC |

## XD15 – ASN Crossdock Inquiry Screen (Buffer)

### Display

| ID | Event | Cause | Type | Message | Action |
|---|---|---|---|---|---|
| **Search Operation** |  |  |  |  |  |
| MSG1 | Click [Search] button | No ASN matches | Info | No ASN matches this search. | Change the criteria. |

### Logging

_None._
