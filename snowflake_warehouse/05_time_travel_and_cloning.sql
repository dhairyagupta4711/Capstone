USE ROLE ROLE_HEALTH360_ENGINEER;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;
USE SCHEMA MARTS;


-- Example 1: Query table as it existed 10 minutes ago
SELECT 
    patient_id, 
    patient_name, 
    risk_level, 
    insurance_provider
FROM HEALTH360.MARTS.DIM_PATIENTS
AT(OFFSET => -60*10)
LIMIT 10;


-- Example 1: Create an instant Zero-Copy Clone of MARTS schema for Developer Sandbox
CREATE OR REPLACE SCHEMA HEALTH360.MARTS_DEV_CLONE 
CLONE HEALTH360.MARTS
COMMENT = 'Zero-Copy metadata clone of production MARTS for non-destructive ETL development and QA';

-- Verify that clone shares same data instantly:
SELECT 'PROD_COUNT' AS env, count(*) AS total_records FROM HEALTH360.MARTS.DIM_PATIENTS
UNION ALL
SELECT 'DEV_CLONE_COUNT' AS env, count(*) AS total_records FROM HEALTH360.MARTS_DEV_CLONE.DIM_PATIENTS;


UPDATE HEALTH360.MARTS_DEV_CLONE.DIM_PATIENTS 
SET CITY = 'DEV_TEST_CITY' 
WHERE CITY = 'Mumbai';

-- Verify independence (Production remains untouched):
SELECT DISTINCT CITY FROM HEALTH360.MARTS.DIM_PATIENTS WHERE CITY LIKE 'DEV%';
SELECT DISTINCT CITY FROM HEALTH360.MARTS_DEV_CLONE.DIM_PATIENTS WHERE CITY LIKE 'DEV%';


