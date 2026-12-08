"""Full-width Data Structure tables for the UR screen specs (replaces the engine's two-column data_structure).
Use in a spec:  import ur_ds; ur_ds.install()
Table dict: title, rows, heads (default FIELD / TYPE / LENGTH / NULLABLE / KEY / MEANING), widths (fractions),
note, yellow (default True for table definitions, False when heads are given)."""
import sys

DEF_HEADS = ["FIELD", "TYPE", "LENGTH", "NULLABLE", "KEY", "MEANING"]
DEF_W = [0.26, 0.10, 0.06, 0.08, 0.04, 0.46]


def install():
    eng = sys.modules["__main__"]
    if not hasattr(eng, "build"):
        return
    g = eng.__dict__
    CI, put, bd, box, fit, wrapn, F = g["CI"], g["put"], g["bd"], g["box"], g["fit"], g["wrapn"], g["F"]
    THIN, YEL, Border, Alignment, Geo, clear, style_range = (g["THIN"], g["YEL"], g["Border"], g["Alignment"], g["Geo"],
                                                            g["clear"], g["style_range"])
    RowBreak = g["RowBreak"]
    copy = g["copy"]

    def data_structure(wb, D):
        ws = wb.copy_worksheet(wb["Data Map"])
        ws.title = "Data Structure"
        clear(ws, 6, 900, CI("CY"))
        ws.print_title_rows = None
        style_range(ws, 6, "B", "CW", copy.copy(wb["Gen Desc"]["B6"]._style))
        put(ws, 6, "B", D.get("ds_title", "8. Data Structure"), merge="CW")
        ws.row_dimensions[6].height = 15.75
        for r_ in (2, 3, 4):
            for c in ws[r_]:
                if c.value == "Data Mapping":
                    c.value = "Data Structure"
        geo = Geo(ws, 11.1)
        c0, c1 = CI("D"), CI("CU")
        x0, x1 = geo.x(c0), geo.x(c1 + 1)

        def spans(fr):
            # column boundaries closest to the wanted fractions
            out, start = [], c0
            acc = 0.0
            for i, f in enumerate(fr):
                acc += f
                if i == len(fr) - 1:
                    end = c1
                else:
                    target = x0 + acc * (x1 - x0)
                    end = start
                    while end < c1 and geo.x(end + 2) <= target + 4:
                        end += 1
                    while geo.x(end + 1) - geo.x(start) < 30 and end < c1:
                        end += 1
                out.append((start, end))
                start = end + 1
            return out

        def table(r, t):
            heads = t.get("heads", DEF_HEADS)
            fr = t.get("widths") or (DEF_W if heads == DEF_HEADS else [1.0 / len(heads)] * len(heads))
            cols = spans(fr)
            yellow = t.get("yellow", "heads" not in t)
            put(ws, r, c0 - 1, t["title"], font=F(8, b=True)); r += 1
            for (a, z), h in zip(cols, heads):
                for c in range(a, z + 1):
                    ws.cell(r, c).border = Border(top=THIN, bottom=THIN)
                put(ws, r, a, h, font=F(8, b=True, i=True), merge=z)
                bd(ws.cell(r, a), left=THIN); bd(ws.cell(r, z), right=THIN)
            r += 1
            for row in t["rows"]:
                n = 1
                for (a, z), v in zip(cols, row):
                    w = (geo.x(z + 1) - geo.x(a)) / 6.0
                    n = max(n, len(wrapn(v, int(w))))
                for (a, z), v in zip(cols, row):
                    for c in range(a, z + 1):
                        if yellow:
                            ws.cell(r, c).fill = YEL
                        ws.cell(r, c).border = Border(top=THIN, bottom=THIN)
                    put(ws, r, a, v, font=F(8), merge=z)
                    ws.cell(r, a).alignment = Alignment(vertical="top", wrap_text=True)
                    bd(ws.cell(r, a), left=THIN); bd(ws.cell(r, z), right=THIN)
                ws.row_dimensions[r].height = max(11.1, 10.5 * n + 1)
                r += 1
            if t.get("note"):
                put(ws, r, c0, t["note"], font=F(8, i=True)); r += 1
            return r + 1

        r = 8
        for t in D["data_structure"]:
            r = table(r, t)
        for t in D.get("ds_notes", []):
            put(ws, r, "C", t, font=F(8, i=True)); r += 1
        r += 1
        box(ws, 6, r, "B", "CW")
        ws.print_area = f"A1:CW{r + 1}"
        ws.row_breaks = RowBreak()
        fit(ws, 0)

    eng.data_structure = data_structure
