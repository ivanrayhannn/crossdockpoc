"""System topology of the Crossdock Master sync: NSP -> Power Automate RPA -> GTOPAS (XD06) and AP POLE (XD07).

Source: UISS XD06 1.4 / XD07 1.6, the RPA step documents (prepare_code/rpa) and the knowledge file
(prepare_code/knowledge/Crossdock_Sync_RPA_Knowledge.md), decisions up to 7-Dec-2026.
Output (same folder): Crossdock_Sync_Topology.png (picture) and Crossdock_Sync_Topology.drawio (editable, diagrams.net).
Run: python3 deliverables/function_list_v2/topology/build_topology.py
"""
from pathlib import Path
from xml.sax.saxutils import escape
import math

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
S = 2  # render scale (coordinates below are 1x)
W, H = 2500, 1300

FONT_DIR = Path('/usr/share/fonts/truetype')
FONTS = {False: FONT_DIR / 'liberation/LiberationSans-Regular.ttf', True: FONT_DIR / 'liberation/LiberationSans-Bold.ttf'}


def ft(size, bold=False):
    try:
        return ImageFont.truetype(str(FONTS[bold]), int(size * S))
    except OSError:
        return ImageFont.load_default()


# ---------------------------------------------------------------- styles
STYLE = {
    'actor':   dict(fill='#E3EEF8', stroke='#2F5D8A'),
    'screen':  dict(fill='#FFFFFF', stroke='#26384A'),
    'proc':    dict(fill='#FFFFFF', stroke='#26384A'),
    'db':      dict(fill='#FFF4D6', stroke='#9A6B00'),
    'rpa':     dict(fill='#EFE9FA', stroke='#5B3F9E'),
    'target':  dict(fill='#E6F4E8', stroke='#2E7D4F'),
    'note':    dict(fill='#F3F4F6', stroke='#7A8793', dashed=True),
}
ZONE = {'fill': '#FAFBFC', 'stroke': '#AAB4BE'}
ARROW = {'solid': '#52677A', 'dashed': '#8A98A6', 'ctrl': '#5B3F9E'}

# ---------------------------------------------------------------- nodes: id -> (x1, y1, x2, y2, kind, title, body)
N = {}


def node(nid, x1, y1, x2, y2, kind, title, body=''):
    N[nid] = dict(box=(x1, y1, x2, y2), kind=kind, title=title, body=body)


# NSP zone: x 30..1100
node('users', 60, 180, 320, 290, 'actor', 'Procurement / D/S Team', 'Kanban / Export Crossdock Master')
node('maint', 360, 180, 740, 290, 'screen', 'NSP master maintenance', 'XD01 screen, XD02 / XD03 upload, XD05 batch')
node('master', 800, 180, 1070, 290, 'db', 'NSP master tables', 'TB_M_PART_CANDIDATE, _DEST, history')
node('write', 360, 345, 1070, 425, 'proc', 'SP_STG_WRITE (at every Save)', 'Change written in the format of the target, SYNC_STATUS 0')
node('stg_k', 360, 480, 590, 640, 'db', 'TB_H_STG_APPOLE_KANBAN', 'File LLM9Q910. View V_APPOLE_UPLOAD_KANBAN')
node('stg_e', 610, 480, 840, 640, 'db', 'TB_H_STG_APPOLE_EXPORT', 'File LLM9Q880. View V_APPOLE_UPLOAD_EXPORT')
node('stg_g', 860, 480, 1070, 640, 'db', 'TB_H_STG_GTOPAS', 'Screen WVJA5204. View V_GTOPAS_CROSSDOCK')
node('sp_sync', 60, 470, 320, 650, 'proc', 'SP_STG_SYNC / SP_STG_ROLLOVER', '[Sync (n)] / [Re-send last Sync]: rows 0 -> 1, SYNC_DT. Period Rollover (day 1): GTOPAS rows of the new period')
node('note_views', 60, 700, 320, 790, 'note', 'Views for the robots', 'Read-only DB user. SYNC_STATUS = 1 AND SYNC_DT = :sync_dt')
node('ctx_nsp', 360, 1080, 1070, 1160, 'note', 'Existing inbound sync (context, not XD06 / XD07)', 'XD04 demand, XD08 H0253, XD13 H0125 from the DB Surrounding')

