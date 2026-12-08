"""generate-dr-screen engine: builds a DR (UISS-Screen) .xlsx in the INV03 / INV19 layout.
Usage: python3 screen_engine.py <doc_spec.py> <inv03_base.xlsx> <out.xlsx>
The spec module defines DOC (see SKILL.md and examples/shipping_data_rack_doc.py)."""
import sys, os, re, copy, math, shutil, textwrap, zipfile, warnings, importlib.util
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.styles.cell_style import StyleArray
from openpyxl.utils import column_index_from_string as CI
from openpyxl.drawing.image import Image as XImage
from openpyxl.worksheet.pagebreak import RowBreak, Break
from draw import Geo, Canvas, inject

THIN = Side(style="thin")
YEL = PatternFill("solid", fgColor="FFFFFF00")
KEEP = ["Revision", "Cover", "Gen Desc", "Screen Flow", "Screen Layout", "Item Desc", "Operation Desc", "Data Map",
        "Display Message"]
ORDER = ["Revision", "Cover", "Gen Desc", "Screen Flow", "Screen Layout", "Operation Desc", "Item Desc", "Data Structure",
         "Display Message", "Data Map"]
LABELS = {"Phase": "phase", "Project Name": "project", "Block Name": "block", "Function Name": "function",
          "Document Name": "document", "Version": "version", "Created": "created", "Updated": "updated", "By": "by"}
G_FILL, R_FILL = "00B050", "FF0000"


# ------------------------------------------------------------------ helpers
def F(sz=8, b=False, i=False, color=None, name="Arial"):
    return Font(name=name, sz=sz, b=b, i=i, color=color)


def proto(ws, a):
    return copy.copy(ws[a]._style)


def clear(ws, r0, r1, c1=None):
    for m in list(ws.merged_cells.ranges):
        if m.max_row >= r0 and m.min_row <= r1:
            ws.unmerge_cells(str(m))
    for row in ws.iter_rows(min_row=r0, max_row=r1, max_col=c1 or ws.max_column):
        for c in row:
            c.value = None
            c._style = StyleArray()
    for r in range(r0, r1 + 1):
        ws.row_dimensions[r].height = 11.1


def put(ws, r, c, v=None, style=None, font=None, merge=None):
    c = CI(c) if isinstance(c, str) else c
    cell = ws.cell(r, c)
    if style is not None:
        cell._style = copy.copy(style)
    if v is not None:
        cell.value = v
        if isinstance(v, str) and v.startswith("="):
            cell.data_type = "s"
    if font:
        cell.font = font
    if merge:
        c2, r2 = merge if isinstance(merge, tuple) else (merge, r)
        c2 = CI(c2) if isinstance(c2, str) else c2
        if c2 > c or r2 > r:
            ws.merge_cells(start_row=r, start_column=c, end_row=r2, end_column=c2)
    return cell


def setv(ws, addr, v):
    cell = ws[addr]
    cell.value = v
    if isinstance(v, str) and v.startswith("="):
        cell.data_type = "s"


def bd(cell, **kw):
    b = cell.border
    d = dict(left=b.left, right=b.right, top=b.top, bottom=b.bottom)
    d.update(kw)
    cell.border = Border(**d)


def box(ws, r0, r1, c0, c1, side=THIN):
    c0 = CI(c0) if isinstance(c0, str) else c0
    c1 = CI(c1) if isinstance(c1, str) else c1
    for r in range(r0, r1 + 1):
        bd(ws.cell(r, c0), left=side); bd(ws.cell(r, c1), right=side)
    for c in range(c0, c1 + 1):
        bd(ws.cell(r0, c), top=side); bd(ws.cell(r1, c), bottom=side)


def style_range(ws, r, c0, c1, st, r1=None):
    for rr in range(r, (r1 or r) + 1):
        for c in range(CI(c0), CI(c1) + 1):
            ws.cell(rr, c)._style = copy.copy(st)


def wrapn(t, n):
    return textwrap.wrap(str(t), max(n, 4)) or [""]


def chars(geo, c0, c1, px=4.7):
    return int((geo.x(CI(c1) + 1) - geo.x(CI(c0))) / px)


def fit(ws, height=0):
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, height


