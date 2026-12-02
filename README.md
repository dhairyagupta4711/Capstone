# Health360: Enterprise Healthcare Analytics & Data Engineering Platform

[![Platform](https://img.shields.io/badge/Data%20Warehouse-Snowflake-29B5E8?style=flat&logo=snowflake&logoColor=white)](https://www.snowflake.com/)
[![Transformations](https://img.shields.io/badge/ELT%20Framework-dbt%20Core%20v1.13-FF694B?style=flat&logo=dbt&logoColor=white)](https://www.getdbt.com/)
[![Cloud](https://img.shields.io/badge/Cloud%20Storage-AWS%20S3%20%2B%20Lambda-FF9900?style=flat&logo=amazon-aws&logoColor=white)](https://aws.amazon.com/)
[![Dashboard](https://img.shields.io/badge/Analytics-Streamlit%20in%20Snowflake-FF4B4B?style=flat&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)

---

## 📖 Executive Summary & Domain Scope
**Health360** is an enterprise-grade healthcare data engineering and clinical analytics platform. It unifies clinical data across five core domains—**Patients, Doctors, Outpatient Encounters, Laboratory Diagnostics, and Pharmacy Prescriptions**—into a governed **Patient 360** data warehouse on Snowflake powered by dbt Core transformations.

Beyond basic reporting, Health360 implements **three high-impact SME business use cases**:
1. **Proactive Chronic Care Gap Intervention Engine**: Identifies uncontrolled diabetic ($\text{HbA1c} \ge 8.0\%$) and hypertensive ($\text{Systolic BP} \ge 140\text{ mmHg}$) patients overdue for follow-up ($>90$ days) to prevent emergency hospitalizations.
2. **Clinic Revenue Leakage & Overbooking Optimizer**: Quantifies consultation revenue lost to patient no-shows and cancellations by department and dynamically calculates clinic slot overbooking buffers.
3. **Geriatric Polypharmacy Protection**: Automatically flags elderly patients ($\text{age} \ge 60$) taking multiple concurrent medications for mandatory clinical pharmacist review.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    subgraph S1 [1. Ingestion & Cloud Lake]
        Gen[Synthetic Data Generator<br/>Batch 1 & Batch 2] --> CSVs[De-identified CSV Feeds]
        CSVs --> S3[AWS S3 Raw Lake<br/>s3://health360-data-lake-prod/]
        S3 --> SQS[AWS SQS / EventBridge]
    end

    subgraph S2 [2. Snowflake Warehouse]
        SQS --> Snowpipe[Snowpipe Auto-Ingest]
        CSVs --> Stage[@STG_HEALTH360]
        Stage --> SP[SP_LOAD_RAW_DATA Stored Proc]
        SP --> RAW[(RAW Layer)]
        SP --> Audit[(RAW.AUDIT_LOG)]
        
        RAW --> STG[(STAGING: stg_*)]
        STG --> INT[(INTERMEDIATE: int_*)]
        INT --> MARTS[(MARTS: dim_*, fct_*)]
        STG --> SNAP[(MARTS.snap_* SCD2)]
    end

    subgraph S3 [3. Automation & Governance]
        Tasks[Snowflake Tasks<br/>TSK_DAILY_INGESTION] --> SP
        TT[Time Travel & Zero-Copy Clone] -.-> MARTS
        RBAC[RBAC Roles:<br/>Admin, Engineer, Analyst] -.-> S2
    end

    subgraph S4 [4. BI & Visual Analytics]
        MARTS --> App[Streamlit in Snowflake Dashboard]
        MARTS --> BI[Power BI Semantic Views]
        MARTS --> SME[Clinical Care Gap & Revenue Alerts]
    end
```

---

## 🗄️ Domain Model & Entity Relationships

The data warehouse models outpatient clinical encounters across 5 core entities:
- **Patients** (`DIM_PATIENTS`): Demographics, calculated age, composite rule-based risk score (`LOW`, `MEDIUM`, `HIGH`), visit recency, and care gaps.
- **Doctors** (`DIM_DOCTORS`): Provider specialty, department, encounter completion rates, and no-show attrition KPIs.
- **Appointments** (`FCT_APPOINTMENTS`): Encounters, visit types, completion/no-show/cancellation status.
- **Lab Results** (`FCT_LAB_RESULTS`): Biomarker test values, reference limits, normality evaluation (`LOW`/`NORMAL`/`HIGH`), and severity levels (`NORMAL`, `MILD`, `MODERATE`, `CRITICAL`).
- **Prescriptions** (`FCT_PRESCRIPTIONS`): Medication orders, dosages, durations, active status, and polypharmacy monitoring.

Detailed entity-relationship diagrams and field mappings are documented in [`docs/ERD.md`](docs/ERD.md).

---

## 📁 Repository Structure

```
Capstone/
├── README.md                              # Main project documentation & setup guide
├── web_portal/                            # Role-Based Web Portal (React + FastAPI + dbt Background Runner)
│   ├── README.md                          # Portal architecture & execution guide
│   ├── backend/                           # FastAPI service (Auth, RLS, Snowflake RAW insert, dbt worker)
│   └── frontend/                          # React + Tailwind UI (Doctor/Nurse directory, Patient view, CSV upload)
├── data_generation/
│   ├── generate_synthetic_data.py         # Batch 1 & Batch 2 CDC generator
│   ├── profile_data.py                    # Data quality, null, duplicate & range profiler
│   ├── batch_1/                           # Baseline CSVs (patients, doctors, appts, labs, rx)
│   └── batch_2/                           # Incremental refresh CSVs with patient/doctor updates
├── snowflake_warehouse/
│   ├── 01_setup_database_roles.sql         # Roles (Admin, Engineer, Analyst), Warehouse & Schemas
│   ├── 02_create_file_formats_stages.sql   # FF_CSV, Internal Stage STG_HEALTH360
│   ├── 03_create_raw_tables.sql           # RAW landing tables with metadata tracking
│   ├── 04_audit_and_stored_procedure.sql  # AUDIT_LOG table + SP_LOAD_RAW_DATA stored procedure
│   ├── 05_time_travel_and_cloning.sql     # Time Travel queries & Zero-Copy Clone sandbox
│   ├── 06_automation_tasks.sql            # Snowflake Tasks & Warehouse credit monitoring
│   ├── 07_business_analytics_views.sql    # SME views (Care Gaps, Revenue Loss, Polypharmacy)
│   └── 08_aws_s3_snowpipe_integration.sql # S3 Storage Integration & SQS Snowpipe auto-ingest
├── dbt_health360/
│   ├── dbt_project.yml                    # dbt project configuration
│   ├── packages.yml                       # dbt_utils package definition
│   ├── profiles.yml                       # dbt Snowflake target configuration
│   ├── macros/
│   │   ├── calculate_age.sql              # Reusable macro for date-of-birth age derivation
│   │   ├── lab_severity_classifier.sql    # Macro for biomarker outlier severity grading
│   │   └── generate_schema_name.sql       # Schema name resolution macro
│   ├── models/
│   │   ├── sources.yml                    # Source definitions pointing to HEALTH360.RAW
│   │   ├── staging/                       # Cleaned, standardized views (stg_*)
│   │   ├── intermediate/                  # Derived metrics, flags, and risk scoring (int_*)
│   │   └── marts/                         # Production Dimensional Star Schema (dim_*, fct_*)
│   ├── snapshots/                         # SCD Type 2 tracking (snap_patients, snap_doctors)
│   └── tests/                             # Custom business rule tests
├── aws_infrastructure/
│   ├── cloudformation_template.yaml       # AWS CloudFormation (S3, IAM Roles, SQS, Lambda)
│   ├── s3_data_lake_uploader.py           # Boto3 automated S3 data lake uploader
│   └── lambda_trigger_snowflake.py        # AWS Lambda S3 event trigger
├── streamlit_dashboard/
│   ├── app.py                             # Interactive Streamlit in Snowflake / Cloud App
│   ├── requirements.txt                   # Dashboard dependencies
│   └── README_STREAMLIT.md                # Deployment instructions
└── docs/
    ├── ERD.md                             # Entity Relationship Diagram & Data Dictionary
    ├── ARCHITECTURE.md                    # Detailed Cloud & Data Warehouse Architecture
    ├── SME_BUSINESS_USECASES.md           # Business Impact & Value Justification
    ├── TEAM_WORK_DIVISION.md              # 3-Person Team Breakdown & Git Upload Strategy
    └── REFRESH_SIMULATION_GUIDE.md        # Batch 1 & Batch 2 CDC Testing Walkthrough
```

---

## 👥 Team Work Division & Responsibilities (3 Members)

| Team Member | Core Focus & Responsibilities | Key Deliverables & Files |
| :--- | :--- | :--- |
| **Member 1 (Cloud & Ingestion Lead)** | Data generation, profiling, AWS S3 storage, Lambda orchestration, Snowflake stage setup, and stored procedure ingestion. | `data_generation/*`, `aws_infrastructure/*`, `snowflake_warehouse/02_*.sql`, `03_*.sql`, `04_*.sql`, `08_*.sql` |
| **Member 2 (Warehouse & dbt Lead)** | Snowflake RBAC security, Time Travel/Cloning, dbt Staging, Intermediate metrics, Marts star schema, and SCD Type 2 snapshots. | `snowflake_warehouse/01_*.sql`, `05_*.sql`, `dbt_health360/models/*`, `snapshots/*`, `macros/*` |
| **Member 3 (Analytics & QA Lead)** | Streamlit in Snowflake application, custom business test suite, automation tasks, credit monitoring, and SME business impact views. | `streamlit_dashboard/*`, `snowflake_warehouse/06_*.sql`, `07_*.sql`, `dbt_health360/tests/*`, `docs/*` |

*See [`docs/TEAM_WORK_DIVISION.md`](docs/TEAM_WORK_DIVISION.md) for the exact GitHub branch, commit, and multi-account upload strategy.*

---

## 💻 How to Run from Command Line (CLI Workflow)

### 1. Generate & Profile Datasets
```powershell
# Generate Batch 1 (Initial) and Batch 2 (Incremental CDC)
python data_generation/generate_synthetic_data.py

# Run data quality profiler
python data_generation/profile_data.py
```

### 2. Run dbt Transformations & Test Suite
Navigate to the `dbt_health360` directory and run standard dbt commands:
```powershell
cd dbt_health360

# 1. Install dbt_utils package
dbt deps --profiles-dir .

# 2. Test database connection
dbt debug --profiles-dir .

# 3. Run SCD Type 2 Snapshots (Patient insurance/city & Doctor transfers)
dbt snapshot --profiles-dir .

# 4. Build all models and execute test suite (73/73 tests)
dbt build --profiles-dir .

# 5. Run only data tests (unique, not null, relationships, custom business rules)
dbt test --profiles-dir .

# 6. Generate interactive documentation & lineage graph
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

### 3. Launch Streamlit Dashboard
```powershell
cd ..
streamlit run streamlit_dashboard/app.py
```
*(Or paste `streamlit_dashboard/app.py` directly into Snowflake Snowsight under **Projects -> Streamlit**)*

---

## 🧪 Custom Business Rule Tests in dbt
In addition to standard `unique`, `not_null`, `accepted_values`, and `relationships` tests, Health360 enforces three custom business tests:
1. `test_lab_normal_range_logic.sql`: Guarantees `normal_range_min <= normal_range_max` across all lab definitions.
2. `test_appointment_completion_status.sql`: Asserts that completed visits have valid patient/doctor linkages and non-future timestamps.
3. `test_prescription_duration_positive.sql`: Asserts that prescription duration is strictly greater than 0 days.

---

## 📈 Key Metrics & Results
- **Data Throughput**: 1,000+ patients, 50 doctors, 3,116 appointments, 3,604 lab results, 3,522 prescriptions ingested with **0% null errors** and **0 duplicate keys**.
- **dbt Build Results**: **73/73 checks passed (100% success rate, 0 errors, 0 warnings)**.
- **SCD Type 2 Tracking**: Captures patient insurance/city changes and provider department transfers with accurate validity timestamps.
- **Financial Leakage Recovery**: Identifies ~$150K+ in annual lost specialty consultation revenue and generates proactive overbooking guidance.

---

## 📜 License
This project is licensed under the Apache 2.0 License. Built for enterprise healthcare data engineering demonstrations using synthetic de-identified data.
