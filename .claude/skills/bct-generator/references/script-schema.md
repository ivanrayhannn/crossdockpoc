# BCT script JSON (one workbook per scenario)

`scripts/build_bct_script.py` fills `assets/bct_script_template.xlsx`, the layout of the "ST_BCT_Script_..."
documents: sheets **Revision**, **Test Script**, **Evidence**, **Data Preparation**.

```json
{
 "project": "Crossdock NSP", "phase": "ST", "block": "ST", "document": "BCT",
 "author": "FID) Rayhan", "created": "2026-12-15", "version": "0.1",
 "file_prefix": "ST_BCT_Script_Crossdock",
 "scripts": [
  {"no": "1.2", "name": "Activate part and send it to AP POLE and GTOPAS for the first time",
   "preparation": ["Candidate part with destination mapping in DB NSP", "Destination master in DB NSP"],
   "steps": [
    {"section": "Data Preparation"},
    {"function": "Data part in DB NSP",
     "procedure": ["- Check data on table", "  TB_M_PART_CANDIDATE", "Condition:", "  PART_NO = '81110-0KA20'"],
     "checking": ["- Check the part and its destinations"],
     "expected": ["- PART_STATUS = 0 (Candidate)"]},
    {"section": "Execution"},
    {"function": "Cross Dock Part Master Screen (XD01)",
     "procedure": ["- Click [Edit]", "- Change Part Status to Active", "- Click [Save]"],
     "checking": ["- Check the information message"],
     "expected": ["- \"81110-0KA20 updated successfully.\""], "evidence": true}
   ],
   "data": [
    {"title": "Data part in DB NSP", "table": "TB_M_PART_CANDIDATE", "note": "optional line",
     "columns": ["PART_NO", "PERIOD", "PART_STATUS"], "rows": [["81110-0KA20", "202612", "0"]]}
   ]}
 ]
}
```

| Key | Notes |
|---|---|
| no | Scenario No. of the BCT matrix (e.g. 1.2); also in the file name |
| name | Scenario text of the matrix; Function Name in the header is "no name" |
| preparation | Up to 4 lines in the Preparation box |
| steps | In order. `{"section": ...}` writes a section row (Data Preparation, Execution). A step has function, procedure, checking, expected and evidence (default true) |
| lines | "- text" = bullet, "  text" = indented (table names, conditions), other = plain. Long lines wrap inside their column |
| evidence | Numbered Evidence 1..n in the Test Script and on sheet Evidence (a block every 36 rows to paste the screenshot) |
| data | Blocks on sheet Data Preparation: preparation data and expected rows. Use the real table and column names of the ERD |
| revisions | Optional list of {rev, author, date, desc}; default one row "1st created document" |

Rules for the content:
- Steps alternate checks of data (table + condition, as in the reference) and actions on screens, batches,
  robots or e-mails. Every step that shows something to the tester has an evidence.
- Data rows follow the ERD: column names, codes (for example PART_STATUS 0 / 1 / 2) and key formats.
- Expected lines are concrete: value, message text with its number, file and order. Unknown: "(to confirm)".