# Power Automate zone: x 1140..1760
node('parent', 1170, 180, 1730, 340, 'rpa', 'Parent flow CDX_SYNC_PARENT (cloud)', 'Scenario 1: XD06, then XD07 if SUCCESS. Scenario 2: XD07 only. ROLLOVER: XD06 only')
node('mail', 1170, 400, 1420, 480, 'rpa', 'Notification e-mail', 'One per run: SUCCESS / FAILED')
node('xd06', 1170, 720, 1540, 840, 'rpa', 'XD06 desktop flow CDX_XD06_GTOPAS', 'ADD / DELETE rows on WVJA5204')
node('xd07', 1170, 890, 1730, 1020, 'rpa', 'XD07 desktop flow CDX_XD07_APPOLE', 'Fill templates LLM9Q880 / LLM9Q910, upload EXPORT_PRE -> KANBAN -> EXPORT_POST')
node('note_bot', 1170, 1080, 1730, 1160, 'note', 'Bot PC (desktop flows)', 'Bot user with GTOPAS and AP POLE login; stored templates')

# Target zone: x 1800..2470
node('gtopas', 1830, 720, 2440, 840, 'target', 'GTOPAS (G-System)', 'Supply > Master > Crossdock Master WVJA5204 (Depot 01)')
node('appole', 1830, 890, 2360, 1020, 'target', 'AP POLE', 'Common File Upload WLM98010 -> WLM9Q890 Kanban, WLM9Q860 Export')
node('dbsur', 1830, 1080, 2440, 1160, 'note', 'DB Surrounding (replica of GTOPAS)', 'Replica of GTOPAS read by the NSP batches')

ZONES = [
    ((30, 100, 1100, 1210), 'NSP (Supplier System)'),
    ((1140, 100, 1760, 1210), 'Power Automate (RPA)'),
    ((1800, 100, 2470, 1210), 'Target systems'),
]

# ---------------------------------------------------------------- edges: (from, to, style, label, points)
# points = explicit polyline (1x coords) from the first point to the last; label drawn at label_pos
E = []


def edge(a, b, pts, label='', style='solid', label_pos=None, head=True):
    E.append(dict(a=a, b=b, pts=pts, label=label, style=style, label_pos=label_pos, head=head))


edge('users', 'maint', [(320, 235), (360, 235)], 'Save / Upload', label_pos=(340, 306))
edge('maint', 'master', [(740, 235), (800, 235)], 'update', label_pos=(770, 306))
edge('maint', 'write', [(550, 290), (550, 345)], 'calls', label_pos=(660, 318))
edge('write', 'stg_k', [(475, 425), (475, 480)])
edge('write', 'stg_e', [(725, 425), (725, 480)])
edge('write', 'stg_g', [(965, 425), (965, 480)], 'SYNC_STATUS 0', label_pos=(1030, 452))
edge('users', 'sp_sync', [(180, 290), (180, 470)], '[Sync]', label_pos=(180, 380))
# [Sync] / Rollover: rows 0 -> 1 in the three staging tables (bus under the boxes)
edge('sp_sync', 'stg_k', [(320, 600), (340, 600), (340, 665), (420, 665), (420, 640)])
edge('sp_sync', 'stg_e', [(320, 600), (340, 600), (340, 665), (670, 665), (670, 640)])
edge('sp_sync', 'stg_g', [(320, 600), (340, 600), (340, 665), (920, 665), (920, 640)], 'rows 0 -> 1', label_pos=(615, 690))
edge('sp_sync', 'parent', [(60, 560), (45, 560), (45, 148), (1450, 148), (1450, 180)],
     'start the parent flow (SYNC_DT)', style='ctrl', label_pos=(620, 148))
