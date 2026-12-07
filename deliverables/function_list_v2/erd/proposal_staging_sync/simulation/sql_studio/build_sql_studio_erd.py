"""SQL Studio of the web (menu Master > Staging Sync SQL), following the final ERD (erd/final, 2-Dec-2026) as decided on 7-Dec:
the three staging tables with the columns, types and PK of the ERD (PK = business key + ACTION, no STG_ID), the views the
robots read, the simulation data (studio_data.json from the same engine as the pages) and saved queries.
Writes ../Staging_SQL_Studio.html and app/public/simulations/staging-sql-studio.html.
Run: node gen_data.cjs && python3 build_sql_studio_erd.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, *['..'] * 6))
ERD = {t['name']: t for t in json.load(open(os.path.join(ROOT, 'deliverables', 'function_list_v2', 'erd', 'final', 'erd_final.json')))}
DATA = json.load(open(os.path.join(HERE, 'studio_data.json')))
OUT = os.path.join(HERE, '..', 'Staging_SQL_Studio.html')
DEST = {'JAPAN': '9722D10', 'KOREA': '9715310', 'TAIWAN': '9811110', 'USA': '9600110', 'THAILAND': '9655510'}
K, E, G = 'TB_H_STG_APPOLE_KANBAN', 'TB_H_STG_APPOLE_EXPORT', 'TB_H_STG_GTOPAS'


# ---------- tables of the final ERD ----------
def ddl(name):
    cols = ERD[name]['cols']
    body = [f'  {c:<34} {t}' for c, t, _ in cols]
    pk = [c for c, _, k in cols if 'PK' in k]
    body.append(f'  PRIMARY KEY ({", ".join(pk)})')
    return f'CREATE TABLE {name} (\n' + ',\n'.join(body) + '\n);'


VIEWS = f"""-- File 2 KANBAN (LLM9Q910): Kanban rows of a run, OPERATION_TYPE 1 to 4 (5 = header, not uploaded)
CREATE VIEW V_APPOLE_UPLOAD_KANBAN AS
SELECT k.SYNC_DT, 2 AS FILE_NO, k.PERIOD, k.PART_NO, k.ACTION, k.OPERATION_TYPE,
       substr(k.PERIOD, 5, 2) || '/' || substr(k.PERIOD, 1, 4) AS EFFECTIVE_MONTH_YEAR,
       k.OPERATOR_ID, k.PART_NAME, k.SHIPPING_BOX_QTY, k.MAX_SHIPPING_BOX_QTY, k.MAX_ALLOWANCE_QTY
FROM   {K} k
WHERE  k.SYNC_STATUS = '1' AND k.OPERATION_TYPE <> '5';

-- Files 1 EXPORT_PRE and 3 EXPORT_POST (LLM9Q880): Export rows of a run. The file comes from the Kanban row of the part in
-- the run; the value sent before is not kept (final ERD), so ROW_ORDER comes from ACTION: DELETE 1, EDIT 2, ADD 3
CREATE VIEW V_APPOLE_UPLOAD_EXPORT AS
SELECT e.SYNC_DT,
       CASE WHEN k.OPERATION_TYPE = '1' THEN 1 ELSE 3 END AS FILE_NO,
       CASE WHEN k.OPERATION_TYPE = '1' THEN 'EXPORT_PRE' ELSE 'EXPORT_POST' END AS FILE_NAME,
       CASE e.ACTION WHEN 'DELETE' THEN 1 WHEN 'EDIT' THEN 2 ELSE 3 END AS ROW_ORDER,
       e.PERIOD, e.PART_NO, e.DEST_CODE, e.ACTION,
       substr(e.PERIOD, 5, 2) || '/' || substr(e.PERIOD, 1, 4) AS EFFECTIVE_MONTH_YEAR,
       e.NSP_PART_NO, e.BUYER_PD, e.ORDER_TYPE, e.TRANSPORT_CODE, e.MAX_SHIPPING_BOX_PCS
FROM   {E} e
JOIN   {K} k ON k.SYNC_DT = e.SYNC_DT AND k.PERIOD = e.PERIOD AND k.PART_NO = e.PART_NO AND k.SYNC_STATUS = '1'
WHERE  e.SYNC_STATUS = '1';

-- GTOPAS screen WVJA5204 (XD06): GTOPAS rows of a run
CREATE VIEW V_GTOPAS_CROSSDOCK AS
SELECT g.SYNC_DT, g.PERIOD, g.P_NO, g.DESTINATION_CODE, g.ACTION, g.DEPOT_CODE, g.MAKER_CODE,
       g.DOMESTIC_OVERSEAS, g.TOPAS_ORDER_TYPE, g.ORDER_TRANSPORTATION_CODE
