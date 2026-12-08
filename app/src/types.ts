/** Shared model of the Cross Dock Part Master screen (XD01) on the final ERD (2-Dec). Column names follow the ERD;
 * short aliases (p, n, per, pc, mc, st) are kept where the screen components already use them. */

/** A row of TB_M_SYSTEM: SYSTEM_CD + ' - ' + SYSTEM_VALUE is what the grids and dropdowns show. */
export interface SystemRow<C extends string = string> {
  cd: C;
  value: string;
}

/** TB_M_PART_CANDIDATE.PART_STATUS, varchar(1): TB_M_SYSTEM XDOCK_PART_STATUS. */
export type PartStatus = '0' | '1' | '2';
export const PART_STATUS: SystemRow<PartStatus>[] = [
  { cd: '0', value: 'Candidate' },
  { cd: '1', value: 'Inactive' },
  { cd: '2', value: 'Active' },
];

/** TB_M_PART_CANDIDATE.SYNC_STATUS, varchar(1): TB_M_SYSTEM XDOCK_SYNC_STATUS. */
export type SyncStatus = '0' | '1' | '2' | '3';
export const SYNC_STATUS: SystemRow<SyncStatus>[] = [
  { cd: '0', value: 'No Sync' },
  { cd: '1', value: 'Waiting' },
  { cd: '2', value: 'Success' },
  { cd: '3', value: 'Failed' },
];

/** TB_M_PART_CANDIDATE.LAST_SOURCE. */
export type LastSource = 'SCREEN' | 'UPLOAD' | 'CALC';

/** Identity of a part row: PK of TB_M_PART_CANDIDATE is (PART_NO, PERIOD). */
export interface PartKey {
  p: string;
  per: string;
}
export const keyOf = (k: PartKey): string => `${k.p}|${k.per}`;
export const sameKey = (a: PartKey, b: PartKey): boolean => a.p === b.p && a.per === b.per;

/** TB_M_PART_CANDIDATE_DEST row. PART_NO and PERIOD come from the owning Part (PK = PART_NO, DEST_CODE, PERIOD, ORDER_TYPE). */
export interface DestRow {
  /** DEST_CODE, varchar(7), TB_M_H0125_DESTINATION.DESTINATION_CD. */
  destCode: string;
  /** ORDER_TYPE, varchar(2): TB_M_SYSTEM XDOCK_ORDER_TYPE (**, 9, 3). */
  orderType: string;
  /** CASE_DAY. String while an input is mid-edit. */
  caseDay: number | string;
  /** PCS_DAY = PCS_CASE * CASE_DAY (stored). */
  pcsDay: number;
  /** PERCENTAGE = ROUNDUP(PCS_DAY / TOTAL_PCS_DAY * 100) (stored). */
  percentage: number;
  createdBy: string;
  createdDt: string;
  changedBy: string | null;
  changedDt: string | null;
}

/** TB_M_PART_CANDIDATE row with its TB_M_PART_CANDIDATE_DEST rows. */
export interface Part {
  /** PART_NO, varchar(15). */
  p: string;
  /** PART_NAME = LEFT(TB_M_PART_MASTER.PART_NAME, 40). */
  n: string;
  /** PERIOD, YYYYMM. */
  per: string;
  /** MIN_MAD numeric(30,15). '' only while the form is being filled. */
  minMad: number | string;
  /** PCS_CASE. String while an input is mid-edit. */
  pc: number | string;
  /** MAX_CASE_DAY. String while an input is mid-edit. */
  mc: number | string;
  /** TOTAL_PCS_DAY = PCS_CASE * MAX_CASE_DAY (stored on save). */
  totalPcsDay: number;
  /** PART_STATUS code. */
  st: PartStatus;
  /** SYNC_STATUS code, SYNC_DT, SYNC_MESSAGE (written by the interface XD07 / XD08). */
  syncStatus: SyncStatus;
  syncDt: string | null;
  syncMessage: string | null;
  /** LAST_SOURCE / LAST_UPLOAD_ID: 'SCREEN' + null from the screen, 'UPLOAD' + process id from XD02. */
  lastSource: LastSource | null;
  lastUploadId: number | null;
  /** CALC_DT: last run of the DAD calculation that touched the row. */
  calcDt: string | null;
  /** CREATED_* set on insert, CHANGED_* on update; all null on a form that is not saved yet. */
  createdBy: string | null;
  createdDt: string | null;
  changedBy: string | null;
  changedDt: string | null;
  dests: DestRow[];
}

