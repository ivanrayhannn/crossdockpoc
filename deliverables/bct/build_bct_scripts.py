"""Crossdock NSP BCT scripts: one "ST_BCT_Script" workbook per scenario of crossdock_bct_spec.json.

Data follow the final ERD (2-Dec): TB_M_PART_CANDIDATE, TB_M_PART_CANDIDATE_DEST, TB_M_H0125_DESTINATION,
TB_T_PART_CANDIDATE(_DEST), TB_H_STG_APPOLE_KANBAN / _EXPORT, TB_H_STG_GTOPAS, TB_R_ACTUAL_DEMAND_SUMMARY,
TB_R_PART_MAD_RESULT, TB_R_H0253_ORDER_CONTROL_PRE, TB_R_INSTRUCTION_H / _D.
Codes: PART_STATUS 0 Candidate, 1 Inactive, 2 Active; part SYNC_STATUS 0 No Sync, 1 Waiting, 2 Success, 3 Failed;
staging SYNC_STATUS 0 to send, 1 sent.

Writes crossdock_bct_scripts.json, then builds scripts/ with the bct-generator skill.
Run: python3 deliverables/bct/build_bct_scripts.py
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / '.claude/skills/bct-generator/scripts/build_bct_script.py'
OUT_JSON = HERE / 'crossdock_bct_scripts.json'
OUT_DIR = HERE / 'scripts'

N, N1 = '202612', '202701'           # Current period, Next period
SYNC_T1, SYNC_T2 = '2026-12-15 09:00', '2026-12-15 13:00'

DEST = {  # DESTINATION_CD: (CUSTOMER_CD, name, country, region)
    '9722D10': ('9722D10', 'TOYOTA MOTOR CORPORATION', 'JAPAN', 'AS'),
    '9811110': ('9811110', 'HOTAI MOTOR CO LTD', 'TAIWAN', 'AS'),
    '9655510': ('9655510', 'TOYOTA MOTOR THAILAND', 'THAILAND', 'AS'),
    '9600110': ('9600110', 'TOYOTA MOTOR SALES USA', 'USA', 'NA'),
}
PART = {
    'A': ('52119-0KA10', 'COVER FR BUMPER'),
    'B': ('81110-0KA20', 'HEADLAMP ASSY RH'),
    'C': ('52159-0KA30', 'COVER RR BUMPER'),
    'D': ('48510-0KA40', 'ABSORBER ASSY SHOCK FR'),
    'E': ('17801-0KA50', 'ELEMENT SUB-ASSY AIR CLEANER'),
    'F': ('04465-0KA60', 'PAD KIT DISC BRAKE FR'),
}
PN = {k: v[0] for k, v in PART.items()}


def bpd(d):
    return f'{d[:5]}-{d[5:]}'


# ---------- ERD rows ----------
PART_COLS = ['PART_NO', 'PERIOD', 'PART_NAME', 'MIN_MAD', 'PCS_CASE', 'MAX_CASE_DAY', 'TOTAL_PCS_DAY',
             'PART_STATUS', 'SYNC_STATUS', 'LAST_SOURCE']
DEST_COLS = ['PART_NO', 'DEST_CODE', 'PERIOD', 'ORDER_TYPE', 'CASE_DAY', 'PCS_DAY', 'PERCENTAGE']
DMST_COLS = ['DESTINATION_CD', 'CUSTOMER_CD', 'DESTINATION_NAME_ENG', 'COUNTRY_NAME_ENG', 'REGION_CD']
KAN_COLS = ['PART_NO', 'PERIOD', 'ACTION', 'PART_STATUS', 'OPERATOR_ID', 'PART_NAME', 'SHIPPING_BOX_QTY',
            'MAX_SHIPPING_BOX_QTY', 'OPERATION_TYPE', 'SOURCE', 'SYNC_STATUS', 'SYNC_DT']
EXP_COLS = ['PERIOD', 'PART_NO', 'DEST_CODE', 'BUYER_PD', 'ORDER_TYPE', 'ACTION', 'NSP_PART_NO', 'TRANSPORT_CODE',
            'MAX_SHIPPING_BOX_PCS', 'SOURCE', 'SYNC_STATUS', 'SYNC_DT']
GTO_COLS = ['PERIOD', 'P_NO', 'DESTINATION_CODE', 'ACTION', 'DEPOT_CODE', 'MAKER_CODE', 'DOMESTIC_OVERSEAS',
            'TOPAS_ORDER_TYPE', 'ORDER_TRANSPORTATION_CODE', 'SOURCE', 'SYNC_STATUS', 'SYNC_DT']


def part(k, per, status, sync, pcs, mx, mad=100, src='SCREEN'):
    return [PN[k], per, PART[k][1], mad, pcs, mx, pcs * mx, str(status), str(sync), src]


def dests(k, per, pcs, mx, alloc):
    tot = pcs * mx
    return [[PN[k], d, per, '**', cd, pcs * cd, -(-pcs * cd * 100 // tot)] for d, cd in alloc.items()]


def dmst(*codes):
    return [[c, *DEST[c][:2], DEST[c][2], DEST[c][3]] for c in codes]


def kan(k, per, act, status, pcs, mx, op, src='SCREEN', st=0, dt=''):
    return [PN[k], per, act, str(status), 'P6', PART[k][1], pcs, mx, str(op), src, str(st), dt]


def exp(k, per, d, act, cd, src='SCREEN', st=0, dt=''):
    return [per, PN[k], d, bpd(d), '**', act, PN[k].replace('-', ''), '2', cd, src, str(st), dt]


def gto(k, per, d, act, src='SCREEN', st=0, dt=''):
    return [per, PN[k], d, act, '01', 'A', '2', '3', 2, src, str(st), dt]


def block(title, table, cols, rows, note=None):
    b = {'title': title, 'table': table, 'columns': cols, 'rows': rows}
    if note:
        b['note'] = note
    return b


# ---------- step helpers ----------
def sec(name):
    return {'section': name}


def chk_table(function, tables, conds, checking, expected, evidence=True):
    proc = ['- Check data on table'] + [f'  {t}' for t in tables]
    if conds:
        proc += ['Condition:'] + [f'  {c}' for c in conds]
    return {'function': function, 'procedure': proc, 'checking': checking, 'expected': expected, 'evidence': evidence}


def step(function, procedure, checking, expected, evidence=True):
    return {'function': function, 'procedure': procedure, 'checking': checking, 'expected': expected,
            'evidence': evidence}


def where(k, per=N):
    return [f"PART_NO = '{PN[k]}'", f"PERIOD = '{per}'"]


def stg_check(k, per, expect_lines, tables=('TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT', 'TB_H_STG_GTOPAS')):
    return chk_table('Staging tables (DB NSP)', list(tables), [f"PART_NO / P_NO = '{PN[k]}'", f"PERIOD = '{per}'", 'SYNC_STATUS = 0'],
                     ['- Check the rows waiting for [Sync]'], expect_lines)


def sync_click(k):
    return step('Cross Dock Part Master Screen (XD01)',
                [f'- Search Period {N}, Part No {PN[k]}', '- Click [Sync] and confirm'],
                ['- Check the Sync Status of the part', '- Check TB_H_STG_* rows of the part'],
                ['- Sync Status = Waiting (1)', '- Staging rows SYNC_STATUS = 1,', '  SYNC_DT = time of the click (run of the RPA)'])


def rpa_gtopas(rows):
    return step('RPA XD06 GTOPAS (CDX_XD06_GTOPAS)',
                ['- RPA parent flow CDX_SYNC_PARENT starts XD06 (scenario 1)', '- Open GTOPAS screen Crossdock Master (WVJA5204)',
                 '  Depot Code 01'],
                ['- Check the rows of the run in GTOPAS'],
                [f'- {r}' for r in rows] + ['- Message "MZD34006FEI: Registration completed."'])


def rpa_appole(files, extra=None):
    return step('RPA XD07 AP POLE (CDX_XD07_APPOLE)',
                ['- XD07 builds the upload files of the run (SYNC_DT)', '- Upload the files on AP POLE in file order'],
                ['- Check the uploaded files and their rows'],
                [f'- {f}' for f in files] + (extra or []))


def mail(result, detail=None):
    return step('Notification e-mail (Power Automate)', ['- Open the RPA notification e-mail of the run'],
                ['- Check subject and body'], [f'- Result {result}'] + ([f'- {detail}'] if detail else []))


def appole_screen(k, lines):
    return step('AP POLE screen', [f'- Search Part No {PN[k].replace("-", "")}', f'  Effective Month {N}'],
                ['- Check Kanban and Export data of the part'], [f'- {x}' for x in lines])


def log_screen(process, result_lines):
    return step('Log Monitoring Screen (NSP)', [f'- Search the process ID of the {process}', '- Open the log detail'],
                ['- Check the log messages'], result_lines)


def upload_step(function, button, file):
    return step(function, [f'- Click {button}', f'- Choose file {file}', '- Click [Upload]'],
                ['- Check the information message'], ['- System shows the process ID of the upload'])


# ---------- 1.9 DAD calculation (values from logic/xd05.py, UISS XD05) ----------
sys.path.insert(0, str(HERE / 'logic'))
import xd05  # noqa: E402

RUN_DT = '2026-12-27 10:00'          # day D of December (system master, to confirm)
RANGE = xd05.months_before(N, 6)    # run month 202612, N = 6 -> 202606 - 202611
ADS_COLS = ['GROUPING_BUYER_CD', 'GROUPING_PD_CD', 'ORDER_TYPE_GROUP', 'DEMAND_MONTH_YEAR', 'PART_NO', 'MAD', 'CREATED_DT']
DAD_DEMAND = [  # (part, dest, order type group, month, MAD); 202605 is outside the range, 202608 has no row for F
    ('F', '9722D10', 'N', '202605', 300.00),
    ('F', '9722D10', 'N', '202606', 180.50), ('F', '9722D10', 'N', '202607', 175.20), ('F', '9722D10', 'N', '202609', 190.00),
    ('F', '9722D10', 'N', '202610', 210.30), ('F', '9722D10', 'S', '202610', 90.00), ('F', '9722D10', 'N', '202611', 204.40),
    ('F', '9811110', 'N', '202606', 150.00), ('F', '9811110', 'N', '202607', 160.25), ('F', '9811110', 'N', '202610', 170.00),
    ('F', '9811110', 'N', '202611', 160.00),
    ('F', '9655510', 'N', '202609', 95.00), ('F', '9655510', 'N', '202611', 115.00),
] + [('C', '9722D10', 'N', m, v) for m, v in zip(RANGE, (160, 150, 140, 150, 150, 150))]
DAD_PART = {'F': dict(status=0, mad=300, pcs=6, mx=10), 'C': dict(status=2, mad=200, pcs=4, mx=5)}
STAT = {'0': 'Candidate', '1': 'Inactive', '2': 'Active'}
RES_COLS = ['PERIOD', 'PART_NO', 'MONTH_FROM', 'MONTH_TO', 'NUM_OF_MONTH', 'TOTAL_MAD', 'AVG_MAD', 'MIN_MAD', 'OLD_STATUS', 'NEW_STATUS']
PARTC_COLS = PART_COLS + ['CALC_DT']
HIST_COLS = ['PART_NO', 'PERIOD', 'EVENT_TYPE', 'SOURCE', 'DEST_CODE', 'FIELD_NAME', 'OLD_VALUE', 'NEW_VALUE', 'REMARK']


def dad_calc():
    dem = [{'PART_NO': PN[k], 'DEMAND_MONTH_YEAR': m, 'MAD': v, 'GROUPING_BUYER_CD': d[:5], 'GROUPING_PD_CD': d[5:]}
           for k, d, _, m, v in DAD_DEMAND]
    out = {}
    for k, p in DAD_PART.items():
        tot, avg = xd05.avg_mad(dem, PN[k], RANGE)
        new = xd05.status(avg, p['mad'])
        alloc = xd05.allocate(xd05.result_mad(dem, PN[k], RANGE), p['mx']) if new == '2' else []
        out[k] = dict(p, total=tot, avg=avg, new=new, alloc=alloc)
    return out


def dad_scenario():
    R = dad_calc()
    F, C = R['F'], R['C']
    assert (F['new'], C['new']) == ('2', '1'), (F['new'], C['new'])
    fa = {r['dest']: r['case_day'] for r in F['alloc']}
    tgt = ' / '.join(f"{r['target']:.2f}" for r in F['alloc'])
    base = ' / '.join(str(r['base']) for r in F['alloc'])
    plus = [r['dest'] for r in F['alloc'] if r['case_day'] > r['base']]
    rng = f'{RANGE[0]} - {RANGE[-1]}'
    pcs_day = lambda k, cd: R[k]['pcs'] * cd

    def prow(k, per, status, sync, src, calc=''):
        p = R[k]
        return part(k, per, status, sync, p['pcs'], p['mx'], mad=p['mad'], src=src) + [calc]

    dest_new = dests('F', N1, F['pcs'], F['mx'], fa)
    pct = {r[1]: r[6] for r in dest_new}
    steps = [
        sec('Data Preparation'),
        chk_table('Actual demand in DB NSP', ['TB_R_ACTUAL_DEMAND_SUMMARY'], [f"PART_NO IN ('{PN['F']}', '{PN['C']}')"],
                  ['- Check the demand rows of the two parts', f'- Range of months (system master) = 6: {rng}'],
                  [f'- {PN["F"]}: 13 rows, 3 destinations', '  (1 row in 202605, outside the range)',
                   f'- {PN["C"]}: 6 rows, 9722D10', '- CREATED_DT later than DATA_DT of the last', '  successful XD05 run (new data from XD04)']),
        chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE', 'TB_M_PART_CANDIDATE_DEST'], [f"PART_NO IN ('{PN['F']}', '{PN['C']}')"],
                  ['- Check the parts of period 202612', '- Check rows of period 202701'],
                  [f'- {PN["F"]}: Candidate (0), Min MAD {F["mad"]}, Max 10', f'- {PN["C"]}: Active (2), Min MAD {C["mad"]},',
                   '  Max 5, 9722D10 = 5', f'- Period {N1}: data not exist']),
        sec('Execution'),
        step('Cross Dock Part Master Screen (XD01)',
             ['- Open tab Cross Dock Kanban Part Master', '- Click [Calc DAD] and confirm',
              '  (or wait for the scheduled run after XD04)'],
             ['- Check the screen after the click'],
             ['- XD05 starts: process 1, then process 2', '  (RUN_TYPE MANUAL)', '- Message of the button: to confirm,', '  not in DR XD01']),
        log_screen('calculation (XD05)',
                   [f'- LOG1 "DAD volume calculation started', f'  (MANUAL, retry 0). Range {rng}."',
                    '- LOG2 "... ended. Status SUCCESS,', '  calculated 2, status changed 2."',
                    '- LOG8 "Mapping destination calculation', f'  started (MANUAL, retry 0). Period {N1},', f'  range {rng}."',
                    '- LOG9 "... ended. Status SUCCESS,', '  parts 1, mapping changed 1."', '- Counts when only these two parts exist']),
        chk_table('Calculation result (process 1)', ['TB_R_PART_MAD_RESULT'], [f"PERIOD = '{N1}'"],
                  ['- Check one row per part', '- AVG_MAD = TOTAL_MAD / 6, 2 decimals,', '  not rounded; 202608 counts 0'],
                  [f'- {PN["F"]}: TOTAL {F["total"]:.2f}, AVG {F["avg"]:.2f}', f'  >= Min MAD {F["mad"]}: 0 -> 2 (Active)',
                   f'- {PN["C"]}: TOTAL {C["total"]:.2f}, AVG {C["avg"]:.2f}', f'  < Min MAD {C["mad"]}: 2 -> 1 (Inactive)',
                   f'- MONTH_FROM {RANGE[0]}, MONTH_TO {RANGE[-1]},', '  NUM_OF_MONTH 6']),
        chk_table('Part master, next period', ['TB_M_PART_CANDIDATE'], [f"PERIOD IN ('{N}', '{N1}')"],
                  ['- Check the new rows of 202701', '- Check the rows of 202612'],
                  [f'- {N1} {PN["F"]}: PART_STATUS 2 (Active)', f'- {N1} {PN["C"]}: PART_STATUS 1 (Inactive)',
                   '- PCS/Case, Max Case/Day, Min MAD copied', '  from 202612', '- LAST_SOURCE = CALC, CALC_DT = run time',
                   f'- {N} rows not changed (Current period)']),
        chk_table('Destination mapping, next period', ['TB_M_PART_CANDIDATE_DEST'], [f"PERIOD = '{N1}'"],
                  ['- Check the rows of the Active part', '- Result MAD per buyer + PD code,', '  N + S summed'],
                  ['- Result MAD:'] + [f"  {r['dest']} {r['mad']:.2f}" for r in F['alloc']]
                  + [f'- Target {tgt}', f'- Rounded down {base}, +1 to {", ".join(plus)}',
                   '  (largest fraction)', '- Case/Day:'] + [f'  {d} = {c}' for d, c in fa.items()] + [f'  (total = Max {F["mx"]})', '- ORDER_TYPE **, PCS_DAY = Case/Day x 6',
                   f'- {PN["C"]}: no row (Inactive)']),
        chk_table('History in DB NSP', ['TB_H_PART_CANDIDATE'], [f"PERIOD = '{N1}'", "SOURCE = 'BATCH'"],
                  ['- Check the history of the two parts'],
                  [f'- {PN["F"]} CALC PART_STATUS 0 -> 2,', f'  "Average MAD {F["avg"]:.2f} vs Min MAD {F["mad"]}"',
                   f'- {PN["C"]} CALC PART_STATUS 2 -> 1,', f'  "Average MAD {C["avg"]:.2f} vs Min MAD {C["mad"]}"',
                   f'- {PN["F"]} MAPPING CASE_DAY per', '  destination, NULL -> new value',
                   f'- {PN["C"]} MAPPING 9722D10 5 -> NULL', '  (to confirm for an Inactive part)']),
        chk_table('Staging tables (DB NSP)', ['TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT', 'TB_H_STG_GTOPAS'],
                  [f"PERIOD = '{N1}'", 'SYNC_STATUS = 0'], ['- Check the rows written by XD05', '  (SOURCE BATCH)'],
                  [f'- Kanban ADD {PN["F"]} status 2, OT 4', f'- Kanban ADD {PN["C"]} status 1, OT 3', '  (Max 5 = Max sent for 202612)',
                   f'- Export ADD {PN["F"]} per destination', f'- Export DELETE {PN["C"]} 9722D-10 0',
                   f'- GTOPAS ADD {PN["F"]} x 3', f'- GTOPAS DELETE {PN["C"]} 9722D10', '- GTOPAS rows are sent at the Period', '  Rollover (1-Jan)']),
        step('Cross Dock Part Master Screen (XD01)',
             ['- Tab Cross Dock Kanban Part Master', f'- Period 2027-01, Part No {PN["F"]},', f'  {PN["C"]}', '- Click [Search]'],
             ['- Check the grid and Last Calc'],
             [f'- {PN["F"]} {N1}: Min MAD {F["mad"]}, PCS/Case 6,', '  Max 10, Total PCS/Day 60, "2 - Active"',
              f'- {PN["C"]} {N1}: Min MAD {C["mad"]}, PCS/Case 4,', '  Max 5, Total PCS/Day 20, "1 - Inactive"',
              f'- Last Calc = {RUN_DT}', '- Rows of 2027-01 are view only']),
        step('Cross Dock Part Master Screen (XD01)',
             ['- Tab Cross Dock Kanban Part Master', '- Period 2026-12, same parts, [Search]'],
             ['- Check the Current period'],
             [f'- {PN["F"]} "0 - Candidate", {PN["C"]}', '  "2 - Active": not changed until', '  the Period Rollover']),
        step('Cross Dock Part Master Screen (XD01)',
             ['- Tab Export Customer Cross Dock Master', f'- Calculation Period 01-2027, Part No', f'  {PN["F"]}, {PN["C"]}', '- Click [Search], expand the part'],
             ['- Check the parent row and the', '  destination rows'],
             [f'- {PN["F"]}: PCS/Case 6, Max Case/Day 10,', '  Allocated 10, Total PCS/Day 60, 100%,', '  "0 - No Sync"']
             + [f'- {d} {DEST[d][1]}:' + f'\n  ** {N1} Case/Day {c}, Pcs/Day {pcs_day("F", c)}, {pct[d]}%' for d, c in fa.items()]
             + [f'- {PN["C"]}: not listed (no destination', '  in 202701)', '- Edit / Delete not offered (Next period)']),
    ]
    # the skill wraps by line; split the two-line destination entries
    last = steps[-1]['expected']
    steps[-1]['expected'] = [x for e in last for x in e.split('\n')]

    res_row = lambda k: [N1, PN[k], RANGE[0], RANGE[-1], 6, float(R[k]['total']), float(R[k]['avg']), R[k]['mad'],
                         str(DAD_PART[k]['status']), R[k]['new']]
    return {'no': '1.9',
        'preparation': ['Actual demand synched by XD04 (TB_R_ACTUAL_DEMAND_SUMMARY), range 6 months',
                        f'Candidate part {PN["F"]} and Active part {PN["C"]} in period {N}',
                        f'Run on day D of December ({RUN_DT}): Next period {N1}'],
        'steps': steps,
        'data': [
            block('Actual demand in DB NSP', 'TB_R_ACTUAL_DEMAND_SUMMARY', ADS_COLS,
                  [[d[:5], d[5:], t, m, PN[k], v, '2026-12-26 22:00'] for k, d, t, m, v in DAD_DEMAND],
                  note=f'Range {rng}: the 202605 row is not used; part {PN["F"]} has no row in 202608 (counts 0).'),
            block('Data part in DB NSP (Current period)', 'TB_M_PART_CANDIDATE', PARTC_COLS,
                  [prow('F', N, 0, 0, 'SCREEN'), prow('C', N, 2, 2, 'SCREEN', '2026-11-27')]),
            block('Destination mapping in DB NSP (Current period)', 'TB_M_PART_CANDIDATE_DEST', DEST_COLS,
                  dests('C', N, 4, 5, {'9722D10': 5})),
            block('Sent rows of the Current period', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS,
                  [exp('C', N, '9722D10', 'ADD', 5, st=1, dt=SYNC_T1)]),
            block('Destination master', 'TB_M_H0125_DESTINATION', DMST_COLS, dmst('9722D10', '9811110', '9655510')),
            block('Expected after XD05', 'TB_R_PART_MAD_RESULT', RES_COLS, [res_row('F'), res_row('C')],
                  note='Named TB_R_PART_DAD_RESULT in UISS XD05; final ERD name used here.'),
            block('Expected after XD05', 'TB_M_PART_CANDIDATE', PARTC_COLS,
                  [prow('F', N1, 2, 0, 'CALC', RUN_DT), prow('C', N1, 1, 0, 'CALC', RUN_DT)]),
            block('Expected after XD05', 'TB_M_PART_CANDIDATE_DEST', DEST_COLS, dest_new,
                  note='PERCENTAGE = Pcs/Day / Total PCS/Day, rounded up (screen rule). UISS XD05 says share of MAD: to confirm.'),
            block('Expected after XD05', 'TB_H_PART_CANDIDATE', HIST_COLS,
                  [[PN['F'], N1, 'CALC', 'BATCH', '', 'PART_STATUS', '0', '2', f"Average MAD {F['avg']:.2f} vs Min MAD {F['mad']}"],
                   [PN['C'], N1, 'CALC', 'BATCH', '', 'PART_STATUS', '2', '1', f"Average MAD {C['avg']:.2f} vs Min MAD {C['mad']}"]]
                  + [[PN['F'], N1, 'MAPPING', 'BATCH', d, 'CASE_DAY', '', str(c), ''] for d, c in fa.items()]
                  + [[PN['C'], N1, 'MAPPING', 'BATCH', '9722D10', 'CASE_DAY', '5', '', '']]),
            block('Expected after XD05', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS,
                  [kan('F', N1, 'ADD', 2, 6, 10, 4, src='BATCH'), kan('C', N1, 'ADD', 1, 4, 5, 3, src='BATCH')]),
            block('Expected after XD05', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS,
                  [exp('F', N1, d, 'ADD', c, src='BATCH') for d, c in fa.items()] + [exp('C', N1, '9722D10', 'DELETE', 0, src='BATCH')]),
            block('Expected after XD05', 'TB_H_STG_GTOPAS', GTO_COLS,
                  [gto('F', N1, d, 'ADD', src='BATCH') for d in fa] + [gto('C', N1, '9722D10', 'DELETE', src='BATCH')]),
        ]}


# ---------- scenarios ----------
def scripts():
    S = []

    # 1.1 Upload new part as Candidate
    S.append({'no': '1.1', 'preparation': ['Destination master in DB NSP (TB_M_H0125_DESTINATION)', 'Part not yet in TB_M_PART_CANDIDATE',
                                         f'Upload file Part Master, Period {N1}'],
        'steps': [
            sec('Data Preparation'),
            chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE'], where('A', N1), ['- Check the part does not exist'], ['- Data not exist']),
            chk_table('Data file Upload', ['XD02_Part_Master_Upload.xlsx'], [f'PART NO = {PN["A"]}', f'PERIOD = {N1}', 'PART STATUS = 0'],
                      ['- Check the content of the file'], ['- 1 row, Part Status 0 (Candidate)']),
            sec('Execution'),
            upload_step('Cross Dock Part Master Screen (XD01)', '[Upload] on tab Cross Dock Kanban Part Master', 'XD02_Part_Master_Upload.xlsx'),
            log_screen('upload (XD02)', ['- 1 "XD02 is started."', '- 7 "XD02 is ended with success"']),
            chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE'], where('A', N1), ['- Check the new row'],
                      ['- PART_STATUS = 0 (Candidate)', '- SYNC_STATUS = 0 (No Sync)', '- LAST_SOURCE = UPLOAD']),
            chk_table('Staging tables (DB NSP)', ['TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT', 'TB_H_STG_GTOPAS'],
                      [f"PART_NO / P_NO = '{PN['A']}'"], ['- Check rows of the part'], ['- Data not exist (Candidate is never sent)']),
            step('Cross Dock Part Master Screen (XD01)', [f'- Search Period {N1}, Part No {PN["A"]}'], ['- Check the part list'],
                 ['- Part shown with Part Status Candidate', '- Sync Status No Sync']),
        ],
        'data': [
            block('File upload Part Master', 'XD02_Part_Master_Upload.xlsx',
                  ['PART NO', 'PERIOD', 'MIN MAD', 'PCS/CASE', 'MAX CASE/DAY', 'PART STATUS'], [[PN['A'], N1, 100, 8, 20, '0']]),
            block('Data in DB NSP, expected after upload', 'TB_M_PART_CANDIDATE', PART_COLS, [part('A', N1, 0, 0, 8, 20, src='UPLOAD')]),
        ]})

    # 1.2 Activate and first send
    alloc = {'9722D10': 12, '9811110': 8}
    S.append({'no': '1.2', 'preparation': ['Candidate part with destination mapping in DB NSP', 'Destination master in DB NSP',
                                         'RPA parent flow CDX_SYNC_PARENT ready', 'Part not yet in AP POLE and GTOPAS'],
        'steps': [
            sec('Data Preparation'),
            chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE', 'TB_M_PART_CANDIDATE_DEST'], where('B'),
                      ['- Check the part and its destinations'], ['- PART_STATUS = 0 (Candidate)', '- 2 destinations: 9722D10, 9811110']),
            chk_table('Staging tables (DB NSP)', ['TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT', 'TB_H_STG_GTOPAS'],
                      [f"PART_NO / P_NO = '{PN['B']}'"], ['- Check rows of the part'], ['- Data not exist (first send)']),
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', [f'- Search Period {N}, Part No {PN["B"]}', '- Click [Edit]',
                                                         '- Change Part Status to Active', '- Click [Save]'],
                 ['- Check the information message'], [f'- "{PN["B"]} updated successfully."']),
            stg_check('B', N, ['- Kanban: 1 row ADD, OPERATION_TYPE 4', '- Export: 2 rows ADD', '- GTOPAS: 2 rows ADD']),
            sync_click('B'),
            rpa_gtopas([f'{PN["B"]} 9722D10 added', f'{PN["B"]} 9811110 added']),
            rpa_appole(['File 2 KANBAN: ADD Shipping Box Qty 8, Max 20', 'File 3 EXPORT_POST: ADD 9722D-10 12, ADD 98111-10 8']),
            mail('SUCCESS'),
            appole_screen('B', ['Kanban: Shipping Box Qty 8, Max Shipping Box Qty 20', 'Export: 9722D-10 = 12, 98111-10 = 8']),
        ],
        'data': [
            block('Data part in DB NSP', 'TB_M_PART_CANDIDATE', PART_COLS, [part('B', N, 0, 0, 8, 20)]),
            block('Destination mapping in DB NSP', 'TB_M_PART_CANDIDATE_DEST', DEST_COLS, dests('B', N, 8, 20, alloc)),
            block('Destination master in DB NSP', 'TB_M_H0125_DESTINATION', DMST_COLS, dmst('9722D10', '9811110')),
            block('Expected after [Save]', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS, [kan('B', N, 'ADD', 2, 8, 20, 4)]),
            block('Expected after [Save]', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, [exp('B', N, d, 'ADD', c) for d, c in alloc.items()]),
            block('Expected after [Save]', 'TB_H_STG_GTOPAS', GTO_COLS, [gto('B', N, d, 'ADD') for d in alloc]),
        ]})

    # 1.3 Max lower
    sent = {'9722D10': 10, '9811110': 10}
    base_c = [
        block('Data part in DB NSP', 'TB_M_PART_CANDIDATE', PART_COLS, [part('C', N, 2, 2, 8, 20)]),
        block('Destination mapping in DB NSP', 'TB_M_PART_CANDIDATE_DEST', DEST_COLS, dests('C', N, 8, 20, sent)),
        block('Sent rows (last Sync)', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS, [kan('C', N, 'ADD', 2, 8, 20, 4, st=1, dt=SYNC_T1)]),
        block('Sent rows (last Sync)', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, [exp('C', N, d, 'ADD', c, st=1, dt=SYNC_T1) for d, c in sent.items()]),
    ]
    prep_c = [sec('Data Preparation'),
              chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE', 'TB_M_PART_CANDIDATE_DEST'], where('C'),
                        ['- Check the part and its destinations'], ['- Active, Max Case/Day 20', '- 9722D10 = 10, 9811110 = 10']),
              chk_table('Staging tables (DB NSP)', ['TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT'], where('C'),
                        ['- Check the sent rows'], ['- Kanban ADD and Export ADD with SYNC_STATUS 1'])]
    S.append({'no': '1.3', 'preparation': ['Active part already sent to AP POLE (sent staging rows)', 'Destination mapping 10 + 10, Max 20'],
        'steps': prep_c + [
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', ['- Tab Export Customer Cross Dock Master', '- Edit 9722D10 Case/Day 10 -> 8, [Save]',
                                                         '- Edit 9811110 Case/Day 10 -> 8, [Save]', '- Tab Kanban: edit Max Case/Day 20 -> 16, [Save]'],
                 ['- Check the information messages'], ['- "... update successfully" for each save']),
            stg_check('C', N, ['- Kanban: 1 row EDIT, Max 16, OPERATION_TYPE 1', '- Export: 9722D10 EDIT 8, 9811110 EDIT 8', '- GTOPAS: no row'],
                      tables=('TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT')),
            sync_click('C'),
            rpa_appole(['File 1 EXPORT_PRE: EDIT 9722D-10 8, EDIT 98111-10 8', 'File 2 KANBAN: EDIT Max 16', 'No file 3'],
                       ['- EXPORT_PRE is uploaded before KANBAN']),
            mail('SUCCESS', 'Scenario 2: XD07 only (no GTOPAS row)'),
            appole_screen('C', ['Max Shipping Box Qty 16', 'Export: 9722D-10 = 8, 98111-10 = 8']),
        ],
        'data': base_c + [
            block('Expected after the saves', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS, [kan('C', N, 'ADD', 2, 8, 20, 4, st=1, dt=SYNC_T1), kan('C', N, 'EDIT', 2, 8, 16, 1)]),
            block('Expected after the saves', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS,
                  [exp('C', N, d, 'ADD', c, st=1, dt=SYNC_T1) for d, c in sent.items()] + [exp('C', N, d, 'EDIT', 8) for d in sent]),
        ]})

    # 1.4 Max higher
    low = {'9722D10': 8, '9811110': 8}
    S.append({'no': '1.4', 'preparation': ['Active part sent with Max 16 and destinations 8 + 8'],
        'steps': [
            sec('Data Preparation'),
            chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE', 'TB_M_PART_CANDIDATE_DEST'], where('C'),
                      ['- Check the part and its destinations'], ['- Active, Max Case/Day 16', '- 9722D10 = 8, 9811110 = 8']),
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', ['- Tab Kanban: edit Max Case/Day 16 -> 20, [Save]', '- Tab Export: edit 9722D10 8 -> 10, [Save]',
                                                         '- Edit 9811110 8 -> 10, [Save]'],
                 ['- Check the information messages'], ['- "... updated successfully" for each save']),
            stg_check('C', N, ['- Kanban: 1 row EDIT, Max 20, OPERATION_TYPE 2', '- Export: 9722D10 EDIT 10, 9811110 EDIT 10'],
                      tables=('TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT')),
            sync_click('C'),
            rpa_appole(['File 2 KANBAN: EDIT Max 20', 'File 3 EXPORT_POST: EDIT 9722D-10 10, EDIT 98111-10 10'],
                       ['- KANBAN is uploaded before EXPORT_POST']),
            mail('SUCCESS'),
            appole_screen('C', ['Max Shipping Box Qty 20', 'Export: 9722D-10 = 10, 98111-10 = 10']),
        ],
        'data': [
            block('Data part in DB NSP', 'TB_M_PART_CANDIDATE', PART_COLS, [part('C', N, 2, 2, 8, 16)]),
            block('Destination mapping in DB NSP', 'TB_M_PART_CANDIDATE_DEST', DEST_COLS, dests('C', N, 8, 16, low)),
            block('Expected after the saves', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS, [kan('C', N, 'EDIT', 2, 8, 20, 2)]),
            block('Expected after the saves', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, [exp('C', N, d, 'EDIT', 10) for d in low]),
        ]})

    # helper data for part D (destination scenarios)
    d_prep = lambda alloc: [
        block('Data part in DB NSP', 'TB_M_PART_CANDIDATE', PART_COLS, [part('D', N, 2, 2, 4, 20)]),
        block('Destination mapping in DB NSP', 'TB_M_PART_CANDIDATE_DEST', DEST_COLS, dests('D', N, 4, 20, alloc)),
        block('Destination master in DB NSP', 'TB_M_H0125_DESTINATION', DMST_COLS, dmst('9722D10', '9811110', '9655510')),
        block('Sent rows (last Sync)', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS, [kan('D', N, 'ADD', 2, 4, 20, 4, st=1, dt=SYNC_T1)]),
    ]
    d_check = lambda txt: [sec('Data Preparation'),
                           chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE', 'TB_M_PART_CANDIDATE_DEST'], where('D'),
                                     ['- Check the part and its destinations'], ['- Active, Max Case/Day 20', f'- {txt}'])]

    # 1.5 Add destination by mapping upload
    S.append({'no': '1.5', 'preparation': ['Active part sent to AP POLE and GTOPAS', 'THAILAND (9655510) in Destination Master',
                                         'Mapping upload file'],
        'steps': d_check('9722D10 = 10') + [
            chk_table('Data file Upload', ['XD03_Destination_Mapping.xlsx'], [f'PART NO = {PN["D"]}'], ['- Check the content of the file'],
                      ['- 9722D10 = 8, 9655510 = 2, ORDER_TYPE **']),
            sec('Execution'),
            upload_step('Cross Dock Part Master Screen (XD01)', '[Upload] on tab Export Customer Cross Dock Master', 'XD03_Destination_Mapping.xlsx'),
            log_screen('upload (XD03)', ['- 1 "XD03 is started."', '- 7 "XD03 is ended with success"']),
            chk_table('Destination mapping in DB NSP', ['TB_M_PART_CANDIDATE_DEST'], where('D'), ['- Check the mapping'],
                      ['- 9722D10 CASE_DAY 8, PCS_DAY 32', '- 9655510 CASE_DAY 2, PCS_DAY 8']),
            stg_check('D', N, ['- Kanban: header EDIT, OPERATION_TYPE 5 (not uploaded)', '- Export: 9722D10 EDIT 8, 9655510 ADD 2 (SOURCE BATCH)',
                               '- GTOPAS: 9655510 ADD']),
            sync_click('D'),
            rpa_gtopas([f'{PN["D"]} 9655510 added']),
            rpa_appole(['No file 1 and no file 2 (header type 5 is not uploaded)', 'File 3 EXPORT_POST: EDIT 9722D-10 8, then ADD 96555-10 2']),
            mail('SUCCESS'),
            appole_screen('D', ['Kanban unchanged (Max 20)', 'Export: 9722D-10 = 8, 96555-10 = 2']),
        ],
        'data': d_prep({'9722D10': 10}) + [
            block('Sent rows (last Sync)', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, [exp('D', N, '9722D10', 'ADD', 10, st=1, dt=SYNC_T1)]),
            block('File upload Destination Mapping', 'XD03_Destination_Mapping.xlsx', ['PART NO', 'DEST CODE', 'CASE/DAY', 'ORDER_TYPE'],
                  [[PN['D'], '9722D10', 8, '**'], [PN['D'], '9655510', 2, '**']]),
            block('Expected after upload', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS,
                  [kan('D', N, 'ADD', 2, 4, 20, 4, st=1, dt=SYNC_T1), kan('D', N, 'EDIT', 2, 4, 20, 5, src='BATCH')]),
            block('Expected after upload', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS,
                  [exp('D', N, '9722D10', 'ADD', 10, st=1, dt=SYNC_T1), exp('D', N, '9722D10', 'EDIT', 8, src='BATCH'),
                   exp('D', N, '9655510', 'ADD', 2, src='BATCH')]),
            block('Expected after upload', 'TB_H_STG_GTOPAS', GTO_COLS, [gto('D', N, '9655510', 'ADD', src='BATCH')]),
        ]})

    # 1.6 Remove destination
    two = {'9722D10': 10, '9811110': 10}
    sent_d = [exp('D', N, d, 'ADD', c, st=1, dt=SYNC_T1) for d, c in two.items()]
    S.append({'no': '1.6', 'preparation': ['Active part sent with 9722D10 = 10 and 9811110 = 10'],
        'steps': d_check('9722D10 = 10, 9811110 = 10') + [
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', ['- Tab Export Customer Cross Dock Master', '- Select 9811110, click [Delete]'],
                 ['- Check the information message'], [f'- "{PN["D"]}, 9811110 and {N} delete successfully."']),
            stg_check('D', N, ['- Kanban: header EDIT, OPERATION_TYPE 5', '- Export: 9811110 DELETE, MAX_SHIPPING_BOX_PCS 0', '- GTOPAS: 9811110 DELETE']),
            sync_click('D'),
            rpa_gtopas([f'{PN["D"]} 9811110 deleted (MT = DEL)']),
            rpa_appole(['File 3 EXPORT_POST: DELETE 98111-10 0']),
            mail('SUCCESS'),
            appole_screen('D', ['Export: 9722D-10 = 10, 98111-10 removed']),
        ],
        'data': d_prep(two) + [
            block('Sent rows (last Sync)', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, sent_d),
            block('Expected after [Delete]', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, sent_d + [exp('D', N, '9811110', 'DELETE', 0)]),
            block('Expected after [Delete]', 'TB_H_STG_GTOPAS', GTO_COLS, [gto('D', N, '9811110', 'DELETE')]),
        ]})

    # 1.7 Move allocation
    mv = {'9722D10': 8, '9811110': 10}
    S.append({'no': '1.7', 'preparation': ['Active part sent with 9722D10 = 8 and 9811110 = 10, Max 20'],
        'steps': d_check('9722D10 = 8, 9811110 = 10') + [
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', ['- Tab Export Customer Cross Dock Master', '- Edit 9811110 10 -> 8, [Save]',
                                                         '- Edit 9722D10 8 -> 10, [Save]'],
                 ['- Check the information messages'], ['- "... update successfully" for each save']),
            stg_check('D', N, ['- Kanban: header EDIT, OPERATION_TYPE 5', '- Export: 9722D10 EDIT 10, 9811110 EDIT 8', '- GTOPAS: no row']),
            sync_click('D'),
            rpa_appole(['File 3 EXPORT_POST: EDIT rows ordered by DEST_CODE', '  9722D-10 10, then 98111-10 8'],
                       ['- AP POLE accepts the file (to confirm: the raised row', '  comes first and can pass the Max)']),
            mail('SUCCESS'),
            appole_screen('D', ['Export: 9722D-10 = 10, 98111-10 = 8']),
        ],
        'data': d_prep(mv) + [
            block('Sent rows (last Sync)', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, [exp('D', N, d, 'ADD', c, st=1, dt=SYNC_T1) for d, c in mv.items()]),
            block('Expected after the saves', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS,
                  [exp('D', N, d, 'ADD', c, st=1, dt=SYNC_T1) for d, c in mv.items()] + [exp('D', N, '9722D10', 'EDIT', 10), exp('D', N, '9811110', 'EDIT', 8)]),
        ]})

    # 1.8 Active to Inactive
    S.append({'no': '1.8', 'preparation': ['Active part sent with 9655510 = 10'],
        'steps': [sec('Data Preparation'),
                  chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE', 'TB_M_PART_CANDIDATE_DEST'], where('E'),
                            ['- Check the part and its destination'], ['- Active, Max Case/Day 10', '- 9655510 = 10']),
                  sec('Execution'),
                  step('Cross Dock Part Master Screen (XD01)', ['- Click [Edit] on the part', '- Change Part Status to Inactive', '- Click [Save]'],
                       ['- Check the information message'], [f'- "{PN["E"]} updated successfully."']),
                  stg_check('E', N, ['- Kanban: header EDIT, PART_STATUS 1, OPERATION_TYPE 5', '- Export: 9655510 DELETE 0', '- GTOPAS: 9655510 DELETE']),
                  sync_click('E'),
                  rpa_gtopas([f'{PN["E"]} 9655510 deleted']),
                  rpa_appole(['File 3 EXPORT_POST: DELETE 96555-10 0', 'No KANBAN file: the Kanban stays in AP POLE']),
                  mail('SUCCESS'),
                  appole_screen('E', ['Kanban still exists', 'Export 96555-10 removed'])],
        'data': [
            block('Data part in DB NSP', 'TB_M_PART_CANDIDATE', PART_COLS, [part('E', N, 2, 2, 8, 10)]),
            block('Destination mapping in DB NSP', 'TB_M_PART_CANDIDATE_DEST', DEST_COLS, dests('E', N, 8, 10, {'9655510': 10})),
            block('Sent rows (last Sync)', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS, [kan('E', N, 'ADD', 2, 8, 10, 4, st=1, dt=SYNC_T1)]),
            block('Expected after [Save]', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS,
                  [kan('E', N, 'ADD', 2, 8, 10, 4, st=1, dt=SYNC_T1), kan('E', N, 'EDIT', 1, 8, 10, 5)]),
            block('Expected after [Save]', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS,
                  [exp('E', N, '9655510', 'ADD', 10, st=1, dt=SYNC_T1), exp('E', N, '9655510', 'DELETE', 0)]),
            block('Expected after [Save]', 'TB_H_STG_GTOPAS', GTO_COLS, [gto('E', N, '9655510', 'DELETE')]),
        ]})

    # 1.9 DAD: calculation -> TB_M_PART_CANDIDATE / _DEST of the Next period -> Kanban and Export tabs
    S.append(dad_scenario())

    # 1.10 ASN
    oc_cols = ['CUSTOMER_CD', 'CUSTOMER_ORDER_NO', 'ORDER_DT', 'ORDER_TIME', 'DESTINATION_CD', 'DETAILED_ITEM_NO', 'SHIPPING_PART_NO',
               'SERIAL_NO', 'TOPAS_ORDER_TYPE', 'ORIGINAL_SHIPPING_QTY', 'ORDER_STATUS_QTY', 'ORDER_STATUS', 'UPD_STATUS']
    ins_cols = ['ORDER_DT', 'SHIPPING_PART_NO', 'SUPPLIER_CD', 'SUPPLIER_PLANT', 'ORDER_STATUS_QTY', 'SUB_SUPP_CD', 'SUB_SUPP_PLANT',
                'CASE', 'DELIVERY_DATE', 'SUB_ROUTE_CD', 'SUB_ROUTE_SEQ', 'SUBMIT_ASN_STS']
    S.append({'no': '1.10', 'preparation': ['Order control data from GTOPAS (TB_R_H0253_ORDER_CONTROL_PRE)', 'Supplier 5942 plant 1 with PO of the part'],
        'steps': [sec('Data Preparation'),
                  chk_table('Order control in DB NSP', ['TB_R_H0253_ORDER_CONTROL_PRE'], [f"SHIPPING_PART_NO = '{PN['F']}'"],
                            ['- Check the order lines'], ['- 2 lines: 9722D10 24 pcs, 9811110 12 pcs']),
                  sec('Execution'),
                  step('Order Control Information to NSP (XD08)', ['- Run the batch (scheduler)'], ['- Check TB_R_LOG_D of the run'],
                       ['- Batch ends with success']),
                  step('Mapping Customer Order and PO (XD09)', ['- Run the batch (scheduler)'], ['- Check TB_R_INSTRUCTION_H and _D'],
                       ['- Instruction rows of the part, PO_NO mapped', '- SUBMIT_ASN_STS = N']),
                  step('ASN Cross Dock Creation Screen (XD10)', ['- Search Supplier 5942-1, Delivery Date', '- Select the part, click [Create ASN]',
                                                                 '- Click [Submit] and confirm'],
                       ['- Check the pop up message'], ['- Submit success with ASN No', '- TB_R_INSTRUCTION_D: ASN_NO and CASE_NO filled']),
                  step('ASN Crossdock Inquiry Screen (XD15)', ['- Search by ASN No'], ['- Check the ASN and its cases'],
                       ['- Data exist in ASN Crossdock Inquiry', '- 6 cases (36 pcs, 6 pcs/case)'])],
        'data': [
            block('Order control in DB NSP', 'TB_R_H0253_ORDER_CONTROL_PRE', oc_cols,
                  [['9722D10', 'CO141010', '2026-12-14', '080000', '9722D10', '0001', PN['F'], '0000001', '3', 24, 24, '1', '1'],
                   ['9811110', 'CO141020', '2026-12-14', '080000', '9811110', '0001', PN['F'], '0000002', '3', 12, 12, '1', '1']]),
            block('Expected after XD09', 'TB_R_INSTRUCTION_H', ins_cols,
                  [['2026-12-14', PN['F'], '5942', '1', 36, '5942', '1', 6, '2026-12-16', 'SD02', '1', 'N']],
                  note='Values of the supplier and route are test data (to confirm with the ASN team).'),
        ]})

    # 1.11 - 1.14 invalid uploads
    def invalid(no, func, button, file, cols, row, log, check_tbl, conds):
        return {'no': no, 'preparation': [f'Upload file {file}'],
                'steps': [sec('Data Preparation'),
                          chk_table('Data file Upload', [file], [], ['- Check the content of the file'], ['- File holds the invalid value']),
                          sec('Execution'),
                          upload_step('Cross Dock Part Master Screen (XD01)', button, file),
                          log_screen(f'upload ({func})', [f'- {log}', f'- 8 "{func} is ended with error"']),
                          chk_table('Data in DB NSP', check_tbl, conds, ['- Check that nothing is saved'],
                                    ['- No new or changed row', '- No staging row'])],
                'data': [block('File upload', file, cols, [row])] if cols else []}
    up_cols = ['PART NO', 'PERIOD', 'MIN MAD', 'PCS/CASE', 'MAX CASE/DAY', 'PART STATUS']
    S.append(invalid('1.11', 'XD02', '[Upload] on tab Cross Dock Kanban Part Master', 'XD02_Part_Master_Upload.xls', up_cols,
                     [PN['A'], N1, 100, 8, 20, '0'], '3.b "Error found : Invalid file format. Only .xlsx files are allowed"',
                     ['TB_M_PART_CANDIDATE'], where('A', N1)))
    S.append(invalid('1.12', 'XD02', '[Upload] on tab Cross Dock Kanban Part Master', 'XD02_Part_Master_Not_Number.xlsx', up_cols,
                     [PN['A'], N1, 100, 8, 'abc', '0'], f'4.a "Error checking basic validation for Part No {PN["A"]}, MAX CASE/DAY must Int."',
                     ['TB_M_PART_CANDIDATE'], where('A', N1)))
    mp_cols = ['PART NO', 'DEST CODE', 'CASE/DAY', 'ORDER_TYPE']
    s13 = invalid('1.13', 'XD03', '[Upload] on tab Export Customer Cross Dock Master', 'XD03_Unknown_Destination.xlsx', mp_cols,
                  [PN['D'], '9999999', 2, '**'], f'5.b "Part No {PN["D"]} not exist in table Destination Master 9999999"',
                  ['TB_M_PART_CANDIDATE_DEST'], where('D'))
    s13['steps'].insert(1, chk_table('Destination master in DB NSP (XD13)', ['TB_M_H0125_DESTINATION'], ["DESTINATION_CD = '9999999'"],
                                     ['- Check the destination is not registered'], ['- Data not exist']))
    S.append(s13)
    S.append(invalid('1.14', 'XD03', '[Upload] on tab Export Customer Cross Dock Master', 'XD03_Unknown_Part.xlsx', mp_cols,
                     ['99999-0KZ99', '9722D10', 2, '**'], '5.a "Part No 99999-0KZ99 not exist in table Part Master Candidate"',
                     ['TB_M_PART_CANDIDATE_DEST'], ["PART_NO = '99999-0KZ99'"]))

    # 1.15 GTOPAS failed
    S.append({'no': '1.15', 'preparation': ['Active part sent with 9722D10 = 10', 'THAILAND (9655510) added on the screen, waiting for Sync',
                                          'A GTOPAS failure prepared with the RPA team (to confirm how)'],
        'steps': d_check('9722D10 = 10, 9655510 = 2 (not sent)') + [
            stg_check('D', N, ['- Export: 9655510 ADD 2', '- GTOPAS: 9655510 ADD']),
            sec('Execution'),
            sync_click('D'),
            step('RPA XD06 GTOPAS (CDX_XD06_GTOPAS)', ['- XD06 registers 9655510 on GTOPAS', '- GTOPAS answers with an error message'],
                 ['- Check the status of XD06'], ['- XD06 STATUS = FAILED, failed row listed', '- XD07 AP POLE is not started']),
            mail('FAILED', 'Failed GTOPAS row in the body, AP POLE not run'),
            step('Cross Dock Part Master Screen (XD01)', ['- Remove the cause of the failure', '- Click [Re-send last Sync]'],
                 ['- Check the run that is sent again'], [f'- Run = MAX(SYNC_DT) = the failed run']),
            rpa_gtopas([f'{PN["D"]} 9655510 added (a row already in GTOPAS counts as OK)']),
            rpa_appole(['File 3 EXPORT_POST: ADD 96555-10 2']),
            mail('SUCCESS'),
        ],
        'data': d_prep({'9722D10': 10, '9655510': 2}) + [
            block('Rows waiting for Sync', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, [exp('D', N, '9655510', 'ADD', 2)]),
            block('Rows waiting for Sync', 'TB_H_STG_GTOPAS', GTO_COLS, [gto('D', N, '9655510', 'ADD')]),
        ]})

    # 1.16 AP POLE rejects
    S.append({'no': '1.16', 'preparation': ['Active part sent with Max 20, destinations 10 + 10', 'An AP POLE rejection prepared (to confirm how)'],
        'steps': prep_c + [
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', ['- Edit 9722D10 and 9811110 10 -> 8', '- Edit Max Case/Day 20 -> 16'],
                 ['- Check the information messages'], ['- Saves succeed']),
            sync_click('C'),
            step('RPA XD07 AP POLE (CDX_XD07_APPOLE)', ['- Upload file 1 EXPORT_PRE on AP POLE'], ['- Check the AP POLE answer'],
                 ['- AP POLE rejects the file', '- XD07 STATUS = FAILED']),
            mail('FAILED', 'File name and row of the error in the body'),
            step('Cross Dock Part Master Screen (XD01)', ['- Remove the cause of the rejection', '- Click [Re-send last Sync]'],
                 ['- Check the run that is sent again'], ['- Same run (MAX(SYNC_DT)) is uploaded again']),
            rpa_appole(['File 1 EXPORT_PRE, then file 2 KANBAN']),
            mail('SUCCESS'),
        ],
        'data': base_c})

    # 1.17 Bot not started
    S.append({'no': '1.17', 'preparation': ['Active part with a change waiting for Sync', 'RPA machine stopped (Power Automate desktop off)'],
        'steps': prep_c + [
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', ['- Edit Max Case/Day 20 -> 22 (destinations unchanged)'],
                 ['- Check the information message'], [f'- "{PN["C"]} updated successfully."']),
            sync_click('C'),
            mail('Bot not started', 'No file is uploaded on AP POLE'),
            chk_table('Staging tables (DB NSP)', ['TB_H_STG_APPOLE_KANBAN'], where('C'), ['- Check the rows of the run'],
                      ['- SYNC_STATUS stays 1 with the same SYNC_DT']),
            step('Cross Dock Part Master Screen (XD01)', ['- Start the RPA machine', '- Click [Re-send last Sync]'],
                 ['- Check the run that is sent again'], ['- Same run (MAX(SYNC_DT))']),
            rpa_appole(['File 2 KANBAN: EDIT Max 22']),
            mail('SUCCESS'),
        ],
        'data': base_c})

    # 1.18 Edit twice before Sync
    S.append({'no': '1.18', 'preparation': ['Active part sent with 9722D10 = 5, 9811110 = 10, Max 20'],
        'steps': [sec('Data Preparation'),
                  chk_table('Destination mapping in DB NSP', ['TB_M_PART_CANDIDATE_DEST'], where('C'), ['- Check the mapping'], ['- 9722D10 = 5']),
                  sec('Execution'),
                  step('Cross Dock Part Master Screen (XD01)', ['- Edit 9722D10 Case/Day 5 -> 4, [Save]'], ['- Check TB_H_STG_APPOLE_EXPORT'],
                       ['- 1 row 9722D10 EDIT 4, SYNC_STATUS 0']),
                  step('Cross Dock Part Master Screen (XD01)', ['- Edit 9722D10 Case/Day 4 -> 6, [Save]'], ['- Check TB_H_STG_APPOLE_EXPORT'],
                       ['- Still 1 unsent row: 9722D10 EDIT 6', '- No second row for the key']),
                  sync_click('C'),
                  rpa_appole(['File 3 EXPORT_POST: EDIT 9722D-10 6 only']),
                  mail('SUCCESS'),
                  appole_screen('C', ['Export 9722D-10 = 6'])],
        'data': [
            block('Data part in DB NSP', 'TB_M_PART_CANDIDATE', PART_COLS, [part('C', N, 2, 2, 8, 20)]),
            block('Destination mapping in DB NSP', 'TB_M_PART_CANDIDATE_DEST', DEST_COLS, dests('C', N, 8, 20, {'9722D10': 5, '9811110': 10})),
            block('Expected before Sync', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS,
                  [exp('C', N, '9722D10', 'ADD', 5, st=1, dt=SYNC_T1), exp('C', N, '9722D10', 'EDIT', 6)]),
        ]})

    # 1.19 Back to the sent value
    S.append({'no': '1.19', 'preparation': ['Active part sent with 9722D10 = 10, 9811110 = 10'],
        'steps': prep_c + [
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', ['- Edit 9722D10 Case/Day 10 -> 8, [Save]'], ['- Check the staging rows'],
                 ['- Export 9722D10 EDIT 8, SYNC_STATUS 0', '- Kanban header EDIT, OPERATION_TYPE 5']),
            step('Cross Dock Part Master Screen (XD01)', ['- Edit 9722D10 Case/Day 8 -> 10, [Save]'], ['- Check the staging rows'],
                 ['- Export EDIT row is deleted (back to the sent value)', '- Kanban header EDIT stays (not uploaded)']),
            sync_click('C'),
            rpa_appole(['No file is uploaded for the part']),
            mail('SUCCESS', 'Nothing uploaded for the part'),
        ],
        'data': base_c})

    # 1.20 Add then remove before Sync
    S.append({'no': '1.20', 'preparation': ['Active part sent with 9722D10 = 10', 'THAILAND (9655510) in Destination Master'],
        'steps': d_check('9722D10 = 10') + [
            sec('Execution'),
            step('Cross Dock Part Master Screen (XD01)', ['- Tab Export: [Add] 9655510 Case/Day 2, [Save]'], ['- Check the staging rows'],
                 ['- Export 9655510 ADD 2', '- GTOPAS 9655510 ADD', '- Kanban header EDIT, OPERATION_TYPE 5']),
            step('Cross Dock Part Master Screen (XD01)', ['- Select 9655510, click [Delete]'], ['- Check the staging rows'],
                 ['- Export and GTOPAS ADD rows are deleted', '- Kanban header EDIT stays (not uploaded)']),
            sync_click('D'),
            step('RPA parent flow (CDX_SYNC_PARENT)', ['- Check the run'], ['- Check XD06 and XD07'],
                 ['- No GTOPAS row: XD06 is not started', '- No file is uploaded on AP POLE']),
        ],
        'data': d_prep({'9722D10': 10}) + [
            block('Sent rows (last Sync)', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, [exp('D', N, '9722D10', 'ADD', 10, st=1, dt=SYNC_T1)])]})

    # 1.21 Edit after Sync, then Re-send
    S.append({'no': '1.21', 'preparation': ['Active part with Max 16 and destinations 8 + 8 sent at the last Sync'],
        'steps': [sec('Data Preparation'),
                  chk_table('Staging tables (DB NSP)', ['TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT'], where('C'),
                            ['- Check the rows of the last run'], [f'- Kanban EDIT 16 and Export EDIT 8 + 8,', f'  SYNC_DT = {SYNC_T1}']),
                  sec('Execution'),
                  step('Cross Dock Part Master Screen (XD01)', ['- Edit 9722D10 Case/Day 8 -> 7, [Save]'], ['- Check TB_H_STG_APPOLE_EXPORT'],
                       ['- Row 9722D10 EDIT written again: 7,', '  SYNC_STATUS 0, SYNC_DT empty (left the last run)']),
                  step('Cross Dock Part Master Screen (XD01)', ['- Click [Re-send last Sync]'], ['- Check the rows of the run'],
                       [f'- Run {SYNC_T1}: Kanban EDIT 16 and 9811110 EDIT 8', '- 9722D10 is not in the run']),
                  rpa_appole(['File 1 EXPORT_PRE: EDIT 98111-10 8', 'File 2 KANBAN: EDIT Max 16']),
                  sync_click('C'),
                  rpa_appole(['File 3 EXPORT_POST: EDIT 9722D-10 7'])],
        'data': [
            block('Data part in DB NSP', 'TB_M_PART_CANDIDATE', PART_COLS, [part('C', N, 2, 1, 8, 16)]),
            block('Rows of the last run', 'TB_H_STG_APPOLE_KANBAN', KAN_COLS, [kan('C', N, 'EDIT', 2, 8, 16, 1, st=1, dt=SYNC_T1)]),
            block('Rows of the last run', 'TB_H_STG_APPOLE_EXPORT', EXP_COLS, [exp('C', N, d, 'EDIT', 8, st=1, dt=SYNC_T1) for d in low]),
        ]})

    # 1.22 Candidate change then Sync
    S.append({'no': '1.22', 'preparation': ['Candidate part in period N'],
        'steps': [sec('Data Preparation'),
                  chk_table('Data part in DB NSP', ['TB_M_PART_CANDIDATE'], where('A'), ['- Check the part'], ['- PART_STATUS = 0 (Candidate)']),
                  sec('Execution'),
                  step('Cross Dock Part Master Screen (XD01)', ['- Edit PCS/Case 8 -> 6, [Save]'], ['- Check the information message'],
                       [f'- "{PN["A"]} updated successfully."']),
                  chk_table('Staging tables (DB NSP)', ['TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT', 'TB_H_STG_GTOPAS'],
                            [f"PART_NO / P_NO = '{PN['A']}'"], ['- Check rows of the part'], ['- Data not exist']),
                  step('Cross Dock Part Master Screen (XD01)', ['- Click [Sync]'], ['- Check the part'],
                       ['- Part is not taken by Sync (Candidate)', '- Sync Status stays No Sync'])],
        'data': [block('Data part in DB NSP', 'TB_M_PART_CANDIDATE', PART_COLS, [part('A', N, 0, 0, 8, 20)])]})
    return S


def main():
    matrix = json.loads((HERE / 'crossdock_bct_spec.json').read_text(encoding='utf-8'))
    sc = scripts()
    assert len(sc) == len(matrix['scenarios']), (len(sc), len(matrix['scenarios']))
    for s, m in zip(sc, matrix['scenarios']):
        s['name'] = m['scenario']
        s['type'] = m['type']
    spec = {'project': 'Crossdock NSP', 'phase': 'ST', 'block': 'ST', 'document': 'BCT', 'author': 'FID) Rayhan',
            'created': '2026-12-15', 'version': '0.1', 'file_prefix': 'ST_BCT_Script_Crossdock', 'scripts': sc}
    OUT_JSON.write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding='utf-8')
    for old in OUT_DIR.glob('*.xlsx'):
        old.unlink()
    sys.exit(subprocess.call([sys.executable, str(SKILL), str(OUT_JSON), str(OUT_DIR)]))


if __name__ == '__main__':
    main()