FROM   {G} g
WHERE  g.SYNC_STATUS = '1';"""
DDL = '\n\n'.join([ddl(K), ddl(E), ddl(G), VIEWS])

# ---------- data: rows of the simulation in the columns of the ERD ----------
q = lambda v: 'NULL' if v is None else str(v) if isinstance(v, (int, float)) else "'" + str(v).replace("'", "''") + "'"
sdt = lambda run: f'{run[:4]}-{run[4:6]}-{run[6:8]} {run[8:10]}:{run[10:12]}:{run[12:14]}' if run else None
bpd = lambda d: DEST[d][:5] + '-' + DEST[d][5:]


def insert(name, row):
    return f'INSERT INTO {name} ({", ".join(row)}) VALUES ({", ".join(q(v) for v in row.values())});'


ins = []
for r in DATA['K']:
    ins.append(insert(K, {'PART_NO': r['p'], 'PERIOD': r['per'], 'ACTION': r['act'], 'PART_STATUS': r['ps'][0], 'OPERATOR_ID': 'P6',
                          'PART_NAME': 'DUMMY PART ' + r['p'][-3:], 'SHIPPING_BOX_QTY': r['pcs'], 'MAX_SHIPPING_BOX_QTY': r['max'],
                          'MAX_ALLOWANCE_QTY': r['pcs'] * r['max'], 'OPERATION_TYPE': str(r['op']), 'SOURCE': r['src'], 'SYNC_STATUS': str(r['st']),
                          'SYNC_DT': sdt(r['run']), 'CREATED_BY': r['by'], 'CREATED_DT': r['dt'], 'CHANGED_BY': r.get('chb'), 'CHANGED_DT': r.get('chd')}))
for r in DATA['E']:
    ins.append(insert(E, {'PERIOD': r['per'], 'PART_NO': r['p'], 'DEST_CODE': DEST[r['d']], 'BUYER_PD': bpd(r['d']), 'ORDER_TYPE': r['ot'],
                          'ACTION': r['act'], 'NSP_PART_NO': r['p'].replace('-', ''), 'TRANSPORT_CODE': '2', 'MAX_SHIPPING_BOX_PCS': r['cd'],
                          'SOURCE': r['src'], 'SYNC_STATUS': str(r['st']), 'SYNC_DT': sdt(r['run']), 'CREATED_BY': r['by'], 'CREATED_DT': r['dt'],
                          'CHANGED_BY': r.get('chb'), 'CHANGED_DT': r.get('chd')}))
for r in DATA['G']:
    ins.append(insert(G, {'PERIOD': r['per'], 'P_NO': r['p'], 'DESTINATION_CODE': DEST[r['d']], 'ACTION': r['act'], 'DEPOT_CODE': '01',
                          'MAKER_CODE': 'A', 'DOMESTIC_OVERSEAS': '2', 'TOPAS_ORDER_TYPE': '3', 'ORDER_TRANSPORTATION_CODE': 2, 'SOURCE': r['src'],
                          'SYNC_STATUS': str(r['st']), 'SYNC_DT': sdt(r['run']), 'CREATED_BY': r['by'], 'CREATED_DT': r['dt'],
                          'CHANGED_BY': r.get('chb'), 'CHANGED_DT': r.get('chd'), 'TB_M_PART_CANDIDATE_DESTORDER_TYPE': r.get('ot')}))
SEED = '\n'.join(ins)
# OPERATION_TYPE badges from the rows still in the run (final ERD: a row written again later leaves its run)
left = lambda run: sorted({r['op'] for r in DATA['K'] if r['st'] == 1 and sdt(r['run']) == run['sdt']})
RUNS = [{'sdt': r['sdt'], 'label': r['label'] + ('' if left(r) == sorted(r['ots']) else ' · rows still in this run: OT ' + ', '.join(map(str, left(r)) or '-')),
         'ots': left(r), 'sc': r['sc'], 'g': r['g']} for r in DATA['RUNS']]
DEF_RUN = '2026-12-10 11:00:00'

# ---------- saved queries ({{RUN}} = the run picked on the page) ----------
OT_TXT = {1: 'Max down: the Export rows of the part go in EXPORT_PRE, before KANBAN', 2: 'Max up: KANBAN first, then EXPORT_POST',
          3: 'Max same (only Pcs/Case, or a new period with the same Max): KANBAN, then EXPORT_POST',
          4: 'Never sent: KANBAN first, then EXPORT_POST', 5: 'Destinations only: header row (ACTION KEEP), not in the KANBAN file; EXPORT_POST only'}
# example run per OPERATION_TYPE: the latest run that still has a sent Kanban row with that code (a row written again later leaves its run)
GET_RUN = {n: max(sdt(r['run']) for r in DATA['K'] if r['st'] == 1 and r['op'] == n) for n in range(1, 6)}


def get_sql(n):
    kan = f"""-- Kanban rows -> file 2 KANBAN (LLM9Q910){'; no row for 5 (header not uploaded)' if n == 5 else ''}