# ------------------------------------------------------------------ workbook + headers
def prepare(tpl, D):
    wb = openpyxl.load_workbook(tpl)
    for ws in list(wb.worksheets):
        if ws.title not in KEEP:
            wb.remove(ws)
    wb._external_links = []
    for n in list(wb.defined_names.keys()):
        del wb.defined_names[n]
    for ws in wb.worksheets:
        for n in list(ws.defined_names.keys()):
            del ws.defined_names[n]
        ws._images = []
        ws.data_validations.dataValidation = []
        ws.conditional_formatting = openpyxl.formatting.formatting.ConditionalFormattingList()
        ws.sheet_view.tabSelected = ws.title == "Revision"
    gd = wb["Gen Desc"]
    gd["M2"].value = "Project Name"
    gd["M2"]._style = copy.copy(gd["B2"]._style)
    ws = wb["Revision"]
    for r in range(10, 45):
        for c in ("C", "M", "Z", "AJ", "AU"):
            ws[f"{c}{r}"].value = None
    for k, row in enumerate(D["revisions"]):
        rr = 10 + k
        for c, v in zip(("C", "M", "Z", "AJ", "AU"), row):
            ws[f"{c}{rr}"].value = v
        n = max(1, math.ceil(len(row[4]) / 115))
        if n > 1:
            ws[f"AU{rr}"].alignment = Alignment(wrap_text=True, vertical="center")
            ws.row_dimensions[rr].height = 12 * n
            for c in ("C", "M", "Z", "AJ"):
                ws[f"{c}{rr}"].alignment = Alignment(horizontal="center", vertical="center")
    ws = wb["Cover"]
    ws["BX7"].value = D["cover_title"]
    ws["BX15"].value = D["header"]["function"]
    return wb


def fill_headers(wb, H, order):
    for p, name in enumerate(order, 1):
        ws = wb[name]
        if name == "Cover":
            for a, k in [("G1", "phase"), ("X1", "project"), ("M2", "block"), ("AT2", "function"), ("CB2", "created"),
                         ("CO2", "by"), ("M3", "document"), ("CB3", "updated"), ("CO3", "by")]:
                ws[a].value = H[k]
            ws["CO1"].value = str(p)
            continue
        for r in (2, 3, 4):
            for c in list(ws[r]):
                v = str(c.value).strip() if c.value is not None else ""
                if v in LABELS or v == "Page":
                    end = c.column
                    for m in ws.merged_cells.ranges:
                        if m.min_row <= r <= m.max_row and m.min_col <= c.column <= m.max_col:
                            end = m.max_col
                    tgt = ws.cell(r, end + 1)
                    tgt.value = str(p) if v == "Page" else H[LABELS[v]]
                    if v == "Page":
                        tgt.number_format = "@"
        if name == "Revision":
            ws["AT4"].value = "Revision"
            ws["O4"].value = "Revision Historical Record"


