# Handover: Crossdock (NSP) documents and prototype

Status on 4-Dec-2026 (latest updates up to 7-Dec: see `MIGRATION.md`), for continuing the work in another Claude account. Everything needed is in this repository; the chat
history and the claude.ai artifacts of the old account do not move. Read this file, `history.md` (project history and
decisions, Indonesian) and `prepare_code/README.md` first.

## 1. What is where

| What | Where |
|---|---|
| UISS (Excel) XD01–XD15 | `deliverables/function_list_v2/uiss/` (built from `specs/*_spec.json`) |
| UISS as Markdown, tables, messages | `prepare_code/uiss/`, `prepare_code/tables.md`, `prepare_code/messages.md` |
| One knowledge file (sync, staging, RPA, SQL) | `prepare_code/knowledge/Crossdock_Sync_RPA_Knowledge.md` |
| DB Structure, ERD (built) | `deliverables/function_list_v2/erd/Crossdock_DB_Structure.xlsx`, `Crossdock_ERD.xlsx` |
| Final ERD (2-Dec, Visual Paradigm PDF) | `deliverables/function_list_v2/erd/final/` (PDF, text, `erd_final.json`, ERD / LDM diagram script) |
| Concept ERD of the team (27-Nov, before the final) | `deliverables/function_list_v2/erd/latest/Crossdock_ERD_4.xlsx` |
| Staging tables / views proposal | `deliverables/function_list_v2/erd/proposal_staging_sync/Proposal_Tables_Staging_Per_Target.xlsx` |
| SQL: tables, SP, views, queries | `prepare_code/sql/crossdock_staging_sync.sql` |
| SQL: test data for SSMS, get queries per OPERATION_TYPE | `prepare_code/sql/crossdock_staging_simulation.sql`, `crossdock_staging_get_by_operation_type.sql` |
| Column mapping staging → AP POLE files / GTOPAS screen | `deliverables/function_list_v2/erd/proposal_staging_sync/Column_Mapping_Staging_To_Upload.xlsx`, `prepare_code/rpa/Column_Mapping_Staging_To_Upload.md` |
| RPA step documents XD06 / XD07 | `deliverables/user_guide/XD06_RPA_Steps_GTOPAS.xlsx`, `XD07_RPA_Steps_AP_POLE.xlsx`, `prepare_code/rpa/*.md` |
| AP POLE template LLM9Q910 | `deliverables/user_guide/ap_pole_img/LLM9Q910_template.xls` |
| Simulations (HTML) | `deliverables/function_list_v2/erd/proposal_staging_sync/simulation/` |
| Simulation sources (engine, steps, views) | `.../simulation/src/` (`python3 build_pages.py`) |
| SQL Studio sources | `.../simulation/sql_studio/` |
| UISS change highlights, Delivery Note / Case Label DOCK | `deliverables/function_list_v2/uiss/changes/` |
| Web prototype (React, GitHub Pages) | `app/` → https://ivanrayhannn.github.io/crossdockpoc/ |

Web menus for the staging work: Master > Crossdock Master Setting, Master > Staging Sync SQL (SQL Studio),
Master > Staging Upload Files (simulation per OPERATION_TYPE, ERD / LDM).

## 2. How to build

```bash
bash deliverables/function_list_v2/build_all_v2.sh               # all UISS from the specs + prepare_code (md, knowledge)
python3 deliverables/function_list_v2/specs/merge_xd01_hand.py   # XD01 is hand-tidied: merge the generated text into it
python3 deliverables/uiss_specs/clean_uiss_xlsx.py <xlsx...>      # after building UISS workbooks
python3 deliverables/function_list_v2/erd/build_dbstructure.py   # DB Structure
python3 deliverables/function_list_v2/erd/build_erd.py           # ERD
python3 deliverables/function_list_v2/erd/proposal_staging_sync/build_table_proposal_v2.py
python3 deliverables/function_list_v2/erd/proposal_staging_sync/build_staging_sql.py       # -> prepare_code/sql/crossdock_staging_sync.sql
python3 deliverables/function_list_v2/erd/proposal_staging_sync/build_column_mapping.py
cd deliverables/function_list_v2/erd/proposal_staging_sync/simulation
python3 src/build_pages.py                                        # the three simulation pages + web copy
node dump_stg_flow.cjs && python3 build_stg_flow_xlsx.py          # full flow Excel
node dump_files_per_ot.cjs && python3 build_files_per_ot.py       # Simulation_Files_Per_Operation_Type.xlsx
cd sql_studio && node gen_data.cjs && python3 build_sql_studio.py # SQL Studio + SSMS script + web copy
cd deliverables/user_guide && python3 render_rpa.py && python3 build_rpa_steps.py          # RPA step documents
cd app && npm ci && npm run build                                 # web prototype (CI runs the same on every PR)
```