SELECT k.FILE_NO, k.EFFECTIVE_MONTH_YEAR, k.OPERATOR_ID, k.PART_NO, k.PART_NAME, k.SHIPPING_BOX_QTY, k.MAX_SHIPPING_BOX_QTY,
       k.OPERATION_TYPE, k.ACTION, k.PERIOD
FROM   V_APPOLE_UPLOAD_KANBAN k
WHERE  k.SYNC_DT = '{{{{RUN}}}}' AND k.OPERATION_TYPE = '{n}'
ORDER BY k.PERIOD, k.PART_NO;"""
    exp = f"""-- Export rows -> file {'1 EXPORT_PRE' if n == 1 else '3 EXPORT_POST'} (LLM9Q880); OPERATION_TYPE from the Kanban row of the part
SELECT e.FILE_NO, e.FILE_NAME, e.EFFECTIVE_MONTH_YEAR, e.NSP_PART_NO, e.BUYER_PD, e.ORDER_TYPE, e.TRANSPORT_CODE, e.MAX_SHIPPING_BOX_PCS,
       h.OPERATION_TYPE, e.ACTION, e.ROW_ORDER, e.PERIOD, e.PART_NO, e.DEST_CODE
FROM   V_APPOLE_UPLOAD_EXPORT e
JOIN   {K} h ON h.SYNC_DT = e.SYNC_DT AND h.PERIOD = e.PERIOD AND h.PART_NO = e.PART_NO AND h.SYNC_STATUS = '1'
WHERE  e.SYNC_DT = '{{{{RUN}}}}' AND h.OPERATION_TYPE = '{n}'
ORDER BY e.FILE_NO, e.PERIOD, e.PART_NO, e.ROW_ORDER, e.DEST_CODE;"""
    return f'-- OPERATION_TYPE {n}: {OT_TXT[n]}\n{kan}\n{exp}'


QUERIES = [
    ('Robot (read-only DB user)', 'Parent flow: scenario 1 or 2', 'More than 0 GTOPAS rows: scenario 1, XD06 first; 0: scenario 2, XD07 only.',
     "SELECT COUNT(*) AS GTOPAS_ROWS FROM V_GTOPAS_CROSSDOCK WHERE SYNC_DT = '{{RUN}}';"),
    ('Robot (read-only DB user)', 'XD06: GTOPAS rows of the run', 'One row per part + destination, ACTION ADD or DELETE on WVJA5204.',
     "SELECT ACTION, DEPOT_CODE, P_NO, DESTINATION_CODE, MAKER_CODE, DOMESTIC_OVERSEAS, TOPAS_ORDER_TYPE, ORDER_TRANSPORTATION_CODE\nFROM   V_GTOPAS_CROSSDOCK\nWHERE  SYNC_DT = '{{RUN}}'\nORDER BY P_NO, DESTINATION_CODE;"),
    ('Robot (read-only DB user)', 'XD07 file 1: EXPORT_PRE', 'Export rows of parts whose Max goes down (OPERATION_TYPE 1). ROW_ORDER from ACTION.',
     "SELECT * FROM V_APPOLE_UPLOAD_EXPORT\nWHERE  SYNC_DT = '{{RUN}}' AND FILE_NO = 1\nORDER BY PERIOD, PART_NO, ROW_ORDER, DEST_CODE;"),
    ('Robot (read-only DB user)', 'XD07 file 2: KANBAN', 'Kanban rows with OPERATION_TYPE 1 to 4.',
     "SELECT * FROM V_APPOLE_UPLOAD_KANBAN\nWHERE  SYNC_DT = '{{RUN}}'\nORDER BY PERIOD, PART_NO;"),
    ('Robot (read-only DB user)', 'XD07 file 3: EXPORT_POST', 'Every other Export row of the run.',
     "SELECT * FROM V_APPOLE_UPLOAD_EXPORT\nWHERE  SYNC_DT = '{{RUN}}' AND FILE_NO = 3\nORDER BY PERIOD, PART_NO, ROW_ORDER, DEST_CODE;"),
    ('Robot (read-only DB user)', 'XD07: the three files in upload order', 'Every row the robot uploads, file by file.',
     """SELECT FILE_NO, FILE_NAME, PART_NO, PERIOD, ACTION, ROW_ORDER, BUYER_PD, ORDER_TYPE, CAST(MAX_SHIPPING_BOX_PCS AS TEXT) AS VALUE_UPLOADED
