"""generate-dr engine. Usage: python3 engine.py <doc_module.py> <template_rc01.xlsx> <out.xlsx>"""
import sys, copy, math, re, textwrap, warnings, zipfile, shutil, importlib.util, os
warnings.filterwarnings("ignore")
import openpyxl
from openpyxl.styles import Font, Border, Side, PatternFill
from openpyxl.styles.cell_style import StyleArray
from openpyxl.utils import column_index_from_string as CI
from openpyxl.worksheet.pagebreak import Break, RowBreak
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from draw import Geo, Canvas, inject
THIN, HAIR = Side(style="thin"), Side(style="hair")
YELLOW = PatternFill("solid", fgColor="FFFFFF00")
KEEP = ["Revision", "Cover", "Gen Desc", "Func Flow", "Func Desc", "Data Map", "Logging Message"]
TITLES = {"Revision": "Revision Historical Record", "Cover": "Cover", "Gen Desc": "1. General Description",
          "Func Flow": "2. Functional Flow", "Func Desc": "3. Functional Description", "Data Map": "4. Data Mapping",
          "Logging Message": "5. Logging Message"}
LABELS = {"Phase": "phase", "Project Name": "project", "Block Name": "block", "Function Name": "function",
          "Document Name": "document", "Version": "version", "Created": "created", "Updated": "updated"}
def F(sz=8, b=False, i=False, color=None, name="Arial"):
    return Font(name=name, sz=sz, b=b, i=i, color=color)
def proto(ws, a):
    return copy.copy(ws[a]._style)
def clear_body(ws, r0, r1=None, c1=None):
    r1 = r1 or ws.max_row
    for m in list(ws.merged_cells.ranges):
        if m.max_row >= r0 and m.min_row <= r1:
            ws.unmerge_cells(str(m))
    for row in ws.iter_rows(min_row=r0, max_row=r1, max_col=c1 or ws.max_column):
        for c in row:
            c.value = None
            c._style = StyleArray()
def put(ws, r, c, v, style=None, font=None, merge_to=None):
    c = CI(c) if isinstance(c, str) else c
    cell = ws.cell(r, c)
    if style is not None:
        cell._style = copy.copy(style)
    cell.value = v
    if font:
        cell.font = font
    if merge_to:
        c2 = CI(merge_to) if isinstance(merge_to, str) else merge_to
        if c2 > c:
            ws.merge_cells(start_row=r, start_column=c, end_row=r, end_column=c2)
    return cell
def _bd(cell, **kw):
    b = cell.border
    d = dict(left=b.left, right=b.right, top=b.top, bottom=b.bottom)
    d.update(kw)
    cell.border = Border(**d)
def box_border(ws, r0, r1, c0, c1, side=THIN):
    for r in range(r0, r1 + 1):
        _bd(ws.cell(r, c0), left=side); _bd(ws.cell(r, c1), right=side)
    for c in range(c0, c1 + 1):
        _bd(ws.cell(r0, c), top=side); _bd(ws.cell(r1, c), bottom=side)
def vline(ws, r0, r1, c, side=THIN, right=False):
    for r in range(r0, r1 + 1):
        _bd(ws.cell(r, c), **({"right": side} if right else {"left": side}))
def set_rows(ws, r0, r1, h=11.1):
    for r in range(r0, r1 + 1):
        ws.row_dimensions[r].height = h
def wrap_text(t, n):
    lead = len(t) - len(t.lstrip(" "))
    return textwrap.wrap(t.strip(), n, subsequent_indent=" " * (lead + 2), initial_indent=" " * lead) or [""]
# ---------------------------------------------------------------- workbook + headers
def prepare(template, doc):
    wb = openpyxl.load_workbook(template)
    for ws in list(wb.worksheets):
        if ws.title not in KEEP:
            wb.remove(ws)
    wb._sheets.sort(key=lambda s: KEEP.index(s.title))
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
    H = doc["header"]
    for p, name in enumerate(KEEP, 1):
        ws = wb[name]
        for r in range(2, 5):
            cells = [c for c in ws[r] if c.value is not None]
            for k, c in enumerate(cells[:-1]):
                v, tgt = str(c.value).strip(), cells[k + 1]
                if v in LABELS:
                    tgt.value = H[LABELS[v]]
                elif v == "By":
                    tgt.value = H["by"]
                elif v == "Page":
                    tgt.value, tgt.number_format = str(p), "@"
                elif v == "Title":
                    tgt.value = TITLES[name]
    ws = wb["Revision"]
    for i in range(12):
        for c in ("C", "K", "T", "AC", "AM"):
            ws[f"{c}{10 + i}"].value = None
    for i, row in enumerate(doc["revisions"]):
        for c, v in zip(("C", "K", "T", "AC", "AM"), row):
            ws[f"{c}{10 + i}"].value = v
    ws = wb["Cover"]
    ws["BT8"].value, ws["BT16"].value = H["project"], H["function"]
    return wb