A spec change is a new script `deliverables/function_list_v2/specs/apply_DDMM*.py`, added at the end of the chain in
`build_all_v2.sh` (latest: `apply_2611d.py`). Tools used: Python 3 with openpyxl / Pillow, LibreOffice (`soffice`),
poppler (`pdftoppm`), graphviz (`dot`, `neato`), Node with Playwright (checks and dumps), sqlglot (SQL parse check).

## 3. Decisions in force (staging sync to AP POLE and GTOPAS)

- Three staging tables: `TB_H_STG_APPOLE_KANBAN` (LLM9Q910), `TB_H_STG_APPOLE_EXPORT` (LLM9Q880), `TB_H_STG_GTOPAS` (WVJA5204).
- `SP_STG_WRITE` at every save: one row with SYNC_STATUS 0 per key; a new change updates it, a change back to the value
  sent deletes it; a sent row (1) never changes. Kanban OPERATION_TYPE 1 Max down, 2 up, 3 same, 4 never sent,
  5 destinations only (header ACTION KEEP, not uploaded).
- [Sync] (`SP_STG_SYNC`): rows 0 → 1 with SYNC_DT = time of the click; no run ID column. GTOPAS Next period waits for the
  Period Rollover (`SP_STG_ROLLOVER`). Re-send = MAX(SYNC_DT).
- The robots use a read-only DB user and read views only: `V_APPOLE_UPLOAD_KANBAN`, `V_APPOLE_UPLOAD_EXPORT`,
  `V_GTOPAS_CROSSDOCK`. Nothing is written back to NSP; the result is an e-mail.
- Parent flow: GTOPAS rows in the run → XD06 first, XD07 only on success; else XD07 only. Files: 1 EXPORT_PRE → 2 KANBAN → 3 EXPORT_POST.
- EFFECTIVE_MONTH_YEAR is not stored: the views make MM/YYYY from PERIOD; the robot splits it into Effective Month and
  Effective Year (two template columns).
- Kanban Max Allowance Qty is left empty in the file; Kanban Part No. keeps the "-" for now.
- Delivery Note and Case Label (ASN Inquiry) get the DOCK code; the dock code is stored in the System Master.

- Decision 7-Dec: the web follows the final ERD as it is. Staging PK = business key + ACTION (no STG_ID): a new change of a key
  writes the row of its PK again, also a sent row; the view orders Export rows by ACTION (DELETE, EDIT, ADD). The web pages
  (Crossdock Master Setting, Staging Sync SQL, Staging Upload Files) and the simulation engine follow it; a destination going up
  can be uploaded before one going down and AP POLE then rejects the file (shown in the simulation). The documents (SQL file,
  UISS, DB Structure, Excel simulations) still describe the STG_ID design.

## 4. Open points

1. `MAX_ALLOWANCE_QTY` is still a column of `TB_H_STG_APPOLE_KANBAN` and `V_APPOLE_UPLOAD_KANBAN` but is not sent: remove or keep.
2. Final ERD (2-Dec) against the documents: staging PK = business key + ACTION (no STG_ID: a second change of a key after
   a [Sync] gives the same PK), SYNC_DT type date, BUYER_PD varchar(2), columns added by the tool, SYNC_* still on
   `TB_M_PART_CANDIDATE`. Listed in the simulation page, Data model > Points to check. The SQL / UISS / DB Structure are
   not aligned to the final ERD yet.
3. To confirm with AP POLE: Part No. with or without "-" in LLM9Q910 (the template sample has none); empty cells blank or one space.
4. TOPAS Order Type 3 or * on GTOPAS (FB-203); screenshot of the GTOPAS register (ADD) screen.
5. The SQL files were checked with a parser only, never run on SQL Server.

## 5. Conventions

- Replies to the user in Indonesian; documents in English (plain words, short sentences, no filler).
- The user is a Business System Analyst (UR, business flow, UI, FSD / BRD / TSD, test strategy).
- Changes in UISS revisions: one row per change with date and "FID Rayhan"; renames are not highlighted as changes.
- Work on a `claude/...` branch, open a PR, merge when the build check is green.