FROM   V_APPOLE_UPLOAD_EXPORT WHERE SYNC_DT = '{{RUN}}'
UNION ALL
SELECT FILE_NO, 'KANBAN', PART_NO, PERIOD, ACTION, NULL, OPERATOR_ID, NULL, 'Pcs ' || SHIPPING_BOX_QTY || ' / Max ' || MAX_SHIPPING_BOX_QTY
FROM   V_APPOLE_UPLOAD_KANBAN WHERE SYNC_DT = '{{RUN}}'
ORDER BY FILE_NO, PERIOD, PART_NO, ROW_ORDER, BUYER_PD;"""),
    ('Robot (read-only DB user)', '[Re-send last Sync]: last run', 'NSP takes the last SYNC_DT and starts the parent flow with it again.',
     f"""SELECT MAX(SYNC_DT) AS LAST_RUN FROM (
  SELECT SYNC_DT FROM {K} WHERE SYNC_STATUS = '1'
  UNION ALL SELECT SYNC_DT FROM {E} WHERE SYNC_STATUS = '1'
  UNION ALL SELECT SYNC_DT FROM {G} WHERE SYNC_STATUS = '1') s;"""),
    ('Explain the run', 'Runs: what each [Sync] sent', 'Kanban rows per SYNC_DT with OPERATION_TYPE. A row written again after its run is no longer in that run (final ERD).',
     f"""SELECT k.SYNC_DT, GROUP_CONCAT(k.PART_NO || ' ' || k.PERIOD || ' ' || k.ACTION || ' = ' || k.OPERATION_TYPE, ', ') AS KANBAN_ROWS,
       (SELECT COUNT(*) FROM {E} e WHERE e.SYNC_DT = k.SYNC_DT) AS EXPORT_ROWS,
       (SELECT COUNT(*) FROM {G} g WHERE g.SYNC_DT = k.SYNC_DT) AS GTOPAS_ROWS
FROM {K} k WHERE k.SYNC_STATUS = '1' GROUP BY k.SYNC_DT ORDER BY k.SYNC_DT;"""),
    ('Explain the run', 'Kanban rows of the run and the file of their Export rows', 'The Kanban row of a part (OPERATION_TYPE 1 to 5) decides the file of its Export rows.',
     f"""SELECT k.PERIOD, k.PART_NO, k.ACTION, k.OPERATION_TYPE,
       CASE k.OPERATION_TYPE WHEN '1' THEN 'EXPORT_PRE -> KANBAN' WHEN '5' THEN 'EXPORT_POST only (header not uploaded)' ELSE 'KANBAN -> EXPORT_POST' END AS UPLOAD_ORDER,
       (SELECT COUNT(*) FROM {E} e WHERE e.SYNC_DT = k.SYNC_DT AND e.PERIOD = k.PERIOD AND e.PART_NO = k.PART_NO) AS EXPORT_ROWS
FROM   {K} k WHERE k.SYNC_STATUS = '1' AND k.SYNC_DT = '{{{{RUN}}}}' ORDER BY k.PERIOD, k.PART_NO;"""),
] + [('OPERATION_TYPE examples', f'OPERATION_TYPE {n}', OT_TXT[n],
      f"SELECT SYNC_DT, PERIOD, PART_NO, ACTION, SHIPPING_BOX_QTY, MAX_SHIPPING_BOX_QTY, OPERATION_TYPE, SYNC_STATUS\nFROM {K}\nWHERE OPERATION_TYPE = '{n}'\nORDER BY SYNC_DT, PERIOD, PART_NO;") for n in range(1, 6)] + [
    ('Checks', 'Rows waiting for the next [Sync]', 'SYNC_STATUS 0, SYNC_DT NULL.',
     f"""SELECT 'KANBAN' AS TBL, PERIOD, PART_NO AS PART, ACTION, 'Max ' || MAX_SHIPPING_BOX_QTY || ', OT ' || OPERATION_TYPE AS VALUE, CHANGED_DT FROM {K} WHERE SYNC_STATUS = '0'
