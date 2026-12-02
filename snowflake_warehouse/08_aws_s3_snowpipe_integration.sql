-- ============================================================================
-- Health360 Snowflake Architecture: Script 08 - AWS S3 & Snowpipe Auto-Ingest
-- ============================================================================

USE ROLE ACCOUNTADMIN;

-- ----------------------------------------------------------------------------
-- 1. AWS S3 STORAGE INTEGRATION
-- ----------------------------------------------------------------------------
-- This establishes a secure, credential-less IAM trust relationship between Snowflake and AWS S3
CREATE OR REPLACE STORAGE INTEGRATION S3_HEALTH360_STORAGE_INT
    TYPE = EXTERNAL_STAGE
    STORAGE_PROVIDER = 'S3'
    ENABLED = TRUE
    STORAGE_AWS_ROLE_ARN = 'arn:aws:iam::123456789012:role/Health360SnowflakeS3AccessRole'
    STORAGE_ALLOWED_LOCATIONS = ('s3://health360-data-lake-prod/raw/')
    COMMENT = 'Secure IAM cross-account storage integration for Health360 S3 Data Lake';

-- Retrieve IAM User ARN and External ID to update AWS IAM Trust Policy
DESC INTEGRATION S3_HEALTH360_STORAGE_INT;
-- Note down STORAGE_AWS_IAM_USER_ARN and STORAGE_AWS_EXTERNAL_ID for the AWS IAM Role Trust Relationship

-- Grant storage integration usage to engineer role
GRANT USAGE ON INTEGRATION S3_HEALTH360_STORAGE_INT TO ROLE ROLE_HEALTH360_ENGINEER;

USE ROLE ROLE_HEALTH360_ENGINEER;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;
USE SCHEMA RAW;

-- ----------------------------------------------------------------------------
-- 2. EXTERNAL STAGE POINTING TO AWS S3 BUCKET
-- ----------------------------------------------------------------------------
CREATE OR REPLACE STAGE STG_S3_HEALTH360
    STORAGE_INTEGRATION = S3_HEALTH360_STORAGE_INT
    URL = 's3://health360-data-lake-prod/raw/'
    FILE_FORMAT = FF_CSV
    COMMENT = 'External S3 stage reading raw CSV files landed in AWS S3 data lake';

-- Verify files in S3 stage:
-- LIST @STG_S3_HEALTH360;

-- ----------------------------------------------------------------------------
-- 3. CONTINUOUS AUTOMATED INGESTION VIA SNOWPIPE (SQS EVENT-DRIVEN)
-- ----------------------------------------------------------------------------

-- Snowpipe A: Ingest Patients
CREATE OR REPLACE PIPE PIPE_RAW_PATIENTS
    AUTO_INGEST = TRUE
    COMMENT = 'Event-driven Snowpipe automatically loading patients.csv on S3 upload'
AS
    COPY INTO HEALTH360.RAW.RAW_PATIENTS (PATIENT_ID, NAME, DATE_OF_BIRTH, GENDER, CITY, INSURANCE_PROVIDER, REGISTRATION_DATE, _LOADED_AT, _SOURCE_FILE)
    FROM (
        SELECT $1, $2, $3, $4, $5, $6, $7, CURRENT_TIMESTAMP(), METADATA$FILENAME
        FROM @STG_S3_HEALTH360/patients/
    )
    FILE_FORMAT = (FORMAT_NAME = 'FF_CSV');

-- Snowpipe B: Ingest Doctors
CREATE OR REPLACE PIPE PIPE_RAW_DOCTORS
    AUTO_INGEST = TRUE
    COMMENT = 'Event-driven Snowpipe automatically loading doctors.csv on S3 upload'
AS
    COPY INTO HEALTH360.RAW.RAW_DOCTORS (DOCTOR_ID, NAME, SPECIALTY, DEPARTMENT, _LOADED_AT, _SOURCE_FILE)
    FROM (
        SELECT $1, $2, $3, $4, CURRENT_TIMESTAMP(), METADATA$FILENAME
        FROM @STG_S3_HEALTH360/doctors/
    )
    FILE_FORMAT = (FORMAT_NAME = 'FF_CSV');

