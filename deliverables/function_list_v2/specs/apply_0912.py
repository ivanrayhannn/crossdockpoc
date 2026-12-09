"""9-Dec: the other functions follow the DR UISS of XD01 (deliverables/dr_uiss, 7-Dec) as the web implements it.
- XD01 has one calculation button, [Calc DAD] on the Cross Dock Kanban Part Master tab, enabled in every mode: it runs
  XD05 process 1 then process 2. No [Run calculation (Mapping)], no enable-after-3-retries rule. The tab shows Last Calc
  = MAX(CALC_DT) of TB_M_PART_CANDIDATE; the Export tab shows Last Sync, no calculation date.
- Tab names of the DR: Cross Dock Kanban Part Master, Export Customer Cross Dock Master.
- Codes of TB_M_SYSTEM: XDOCK_PART_STATUS 0 Candidate / 1 Inactive / 2 Active, XDOCK_SYNC_STATUS 0 No Sync / 1 Waiting /
  2 Success / 3 Failed (the table descriptions come from erd/final/erd_tables.py).
XD01-XD03 are not changed here: their Markdown comes from the DR (prepare_code/build_md_dr.py)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = '09-Dec-26'
NOTE = ('Follows the DR UISS of XD01 (7-Dec) as the web implements it: tab names Cross Dock Kanban Part Master / Export Customer '
        'Cross Dock Master; codes of TB_M_SYSTEM (XDOCK_PART_STATUS 0 Candidate, 1 Inactive, 2 Active; XDOCK_SYNC_STATUS 0 No Sync, '
        '1 Waiting, 2 Success, 3 Failed).')
NOTE_XD05 = (' One button [Calc DAD] on the Cross Dock Kanban Part Master tab runs process 1 then process 2, enabled in every mode '
             '([Run calculation (Mapping)] and the enable-after-3-retries rule removed); Last Calc = MAX(CALC_DT).')

# exact sentences first, then the names
TEXT = [
    ('[Run calculation (Kanban Crossdock Master)] on XD01 runs process 1 and then process 2; [Run calculation (Mapping)] on XD01 runs '
     'process 2 only. Each button is enabled only when its process and the 3 retries have failed.',
     '[Calc DAD] on the Cross Dock Kanban Part Master tab of XD01 runs process 1 and then process 2. One button, enabled in every screen '
     'mode (DR XD01); the Export Customer Cross Dock Master tab has no calculation button.'),
    ('One date per process in the Log; process 1 shown on the Kanban Crossdock Master tab, process 2 on the Export Crossdock Master tab.',
     'Last Calc on the Cross Dock Kanban Part Master tab = MAX(CALC_DT) of TB_M_PART_CANDIDATE (DR XD01 Item Desc). The Log keeps the '
     'END_DT of each process.'),
    ('or [Run calculation (Kanban Crossdock Master)] on XD01.', 'or [Calc DAD] on XD01.'),
    ('After the 3rd failed retry, [Run calculation (Kanban Crossdock Master)] is enabled on XD01. Exit.',
     'After the 3rd failed retry, the user runs it again with [Calc DAD] on XD01. Exit.'),
    ('or [Run calculation (Mapping)] on XD01 (process 2 only).', 'or after process 1 started by [Calc DAD] on XD01 (no button for process 2 only).'),
    ('After the 3rd failed retry, [Run calculation (Mapping)] is enabled on XD01.',
     'After the 3rd failed retry, the user runs both processes again with [Calc DAD] on XD01.'),
    ('After the 3rd failed retry, [Run calculation] is enabled on the Kanban Crossdock Master tab of XD01 (RUN_TYPE = MANUAL).',
     'After the 3rd failed retry, the user clicks [Calc DAD] on the Cross Dock Kanban Part Master tab of XD01 (RUN_TYPE = MANUAL). '
     'The button is enabled in every mode.'),
    ('The last success date (END_DT of the latest SUCCESS record in the Log) is shown on the Kanban Crossdock Master tab of XD01.',
     'Last Calc on the Cross Dock Kanban Part Master tab of XD01 shows MAX(CALC_DT) of TB_M_PART_CANDIDATE.'),
    ('After the 3rd failed retry, [Run calculation] is enabled on the Export Crossdock Master tab of XD01 (RUN_TYPE = MANUAL).',
     'After the 3rd failed retry, the user clicks [Calc DAD] on XD01: process 1 then process 2 (RUN_TYPE = MANUAL).'),
    ('The last success date (END_DT of the latest SUCCESS record in the Log) is shown on the Export Crossdock Master tab of XD01.',
     'The Export Customer Cross Dock Master tab shows Last Sync, not a calculation date (DR XD01).'),
    ('The manual [Run calculation] of the screen re-runs the Next period.', '[Calc DAD] of the screen re-runs the Next period.'),
    ('Manual run is enabled on Kanban Crossdock Master.', 'Run it again with [Calc DAD] on Cross Dock Kanban Part Master.'),
    ('Manual run is enabled on Export Crossdock Master.', 'Run it again with [Calc DAD] on Cross Dock Kanban Part Master.'),
    ('Enable [Run calculation] on Kanban Crossdock Master.', 'None: [Calc DAD] is always enabled.'),
    ('Enable [Run calculation] on Export Crossdock Master.', 'None: [Calc DAD] is always enabled.'),
    ('[Run calculation] enabled in Kanban Crossdock Master; last success date unchanged.', 'The user runs [Calc DAD] again; Last Calc unchanged.'),
    ('[Run calculation] enabled on Export Crossdock Master; last success date unchanged.', 'The user runs [Calc DAD] again; Last Calc unchanged.'),
    ('on Crossdock Master Setting', 'on the Export Customer Cross Dock Master tab of Cross Dock Part Master (XD01)'),
    ('XD01 [Run calculation]', 'XD01 [Calc DAD]'),
    ('Last success date', 'Last Calc'),
    ('[Run calculation]', '[Calc DAD]'),
    ('Kanban Crossdock Master', 'Cross Dock Kanban Part Master'),
    ('Export Crossdock Master', 'Export Customer Cross Dock Master'),
    ('(AP POLE Non Sync)', '(AP POLE: Sync Status 0 - No Sync)'),
    ('still Non Sync', 'still 0 - No Sync'),
]


def text(o):
    if isinstance(o, dict):
        return {k: text(v) for k, v in o.items()}
    if isinstance(o, list):
        return [text(v) for v in o]
    if isinstance(o, str):
        for a, b in TEXT:
            o = o.replace(a, b)
    return o


def bump(no):
    a, b = no.split('.')
    return f'{a}.{int(b) + 1}'


# XD01-XD03 (superseded by the DR): only the table descriptions, which prepare_code/tables.md merges
for fid in ('XD01', 'XD02', 'XD03'):
    path = os.path.join(HERE, f'{fid}_spec.json')
    s = json.load(open(path, encoding='utf-8'))
    s['tables'] = text(s.get('tables', []))
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(s, fh, ensure_ascii=False, indent=1)

for fid in ('XD04', 'XD05', 'XD06', 'XD07', 'XD08', 'XD09', 'XD10', 'XD11', 'XD13', 'XD15'):
    path = os.path.join(HERE, f'{fid}_spec.json')
    s = json.load(open(path, encoding='utf-8'))
    if any(r['date'] == D and r['description'].startswith('Follows the DR UISS of XD01') for r in s['revisions']):
        continue
    new = {k: (text(v) if k not in ('revisions', 'header') else v) for k, v in s.items()}
    if new == s and fid not in ('XD05', 'XD06', 'XD07'):  # XD05-XD07 also take the new table descriptions (erd_tables.py)
        continue
    last = next((r['revision'] for r in reversed(s['revisions']) if r.get('revision')), '0.0')
    new['revisions'].append({'revision': bump(last), 'author': 'FID Rayhan', 'date': D, 'reviewed_by': '',
                             'description': NOTE + (NOTE_XD05 if fid == 'XD05' else '')})
    new['header']['updated_date'] = D
    new['header']['updated_by'] = 'FID Rayhan'
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(new, fh, ensure_ascii=False, indent=1)
    print('updated', fid, bump(last))