UNION ALL SELECT 'EXPORT', PERIOD, PART_NO, ACTION, BUYER_PD || ' ' || ORDER_TYPE || ' = ' || MAX_SHIPPING_BOX_PCS, CHANGED_DT FROM {E} WHERE SYNC_STATUS = '0'
UNION ALL SELECT 'GTOPAS', PERIOD, P_NO, ACTION, DESTINATION_CODE, CHANGED_DT FROM {G} WHERE SYNC_STATUS = '0';"""),
    ('Checks', 'One unsent row per key (expect no row)', 'The PK allows one row per ACTION; the rule keeps one unsent row per key.',
     f"""SELECT 'KANBAN' AS TBL, PERIOD, PART_NO AS KEY_VALUE, COUNT(*) AS UNSENT FROM {K} WHERE SYNC_STATUS = '0' GROUP BY PERIOD, PART_NO HAVING COUNT(*) > 1
UNION ALL SELECT 'EXPORT', PERIOD, PART_NO || ' ' || DEST_CODE || ' ' || ORDER_TYPE, COUNT(*) FROM {E} WHERE SYNC_STATUS = '0' GROUP BY PERIOD, PART_NO, DEST_CODE, ORDER_TYPE HAVING COUNT(*) > 1
UNION ALL SELECT 'GTOPAS', PERIOD, P_NO || ' ' || DESTINATION_CODE, COUNT(*) FROM {G} WHERE SYNC_STATUS = '0' GROUP BY PERIOD, P_NO, DESTINATION_CODE HAVING COUNT(*) > 1;"""),
    ('Checks', 'Export rows that left their run', 'Final ERD: a sent Kanban row written again later (same PK) is no longer in its old run, so the view finds no Kanban row for the Export rows of that run; a [Re-send last Sync] of that run would leave them out.',
     f"""SELECT e.PERIOD, e.PART_NO, e.DEST_CODE, e.ACTION, e.SYNC_DT FROM {E} e
WHERE  e.SYNC_STATUS = '1' AND NOT EXISTS (SELECT 1 FROM {K} k WHERE k.PART_NO = e.PART_NO AND k.PERIOD = e.PERIOD AND k.SYNC_DT = e.SYNC_DT);"""),
    ('Try a change', 'SP_STG_WRITE: a sent key changes again', 'Final ERD: the row of the PK is written again; the sent value is gone and the row waits for [Sync].',
     f"""-- DUMMY-002 TAIWAN (**) was sent with ACTION EDIT; a new Case/Day writes the same PK again
UPDATE {E}
   SET MAX_SHIPPING_BOX_PCS = 13, SYNC_STATUS = '0', SYNC_DT = NULL, CHANGED_BY = 'RSARI', CHANGED_DT = '2026-12-29 11:00:00'
 WHERE PERIOD = '202612' AND PART_NO = 'DUMMY-002' AND DEST_CODE = '{DEST['TAIWAN']}' AND ORDER_TYPE = '**' AND ACTION = 'EDIT';"""),
    ('Try a change', 'SP_STG_SYNC: click [Sync] now', 'Rows 0 -> 1 with one SYNC_DT; then pick the new run at the top.',
     f"""UPDATE {K} SET SYNC_STATUS = '1', SYNC_DT = '2026-12-30 11:00:00', CHANGED_BY = 'RSARI', CHANGED_DT = '2026-12-30 11:00:00'
 WHERE SYNC_STATUS = '0' AND PERIOD IN ('202612', '202701');
UPDATE {E} SET SYNC_STATUS = '1', SYNC_DT = '2026-12-30 11:00:00', CHANGED_BY = 'RSARI', CHANGED_DT = '2026-12-30 11:00:00'
 WHERE SYNC_STATUS = '0' AND PERIOD IN ('202612', '202701');
