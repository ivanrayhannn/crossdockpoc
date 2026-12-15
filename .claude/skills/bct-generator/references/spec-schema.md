# BCT spec JSON

```json
{
 "title": "Crossdock NSP - BCT Scenario Matrix",
 "note": "optional line under the title",
 "blank_rows": 60,
 "lists": {"result": ["OK", "NG"], "exec_status": ["Not Yet", "On Progress", "Done", "Pending"],
           "actual": ["Match expectation", "Not match"], "type": ["Normal", "Abnormal"]},
 "guide_notes": ["optional extra lines for sheet Guide"],
 "data_variation": [
  {"group": "Part Status", "values": ["Candidate", "Active", "Inactive"]}
 ],
 "operation_variation": ["XD01 Cross Dock Part Master Screen", "XD07 RPA Cross Dock Master to AP POLE"],
 "data_sets": [
  {"name": "Set A", "title": "New parts", "columns": ["PART_NO", "MAX"], "rows": [["DUMMY-001", 20]]}
 ],
 "scenarios": [
  {"type": "Normal", "scenario": "Activate part, then Sync", "pic": "", "test_data": "Set A",
   "expected": "OK", "expected_detail": "AP POLE Kanban ADD. E-mail SUCCESS.",
   "data": ["Active"], "ops": ["XD01", "XD07"],
   "status": "", "actual": "", "actual_detail": "", "test_date": "", "evidence": "", "remark": ""}
 ]
}
```

| Key | Required | Notes |
|---|---|---|
| title | yes | Row 1 of the matrix and sheet Guide |
| data_variation | yes | Groups in display order; each value becomes one rotated column |
| operation_variation | yes | "ID Name"; the first word is the ID used in `ops` and must be unique |
| scenarios[].data | | Data values. When a value name exists in two groups write "Group: Value" |
| scenarios[].ops | | Operation IDs |
| scenarios[].type | | One of `lists.type`; default the first (Normal) |
| scenarios[].expected | | One of `lists.result` |
| scenarios[].test_data | | A `data_sets[].name`; drop-down in the sheet |
| status / actual / ... | | Normally empty; status defaults to the first `exec_status` |
| lists | | Overrides the drop-down values. The Done count uses "Done" when present; Match / Not match use the first / last `actual` |
| blank_rows | | Minimum rows with borders and drop-downs (default 60) |

`--check` reports every unknown value, operation, type, result or data set, one line per problem.
