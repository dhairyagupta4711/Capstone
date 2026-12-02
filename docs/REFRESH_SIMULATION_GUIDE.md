# Health360 Pipeline Refresh & CDC Simulation Walkthrough

## 1. Overview
This guide demonstrates the end-to-end data pipeline refresh simulation required by Section 7 of the Capstone instructions:
1. Ingesting **Batch 1 (Initial Load)** -> Running dbt build -> Validating baseline dimensions & marts.
2. Ingesting **Batch 2 (Incremental Updates & CDC)** containing:
   - 150 new patients
   - 35 updated patients (changed insurance provider / city) -> SCD Type 2 verification
   - 5 updated doctors (department / specialty transfer) -> SCD Type 2 verification
   - 650 new appointments, 1,500 new lab results, 800 new prescriptions
3. Running `dbt snapshot` and `dbt build` to show that the slowly changing dimensions captured historical validity windows (`DBT_VALID_FROM`, `DBT_VALID_TO`).

---

## 2. Step-by-Step Refresh Execution

### Phase 1: Baseline Load (Batch 1)
```sql
-- 1. In Snowflake: Run Stored Procedure to load Batch 1 CSV files from stage into RAW
USE ROLE ROLE_HEALTH360_ENGINEER;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;

CALL RAW.SP_LOAD_RAW_DATA('BATCH_1_INITIAL_LOAD');

-- 2. Verify audit logging metrics
SELECT * FROM RAW.AUDIT_LOG ORDER BY LOG_ID DESC;
```

```bash
# 3. From command line: Build initial dbt models & snapshots
cd dbt_health360
dbt deps
dbt snapshot
dbt build
```

---

### Phase 2: Simulating Incremental Refresh & CDC (Batch 2)
```sql
-- 1. In Snowflake: Ingest Batch 2 updates
CALL RAW.SP_LOAD_RAW_DATA('BATCH_2_CDC_REFRESH');

-- 2. Verify new audit log entries
SELECT * FROM RAW.AUDIT_LOG WHERE BATCH_ID = 'BATCH_2_CDC_REFRESH';
```

```bash
# 3. From command line: Execute snapshots to capture SCD Type 2 changes
dbt snapshot

# 4. Rebuild downstream staging, intermediate, and marts
dbt build
```

---

### Phase 3: Validating SCD Type 2 Snapshot Captures
Run the following SQL queries in Snowflake to confirm that historical records were versioned and new active records were created:

```sql
-- Check patient insurance / city changes captured by snap_patients
SELECT 
    patient_id,
    patient_name,
    city,
    insurance_provider,
    dbt_valid_from,
    dbt_valid_to,
    CASE WHEN dbt_valid_to IS NULL THEN 'CURRENT_ACTIVE' ELSE 'HISTORICAL_EXPIRED' END AS record_status
FROM HEALTH360.MARTS.SNAP_PATIENTS
WHERE patient_id IN (
    SELECT patient_id 
    FROM HEALTH360.MARTS.SNAP_PATIENTS 
    GROUP BY patient_id 
    HAVING count(*) > 1
)
ORDER BY patient_id, dbt_valid_from;
```

```sql
-- Check doctor department transfers captured by snap_doctors
SELECT 
    doctor_id,
    doctor_name,
    department,
    specialty,
    dbt_valid_from,
    dbt_valid_to
FROM HEALTH360.MARTS.SNAP_DOCTORS
WHERE doctor_id IN (
    SELECT doctor_id 
    FROM HEALTH360.MARTS.SNAP_DOCTORS 
    GROUP BY doctor_id 
    HAVING count(*) > 1
)
ORDER BY doctor_id, dbt_valid_from;
```

---

## 3. Pipeline Monitoring & Resource Optimization
Monitor automated task executions and warehouse credit consumption:

```sql
-- Inspect Automated Task History
SELECT 
    NAME,
    STATE,
    SCHEDULED_TIME,
    QUERY_START_TIME,
    COMPLETED_TIME,
    DATEDIFF('second', QUERY_START_TIME, COMPLETED_TIME) AS DURATION_SEC
FROM TABLE(INFORMATION_SCHEMA.TASK_HISTORY(
    TASK_NAME => 'TSK_DAILY_INGESTION'
))
ORDER BY SCHEDULED_TIME DESC;

-- Warehouse Credit Utilization
SELECT 
    START_TIME,
    END_TIME,
    WAREHOUSE_NAME,
    CREDITS_USED
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE WAREHOUSE_NAME = 'WH_HEALTH360_XS'
ORDER BY START_TIME DESC;
```