UPDATE {G} SET SYNC_STATUS = '1', SYNC_DT = '2026-12-30 11:00:00', CHANGED_BY = 'RSARI', CHANGED_DT = '2026-12-30 11:00:00'
 WHERE SYNC_STATUS = '0' AND PERIOD = '202612';   -- GTOPAS: Current only"""),
    ('Tables', K, 'All rows.', f'SELECT * FROM {K} ORDER BY PERIOD, PART_NO, ACTION;'),
    ('Tables', E, 'All rows.', f'SELECT * FROM {E} ORDER BY PERIOD, PART_NO, DEST_CODE, ORDER_TYPE, ACTION;'),
    ('Tables', G, 'All rows.', f'SELECT * FROM {G} ORDER BY PERIOD, P_NO, DESTINATION_CODE, ACTION;'),
]
QUERIES = [dict(g=g, t=t, d=d, sql=s.replace('{{{{RUN}}}}', '{{RUN}}')) for g, t, d, s in QUERIES]
QUERIES += [dict(g='Get data per OPERATION_TYPE', t=f'Get OPERATION_TYPE {n}', run=GET_RUN[n], d=f'{OT_TXT[n]}. Example run {GET_RUN[n]}.',
                 sql=get_sql(n).replace('{{{{RUN}}}}', '{{RUN}}')) for n in range(1, 6)]

page = open(os.path.join(HERE, 'studio_page.html'), encoding='utf-8').read()
page = page.replace('<h1>Staging SQL Studio</h1>', '<h1>Staging SQL Studio</h1>\n    <p class="sub"><b>Final ERD (2-Dec):</b> tables, types and PK as in the ERD (PK = business key + ACTION, no STG_ID). A new change of a key writes the row of its PK again, also a sent row; ROW_ORDER in the view comes from ACTION.</p>', 1)
page = page.replace('The three staging tables and the two views of <code>crossdock_staging_sync.sql</code>', 'The three staging tables of the final ERD and the views the robots read')
page = page.replace('Same columns and view SQL as the T-SQL file. Changes for SQLite: STG_ID is INTEGER PRIMARY KEY instead of BIGINT IDENTITY, DATETIME2(0) is DATETIME, SUBSTRING / LEFT / + are substr / ||, no GO.',
                    'Columns, types and PK of the final ERD (2-Dec). Views written for SQLite (substr / ||).')
payload = json.dumps({'ddl': DDL, 'seed': SEED, 'runs': RUNS, 'defRun': DEF_RUN, 'queries': QUERIES}, ensure_ascii=False).replace('</', '<\\/')
page = page.replace('/*__DATA__*/null', payload)
open(OUT, 'w', encoding='utf-8').write(page)
web = os.path.join(ROOT, 'app', 'public', 'simulations', 'staging-sql-studio.html')
open(web, 'w', encoding='utf-8').write(page.replace('https://cdn.jsdelivr.net/npm/sql.js@1.10.2/dist/sql-asm.js', 'sql-asm.js'))
print('saved', os.path.relpath(OUT, HERE), 'and the web copy;', len(QUERIES), 'queries;', len(ins), 'rows')

# ---------- the same data for SQL Server Management Studio (T-SQL), final ERD ----------
# Tables and views: the batches of prepare_code/sql/crossdock_staging_sync.sql (build_staging_sql.py). Dates: the ERD type is
# date, so SYNC_DT / CREATED_DT / CHANGED_DT keep the day only (the runs of this data are on different days).
import re  # noqa: E402

SYNC_SQL = open(os.path.join(ROOT, 'prepare_code', 'sql', 'crossdock_staging_sync.sql'), encoding='utf-8').read().split('\nGO\n')
pick = lambda kw: [b[b.index(kw):].strip() for b in SYNC_SQL if kw in b]
day = lambda v: v[:10] if isinstance(v, str) and re.match(r'\d{4}-\d\d-\d\d \d\d:', v) else v
t_ins = []
for stmt in ins:
    t_ins.append(re.sub(r"'(\d{4}-\d\d-\d\d) \d\d:\d\d:\d\d'", r"'\1'", stmt))
UPLOAD = {1: '1 EXPORT_PRE -> 2 KANBAN', 2: '2 KANBAN -> 3 EXPORT_POST', 3: '2 KANBAN -> 3 EXPORT_POST', 4: '2 KANBAN -> 3 EXPORT_POST', 5: '3 EXPORT_POST only'}
HDR = lambda title, more: (['-- =====================================================================================================', f'-- {title}',
                            '-- Generated by deliverables/function_list_v2/erd/proposal_staging_sync/simulation/sql_studio/build_sql_studio_erd.py',
                            '-- Tables and views of the final ERD (2-Dec-2026, decision 7-Dec): PK = business key + ACTION, no STG_ID.'] + more +
                           ['-- =====================================================================================================', ''])
lines = HDR('Crossdock staging: simulation data for SQL Server Management Studio', [
    '-- Run it in an empty test database. It creates the staging tables and views of crossdock_staging_sync.sql, inserts the',
    '-- [Sync] runs of the simulation and the rows still waiting, then shows the queries of the robots. Same data as',
    '-- Staging_SQL_Studio.html (web menu Staging Sync SQL). Dummy parts and destinations.',
    '-- Test only: BUYER_PD is widened to VARCHAR(8) after the CREATE TABLE so that 9722D-10 fits (final ERD: varchar(2), to confirm).',
    '-- Runs (SYNC_DT, ERD type date):'] + [f"--   {r['sdt'][:10]}  OT {', '.join(map(str, r['ots'])) or '-'}  {r['label']}" for r in RUNS] + [
    '--   SYNC_STATUS 0 (SYNC_DT NULL): changes waiting for the next [Sync]'])
lines += ["IF OBJECT_ID('V_APPOLE_UPLOAD_EXPORT', 'V') IS NOT NULL DROP VIEW V_APPOLE_UPLOAD_EXPORT;",
          "IF OBJECT_ID('V_APPOLE_UPLOAD_KANBAN', 'V') IS NOT NULL DROP VIEW V_APPOLE_UPLOAD_KANBAN;",
          "IF OBJECT_ID('V_GTOPAS_CROSSDOCK', 'V') IS NOT NULL DROP VIEW V_GTOPAS_CROSSDOCK;",
          f"IF OBJECT_ID('{G}', 'U') IS NOT NULL DROP TABLE {G};",
          f"IF OBJECT_ID('{E}', 'U') IS NOT NULL DROP TABLE {E};",
          f"IF OBJECT_ID('{K}', 'U') IS NOT NULL DROP TABLE {K};", 'GO', '',
          '-- 1. Tables, indexes, views (as in crossdock_staging_sync.sql)']
for b in pick('CREATE TABLE') + pick('CREATE INDEX'):
    lines += [b, 'GO', '']
lines += [f'-- test only, see the header', f'ALTER TABLE {E} DROP CONSTRAINT PK_{E};',
          f'ALTER TABLE {E} ALTER COLUMN BUYER_PD VARCHAR(8) NOT NULL;',
          f'ALTER TABLE {E} ADD CONSTRAINT PK_{E} PRIMARY KEY (PERIOD, PART_NO, DEST_CODE, BUYER_PD, ORDER_TYPE, ACTION);', 'GO', '']
for b in pick('CREATE VIEW'):
    lines += [b, 'GO', '']
lines += ['-- 2. Data'] + t_ins + ['GO', '']
RUN_T = DEF_RUN[:10]
lines += ['-- 3. Queries. Change @SYNC_DT to look at another run.', f"DECLARE @SYNC_DT DATE = '{RUN_T}';", '',
          '-- Parent flow: > 0 = scenario 1 (XD06 then XD07), 0 = scenario 2 (XD07 only)',
          'SELECT COUNT(*) AS GTOPAS_ROWS FROM V_GTOPAS_CROSSDOCK WHERE SYNC_DT = @SYNC_DT;', '',
          '-- XD06 GTOPAS',
          'SELECT ACTION, DEPOT_CODE, P_NO, DESTINATION_CODE, MAKER_CODE, DOMESTIC_OVERSEAS, TOPAS_ORDER_TYPE, ORDER_TRANSPORTATION_CODE\nFROM V_GTOPAS_CROSSDOCK WHERE SYNC_DT = @SYNC_DT ORDER BY P_NO, DESTINATION_CODE;', '',
          '-- XD07 file 1 EXPORT_PRE, file 2 KANBAN, file 3 EXPORT_POST (a file without rows is not made)',
          'SELECT * FROM V_APPOLE_UPLOAD_EXPORT WHERE SYNC_DT = @SYNC_DT AND FILE_NO = 1 ORDER BY PERIOD, PART_NO, ROW_ORDER, DEST_CODE;',
          'SELECT * FROM V_APPOLE_UPLOAD_KANBAN WHERE SYNC_DT = @SYNC_DT ORDER BY PERIOD, PART_NO;',
          'SELECT * FROM V_APPOLE_UPLOAD_EXPORT WHERE SYNC_DT = @SYNC_DT AND FILE_NO = 3 ORDER BY PERIOD, PART_NO, ROW_ORDER, DEST_CODE;', '',
          '-- Kanban rows of the run: OPERATION_TYPE decides the file of the Export rows of the part',
          f"""SELECT k.PERIOD, k.PART_NO, k.ACTION, k.OPERATION_TYPE,
       CASE k.OPERATION_TYPE WHEN '1' THEN 'EXPORT_PRE -> KANBAN' WHEN '5' THEN 'EXPORT_POST only (header not uploaded)'
                             ELSE 'KANBAN -> EXPORT_POST' END AS UPLOAD_ORDER
