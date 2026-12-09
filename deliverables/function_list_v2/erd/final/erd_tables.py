"""Tables of the final ERD (2-Dec-2026, erd_final.json) with the descriptions of the documents (decision 7-Dec: the ERD is
the reference). Columns, order, types and PK come from the ERD as they are; null and description come from the UISS specs
when the column was there, else from DESC below. Used by specs/apply_0712.py (UISS tables), build_staging_sql.py (SQL),
build_table_proposal_v2.py (proposal workbook) and build_dbstructure.py.

table(name) -> {'name', 'kind', 'description', 'columns': [[name, type, 'Y' / '', null, description], ...]}"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = os.path.join(HERE, '..', '..', 'specs')
ERD = {t['name']: t for t in json.load(open(os.path.join(HERE, 'erd_final.json'), encoding='utf-8'))}

TOOL = 'Added by the ERD tool (Visual Paradigm) as the foreign key of {}; in the final ERD as it is (to confirm with the team)'
SYNC_STATUS = ("0 = to send, 1 = sent. Written 0 by SP_STG_WRITE at a save, set 1 by SP_STG_SYNC at [Sync] (SP_STG_ROLLOVER for GTOPAS). "
               "One row per PK: a new change of the key writes the row of its PK again with 0, also a sent row (its sent values are gone)")
SYNC_DT = ("Time of the [Sync] click (or of the Period Rollover), one value for every row of that click: the run the RPA reads; "
           "[Re-send last Sync] = MAX(SYNC_DT). NULL while SYNC_STATUS is 0. ERD type date (the time is needed to tell two [Sync] of one day apart: to confirm)")
SOURCE = 'SCREEN / UPLOAD / BATCH (XD05) of the save that wrote the row'
AUDIT = {
    'CREATED_BY': ('N', 'User of the save / upload that inserted the row, or XD05BATCH'),
    'CREATED_DT': ('N', 'Time of the insert'),
    'CHANGED_BY': ('Y', 'User of the last save that wrote the row again, of [Sync], or XD05BATCH (Period Rollover)'),
    'CHANGED_DT': ('Y', 'Time of that change'),
}
GEN_AUDIT = {'CREATED_BY': ('N', 'User who created the record'), 'CREATED_DT': ('N', 'Created date'),
             'CHANGED_BY': ('Y', 'User who last changed the record'), 'CHANGED_DT': ('Y', 'Last changed date')}
STG_RULE = ('Final ERD (2-Dec, decision 7-Dec): PK = business key + ACTION, no running number. One row per PK: a new change of the key writes the row of its PK '
            'again (also a sent row: SYNC_STATUS back to 0, the sent values are gone); an unsent row of the key with another ACTION is deleted '
            '(one unsent row per key); a change back to the values of the sent row of the PK deletes the unsent row.')

# description of the staging tables (replaces the STG_ID wording of the specs)
TABLE_DESC = {
    'TB_H_STG_APPOLE_KANBAN': ('AP POLE Kanban rows in the format of the upload file LLM9Q910: one row per part + period + ACTION, plus the header row '
                               '(ACTION KEEP, OPERATION_TYPE 5) when only the destinations changed. Written by SP_STG_WRITE (XD01, XD02, XD03, XD05); '
                               'SYNC_STATUS / SYNC_DT set by SP_STG_SYNC. ' + STG_RULE),
    'TB_H_STG_APPOLE_EXPORT': ('AP POLE Export rows in the format of the upload file LLM9Q880: one row per part + period + destination + order type + ACTION. '
                               'Written by SP_STG_WRITE (XD01, XD03, XD05); SYNC_STATUS / SYNC_DT set by SP_STG_SYNC. ' + STG_RULE),
    'TB_H_STG_GTOPAS': ('GTOPAS WVJA5204 rows: a part + destination to add or delete, written by SP_STG_WRITE only when the destination appears or '
                        'disappears for the part (any order type) and GTOPAS does not have that state yet. Sent by [Sync] (Current period) or the '
                        'Period Rollover (new Current period). ' + STG_RULE),
    'TB_H_PART_CANDIDATE': ('History of every change of a crossdock part for the History setting of XD01 (Add / Edit by screen or upload, mapping changes, '
                            'status changes and mappings made by the calculation batches). The sync to GTOPAS / AP POLE is not recorded here: it is in the '
                            'staging tables. PK as in the final ERD: PART_NO, PERIOD, EVENT_TYPE (one row per event type of a part + period: to confirm).'),
}

# columns not in the specs (or whose description changes with the final ERD)
DESC = {
    'TB_H_STG_APPOLE_KANBAN': {
        'PART_NO': ('N', 'Part number with "-" (NSP format); PK; FK (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE. File / screen column: Part No.'),
        'PERIOD': ('N', 'Calculation period YYYYMM; PK; FK. File column Effective Month / Year = MM/YYYY of PERIOD, made by the view (not stored)'),
        'ACTION': ('N', 'PK. ADD (no row sent for the period yet) / EDIT (a row of the period was sent) / KEEP (header written by an Export save, Kanban unchanged)'),
        'PART_STATUS': ('N', 'Status code of the part in the period when the row is written (TB_M_SYSTEM XDOCK_PART_STATUS): 2 = Active, 1 = Inactive (an Inactive part stays in the AP POLE Kanban)'),
        'OPERATOR_ID': ('N', "Always P6. File / screen column: Operator ID. Default 'P6'"),
        'PART_NAME': ('N', 'From TB_M_PART_CANDIDATE at the save. File / screen column: Part Name'),
        'SHIPPING_BOX_QTY': ('N', 'Pcs/Case. File / screen column: Shipping Box Qty'),
        'MAX_SHIPPING_BOX_QTY': ('N', 'Max Case/Day. File / screen column: Max Shipping Box Qty'),
        'MAX_ALLOWANCE_QTY': ('Y', 'Shipping Box Qty x Max Shipping Box Qty. Not sent: the Max Allowance Qty of the file is left empty (open point: remove or keep)'),
        'OPERATION_TYPE': ('N', 'Header of the part, set by SP_STG_WRITE at the save against the Max of the row before the save (the sent row of the PK, the '
                                'unsent row of the key, else the last row sent for the part): 1 = Max down, 2 = Max up, 3 = Max same, 4 = never sent, '
                                '5 = Kanban unchanged, only the destinations changed (ACTION KEEP). Upload: 1 -> the Export rows of the part in EXPORT_PRE '
                                'before KANBAN; 2, 3, 4 -> KANBAN then EXPORT_POST; 5 -> EXPORT_POST only, the row is not in the KANBAN file'),
    },
    'TB_H_STG_APPOLE_EXPORT': {
        'PERIOD': ('N', 'Calculation period YYYYMM; PK; FK (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE. File column Effective Month / Year = MM/YYYY of PERIOD, made by the view'),
        'PART_NO': ('N', 'Part number with "-" (NSP format); PK; FK -> TB_M_PART_CANDIDATE'),
        'DEST_CODE': ('N', 'Destination code, 7 digits; PK; FK -> TB_M_PART_CANDIDATE_DEST (a DELETE row points to a destination removed from the master)'),
        'BUYER_PD': ('N', 'DEST_CODE in 5-2 format (e.g. 9722D-10); PK. File / screen column: Buyer-PD. ERD type varchar(2) (the value has 8 characters: to confirm)'),
        'ORDER_TYPE': ('N', "Order Type ('**', 'C', '9', 'V'); PK; FK -> TB_M_PART_CANDIDATE_DEST. File / screen column: Order Type"),
        'ACTION': ('N', 'PK. ADD (no value of the key sent for the period yet) / EDIT (a value of the period was sent) / DELETE (Max Shipping Box 0: destination removed)'),
        'NSP_PART_NO': ('N', 'Part number without "-" as written in the file (assumed from the ERD). File / screen column: Part No.'),
        'TRANSPORT_CODE': ('N', "Always 2. File / screen column: Transport Code. Default '2'"),
        'MAX_SHIPPING_BOX_PCS': ('N', 'Case/Day of the destination; 0 = delete the destination. File / screen column: Max Shipping Box (RCS)'),
    },
    'TB_H_STG_GTOPAS': {
        'PERIOD': ('N', 'Calculation period YYYYMM (GTOPAS has no period: [Sync] sends the Current period, the Period Rollover the new Current); PK; FK'),
        'P_NO': ('N', 'Part number with "-"; PK; FK (P_NO, PERIOD) -> TB_M_PART_CANDIDATE. Screen column: P/No.'),
        'DESTINATION_CODE': ('N', '7-digit code, the same in NSP and GTOPAS; PK; FK -> TB_M_PART_CANDIDATE_DEST. Screen column: Destination Code'),
        'ACTION': ('N', 'PK. ADD / DELETE (screen MT = DEL): the destination appears or disappears for the part (any order type). No row for a Case/Day change or a state GTOPAS already has'),
        'DEPOT_CODE': ('N', "Always 01. Screen column: Depot Code"),
        'MAKER_CODE': ('N', "Always A. Screen column: Maker Code"),
        'DOMESTIC_OVERSEAS': ('N', "Always 2. Screen column: Domestic/Overseas"),
        'TOPAS_ORDER_TYPE': ('N', "Always 3 (3 or *: open point). Screen column: TOPAS Order Type"),
        'ORDER_TRANSPORTATION_CODE': ('N', 'Always 2. Screen column: Order Transportation Code'),
        'TB_M_PART_CANDIDATE_DESTORDER_TYPE': ('Y', 'Order Type of the Export Customer Cross Dock Master row that wrote the row. ' + TOOL.format('TB_M_PART_CANDIDATE_DEST')),
    },
    'TB_M_PART_CANDIDATE': {
        'PART_STATUS': ('N', 'Status code (TB_M_SYSTEM XDOCK_PART_STATUS, DR XD01): 0 = Candidate, 1 = Inactive, 2 = Active. Candidate -> Active: XD05 (new period) or Procurement on the screen (ongoing '
                             'period). Active <-> Inactive: XD05 or Procurement (screen, upload). No part goes back to Candidate'),
        'LAST_UPLOAD_ID': ('Y', 'Upload (PROCESS_ID of the upload) that last changed the record'),
        'SYNC_STATUS': ('Y', 'Code of TB_M_SYSTEM XDOCK_SYNC_STATUS (DR XD01): 0 = No Sync, 1 = Waiting, 2 = Success, 3 = Failed. A save writes 0; [Sync] writes 1. 2 / 3 need a result from the RPA, which today sends only an e-mail (to confirm with the team)'),
        'SYNC_DT': ('Y', 'Time of the [Sync] click that took the part (DR XD01: Last Sync = MAX(SYNC_DT)); NULL after a save'),
        'SYNC_MESSAGE': ('Y', 'In the final ERD. Not written: the RPA sends no result back to NSP, the result is an e-mail (to confirm with the team)'),
        'CALC_DT': ('Y', 'Date of the last calculation (XD05) of the part + period'),
    },
    'TB_M_PART_CANDIDATE_DEST': {
        'PCS_DAY': ('Y', 'CASE_DAY x PCS_CASE of the part (pcs per day of the destination)'),
        'PERCENTAGE': ('Y', 'Share of the destination in the MAD of the part (XD05 mapping), in %'),
        'TB_M_PART_CANDIDATEPART_NO': ('Y', TOOL.format('TB_M_PART_CANDIDATE (PART_NO)')),
        'TB_M_PART_CANDIDATEPERIOD': ('Y', TOOL.format('TB_M_PART_CANDIDATE (PERIOD)')),
    },
    'TB_H_PART_CANDIDATE': {
        'PART_NO': ('N', 'Part number; PK; FK (PART_NO, PERIOD) -> TB_M_PART_CANDIDATE'),
        'PERIOD': ('N', 'Calculation period YYYYMM of the changed row; PK; FK'),
        'EVENT_TYPE': ('N', 'ADD / EDIT / MAPPING / CALC; PK'),
        'UPLOAD_ID': ('Y', 'Upload of the change (PROCESS_ID of the upload); NULL when not from an upload'),
    },
    'TB_R_ACTUAL_DEMAND_SUMMARY': {
        'TB_R_PART_MAD_RESULTPERIOD': ('Y', TOOL.format('TB_R_PART_MAD_RESULT (PERIOD)')),
        'TB_R_PART_MAD_RESULTPART_NO': ('Y', TOOL.format('TB_R_PART_MAD_RESULT (PART_NO)')),
    },
}
# audit columns renamed by the ERD (CREATE_* / UPDATE_* -> CREATED_* / CHANGED_*): the old description is kept
RENAMED = {'CREATED_BY': ('CREATE_BY',), 'CREATED_DT': ('CREATE_DT',), 'CHANGED_BY': ('UPDATE_BY',), 'CHANGED_DT': ('UPDATE_DT',)}


def _spec_columns():
    cols = {}
    for f in sorted(os.listdir(SPECS)):
        if f.startswith('XD') and f.endswith('_spec.json'):
            for t in json.load(open(os.path.join(SPECS, f), encoding='utf-8'))['tables']:
                cols.setdefault(t['name'], {c[0]: c for c in t['columns']})
    return cols


_SPEC = None


def table(name, spec_cols=None):
    global _SPEC
    if spec_cols is None:
        _SPEC = _SPEC or _spec_columns()
        spec_cols = _SPEC.get(name, {})
    e = ERD[name]
    out = []
    for c, typ, key in e['cols']:
        pk = 'Y' if 'PK' in key else ''
        if c in DESC.get(name, {}):
            null, d = DESC[name][c]
        elif c in ('SYNC_STATUS',) and name.startswith('TB_H_STG'):
            null, d = 'N', SYNC_STATUS + ". Default '0'"
        elif c == 'SYNC_DT' and name.startswith('TB_H_STG'):
            null, d = 'Y', SYNC_DT
        elif c == 'SOURCE' and name.startswith('TB_H_STG'):
            null, d = 'N', SOURCE
        elif c in AUDIT and name.startswith('TB_H_STG'):
            null, d = AUDIT[c]
        elif c in spec_cols:
            null, d = spec_cols[c][3], spec_cols[c][4]
        elif any(o in spec_cols for o in RENAMED.get(c, ())):
            o = next(o for o in RENAMED[c] if o in spec_cols)
            null, d = spec_cols[o][3], spec_cols[o][4] + f' (named {o} before the final ERD)'
        elif c in GEN_AUDIT:
            null, d = GEN_AUDIT[c]
        else:
            null, d = 'Y', ''
        if pk:
            null = 'N'
        out.append([c, typ, pk, null, d])
    return {'name': name, 'kind': e['kind'], 'description': TABLE_DESC.get(name), 'columns': out}


def sql_type(typ):
    """ERD type -> T-SQL type (as written in the ERD; date stays DATE)."""
    t = typ.lower().replace(' ', '')
    if t.startswith('integer'):
        return 'INT'
    if t.startswith('bigint'):
        return 'BIGINT'
    if t.startswith('numeric'):
        return 'NUMERIC' + t[len('numeric'):]
    if t == 'date':
        return 'DATE'
    return t.upper()


if __name__ == '__main__':
    for n in ERD:
        t = table(n)
        print(n, len(t['columns']), sum(1 for c in t['columns'] if not c[4]), 'without description')