edge('parent', 'mail', [(1290, 340), (1290, 400)], 'result of the run', style='ctrl', label_pos=(1370, 370))
edge('mail', 'users', [(1170, 440), (1120, 440), (1120, 170), (180, 170), (180, 180)],
     'e-mail SUCCESS / FAILED', style='dashed', label_pos=(900, 170))
edge('parent', 'xd06', [(1460, 340), (1460, 720)], '1. XD06', style='ctrl', label_pos=(1460, 560))
edge('xd06', 'parent', [(1520, 720), (1520, 340)], 'STATUS', style='dashed', label_pos=(1520, 600))
edge('parent', 'xd07', [(1620, 340), (1620, 890)], '2. XD07', style='ctrl', label_pos=(1620, 640))
edge('xd07', 'parent', [(1700, 890), (1700, 340)], 'STATUS', style='dashed', label_pos=(1700, 680))
edge('stg_g', 'xd06', [(1070, 600), (1110, 600), (1110, 780), (1170, 780)], 'SQL read', label_pos=(1110, 690))
edge('stg_k', 'xd07', [(500, 640), (500, 930), (1170, 930)], 'SQL read', label_pos=(820, 915))
edge('stg_e', 'xd07', [(750, 640), (750, 980), (1170, 980)], '', label_pos=None)
edge('xd06', 'gtopas', [(1540, 780), (1830, 780)], 'screen', label_pos=(1685, 764))
edge('xd07', 'appole', [(1730, 955), (1830, 955)], 'upload .xls', label_pos=(1780, 865))
edge('gtopas', 'dbsur', [(2410, 840), (2410, 1080)], 'replica (existing)', style='dashed', label_pos=(2300, 865))
edge('dbsur', 'ctx_nsp', [(1830, 1120), (1780, 1120), (1780, 1185), (1120, 1185), (1120, 1120), (1070, 1120)],
     'existing', style='dashed', label_pos=(1450, 1200))


# ---------------------------------------------------------------- PNG
def sc(v):
    return v * S


def wrap(draw, text, f, maxw):
    out, line = [], ''
    for word in text.split():
        test = (line + ' ' + word).strip()
        if line and draw.textbbox((0, 0), test, font=f)[2] > maxw:
            out.append(line)
            line = word
        else:
            line = test
    if line:
        out.append(line)
    return out


def dashed_line(draw, a, b, fill, width, dash=12, gap=8):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    pos = 0
    while pos < length:
        end = min(pos + dash * S, length)
        draw.line([(a[0] + ux * pos, a[1] + uy * pos), (a[0] + ux * end, a[1] + uy * end)], fill=fill, width=width)
        pos = end + gap * S


def draw_box(draw, nid):
    n = N[nid]
    x1, y1, x2, y2 = [sc(v) for v in n['box']]
    st = STYLE[n['kind']]
    if st.get('dashed'):
        draw.rounded_rectangle((x1, y1, x2, y2), radius=10 * S, fill=st['fill'])
        for a, b in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
            dashed_line(draw, a, b, st['stroke'], 2 * S, 8, 6)
    else:
        draw.rounded_rectangle((x1, y1, x2, y2), radius=10 * S, fill=st['fill'], outline=st['stroke'], width=3 * S)
    if n['kind'] == 'db':  # cylinder hint: a second line under the top edge
        draw.arc((x1, y1 - 1, x2, y1 + 22 * S), 0, 180, fill=st['stroke'], width=2 * S)
    ftitle, fbody = ft(15 if n['kind'] == 'db' else 19, True), ft(16)
    maxw = x2 - x1 - 24 * S
    lines = [(l, ftitle) for l in wrap(draw, n['title'], ftitle, maxw)]
    if n['body']:
        lines += [(l, fbody) for l in wrap(draw, n['body'], fbody, maxw)]
    heights = [draw.textbbox((0, 0), l, font=f)[3] for l, f in lines]
    y = y1 + ((y2 - y1) - sum(heights) - 4 * S * (len(lines) - 1)) / 2
    for (l, f), h in zip(lines, heights):
        draw.text(((x1 + x2) / 2, y), l, font=f, fill='#17212B', anchor='ma')
        y += h + 4 * S


