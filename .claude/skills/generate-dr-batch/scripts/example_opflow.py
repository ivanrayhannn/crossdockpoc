def opflow(cv, X0, Y0, W):
    gw = int(W * 0.36); lx, rx = X0 + 12, X0 + W - gw - 12; gl, gr = lx + gw, rx
    g1 = cv.group(lx, Y0 + 10, gw, ["TB_H_STG_GTOPAS"], "NSP (Staging)", item_h=26)
    pa = Y0 + 16
    cv.shape("rect", rx, pa, gw, 30, ["Power Automate", "CDX_SYNC_PARENT"], sz=700)
    cv.line([(gl, pa + 15), (gr, pa + 15)])
    cv.text(gl + 2, pa - 10, gr - gl - 4, 22, ["[Sync] / Rollover", "SYNC_DT"], sz=600, align="ctr", anchor="b")
    y6 = pa + 80
    cv.shape("rect", rx, y6, gw, 30, ["RPA XD06 (GTOPAS)"], sz=700)
    cv.line([(rx + gw / 2, pa + 30), (rx + gw / 2, y6)])
    cv.group(lx, y6 - 14, gw, [["WVJA5204", "Crossdock Master"]], "GTOPAS", item_h=26)
    cv.line([(rx, y6 + 15), (gl, y6 + 15)])
    return y6 + 60
