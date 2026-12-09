"""Convert the DR UISS of the user (deliverables/dr_uiss: XD01 screen, XD02 / XD03 upload) into Markdown for coding.

The DR UISS (7-Dec) replace the spec-based UISS of XD01-XD03: the web prototype (app/) follows them. Every visible
sheet is converted in workbook order: tables stay tables, the step texts (Operation Desc, Func Flow) keep their
indentation. Shapes (screen pictures, flow boxes) cannot be read: the web prototype shows the screens.
After the DR content the file gets the hand-written notes of prepare_code/dr_web_notes/XDnn.md: what the web
implements and where it differs from the DR.
The .xls is converted with LibreOffice (soffice) into a temporary folder.
Run: python3 prepare_code/build_md_dr.py (from the repository root; also run by prepare_code/build_md.py)."""
import datetime as dt
import glob
import os
import re
import subprocess
import tempfile
import warnings

import openpyxl
from openpyxl.utils import column_index_from_string as ci

warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DR = os.path.join(ROOT, 'deliverables', 'dr_uiss')
NOTES = os.path.join(HERE, 'dr_web_notes')
OUT = os.path.join(HERE, 'uiss')

# id -> (DR file name, md name, title, type)
DOCS = {
    'XD01': ('DR_XD01_UISS_Screen_CrossDockPartMaster_1.xls', 'XD01_Screen_CrossDockPartMaster.md', 'Cross Dock Part Master Screen', 'Screen'),
    'XD02': ('DR_XD02_UISS_Batch_CrossDockPartMasterUpload.xlsx', 'XD02_Batch_CrossDockPartMasterUpload.md', 'Cross Dock Part Master Upload Batch', 'Batch'),
    'XD03': ('DR_XD03_UISS_Batch_PartDestinationMappingUpload.xlsx', 'XD03_Batch_PartDestinationMappingUpload.md', 'Part and Destination Mapping Upload Batch', 'Batch'),
}
# sheets written as indented text (step descriptions); the others as tables
OUTLINE = {'Operation Desc', 'Func Flow'}
# sheets with a fixed header row: every data row is placed under the header columns
HEADER = {'Revision': (9, False), 'Item Desc': (7, True), 'Display Message': (7, False), 'Logging Message': (7, False)}
# sheets with panels side by side: split at these columns (left panel first)
SPLIT = {'Gen Desc': None, 'Data Map': 'AM'}


def text(v):
    if v is None:
        return ''
    if isinstance(v, dt.datetime):
        return v.strftime('%Y-%m-%d') if (v.hour, v.minute, v.second) == (0, 0, 0) else v.strftime('%Y-%m-%d %H:%M:%S')
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).replace('\r', '').strip()


def cell_md(v):
    return text(v).replace('|', '\\|').replace('\n', '<br>')


def md_table(header, rows):
    out = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    out += ['| ' + ' | '.join(r + [''] * (len(header) - len(r))) + ' |' for r in rows]
    return out


def sheet_rows(ws):
    """Non-empty rows as (row number, [(column, value)]), the title box of the TMAP header (rows 1-4) left out."""
    start = 5 if text(ws['B2'].value) == 'Phase' else 1
    rows = []
    for r in ws.iter_rows(min_row=start):
        cells = [(c.column, c.value) for c in r if text(c.value) != '']
        if cells:
            rows.append((r[0].row, cells))
    return rows


def split_col(ws, rows):
    """Left / right panel border of Gen Desc: the column of the '3.' or '4.' section number on the right."""
    if ws.title == 'Gen Desc':
        cols = [c for _, cells in rows for c, v in cells if c > 30 and re.fullmatch(r'[34]\.?', text(v))]
        return min(cols) if cols else None
    return ci(SPLIT[ws.title]) if SPLIT.get(ws.title) else None


NUM = re.compile(r'^(\d+|[a-z])(\.[a-z0-9]*)*\.?$')


