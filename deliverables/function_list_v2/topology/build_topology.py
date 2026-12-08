"""System-level topology of the Crossdock Master sync: NSP -> Power Automate RPA -> GTOPAS (XD06) and AP POLE (XD07).

Summary view (one box per component, short labels); the detail is in README.md.
Output (same folder): Crossdock_Sync_Topology.png, .pptx (editable PowerPoint shapes) and .drawio (editable, diagrams.net).
Run: python3 deliverables/function_list_v2/topology/build_topology.py
"""
from pathlib import Path
from xml.sax.saxutils import escape
import math

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
S = 2
W, H = 1800, 900
FD = Path('/usr/share/fonts/truetype/liberation')


def ft(size, bold=False):
    try:
        return ImageFont.truetype(str(FD / ('LiberationSans-Bold.ttf' if bold else 'LiberationSans-Regular.ttf')), int(size * S))
    except OSError:
        return ImageFont.load_default()


INK, LINE, MUTED = '#1E2A36', '#3E4F60', '#7A8793'
TAG = '#8BC34A'

# zones: (x1, y1, x2, y2, title, fill)
ZONES = [
    (30, 70, 560, 860, 'NSP (Supplier System)', '#F4F7FA'),
    (610, 70, 1200, 860, 'Power Automate (RPA)', '#F6F3FB'),
    (1250, 330, 1770, 560, 'GTOPAS', '#F2F8F3'),
    (1250, 590, 1770, 860, 'AP POLE', '#F2F8F3'),
]

# nodes: id -> (x1, y1, x2, y2, kind, title, sub)
N = {
    'ds':      (330, 170, 530, 270, 'actor', 'D/S Team', '[Sync] / [Re-send]'),
    'master':  (70, 160, 290, 280, 'db', 'Cross Dock Part Master', 'XD01, XD02, XD03, XD05'),
    'staging': (70, 410, 290, 550, 'db', 'Staging tables', 'Kanban, Export, GTOPAS'),
    'views':   (330, 410, 530, 550, 'db', 'Upload views', 'read-only'),
    'parent':  (660, 160, 1150, 280, 'proc', 'Parent flow', 'GTOPAS first, then AP POLE'),
    'xd06':    (660, 420, 880, 540, 'proc', 'XD06 RPA', 'Crossdock Master to GTOPAS'),
    'xd07':    (930, 640, 1150, 760, 'proc', 'XD07 RPA', 'Crossdock Master to AP POLE'),
    'gtopas':  (1310, 410, 1710, 530, 'db', 'Crossdock Master', 'screen WVJA5204'),
    'kanban':  (1310, 650, 1710, 730, 'db', 'Cross Dock Kanban Part Master', ''),
    'export':  (1310, 760, 1710, 840, 'db', 'Export Customer Cross Dock Master', ''),
}

# edges: (from, to, points, label, label_pos, dashed)
E = [
    ('master', 'staging', [(180, 280), (180, 410)], 'every Save', (232, 345), False),
    ('staging', 'views', [(290, 480), (330, 480)], '', None, False),
    ('ds', 'parent', [(530, 220), (660, 220)], 'start (SYNC_DT)', (595, 200), False),
    ('parent', 'ds', [(905, 160), (905, 140), (430, 140), (430, 170)], 'e-mail SUCCESS / FAILED', (600, 140), True),
    ('parent', 'xd06', [(770, 280), (770, 420)], '1', (785, 350), False),
    ('parent', 'xd07', [(1040, 280), (1040, 640)], '2  (after GTOPAS OK)', (1040, 590), False),
    ('views', 'xd06', [(530, 480), (660, 480)], 'read', (595, 462), False),
    ('views', 'xd07', [(430, 550), (430, 700), (930, 700)], 'read', (680, 682), False),
    ('xd06', 'gtopas', [(880, 470), (1310, 470)], 'add / delete (screen)', (1180, 452), False),
    ('xd07', 'kanban', [(1150, 690), (1310, 690)], 'upload file', (1230, 672), False),
    ('xd07', 'export', [(1150, 730), (1230, 730), (1230, 800), (1310, 800)], 'upload file', (1272, 818), False),
]

