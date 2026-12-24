-- =====================================================================================================
-- LLM9Q910  Cross Dock Kanban Part Master Report  (SQL Server / T-SQL)
-- Template : LLM9Q910_Kanban_Report_<yyyymmddhhmmss>-TemplateUpload.xlsx, Sheet1
--            Row 1 title "Cross Dock Kanban Part Master Report", row 3 header (28 columns A..AB),
--            data from row 4. Month / Year / Operator ID / Part No. / Part Name are text;
--            Shipping Box Qty, Max Shipping Box Qty, Max Allowance Qty are numbers ('#,##0').
--            Columns I..AB (Packing/Pallet Type .. Outer-Qty) have no source in the user mapping and are
--            not in the ERD: returned NULL.
-- Source   : AP POLE Kanban staging of one sync run (XD07), final ERD
--            (deliverables/function_list_v2/erd/final/erd_final.json)
--            TB_H_STG_APPOLE_KANBAN k  only source (no master join)
-- Mapping: user mapping file 2026-12-24. Operator ID = default value 'P6'; Part Name and Max Allowance Qty
--            ("auto selection" / "auto calculation") are filled by the target system on upload: NULL.
--            Decisions and assumptions: README.md in this folder.
-- =====================================================================================================
DECLARE @SYNC_DT          DATE        = NULL;   -- SYNC_DT of the run; NULL = last run (MAX SYNC_DT, SYNC_STATUS 1)
DECLARE @PART_NO          VARCHAR(15) = NULL;   -- NULL = all; with "-", LIKE pattern allowed
DECLARE @STATUS_CANDIDATE VARCHAR(1)  = 'C';    -- DR codes C / A / I; Candidate parts are not in AP POLE
DECLARE @OPERATOR_ID      VARCHAR(20) = 'P6';   -- user mapping 2026-12-24: default value

SELECT
    SUBSTRING(k.PERIOD, 5, 2)                          AS [Effective Month],
    LEFT(k.PERIOD, 4)                                  AS [Effective Year],
    @OPERATOR_ID                                       AS [Operator ID],            -- default value 'P6' (user mapping 2026-12-24)
    k.PART_NO                                          AS [Part No.],               -- with "-" (5-5)
    CAST(NULL AS VARCHAR(50))                          AS [Part Name],              -- auto-filled by system on upload (user mapping 2026-12-24)
    k.SHIPPING_BOX_QTY                                 AS [Shipping Box Qty],
    k.MAX_SHIPPING_BOX_QTY                             AS [Max Shipping Box Qty],   -- stored value, also Inactive
    CAST(NULL AS INT)                                  AS [Max Allowance Qty],      -- auto-filled by system on upload (user mapping 2026-12-24)
    CAST(NULL AS VARCHAR(20))                          AS [Packing/Pallet Type],    -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Recv Area Code],         -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Location No],            -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Recv Contain Box Code],  -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Store],                  -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Inner 1-PKG Part No.],   -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Inner 1-Location],       -- TODO: not in ERD
    CAST(NULL AS INT)                                  AS [Inner 1-Qty],            -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Inner 2-PKG Part No.],   -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Inner 2-Location],       -- TODO: not in ERD
    CAST(NULL AS INT)                                  AS [Inner 2-Qty],            -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Inner 3-PKG Part No.],   -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Inner 3-Location],       -- TODO: not in ERD
    CAST(NULL AS INT)                                  AS [Inner 3-Qty],            -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Inner M-PKG Part No.],   -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Inner M-Location],       -- TODO: not in ERD
    CAST(NULL AS INT)                                  AS [Inner M-Qty],            -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Outer-PKG Part No.],     -- TODO: not in ERD
    CAST(NULL AS VARCHAR(20))                          AS [Outer-Location],         -- TODO: not in ERD
    CAST(NULL AS INT)                                  AS [Outer-Qty]               -- TODO: not in ERD
FROM  TB_H_STG_APPOLE_KANBAN k
WHERE k.SYNC_STATUS    = '1'
  AND k.SYNC_DT = COALESCE(@SYNC_DT,
                           (SELECT MAX(r.SYNC_DT)
                            FROM  (SELECT x.SYNC_DT FROM TB_H_STG_APPOLE_EXPORT x WHERE x.SYNC_STATUS = '1'
                                   UNION ALL
                                   SELECT y.SYNC_DT FROM TB_H_STG_APPOLE_KANBAN y WHERE y.SYNC_STATUS = '1') r))
  AND k.OPERATION_TYPE <> '5'                                        -- header row KEEP (only destinations changed)
  AND (k.PART_STATUS IS NULL OR k.PART_STATUS <> @STATUS_CANDIDATE)  -- Active and Inactive are shown
  AND (@PART_NO IS NULL OR k.PART_NO LIKE @PART_NO)
ORDER BY
    LEFT(k.PERIOD, 4)          DESC,
    SUBSTRING(k.PERIOD, 5, 2)  DESC,
    k.PART_NO;
GO