def grid(rows):
    """Rows as text lines and tables. A row with one cell, or a section number with an upper-case title, is a text
    line; runs of rows with several cells are tables. A lone row above the next run (after empty rows) is that run's
    header; a run that starts with a number gets an empty header."""
    segs, run, last = [], [], None

    def end_run():
        if run:
            segs.append(('run', list(run)))
            run.clear()

    for n, cells in rows:
        if last is not None and n > last + 1:
            end_run()
        v0 = text(cells[0][1])
        if len(cells) == 1:
            end_run()
            segs.append(('line', cell_md(cells[0][1])))
        elif len(cells) == 2 and NUM.match(v0) and text(cells[1][1]).isupper():
            end_run()
            segs.append(('head', f'{v0.rstrip(".")}. {cell_md(cells[1][1])}'))
        else:
            run.append(cells)
        last = n
    end_run()
    out, i, hdr = [], 0, None  # hdr: a lone header row kept for the next runs with the same columns

    def drop_hdr():
        nonlocal hdr
        if hdr and not hdr[2]:
            out.append(' · '.join(hdr[1]) + '  ')
        hdr = None

    while i < len(segs):
        kind, val = segs[i]
        if kind == 'line':
            out.append(f'**{val}**  ' if re.match(r'^\\d+\\.\\s', val) or len(val) < 40 else val + '  ')
        elif kind == 'head':
            drop_hdr()
            out.extend(['', f'**{val}**', ''])
        else:
            lone_hdr = len(val) == 1 and not NUM.match(text(val[0][0][1]))
            if lone_hdr and i + 1 < len(segs) and segs[i + 1][0] == 'run':
                val = val + segs[i + 1][1]
                i += 1
            elif lone_hdr:
                drop_hdr()
                hdr = [[c for c, _ in val[0]], [cell_md(v) for _, v in val[0]], False]
                i += 1
                continue
            if len(val) == 1:
                out.append(' · '.join(cell_md(v) for _, v in val[0]) + '  ')
            else:
                cols = sorted({c for r in val for c, _ in r})
                body = [[cell_md(dict(r).get(c)) for c in cols] for r in val]
                if hdr and len(hdr[0]) == len(cols):
                    body = [hdr[1]] + body
                    hdr[2] = True
                elif NUM.match(text(val[0][0][1])):
                    body = [[' '] * len(cols)] + body
                out.extend([''] + md_table([h or ' ' for h in body[0]], body[1:]) + [''])
        i += 1
    drop_hdr()
    return out


def fixed(rows, hrow, two):
    """Table under the header row hrow (with the next row when it holds sub-headers); a row with one cell is a group row."""
    head = [r for r in rows if r[0] == hrow][0][1]
    sub = [r for r in rows if r[0] == hrow + 1] if two else []
    cols = [c for c, _ in head]
    names = [text(v) for _, v in head]
    if sub:
        for c, v in sub[0][1]:
            k = max(i for i, x in enumerate(cols) if x <= c)
            names[k] = (names[k] + ' / ' if names[k] else '') + text(v)
    before = [r for r in rows if r[0] < hrow]
    data = [r for r in rows if r[0] > hrow + (1 if sub else 0)]
    out = grid(before)
    body = []
    for _, cells in data:
        if len(cells) == 1 and cells[0][0] <= cols[1]:
            body.append([f'**{cell_md(cells[0][1])}**'] + [''] * (len(cols) - 1))
            continue
        row = [''] * len(cols)
        for c, v in cells:
            k = max([i for i, x in enumerate(cols) if x <= c] or [0])
            row[k] = (row[k] + '<br>' if row[k] else '') + cell_md(v)
        body.append(row)
    return out + [''] + md_table(names, body) + ['']