# ---------------------------------------------------------------- Gen Desc
def gen_desc(wb, doc, shapes_out):
    ws = wb["Gen Desc"]
    P = {k: proto(ws, k) for k in ["C8", "D8", "D9", "BA9", "BB8", "BA8", "D19", "BA25", "BD27", "BK28"]}
    HDR = {c: proto(ws, f"{c}10") for c in ["BA", "BC", "BS", "BW", "CI"]}
    DAT = {c: proto(ws, f"{c}11") for c in ["BA", "BC", "BS", "BW", "CI"]}
    SPAN = {"BA": "BB", "BC": "BR", "BS": "BV", "BW": "CH", "CI": "CR"}
    bar_fill = copy.copy(ws["D19"].fill)
    clear_body(ws, 7, max(ws.max_row, 90))
    set_rows(ws, 7, 90)
    r = 8
    put(ws, r, "C", "1.", P["C8"]); put(ws, r, "D", "OBJECTIVE", P["D8"]); r += 1
    for o in doc["objective"]:
        for ln in wrap_text(o, 84):
            put(ws, r, "D", ln, P["D9"]); r += 1
    r += 1
    put(ws, r, "C", "2.", P["C8"]); put(ws, r, "D", "OPERATION FLOW", P["D8"]); r += 1
    put(ws, r, "D", "Operation flow is explained in the business process below", P["D9"]); r += 2
    bar = r
    put(ws, r, "D", doc.get("opflow_title", "Interface Process"), P["D19"], merge_to="AW")
    for c in range(CI("D"), CI("AW") + 1):
        ws.cell(r, c).fill = copy.copy(bar_fill)
    diag_top = r + 1
    r = 8
    put(ws, r, "BA", "3.", P["BA8"]); put(ws, r, "BB", "INPUT/OUTPUT", P["BB8"]); r += 1
    def io_table(r, title, rows):
        put(ws, r, "BA", title, P["BA9"]); r += 1
        for c, t in zip(SPAN, ["No", "Data Source Name", "Type", "Input Item Name List", "Description"]):
            put(ws, r, c, t, HDR[c], merge_to=SPAN[c])
        r += 1
        for i, row in enumerate(rows, 1):
            for c, v in zip(SPAN, [i] + list(row)):
                put(ws, r, c, v, DAT[c], merge_to=SPAN[c])
                for cc in range(CI(c), CI(SPAN[c]) + 1):
                    ws.cell(r, cc).border = Border(left=THIN if cc == CI(c) else None,
                                                   right=THIN if cc == CI(SPAN[c]) else None, top=THIN, bottom=THIN)
            r += 1
        return r + 1
    r = io_table(r, "a. Input", doc["inputs"])
    r = io_table(r, "b. Output", doc["outputs"])
    put(ws, r, "BA", "4. BATCH TRIGGER", P["BA25"]); r += 1
    put(ws, r, "BC", doc["trigger_intro"], P["BD27"]); r += 1
    for k, v in doc["trigger"]:
        put(ws, r, "BD", k, P["BD27"]); put(ws, r, "BJ", ":", P["BD27"]); put(ws, r, "BK", v, P["BK28"], merge_to="CO")
        for cc in range(CI("BK"), CI("CO") + 1):
            ws.cell(r, cc).fill = copy.copy(ws.cell(r, CI("BK")).fill)
        r += 1
    if doc.get("notes"):
        r += 1
        put(ws, r, "BA", "5. NOTE", P["BA25"]); r += 1
        for t in doc["notes"]:
            for ln in wrap_text(t, 88):
                put(ws, r, "BC", ln, P["BD27"]); r += 1
    geo = Geo(ws, 11.1)
    cv = Canvas(geo, 700)
    X0, X1 = geo.x(CI("D")), geo.x(CI("AX"))
    bottom_pt = doc["opflow"](cv, X0, geo.y(diag_top), X1 - X0)
    diag_bot = diag_top + int((bottom_pt - geo.y(diag_top)) / 11.1) + 1
    box_border(ws, bar, diag_bot, CI("D"), CI("AW"))
    last = max(diag_bot + 1, r + 1)
    box_border(ws, 7, last, CI("B"), CI("CS"))
    vline(ws, 7, last, CI("AY"), right=True)
    ws.print_area = f"A1:CS{last + 1}"
    shapes_out["Gen Desc"] = cv.items
