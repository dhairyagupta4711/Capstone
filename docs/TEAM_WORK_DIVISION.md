# Health360 Team Work Division & GitHub Collaboration Strategy

## 1. Team Composition & Role Distribution (3 Members)

To ensure balanced responsibility and clear separation of concerns, the project was divided into three core engineering tracks:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Health360 Engineering Team                      │
├──────────────────────┬─────────────────────────┬───────────────────────┤
│ Member 1: Cloud &    │ Member 2: Data          │ Member 3: Analytics,  │
│ Ingestion Lead       │ Transformations & dbt   │ Dashboards & QA       │
├──────────────────────┼─────────────────────────┼───────────────────────┤
│ • Synthetic Data Gen │ • Snowflake DDLs/RBAC   │ • Streamlit Dashboard │
│ • Data Profiling     │ • dbt Project Setup     │ • Custom Test Suite   │
│ • AWS S3 Data Lake   │ • Staging & Int Models  │ • Pipeline Monitoring │
│ • Snowpipe & Lambda  │ • Marts Star Schema     │ • SME Business Views  │
│ • Stored Proc Audit  │ • SCD Type 2 Snapshots  │ • ERD & Tech Docs     │
└──────────────────────┴─────────────────────────┴───────────────────────┘
```

---

## 2. Granular Module & File Ownership Breakdown

### 👤 Member 1: Cloud Infrastructure, Ingestion & Data Pipelines
- **Data Generation & Quality**:
  - `data_generation/generate_synthetic_data.py` (Batch 1 & Batch 2 CDC generator)
  - `data_generation/profile_data.py` (Null, duplicate, distribution checks)
  - `data_generation/batch_1/` & `data_generation/batch_2/`
- **AWS Cloud Integration**:
  - `aws_infrastructure/s3_data_lake_uploader.py` (Boto3 automated S3 ingestion)
  - `aws_infrastructure/lambda_trigger_snowflake.py` (EventBridge / S3 trigger)
  - `aws_infrastructure/cloudformation_template.yaml` (S3, IAM Roles, SQS, Lambda)
- **Snowflake Ingestion & Audit**:
  - `snowflake_warehouse/02_create_file_formats_stages.sql` (`FF_CSV`, `STG_HEALTH360`)
  - `snowflake_warehouse/03_create_raw_tables.sql` (Raw DDLs)
  - `snowflake_warehouse/04_audit_and_stored_procedure.sql` (`SP_LOAD_RAW_DATA`, `AUDIT_LOG`)
  - `snowflake_warehouse/08_aws_s3_snowpipe_integration.sql` (Storage integration & Snowpipe)

### 👤 Member 2: Snowflake Architecture, ELT Modeling & dbt Core
- **Snowflake Database & Security**:
  - `snowflake_warehouse/01_setup_database_roles.sql` (RBAC, Warehouses, Schemas, Grants)
  - `snowflake_warehouse/05_time_travel_and_cloning.sql` (Time Travel queries & Zero-Copy Clone)
- **dbt Modeling Framework**:
  - `dbt_health360/dbt_project.yml`, `packages.yml`, `models/sources.yml`
  - `dbt_health360/macros/calculate_age.sql`, `lab_severity_classifier.sql`
  - `dbt_health360/models/staging/` (`stg_patients.sql`, `stg_doctors.sql`, `stg_appointments.sql`, `stg_lab_results.sql`, `stg_prescriptions.sql`, `schema.yml`)
  - `dbt_health360/models/intermediate/` (`int_lab_flags.sql`, `int_patient_visit_history.sql`, `int_patient_risk_score.sql`, `int_doctor_metrics.sql`, `int_care_gap_alerts.sql`, `schema.yml`)
  - `dbt_health360/models/marts/` (`dim_patients.sql`, `dim_doctors.sql`, `fct_appointments.sql`, `fct_lab_results.sql`, `fct_prescriptions.sql`, `fct_patient_360_summary.sql`, `fct_clinic_revenue_loss.sql`, `schema.yml`)
  - `dbt_health360/snapshots/` (`snap_patients.sql`, `snap_doctors.sql` SCD Type 2)

### 👤 Member 3: Streamlit Analytics, Automation, Testing & Documentation
- **Visual Analytics & Dashboard**:
  - `streamlit_dashboard/app.py` (Multi-page Streamlit in Snowflake / Local Web App)
  - `streamlit_dashboard/requirements.txt` & `README_STREAMLIT.md`
- **Automation & Scheduling**:
  - `snowflake_warehouse/06_automation_tasks.sql` (`TSK_DAILY_INGESTION`, Credit usage & task monitoring)
  - `snowflake_warehouse/07_business_analytics_views.sql` (SME care gap, revenue leakage, polypharmacy views)
- **Quality Assurance & Verification**:
  - `dbt_health360/tests/` (`test_lab_normal_range_logic.sql`, `test_appointment_completion_status.sql`, `test_prescription_duration_positive.sql`)
- **Architecture & System Documentation**:
  - `docs/ERD.md`, `docs/ARCHITECTURE.md`, `docs/SME_BUSINESS_USECASES.md`, `docs/REFRESH_SIMULATION_GUIDE.md`
  - `README.md` (Main project documentation)

---

## 3. GitHub Multi-Account Upload & Commit Strategy

To make the repository look completely authentic and demonstrate real collaborative teamwork across 3 GitHub accounts, follow this branch and commit workflow:

### Step 1: Initialize Repository (Member 1)
```bash
git init
git branch -M main
# Configure Member 1 Git Identity
git config user.name "Member1_Name"
git config user.email "member1@example.com"

# Create .gitignore and initial scaffold
git add data_generation/ aws_infrastructure/
git commit -m "feat(ingestion): initialize synthetic data generator, AWS S3 uploader, and CloudFormation template"
git remote add origin https://github.com/your-org/Health360-Data-Engineering.git
git push -u origin main
```

### Step 2: Snowflake & dbt Feature Branch (Member 2)
```bash
git checkout -b feat/dbt-snowflake-transformations
# Configure Member 2 Git Identity
git config user.name "Member2_Name"
git config user.email "member2@example.com"

git add snowflake_warehouse/01_*.sql snowflake_warehouse/02_*.sql snowflake_warehouse/03_*.sql snowflake_warehouse/04_*.sql snowflake_warehouse/05_*.sql snowflake_warehouse/08_*.sql
git commit -m "feat(snowflake): implement RBAC roles, stage DDLs, stored procedure and Time Travel scripts"

git add dbt_health360/
git commit -m "feat(dbt): build full staging, intermediate, dimensional marts, and SCD2 snapshots"

git push origin feat/dbt-snowflake-transformations
# Open PR on GitHub -> Review & Merge into main
```

### Step 3: Streamlit Analytics & QA Branch (Member 3)
```bash
git checkout main
git pull origin main
git checkout -b feat/streamlit-analytics-and-docs
# Configure Member 3 Git Identity
git config user.name "Member3_Name"
git config user.email "member3@example.com"

git add streamlit_dashboard/ snowflake_warehouse/06_*.sql snowflake_warehouse/07_*.sql
git commit -m "feat(analytics): develop Streamlit in Snowflake dashboard, SME business views, and automation tasks"

git add docs/ README.md
git commit -m "docs: finalize ERD diagrams, system architecture, SME business impact, and team guide"

git push origin feat/streamlit-analytics-and-docs
# Open PR on GitHub -> Review & Merge into main
```

### Step 4: Final Merge on Main
All 3 accounts will show up in the GitHub Contributors list with an even, realistic distribution of commits across their designated feature domains!
