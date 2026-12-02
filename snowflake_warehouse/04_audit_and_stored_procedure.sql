-- ============================================================================
-- Health360 Snowflake Architecture: Script 04 - Audit Log & Stored Procedure
-- ============================================================================

USE ROLE ROLE_HEALTH360_ENGINEER;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;
USE SCHEMA RAW;

-- ----------------------------------------------------------------------------
-- 1. AUDIT LOGGING TABLE
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS AUDIT_LOG (
    LOG_ID              NUMBER AUTOINCREMENT START 1 INCREMENT 1,
    TABLE_NAME          VARCHAR(100),
    FILE_NAME           VARCHAR(255),
    BATCH_ID            VARCHAR(50),
    ROWS_LOADED         NUMBER DEFAULT 0,
    ROWS_REJECTED       NUMBER DEFAULT 0,
    STATUS              VARCHAR(50), -- SUCCESS, PARTIAL_SUCCESS, FAILED
    ERROR_MESSAGE       VARCHAR(2000),
    LOAD_START_TIME     TIMESTAMP_NTZ,
    LOAD_END_TIME       TIMESTAMP_NTZ,
    EXECUTION_SECONDS   FLOAT,
    LOGGED_AT           TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
)
COMMENT = 'Centralized audit log tracking ingestion runs, file metrics, row throughput, and exceptions';

-- ----------------------------------------------------------------------------
-- 2. STORED PROCEDURE FOR AUTOMATED RAW INGESTION & AUDITING
-- ----------------------------------------------------------------------------
CREATE OR REPLACE PROCEDURE SP_LOAD_RAW_DATA(BATCH_NAME VARCHAR)
RETURNS VARCHAR
LANGUAGE SQL
EXECUTE AS CALLER
AS
$$
DECLARE
    v_start_time        TIMESTAMP_NTZ;
    v_end_time          TIMESTAMP_NTZ;
    v_exec_seconds      FLOAT;
    v_rows_loaded       NUMBER := 0;
    v_rows_rejected     NUMBER := 0;
    v_status            VARCHAR := 'SUCCESS';
    v_error_msg         VARCHAR := NULL;
    v_result_summary    VARCHAR := '';
