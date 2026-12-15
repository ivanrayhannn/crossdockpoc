---
name: "bct-generator"
description: Generate a BCT (Business Continuity Test) scenario matrix in Excel and one BCT test script document per scenario ("ST_BCT_Script": Revision, Test Script steps with Condition/Procedure, Checking, Expected Result and Evidence, Data Preparation from the ERD tables), the end-to-end business scenario test list with Normal and Abnormal scenarios, Data Variation and Operation Variation marked with "O", Expected Result OK / NG, execution columns (Execution Status, Actual Result, Test Date, Evidence, Defect) and a Data Test sheet. Use this skill whenever the user wants a BCT, BCT scenario / BCT matrix, end-to-end test scenarios, business scenario test, integration or UAT scenario matrix, "skenario BCT", "skenario abnormal / abnormality", "test matrix seperti NSP Batch 3", "script BCT per scenario", "dokumen script test", or wants to turn a function list, UISS, FSD, flow or meeting notes into a list of end-to-end test scenarios, even if they don't say "BCT".
---

# BCT Generator

A BCT (Business Continuity Test) proves that a whole business flow works end to end: screens, batches,
uploads and interfaces together, with realistic data. The workbook follows the layout of the reference
"NSP Batch 3 CR BCT Scenario" (sheet Scenario Matrix + Data Test):

| Column group | Header colour | Content |
|---|---|---|
| No, Scenario, Type, PIC, Test Data | grey | one row = one end-to-end scenario; Type = Normal / Abnormal |
| Expected Result | grey | Result OK / NG + Detail Result (what the tester must see) |
| Data Variation | orange | data conditions, grouped (group in row 4, value rotated in row 5), marked "O" |
| Operation Variation | green | functions the scenario passes through (screen, batch, report, interface), marked "O" |
| Execution | blue | Execution Status, Actual Result (Match expectation / Not match) + Detail, Test Date, Evidence, Remark / Defect No |

Extras the builder adds: drop-downs, counts (Total, Done, Normal, Abnormal, Match, Not match) above the
header, a **Coverage** row under the table (scenarios per column, red when 0), print setup A3 landscape.

## Inputs

- What is under test: function list (IDs + names), UISS / FSD / flow, or meeting notes. Indonesian is fine;
  the workbook is written in English (short plain sentences).
- Known rules of the system (validations, interface order, failure handling). Use only rules found in the
  sources; when a rule is not known, write the Expected Result as far as known and end it with "(to confirm)".
- Optional: PIC names, test data (part numbers, orders), an existing BCT to extend.

## Workflow

1. **Read** `references/scenario-guide.md` (how to choose variations and write Normal and Abnormal
   scenarios, with the abnormality checklist) and `references/spec-schema.md` (the JSON format).
2. **Columns**: list the Operation Variation (one per function, "ID Name") and the Data Variation groups
   (the business conditions that change the result). Add abnormal groups such as Interface Result or
   Change Timing when the flow has interfaces or staged changes.
3. **Scenarios**: write the Normal flows first (one per main business path), then the Abnormal ones from the
   checklist. Each scenario: business action, Type, Test Data set, Expected OK / NG + detail, data values,
   operations.
4. **Data Test**: one set per kind of data (valid master data, changes, invalid files). Use clearly dummy
   values unless the user gives real ones.
5. **Build**:
   ```bash
   python3 scripts/build_bct.py spec.json --check            # validate names and values
   python3 scripts/build_bct.py spec.json BCT_Scenario.xlsx   # with scenarios
   python3 scripts/build_bct.py spec.json BCT_Blank.xlsx --blank
   ```
   The build prints the columns no scenario covers. Add a scenario for each, or tell the user why it is out
   of scope.
6. **Scripts per scenario** (when asked): read `references/script-schema.md`, write one script per matrix
   row with the same No. and name: data checks and actions as steps, Data Preparation blocks with the real
   ERD tables, columns and codes (read the ERD / DB structure of the project first), then
   ```bash
   python3 scripts/build_bct_script.py scripts.json OUT_DIR          # one ST_BCT_Script_<no>_-_<name>.xlsx each
   python3 scripts/build_bct_script.py scripts.json --check
   ```
7. **Report**: number of Normal / Abnormal scenarios, the gaps, and the expected results marked
   "(to confirm)".

## Example

`assets/example_spec.json`: Crossdock NSP (13 functions XD01 to XD15, 10 Normal + 12 Abnormal scenarios,
Data Test sets A to E). Start from it when the user's system is similar. The Crossdock scripts are built by
`deliverables/bct/build_bct_scripts.py` of the crossdockpoc repo (a good model of steps and ERD data).

## Rules

- One row tests one business path. Do not merge two independent checks into one row; do not split one
  end-to-end flow into screen steps.
- Expected Result Detail in the matrix is the business outcome in one sentence, for example "Part is
  activated and synced to AP POLE and GTOPAS." Tables, files, codes and messages go in the script.
- Expected NG means the system must stop the action (validation, error message, failed interface).
  An Abnormal scenario can still expect OK when the system must absorb the unusual case (edit twice, undo,
  re-send).
- Leave Execution columns empty (Execution Status "Not Yet"): the tester fills them.
- Never invent results, PICs or evidence.