# ------------------------------------------------------------------ Gen Desc
def gen_desc(wb, D):
    ws = wb["Gen Desc"]
    P = {a: proto(ws, a) for a in ["C8", "D8", "D9", "D12", "D17", "F17", "N17", "N18", "AW12", "AY12", "BJ12",
                                   "BX12", "AW13", "AY13", "BJ13", "BL13", "BX13", "AX30", "AV31", "AX31", "AV32",
                                   "AX32", "G33", "G34", "J35"]}
    clear(ws, 7, 90, CI("CS"))
    geo = Geo(ws, 11.1)
    L = chars(geo, "D", "AQ", 4.7)

    def lt(rr, col, t, b=False):
        put(ws, rr, col, t, P["D9"], font=F(8, b=b))
    r = 8
    put(ws, r, "C", "1", P["C8"]); put(ws, r, "D", "OBJECTIVE", P["D8"]); r += 1
    for t in D["objective"]:
        for ln in textwrap.wrap(t, L):
            lt(r, "D", ln); r += 1
    r += 1
    put(ws, r, "C", "2.", P["C8"]); put(ws, r, "D", "DISPLAY CONTENTS", P["D8"]); r += 1
    put(ws, r, "D", "1. Display Items", P["D12"]); r += 1
    lt(r, "E", "Refer to 'Item Desc' sheet for more detail."); r += 2
    put(ws, r, "C", "3.", P["C8"]); put(ws, r, "D", "FUNCTION BUTTONS", P["D8"]); r += 1
    put(ws, r, "D", "2. Display Order", P["D12"]); r += 1
    style_range(ws, r, "D", "E", P["D17"]); style_range(ws, r, "F", "R", P["F17"]); style_range(ws, r, "S", "AP", P["N17"])
    put(ws, r, "D", "No.", merge="E"); put(ws, r, "F", "Button", merge="R"); put(ws, r, "S", "Function", merge="AP")
    r += 1
    FW = chars(geo, "S", "AP", 4.4)
    for i, (b_, f_) in enumerate(D["buttons"], 1):
        lines = wrapn(f_, FW)
        r1 = r + len(lines) - 1
        for a, z in (("D", "E"), ("F", "R"), ("S", "AP")):
            style_range(ws, r, a, z, P["N18"], r1)
        put(ws, r, "D", i, merge=("E", r1)); put(ws, r, "F", b_, merge=("R", r1))
        for cc in ("D", "F"):
            ws[f"{cc}{r}"].alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, shrink_to_fit=False)
            ws[f"{cc}{r}"].font = F(8)
        for k, ln in enumerate(lines):
            put(ws, r + k, "S", ln, merge="AP", font=F(8))
        for rr in range(r, r1 + 1):
            for c in range(CI("S"), CI("AP") + 1):
                bd(ws.cell(rr, c), top=THIN if rr == r else None, bottom=THIN if rr == r1 else None)
        box(ws, r, r1, "D", "AP")
        r = r1 + 1
    r += 1
    lt(r, "E", "3. Navigation Buttons Control"); r += 1
    lt(r, "G", "The following matrix explains navigation button availability conditions:"); r += 1
    for a, b_, c_ in [("1.", "", "Total number of records <= N record."), ("", "a.", "Current page is the first page."),
                      ("2.", "", "Total number of records > N record."), ("", "a.", "Current page is the first page."),
                      ("", "b.", "Current page is in the middle of pages."), ("", "c.", "Current page is the last page.")]:
        if a:
            lt(r, "G", a); lt(r, "I", c_)
        else:
            lt(r, "I", b_); lt(r, "K", c_)
        r += 1
    r += 1
    style_range(ws, r, "G", "AC", P["G33"]); put(ws, r, "G", "Buttons", merge="AC"); r += 1
    navc = [("G", "I", "No."), ("J", "M", "First"), ("N", "Q", "Prev"), ("R", "U", "Next"), ("V", "Y", "Last"), ("Z", "AC", "Go")]
    for a, z, t in navc:
        style_range(ws, r, a, z, P["G34"]); put(ws, r, a, t, merge=z)
    r += 1
    for row in [("1.a", "D", "D", "D", "D", "D"), ("2.a", "D", "D", "E", "E", "E"), ("2.b", "E", "E", "E", "E", "E"),
                ("2.c", "E", "E", "D", "D", "E")]:
        for (a, z, _), v in zip(navc, row):
            style_range(ws, r, a, z, P["J35"]); put(ws, r, a, v, merge=z)
        r += 1
    lt(r, "G", "All navigation buttons are disabled if no record is displayed in the body section."); r += 1
    left_end = r
    # right side
    r = 8
    put(ws, r, "AU", "4.", P["C8"]); put(ws, r, "AV", "BUTTONS SETTING", P["D8"]); r += 1
    lt(r, "AV", "The following matrix explains button availability according to the following screen modes:"); r += 2
    lt(r, "AV", "1. Screen Mode"); r += 1
    cols = [("AW", "AX", "SN", "AW12"), ("AY", "BI", "Screen Mode", "AY12"), ("BJ", "BK", "No.", "BJ12"),
            ("BL", "BW", "Section", "BX12"), ("BX", "CQ", "Description", "BX12")]
    for a, z, t, ph in cols:
        style_range(ws, r, a, z, P[ph]); put(ws, r, a, t, merge=z)
    r += 1
    for i, (m, a_, b_) in enumerate(D["screen_modes"], 1):
        style_range(ws, r, "AW", "AX", P["AW13"], r + 1); style_range(ws, r, "AY", "BI", P["AY13"], r + 1)
        put(ws, r, "AW", i, merge=("AX", r + 1)); put(ws, r, "AY", m, merge=("BI", r + 1))
        for k, (sec, desc) in enumerate([("Search Options", a_), ("Body Section", b_)]):
            style_range(ws, r + k, "BJ", "BK", P["BJ13"]); style_range(ws, r + k, "BL", "BW", P["BL13"])
            style_range(ws, r + k, "BX", "CQ", P["BX13"])
            put(ws, r + k, "BJ", "AB"[k], merge="BK"); put(ws, r + k, "BL", sec, merge="BW")
            put(ws, r + k, "BX", desc, merge="CQ", font=F(8))
        r += 2
    r += 2
    lt(r, "AV", "2. Main Button & Input Control"); r += 1
    names = D["button_matrix_cols"]
    span = (CI("CP") - CI("AX") + 1) // len(names)
    bcols = []
    for k, t in enumerate(names):
        a = CI("AX") + k * span
        z = a + span - 1 if k < len(names) - 1 else CI("CP")
        bcols.append((a, z, t))
    style_range(ws, r, "AX", "CP", P["AX30"]); put(ws, r, "AX", "Button (E= Enable, D= Disable, H= Hidden)", merge="CP"); r += 1
    style_range(ws, r, "AV", "AW", P["AV31"]); put(ws, r, "AV", "SN", merge="AW")
    for a, z, t in bcols:
        for c in range(a, z + 1):
            ws.cell(r, c)._style = copy.copy(P["AX31"])
        put(ws, r, a, t, merge=z)
    r += 1
    for i, row in enumerate(D["button_matrix"], 1):
        style_range(ws, r, "AV", "AW", P["AV32"]); put(ws, r, "AV", i, merge="AW")
        for (a, z, _), v in zip(bcols, row):
            for c in range(a, z + 1):
                ws.cell(r, c)._style = copy.copy(P["AX32"])
            put(ws, r, a, v, merge=z)
        r += 1
    for t in D.get("button_notes", []):
        for ln in textwrap.wrap(t, 90):
            lt(r, "AV", ln); r += 1
    last = max(left_end, r) + 1
    box(ws, 7, last, "B", "CQ")
    for rr in range(7, last + 1):
        bd(ws.cell(rr, CI("AS")), right=THIN)
    ws.print_area = f"A1:CR{last + 1}"
    fit(ws, 1)


