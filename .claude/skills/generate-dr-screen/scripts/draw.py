"""Hand-placed DrawingML shapes in the RC01 style (classic flowchart)."""
from xml.sax.saxutils import escape
import re, zipfile
EMU_PX, EMU_PT = 9525, 12700
NS_XDR = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
DRAWING_CT = "application/vnd.openxmlformats-officedocument.drawing+xml"
DRAWING_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing"
class Geo:
    def __init__(self, ws, default_row_pt):
        self.ws, self.default = ws, default_row_pt
        self.dcw = ws.sheet_format.defaultColWidth or 8.43
        self.w, self._cpx = {}, {}
        for d in ws.column_dimensions.values():
            if d.width and d.min and d.max:
                for c in range(d.min, d.max + 1):
                    self.w[c] = d.width
    def col_px(self, c):
        if c not in self._cpx:
            w = self.w.get(c, self.dcw)
            self._cpx[c] = int(((256 * w + int(128 / 7)) / 256) * 7)
        return self._cpx[c]
    def row_pt(self, r):
        h = self.ws.row_dimensions[r].height
        return h if h else self.default
    def x(self, c):  # left edge of column c in px
        return sum(self.col_px(i) for i in range(1, c))
    def y(self, r):  # top edge of row r in pt
        return sum(self.row_pt(i) for i in range(1, r))
    def anchor(self, x_px, y_pt):
        c, left = 1, 0.0
        while left + self.col_px(c) <= x_px:
            left += self.col_px(c); c += 1
        r, top = 1, 0.0
        while top + self.row_pt(r) <= y_pt:
            top += self.row_pt(r); r += 1
        return c - 1, int((x_px - left) * EMU_PX), r - 1, int((y_pt - top) * EMU_PT)
