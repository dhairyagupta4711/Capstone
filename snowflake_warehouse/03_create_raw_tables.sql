-- ============================================================================
-- Health360 Snowflake Architecture: Script 03 - RAW Schema Table DDLs
-- ============================================================================

USE ROLE ROLE_HEALTH360_ENGINEER;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;
USE SCHEMA RAW;

-- ----------------------------------------------------------------------------
-- 1. RAW_PATIENTS
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TABLE RAW_PATIENTS (
    PATIENT_ID          VARCHAR(50),
    NAME                VARCHAR(150),
    DATE_OF_BIRTH       VARCHAR(50),
    GENDER              VARCHAR(20),
    CITY                VARCHAR(100),
    INSURANCE_PROVIDER  VARCHAR(100),
    REGISTRATION_DATE   VARCHAR(50),
    _LOADED_AT          TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    _SOURCE_FILE        VARCHAR(255)
)
COMMENT = 'Raw landing table for patient demographic and insurance records';

-- ----------------------------------------------------------------------------
-- 2. RAW_DOCTORS
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TABLE RAW_DOCTORS (
    DOCTOR_ID           VARCHAR(50),
    NAME                VARCHAR(150),
    SPECIALTY           VARCHAR(100),
    DEPARTMENT          VARCHAR(100),
    _LOADED_AT          TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    _SOURCE_FILE        VARCHAR(255)
)
COMMENT = 'Raw landing table for clinical providers and specialist assignments';

-- ----------------------------------------------------------------------------
-- 3. RAW_APPOINTMENTS
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TABLE RAW_APPOINTMENTS (
    APPOINTMENT_ID      VARCHAR(50),
    PATIENT_ID          VARCHAR(50),
    DOCTOR_ID           VARCHAR(50),
    APPOINTMENT_DATE    VARCHAR(50),
    VISIT_TYPE          VARCHAR(50),
    STATUS              VARCHAR(50),
    _LOADED_AT          TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    _SOURCE_FILE        VARCHAR(255)
)
COMMENT = 'Raw landing table for outpatient encounters, visit types, and attendance statuses';

-- ----------------------------------------------------------------------------
-- 4. RAW_LAB_RESULTS
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TABLE RAW_LAB_RESULTS (
    LAB_RESULT_ID       VARCHAR(50),
    PATIENT_ID          VARCHAR(50),
    APPOINTMENT_ID      VARCHAR(50),
    TEST_TYPE           VARCHAR(100),
    RESULT_VALUE        VARCHAR(50),
    UNIT                VARCHAR(50),
    NORMAL_RANGE_MIN    VARCHAR(50),
    NORMAL_RANGE_MAX    VARCHAR(50),
    TEST_DATE           VARCHAR(50),
    _LOADED_AT          TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    _SOURCE_FILE        VARCHAR(255)
)
COMMENT = 'Raw landing table for laboratory tests, quantitative values, and reference limits';

-- ----------------------------------------------------------------------------
-- 5. RAW_PRESCRIPTIONS
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TABLE RAW_PRESCRIPTIONS (
    PRESCRIPTION_ID     VARCHAR(50),
    PATIENT_ID          VARCHAR(50),
    DOCTOR_ID           VARCHAR(50),
    APPOINTMENT_ID      VARCHAR(50),
    MEDICATION          VARCHAR(150),
    DOSAGE              VARCHAR(50),
    DURATION_IN_DAYS    VARCHAR(50),
    PRESCRIPTION_DATE   VARCHAR(50),
    _LOADED_AT          TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    _SOURCE_FILE        VARCHAR(255)
)
COMMENT = 'Raw landing table for pharmacological orders, dosages, and regimen lengths';