FROM {K} k WHERE k.SYNC_STATUS = '1' AND k.SYNC_DT = @SYNC_DT ORDER BY k.PERIOD, k.PART_NO;""", '',
          '-- Every run: Kanban rows and their OPERATION_TYPE (SQL Server 2017 or later for STRING_AGG)',
          f"""SELECT k.SYNC_DT, STRING_AGG(CONCAT(k.PART_NO, ' ', k.PERIOD, ' ', k.ACTION, ' = ', k.OPERATION_TYPE), ', ') AS KANBAN_ROWS
FROM {K} k WHERE k.SYNC_STATUS = '1' GROUP BY k.SYNC_DT ORDER BY k.SYNC_DT;""", '',
          '-- Rows waiting for the next [Sync]',
          f"SELECT 'KANBAN' AS TBL, PERIOD, PART_NO AS PART, ACTION FROM {K} WHERE SYNC_STATUS = '0'\nUNION ALL SELECT 'EXPORT', PERIOD, PART_NO, ACTION FROM {E} WHERE SYNC_STATUS = '0'\nUNION ALL SELECT 'GTOPAS', PERIOD, P_NO, ACTION FROM {G} WHERE SYNC_STATUS = '0';", '',
          '-- Check: one unsent row per key (expect no row)',
          f"SELECT PERIOD, PART_NO, DEST_CODE, ORDER_TYPE, COUNT(*) AS UNSENT FROM {E} WHERE SYNC_STATUS = '0'\nGROUP BY PERIOD, PART_NO, DEST_CODE, ORDER_TYPE HAVING COUNT(*) > 1;", '',
          '-- Check: Export rows that left their run (the Kanban row of the part was written again after the run)',
          f"SELECT e.PERIOD, e.PART_NO, e.DEST_CODE, e.ACTION, e.SYNC_DT FROM {E} e\nWHERE e.SYNC_STATUS = '1' AND NOT EXISTS (SELECT 1 FROM {K} k WHERE k.PART_NO = e.PART_NO AND k.PERIOD = e.PERIOD AND k.SYNC_DT = e.SYNC_DT);", '',
          '-- [Re-send last Sync]',
          f"SELECT MAX(SYNC_DT) AS LAST_RUN FROM (SELECT SYNC_DT FROM {K} WHERE SYNC_STATUS = '1' UNION ALL SELECT SYNC_DT FROM {E} WHERE SYNC_STATUS = '1'\n  UNION ALL SELECT SYNC_DT FROM {G} WHERE SYNC_STATUS = '1') s;", 'GO', '']
TSQL_OUT = os.path.join(ROOT, 'prepare_code', 'sql', 'crossdock_staging_simulation.sql')
open(TSQL_OUT, 'w', encoding='utf-8').write('\n'.join(lines))

G_LINES = HDR('Crossdock staging: get queries of the robot XD07 per OPERATION_TYPE (SQL Server)', [
    '-- Read-only DB user. @SYNC_DT = SYNC_DT of the run, given by the parent flow. The robot itself reads the three files with',
    '-- FILE_NO (see crossdock_staging_sync.sql, section 5); these queries split the same rows per OPERATION_TYPE to check a run.',
    '-- EFFECTIVE_MONTH_YEAR (MM/YYYY): the robot splits it into Effective Month and Effective Year.',
    '-- Example runs: data of crossdock_staging_simulation.sql (a row written again after its run is no longer in that run).',
    '--   OPERATION_TYPE  example run   upload order'] + [f'--   {n}               {GET_RUN[n][:10]}    {UPLOAD[n]}' for n in range(1, 6)])
for n in range(1, 6):
    G_LINES += [f'-- ----- OPERATION_TYPE {n} -----', f"DECLARE @SYNC_DT DATE = '{GET_RUN[n][:10]}';",
                get_sql(n).replace("'{{RUN}}'", '@SYNC_DT'), 'GO', '']
GET_OUT = os.path.join(ROOT, 'prepare_code', 'sql', 'crossdock_staging_get_by_operation_type.sql')
open(GET_OUT, 'w', encoding='utf-8').write('\n'.join(G_LINES))
print('saved', os.path.relpath(TSQL_OUT, ROOT), 'and', os.path.relpath(GET_OUT, ROOT))