# ---------------------------------------------------------------- Func Flow
class FlowBuilder:
    PAGE_ROWS, FIRST = 50, 8
    BW, BH, DW, DH = 170, 30, 100, 42
    def __init__(self, wb):
        ws = self.ws = wb["Func Flow"]
        hdr = {c: proto(ws, f"{c}7") for c in ["B", "P", "BB", "BQ"]}
        clear_body(ws, 7, max(ws.max_row, 700))
        for c0, c1, t in [("B", "O", "Input Table / File"), ("P", "BA", "System"), ("BB", "BP", "Output Table / File"),
                          ("BQ", "CR", "Description")]:
            for c in range(CI(c0), CI(c1) + 1):
                ws.cell(7, c)._style = copy.copy(hdr[c0])
            put(ws, 7, c0, t, merge_to=c1)
        ws.row_dimensions[7].height = 12.75
        set_rows(ws, 8, 700)
        g = self.geo = Geo(ws, 11.1)
        self.cv = Canvas(g, 800)
        xP, xBB, xBQ, xB, xCS = g.x(CI("P")), g.x(CI("BB")), g.x(CI("BQ")), g.x(CI("B")), g.x(CI("CS"))
        self.xP, self.CX = xP, (xP + xBB) / 2
        self.IN_X, self.IN_W = xB + 8, xP - xB - 16
        self.OUT_X, self.OUT_W = xBB + 8, xBQ - xBB - 16
        self.DESC_COL = CI("BR")
        self.DESC_CH = int((xCS - g.x(self.DESC_COL) - 8) / 5.1)
        self.r, self.page_end, self.breaks, self.prev, self.pos, self.cont = self.FIRST, self.FIRST + self.PAGE_ROWS - 1, [], None, {}, 0
        self.fonts = {"h": F(7, b=True), "t": F(7), "m": F(7, i=True), "c": F(7, name="Courier New"), "w": F(7, color="FFC00000"), "": F(7)}
    def _lines(self, lines):
        out = []
        for kind, t in lines:
            ind = {"h": 0, "t": 1, "m": 1, "c": 2, "w": 1, "": 0}[kind]
            width = int(self.DESC_CH * 0.78) - ind * 2 if kind == "c" else self.DESC_CH - ind * 2
            for ln in (textwrap.wrap(t, width) if t else [""]):
                out.append((kind, ind, ln))
        return out
    def write_desc(self, row, lines):
        for k, (kind, ind, ln) in enumerate(self._lines(lines)):
            put(self.ws, row + k, self.DESC_COL + ind, ln, font=self.fonts[kind])
    def y(self, row):
        return self.geo.y(row)
    def arrow_in(self, x, y):
        if self.prev is not None:
            px, py = self.prev
            if abs(px - x) < 1:
                self.cv.line([self.prev, (x, y)])
            else:
                ym = (py + y) / 2
                self.cv.line([self.prev, (px, ym), (x, ym), (x, y)])
    def connector(self, x, y, label):
        d = 18
        self.cv.shape("flowChartConnector", x - d / 2, y, d, d * 0.95, [label], fill="D9D9D9", sz=650)
        return (x, y + d * 0.95)
    def page_break(self, continue_flow):
        if continue_flow:
            self.cont += 1
            lab = "ADFGHJKLMNPQRSTUVW"[self.cont - 1]
            y = self.y(self.r) + 4
            self.arrow_in(self.CX, y)
            self.connector(self.CX, y, lab)
        self.breaks.append(self.page_end)
        self.r = self.page_end + 1
        self.page_end = self.r + self.PAGE_ROWS - 1
        if continue_flow:
            _, b = self.connector(self.CX, self.y(self.r) + 4, lab)
            self.prev = (self.CX, b)
            self.r += 3
    @staticmethod
    def group_h(items, item_h=24):
        return 14 + 6 + len(items) * (item_h + 2) + 6
    def slot_height(self, s):
        k = s["kind"]
        if k == "proc":
            gs = [self.group_h(s[x][1]) for x in ("inp", "out") if s.get(x)]
            return max([self.BH] + [g - 6 for g in gs]) + 18
        if k == "dec":
            return self.DH + (40 if s.get("side") == "error" else 14) + 8
        if k == "split":
            return self.DH + 18 + self.BH + 22
        return 26
    def need_rows(self, s):
        return max(math.ceil(self.slot_height(s) / 11.1), len(self._lines(s.get("desc", []))) + 1)
    def place(self, s, keep=()):
        cv, CX, BW, BH, DW, DH = self.cv, self.CX, self.BW, self.BH, self.DW, self.DH
        rows = self.need_rows(s)
        rows_k = rows + sum(self.need_rows(x) for x in keep)
        if s.get("newpage") and self.r > self.page_end - self.PAGE_ROWS + 4:
            self.page_break(False)
        elif self.r + rows_k > self.page_end - 3:
            self.page_break(self.prev is not None)
        top = self.y(self.r) + 4
        self.write_desc(self.r, s.get("desc", []))
        k = s["kind"]
        if k in ("start", "end"):
            self.arrow_in(CX, top)
            cv.shape("ellipse", CX - 30, top, 60, 18, [s["label"]], fill="D9D9D9", sz=750)
            self.prev = (CX, top + 18) if k == "start" else None
        elif k == "jstart":
            _, b = self.connector(CX, top, s["label"])
            self.prev = (CX, b)
        elif k == "proc":
            self.arrow_in(CX, top)
            bx = CX - BW / 2
            cv.box(bx, top, BW, BH, s["label"], s.get("badge"), sz=750)
            mid = top + BH / 2
            for key, gx, gw, inbound in (("inp", self.IN_X, self.IN_W, True), ("out", self.OUT_X, self.OUT_W, False)):
                if s.get(key):
                    title, items = s[key][:2]
                    kind = s[key][2] if len(s[key]) > 2 else "db"
                    gh = self.group_h(items)
                    cv.group(gx, mid - gh / 2, gw, items, title, kind=kind)
                    cv.line([(gx + gw, mid), (bx, mid)] if inbound else [(bx + BW, mid), (gx, mid)])
            if s.get("jin"):
                side, lab = s["jin"]
                jx = bx + BW + 36 if side == "r" else bx - 36
                self.connector(jx, mid - 9, lab)
                cv.line([(jx - 9, mid), (bx + BW, mid)] if side == "r" else [(jx + 9, mid), (bx, mid)])
            self.pos[s.get("id")] = (bx, top, BW, BH)
            self.prev = (CX, top + BH)
        elif k == "dec":
            self.arrow_in(CX, top)
            dx, my = CX - DW / 2, top + DH / 2
            cv.shape("flowChartDecision", dx, top, DW, DH, s["label"] if isinstance(s["label"], list) else [s["label"]], sz=620)
            if s.get("badge"):
                cv.shape("ellipse", dx + DW - 6, top - 8, 20, 16, [s["badge"]], sz=650)
            side_lab = s.get("side_lab", "N")
            if s.get("side") != "loop":
                cv.text(dx + DW + 2, my - 12, 20, 10, [side_lab], sz=650)
            cv.text(CX + 4, top + DH + 1, 20, 10, [s.get("down", "Y")], sz=650)
            if s.get("side") == "error":
                ex = CX + DW / 2 + 40
                cv.line([(dx + DW, my), (ex, my)])
                cv.shape("rect", ex, my - 13, 80, 26, ["Insert error log"], sz=700)
                cv.line([(ex + 40, my + 13), (ex + 40, my + 24)])
                self.connector(ex + 40, my + 24, "E")
            elif s.get("side") == "jump":
                jx = CX + DW / 2 + 60
                cv.line([(dx + DW, my), (jx - 9, my)])
                self.connector(jx, my - 9, s["jump"])
            elif s.get("side") == "loop":
                tx, ty, tw, th = self.pos[s["loop_to"]]
                lx = self.xP + s.get("loop_x", 18)
                cv.line([(dx, my), (lx, my), (lx, ty + th / 2), (tx, ty + th / 2)])
                cv.text(lx + 2, my - 12, 30, 10, [side_lab], sz=650)
            self.prev = (CX, top + DH)
        elif k == "split":
            self.arrow_in(CX, top)
            dx, my = CX - DW / 2, top + DH / 2
            cv.shape("flowChartDecision", dx, top, DW, DH, [s["label"]], sz=620)
            if s.get("badge"):
                cv.shape("ellipse", dx + DW - 6, top - 8, 20, 16, [s["badge"]], sz=650)
            bw2, lxc, rxc, by = 120, CX - 80, CX + 80, top + DH + 18
            cv.line([(dx, my), (lxc, my), (lxc, by)])
            cv.line([(dx + DW, my), (rxc, my), (rxc, by)])
            cv.text(lxc - 30, my - 12, 30, 10, [s["left_lab"]], sz=650, align="r")
            cv.text(rxc + 2, my - 12, 50, 10, [s["right_lab"]], sz=650)
            cv.shape("rect", lxc - bw2 / 2, by, bw2, BH, s["left"], sz=700)
            cv.shape("rect", rxc - bw2 / 2, by, bw2, BH, s["right"], sz=700)
            jy = by + BH + 12
            cv.line([(lxc, by + BH), (lxc, jy), (CX, jy)], arrow=False)
            cv.line([(rxc, by + BH), (rxc, jy), (CX, jy)], arrow=False)
            self.prev = (CX, jy)
        self.r += rows + 1
    def build(self, slots):
        for i, s in enumerate(slots):
            self.place(s, slots[i + 1:i + 1 + s.get("keep_next", 0)])
        ws, last = self.ws, self.r + 2
        self.breaks.append(last)
        for rr in range(8, last + 1):
            for c, side in [(CI("B"), THIN), (CI("P"), HAIR), (CI("BB"), HAIR), (CI("BQ"), THIN)]:
                _bd(ws.cell(rr, c), left=side)
            _bd(ws.cell(rr, CI("CR")), right=THIN)
        for pe in self.breaks:
            for c in range(CI("B"), CI("CR") + 1):
                _bd(ws.cell(pe, c), bottom=THIN)
        ws.row_breaks = RowBreak()
        for pe in self.breaks[:-1]:
            ws.row_breaks.append(Break(id=pe))
        ws.print_area = f"A1:CS{last}"
        ws.print_title_rows = "1:7"
        ws.page_setup.scale = 80
        return self.cv.items