TAGS = [  # green notes like the reference picture: (x, y, text)
    (70, 570, '3 staging tables'),
    (660, 560, '2 desktop flows'),
    (660, 800, 'No write-back to NSP'),
    (330, 290, 'Period Rollover also starts XD06'),
]

STYLE = {
    'actor': ('#E3EEF8', '#2F5D8A'),
    'db': ('#FFFFFF', LINE),
    'proc': ('#FFFFFF', LINE),
}


def sc(v):
    return int(v * S)


def dashed(d, a, b, color, width, dash=10, gap=7):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if not L:
        return
    ux, uy = dx / L, dy / L
    p = 0
    while p < L:
        q = min(p + dash * S, L)
        d.line([(a[0] + ux * p, a[1] + uy * p), (a[0] + ux * q, a[1] + uy * q)], fill=color, width=width)
        p = q + gap * S


def text_center(d, box, title, sub):
    x1, y1, x2, y2 = box
    ft1, ft2 = ft(17, True), ft(14)
    lines = [(title, ft1)] + ([(sub, ft2)] if sub else [])
    hs = [d.textbbox((0, 0), t, font=f)[3] for t, f in lines]
    y = (y1 + y2) / 2 - (sum(hs) + 6 * S * (len(lines) - 1)) / 2
    for (t, f), h in zip(lines, hs):
        d.text(((x1 + x2) / 2, y), t, font=f, fill=INK, anchor='ma')
        y += h + 6 * S


