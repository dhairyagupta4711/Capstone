-- ============================================================================
-- Health360 Snowflake Architecture: Script 01 - Roles, Warehouse, DB, & Schemas
-- ============================================================================

-- Use ACCOUNTADMIN or SECURITYADMIN to initialize RBAC hierarchy
USE ROLE ACCOUNTADMIN;

-- ----------------------------------------------------------------------------
-- 1. ROLES DEFINITION
-- ----------------------------------------------------------------------------
CREATE ROLE IF NOT EXISTS ROLE_HEALTH360_ADMIN
    COMMENT = 'Full administrative control over Health360 data assets and pipelines';

CREATE ROLE IF NOT EXISTS ROLE_HEALTH360_ENGINEER
    COMMENT = 'Read and Write access for data pipelines (ETL/ELT, dbt, Snowpipe, Tasks)';

CREATE ROLE IF NOT EXISTS ROLE_HEALTH360_ANALYST
    COMMENT = 'Read-only access for BI reporting, analytics, and Streamlit dashboards on MARTS';

-- Role Hierarchy setup
GRANT ROLE ROLE_HEALTH360_ANALYST TO ROLE ROLE_HEALTH360_ENGINEER;
GRANT ROLE ROLE_HEALTH360_ENGINEER TO ROLE ROLE_HEALTH360_ADMIN;
GRANT ROLE ROLE_HEALTH360_ADMIN TO ROLE SYSADMIN;

-- ----------------------------------------------------------------------------
-- 2. VIRTUAL WAREHOUSE CREATION
-- ----------------------------------------------------------------------------
CREATE WAREHOUSE IF NOT EXISTS WH_HEALTH360_XS
    WITH WAREHOUSE_SIZE = 'X-SMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    MIN_CLUSTER_COUNT = 1
    MAX_CLUSTER_COUNT = 1
    SCALING_POLICY = 'STANDARD'
    COMMENT = 'Dedicated cost-effective X-Small warehouse for Health360 ingestion & transformations';

-- Grant warehouse usage
GRANT USAGE, OPERATE ON WAREHOUSE WH_HEALTH360_XS TO ROLE ROLE_HEALTH360_ENGINEER;
GRANT USAGE ON WAREHOUSE WH_HEALTH360_XS TO ROLE ROLE_HEALTH360_ANALYST;

-- ----------------------------------------------------------------------------
-- 3. DATABASE AND SCHEMA CREATION
-- ----------------------------------------------------------------------------
CREATE DATABASE IF NOT EXISTS HEALTH360
    DATA_RETENTION_TIME_IN_DAYS = 1
    COMMENT = 'Enterprise Healthcare Analytics & Patient 360 Repository';

USE DATABASE HEALTH360;

-- Medallion / Multi-layer Schemas
CREATE SCHEMA IF NOT EXISTS RAW
    DATA_RETENTION_TIME_IN_DAYS = 1
    COMMENT = 'Raw landing layer for ingested CSV files from internal stage or S3 data lake';

CREATE SCHEMA IF NOT EXISTS STAGING
    DATA_RETENTION_TIME_IN_DAYS = 1
    COMMENT = 'Cleaned, standardized, typed, and deduplicated staging views/tables';

CREATE SCHEMA IF NOT EXISTS INTERMEDIATE
    DATA_RETENTION_TIME_IN_DAYS = 1
    COMMENT = 'Derived clinical metrics, lab normality severity, and patient risk scoring';

CREATE SCHEMA IF NOT EXISTS MARTS
    DATA_RETENTION_TIME_IN_DAYS = 1
    COMMENT = 'Production star schema (Dimensions and Facts) serving Streamlit and BI tools';

-- ----------------------------------------------------------------------------
-- 4. GRANULAR PRIVILEGES & ACCESS CONTROL
-- ----------------------------------------------------------------------------
-- Health360 Engineer: Full Read/Write on DB and all Schemas
GRANT USAGE ON DATABASE HEALTH360 TO ROLE ROLE_HEALTH360_ENGINEER;
GRANT USAGE, CREATE TABLE, CREATE VIEW, CREATE STAGE, CREATE FILE FORMAT, CREATE PROCEDURE, CREATE TASK 
    ON ALL SCHEMAS IN DATABASE HEALTH360 TO ROLE ROLE_HEALTH360_ENGINEER;
GRANT USAGE, CREATE TABLE, CREATE VIEW, CREATE STAGE, CREATE FILE FORMAT, CREATE PROCEDURE, CREATE TASK 
    ON FUTURE SCHEMAS IN DATABASE HEALTH360 TO ROLE ROLE_HEALTH360_ENGINEER;
GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN DATABASE HEALTH360 TO ROLE ROLE_HEALTH360_ENGINEER;
GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON FUTURE TABLES IN DATABASE HEALTH360 TO ROLE ROLE_HEALTH360_ENGINEER;
GRANT SELECT ON ALL VIEWS IN DATABASE HEALTH360 TO ROLE ROLE_HEALTH360_ENGINEER;
GRANT SELECT ON FUTURE VIEWS IN DATABASE HEALTH360 TO ROLE ROLE_HEALTH360_ENGINEER;

-- Health360 Analyst: Read-only access strictly restricted to MARTS
GRANT USAGE ON DATABASE HEALTH360 TO ROLE ROLE_HEALTH360_ANALYST;
GRANT USAGE ON SCHEMA HEALTH360.MARTS TO ROLE ROLE_HEALTH360_ANALYST;
GRANT SELECT ON ALL TABLES IN SCHEMA HEALTH360.MARTS TO ROLE ROLE_HEALTH360_ANALYST;
GRANT SELECT ON FUTURE TABLES IN SCHEMA HEALTH360.MARTS TO ROLE ROLE_HEALTH360_ANALYST;
GRANT SELECT ON ALL VIEWS IN SCHEMA HEALTH360.MARTS TO ROLE ROLE_HEALTH360_ANALYST;
GRANT SELECT ON FUTURE VIEWS IN SCHEMA HEALTH360.MARTS TO ROLE ROLE_HEALTH360_ANALYST;