# ---------------------------------------------------------------- Func Desc
def func_desc(wb, blocks):
    ws = wb["Func Desc"]
    FD = {"sec": proto(ws, "D8"), "th": proto(ws, "D9"), "td": proto(ws, "D10")}
    clear_body(ws, 7, max(ws.max_row, 500))
    geo = Geo(ws, 11.1)
    st = {"r": 8}
    fonts = {"t": F(8), "b": F(8, b=True), "c": F(7, name="Courier New"), "i": F(8, i=True)}
    def db_table(row, cols, table, data):
        rr = row
        for (a, b), t in zip(cols, ["TABLE_NAME", "COLUMN_NAME", "DATA_TYPE", "NULLABLE"]):
            for c in range(CI(a), CI(b) + 1):
                ws.cell(rr, c)._style = copy.copy(FD["th"])
            put(ws, rr, a, t, merge_to=b)
        rr += 1
        for name, typ, nul, key in data:
            for (a, b), v in zip(cols, [table, name, typ, nul]):
                for c in range(CI(a), CI(b) + 1):
                    ws.cell(rr, c)._style = copy.copy(FD["td"])
                    if key == "JOIN":
                        ws.cell(rr, c).fill = YELLOW
                put(ws, rr, a, v, merge_to=b)
            rr += 1
        box_border(ws, row, rr - 1, CI(cols[0][0]), CI(cols[-1][1]))
        return rr
    def grid(cols, rows):
        r = st["r"]
        for a, b, t in cols:
            for c in range(CI(a), CI(b) + 1):
                ws.cell(r, c)._style = copy.copy(FD["th"])
            put(ws, r, a, t, merge_to=b)
        r0 = r
        r += 1
        for row in rows:
            widths = [max(1, int((geo.x(CI(b) + 1) - geo.x(CI(a))) / 4.4)) for a, b, _ in cols]
            wrapped = [textwrap.wrap(str(v), w) or [""] for v, w in zip(row, widths)]
            n = max(len(x) for x in wrapped)
            for k in range(n):
                for (a, b, _), lines in zip(cols, wrapped):
                    put(ws, r + k, a, lines[k] if k < len(lines) else None, font=F(7))
            for (a, b, _) in cols:
                for c in range(CI(a), CI(b) + 1):
                    _bd(ws.cell(r, c), top=THIN)
            r += n
        for a, b, _ in cols:
            vline(ws, r0, r - 1, CI(a))
        vline(ws, r0, r - 1, CI(cols[-1][1]), right=True)
        for c in range(CI(cols[0][0]), CI(cols[-1][1]) + 1):
            _bd(ws.cell(r - 1, c), bottom=THIN)
        st["r"] = r + 1
    L4 = [("D", "O"), ("P", "AA"), ("AB", "AM"), ("AN", "AQ")]
    R4 = [("AV", "BG"), ("BH", "BS"), ("BT", "CE"), ("CF", "CI")]
    for b in blocks:
        t = b[0]
        if t == "sec":
            st["r"] += 1
            put(ws, st["r"], "D", b[1], FD["sec"]); st["r"] += 1
        elif t in ("text", "bold", "italic"):
            for ln in textwrap.wrap(b[1], 150) or [""]:
                put(ws, st["r"], "E", ln, font=fonts[{"text": "t", "bold": "b", "italic": "i"}[t]]); st["r"] += 1
        elif t == "code":
            for ln in b[1]:
                put(ws, st["r"], "E", ln, font=fonts["c"]); st["r"] += 1
            st["r"] += 1
        elif t == "grid":
            grid(b[1], b[2])
        elif t == "db":
            items = b[1]
            for k in range(0, len(items), 2):
                pair = items[k:k + 2]
                ends = [db_table(st["r"], side, tbl, cols) for (tbl, cols, cap), side in zip(pair, (L4, R4))]
                rr = max(ends)
                for (tbl, cols, cap), side in zip(pair, (L4, R4)):
                    if cap:
                        put(ws, rr, side[0][0], cap, font=F(7, i=True))
                st["r"] = rr + 2
    last = st["r"] + 1
    box_border(ws, 7, last, CI("B"), CI("CX"))
    set_rows(ws, 7, last)
    ws.print_area = f"A1:CZ{last + 1}"
    ws.print_title_rows = "1:6"