def draw_node(d, nid):
    x1, y1, x2, y2, kind, title, sub = N[nid]
    fill, stroke = STYLE[kind]
    b = (sc(x1), sc(y1), sc(x2), sc(y2))
    if kind == 'db':
        e = 14 * S
        d.rectangle((b[0], b[1] + e // 2, b[2], b[3] - e // 2), fill=fill)
        d.ellipse((b[0], b[3] - e, b[2], b[3]), fill=fill, outline=stroke, width=2 * S)
        d.rectangle((b[0] + 2 * S, b[1] + e // 2, b[2] - 2 * S, b[3] - e // 2), fill=fill)
        d.line([(b[0], b[1] + e // 2), (b[0], b[3] - e // 2)], fill=stroke, width=2 * S)
        d.line([(b[2], b[1] + e // 2), (b[2], b[3] - e // 2)], fill=stroke, width=2 * S)
        d.ellipse((b[0], b[1], b[2], b[1] + e), fill=fill, outline=stroke, width=2 * S)
        text_center(d, (b[0], b[1] + e, b[2], b[3]), title, sub)
    else:
        d.rounded_rectangle(b, radius=8 * S, fill=fill, outline=stroke, width=2 * S)
        text_center(d, b, title, sub)


def draw_edge(d, e):
    _, _, pts, label, lpos, dash = e
    P = [(sc(x), sc(y)) for x, y in pts]
    color = MUTED if dash else LINE
    for a, b in zip(P, P[1:]):
        (dashed if dash else lambda dd, aa, bb, c, w: dd.line([aa, bb], fill=c, width=w))(d, a, b, color, 2 * S)
    a, b = P[-2], P[-1]
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    s = 10 * S
    d.polygon([b, (b[0] - s * math.cos(ang - math.pi / 6), b[1] - s * math.sin(ang - math.pi / 6)),
               (b[0] - s * math.cos(ang + math.pi / 6), b[1] - s * math.sin(ang + math.pi / 6))], fill=color)
    if label:
        f = ft(13, True)
        pos = (sc(lpos[0]), sc(lpos[1]))
        bb = d.textbbox(pos, label, font=f, anchor='mm')
        d.rectangle((bb[0] - 4 * S, bb[1] - 2 * S, bb[2] + 4 * S, bb[3] + 2 * S), fill='#FFFFFF')
        d.text(pos, label, font=f, fill=INK, anchor='mm')


def build_png():
    im = Image.new('RGB', (sc(W), sc(H)), '#FFFFFF')
    d = ImageDraw.Draw(im)
    d.text((sc(W / 2), sc(18)), 'Crossdock Master sync: system topology NSP to GTOPAS and AP POLE', font=ft(26, True), fill=INK, anchor='ma')
    for x1, y1, x2, y2, title, fill in ZONES:
        d.rectangle((sc(x1), sc(y1), sc(x2), sc(y2)), fill=fill, outline='#B5BFC9', width=2 * S)
        d.text((sc((x1 + x2) / 2), sc(y1 + 14)), title, font=ft(21, True), fill=INK, anchor='ma')
    for e in E:
        draw_edge(d, e)
    for nid in N:
        draw_node(d, nid)
    for x, y, t in TAGS:
        f = ft(13, True)
        bb = d.textbbox((sc(x), sc(y)), t, font=f)
        d.rectangle((bb[0] - 8 * S, bb[1] - 5 * S, bb[2] + 8 * S, bb[3] + 5 * S), fill=TAG)
        d.text((sc(x), sc(y)), t, font=f, fill=INK)
    im.save(OUT / 'Crossdock_Sync_Topology.png', optimize=True)


def build_drawio():
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    n = [1]

    def nid():
        n[0] += 1
        return f'c{n[0]}'

    def q(v):
        return escape(v, {'"': '&quot;'})

    for x1, y1, x2, y2, title, fill in ZONES:
        cells.append(f'<mxCell id="{nid()}" value="{q(title)}" style="rounded=0;whiteSpace=wrap;html=1;fillColor={fill};strokeColor=#B5BFC9;verticalAlign=top;fontStyle=1;fontSize=16;" vertex="1" parent="1"><mxGeometry x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" as="geometry"/></mxCell>')
    ids = {}
    for k, (x1, y1, x2, y2, kind, title, sub) in N.items():
        fill, stroke = STYLE[kind]
        shape = 'shape=cylinder3;boundedLbl=1;size=7;' if kind == 'db' else 'rounded=1;'
        val = f'<b>{title}</b>' + (f'<br>{sub}' if sub else '')
        ids[k] = nid()
        cells.append(f'<mxCell id="{ids[k]}" value="{q(val)}" style="{shape}whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=2;fontSize=12;" vertex="1" parent="1"><mxGeometry x="{x1}" y="{y1}" width="{x2 - x1}" height="{y2 - y1}" as="geometry"/></mxCell>')
    for a, b, pts, label, _, dash in E:
        p = ''.join(f'<mxPoint x="{x}" y="{y}"/>' for x, y in pts[1:-1])
        arr = f'<Array as="points">{p}</Array>' if p else ''
        st = f'edgeStyle=orthogonalEdgeStyle;html=1;strokeWidth=2;strokeColor={MUTED if dash else LINE};{"dashed=1;" if dash else ""}fontSize=11;fontStyle=1;labelBackgroundColor=#FFFFFF;'
        cells.append(f'<mxCell id="{nid()}" value="{q(label)}" style="{st}" edge="1" parent="1" source="{ids[a]}" target="{ids[b]}"><mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell>')
    for x, y, t in TAGS:
        cells.append(f'<mxCell id="{nid()}" value="{q(t)}" style="rounded=0;html=1;fillColor={TAG};strokeColor=none;fontStyle=1;fontSize=11;" vertex="1" parent="1"><mxGeometry x="{x - 6}" y="{y - 4}" width="{len(t) * 7 + 12}" height="22" as="geometry"/></mxCell>')
    xml = ('<mxfile host="app.diagrams.net"><diagram name="Topology" id="topo"><mxGraphModel grid="1" gridSize="10" page="1" '
           f'pageWidth="{W}" pageHeight="{H}"><root>' + ''.join(cells) + '</root></mxGraphModel></diagram></mxfile>')
    (OUT / 'Crossdock_Sync_Topology.drawio').write_text(xml, encoding='utf-8')


def build_pptx():
    """Same diagram as native PowerPoint shapes (16:9 slide): every box, line and label can be edited."""
    from pptx import Presentation
    from pptx.util import Emu, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.oxml.ns import qn
    from lxml import etree

    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(12192000), Emu(6858000)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    k = 12192000 / (W + 40)  # EMU per diagram unit
    oy = (6858000 - H * k) / 2

    def X(v):
        return Emu(int((v + 20) * k))

    def Y(v):
        return Emu(int(v * k + oy))

    def rgb(h):
        return RGBColor.from_string(h.lstrip('#'))

    def put_text(shape, parts, size=9, color=INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE):
        tf = shape.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.vertical_anchor = anchor
        for m in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
            setattr(tf, m, Emu(36000))
        for i, (text, bold, sz) in enumerate(parts):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = align
            r = para.add_run()
            r.text = text
            r.font.size, r.font.bold, r.font.name = Pt(sz or size), bold, 'Arial'
            r.font.color.rgb = rgb(color)

    def box(shape_type, x1, y1, x2, y2, fill, stroke, width=1.25, dash=False):
        sh = slide.shapes.add_shape(shape_type, X(x1), Y(y1), Emu(int((x2 - x1) * k)), Emu(int((y2 - y1) * k)))
        if fill:
            sh.fill.solid()
            sh.fill.fore_color.rgb = rgb(fill)
        else:
            sh.fill.background()
        if stroke:
            sh.line.color.rgb = rgb(stroke)
            sh.line.width = Pt(width)
        else:
            sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    tb = slide.shapes.add_textbox(X(0), Y(0), Emu(int(W * k)), Emu(int(50 * k)))
    put_text(tb, [('Crossdock Master sync: system topology NSP to GTOPAS and AP POLE', True, 18)])
    for x1, y1, x2, y2, title, fill in ZONES:
        z = box(MSO_SHAPE.RECTANGLE, x1, y1, x2, y2, fill, '#B5BFC9', 1)
        put_text(z, [(title, True, 13)], anchor=MSO_ANCHOR.TOP)
    for x1, y1, x2, y2, kind, title, sub in N.values():
        fill, stroke = STYLE[kind]
        shp = MSO_SHAPE.CAN if kind == 'db' else MSO_SHAPE.ROUNDED_RECTANGLE
        b = box(shp, x1, y1, x2, y2, fill, stroke, 1.5)
        if kind == 'db':
            b.adjustments[0] = 0.12
        else:
            b.adjustments[0] = 0.08
        put_text(b, [(title, True, 10)] + ([(sub, False, 8.5)] if sub else []))
    for _, _, pts, label, lpos, dash in E:
        segs = list(zip(pts, pts[1:]))
        for i, ((ax, ay), (bx, by)) in enumerate(segs):
            c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, X(ax), Y(ay), X(bx), Y(by))
            c.line.color.rgb = rgb(MUTED if dash else LINE)
            c.line.width = Pt(1.5)
            ln = c.line._get_or_add_ln()
            if dash:
                etree.SubElement(ln, qn('a:prstDash')).set('val', 'dash')
            if i == len(segs) - 1:
                etree.SubElement(ln, qn('a:tailEnd')).set('type', 'triangle')
        if label:
            w = len(label) * 7.2 + 16
            t = box(MSO_SHAPE.RECTANGLE, lpos[0] - w / 2, lpos[1] - 11, lpos[0] + w / 2, lpos[1] + 11, '#FFFFFF', None)
            put_text(t, [(label, True, 8)])
            t.text_frame.word_wrap = False
    for x, y, t in TAGS:
        w = len(t) * 7.4 + 16
        g = box(MSO_SHAPE.RECTANGLE, x - 8, y - 5, x - 8 + w, y + 19, TAG, None)
        put_text(g, [(t, True, 8)])
        g.text_frame.word_wrap = False
    for sh in slide.shapes:  # drop the theme style (shadows); fill, line and font are set on each shape
        st = sh._element.find(qn('p:style'))
        if st is not None:
            sh._element.remove(st)
    prs.save(OUT / 'Crossdock_Sync_Topology.pptx')


if __name__ == '__main__':
    build_png()
    build_drawio()
    build_pptx()
    print('written', OUT / 'Crossdock_Sync_Topology.png')