-- Snowpipe C: Ingest Appointments
CREATE OR REPLACE PIPE PIPE_RAW_APPOINTMENTS
    AUTO_INGEST = TRUE
    COMMENT = 'Event-driven Snowpipe automatically loading appointments.csv on S3 upload'
AS
    COPY INTO HEALTH360.RAW.RAW_APPOINTMENTS (APPOINTMENT_ID, PATIENT_ID, DOCTOR_ID, APPOINTMENT_DATE, VISIT_TYPE, STATUS, _LOADED_AT, _SOURCE_FILE)
    FROM (
        SELECT $1, $2, $3, $4, $5, $6, CURRENT_TIMESTAMP(), METADATA$FILENAME
        FROM @STG_S3_HEALTH360/appointments/
    )
    FILE_FORMAT = (FORMAT_NAME = 'FF_CSV');

-- Snowpipe D: Ingest Lab Results
CREATE OR REPLACE PIPE PIPE_RAW_LAB_RESULTS
    AUTO_INGEST = TRUE
    COMMENT = 'Event-driven Snowpipe automatically loading lab_results.csv on S3 upload'
AS
    COPY INTO HEALTH360.RAW.RAW_LAB_RESULTS (LAB_RESULT_ID, PATIENT_ID, APPOINTMENT_ID, TEST_TYPE, RESULT_VALUE, UNIT, NORMAL_RANGE_MIN, NORMAL_RANGE_MAX, TEST_DATE, _LOADED_AT, _SOURCE_FILE)
    FROM (
        SELECT $1, $2, $3, $4, $5, $6, $7, $8, $9, CURRENT_TIMESTAMP(), METADATA$FILENAME
        FROM @STG_S3_HEALTH360/lab_results/
    )
    FILE_FORMAT = (FORMAT_NAME = 'FF_CSV');

-- Snowpipe E: Ingest Prescriptions
CREATE OR REPLACE PIPE PIPE_RAW_PRESCRIPTIONS
    AUTO_INGEST = TRUE
    COMMENT = 'Event-driven Snowpipe automatically loading prescriptions.csv on S3 upload'
AS
    COPY INTO HEALTH360.RAW.RAW_PRESCRIPTIONS (PRESCRIPTION_ID, PATIENT_ID, DOCTOR_ID, APPOINTMENT_ID, MEDICATION, DOSAGE, DURATION_IN_DAYS, PRESCRIPTION_DATE, _LOADED_AT, _SOURCE_FILE)
    FROM (
        SELECT $1, $2, $3, $4, $5, $6, $7, $8, CURRENT_TIMESTAMP(), METADATA$FILENAME
        FROM @STG_S3_HEALTH360/prescriptions/
    )
    FILE_FORMAT = (FORMAT_NAME = 'FF_CSV');

-- ----------------------------------------------------------------------------
-- 4. SNOWPIPE MANAGEMENT & HEALTH MONITORING
-- ----------------------------------------------------------------------------
-- Retrieve SQS notification channel ARN for S3 event notifications:
SHOW PIPES;
-- Note the notification_channel column and configure it in S3 Event Notifications

-- Manual sync/refresh command if needed:
-- ALTER PIPE PIPE_RAW_PATIENTS REFRESH;
-- ALTER PIPE PIPE_RAW_APPOINTMENTS REFRESH;

-- Check Pipe execution status and error logs:
SELECT SYSTEM$PIPE_STATUS('PIPE_RAW_PATIENTS');
SELECT SYSTEM$PIPE_STATUS('PIPE_RAW_APPOINTMENTS');

-- Pipe load history report (last 24 hours):
SELECT 
    FILE_NAME,
    STAGE_LOCATION,
    LAST_LOAD_TIME,
    ROW_COUNT,
    ROW_PARSED,
    ERROR_COUNT,
    FIRST_ERROR_MESSAGE
FROM TABLE(INFORMATION_SCHEMA.COPY_HISTORY(
    TABLE_NAME => 'RAW_APPOINTMENTS',
    START_TIME => DATEADD('day', -1, CURRENT_TIMESTAMP())
))
ORDER BY LAST_LOAD_TIME DESC;