def outline(rows):
    """Step texts with their indentation. A number in the first column starts a step: '#### n. name', where the name is
    the text of the second column, continued on the next rows of that column (e.g. "Initial Mode -" + "Cross Dock ...")."""
    first = min(c for _, cells in rows for c, _ in cells)
    named = [cells[1][0] for _, cells in rows if len(cells) > 1 and cells[0][0] == first and re.fullmatch(r'\d+', text(cells[0][1]))]
    name_col = max(set(named), key=named.count) if named else None
    firsts = [cells[0][0] for _, cells in rows]
    base = min([c for c in set(firsts) if firsts.count(c) >= 3] or [first])
    out, head, block = [], None, []

    def flush():
        if head:
            out.extend([f'#### {head[0]}. {" - ".join(head[1])}'.rstrip(), ''])
        if block:
            cut = min(len(b) - len(b.lstrip(' ')) for b in block)
            out.extend(['```text'] + [b[cut:] for b in block] + ['```', ''])
        block.clear()

    for _, cells in rows:
        c0, v0 = cells[0]
        if c0 == first and re.fullmatch(r'\d+', text(v0)):
            flush()
            head = [text(v0), []]
            cells = cells[1:]
        if head and cells and cells[0][0] == name_col:
            head[1].append(text(cells[0][1]).rstrip(' -'))
            cells = cells[1:]
        if not cells:
            continue
        ind = cells[0][0] - (name_col + 1 if head and name_col else base)
        block.append(' ' * max(0, ind) + '  '.join(text(v).replace('\n', ' ') for _, v in cells))
    head_ = head
    flush()
    return out


def convert_sheet(ws):
    rows = sheet_rows(ws)
    if not rows:
        return []
    if ws.title in OUTLINE:
        return outline(rows)
    if ws.title in HEADER and any(r[0] == HEADER[ws.title][0] for r in rows):
        return fixed(rows, *HEADER[ws.title])
    sc = split_col(ws, rows)
    if sc:
        left = [(n, [x for x in cells if x[0] < sc]) for n, cells in rows]
        right = [(n, [x for x in cells if x[0] >= sc]) for n, cells in rows]
        return grid([r for r in left if r[1]]) + [''] + grid([r for r in right if r[1]])
    return grid(rows)


def load(path, tmp):
    if path.endswith('.xls'):
        subprocess.run(['soffice', '--headless', '--convert-to', 'xlsx', '--outdir', tmp, path], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        path = os.path.join(tmp, os.path.basename(path) + 'x')
    return openpyxl.load_workbook(path, data_only=True)


def convert(fid, tmp):
    src, md, title, kind = DOCS[fid]
    wb = load(os.path.join(DR, src), tmp)
    rev = wb['Revision']
    meta = {k: text(rev[c].value) for k, c in (('phase', 'H2'), ('project', 'AB2'), ('block', 'O3'), ('function', 'AT3'),
                                                 ('version', 'CA2'), ('created', 'CA3'), ('by', 'CM3'))}
    out = [f'# {fid} – {title}', '',
           f'> Converted from the DR UISS `deliverables/dr_uiss/{src}` (edited by the user, 7-Dec). '
           'Do not edit by hand: change the DR workbook (or `prepare_code/dr_web_notes/` for the web notes) and run '
           '`python3 prepare_code/build_md_dr.py`. Pictures and flow boxes of the workbook are shapes and are not converted: '
           'see the web prototype (`app/`, menu Master > Cross Dock Part Master). The last section lists what the web '
           'implements and where it differs from the DR.', '',
           '> The spec-based UISS before the DR is kept in `prepare_code/uiss/before_dr/` (staging write rules in more detail).', '']
    out += md_table(['Phase', 'Project', 'Block', 'Function', 'Version', 'Created', 'By', 'Type'],
                    [[meta['phase'], meta['project'], meta['block'], meta['function'], meta['version'], meta['created'], meta['by'], kind]]) + ['']
    for ws in wb.worksheets:
        if ws.sheet_state != 'visible' or ws.title == 'Cover':
            continue
        body = convert_sheet(ws)
        if not body:
            continue
        out += [f'## {ws.title.strip()}', ''] + body + ['']
    note = os.path.join(NOTES, f'{fid}.md')
    if os.path.exists(note):
        out += ['', open(note, encoding='utf-8').read().strip(), '']
    txt = re.sub(r'\n{3,}', '\n\n', '\n'.join(out)).rstrip() + '\n'
    with open(os.path.join(OUT, md), 'w', encoding='utf-8') as fh:
        fh.write(txt)
    return md


def main():
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for fid in DOCS:
            print('written', convert(fid, tmp))


if __name__ == '__main__':
    main()
