---
name: "uiss-generator"
description: Generate TMAP-standard UISS (UI Specification Sheet) Excel documents — UISS-Screen, UISS-Report and UISS-Batch — from a meeting summary, MoM/notulen, requirement notes, or an existing FSD/BRD/spec, in the exact template format. Use this skill whenever the user wants to create, draft, fill, or update a UISS, screen/report specification, batch or interface specification (integration between tables, systems or DBs, file interfaces, staging-to-base loads, scheduled jobs), item description, data edit mapping, or display/logging message list — including converting an FSD into UISS format and Indonesian requests like "buat UISS dari summary meeting", "masukkan FSD ini ke format UISS", "bikin UISS batch untuk interface antar sistem" — even if they don't say "UISS" but want a Toyota/TMAP-format screen, report or batch spec in Excel.
---

# UISS Generator

Turns meeting outcomes into a UISS workbook that already follows the TMAP template: same sheets,
header block, grid, colours, table columns and wording conventions. The heavy lifting (template
copying, pagination, wrapping, diagrams) is done by `scripts/build_uiss.py`; your job is to turn
the meeting content into a good JSON spec and to be honest about what the meeting did not decide.

## What you need from the user

- **Meeting summary** (pasted text or a file). It may be in Indonesian; the document is always
  written in **English** (the template language). Keep codes, table names and business terms as given.
- **Screenshots/mockups** for Screen Layout (and report layout images for UISS-Report). The user
  supplies these; never draw or fabricate a UI. If none were attached, build the document with the
  placeholder and ask for them at the end.
- Header facts: project name, Screen/Report ID + name, author. Use what the conversation gives;
  otherwise `TBD`.

If the summary covers several screens/reports, produce one workbook per Screen ID / Report ID.
Modals/pop-ups that belong to a screen stay in that screen's workbook (as screen modes, item
sections and layout images); separate sub-menus/pages get their own workbook.
A screen **upload** (Excel/CSV import) is documented twice: the UI in the UISS-Screen and the
backend (template, temp table, validation, saving, log) in its own UISS-Batch — follow
`references/uiss-batch-guide.md` §11 for the split and the recommended backend pattern.

## Converting an existing FSD / spec

An FSD is usually richer than a meeting summary, so the job is re-arranging, not inventing:
- Screen index / screen states → Screen Mode rows and Screen Layout pages (pick the states a
  reviewer needs: initial, result, empty, each modal, error/validation states — not every variant).
- Field specification → Item Description (one row per element, grouped by section).
- Business rules → Operation Description steps, Validation column and E/D logic. Keep the FSD IDs
  (`BR-04`, `MSG-07`, `OP-02`) in the text so reviewers can trace every line back.
- Messages / tooltips / empty states → Display Message (FSD message IDs go in CAUSE; MSG ID stays
  `TBD` until the project assigns real IDs).
- Open points → mention them where they apply (`… TBD (OP-06)`) and list them again in your reply.
- Screenshots embedded in the FSD: extract them with
  `python3 <skill-dir>/scripts/extract_images.py <fsd.xlsx|docx> -o /home/claude/img`
  (xlsx pictures are named after the screen ID found in column A above them, e.g. `P01.png`).
- Physical table/field names the FSD does not give → logical names plus `(TBD)`; never invent them.

## Workflow

1. **Read the inputs** (summary, attachments). Decide the type per function: `screen` (user
   interface), `report` (printed/exported report), or `batch` (no UI: job, interface, integration
   between tables or systems/DBs, file in/out, staging → base load).
2. **Read the guide** for that type before drafting — it says what each sheet must contain and how
   it is phrased:
   - Screen → `references/uiss-screen-guide.md`
   - Report → `references/uiss-report-guide.md`
   - Batch → `references/uiss-batch-guide.md`
   - JSON format for all three → `references/spec-schema.md`
3. **Map meeting content to sheets.** Typical mapping:
   purpose/background → Objective · actions & buttons discussed → Button Function + Button Control ·
   "when X then the screen shows/locks Y" → Screen Mode · fields, filters, columns → Item Description ·
   save/update/history rules → Data Edit Mapping · business rules, calculations, step-by-step
   process → Operation Description · error/confirmation cases → Display Message · audit/batch/
   interface logs → Logging Message · report parameters → Report Generation Keys.
   For batch: source/target systems, files and tables → Input/Output · trigger, schedule, grouping
   → extra Gen Desc tables · step-by-step job logic → Functional Flow (diagram + numbered steps) ·
   validation rules → Functional Description · every insert/update → one Data Map block · every
   failure/start/end event → Logging Message. Define every table the batch writes (transaction,
   temp, history, log) in the spec key `tables`, and list every column of those tables in the Data Map
   (`references/uiss-batch-guide.md` §12).
