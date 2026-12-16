-- =====================================================================================================
-- XD05 DAD Volume Calculation: backend stored procedures (draft, T-SQL style, not tested)
--
-- Source of the rules : DR XD05 (deliverables/dr_uiss/DR_XD05_UISS_Batch_DADVolumeCalculation.xlsx, Func Flow / Data Map /
--                       Logging Message) as the web runs it on 16-Dec-2026 (app/src/features/crossdock/calcBatch.ts runXd05,
--                       staging.ts gtopasRollover); description in deliverables/web_spec/XD05_DADVolumeCalculation_Web.md.
-- Tables / columns    : final ERD (2-Dec-2026), as it is: no STG_ID / UPLOAD_ID / SYNC_RUN_ID, staging PK = business key +
--                       ACTION. TB_M_SYSTEM (SYSTEM_TYPE, SYSTEM_CD, SYSTEM_VALUE) as the DR sheet TB_M_SYSTEM.
--
-- Procedures
--   SP_XD05_DAD_CALCULATION   XD05 itself (scheduler every month, parameters Process ID / Username DADCalc).
--   SP_XD05_LOG               Log Header / Log Detail of the batch (TB_R_LOG_H / TB_R_LOG_D: column names TBD).
--   SP_STG_GTOPAS_MONTH_CHANGE GTOPAS rows of the Next period at the month change (decision 15-Dec), called by the end-of-month
--                             job (XD06 / XD07 RUN_TYPE SCHEDULE) before it takes the rows. Not in the DR.
--
-- Where the web differs from the DR text (decisions)
--   - XD05 writes no TB_H_STG_GTOPAS row (DR AZ162-AZ179). GTOPAS of N+1 comes from SP_STG_GTOPAS_MONTH_CHANGE (15-Dec).
--
-- Open points kept as the DR / web for now (marked "OPEN n" below, numbers of the web document section 5)
--   OPEN 1  AVG_MAD = AVG of the demand rows (Data Map AZ21); the DR Simulation divides by 6 months (Q9, DR kept 15-Dec).
--   OPEN 2  7 months are read (N-6 to N), NUM_OF_MONTH = 6.
--   OPEN 3  Every destination with demand is written (the Simulation note keeps only the active destinations).
--   OPEN 4  Rounding: the ERD columns CASE_DAY / PCS_DAY / PERCENTAGE / MAX_SHIPPING_BOX_PCS are integers; ROUND(x, 0) here.
--   OPEN 5  The TB_M_PART_CANDIDATE_DEST rows of PERIOD N are deleted (Func Flow CA106), maybe a typo for N+1.
--   OPEN 6  Export staging: the DR map has no Case/Day field; MAX_SHIPPING_BOX_PCS carries CASE_DAY as in the web.
--   OPEN 7  Kanban OPERATION_TYPE can be NULL and Export SYNC_DT is filled: no run takes these rows (Q5).
--   OPEN 8  Inactive part: Export ADD with the split Case/Day (decision 1 asks Case/Day 0; not built yet).
--   OPEN 9  SYNC_STATUS of an inserted N+1 master row is copied from N.
-- =====================================================================================================

GO

-- -----------------------------------------------------------------------------------------------------
-- Log of the batch (DR Logging Message). Table and column names of the log are TBD in the project.
-- -----------------------------------------------------------------------------------------------------
CREATE PROCEDURE SP_XD05_LOG
  @PROCESS_ID BIGINT,
  @MSG_ID     VARCHAR(5),
  @MSG_TYPE   VARCHAR(10),          -- Info / Error
  @MSG_TEXT   VARCHAR(500),
  @USER_LOGIN VARCHAR(20)
AS
BEGIN
  SET NOCOUNT ON;
  INSERT INTO TB_R_LOG_D (PROCESS_ID, SEQ_NO, MSG_ID, MSG_TYPE, MSG_TEXT, CREATED_BY, CREATED_DT)
  SELECT @PROCESS_ID, ISNULL(MAX(SEQ_NO), 0) + 1, @MSG_ID, @MSG_TYPE, @MSG_TEXT, @USER_LOGIN, GETDATE()
  FROM   TB_R_LOG_D WHERE PROCESS_ID = @PROCESS_ID;