class Canvas:
    """x and widths in px, y and heights in pt."""
    def __init__(self, geo, font_sz=800):
        self.geo, self.items, self.nid, self.sz = geo, [], 2, font_sz
    def _id(self):
        self.nid += 1
        return self.nid
    def _anchor(self, x, y, w, h):
        c1, co1, r1, ro1 = self.geo.anchor(x, y)
        c2, co2, r2, ro2 = self.geo.anchor(x + w, y + h)
        return (f'<xdr:twoCellAnchor editAs="oneCell"><xdr:from><xdr:col>{c1}</xdr:col><xdr:colOff>{co1}</xdr:colOff>'
                f'<xdr:row>{r1}</xdr:row><xdr:rowOff>{ro1}</xdr:rowOff></xdr:from><xdr:to><xdr:col>{c2}</xdr:col>'
                f'<xdr:colOff>{co2}</xdr:colOff><xdr:row>{r2}</xdr:row><xdr:rowOff>{ro2}</xdr:rowOff></xdr:to>')
    @staticmethod
    def _xfrm(x, y, w, h):
        return (f'<a:xfrm><a:off x="{int(x * EMU_PX)}" y="{int(y * EMU_PT)}"/>'
                f'<a:ext cx="{max(1, int(w * EMU_PX))}" cy="{max(1, int(h * EMU_PT))}"/></a:xfrm>')
    def _txt(self, lines, sz=None, bold=False, anchor="ctr", align="ctr", underline=False, color="000000", font="Arial"):
        sz = sz or self.sz
        b = ' b="1"' if bold else ""
        u = ' u="sng"' if underline else ""
        paras = "".join(
            f'<a:p><a:pPr algn="{align}"/><a:r><a:rPr lang="en-US" sz="{sz}"{b}{u}><a:solidFill><a:srgbClr val="{color}"/>'
            f'</a:solidFill><a:latin typeface="{font}"/><a:cs typeface="{font}"/></a:rPr><a:t>{escape(t)}</a:t></a:r></a:p>'
            for t in lines) or '<a:p><a:endParaRPr lang="en-US"/></a:p>'
        return (f'<xdr:txBody><a:bodyPr vertOverflow="overflow" horzOverflow="overflow" wrap="square" lIns="18000" '
                f'tIns="9000" rIns="18000" bIns="9000" rtlCol="0" anchor="{anchor}"/><a:lstStyle/>{paras}</xdr:txBody>')
    def shape(self, prst, x, y, w, h, lines=(), fill="FFFFFF", line="000000", dashed=False, lw=9525,
              sz=None, bold=False, anchor="ctr", align="ctr", underline=False, nofill=False, noline=False, color="000000", font="Arial"):
        i = self._id()
        fill_xml = "<a:noFill/>" if nofill else f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>'
        ln = ('<a:ln><a:noFill/></a:ln>' if noline else
              f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill>'
              + ('<a:prstDash val="dash"/>' if dashed else "") + "</a:ln>")
        self.items.append(
            self._anchor(x, y, w, h)
            + f'<xdr:sp macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{i}" name="Shape {i}"/><xdr:cNvSpPr/></xdr:nvSpPr>'
            f'<xdr:spPr>{self._xfrm(x, y, w, h)}<a:prstGeom prst="{prst}"><a:avLst/></a:prstGeom>{fill_xml}{ln}</xdr:spPr>'
            + self._txt(list(lines), sz, bold, anchor, align, underline, color, font)
            + "</xdr:sp><xdr:clientData/></xdr:twoCellAnchor>")
        return (x, y, w, h)
    def text(self, x, y, w, h, lines, sz=None, bold=False, align="l", anchor="ctr", font="Arial", color="000000"):
        return self.shape("rect", x, y, w, h, lines, nofill=True, noline=True, sz=sz, bold=bold, align=align, anchor=anchor, font=font, color=color)
    def line(self, pts, arrow=True, dashed=False, color="000000", lw=9525):
        """Orthogonal polyline with an arrow head at the end."""
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x, y = min(xs), min(ys)
        w, h = max(max(xs) - x, 1), max(max(ys) - y, 1)
        W, H = int(w * EMU_PX), int(h * EMU_PT)
        P = [(int((px - x) * EMU_PX), int((py - y) * EMU_PT)) for px, py in pts]
        path = f'<a:moveTo><a:pt x="{P[0][0]}" y="{P[0][1]}"/></a:moveTo>' + "".join(
            f'<a:lnTo><a:pt x="{px}" y="{py}"/></a:lnTo>' for px, py in P[1:])
        i = self._id()
        self.items.append(
            self._anchor(x, y, w, h)
            + f'<xdr:sp macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="{i}" name="Line {i}"/><xdr:cNvSpPr/></xdr:nvSpPr>'
            f'<xdr:spPr>{self._xfrm(x, y, w, h)}<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
            f'<a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{W}" h="{H}" fill="none">{path}</a:path></a:pathLst>'
            f'</a:custGeom><a:noFill/><a:ln w="{lw}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>'
            + ('<a:prstDash val="dash"/>' if dashed else "")
            + ('<a:tailEnd type="triangle" w="med" len="med"/>' if arrow else "")
            + '</a:ln></xdr:spPr></xdr:sp><xdr:clientData/></xdr:twoCellAnchor>')
    def box(self, x, y, w, h, label, badge=None, sz=None):
        self.shape("rect", x, y, w, h, label if isinstance(label, list) else [label], sz=sz)
        if badge:
            d = 16
            self.shape("ellipse", x + w - d * 0.6, y - d * 0.55, d * 1.25, d, [badge], sz=650)
        return (x, y, w, h)
    def group(self, x, y, w, items, title, kind="db", item_h=24, title_h=14):
        """Dashed frame with a bold title and stacked cylinders (db) or documents (file)."""
        pad = 6
        h = title_h + pad + len(items) * (item_h + 2) + pad
        self.shape("rect", x, y, w, h, [], nofill=True, dashed=True)
        if title:
            self.text(x, y + 1, w, title_h, [title], sz=750, bold=True, align="ctr")
        yy = y + title_h + pad
        prst = "can" if kind == "db" else "flowChartDocument"
        for it in items:
            self.shape(prst, x + 5, yy, w - 10, item_h, it if isinstance(it, list) else [it], sz=580)
            yy += item_h + 2
        return (x, y, w, h)
def _unescape(s):
    return s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'")
def _sheet_paths(z):
    wb = z.read("xl/workbook.xml").decode("utf-8")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    rmap = {}
    for m in re.finditer(r"<Relationship\b([^>]*)/>", rels):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        rmap[attrs.get("Id")] = attrs.get("Target")
    out = {}
    for m in re.finditer(r"<sheet\b([^>]*)/>", wb):
        name = re.search(r'name="([^"]*)"', m.group(1)).group(1)
        rid = re.search(r'r:id="([^"]*)"', m.group(1)).group(1)
        t = rmap[rid].lstrip("/")
        out[_unescape(name)] = t if t.startswith("xl/") else "xl/" + t
    return out