# ------------------------------------------------------------------ Screen Flow (INV19 style)
def screen_flow(wb, D):
    ws = wb["Screen Flow"]
    clear(ws, 7, 80, CI("CW"))
    geo = Geo(ws, 11.1)
    cv = Canvas(geo, 800)
    S = D["flow"]
    y0, xs, TH = geo.y(14), geo.x(CI("J")), 28575
    cv.shape("rect", xs, y0, 180, 66, [S.get("from", "Main menu")], fill="B7DEE8", lw=TH)
    sx = xs + 340
    cv.shape("rect", sx, y0, 180, 66, [S["screen"]], fill="FFFF99", lw=TH)
    cv.line([(xs + 180, y0 + 33), (sx, y0 + 33)])
    lx0, ly0 = sx + 90, y0 + 66
    cv.line([(lx0, ly0), (lx0, ly0 + 22), (sx + 200, ly0 + 22), (sx + 200, y0 + 33), (sx + 180, y0 + 33)])
    cv.text(sx + 206, y0 + 34, 360, 12 * len(S["actions"]) + 6, S["actions"], font="Calibri", anchor="t")
    bottom = y0 + 110
    for k, (nxt, label) in enumerate(S.get("next", [])):
        ny = y0 + 170 + k * 110
        cv.line([(lx0 - 30, ly0), (lx0 - 30, ny)])
        cv.shape("rect", sx, ny, 180, 66, [nxt], fill="FFFF99", lw=TH)
        cv.text(sx + 190, ny + 26, 330, 14, [label], font="Calibri")
        bottom = ny + 90
    last = int(bottom / 11.1) + 4
    box(ws, 7, last, "B", "CV")
    ws.print_area = f"A1:CV{last + 1}"
    return cv.items


