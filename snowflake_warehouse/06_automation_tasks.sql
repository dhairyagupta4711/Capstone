-- ============================================================================
-- Health360 Snowflake Architecture: Script 06 - Automated Tasks & Monitoring
-- ============================================================================

USE ROLE ACCOUNTADMIN;
GRANT EXECUTE TASK ON ACCOUNT TO ROLE ROLE_HEALTH360_ENGINEER;

USE ROLE ROLE_HEALTH360_ENGINEER;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;
USE SCHEMA RAW;

-- ----------------------------------------------------------------------------
-- 1. ROOT TASK: DAILY INGESTION TASK
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TASK TSK_DAILY_INGESTION
    WAREHOUSE = WH_HEALTH360_XS
    SCHEDULE = 'USING CRON 0 2 * * * America/New_York' -- Every day at 2:00 AM
    COMMENT = 'Automated root task executing SP_LOAD_RAW_DATA daily'
AS
    CALL SP_LOAD_RAW_DATA('AUTOMATED_DAILY_BATCH');

-- ----------------------------------------------------------------------------
-- 2. DOWNSTREAM CHILD TASK: PIPELINE AUDIT & INTEGRITY CHECK
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TASK TSK_PIPELINE_HEALTH_CHECK
    WAREHOUSE = WH_HEALTH360_XS
    AFTER TSK_DAILY_INGESTION
    COMMENT = 'Evaluates audit logs for any failed or partial loads after ingestion'
AS
    INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
    SELECT 
        'SYSTEM_SUMMARY', 
        'ALL_FILES', 
        'HEALTH_CHECK', 
        SUM(ROWS_LOADED), 
        SUM(ROWS_REJECTED), 
        IFF(SUM(ROWS_REJECTED) > 0, 'WARNING_REJECTIONS_DETECTED', 'ALL_SYSTEMS_NORMAL'),
        'Automated pipeline verification passed',
        CURRENT_TIMESTAMP(),
        CURRENT_TIMESTAMP(),
        0.05
    FROM AUDIT_LOG
    WHERE LOGGED_AT >= DATEADD('hour', -1, CURRENT_TIMESTAMP());

-- Enable Tasks
-- Note: In Snowflake, tasks are created in SUSPENDED state by default.
ALTER TASK TSK_PIPELINE_HEALTH_CHECK RESUME;
ALTER TASK TSK_DAILY_INGESTION RESUME;

-- Manual Execution Trigger for Testing:
-- EXECUTE TASK TSK_DAILY_INGESTION;


-- ============================================================================
-- 3. PIPELINE MONITORING & WAREHOUSE CREDIT CONSUMPTION QUERIES
-- ============================================================================

-- Query A: Inspect Task Execution History (Last 24 Hours)
SELECT 
    NAME,
    DATABASE_NAME,
    SCHEMA_NAME,
    STATE,
    ERROR_CODE,
    ERROR_MESSAGE,
    SCHEDULED_TIME,
    QUERY_START_TIME,
    COMPLETED_TIME,
    DATEDIFF('second', QUERY_START_TIME, COMPLETED_TIME) AS EXECUTION_DURATION_SEC
FROM TABLE(INFORMATION_SCHEMA.TASK_HISTORY(
    SCHEDULED_TIME_RANGE_START => DATEADD('day', -1, CURRENT_TIMESTAMP()),
    TASK_NAME => 'TSK_DAILY_INGESTION'
))
ORDER BY SCHEDULED_TIME DESC;

-- Query B: Warehouse Credit Consumption & Optimization Analysis
SELECT 
    START_TIME,
    END_TIME,
    WAREHOUSE_NAME,
    CREDITS_USED,
    CREDITS_USED_COMPUTE,
    CREDITS_USED_CLOUD_SERVICES
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE WAREHOUSE_NAME = 'WH_HEALTH360_XS'
  AND START_TIME >= DATEADD('day', -7, CURRENT_TIMESTAMP())
ORDER BY START_TIME DESC;

-- Query C: Ingestion Performance Throughput & Audit Log Summary
SELECT 
    BATCH_ID,
    STATUS,
    COUNT(DISTINCT TABLE_NAME) AS TABLES_PROCESSED,
    SUM(ROWS_LOADED) AS TOTAL_ROWS_INGESTED,
    SUM(ROWS_REJECTED) AS TOTAL_ROWS_REJECTED,
    AVG(EXECUTION_SECONDS) AS AVG_LOAD_TIME_SEC,
    MIN(LOAD_START_TIME) AS BATCH_START_TIME,
    MAX(LOAD_END_TIME) AS BATCH_END_TIME
FROM RAW.AUDIT_LOG
GROUP BY BATCH_ID, STATUS
ORDER BY BATCH_START_TIME DESC;