END
GO

-- -----------------------------------------------------------------------------------------------------
-- XD05 DAD Volume Calculation
-- -----------------------------------------------------------------------------------------------------
CREATE PROCEDURE SP_XD05_DAD_CALCULATION
  @PROCESS_ID   BIGINT,
  @USER_LOGIN   VARCHAR(20) = 'DADCalc',
  @SYSTEM_MONTH VARCHAR(6)  = NULL          -- Param.SystemMonth (N), default the month of today
AS
BEGIN
  SET NOCOUNT ON;
  SET XACT_ABORT ON;

  DECLARE @N        VARCHAR(6) = ISNULL(@SYSTEM_MONTH, FORMAT(GETDATE(), 'yyyyMM'));
  DECLARE @N_DATE   DATE       = DATEFROMPARTS(LEFT(@N, 4), RIGHT(@N, 2), 1);
  DECLARE @N1       VARCHAR(6) = FORMAT(DATEADD(MONTH,  1, @N_DATE), 'yyyyMM');   -- N+1
  DECLARE @N_PREV   VARCHAR(6) = FORMAT(DATEADD(MONTH, -1, @N_DATE), 'yyyyMM');   -- N-1 (OPERATION_TYPE)
  DECLARE @NOW      DATE       = CAST(GETDATE() AS DATE);                          -- ERD: DATE columns
  DECLARE @NUM_OF_MONTH INT;
  DECLARE @ORDER_TYPES  VARCHAR(50);
  DECLARE @MONTH_FROM   VARCHAR(6);

  -- 1. Start log (TB_R_LOG_H, columns TBD)
  INSERT INTO TB_R_LOG_H (PROCESS_ID, FUNCTION_ID, STATUS, CREATED_BY, CREATED_DT)
  VALUES (@PROCESS_ID, 'XD05', 'PROCESS', @USER_LOGIN, GETDATE());
  EXEC SP_XD05_LOG @PROCESS_ID, '1', 'Info', 'XD05 DAD Volume Calculation is started.', @USER_LOGIN;

  BEGIN TRY
    -- 2. Insert data into table temp
    EXEC SP_XD05_LOG @PROCESS_ID, '2', 'Info', 'Executing Insert data into table temp', @USER_LOGIN;

    -- TB_M_SYSTEM DAD_CALCULATION (DR sheet TB_M_SYSTEM): PERIOD_ACT_DEMAND 6, ORDER_TYPE 'N;S;'
    SELECT @NUM_OF_MONTH = CAST(SYSTEM_VALUE AS INT) FROM TB_M_SYSTEM
    WHERE  SYSTEM_TYPE = 'DAD_CALCULATION' AND SYSTEM_CD = 'PERIOD_ACT_DEMAND';
    SELECT @ORDER_TYPES = SYSTEM_VALUE FROM TB_M_SYSTEM
    WHERE  SYSTEM_TYPE = 'DAD_CALCULATION' AND SYSTEM_CD = 'ORDER_TYPE';
    SET @NUM_OF_MONTH = ISNULL(@NUM_OF_MONTH, 6);
    -- OPEN 2: MONTH_FROM = N - PERIOD_ACT_DEMAND, MONTH_TO = N (Data Map AZ15-AZ17): 7 months are read
    SET @MONTH_FROM = FORMAT(DATEADD(MONTH, -@NUM_OF_MONTH, @N_DATE), 'yyyyMM');

    -- 3. Parts of PERIOD N (every part status)
    SELECT pc.PART_NO, pc.PART_NAME, pc.MIN_MAD, pc.PCS_CASE, pc.MAX_CASE_DAY, pc.TOTAL_PCS_DAY, pc.PART_STATUS,
           pc.SYNC_STATUS, pc.LAST_UPLOAD_ID
    INTO   #PART
    FROM   TB_M_PART_CANDIDATE pc
    WHERE  pc.PERIOD = @N;

    IF NOT EXISTS (SELECT 1 FROM #PART)
    BEGIN
      EXEC SP_XD05_LOG @PROCESS_ID, '3.b', 'Error', 'Error found : Data part master crossdock active not exist', @USER_LOGIN;
      GOTO END_ERROR;
    END
    EXEC SP_XD05_LOG @PROCESS_ID, '3.a', 'Info', 'Executing Data part master crossdock active exist', @USER_LOGIN;

    -- Demand rows of the months read
    SELECT ad.PART_NO, ad.GROUPING_BUYER_CD, ad.GROUPING_PD_CD, ad.ORDER_TYPE_GROUP, ad.DEMAND_MONTH_YEAR, ad.MAD
    INTO   #ADS
    FROM   TB_R_ACTUAL_DEMAND_SUMMARY ad
    WHERE  ad.DEMAND_MONTH_YEAR BETWEEN @MONTH_FROM AND @N;

    -- 4. Calculation data actual demand by Part No (order types of DAD_CALCULATION ORDER_TYPE)
    EXEC SP_XD05_LOG @PROCESS_ID, '4', 'Info', 'Executing Calculation data actual demand by Part No', @USER_LOGIN;

    SELECT p.PART_NO,
           ISNULL(SUM(a.MAD), 0)                       AS TOTAL_MAD,
           ISNULL(AVG(a.MAD), 0)                       AS AVG_MAD,     -- OPEN 1: AVG of the rows (Data Map AZ21)
           p.MIN_MAD,
           p.PART_STATUS                               AS OLD_STATUS,
           CASE WHEN ISNULL(AVG(a.MAD), 0) >= p.MIN_MAD THEN '2' ELSE '1' END AS NEW_STATUS
    INTO   #MAD
    FROM   #PART p
    LEFT JOIN #ADS a
           ON a.PART_NO = p.PART_NO
          AND a.ORDER_TYPE_GROUP IN (SELECT value FROM STRING_SPLIT(@ORDER_TYPES, ';') WHERE value <> '')
    GROUP BY p.PART_NO, p.MIN_MAD, p.PART_STATUS;

    BEGIN TRANSACTION;

    -- TB_R_PART_MAD_RESULT (PK PERIOD, PART_NO): a rerun of the month replaces the row
    DELETE r FROM TB_R_PART_MAD_RESULT r JOIN #MAD m ON m.PART_NO = r.PART_NO WHERE r.PERIOD = @N;
    INSERT INTO TB_R_PART_MAD_RESULT
          (PERIOD, PART_NO, MONTH_FROM, MONTH_TO, NUM_OF_MONTH, TOTAL_MAD, AVG_MAD, MIN_MAD, OLD_STATUS, NEW_STATUS,
           CREATED_BY, CREATED_DT, CHANGED_BY, CHANGED_DT)
    SELECT @N, m.PART_NO, @MONTH_FROM, @N, @NUM_OF_MONTH, m.TOTAL_MAD, m.AVG_MAD, m.MIN_MAD, m.OLD_STATUS, m.NEW_STATUS,
           @USER_LOGIN, @NOW, NULL, NULL
    FROM   #MAD m;

    -- Parts that already have an N+1 row (Kanban ACTION 'EDIT' below)
    SELECT pc.PART_NO INTO #EXIST_N1
    FROM   TB_M_PART_CANDIDATE pc JOIN #MAD m ON m.PART_NO = pc.PART_NO
    WHERE  pc.PERIOD = @N1;

    -- TB_M_PART_CANDIDATE N+1: update the existing row (DR BT31, AZ35-AZ38)
    UPDATE pc
    SET    pc.PART_STATUS = m.NEW_STATUS, pc.LAST_SOURCE = 'CALC', pc.CALC_DT = @NOW,
           pc.CHANGED_BY = @USER_LOGIN, pc.CHANGED_DT = @NOW
    FROM   TB_M_PART_CANDIDATE pc JOIN #MAD m ON m.PART_NO = pc.PART_NO
    WHERE  pc.PERIOD = @N1;

    -- ... else insert a copy of the N row (AO41-AO57, PERIOD AZ47)
    INSERT INTO TB_M_PART_CANDIDATE
          (PART_NO, PERIOD, PART_NAME, MIN_MAD, PCS_CASE, MAX_CASE_DAY, TOTAL_PCS_DAY, PART_STATUS, SYNC_STATUS, SYNC_DT,
           SYNC_MESSAGE, LAST_SOURCE, LAST_UPLOAD_ID, CALC_DT, CREATED_BY, CREATED_DT, CHANGED_BY, CHANGED_DT)
    SELECT p.PART_NO, @N1, p.PART_NAME, p.MIN_MAD, p.PCS_CASE, p.MAX_CASE_DAY, p.TOTAL_PCS_DAY, m.NEW_STATUS,
           p.SYNC_STATUS,                                   -- OPEN 9: copied from N
           NULL, NULL, 'CALC', p.LAST_UPLOAD_ID, @NOW, @USER_LOGIN, @NOW, NULL, NULL
    FROM   #PART p JOIN #MAD m ON m.PART_NO = p.PART_NO
    WHERE  NOT EXISTS (SELECT 1 FROM #EXIST_N1 e WHERE e.PART_NO = p.PART_NO);

    -- TB_H_PART_CANDIDATE (AZ65-AZ77). PK PART_NO, PERIOD, EVENT_TYPE: one CALC row per part and period
    DELETE h FROM TB_H_PART_CANDIDATE h JOIN #MAD m ON m.PART_NO = h.PART_NO
    WHERE  h.PERIOD = @N1 AND h.EVENT_TYPE = 'CALC';
    INSERT INTO TB_H_PART_CANDIDATE
          (PART_NO, PERIOD, EVENT_TYPE, SOURCE, UPLOAD_ID, DEST_CODE, FIELD_NAME, OLD_VALUE, NEW_VALUE, REMARK,
           CREATED_BY, CREATED_DT, CHANGED_BY, CHANGED_DT)
    SELECT m.PART_NO, @N1, 'CALC', 'BATCH', NULL, NULL, 'PART_STATUS', m.OLD_STATUS, m.NEW_STATUS, NULL,
           @USER_LOGIN, @NOW, NULL, NULL
    FROM   #MAD m;

    EXEC SP_XD05_LOG @PROCESS_ID, '4.a', 'Info', 'Executing Succesfully Calculation data actual demand by Part No', @USER_LOGIN;

    -- 4. Calculation data by destination (Func Flow BS88-BX115: every order type of the months read)
    EXEC SP_XD05_LOG @PROCESS_ID, '4', 'Info', 'Executing Calculation data by destination', @USER_LOGIN;

    IF NOT EXISTS (SELECT 1 FROM #ADS)
    BEGIN
      ROLLBACK TRANSACTION;
      EXEC SP_XD05_LOG @PROCESS_ID, '4.b', 'Error', 'Error found : Error Calculation data by destination', @USER_LOGIN;
      GOTO END_ERROR;
    END

    -- Share of each GROUPING_BUYER_CD + GROUPING_PD_CD in the MAD of the part (AZ86-AZ91)
    ;WITH D AS (
      SELECT a.PART_NO, a.GROUPING_BUYER_CD, a.GROUPING_PD_CD, SUM(a.MAD) AS DEST_MAD
      FROM   #ADS a JOIN #PART p ON p.PART_NO = a.PART_NO
      GROUP BY a.PART_NO, a.GROUPING_BUYER_CD, a.GROUPING_PD_CD
    ), T AS (
      SELECT PART_NO, SUM(DEST_MAD) AS PART_MAD FROM D GROUP BY PART_NO
    ), S AS (
      SELECT d.PART_NO, d.GROUPING_BUYER_CD, d.GROUPING_PD_CD,
             CASE WHEN t.PART_MAD = 0 THEN 0 ELSE d.DEST_MAD / t.PART_MAD * 100 END AS PERCENTAGE_X     -- AZ91
      FROM   D d JOIN T t ON t.PART_NO = d.PART_NO
    )
    SELECT s.PART_NO, s.GROUPING_BUYER_CD, s.GROUPING_PD_CD,
           s.GROUPING_BUYER_CD + s.GROUPING_PD_CD                AS DEST_CODE,      -- AZ86 B.1 + B.2
           s.PERCENTAGE_X,
           s.PERCENTAGE_X * p.MAX_CASE_DAY / 100                 AS CASE_DAY_X,     -- AZ89
           s.PERCENTAGE_X * p.MAX_CASE_DAY / 100 * p.PCS_CASE    AS PCS_DAY_X       -- AZ90
    INTO   #DEST
    FROM   S s JOIN #PART p ON p.PART_NO = s.PART_NO;            -- OPEN 3: every destination with demand

    -- OPEN 5: delete the rows of PERIOD = Param.SystemMonth (Func Flow BT104-BT109, CA106) of every part of N
    DELETE dd FROM TB_M_PART_CANDIDATE_DEST dd JOIN #PART p ON p.PART_NO = dd.PART_NO
    WHERE  dd.PERIOD = @N;
    -- N+1 rows with the same key are replaced
    DELETE dd FROM TB_M_PART_CANDIDATE_DEST dd
    JOIN   #DEST d ON d.PART_NO = dd.PART_NO AND d.DEST_CODE = dd.DEST_CODE
    WHERE  dd.PERIOD = @N1 AND dd.ORDER_TYPE = '**';

    INSERT INTO TB_M_PART_CANDIDATE_DEST
          (PART_NO, DEST_CODE, PERIOD, ORDER_TYPE, CASE_DAY, PCS_DAY, PERCENTAGE, CREATED_BY, CREATED_DT, CHANGED_BY, CHANGED_DT,
           TB_M_PART_CANDIDATEPART_NO, TB_M_PART_CANDIDATEPERIOD)
    SELECT d.PART_NO, d.DEST_CODE, @N1, '**',
           CAST(ROUND(d.CASE_DAY_X, 0) AS INT), CAST(ROUND(d.PCS_DAY_X, 0) AS INT), CAST(ROUND(d.PERCENTAGE_X, 0) AS INT),  -- OPEN 4
           @USER_LOGIN, @NOW, NULL, NULL,
           d.PART_NO, @N1                                     -- FK columns added by the ERD tool
    FROM   #DEST d;

    -- TB_H_STG_APPOLE_KANBAN N+1, one row per part (AZ104-AZ126). PK PART_NO, PERIOD, ACTION
    SELECT m.PART_NO,
           CASE WHEN e.PART_NO IS NULL THEN 'ADD' ELSE 'EDIT' END AS ACTION,           -- AZ105 'ADD' / 'edit'
           m.NEW_STATUS, p.PART_NAME, p.PCS_CASE, p.MAX_CASE_DAY, p.TOTAL_PCS_DAY,
           -- AZ113-AZ117: N-1 row against N row, first rule that holds; NULL when nothing holds or no N-1 row (OPEN 7)
           CASE
             WHEN prev.PART_NO IS NULL                                   THEN NULL
             WHEN prev.TOTAL_PCS_DAY > p.TOTAL_PCS_DAY                   THEN '1'
             WHEN prev.TOTAL_PCS_DAY < p.TOTAL_PCS_DAY                   THEN '2'
             WHEN prev.PCS_CASE <> p.PCS_CASE                            THEN '3'
             WHEN prev.SYNC_STATUS = '0'                                 THEN '4'
             WHEN ISNULL(dp.CODES, '') <> ISNULL(dn.CODES, '')           THEN '5'
             ELSE NULL
           END AS OPERATION_TYPE
    INTO   #KANBAN
    FROM   #MAD m
    JOIN   #PART p ON p.PART_NO = m.PART_NO
    LEFT JOIN #EXIST_N1 e ON e.PART_NO = m.PART_NO
    LEFT JOIN TB_M_PART_CANDIDATE prev ON prev.PART_NO = m.PART_NO AND prev.PERIOD = @N_PREV
    OUTER APPLY (SELECT STRING_AGG(x.DEST_CODE, ',') WITHIN GROUP (ORDER BY x.DEST_CODE) AS CODES
                 FROM (SELECT DISTINCT DEST_CODE FROM TB_M_PART_CANDIDATE_DEST
                       WHERE PART_NO = m.PART_NO AND PERIOD = @N_PREV) x) dp
    OUTER APPLY (SELECT STRING_AGG(x.DEST_CODE, ',') WITHIN GROUP (ORDER BY x.DEST_CODE) AS CODES
                 FROM (SELECT DISTINCT DEST_CODE FROM #DEST WHERE PART_NO = m.PART_NO) x) dn;
    -- note: the destinations of N are deleted above (OPEN 5), so rule 5 compares N-1 with the new N+1 destinations

    MERGE TB_H_STG_APPOLE_KANBAN AS t
    USING #KANBAN AS s
       ON t.PART_NO = s.PART_NO AND t.PERIOD = @N1 AND t.ACTION = s.ACTION
    WHEN MATCHED THEN UPDATE SET
         PART_STATUS = s.NEW_STATUS, OPERATOR_ID = 'P6', PART_NAME = s.PART_NAME, SHIPPING_BOX_QTY = s.PCS_CASE,
         MAX_SHIPPING_BOX_QTY = s.MAX_CASE_DAY, MAX_ALLOWANCE_QTY = s.TOTAL_PCS_DAY, OPERATION_TYPE = s.OPERATION_TYPE,
         SOURCE = 'BATCH', SYNC_STATUS = '0', SYNC_DT = NULL, CHANGED_BY = @USER_LOGIN, CHANGED_DT = @NOW
    WHEN NOT MATCHED THEN INSERT
         (PART_NO, PERIOD, ACTION, PART_STATUS, OPERATOR_ID, PART_NAME, SHIPPING_BOX_QTY, MAX_SHIPPING_BOX_QTY,
          MAX_ALLOWANCE_QTY, OPERATION_TYPE, SOURCE, SYNC_STATUS, SYNC_DT, CREATED_BY, CREATED_DT, CHANGED_BY, CHANGED_DT)
         VALUES (s.PART_NO, @N1, s.ACTION, s.NEW_STATUS, 'P6', s.PART_NAME, s.PCS_CASE, s.MAX_CASE_DAY,
                 s.TOTAL_PCS_DAY, s.OPERATION_TYPE, 'BATCH', '0', NULL, @USER_LOGIN, @NOW, NULL, NULL);

    -- TB_H_STG_APPOLE_EXPORT N+1, one ADD per destination (AZ134-AZ152). PK PERIOD, PART_NO, DEST_CODE, BUYER_PD, ORDER_TYPE, ACTION
    -- OPEN 8: also for an Inactive part, with the split Case/Day
    MERGE TB_H_STG_APPOLE_EXPORT AS t
    USING (SELECT d.PART_NO, d.GROUPING_BUYER_CD AS DEST_CODE, d.GROUPING_PD_CD AS BUYER_PD,       -- AM137 B.1 / AM140 B.2
                  -- AZ136 NSP_PART_NO: PART_NO split per 5 digits (04000081B0 -> 04000-081B0)
                  CASE WHEN LEN(d.PART_NO) > 10 THEN LEFT(d.PART_NO, 5) + '-' + SUBSTRING(d.PART_NO, 6, 5) + '-' + SUBSTRING(d.PART_NO, 11, 5)
                       WHEN LEN(d.PART_NO) > 5  THEN LEFT(d.PART_NO, 5) + '-' + SUBSTRING(d.PART_NO, 6, 5)
                       ELSE d.PART_NO END AS NSP_PART_NO,
                  CAST(ROUND(d.CASE_DAY_X, 0) AS INT) AS CASE_DAY                                -- OPEN 4 / OPEN 6
           FROM   #DEST d) AS s
       ON t.PERIOD = @N1 AND t.PART_NO = s.PART_NO AND t.DEST_CODE = s.DEST_CODE AND t.BUYER_PD = s.BUYER_PD
      AND t.ORDER_TYPE = '**' AND t.ACTION = 'ADD'
    WHEN MATCHED THEN UPDATE SET
         NSP_PART_NO = s.NSP_PART_NO, TRANSPORT_CODE = '2', MAX_SHIPPING_BOX_PCS = s.CASE_DAY, SOURCE = 'BATCH',
         SYNC_STATUS = '0', SYNC_DT = @NOW, CHANGED_BY = @USER_LOGIN, CHANGED_DT = @NOW
    WHEN NOT MATCHED THEN INSERT
         (PERIOD, PART_NO, DEST_CODE, BUYER_PD, ORDER_TYPE, ACTION, NSP_PART_NO, TRANSPORT_CODE, MAX_SHIPPING_BOX_PCS,
          SOURCE, SYNC_STATUS, SYNC_DT, CREATED_BY, CREATED_DT, CHANGED_BY, CHANGED_DT)
         VALUES (@N1, s.PART_NO, s.DEST_CODE, s.BUYER_PD, '**', 'ADD', s.NSP_PART_NO, '2', s.CASE_DAY,
                 'BATCH', '0',
                 @NOW,                                           -- AZ147 SYNC_DT = SystemDate (OPEN 7)
                 @USER_LOGIN, @NOW, NULL, NULL);

    -- TB_H_STG_GTOPAS: no row from XD05 (decision 15-Dec), see SP_STG_GTOPAS_MONTH_CHANGE

    COMMIT TRANSACTION;
    EXEC SP_XD05_LOG @PROCESS_ID, '4.a', 'Info', 'Executing Succesfully Calculation data by destination', @USER_LOGIN;

    -- 5. End log as SUCCESS
    DECLARE @MSG5 VARCHAR(100) = CAST(@PROCESS_ID AS VARCHAR(20)) + ' is ended with success';
    EXEC SP_XD05_LOG @PROCESS_ID, '5', 'Info', @MSG5, @USER_LOGIN;
    UPDATE TB_R_LOG_H SET STATUS = 'SUCCESS', CHANGED_BY = @USER_LOGIN, CHANGED_DT = GETDATE() WHERE PROCESS_ID = @PROCESS_ID;
    RETURN 0;
  END TRY
  BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    DECLARE @ERR VARCHAR(500) = 'Error found : ' + LEFT(ERROR_MESSAGE(), 480);
    EXEC SP_XD05_LOG @PROCESS_ID, '4.b', 'Error', @ERR, @USER_LOGIN;
  END CATCH

END_ERROR:
  -- 6. End log as ERROR
  DECLARE @MSG6 VARCHAR(100) = CAST(@PROCESS_ID AS VARCHAR(20)) + ' is ended with error';
  EXEC SP_XD05_LOG @PROCESS_ID, '6', 'Info', @MSG6, @USER_LOGIN;
  UPDATE TB_R_LOG_H SET STATUS = 'ERROR', CHANGED_BY = @USER_LOGIN, CHANGED_DT = GETDATE() WHERE PROCESS_ID = @PROCESS_ID;
  RETURN 1;
END
GO

-- -----------------------------------------------------------------------------------------------------
-- GTOPAS at the month change (decision 15-Dec, not in the DR). Called by the end-of-month job (XD06 / XD07 RUN_TYPE SCHEDULE)
-- at the month change, before it takes the rows (Current GTOPAS rows still waiting first, then these). GTOPAS keeps one row
-- per part + destination without PERIOD, so it follows the destinations of the period in use:
--   destination (Case/Day > 0 on one of its ORDER_TYPE rows) of an Active part in N+1 and not in N -> ADD
--   destination of an Active part in N and not in N+1 (part Inactive, Case/Day 0 or no row)      -> DELETE
--   both                                                                                           -> no row
-- A row already sent for the same key and ACTION is not written again (job run twice); an unsent one is written again.
-- P_NO = PART_NO as in SP_STG_WRITE (the DR XD05 AZ165 writes it split per 5 digits).
-- -----------------------------------------------------------------------------------------------------
CREATE PROCEDURE SP_STG_GTOPAS_MONTH_CHANGE
  @CUR_PER  VARCHAR(6),          -- N, the period that ends
  @NEXT_PER VARCHAR(6),          -- N+1, the period that starts
  @USER_ID  VARCHAR(20)
AS
BEGIN
  SET NOCOUNT ON;
  DECLARE @NOW DATE = CAST(GETDATE() AS DATE);

  SELECT DISTINCT d.PART_NO, d.DEST_CODE INTO #CUR
  FROM   TB_M_PART_CANDIDATE_DEST d
  JOIN   TB_M_PART_CANDIDATE p ON p.PART_NO = d.PART_NO AND p.PERIOD = d.PERIOD
  WHERE  d.PERIOD = @CUR_PER AND p.PART_STATUS = '2' AND d.CASE_DAY > 0;

  SELECT DISTINCT d.PART_NO, d.DEST_CODE INTO #NXT
  FROM   TB_M_PART_CANDIDATE_DEST d
  JOIN   TB_M_PART_CANDIDATE p ON p.PART_NO = d.PART_NO AND p.PERIOD = d.PERIOD
  WHERE  d.PERIOD = @NEXT_PER AND p.PART_STATUS = '2' AND d.CASE_DAY > 0;

  SELECT n.PART_NO, n.DEST_CODE, CAST('ADD' AS VARCHAR(10)) AS ACTION INTO #CHG FROM #NXT n
  WHERE  NOT EXISTS (SELECT 1 FROM #CUR c WHERE c.PART_NO = n.PART_NO AND c.DEST_CODE = n.DEST_CODE)
  UNION ALL
  SELECT c.PART_NO, c.DEST_CODE, 'DELETE' FROM #CUR c
  WHERE  NOT EXISTS (SELECT 1 FROM #NXT n WHERE n.PART_NO = c.PART_NO AND n.DEST_CODE = c.DEST_CODE);

  BEGIN TRANSACTION;

  -- one unsent row per key (as SP_STG_WRITE): an unsent row of the key with the other ACTION is deleted
  DELETE g FROM TB_H_STG_GTOPAS g
  JOIN   #CHG s ON s.PART_NO = g.P_NO AND s.DEST_CODE = g.DESTINATION_CODE AND s.ACTION <> g.ACTION
  WHERE  g.PERIOD = @NEXT_PER AND g.SYNC_STATUS = '0';

  MERGE TB_H_STG_GTOPAS AS t
  USING #CHG AS s
     ON t.PERIOD = @NEXT_PER AND t.P_NO = s.PART_NO AND t.DESTINATION_CODE = s.DEST_CODE AND t.ACTION = s.ACTION
  WHEN MATCHED AND t.SYNC_STATUS = '0' THEN UPDATE SET
       SOURCE = 'BATCH', SYNC_DT = NULL, CHANGED_BY = @USER_ID, CHANGED_DT = @NOW
  WHEN NOT MATCHED THEN INSERT
       (PERIOD, P_NO, DESTINATION_CODE, ACTION, DEPOT_CODE, MAKER_CODE, DOMESTIC_OVERSEAS, TOPAS_ORDER_TYPE,
        ORDER_TRANSPORTATION_CODE, SOURCE, SYNC_STATUS, SYNC_DT, CREATED_BY, CREATED_DT, CHANGED_BY, CHANGED_DT,
        TB_M_PART_CANDIDATE_DESTORDER_TYPE)
       VALUES (@NEXT_PER, s.PART_NO, s.DEST_CODE, s.ACTION, '01', 'A', '2', '3',   -- DR AZ164-AZ170 constants
               2, 'BATCH', '0', NULL, @USER_ID, @NOW, NULL, NULL,
               '**');                                                           -- FK column added by the ERD tool
  -- a row already sent for the key and ACTION (WHEN MATCHED with SYNC_STATUS <> '0') is left as it is

  COMMIT TRANSACTION;
END
GO
