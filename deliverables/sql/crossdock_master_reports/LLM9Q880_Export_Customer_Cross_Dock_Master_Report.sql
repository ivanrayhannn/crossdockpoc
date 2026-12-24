-- =====================================================================================================
-- LLM9Q880  Export Customer Cross Dock Master Report  (SQL Server / T-SQL)
-- Template : LLM9Q880_Export_Customer_Cross_Dock_Master_Report_<yyyymmddhhmmss>.xls, Sheet1
--            Row 1 title "Export Customer Cross Dock Master Report", row 3 header, data from row 4.
--            Month / Year / Part No. / Buyer-PD / Order Type / Transport Code are text;
--            Shipping Box Qty, Max Shipping Box by Part No., Max Shipping Box (RCS), Max Allowance Qty are
--            numbers ('#,##0'). An empty cell of the template is returned as NULL.
-- Source   : AP POLE Export staging of one sync run (XD07), final ERD
--            (deliverables/function_list_v2/erd/final/erd_final.json)
--            TB_H_STG_APPOLE_EXPORT e  main source: one row per part + destination + order type + action
--            TB_H_STG_APPOLE_KANBAN k  same run, only to split EXPORT_PRE / EXPORT_POST (derived kd)
--            TB_M_PART_CANDIDATE    p  LEFT JOIN, only for PART_STATUS (filter "Candidate not shown"):
--                                      the Export staging has no part status column
-- Mapping: user mapping file 2026-12-24. Columns marked "auto selection" in that file are filled by the
--            target system on upload and are returned NULL. Decisions and assumptions: README.md.
-- =====================================================================================================
DECLARE @SYNC_DT          DATE        = NULL;   -- SYNC_DT of the run; NULL = last run (MAX SYNC_DT, SYNC_STATUS 1)
DECLARE @FILE_NO          INT         = NULL;   -- NULL = all; 1 = EXPORT_PRE, 3 = EXPORT_POST
DECLARE @PART_NO          VARCHAR(15) = NULL;   -- NULL = all; with "-", LIKE pattern allowed
DECLARE @STATUS_CANDIDATE VARCHAR(1)  = 'C';    -- DR codes C / A / I; Candidate parts are not in AP POLE
DECLARE @TRANSPORT_CODE   VARCHAR(4)  = '2';    -- user decision 3: always '2'

SELECT
    SUBSTRING(e.PERIOD, 5, 2)                                         AS [Effective Month],
    LEFT(e.PERIOD, 4)                                                 AS [Effective Year],
    e.PART_NO                                                         AS [Part No.],   -- with "-" (5-5)
    CAST(NULL AS INT)                                                 AS [Shipping Box Qty],               -- auto-filled by system on upload (user mapping 2026-12-24)
    CAST(NULL AS INT)                                                 AS [Max Shipping Box by Part No.],   -- auto-filled by system on upload (user mapping 2026-12-24)
    CONCAT(LEFT(e.DEST_CODE, 5), '-', SUBSTRING(e.DEST_CODE, 6, 2))   AS [Buyer-PD],   -- 9715352 -> 97153-52
    e.ORDER_TYPE                                                      AS [Order Type],
    @TRANSPORT_CODE                                                   AS [Transport Code],
    CASE WHEN e.ACTION = 'DELETE' THEN 0
         ELSE e.MAX_SHIPPING_BOX_PCS END                              AS [Max Shipping Box (RCS)],   -- stored value, also Inactive
    CAST(NULL AS INT)                                                 AS [Max Allowance Qty],              -- auto-filled by system on upload (user mapping 2026-12-24)
    CAST(NULL AS VARCHAR(20))                                         AS [Packing/Pallet Type]   -- user mapping: blank (TODO: not in ERD)
FROM       TB_H_STG_APPOLE_EXPORT e
LEFT JOIN  TB_M_PART_CANDIDATE    p
       ON  p.PART_NO = e.PART_NO
      AND  p.PERIOD  = e.PERIOD
LEFT JOIN (SELECT k.PART_NO, k.PERIOD, k.SYNC_DT,
                  MAX(CASE WHEN k.OPERATION_TYPE = '1' THEN 1 ELSE 0 END) AS IS_DOWN   -- Max goes down
           FROM   TB_H_STG_APPOLE_KANBAN k
           WHERE  k.SYNC_STATUS = '1'
           GROUP BY k.PART_NO, k.PERIOD, k.SYNC_DT) kd
       ON  kd.PART_NO = e.PART_NO
      AND  kd.PERIOD  = e.PERIOD
      AND  kd.SYNC_DT = e.SYNC_DT
WHERE  e.SYNC_STATUS = '1'
  AND  e.SYNC_DT = COALESCE(@SYNC_DT,
                            (SELECT MAX(r.SYNC_DT)
                             FROM  (SELECT x.SYNC_DT FROM TB_H_STG_APPOLE_EXPORT x WHERE x.SYNC_STATUS = '1'
                                    UNION ALL
                                    SELECT y.SYNC_DT FROM TB_H_STG_APPOLE_KANBAN y WHERE y.SYNC_STATUS = '1') r))
  AND  (p.PART_STATUS IS NULL OR p.PART_STATUS <> @STATUS_CANDIDATE)   -- Active and Inactive are shown
  AND  (@FILE_NO IS NULL OR (CASE WHEN ISNULL(kd.IS_DOWN, 0) = 1 THEN 1 ELSE 3 END) = @FILE_NO)
  AND  (@PART_NO IS NULL OR e.PART_NO LIKE @PART_NO)
ORDER BY
    CASE WHEN ISNULL(kd.IS_DOWN, 0) = 1 THEN 1 ELSE 3 END,   -- EXPORT_PRE before EXPORT_POST
    LEFT(e.PERIOD, 4)          DESC,                          -- Effective Year, newest first (sample)
    SUBSTRING(e.PERIOD, 5, 2)  DESC,                          -- Effective Month, newest first (sample)
    e.PART_NO,
    CASE e.ACTION WHEN 'DELETE' THEN 1 WHEN 'EDIT' THEN 2 WHEN 'ADD' THEN 3 ELSE 4 END,
    e.DEST_CODE,
    e.ORDER_TYPE;
GO
