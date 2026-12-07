# Migration to another Claude account (state 7-Dec-2026)

Read this first in the new account, then `HANDOVER.md` (map of the repository, build commands, all decisions) and
`history.md` (project history, Indonesian). Everything is in the GitHub repository `ivanrayhannn/crossdockpoc`, branch `main`.
The chat, the claude.ai artifacts and the account settings of the old account do not move.

## 1. Steps in the new account

1. Connect the same GitHub account and start a Claude Code session on `ivanrayhannn/crossdockpoc`.
2. Set the personal preferences again: Business System Analyst (User Requirement, business flow, UI, FSD / BRD / TSD, test
   strategy); replies in Indonesian, documents in English.
3. Paste the first message of section 2.
4. Optional: upload `prepare_code/knowledge/Crossdock_Sync_RPA_Knowledge.md` as Project knowledge.
5. The artifacts of the old account stay there. Share them from the old account (Share menu) if they are still needed; the
   same pages are in the repository and on the web prototype (section 4).

## 2. First message for the new session

```
Lanjutkan proyek Crossdock NSP. Baca dulu MIGRATION.md, HANDOVER.md dan history.md di root repo.
Saya Business System Analyst; balas dalam Bahasa Indonesia, dokumen dalam Bahasa Inggris.
Kerja di branch claude/..., buat PR, merge kalau CI hijau.
```

## 3. Latest updates (4-Dec to 7-Dec)

| Date | PR | What changed |
|---|---|---|
| 4-Dec | #214 | Simulation sources moved into the repo (`.../simulation/src/`, `build_pages.py`, Playwright checks); `HANDOVER.md`. |
| 7-Dec | #215 | Final ERD (2-Dec, Visual Paradigm PDF) stored in `deliverables/function_list_v2/erd/final/` with its 14 tables as JSON; ERD, LDM and "Points to check" in the page Staging Upload Files. |
| 7-Dec | #216 | **Web follows the final ERD as it is** (decision of the user, 7-Dec): staging engine, Staging Upload Files, SQL Studio and Crossdock Master Setting. |
| 7-Dec | (new account) | **Documents follow the final ERD** ("the ERD is the most correct"): SQL files, UISS (apply_0712.py), DB Structure, ERD / proposal workbooks, column mapping, RPA steps, Excel simulations, knowledge file. |

### Decision 7-Dec: the web follows the final ERD as it is

- Staging tables of the final ERD: `TB_H_STG_APPOLE_KANBAN` (PK PART_NO, PERIOD, ACTION), `TB_H_STG_APPOLE_EXPORT`
  (PK PERIOD, PART_NO, DEST_CODE, BUYER_PD, ORDER_TYPE, ACTION), `TB_H_STG_GTOPAS` (PK PERIOD, P_NO, DESTINATION_CODE, ACTION).
  No STG_ID.
- One row per PK: a new change of a key writes the row of its PK again, also a sent row (SYNC_STATUS back to 0, the sent
  value is gone). One unsent row per key; an unsent row of the key with another ACTION is replaced.
- [Sync]: SYNC_STATUS 0 → 1 with SYNC_DT = time of the click (GTOPAS: Current period only).
- View `V_APPOLE_UPLOAD_EXPORT`: ROW_ORDER from ACTION (DELETE 1, EDIT 2, ADD 3), then DEST_CODE. Known result: when one
  destination goes down and another goes up (both EDIT), the order follows DEST_CODE, so AP POLE can reject the file; the
  simulation shows it (scenarios "Max goes down" and "One [Sync] with several parts", full flow step 3).
- Export columns of the ERD: PART_NO (with "-", FK), NSP_PART_NO (assumed: part number of the file, without "-"),
  BUYER_PD, TRANSPORT_CODE, MAX_SHIPPING_BOX_PCS. GTOPAS keeps the column `TB_M_PART_CANDIDATE_DESTORDER_TYPE` of the ERD.

### Where the decision lives in the code

| Part | File |
|---|---|
| Staging rules of all simulation pages | `deliverables/function_list_v2/erd/proposal_staging_sync/simulation/src/engine.js` (`upsert`, `spKanban`, `spExport`, `view`) |
| Page Staging Upload Files (tables, views, Data model) | `.../simulation/src/staging_to_files/` → `python3 src/build_pages.py` |
| SQL Studio of the web (DDL, views, data, queries from the final ERD) | `.../simulation/sql_studio/build_sql_studio_erd.py` (after `node gen_data.cjs`) |
| Crossdock Master Setting (three staging tables, [Sync]) | `app/src/features/crossdock/staging.ts` |
| Final ERD data | `deliverables/function_list_v2/erd/final/erd_final.json` (`build_final_diagrams.py`) |
| ERD columns with descriptions (used by the SQL, UISS, DB Structure, proposal workbook) | `deliverables/function_list_v2/erd/final/erd_tables.py` |
| SQL Server files (tables, SP, views; SSMS data; get queries) | `.../proposal_staging_sync/build_staging_sql.py`, `.../sql_studio/build_sql_studio_erd.py` |
| UISS change of 7-Dec | `deliverables/function_list_v2/specs/apply_0712.py` (in `build_all_v2.sh`) |

After a change: `python3 src/build_pages.py`, `node gen_data.cjs && python3 build_sql_studio_erd.py`, raise `?v=` in
`app/src/features/stagingSql/StagingSqlPage.tsx`, `cd app && npm run build`.

## 4. Where to look

- Web prototype: https://ivanrayhannn.github.io/crossdockpoc/ (Master > Crossdock Master Setting, Staging Sync SQL,
  Staging Upload Files).
- Simulation pages: `deliverables/function_list_v2/erd/proposal_staging_sync/simulation/*.html`.
- Final ERD: `deliverables/function_list_v2/erd/final/Entity_Relationship_Diagram_ERD_xdock_20261202_1.pdf`.

## 5. Open

1. Final ERD points to confirm with the team (the documents follow the ERD as it is): SYNC_DT type `date` (needs the time to tell two
   [Sync] of one day apart), BUYER_PD varchar(2) (value 9722D-10 has 8 characters), columns added by Visual Paradigm
   (TB_M_PART_CANDIDATE_DESTORDER_TYPE, duplicated PK columns), SYNC_STATUS / SYNC_DT / SYNC_MESSAGE still on TB_M_PART_CANDIDATE,
   PK of TB_H_PART_CANDIDATE (PART_NO, PERIOD, EVENT_TYPE) allows one row per event type only.
2. ASN tables of the ERD not in the UISS yet: TB_R_INSTRUCTION_H / _D (UISS XD09 / XD10 use TB_T_INSTRUCTION_H / _D),
   TB_R_PART_MAD_RESULT (UISS XD05: TB_R_PART_DAD_RESULT), TB_T_PART_CANDIDATE / _DEST (upload temp tables).
3. Still open from before: `MAX_ALLOWANCE_QTY` not sent; Part No. with or without "-" in LLM9Q910; TOPAS Order Type 3 or *;
   screenshot of the GTOPAS register screen; SQL never run on SQL Server.
