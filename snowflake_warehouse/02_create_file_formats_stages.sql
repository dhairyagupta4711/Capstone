USE ROLE ROLE_HEALTH360_ENGINEER;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;
USE SCHEMA RAW;


-- csv file format definition
CREATE OR REPLACE FILE FORMAT FF_CSV
    TYPE = CSV
    FIELD_DELIMITER = ','
    RECORD_DELIMITER = '\n'
    SKIP_HEADER = 1
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    NULL_IF = ('', 'NULL', 'null', 'None', 'NaN')
    TRIM_SPACE = TRUE
    ERROR_ON_COLUMN_COUNT_MISMATCH = FALSE
    DATE_FORMAT = 'AUTO'
    TIMESTAMP_FORMAT = 'AUTO'
    COMMENT = 'Standard CSV parser format for Health360 ingestion with header skip & whitespace trim';


--internal stages for data ingestion
-- ----------------------------------------------------------------------------
-- Staging area for initial loads and local file uploads
CREATE OR REPLACE STAGE STG_HEALTH360
    DIRECTORY = (ENABLE = TRUE)
    FILE_FORMAT = FF_CSV
    COMMENT = 'Internal stage for landing Batch 1 and Batch 2 CSV files prior to RAW ingestion';


