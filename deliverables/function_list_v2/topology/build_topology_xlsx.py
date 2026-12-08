"""System topology of the Crossdock Master sync in the Excel format of the team template (Topology_reference.xlsx).

Same layout as the template: header row with the zones (External Environment, Application Server, Others,
Database Server, Target System), zone lines, server / PC / cloud icons with a grey label (name, IP in red,
details) and blue connectors. Every shape is a native Excel shape: move, edit or copy it in Excel.
IP / URL values marked xx.xx.xx.xx are placeholders to fill.
Run: python3 deliverables/function_list_v2/topology/build_topology_xlsx.py
"""
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

OUT = Path(__file__).resolve().parent
ICONS = OUT / 'icons'
XLSX = OUT / 'Crossdock_Sync_Topology.xlsx'
EMU = 9525  # per pixel

# ------------------------------------------------------------------ sheet grid (pixels)
MARGIN = 20
ZONES = [('External Environment', 220), ('Application Server', 300), ('Others', 380), ('Database Server', 360), ('Target System', 380)]
ROW_PX, HEAD_PX, N_ROWS = 20, 28, 26  # rows 3.. are ROW_PX high; row 2 is the header

# ------------------------------------------------------------------ content (pixels from the top-left of the sheet)
PICS = {  # id: (icon file, x, y, w, h)
    'pc': ('pc_user.png', 60, 110, 115, 100),
    'nsp_app': ('app_server.jpeg', 262, 110, 72, 68),
    'pa': ('web_service.png', 578, 100, 86, 70),
    'bot': ('app_server.jpeg', 562, 300, 72, 68),
    'nsp_db': ('db_server.jpeg', 958, 170, 64, 80),
    'gtopas': ('app_server.jpeg', 1300, 255, 72, 68),
    'appole': ('app_server.jpeg', 1300, 420, 72, 68),
}
LABELS = {  # id: (x, y, w, h, title, [lines]); a line starting with '!' is red (IP / URL to fill)
    'pc': (40, 212, 155, 38, 'D/S Team PC', ['Browser']),
    'nsp_app': (338, 102, 192, 92, 'NSP WEB APP', ['!xx.xx.xx.xx', 'URL', 'XD01 Cross Dock Part Master', 'XD05 batch (Period Rollover)']),
    'pa': (668, 96, 244, 82, 'POWER AUTOMATE (Cloud)', ['Parent flow CDX_SYNC_PARENT', 'Notification e-mail']),
    'bot': (638, 296, 270, 92, 'RPA BOT PC', ['!xx.xx.xx.xx', 'Desktop flow XD06 CDX_XD06_GTOPAS', 'Desktop flow XD07 CDX_XD07_APPOLE']),
    'nsp_db': (1026, 166, 246, 92, 'NSP DB', ['!xx.xx.xx.xx', 'Master + 3 staging tables', 'SP_STG_SYNC / SP_STG_ROLLOVER', 'Views: read-only DB user']),
    'gtopas': (1376, 251, 250, 76, 'GTOPAS', ['!xx.xx.xx.xx', 'Crossdock Master WVJA5204']),
    'appole': (1376, 416, 250, 76, 'AP POLE', ['!ap-pole.toyota-asia.com/lm9', 'Upload LLM9Q910 / LLM9Q880']),
}
LINES = [  # (points, label, label box (x, y, w), dashed)
    ([(956, 230), (880, 230), (880, 296)], 'SQL read (views)', (884, 262, 110), False),
    ([(434, 194), (434, 212), (956, 212)], 'Save: SP_STG_WRITE / [Sync]: SP_STG_SYNC', (640, 196, 250), False),
    ([(990, 170), (990, 137), (912, 137)], 'SP calls RPA (SYNC_DT)', (930, 118, 160), False),
    ([(620, 170), (620, 300)], '1. XD06  2. XD07', (624, 236, 110), False),
    ([(908, 340), (1300, 340)], 'add / delete on screen', (1110, 322, 150), False),
    ([(800, 388), (800, 455), (1300, 455)], 'upload .xls (EXPORT_PRE, KANBAN, EXPORT_POST)', (960, 437, 300), False),
    ([(620, 100), (620, 62), (117, 62), (117, 110)], 'e-mail SUCCESS / FAILED', (300, 44, 170), True),
]
ARROW_LR = (182, 140, 78, 26)  # PC <-> NSP web app (browser)
NOTES = [(40, 520, 1200, 'IP / URL in red: to fill. [Sync] (D/S) runs SP_STG_SYNC and the Period Rollover (XD05, day 1) runs SP_STG_ROLLOVER; the SP calls the RPA parent flow. '
          'Nothing is written back to NSP; the result is the e-mail.')]