def draw_edge(draw, e):
    color = ARROW[e['style']]
    pts = [(sc(x), sc(y)) for x, y in e['pts']]
    width = 3 * S
    for a, b in zip(pts, pts[1:]):
        if e['style'] == 'dashed':
            dashed_line(draw, a, b, color, width)
        else:
            draw.line([a, b], fill=color, width=width)
    if not e.get('head', True):
        return
    a, b = pts[-2], pts[-1]
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    size = 11 * S
    p2 = (b[0] - size * math.cos(ang - math.pi / 6), b[1] - size * math.sin(ang - math.pi / 6))
    p3 = (b[0] - size * math.cos(ang + math.pi / 6), b[1] - size * math.sin(ang + math.pi / 6))
    draw.polygon([b, p2, p3], fill=color)
    if e['label']:
        f = ft(13, True)
        pos = e['label_pos'] or ((e['pts'][0][0] + e['pts'][-1][0]) / 2, (e['pts'][0][1] + e['pts'][-1][1]) / 2 - 14)
        pos = (sc(pos[0]), sc(pos[1]))
        bb = draw.textbbox(pos, e['label'], font=f, anchor='mm')
        draw.rectangle((bb[0] - 4 * S, bb[1] - 2 * S, bb[2] + 4 * S, bb[3] + 2 * S), fill='#FAFBFC')
        draw.text(pos, e['label'], font=f, fill=color, anchor='mm')


def build_png():
    im = Image.new('RGB', (sc(W), sc(H)), '#FFFFFF')
    d = ImageDraw.Draw(im)
    d.text((sc(W / 2), sc(28)), 'Crossdock Master sync: system topology NSP -> GTOPAS (XD06) and AP POLE (XD07)', font=ft(28, True), fill='#17324D', anchor='ma')
    d.text((sc(W / 2), sc(68)), 'Power Automate RPA, staging tables and views on NSP; decisions up to 7-Dec-2026 (UISS XD06 1.4 / XD07 1.6, final ERD)', font=ft(16), fill='#52677A', anchor='ma')
    for (x1, y1, x2, y2), title in ZONES:
        d.rounded_rectangle((sc(x1), sc(y1), sc(x2), sc(y2)), radius=14 * S, fill=ZONE['fill'], outline=ZONE['stroke'], width=2 * S)
        d.text((sc(x1 + 18), sc(y1 + 8)), title, font=ft(20, True), fill='#17324D', anchor='la')
    for e in E:
        draw_edge(d, e)
    for nid in N:
        draw_box(d, nid)
    # legend
    lx, ly = 30, 1232
    items = [('actor', 'User / trigger'), ('screen', 'NSP screen / batch / SP'), ('db', 'NSP table / view'), ('rpa', 'Power Automate flow'),
             ('target', 'Target system'), ('note', 'Note / context')]
    f = ft(13)
    for i, (kind, label) in enumerate(items):
        x = lx + i * 250
        st = STYLE[kind]
        d.rounded_rectangle((sc(x), sc(ly), sc(x + 34), sc(ly + 22)), radius=5 * S, fill=st['fill'], outline=st['stroke'], width=2 * S)
        d.text((sc(x + 44), sc(ly + 11)), label, font=f, fill='#17212B', anchor='lm')
    x = lx + 6 * 250
    for style, label in [('solid', 'data flow'), ('ctrl', 'control (start / result)'), ('dashed', 'view, e-mail, existing')]:
        if style == 'dashed':
            dashed_line(d, (sc(x), sc(ly + 11)), (sc(x + 40), sc(ly + 11)), ARROW[style], 3 * S)
        else:
            d.line([(sc(x), sc(ly + 11)), (sc(x + 40), sc(ly + 11))], fill=ARROW[style], width=3 * S)
        d.text((sc(x + 50), sc(ly + 11)), label, font=f, fill='#17212B', anchor='lm')
        x += 250
    d.text((sc(W - 30), sc(ly + 36)), 'Source: UISS XD06 / XD07, RPA step documents, Crossdock_Sync_RPA_Knowledge.md. Open points: how [Sync] starts the parent flow; TOPAS Order Type 3 or *; which AP POLE report type takes which template.',
           font=ft(12), fill='#52677A', anchor='ra')
    im.save(OUT / 'Crossdock_Sync_Topology.png', optimize=True)