# ------------------------------------------------------------------ Screen Layout (images + callouts)
def screen_layout(wb, D):
    ws = wb["Screen Layout"]
    PL = {a: proto(ws, a) for a in ["C8", "D8"]}
    clear(ws, 7, 900, CI("CW"))
    geo = Geo(ws, 11.1)
    IMG_W = 640
    lay = Canvas(geo, 800)
    brks, r = [], 8
    for i, (title, img, cos) in enumerate(D["layout"], 1):
        if i > 1:
            brks.append(r - 1)
        put(ws, r, "C", f"{i}.", PL["C8"]); put(ws, r, "D", title, PL["D8"], font=F(8, b=True))
        ix, iy = geo.x(CI("D")), geo.y(r + 1)
        if img and os.path.exists(img):
            im = XImage(img)
            ratio = IMG_W / im.width
            im.width, im.height = IMG_W, int(im.height * ratio)
            ws.add_image(im, f"D{r + 1}")
            ih = im.height * 0.75
        else:
            ih = 200
            lay.shape("rect", ix, iy, IMG_W, ih, ["Screen image: TBD (attach mockup)"], fill="F2F2F2", dashed=True)
        cx0, prev_b = ix + IMG_W + 40, iy - 10
        for (fx, fy), lines, col in cos:
            col = {"G": G_FILL, "R": R_FILL}.get(col, col)
            tx, ty = ix + fx * IMG_W, iy + fy * ih
            bh = 12 * len(lines) + 8
            by = max(prev_b + 10, ty - bh / 2)
            prev_b = by + bh
            lay.shape("rect", cx0, by, 250, bh, lines, fill=col, line=col, color="FFFFFF", align="l")
            lay.shape("rect", tx - 14, ty - 8, 28, 16, [], nofill=True, line=col, lw=19050)
            lay.line([(cx0, by + bh / 2), (tx + 14, ty)], arrow=False, color=col, lw=12700)
        r = r + 1 + math.ceil(max(ih, prev_b - iy) / 11.1) + 3
    box(ws, 7, r, "B", "CV")
    ws.print_area = f"A1:CW{r + 1}"
    ws.row_breaks = RowBreak()
    for b_ in brks:
        ws.row_breaks.append(Break(id=b_))
    fit(ws, 0)
    return lay.items


# ------------------------------------------------------------------ Item Desc
def item_desc(wb, D):
    ws = wb["Item Desc"]
    SEC = proto(ws, "B9")
    ROW = {c: proto(ws, f"{c}13") for c in ["B", "D", "S", "AC", "AJ", "AP", "AS", "AV", "BC", "BH", "BO", "BS", "BZ", "CK"]}
    clear(ws, 9, 400, CI("CY"))
    geo = Geo(ws, 11.1)
    SPANS = [("B", "C"), ("D", "R"), ("S", "AB"), ("AC", "AI"), ("AJ", "AO"), ("AP", "AR"), ("AS", "AU"), ("AV", "BB"),
             ("BC", "BG"), ("BH", "BN"), ("BO", "BR"), ("BS", "BY"), ("BZ", "CJ"), ("CK", "CX")]
    r, n = 9, 0
    for sec, rows in D["items"]:
        style_range(ws, r, "B", "CX", SEC); put(ws, r, "B", sec, merge="CX"); r += 1
        for row in rows:
            n += 1
            vals = [n] + list(row)
            h = max(len(wrapn(v, chars(geo, a, z, 5.2))) for v, (a, z) in zip(vals, SPANS))
            for (a, z), v in zip(SPANS, vals):
                style_range(ws, r, a, z, ROW[a])
                put(ws, r, a, v, merge=z, font=F(8))
                c = ws.cell(r, CI(a))
                c.alignment = Alignment(horizontal=c.alignment.horizontal, vertical="center", wrap_text=True)
            ws.row_dimensions[r].height = max(11.1, 11 * h + 1)
            r += 1
    for k, t in enumerate(D.get("item_notes", [])):
        put(ws, r + 1 + k, "B", t, font=F(8, i=True))
    ws.print_area = f"A1:CY{r + 2 + len(D.get('item_notes', []))}"


