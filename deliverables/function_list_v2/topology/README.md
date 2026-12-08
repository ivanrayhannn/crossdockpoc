# System topology: Crossdock Master sync NSP -> GTOPAS (XD06) and AP POLE (XD07)

Picture of the systems and the data / control flow of the sync, as decided up to 7-Dec-2026 (UISS XD06 1.4, XD07 1.6,
final ERD). The SFTP option of 18-Oct is no longer in force: both targets are updated by Power Automate RPA.

| File | Content |
|---|---|
| `Crossdock_Sync_Topology.png` | System-level summary picture (3600 x 1800 px); the detail is in this README |
| `Crossdock_Sync_Topology.xlsx` | Topology in the Excel format of the team template (zones External Environment, Application Server, Others, Database Server, Target System; icons from the template; IP / URL in red to fill). Built by `build_topology_xlsx.py`, icons in `icons/` |
| `Crossdock_Sync_Topology.pptx` | Editable PowerPoint slide (16:9): native shapes, lines and text boxes |
| `Crossdock_Sync_Topology.drawio` | The same diagram for diagrams.net (draw.io), editable |
| `build_topology.py` | Builder (Pillow); run from the repo root: `python3 deliverables/function_list_v2/topology/build_topology.py` |

## Flow in the picture

1. **NSP master maintenance** (XD01 screen, XD02 / XD03 upload, XD05 batch) updates the master tables and calls
   `SP_STG_WRITE` at every Save: the change is written in the format of the target to `TB_H_STG_APPOLE_KANBAN` (file
   LLM9Q910), `TB_H_STG_APPOLE_EXPORT` (file LLM9Q880) and `TB_H_STG_GTOPAS` (screen WVJA5204), SYNC_STATUS 0.
2. **[Sync (n)] / [Re-send last Sync]** (D/S) runs `SP_STG_SYNC`: rows 0 -> 1 with SYNC_DT = time of the click, then NSP
   starts the Power Automate parent flow with that SYNC_DT (how: HTTP call or a run table, open point). The **Period
   Rollover** (XD05 process 3, day 1 at 00:10) runs `SP_STG_ROLLOVER` for the GTOPAS rows of the new Current period.
3. **Parent flow CDX_SYNC_PARENT** (cloud flow): scenario 1 (run has GTOPAS rows) XD06 first, XD07 only when XD06 is
   SUCCESS; scenario 2 XD07 only; ROLLOVER XD06 only. It collects the STATUS of the child flows and sends one e-mail per run.
4. **XD06 desktop flow CDX_XD06_GTOPAS** reads `V_GTOPAS_CROSSDOCK` (read-only DB user, `SYNC_STATUS = 1 AND SYNC_DT =
   :sync_dt`) and adds / deletes the rows on GTOPAS Crossdock Master WVJA5204 (Depot 01).
5. **XD07 desktop flow CDX_XD07_APPOLE** reads `V_APPOLE_UPLOAD_EXPORT` / `V_APPOLE_UPLOAD_KANBAN`, fills the stored
   templates and uploads 1 EXPORT_PRE -> 2 KANBAN -> 3 EXPORT_POST on AP POLE Common File Upload WLM98010; the result is
   visible on WLM9Q890 (Kanban) and WLM9Q860 (Export). A rejected file stops the run.
6. Nothing is written back to NSP; the D/S Team gets the e-mail and clicks [Re-send last Sync] after a FAILED run.

Context only (dashed): the existing inbound sync from GTOPAS through the DB Surrounding (XD04, XD08, XD13).

## Open points shown
- How [Sync] starts the parent flow (HTTP call or a run table watched by the flow).
- TOPAS Order Type 3 or * on GTOPAS (FB-203).
- Which AP POLE Report Type (LM9Q870 / LM9Q900) takes which template (LLM9Q880 / LLM9Q910).

Sources: `prepare_code/uiss/XD06_*.md`, `XD07_*.md`, `prepare_code/rpa/*.md`, `prepare_code/knowledge/Crossdock_Sync_RPA_Knowledge.md`.