# ---------------------------------------------------------------- Data Map
def data_map(wb, blocks):
    ws = wb["Data Map"]
    ROWS = {k: [copy.copy(ws.cell(k, c)._style) for c in range(1, CI("CS") + 1)] for k in (9, 10, 11, 12, 13)}
    M10 = [("K", "AD"), ("AS", "BE"), ("BF", "BN"), ("BO", "BS"), ("BT", "CA"), ("CB", "CS")]
    M11 = [("B", "Q", 0), ("R", "S", 1), ("T", "AD", 1), ("AH", "AI", 1), ("AJ", "AT", 1), ("AU", "CB", 1), ("CC", "CS", 0)]
    M12 = [("B", "J"), ("K", "Q"), ("CC", "CM"), ("CN", "CS")]
    M13 = [("B", "J"), ("K", "Q"), ("R", "S"), ("AH", "AI"), ("AU", "CB"), ("CC", "CM"), ("CN", "CS")]
    clear_body(ws, 8, max(ws.max_row, 700), c1=CI("DZ"))
    def style_row(row, key):
        for c, s in enumerate(ROWS[key], 1):
            ws.cell(row, c)._style = copy.copy(s)
    r = 9
    for b in blocks:
        style_row(r, 9)
        put(ws, r, "B", b["title"], font=Font(name="Calibri", sz=8, b=True)); r += 1
        style_row(r, 10)
        for a, z in M10:
            ws.merge_cells(f"{a}{r}:{z}{r}")
        for a, v in [("B", "DB/File Name :"), ("K", b["src"]), ("AH", "DB/File Name :"), ("AS", b["dst"]),
                     ("BF", "Update/Insert"), ("BO", b["op"]), ("BT", "Description"), ("CB", b["desc"])]:
            ws[f"{a}{r}"].value = v
        r += 1
        style_row(r, 11); style_row(r + 1, 12)
        for a, z, two in M11:
            ws.merge_cells(f"{a}{r}:{z}{r + two}")
        for a, z in M12:
            ws.merge_cells(f"{a}{r + 1}:{z}{r + 1}")
        for a, v in [("B", "Key"), ("R", "No"), ("T", "Field"), ("AH", "No."), ("AJ", "Field"),
                     ("AU", "Edit/Calculation Description"), ("CC", "Key")]:
            ws[f"{a}{r}"].value = v
        for a, v in [("B", "Field"), ("K", "Value"), ("CC", "Field"), ("CN", "Value")]:
            ws[f"{a}{r + 1}"].value = v
        r += 2
        keys, src, dest, dkeys = b["keys"], b["src_fields"], b["dest"], b.get("dkeys", [])
        for i in range(max(len(keys), len(src), len(dest), len(dkeys))):
            style_row(r, 13)
            for a, z in M13:
                ws.merge_cells(f"{a}{r}:{z}{r}")
            if i < len(keys):
                ws[f"B{r}"].value, ws[f"K{r}"].value = keys[i]
            if i < len(src):
                ws[f"R{r}"].value, ws[f"T{r}"].value = src[i]
            if i < len(dest):
                ws[f"AH{r}"].value, ws[f"AJ{r}"].value, ws[f"AU{r}"].value = dest[i]
            if i < len(dkeys):
                ws[f"CC{r}"].value, ws[f"CN{r}"].value = dkeys[i]
            r += 1
        r += 2
    for rr in range(8, r + 1):
        _bd(ws.cell(rr, CI("B")), left=THIN); _bd(ws.cell(rr, CI("CS")), right=THIN)
    for c in range(CI("B"), CI("CS") + 1):
        _bd(ws.cell(r, c), bottom=THIN)
    set_rows(ws, 8, r)
    ws.print_area = f"A1:CS{r + 1}"
    ws.print_title_rows = "1:7"
    ws.page_setup.scale = 68