# ------------------------------------------------------------------ Operation Desc (INV19 style)
def operation_desc(wb, D):
    ws = wb["Operation Desc"]
    OP = {a: proto(ws, a) for a in ["B9", "B10", "D10", "T10"]}
    clear(ws, 9, 1200, CI("CW"))
    geo = Geo(ws, 11.1)
    WCH = int((geo.x(CI("CV")) - geo.x(CI("W"))) / 4.7)

    def oplines(r, lines):
        for ln in lines:
            k = ln[0]
            if k in ("kv", "kvb"):
                _, f, op, v = ln
                if k == "kvb":
                    put(ws, r, "W", "-", font=F(8)); put(ws, r, "X", f, font=F(8))
                else:
                    put(ws, r, "W", f, font=F(8))
                put(ws, r, "AH", op, font=F(8)); put(ws, r, "AJ" if len(op) <= 2 else "AN", v, font=F(8))
                r += 1
            elif k == "tbl":
                put(ws, r, "W", ln[1], font=F(8)); put(ws, r, "AN", ln[2], font=F(8, b=True)); r += 1
            else:
                for s_ in (wrapn(ln[1], WCH) if ln[1] else [""]):
                    put(ws, r, "W", s_, font=F(8, b=(k == "b"))); r += 1
        return r
    r = 9
    style_range(ws, r, "B", "CV", OP["B9"]); put(ws, r, "B", D["op_title"], merge="CV"); r += 1
    for no, proc, subs in D["ops"]:
        r0 = r
        put(ws, r, "B", no, OP["B10"]); put(ws, r, "D", proc, OP["D10"])
        for sub, lines in subs:
            put(ws, r, "T", sub, OP["T10"])
            r = oplines(r, lines) + 1
        for rr in range(r0, r):
            bd(ws.cell(rr, CI("B")), left=THIN); bd(ws.cell(rr, CI("C")), right=THIN)
            bd(ws.cell(rr, CI("T")), left=THIN); bd(ws.cell(rr, CI("V")), right=THIN); bd(ws.cell(rr, CI("CV")), right=THIN)
        for c in range(CI("B"), CI("CV") + 1):
            bd(ws.cell(r0, c), top=THIN)
    for c in range(CI("B"), CI("CV") + 1):
        bd(ws.cell(r, c), top=THIN)
    ws.print_area = f"A1:CW{r}"
    fit(ws, 0)


# ------------------------------------------------------------------ Data Map (INV19 style)
def data_map(wb, D):
    ws = wb["Data Map"]
    DM = {k: [copy.copy(ws.cell(k, c)._style) for c in range(1, CI("CW") + 1)] for k in (9, 10, 11, 12)}
    clear(ws, 8, 600, CI("CW"))
    SIDE = {"L": (CI("B"), CI("AD")), "R": (CI("AK"), CI("CV"))}
    MG = {"L": {9: [("K", "AD")], 10: [("B", "Q", 0), ("R", "S", 1), ("T", "AD", 1)], 11: [("B", "J"), ("K", "Q")],
                12: [("B", "J"), ("K", "Q"), ("R", "S"), ("T", "AD")]},
          "R": {9: [("AK", "AU"), ("AV", "BH"), ("BI", "BQ"), ("BR", "BV"), ("BW", "CD"), ("CE", "CV")],
                10: [("AK", "AL", 1), ("AM", "AW", 1), ("AX", "CE", 1), ("CF", "CV", 0)], 11: [("CF", "CP"), ("CQ", "CV")],
                12: [("AK", "AL"), ("AM", "AW"), ("AX", "CE"), ("CF", "CP"), ("CQ", "CV")]}}

    def srow(side, row, key):
        c0, c1 = SIDE[side]
        for c in range(c0, c1 + 1):
            ws.cell(row, c)._style = copy.copy(DM[key][c - 1])
        for m in MG[side][key]:
            ws.merge_cells(f"{m[0]}{row}:{m[1]}{row + (m[2] if len(m) > 2 else 0)}")

    def src_block(r, name, fields):
        srow("L", r, 9); setv(ws, f"B{r}", "DB/File Name :"); setv(ws, f"K{r}", name)
        srow("L", r + 1, 10); srow("L", r + 2, 11)
        setv(ws, f"B{r + 1}", "Key"); setv(ws, f"R{r + 1}", "No"); setv(ws, f"T{r + 1}", "Field")
        setv(ws, f"B{r + 2}", "Field"); setv(ws, f"K{r + 2}", "Value")
        r += 3
        for i, f in enumerate(list(fields) + [""], 1):
            srow("L", r, 12)
            if f:
                setv(ws, f"R{r}", i); setv(ws, f"T{r}", f)
            r += 1
        return r + 1

    def dst_block(r, name, op, desc, rows, keys):
        srow("R", r, 9)
        for a, v in [("AK", "DB/File Name :"), ("AV", name), ("BI", "Update/Insert"), ("BR", op), ("BW", "Description"), ("CE", desc)]:
            setv(ws, f"{a}{r}", v)
        ws[f"CE{r}"].font = F(8, i=True)
        srow("R", r + 1, 10); srow("R", r + 2, 11)
        for a, v in [("AK", "No."), ("AM", "Field"), ("AX", "Edit/Calculation Description"), ("CF", "Key")]:
            setv(ws, f"{a}{r + 1}", v)
        setv(ws, f"CF{r + 2}", "Field"); setv(ws, f"CQ{r + 2}", "Value")
        r += 3
        for i in range(max(len(rows), len(keys)) + 1):
            srow("R", r, 12)
            if i < len(rows):
                no, f, d = rows[i]
                setv(ws, f"AK{r}", no); setv(ws, f"AM{r}", f); setv(ws, f"AX{r}", d)
                ws[f"AX{r}"].font = F(8, i=True)
            if i < len(keys):
                setv(ws, f"CF{r}", keys[i][0]); setv(ws, f"CQ{r}", keys[i][1])
            r += 1
        return r + 1
    rl = 9
    for name, fields in D["dm_sources"]:
        rl = src_block(rl, name, fields)
    rr = 9
    for d in D["dm_dests"]:
        rr = dst_block(rr, *d)
    r = max(rl, rr)
    for x in range(8, r):
        bd(ws.cell(x, CI("B")), left=THIN); bd(ws.cell(x, CI("CW")), right=THIN)
    for c in range(CI("B"), CI("CW") + 1):
        bd(ws.cell(r - 1, c), bottom=THIN)
    ws.print_area = f"A1:CW{r}"
    ws.print_title_rows = "1:7"
    fit(ws, 0)