/** Search criteria of the Part List tab (Operation_Desc X14-X17). Empty array = no filter. */
export interface PartQuery {
  partNos: string[];
  /** Contains on PART_NAME. */
  name: string;
  /** PERIOD, YYYYMM. */
  per: string;
  partStatus: PartStatus[];
}

/** Search criteria of the Mapping Destination tab (Operation_Desc X218-X220). Calculation Period is mandatory. */
export interface MappingQuery {
  per: string;
  partNos: string[];
  syncStatus: SyncStatus[];
}

export type ModalKind = 'part' | 'dest' | 'upload' | 'history' | null;
export type TabView = 'part' | 'dest';

/** TB_H_PART_CANDIDATE row: one per field written by an Add (OLD_VALUE null) or per changed field of an Edit. */
export interface HistRow {
  p: string;
  per: string;
  eventType: 'Add' | 'Edit' | 'CALC';
  /** 'BATCH' = XD05 (Data_Map AZ69). */
  source: 'Screen' | 'Upload' | 'Batch' | 'BATCH';
  uploadId: number | null;
  destCode: string | null;
  /** FIELD_NAME = the screen label of the field. */
  fieldName: string;
  oldValue: string | null;
  newValue: string;
  remark: string | null;
  createdBy: string;
  createdDt: string;
  /** CHANGED_BY / CHANGED_DT of the ERD: always null, the history is insert-only. */
  changedBy: string | null;
  changedDt: string | null;
}

/** TB_T_PART_CANDIDATE: the upload file as read (every column varchar(500)); CREATED_* = Param.UserLogin / SystemDate. */
export interface TempPartRow {
  processId: number;
  seqNo: number;
  partNo: string;
  period: string;
  minMad: string;
  pcsCase: string;
  maxCaseDay: string;
  partStatus: string;
  createdBy: string;
  createdDt: string;
}

/** TB_T_PART_CANDIDATE_DEST: the mapping upload file as read; CREATED_* = Param.UserLogin / SystemDate. */
export interface TempDestRow {
  processId: number;
  seqNo: number;
  partNo: string;
  destCode: string;
  period: string;
  orderType: string;
  caseDay: string;
  createdBy: string;
  createdDt: string;
}

/** One line of the upload log (TB_R_LOG_D), shown in the upload modal; `no` = message number of Logging_Message. */
export interface LogLine {
  type: 'Info' | 'Error';
  no: string;
  text: string;
}

/** Log header of an upload run (TB_R_LOG_H): Batch ID, function name, status and times. */
export interface UploadRecord {
  target: 'part' | 'mapping' | 'calc' | 'sync';
  batchId: number;
  fn: string;
  fileName: string;
  status: 'RUNNING' | 'SUCCESS' | 'ERROR';
  startedAt: string;
  endedAt: string | null;
}

/** Pop-up message of the screen (Display_Message): Info / Error, or a Confirm with its [Yes] action. */
export interface Notice {
  type: 'Info' | 'Error' | 'Confirm';
  text: string;
  onYes?: () => void;
}

/* ---------------------------------------------------------------- System Integration (XD13 / XD04 / XD08) and XD05 */

/** TB_M_SYSTEM row (one structure on the web, XD01 / XD05 / XD10 layout). */
export interface SystemMasterRow {
  SYSTEM_TYPE: string;
  SYSTEM_CD: string;
  SYSTEM_VALUE: string;
  REMARK?: string;
}