# ---------------------------------------------------------------- Logging Message
def logging_msg(wb, logs):
    ws = wb["Logging Message"]
    S = [[copy.copy(ws.cell(k, c)._style) for c in range(1, CI("CV") + 1)] for k in (9, 10, 11)]
    M = [("B", "D"), ("E", "S"), ("T", "AK"), ("AL", "AP"), ("AQ", "AY"), ("AZ", "BX"), ("BY", "CV")]
    clear_body(ws, 9, max(ws.max_row, 500), c1=CI("CW"))
    r = 9
    for no, cause, typ, lines0 in logs:
        lines = [x for ln in lines0 for x in textwrap.wrap(ln, 52, subsequent_indent="      ")]
        n = max(len(lines), 2) + 1
        for k in range(n):
            sty = S[0] if k == 0 else (S[2] if k == n - 1 else S[1])
            for c, s in enumerate(sty, 1):
                ws.cell(r + k, c)._style = copy.copy(s)
            for a, z in M:
                ws.merge_cells(f"{a}{r + k}:{z}{r + k}")
        ws[f"B{r}"].value = no + ("." if not no[-1].isdigit() else "")
        ws[f"E{r}"].value, ws[f"T{r}"].value, ws[f"AL{r}"].value = "Event information", cause, typ
        for k, ln in enumerate(lines):
            ws[f"AZ{r + k}"].value = ln
        if typ == "Info":
            ws[f"BY{r}"].value = "System : Inform user through log message"
        else:
            ws[f"BY{r}"].value = "System : Insert error log, STATUS = FAILED"
            ws[f"BY{r + 1}"].value = "User : Check the e-mail, click [Re-send last Sync]"
            ws[f"BY{r + 1}"].font = F(8)
        r += n
    for c in range(CI("B"), CI("CV") + 1):
        _bd(ws.cell(r - 1, c), bottom=THIN)
    set_rows(ws, 9, r)
    ws.print_area = f"A1:CV{r}"
    ws.row_breaks = RowBreak()
# ---------------------------------------------------------------- safety + main
def excel_safe(path):
    """Drop invalid defined names and orphan sheetView selections (Excel 'repair' prompt)."""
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
def build(doc, template, out):
    wb = prepare(template, doc)
    shapes = {}
    gen_desc(wb, doc, shapes)
    shapes["Func Flow"] = FlowBuilder(wb).build(doc["slots"])
    func_desc(wb, doc["func_desc"])
    data_map(wb, doc["data_map"])
    logging_msg(wb, doc["logs"])
    wb.save(out)
    inject(out, shapes)
    excel_safe(out)
    openpyxl.load_workbook(out)
    return out
if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("doc", sys.argv[1])
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    print("saved", build(mod.DOC, sys.argv[2], sys.argv[3]))