# ------------------------------------------------------------------ Data Structure (INV19 "Func Desc" style)
def data_structure(wb, D):
    ws = wb.copy_worksheet(wb["Data Map"])
    ws.title = "Data Structure"
    clear(ws, 6, 600, CI("CY"))
    ws.print_title_rows = None
    style_range(ws, 6, "B", "CW", copy.copy(wb["Gen Desc"]["B6"]._style))
    put(ws, 6, "B", D.get("ds_title", "8. Data Structure"), merge="CW")
    ws.row_dimensions[6].height = 15.75
    for r_ in (2, 3, 4):
        for c in ws[r_]:
            if c.value == "Data Mapping":
                c.value = "Data Structure"
    LEFT = [("D", "S"), ("T", "AC"), ("AD", "AI"), ("AJ", "AS")]
    RIGHT = [("AZ", "BO"), ("BP", "BY"), ("BZ", "CE"), ("CF", "CO")]

    def table(r, cols, title, heads, rows, note, yellow):
        put(ws, r, CI(cols[0][0]) - 1, title, font=F(8, b=True)); r += 1
        for (a, z), t in zip(cols, heads):
            for c in range(CI(a), CI(z) + 1):
                ws.cell(r, c).border = Border(top=THIN, bottom=THIN)
            put(ws, r, a, t, font=F(8, b=True, i=True), merge=z)
            bd(ws.cell(r, CI(a)), left=THIN); bd(ws.cell(r, CI(z)), right=THIN)
        r += 1
        for row in rows:
            vals, key = row[:4], row[4] if len(row) > 4 else ""
            for (a, z), v in zip(cols, vals):
                for c in range(CI(a), CI(z) + 1):
                    if yellow:
                        ws.cell(r, c).fill = YEL
                    ws.cell(r, c).border = Border(top=THIN, bottom=THIN)
                put(ws, r, a, v, font=F(8), merge=z)
                bd(ws.cell(r, CI(a)), left=THIN); bd(ws.cell(r, CI(z)), right=THIN)
            if key:
                put(ws, r, CI(cols[-1][1]) + 1, key, font=F(8))
            r += 1
        if note:
            put(ws, r, cols[0][0], note, font=F(8, i=True)); r += 1
        return r + 1
    r = 8
    T = D["data_structure"]
    for k in range(0, len(T), 2):
        ends = []
        for t, cols in zip(T[k:k + 2], (LEFT, RIGHT)):
            ends.append(table(r, cols, t["title"], t.get("heads", ["FIELD", "TYPE DATA", "LENGTH", "MANDATORY"]),
                              t["rows"], t.get("note"), t.get("yellow", True)))
        r = max(ends)
    for t in D.get("ds_notes", []):
        put(ws, r, "C", t, font=F(8, i=True)); r += 1
    r += 1
    box(ws, 6, r, "B", "CW")
    ws.print_area = f"A1:CW{r + 1}"
    ws.row_breaks = RowBreak()
    fit(ws, 0)