LINE_CLR, LABEL_FILL = '4472C4', 'D9D9D9'


# ------------------------------------------------------------------ worksheet
def build_sheet():
    wb = Workbook()
    ws = wb.active
    ws.title = 'CROSSDOCK_SYNC'
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 80
    ws.sheet_properties.tabColor = '92D050'
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.paperSize = 9
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.column_dimensions['A'].width = (MARGIN - 5) / 7
    ws.row_dimensions[1].height = ROW_PX * 0.75
    ws.row_dimensions[2].height = HEAD_PX * 0.75
    thin = Side(style='thin', color='000000')
    head_fill = PatternFill('solid', fgColor='B4C6E7')
    for i, (title, px) in enumerate(ZONES):
        col = chr(ord('B') + i)
        ws.column_dimensions[col].width = (px - 5) / 7
        c = ws[f'{col}2']
        c.value = title
        c.font = Font(name='Arial', size=10, bold=True)
        c.fill = head_fill
        c.alignment = Alignment(horizontal='center', vertical='center')
        c.border = Border(left=thin, right=thin, top=thin, bottom=thin)
        for r in range(3, 3 + N_ROWS):
            ws.row_dimensions[r].height = ROW_PX * 0.75
            ws[f'{col}{r}'].border = Border(left=thin, right=thin if i == len(ZONES) - 1 else None)
    ws.title = 'CROSSDOCK_SYNC'
    wb.save(XLSX)


# ------------------------------------------------------------------ drawing
_id = [1]


def nid():
    _id[0] += 1
    return _id[0]


def anchor(x, y, w, h, body):
    return (f'<xdr:absoluteAnchor><xdr:pos x="{int(x * EMU)}" y="{int(y * EMU)}"/><xdr:ext cx="{int(w * EMU)}" cy="{int(h * EMU)}"/>'
            f'{body}<xdr:clientData/></xdr:absoluteAnchor>')


def xfrm(x, y, w, h, flip=''):
    return f'<a:xfrm{flip}><a:off x="{int(x * EMU)}" y="{int(y * EMU)}"/><a:ext cx="{int(w * EMU)}" cy="{int(h * EMU)}"/></a:xfrm>'


def run(text, size=900, bold=False, under=False, color=None):
    c = f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>' if color else '<a:solidFill><a:srgbClr val="000000"/></a:solidFill>'
    u = ' u="sng"' if under else ''
    return (f'<a:r><a:rPr lang="en-US" sz="{size}" b="{1 if bold else 0}"{u}>{c}<a:latin typeface="Arial"/><a:cs typeface="Arial"/></a:rPr>'
            f'<a:t>{escape(text)}</a:t></a:r>')


def shape(x, y, w, h, prst, paras, fill=None, line=None, algn='l', anchor_v='ctr', name='Shape'):
    i = nid()
    f = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else '<a:noFill/>'
    ln = f'<a:ln w="9525"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>' if line else '<a:ln><a:noFill/></a:ln>'
    ps = ''.join(f'<a:p><a:pPr algn="{algn}"/>{p}</a:p>' for p in paras) or '<a:p><a:endParaRPr lang="en-US"/></a:p>'
    body = (f'<xdr:sp macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{i}" name="{name} {i}"/><xdr:cNvSpPr/></xdr:nvSpPr>'
            f'<xdr:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>{f}{ln}</xdr:spPr>'
            f'<xdr:txBody><a:bodyPr wrap="square" lIns="54000" rIns="36000" tIns="18000" bIns="18000" rtlCol="0" anchor="{anchor_v}"/>'
            f'<a:lstStyle/>{ps}</xdr:txBody></xdr:sp>')
    return anchor(x, y, w, h, body)


def pic(rid, x, y, w, h):
    i = nid()
    body = (f'<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="{i}" name="Picture {i}"/><xdr:cNvPicPr><a:picLocks noChangeAspect="1"/></xdr:cNvPicPr></xdr:nvPicPr>'
            f'<xdr:blipFill><a:blip xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:embed="{rid}"/>'
            f'<a:stretch><a:fillRect/></a:stretch></xdr:blipFill><xdr:spPr>{xfrm(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic>')
    return anchor(x, y, w, h, body)