def _renumber(xml, offset):
    return re.sub(r'(<(?:xdr:cNvPr|a:stCxn|a:endCxn)\b[^>]*?\bid=")(\d+)"',
                  lambda m: f'{m.group(1)}{int(m.group(2)) + offset}"', xml)
def inject(xlsx_path, sheet_shapes):
    """Add the collected shape anchors to the drawings of the given sheets (title -> [xml])."""
    sheet_shapes = {k: v for k, v in sheet_shapes.items() if v}
    if not sheet_shapes:
        return
    with zipfile.ZipFile(xlsx_path) as z:
        files = {n: z.read(n) for n in z.namelist()}
        paths = _sheet_paths(z)
    ct = files["[Content_Types].xml"].decode("utf-8")
    existing = [int(m) for m in re.findall(r"xl/drawings/drawing(\d+)\.xml", " ".join(files))]
    next_drawing = max(existing + [0]) + 1
    for title, anchors in sheet_shapes.items():
        sp = paths.get(title)
        if not sp:
            continue
        folder, fname = sp.rsplit("/", 1)
        rels_path = f"{folder}/_rels/{fname}.rels"
        rels = files.get(rels_path, b"").decode("utf-8")
        m = re.search(r'<Relationship\b[^>]*Type="' + re.escape(DRAWING_REL) + r'"[^>]*/>', rels)
        if m:
            target = re.search(r'Target="([^"]*)"', m.group(0)).group(1)
            dpath = "xl/" + target.replace("../", "") if target.startswith("../") else target.lstrip("/")
            dxml = files[dpath].decode("utf-8")
            max_id = max([int(i) for i in re.findall(r'<(?:xdr:)?cNvPr[^>]*\bid="(\d+)"', dxml)] + [1])
            add = _renumber("".join(anchors), max_id + 10)
            if "</xdr:wsDr>" in dxml:
                dxml = dxml.replace("</xdr:wsDr>", add + "</xdr:wsDr>")
            else:
                dxml = dxml.replace("<wsDr ", f'<wsDr xmlns:xdr="{NS_XDR}" xmlns:a="{NS_A}" ', 1).replace("</wsDr>", add + "</wsDr>")
            files[dpath] = dxml.encode("utf-8")
        else:
            dpath = f"xl/drawings/drawing{next_drawing}.xml"
            next_drawing += 1
            files[dpath] = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                            f'<xdr:wsDr xmlns:xdr="{NS_XDR}" xmlns:a="{NS_A}">' + "".join(anchors) + "</xdr:wsDr>").encode("utf-8")
            ct = ct.replace("</Types>", f'<Override PartName="/{dpath}" ContentType="{DRAWING_CT}"/></Types>')
            ids = [int(i) for i in re.findall(r'Id="rId(\d+)"', rels)]
            rid = f"rId{max(ids + [0]) + 1}"
            rel = f'<Relationship Id="{rid}" Type="{DRAWING_REL}" Target="../drawings/{dpath.rsplit("/", 1)[1]}"/>'
            rels = (rels.replace("</Relationships>", rel + "</Relationships>") if rels else
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + rel + "</Relationships>")
            files[rels_path] = rels.encode("utf-8")
            sx = files[sp].decode("utf-8")
            if 'xmlns:r="' not in sx[:600]:
                sx = re.sub(r"<worksheet\b", f'<worksheet xmlns:r="{NS_R}"', sx, count=1)
            tag = f'<drawing r:id="{rid}"/>'
            for nxt in ("<legacyDrawing", "<legacyDrawingHF", "<picture", "<oleObjects", "<controls",
                        "<webPublishItems", "<tableParts", "<extLst", "</worksheet>"):
                i = sx.find(nxt)
                if i >= 0:
                    sx = sx[:i] + tag + sx[i:]
                    break
            files[sp] = sx.encode("utf-8")
    files["[Content_Types].xml"] = ct.encode("utf-8")
    with zipfile.ZipFile(xlsx_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", files.pop("[Content_Types].xml"))
        for n, data in files.items():
            z.writestr(n, data)