# ------------------------------------------------------------------ Display Message
def display_message(wb, D):
    ws = wb["Display Message"]
    S = {a: proto(ws, a) for a in ["B9", "E9", "B11", "E11", "B12", "E12", "R12", "AJ12", "AO12", "AW12", "CA12"]}
    clear(ws, 9, 400, CI("CW"))
    geo = Geo(ws, 11.1)
    DC = [("B", "D", "B12"), ("E", "Q", "E12"), ("R", "AI", "R12"), ("AJ", "AN", "AJ12"), ("AO", "AV", "AO12"),
          ("AW", "BZ", "AW12"), ("CA", "CU", "CA12")]

    def section(r, letter, title, ph_b, ph_e):
        style_range(ws, r, "B", "D", S[ph_b]); style_range(ws, r, "E", "CU", S[ph_e])
        put(ws, r, "B", letter, merge="D"); put(ws, r, "E", title, merge="CU")
        return r + 1

    def row(r, vals):
        h = max(len(wrapn(v, chars(geo, a, z, 5.4))) for v, (a, z, _) in zip(vals, DC))
        for (a, z, ph), v in zip(DC, vals):
            style_range(ws, r, a, z, S[ph])
            ws.merge_cells(f"{a}{r}:{z}{r}")
            c = ws.cell(r, CI(a))
            c.value = v
            c.font = F(8)
            c.alignment = Alignment(horizontal=c.alignment.horizontal, vertical="center", wrap_text=True)
        ws.row_dimensions[r].height = max(11.1, 10.5 * h + 1)
        return r + 1
    r = section(9, "A", "Initial Operation", "B9", "E9")
    init = D.get("initial_messages") or []
    if not init:
        r = row(r, ["", "N/A", "", "", "", "", ""])
    for k, (ev, cause, typ, msg, act) in enumerate(init, 1):
        r = row(r, [k, ev, cause, typ, f"MSG-I{k}", msg, act])
    r = section(r, "B", "Business Operation", "B11", "E11")
    for i, (ev, cause, typ, msg, act) in enumerate(D["messages"], 1):
        r = row(r, [i, ev, cause, typ, f"MSG{i}", msg, act])
    for k, t in enumerate(D.get("message_notes", [])):
        put(ws, r + 1 + k, "B", t, font=F(8, i=True))
    ws.print_area = f"A1:CV{r + 2 + len(D.get('message_notes', []))}"


# ------------------------------------------------------------------ safety + main
def excel_safe(path):
    zin = zipfile.ZipFile(path); tmp = path + ".tmp"; zout = zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED)
    for it in zin.infolist():
        d = zin.read(it.filename)
        if it.filename == "xl/workbook.xml":
            s = d.decode("utf8")

            def bad(m):
                n = re.search(r'name="([^"]*)"', m.group(0)).group(1)
                return "?" in n or re.fullmatch(r"[A-Za-z]{1,3}\d+", n) or n in ("R", "C", "r", "c")
            s = re.sub(r"<definedName\s[^>]*>.*?</definedName>", lambda m: "" if bad(m) else m.group(0), s, flags=re.S)
            d = re.sub(r"<definedNames>\s*</definedNames>", "", s).encode()
        if re.match(r"xl/worksheets/sheet\d+\.xml", it.filename):
            s = d.decode("utf8")
            panes = set(re.findall(r'<pane[^>]*pane="(\w+)"', s))
            d = re.sub(r'<selection[^>]*pane="(\w+)"[^>]*/>', lambda m: m.group(0) if m.group(1) in panes else "", s).encode()
        zout.writestr(it, d)
    zout.close(); zin.close(); shutil.move(tmp, path)


def build(D, tpl, out):
    wb = prepare(tpl, D)
    fill_headers(wb, D["header"], KEEP)
    gen_desc(wb, D)
    flow = screen_flow(wb, D)
    layout = screen_layout(wb, D)
    item_desc(wb, D)
    operation_desc(wb, D)
    data_map(wb, D)
    data_structure(wb, D)
    display_message(wb, D)
    wb._sheets.sort(key=lambda w: ORDER.index(w.title))
    fill_headers(wb, D["header"], ORDER)
    wb.active = 0
    wb.save(out)
    inject(out, {"Screen Flow": flow, "Screen Layout": layout})
    excel_safe(out)
    openpyxl.load_workbook(out)
    return out


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("doc", sys.argv[1])
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    print("saved", build(mod.DOC, sys.argv[2], sys.argv[3]))
