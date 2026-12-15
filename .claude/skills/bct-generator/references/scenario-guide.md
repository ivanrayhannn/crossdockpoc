# Writing BCT scenarios

## Choose the columns

- **Operation Variation**: every function in scope (screen, upload batch, calculation batch, interface,
  RPA, report). A function no scenario touches shows a red 0 in the Coverage row.
- **Data Variation**: the conditions that change what the system does, grouped. Good groups have 2 to 4
  values that exclude each other (status Candidate / Active / Inactive; value lower / higher / same; date
  range over / under the limit; user TMMIN / Supplier; file valid / invalid).
- For abnormal cases add groups such as:
  - **Interface Result**: Success / target system failed / bot not started / timeout.
  - **Change Timing**: edit twice before send / change back to the sent value / edit after send.
  - **Input**: valid / invalid format / missing master data / duplicate.

## Normal scenarios

One per main business path, in the order of the business flow: register master data, activate, send,
change each key value (lower, higher, same), add / remove / move, deactivate, calculate, create the
transaction, inquire / download. Expected Result is OK with what the user and the target system show.

## Abnormal scenarios (checklist)

Go through each item for every function in scope and keep the ones that apply.

| Kind | Example | Usual expectation |
|---|---|---|
| Invalid input / file | wrong template, text in a number field, mandatory field empty | NG: message, nothing saved |
| Missing master data | part or destination not registered | NG: message, nothing saved |
| Out of range / limit | date range over 180 days, quantity 0 or negative | NG: message |
| Authority | supplier user sees only own data, no edit button | OK limited or NG message |
| Interface failure | target system rejects, robot fails a row | NG: failed rows listed, e-mail FAILED, later steps stop |
| Process not started | bot or job did not start | NG: notification, manual re-run |
| Recovery | re-send / re-run after a failure | OK: already-done rows count as OK, nothing duplicated |
| Repeated change | edit twice before sending | OK: only the last value is sent |
| Undo | change back to the sent value, add then remove | OK: nothing to send |
| Change during / after send | edit after sending, before the re-send | OK: the change waits for the next send |
| Nothing to do | send with no change, status that is never sent | OK: no file, info message |
| Order / dependency | step B before step A, file order wrong | NG or the system orders it |
| Period boundary | change at month end, rollover with pending rows | OK per the period rule |
| Data not found | inquiry or download with no matching data | OK: info message "data not found" |

## Wording

- Scenario: a business action, "Remove a destination (allocation 0), then Sync", not "Click button X".
- Expected detail (matrix): the business outcome in one sentence, e.g. "Part is activated and synced to AP POLE
  and GTOPAS." The technical checks (table, file, message) belong in the script of the scenario.
- Mark only the data values the scenario really sets, and every function it passes through.
- Unknown rule: write what is known and end with "(to confirm)". Do not guess codes or messages.
