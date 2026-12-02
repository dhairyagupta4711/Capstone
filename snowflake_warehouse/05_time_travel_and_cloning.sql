-- ============================================================================
-- Health360 Snowflake Architecture: Script 05 - Time Travel & Zero-Copy Cloning
-- ============================================================================

USE ROLE ROLE_HEALTH360_ENGINEER;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;
USE SCHEMA MARTS;

-- ============================================================================
-- SECTION A: TIME TRAVEL DEMONSTRATION & ARCHITECTURAL USE CASES
-- ============================================================================

-- Health360 Use Case for Time Travel:
-- 1. Accidental Overwrite / Truncation Recovery: If a faulty ETL run updates patient risk scores incorrectly.
-- 2. Point-in-Time Audit & Compliance: Health regulators (e.g., HIPAA/NABH) requiring verification of 
--    patient insurance and risk classification as of an exact historical timestamp.
-- 3. Data Diffing for CDC: Comparing current table state with state 1 hour ago to detect newly arrived rows.

-- Example 1: Query table as it existed 10 minutes ago
SELECT 
    patient_id, 
    patient_name, 
    risk_level, 
    insurance_provider
FROM HEALTH360.MARTS.DIM_PATIENTS
AT(OFFSET => -60*10)
LIMIT 10;

-- Example 2: Query table immediately BEFORE an accidental update statement
-- Step 2a: Simulate an unintended update
-- UPDATE HEALTH360.MARTS.DIM_PATIENTS SET city = 'CORRUPTED_CITY';
-- SET bad_query_id = (SELECT LAST_QUERY_ID());

-- Step 2b: View data right before the query was executed:
-- SELECT * FROM HEALTH360.MARTS.DIM_PATIENTS BEFORE(STATEMENT => $bad_query_id);

-- Step 2c: Restore table back to pristine state using Time Travel:
-- CREATE OR REPLACE TABLE HEALTH360.MARTS.DIM_PATIENTS AS
-- SELECT * FROM HEALTH360.MARTS.DIM_PATIENTS BEFORE(STATEMENT => $bad_query_id);

-- Example 3: Undrop accidental dropped table
-- DROP TABLE HEALTH360.MARTS.FCT_APPOINTMENTS;
-- UNDROP TABLE HEALTH360.MARTS.FCT_APPOINTMENTS;


-- ============================================================================
-- SECTION B: ZERO-COPY CLONING DEMONSTRATION & ARCHITECTURAL USE CASES
-- ============================================================================

-- Health360 Use Case for Zero-Copy Cloning:
-- 1. Instant Risk-Free Staging/Dev Environments: Data engineers can clone the multi-terabyte production 
--    MARTS schema into a DEV/QA schema in 2 seconds without duplicating storage costs.
-- 2. Blue-Green Production Deployments: Clone production, run dbt migrations on the clone, validate test 
--    assertions, and swap schemas atomically with `ALTER SCHEMA SWAP WITH`.
-- 3. Point-in-Time Backups Before Batch Refreshes: Take zero-storage snapshots before processing Batch 2 CDC.

-- Example 1: Create an instant Zero-Copy Clone of MARTS schema for Developer Sandbox
CREATE OR REPLACE SCHEMA HEALTH360.MARTS_DEV_CLONE 
CLONE HEALTH360.MARTS
COMMENT = 'Zero-Copy metadata clone of production MARTS for non-destructive ETL development and QA';

-- Verify that clone shares same data instantly:
SELECT 'PROD_COUNT' AS env, count(*) AS total_records FROM HEALTH360.MARTS.DIM_PATIENTS
UNION ALL
SELECT 'DEV_CLONE_COUNT' AS env, count(*) AS total_records FROM HEALTH360.MARTS_DEV_CLONE.DIM_PATIENTS;

-- Example 2: Modify dev clone without affecting production:
UPDATE HEALTH360.MARTS_DEV_CLONE.DIM_PATIENTS 
SET CITY = 'DEV_TEST_CITY' 
WHERE CITY = 'Mumbai';

-- Verify independence (Production remains untouched):
SELECT DISTINCT CITY FROM HEALTH360.MARTS.DIM_PATIENTS WHERE CITY LIKE 'DEV%';
SELECT DISTINCT CITY FROM HEALTH360.MARTS_DEV_CLONE.DIM_PATIENTS WHERE CITY LIKE 'DEV%';

-- Cleanup dev sandbox after testing:
-- DROP SCHEMA HEALTH360.MARTS_DEV_CLONE;