def segment(a, b, last, dashed):
    i = nid()
    x, y = min(a[0], b[0]), min(a[1], b[1])
    w, h = abs(b[0] - a[0]), abs(b[1] - a[1])
    flip = (' flipH="1"' if b[0] < a[0] else '') + (' flipV="1"' if b[1] < a[1] else '')
    dash = '<a:prstDash val="dash"/>' if dashed else ''
    tail = '<a:tailEnd type="stealth" w="med" len="med"/>' if last else ''
    body = (f'<xdr:cxnSp macro=""><xdr:nvCxnSpPr><xdr:cNvPr id="{i}" name="Connector {i}"/><xdr:cNvCxnSpPr/></xdr:nvCxnSpPr>'
            f'<xdr:spPr>{xfrm(x, y, w, h, flip)}<a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>'
            f'<a:ln w="15875"><a:solidFill><a:srgbClr val="{LINE_CLR}"/></a:solidFill>{dash}{tail}</a:ln></xdr:spPr></xdr:cxnSp>')
    return anchor(x, y, max(w, 0), max(h, 0), body)


def build_drawing():
    files = sorted({f for f, *_ in PICS.values()})
    rid = {f: f'rId{i + 1}' for i, f in enumerate(files)}
    parts = []
    # connectors first, so icons and labels sit on top
    for pts, label, (lx, ly, lw), dashed in LINES:
        segs = list(zip(pts, pts[1:]))
        parts += [segment(a, b, i == len(segs) - 1, dashed) for i, (a, b) in enumerate(segs)]
        parts.append(shape(lx, ly, lw, 18, 'rect', [run(label, 800, True, color=LINE_CLR)], fill='FFFFFF', name='Label'))
    x, y, w, h = ARROW_LR
    parts.append(shape(x, y, w, h, 'leftRightArrow', [], fill='8EA9DB', name='Arrow'))
    for k, (f, x, y, w, h) in PICS.items():
        parts.append(pic(rid[f], x, y, w, h))
    for k, (x, y, w, h, title, lines) in LABELS.items():
        paras = [run(title, 900, True, True)] + [run(t[1:], 800, False, color='FF0000') if t.startswith('!') else run(t, 800) for t in lines]
        if k == 'pc':
            parts.append(shape(x, y, w, h, 'rect', paras, algn='ctr', name='Caption'))
        else:
            parts.append(shape(x, y, w, h, 'rect', paras, fill=LABEL_FILL, name='Label'))
    for x, y, w, text in NOTES:
        parts.append(shape(x, y, w, 22, 'rect', [run(text, 800, color='595959')], name='Note'))
    xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
           '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
           'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">' + ''.join(parts) + '</xdr:wsDr>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + ''.join(f'<Relationship Id="{rid[f]}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{f}"/>' for f in files)
            + '</Relationships>')
    return xml, rels, files


def inject(xml, rels, files):
    tmp = XLSX.with_suffix('.tmp')
    with zipfile.ZipFile(XLSX) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == '[Content_Types].xml':
                data = data.decode().replace('</Types>',
                    '<Default Extension="png" ContentType="image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/>'
                    '<Override PartName="/xl/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/></Types>').encode()
            if item.filename == 'xl/worksheets/sheet1.xml':
                s = data.decode()
                if 'xmlns:r=' not in s.split('>', 2)[1]:
                    s = s.replace('<worksheet ', '<worksheet xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
                s = s.replace('</worksheet>', '<drawing r:id="rIdDrw1"/></worksheet>')
                data = s.encode()
            zout.writestr(item, data)
        zout.writestr('xl/worksheets/_rels/sheet1.xml.rels',
                      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                      '<Relationship Id="rIdDrw1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing1.xml"/></Relationships>')
        zout.writestr('xl/drawings/drawing1.xml', xml)
        zout.writestr('xl/drawings/_rels/drawing1.xml.rels', rels)
        for f in files:
            zout.write(ICONS / f, f'xl/media/{f}')
    shutil.move(tmp, XLSX)


if __name__ == '__main__':
    build_sheet()
    inject(*build_drawing())
    print('written', XLSX)