/** TB_M_SYSTEM of the DB Surrounding as XD04 / XD08 read and update it (XD04 / XD08 TB_M_SYSTEM A1-J3, Data_Map
 * 'SURR.TB_M_SYSTEM'): CATEGORY / SUB_CATEGORY / CD / VALUE, VALUE in the DR format 'DD-MON-YY HH:MI:SS AM'. */
export interface SurrSystemRow {
  CATEGORY: string;
  SUB_CATEGORY: string;
  CD: string;
  VALUE: string;
  REMARK: string;
  STATUS: string;
}

/** TB_M_H0125_DESTINATION (Surrounding and NSP copies, XD13). Dates as 'YYYY-MM-DD HH:mm:ss'. */
export interface DestinationRow {
  DESTINATION_CD: string;
  CUSTOMER_CD: string;
  ORDER_TRANSPORTATION_CD: string;
  BO_INSTRUCTION_CD: string;
  DESTINATION_NAME_ENG: string;
  REGION_CD: string;
  COUNTRY_NAME_ENG: string;
  CREATED_BY: string;
  CREATED_DT: string;
  CHANGED_BY: string | null;
  CHANGED_DT: string | null;
}

/** TB_R_ACTUAL_DEMAND_SUMMARY (Surrounding and NSP copies, XD04; read by XD05). PK = the first five columns. */
export interface ActualDemandRow {
  GROUPING_BUYER_CD: string;
  GROUPING_PD_CD: string;
  /** N (normal) / S (special); TB_M_SYSTEM DAD_CALCULATION ORDER_TYPE lists the groups XD05 sums. */
  ORDER_TYPE_GROUP: string;
  /** YYYYMM. */
  DEMAND_MONTH_YEAR: string;
  PART_NO: string;
  MAD: number;
  DAD: number;
  EM_MS_FLAG: string;
  CREATED_BY: string;
  CREATED_DT: string;
  CHANGED_BY: string | null;
  CHANGED_DT: string | null;
}

/** TB_R_H0253_ORDER_CONTROL_PRE (Surrounding and NSP copies, XD08): the ERD PK (8 columns) and the columns the flow uses. */
export interface OrderControlRow {
  CUSTOMER_CD: string;
  CUSTOMER_ORDER_NO: string;
  ORDER_DT: string;
  ORDER_TIME: string;
  DESTINATION_CD: string;
  DETAILED_ITEM_NO: string;
  SHIPPING_PART_NO: string;
  SERIAL_NO: string;
  ORIGINAL_SHIPPING_QTY: number;
  ORDER_STATUS_QTY: number;
  /** 7 order / 2 cancel / 6 received (TB_M_SYSTEM ORDER_CONTROL list). */
  ORDER_STATUS: string;
  INTF_UPDATE_DT: string;
  /** NSP-only columns (null on the Surrounding copy). UPD_STATUS = A.4 (ORDER_TIME) per XD08 Data_Map AM72. */
  HOLD_FLAG: string | null;
  PO_MAPPED_FLAG: string | null;
  UPD_STATUS: string | null;
  CREATE_DT: string;
  CREATE_BY: string;
  CHANGED_DT: string | null;
  CHANGED_BY: string | null;
}

/** TB_R_PART_MAD_RESULT (XD05 Func_Flow BX63; Data_Map calls it TB_R_PART_DAD_RESULT). PK PERIOD + PART_NO;
 * PERIOD = Param.SystemMonth (Data_Map AZ13). */
export interface PartMadResultRow {
  PERIOD: string;
  PART_NO: string;
  MONTH_FROM: string;
  MONTH_TO: string;
  NUM_OF_MONTH: number;
  TOTAL_MAD: number;
  AVG_MAD: number;
  MIN_MAD: number;
  OLD_STATUS: PartStatus;
  NEW_STATUS: PartStatus;
  CREATED_BY: string;
  CREATED_DT: string;
  CHANGED_BY: string | null;
  CHANGED_DT: string | null;
}
