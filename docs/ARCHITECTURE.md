# Health360 System Architecture & End-to-End Cloud Pipeline

## 1. High-Level Architectural Flow

```mermaid
flowchart TD
    subgraph Data_Generation [1. Data Generation & Profiling]
        Gen[Python Synthetic Generator] -->|Batch 1 Initial & Batch 2 CDC| CSVs[De-identified CSV Feeds]
        CSVs --> Profile[Data Profiler Quality Checks]
    end

    subgraph AWS_Cloud [2. AWS Cloud Ingestion & Storage]
        CSVs -->|Boto3 Uploader / API| S3[AWS S3 Raw Data Lake<br/>s3://health360-data-lake-prod/raw/]
        S3 -->|S3 Event Notification| SQS[AWS SQS Queue]
        S3 -->|ObjectCreated Trigger| Lambda[AWS Lambda Pipeline Trigger]
    end

    subgraph Snowflake_DW [3. Snowflake Enterprise Data Warehouse]
        SQS -->|Auto-Ingest| Snowpipe[Snowpipe Event-Driven Pipes]
        Lambda -->|SQL API Call| SP[SP_LOAD_RAW_DATA Stored Procedure]
        Snowpipe --> RAW[RAW Schema Tables]
        SP --> RAW
        SP --> Audit[RAW.AUDIT_LOG Table]
        
        RAW -->|dbt View| STAGING[STAGING Schema: stg_*]
        STAGING -->|dbt Business Logic| INTERMEDIATE[INTERMEDIATE Schema: int_*]
        INTERMEDIATE -->|dbt Star Schema| MARTS[MARTS Schema: dim_*, fct_*]
        STAGING -->|dbt Snapshots| SNAP[MARTS.snap_* SCD Type 2]
    end

    subgraph Automation_Governance [4. Automation & Governance]
        Tasks[Snowflake Tasks: TSK_DAILY_INGESTION] --> SP
        TT[Time Travel & Zero-Copy Cloning] -.->|Disaster Recovery & QA| MARTS
        RBAC[RBAC Roles: Admin, Engineer, Analyst] -.-> Snowflake_DW
    end

    subgraph Presentation [5. Analytics & Business Consumption]
        MARTS --> Streamlit[Streamlit in Snowflake Dashboard]
        MARTS --> BI[Power BI Semantic Layer]
        MARTS --> SME[SME Clinical & Revenue Alert Engine]
    end
```

---

## 2. Layer-by-Layer Architectural Specification

### Layer 1: Data Lake & Staging Area (AWS S3)
- **Bucket**: `s3://health360-data-lake-prod/raw/`
- **Prefixes**: `/patients/`, `/doctors/`, `/appointments/`, `/lab_results/`, `/prescriptions/`
- **Security**: Server-Side Encryption (SSE-AES256), S3 Block Public Access enabled, IAM cross-account trust via STS AssumeRole with external ID.

### Layer 2: Ingestion & Auditing Layer (`HEALTH360.RAW`)
- **Ingestion Mechanisms**:
  1. **Event-driven Snowpipe**: Micro-batch continuous ingestion triggered by S3 SQS events.
  2. **Stored Procedure (`SP_LOAD_RAW_DATA`)**: Scripted execution with `ON_ERROR = 'CONTINUE'`, capturing rows loaded, rows rejected, execution duration, and writing to `AUDIT_LOG`.
- **Metadata Tagging**: All raw tables record `_LOADED_AT` timestamp and `_SOURCE_FILE` name.

### Layer 3: ELT Transformation Framework (dbt Core)
- **Staging (`STAGING`)**: Standardizes date formats, cleans whitespace, enforces proper casing, calculates patient age and age bands, and deduplicates records.
- **Intermediate (`INTERMEDIATE`)**:
  - `int_lab_flags`: Classifies lab results into `LOW`, `NORMAL`, `HIGH` and severity grades (`NORMAL`, `MILD`, `MODERATE`, `CRITICAL`).
  - `int_patient_visit_history`: Tracks encounter frequency, recency, and calculates 30-day revisit flags.
  - `int_patient_risk_score`: Holistic rule-based scoring (abnormal labs + missed appointments + age band + medication count).
  - `int_doctor_metrics`: Operational KPIs (completion rate, no-show rate, cancellation rate).
  - `int_care_gap_alerts`: Identifies chronic patients overdue for monitoring.
- **Marts (`MARTS`)**: Production dimensional star schema (`dim_patients`, `dim_doctors`, `fct_appointments`, `fct_lab_results`, `fct_prescriptions`, `fct_patient_360_summary`, `fct_clinic_revenue_loss`).
- **Snapshots (`snap_*`)**: SCD Type 2 tracking on patient insurance/city changes and doctor department transfers.

### Layer 4: Governance & Automation
- **Snowflake Tasks**: `TSK_DAILY_INGESTION` schedules automated ingestion and downstream pipeline health verification.
- **Time Travel & Zero-Copy Cloning**: Point-in-time recovery and risk-free developer sandboxes (`HEALTH360.MARTS_DEV_CLONE`).
- **RBAC**: Multi-role security (`ROLE_HEALTH360_ADMIN`, `ROLE_HEALTH360_ENGINEER`, `ROLE_HEALTH360_ANALYST`).

### Layer 5: Consumption & Visual Analytics
- **Streamlit in Snowflake**: 6-page interactive clinical dashboard with native Snowpark connectivity and offline local fallback.
- **Power BI / Semantic Layer**: Direct SQL connectivity to the `MARTS` schema.