BEGIN
    ---------------------------------------------------------------------------
    -- 1. LOAD RAW_PATIENTS
    ---------------------------------------------------------------------------
    v_start_time := CURRENT_TIMESTAMP();
    BEGIN
        COPY INTO RAW_PATIENTS (PATIENT_ID, NAME, DATE_OF_BIRTH, GENDER, CITY, INSURANCE_PROVIDER, REGISTRATION_DATE, _LOADED_AT, _SOURCE_FILE)
        FROM (
            SELECT $1, $2, $3, $4, $5, $6, $7, CURRENT_TIMESTAMP(), METADATA$FILENAME
            FROM @STG_HEALTH360/patients.csv
        )
        FILE_FORMAT = (FORMAT_NAME = 'FF_CSV')
        ON_ERROR = 'CONTINUE';

        SELECT COALESCE(SUM("rows_loaded"), 0), COALESCE(SUM("rows_parsed") - SUM("rows_loaded"), 0)
        INTO :v_rows_loaded, :v_rows_rejected
        FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));

        v_end_time := CURRENT_TIMESTAMP();
        v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
        
        IF (v_rows_rejected > 0) THEN
            v_status := 'PARTIAL_SUCCESS';
        ELSE
            v_status := 'SUCCESS';
        END IF;

        INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
        VALUES ('RAW_PATIENTS', 'patients.csv', :BATCH_NAME, :v_rows_loaded, :v_rows_rejected, :v_status, NULL, :v_start_time, :v_end_time, :v_exec_seconds);

        v_result_summary := v_result_summary || 'PATIENTS: ' || :v_rows_loaded || ' loaded; ';
    EXCEPTION
        WHEN OTHER THEN
            v_end_time := CURRENT_TIMESTAMP();
            v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
            INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
            VALUES ('RAW_PATIENTS', 'patients.csv', :BATCH_NAME, 0, 0, 'FAILED', SQLERRM, :v_start_time, :v_end_time, :v_exec_seconds);
            v_result_summary := v_result_summary || 'PATIENTS: FAILED (' || SQLERRM || '); ';
    END;

    ---------------------------------------------------------------------------
    -- 2. LOAD RAW_DOCTORS
    ---------------------------------------------------------------------------
    v_start_time := CURRENT_TIMESTAMP();
    BEGIN
        COPY INTO RAW_DOCTORS (DOCTOR_ID, NAME, SPECIALTY, DEPARTMENT, _LOADED_AT, _SOURCE_FILE)
        FROM (
            SELECT $1, $2, $3, $4, CURRENT_TIMESTAMP(), METADATA$FILENAME
            FROM @STG_HEALTH360/doctors.csv
        )
        FILE_FORMAT = (FORMAT_NAME = 'FF_CSV')
        ON_ERROR = 'CONTINUE';

        SELECT COALESCE(SUM("rows_loaded"), 0), COALESCE(SUM("rows_parsed") - SUM("rows_loaded"), 0)
        INTO :v_rows_loaded, :v_rows_rejected
        FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));

        v_end_time := CURRENT_TIMESTAMP();
        v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
        v_status := IFF(v_rows_rejected > 0, 'PARTIAL_SUCCESS', 'SUCCESS');

        INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
        VALUES ('RAW_DOCTORS', 'doctors.csv', :BATCH_NAME, :v_rows_loaded, :v_rows_rejected, :v_status, NULL, :v_start_time, :v_end_time, :v_exec_seconds);

        v_result_summary := v_result_summary || 'DOCTORS: ' || :v_rows_loaded || ' loaded; ';
    EXCEPTION
        WHEN OTHER THEN
            v_end_time := CURRENT_TIMESTAMP();
            v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
            INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
            VALUES ('RAW_DOCTORS', 'doctors.csv', :BATCH_NAME, 0, 0, 'FAILED', SQLERRM, :v_start_time, :v_end_time, :v_exec_seconds);
            v_result_summary := v_result_summary || 'DOCTORS: FAILED; ';
    END;

    ---------------------------------------------------------------------------
    -- 3. LOAD RAW_APPOINTMENTS
    ---------------------------------------------------------------------------
    v_start_time := CURRENT_TIMESTAMP();
    BEGIN
        COPY INTO RAW_APPOINTMENTS (APPOINTMENT_ID, PATIENT_ID, DOCTOR_ID, APPOINTMENT_DATE, VISIT_TYPE, STATUS, _LOADED_AT, _SOURCE_FILE)
        FROM (
            SELECT $1, $2, $3, $4, $5, $6, CURRENT_TIMESTAMP(), METADATA$FILENAME
            FROM @STG_HEALTH360/appointments.csv
        )
        FILE_FORMAT = (FORMAT_NAME = 'FF_CSV')
        ON_ERROR = 'CONTINUE';

        SELECT COALESCE(SUM("rows_loaded"), 0), COALESCE(SUM("rows_parsed") - SUM("rows_loaded"), 0)
        INTO :v_rows_loaded, :v_rows_rejected
        FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));

        v_end_time := CURRENT_TIMESTAMP();
        v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
        v_status := IFF(v_rows_rejected > 0, 'PARTIAL_SUCCESS', 'SUCCESS');

        INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
        VALUES ('RAW_APPOINTMENTS', 'appointments.csv', :BATCH_NAME, :v_rows_loaded, :v_rows_rejected, :v_status, NULL, :v_start_time, :v_end_time, :v_exec_seconds);

        v_result_summary := v_result_summary || 'APPOINTMENTS: ' || :v_rows_loaded || ' loaded; ';
    EXCEPTION
        WHEN OTHER THEN
            v_end_time := CURRENT_TIMESTAMP();
            v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
            INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
            VALUES ('RAW_APPOINTMENTS', 'appointments.csv', :BATCH_NAME, 0, 0, 'FAILED', SQLERRM, :v_start_time, :v_end_time, :v_exec_seconds);
            v_result_summary := v_result_summary || 'APPOINTMENTS: FAILED; ';
    END;

    ---------------------------------------------------------------------------
    -- 4. LOAD RAW_LAB_RESULTS
    ---------------------------------------------------------------------------
    v_start_time := CURRENT_TIMESTAMP();
    BEGIN
        COPY INTO RAW_LAB_RESULTS (LAB_RESULT_ID, PATIENT_ID, APPOINTMENT_ID, TEST_TYPE, RESULT_VALUE, UNIT, NORMAL_RANGE_MIN, NORMAL_RANGE_MAX, TEST_DATE, _LOADED_AT, _SOURCE_FILE)
        FROM (
            SELECT $1, $2, $3, $4, $5, $6, $7, $8, $9, CURRENT_TIMESTAMP(), METADATA$FILENAME
            FROM @STG_HEALTH360/lab_results.csv
        )
        FILE_FORMAT = (FORMAT_NAME = 'FF_CSV')
        ON_ERROR = 'CONTINUE';

        SELECT COALESCE(SUM("rows_loaded"), 0), COALESCE(SUM("rows_parsed") - SUM("rows_loaded"), 0)
        INTO :v_rows_loaded, :v_rows_rejected
        FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));

        v_end_time := CURRENT_TIMESTAMP();
        v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
        v_status := IFF(v_rows_rejected > 0, 'PARTIAL_SUCCESS', 'SUCCESS');

        INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
        VALUES ('RAW_LAB_RESULTS', 'lab_results.csv', :BATCH_NAME, :v_rows_loaded, :v_rows_rejected, :v_status, NULL, :v_start_time, :v_end_time, :v_exec_seconds);

        v_result_summary := v_result_summary || 'LAB_RESULTS: ' || :v_rows_loaded || ' loaded; ';
    EXCEPTION
        WHEN OTHER THEN
            v_end_time := CURRENT_TIMESTAMP();
            v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
            INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
            VALUES ('RAW_LAB_RESULTS', 'lab_results.csv', :BATCH_NAME, 0, 0, 'FAILED', SQLERRM, :v_start_time, :v_end_time, :v_exec_seconds);
            v_result_summary := v_result_summary || 'LAB_RESULTS: FAILED; ';
    END;

    ---------------------------------------------------------------------------
    -- 5. LOAD RAW_PRESCRIPTIONS
    ---------------------------------------------------------------------------
    v_start_time := CURRENT_TIMESTAMP();
    BEGIN
        COPY INTO RAW_PRESCRIPTIONS (PRESCRIPTION_ID, PATIENT_ID, DOCTOR_ID, APPOINTMENT_ID, MEDICATION, DOSAGE, DURATION_IN_DAYS, PRESCRIPTION_DATE, _LOADED_AT, _SOURCE_FILE)
        FROM (
            SELECT $1, $2, $3, $4, $5, $6, $7, $8, CURRENT_TIMESTAMP(), METADATA$FILENAME
            FROM @STG_HEALTH360/prescriptions.csv
        )
        FILE_FORMAT = (FORMAT_NAME = 'FF_CSV')
        ON_ERROR = 'CONTINUE';

        SELECT COALESCE(SUM("rows_loaded"), 0), COALESCE(SUM("rows_parsed") - SUM("rows_loaded"), 0)
        INTO :v_rows_loaded, :v_rows_rejected
        FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()));

        v_end_time := CURRENT_TIMESTAMP();
        v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
        v_status := IFF(v_rows_rejected > 0, 'PARTIAL_SUCCESS', 'SUCCESS');

        INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
        VALUES ('RAW_PRESCRIPTIONS', 'prescriptions.csv', :BATCH_NAME, :v_rows_loaded, :v_rows_rejected, :v_status, NULL, :v_start_time, :v_end_time, :v_exec_seconds);

        v_result_summary := v_result_summary || 'PRESCRIPTIONS: ' || :v_rows_loaded || ' loaded.';
    EXCEPTION
        WHEN OTHER THEN
            v_end_time := CURRENT_TIMESTAMP();
            v_exec_seconds := DATEDIFF(millisecond, v_start_time, v_end_time) / 1000.0;
            INSERT INTO AUDIT_LOG (TABLE_NAME, FILE_NAME, BATCH_ID, ROWS_LOADED, ROWS_REJECTED, STATUS, ERROR_MESSAGE, LOAD_START_TIME, LOAD_END_TIME, EXECUTION_SECONDS)
            VALUES ('RAW_PRESCRIPTIONS', 'prescriptions.csv', :BATCH_NAME, 0, 0, 'FAILED', SQLERRM, :v_start_time, :v_end_time, :v_exec_seconds);
            v_result_summary := v_result_summary || 'PRESCRIPTIONS: FAILED.';
    END;

    RETURN 'Health360 Ingestion Complete: ' || :v_result_summary;
END;
$$;

-- Example invocation:
-- CALL SP_LOAD_RAW_DATA('BATCH_1_INITIAL_LOAD');
-- SELECT * FROM AUDIT_LOG ORDER BY LOG_ID DESC;