4. **Fill gaps the right way.** A UISS is reviewed by users and developers, so a confident wrong
   value is worse than a visible gap:
   - Facts nobody stated (table/field names, lengths, MSG IDs, file paths, unclear rules) → `"TBD"`.
   - TMAP standard behaviour may be filled without asking: standard button functions, the standard
     CRUD messages and IDs in the screen guide §12, format notation, sort order labels, E/D logic
     that follows directly from the described modes. Mention notable assumptions in your reply.
   - Keep the meeting's intent; don't add features that were not discussed.
5. **Write the spec** to `/home/claude/<function-id>_spec.json`.
6. **Build**:
   ```bash
   python3 <skill-dir>/scripts/build_uiss.py /home/claude/<id>_spec.json \
       -o /mnt/user-data/outputs/UISS_Screen_<ID>.xlsx      # UISS_Report_<ID> / UISS_Batch_<ID>
   ```
   `<skill-dir>` is the folder containing this SKILL.md. The script prints the sheets created, a
   count of `TBD` cells per sheet and, for batch specs with `tables`, `data_map_missing_columns`
   (any entry there means the Data Map is incomplete: add the columns and rebuild).
7. **Look at the result** before delivering — render and view at least Gen Desc, Item Desc and any
   sheet with a diagram or long text:
   ```bash
   cd /mnt/skills/public/xlsx/scripts && python3 -c "from office.soffice import run_soffice; \
   run_soffice(['--headless','--convert-to','pdf','--outdir','/home/claude','/mnt/user-data/outputs/UISS_Screen_<ID>.xlsx'])"
   pdftoppm -r 70 -png /home/claude/UISS_Screen_<ID>.pdf /home/claude/page
   ```
   Fix the spec and rebuild if something reads badly. Common fixes: a flowchart that renders tiny
   (too many nodes, or a long LR chain) → split it into two diagrams of ≤ 10 nodes; a Data Map
   destination description that shrinks to unreadable → shorten it to the trigger
   (`Edit part data modal - [Save]`) and move detail to Operation Description.
8. **Deliver**: `present_files` with the workbook, then a short reply in the user's language:
   what was generated (sheets, number of items/messages), key assumptions, and an **Open
   Questions** list grouped by sheet for every `TBD` — phrased so the user can forward it to the
   business user or developer. Ask for missing screenshots here.

## Updating an existing UISS

If the user uploads a filled UISS and new meeting notes: read the workbook (pandas/openpyxl, or
`.xls` via `pd.read_excel(engine="xlrd")`), rebuild the spec from it, apply the changes, append a
revision row (e.g. `0.1` → `0.2`, describing what changed), and regenerate. Tell the user that
hand-drawn Excel shapes from the old file are not carried over (diagrams are regenerated as new editable shapes,
screenshots must be re-attached if they were embedded).

## Notes

- Output is `.xlsx`. If the user needs legacy `.xls`, convert with LibreOffice
  (`run_soffice(['--headless','--convert-to','xls', ...])`).
- Flowcharts are native Excel shapes laid out by Graphviz: flowchart boxes, decisions, DB/file symbols and
  connectors glued to the shapes, so the user can move boxes and edit text in Excel. A pair of opposite
  edges (A to B and B to A) becomes one two-headed arrow with both labels; edges going back up become
  loops. Raw `{"dot": ...}` specs fall back to an image.
- Every section is one sheet that grows downwards (page-sized blocks with print breaks; header rows repeat
  on every printed page) - no `(2)` continuation sheets. Screen Layout prints one screenshot per page.
- Header fields on every sheet except Title and Page are formulas referring to the Revision sheet, so
  project/function/dates are maintained once in Revision. The Revision sheet carries the document name
  (e.g. UISS-Screen) and its own title "Revision Historical Record".
- Templates live in `assets/` (cleaned copies of the official guide files, example sheets removed).
- The Excel file properties Author and Last Modified By are always set to `ivanrayhan` by the build
  script (`FILE_AUTHOR` in `build_uiss.py`). This is file metadata only; the `created_by` header field
  in the spec is separate and still follows the conversation.