# ---------------------------------------------------------------- draw.io
def build_drawio():
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    cid = 2

    def add(style, value, x, y, w, h, vertex=True, src=None, tgt=None, points=None):
        nonlocal cid
        cid += 1
        v = escape(value, {'"': '&quot;'})
        if vertex:
            cells.append(f'<mxCell id="n{cid}" value="{v}" style="{style}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        else:
            pts = ''.join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in (points or []))
            geo = f'<mxGeometry relative="1" as="geometry">{"<Array as=\"points\">" + pts + "</Array>" if pts else ""}</mxGeometry>'
            cells.append(f'<mxCell id="e{cid}" value="{v}" style="{style}" edge="1" parent="1" source="{src}" target="{tgt}">{geo}</mxCell>')
        return f'{"n" if vertex else "e"}{cid}'

    for (x1, y1, x2, y2), title in ZONES:
        add(f'rounded=1;whiteSpace=wrap;html=1;fillColor={ZONE["fill"]};strokeColor={ZONE["stroke"]};verticalAlign=top;align=left;spacingLeft=10;fontStyle=1;fontSize=16;',
            title, x1, y1, x2 - x1, y2 - y1)
    ids = {}
    for nid, n in N.items():
        x1, y1, x2, y2 = n['box']
        st = STYLE[n['kind']]
        dash = 'dashed=1;' if st.get('dashed') else ''
        shape = 'shape=cylinder3;boundedLbl=1;backgroundOutline=1;size=8;' if n['kind'] == 'db' else 'rounded=1;'
        value = f'<b>{n["title"]}</b><br><font style="font-size:10px">{n["body"]}</font>'  # HTML label; escaped as a whole by add()
        ids[nid] = add(f'{shape}whiteSpace=wrap;html=1;fillColor={st["fill"]};strokeColor={st["stroke"]};strokeWidth=2;{dash}fontSize=12;',
                       value, x1, y1, x2 - x1, y2 - y1)
    for e in E:
        color = ARROW[e['style']]
        dash = 'dashed=1;' if e['style'] == 'dashed' else ''
        dash += '' if e.get('head', True) else 'endArrow=none;'
        mid = e['pts'][1:-1]
        add(f'edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;strokeWidth=2;strokeColor={color};{dash}fontSize=10;fontStyle=1;fontColor={color};labelBackgroundColor=#FAFBFC;',
            e['label'], 0, 0, 0, 0, vertex=False, src=ids[e['a']], tgt=ids[e['b']], points=mid)
    xml = ('<mxfile host="app.diagrams.net"><diagram name="Topology XD06 XD07" id="topo">'
           f'<mxGraphModel dx="0" dy="0" grid="1" gridSize="10" page="1" pageWidth="{W}" pageHeight="{H}"><root>'
           + ''.join(cells) + '</root></mxGraphModel></diagram></mxfile>')
    (OUT / 'Crossdock_Sync_Topology.drawio').write_text(xml, encoding='utf-8')


if __name__ == '__main__':
    build_png()
    build_drawio()
    print('written', OUT / 'Crossdock_Sync_Topology.png', OUT / 'Crossdock_Sync_Topology.drawio')
