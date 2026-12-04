# Health360: Master Project Presentation & Defense Guide

---

## 🎯 Executive Elevator Pitch (What to say in the first 30 seconds)

> *"Good morning evaluators and SME mentors. Today, our team is presenting **Health360**, an enterprise-grade healthcare data engineering and clinical intelligence platform.*
>
> *Healthcare organizations face a massive challenge: clinical data lives in disconnected silos—demographics, outpatient visits, diagnostic labs, and pharmacy orders rarely talk to each other in real-time. This leads to missed chronic disease interventions, hospital revenue leakage from unmanaged no-shows, and dangerous adverse drug events.*
>
> *Health360 solves this by building an end-to-end governed data platform on **Snowflake**, engineered with **dbt Core (73/73 tests passing)**, automated cloud ingestion via **AWS S3 & Lambda**, and delivered through a role-based **React + FastAPI Web Portal** with embedded **Streamlit Clinical Intelligence**."*

---

## 🏗️ Slide-by-Slide Presentation Structure

```
┌────────────────────────────────────────────────────────────────────────┐
│                      Presentation Flow Roadmap                         │
│                                                                        │
│  [1. Problem & Vision] ──► [2. Architecture & Data Flow]               │
│                                     │                                  │
│  [4. SME Business Value] ◄── [3. dbt ELT Modeling & Layers]            │
│         │                                                              │
│  [5. Web Portal & Auth]  ──► [6. Live Demo Script] ──► [7. Q&A Prep]  │
└────────────────────────────────────────────────────────────────────────┘
```

---

### Slide 1: The Problem & Solution Overview

- **Industry Pain Points**:
  - Fragmented data across EHRs, LIMS (Lab systems), and Pharmacy platforms.
  - Reactive rather than proactive care for chronic diseases (Diabetes, Hypertension).
  - High no-show rates (~20-25%) causing clinic revenue loss without predictive overbooking buffers.
  - Polypharmacy risks in elderly patients taking 5+ concurrent medications.
- **The Health360 Solution**:
  - Centralized **Patient 360** multi-domain warehouse.
  - Automated daily batch & CDC ingestion tracking.
  - Production dbt transformation pipeline with automated data quality assertions.
  - Dual delivery: Operational portal for clinical staff and interactive analytics for executives.

---

### Slide 2: End-to-End System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           Data Flow Journey                             │
├─────────────────┬───────────────────┬───────────────────┬───────────────┤
│ 1. Ingestion    │ 2. Storage & RAW  │ 3. Transformations│ 4. Delivery   │
├─────────────────┼───────────────────┼───────────────────┼───────────────┤
│ • CSV Batches   │ • Snowflake Stage │ • dbt Staging     │ • React Web   │
│ • AWS S3 Lake   │ • RAW Tables      │ • dbt Intermediate│   Portal (RLS)│
│ • Lambda Event  │ • SP_LOAD_RAW     │ • dbt Marts (Star)│ • Streamlit   │
│ • Manual Entry  │ • AUDIT_LOG       │ • SCD2 Snapshots  │   Dashboards  │
│ • Bulk Upload   │ • Time Travel     │ • 73/73 SQL Tests │ • Power BI    │
└─────────────────┴───────────────────┴───────────────────┴───────────────┘
```

#### How Everything is Connected:
1. **Data Ingestion**: Synthetic clinical data (1,000 patients, 50 doctors, 3,116 visits, 3,604 lab tests, 3,522 prescriptions) is uploaded via AWS S3 or the Web Portal.
2. **Landing (RAW Layer)**: Data lands in Snowflake `HEALTH360.RAW` via `SP_LOAD_RAW_DATA` with automatic execution audit logging in `AUDIT_LOG`.
3. **ELT Transformation (dbt Core)**:
   - `RAW` ➔ `STAGING` (Views): Standardizes column types, formats dates, and normalizes casing.
   - `STAGING` ➔ `INTERMEDIATE` (Tables): Calculates visit histories, evaluates biomarker normal ranges, computes composite clinical risk scores, and flags chronic care gaps.
   - `INTERMEDIATE` ➔ `MARTS` (Dimensional Star Schema): Produces `DIM_PATIENTS`, `DIM_DOCTORS`, `FCT_APPOINTMENTS`, `FCT_LAB_RESULTS`, `FCT_PRESCRIPTIONS`, `FCT_PATIENT_360_SUMMARY`, and `FCT_CLINIC_REVENUE_LOSS`.
   - `SNAPSHOTS` (SCD Type 2): Tracks historical changes in patient cities or doctor departments over time with `dbt_valid_from` and `dbt_valid_to`.
4. **Analytics & Application Layer**:
   - **React Web Portal (Port 3000)**: Role-based clinical directory, partial patient registration, bulk CSV uploader, and auto-credential engine.
   - **FastAPI Backend (Port 8000)**: Authenticates JWT tokens, writes records to Snowflake RAW, and automatically triggers `dbt build` in the background.
   - **Streamlit in Snowflake (Port 8501)**: Live multi-page clinical intelligence suite embedded seamlessly inside the React portal.

---

### Slide 3: The 3 High-Impact SME Business Use Cases

Our SME mentor requested features that deliver real organizational and clinical ROI beyond academic schemas:

#### 1. 🩸 Chronic Care Gap Intervention Engine
- **Clinical Logic**: Flags diabetic patients with critical $\text{HbA1c} \ge 8.0\%$ or hypertensive patients with $\text{Systolic BP} \ge 140\text{ mmHg}$ who have not attended an outpatient follow-up in $>90$ days.
- **Business Impact**: Prevents costly emergency department admissions and acute cardiac/renal complications through proactive automated outreach.

#### 2. 💰 Clinic Revenue Leakage & Overbooking Optimizer
- **Financial Logic**: Quantifies lost consultation revenue from patient no-shows and cancellations across clinical departments ($\text{No-Show Rate} \times \text{Slot Fee}$).
- **Business Impact**: Dynamically computes recommended slot overbooking buffers (e.g. overbooking Cardiology by +15%) to maintain 100% provider utilization without extending clinic wait times.

#### 3. 💊 Geriatric Polypharmacy Protection
- **Patient Safety Logic**: Automatically detects elderly patients ($\text{age} \ge 60$) prescribed $\ge 5$ concurrent active medications across multiple providers.
- **Business Impact**: Eliminates adverse drug-drug interactions (ADEs) by enforcing clinical pharmacist medication therapy management (MTM) reviews.

---

### Slide 4: Data Quality & Governance Framework

- **dbt Test Suite (73/73 Tests Passing)**:
  - **Uniqueness & Not-Null**: Primary key validation across all staging and mart models.
  - **Referential Integrity**: Relationship foreign key tests between facts and dimensions.
  - **Accepted Values**: Validates categoricals (Gender: `Male`/`Female`/`Other`, Status: `Completed`/`No-show`/`Cancelled`).
  - **Custom Business Rules**:
    - `test_lab_normal_range_logic.sql`: Asserts `normal_range_min <= normal_range_max`.
    - `test_appointment_completion_status.sql`: Verifies encounter completion logic.
    - `test_prescription_duration_positive.sql`: Asserts medication duration $>0$.
- **Snowflake Enterprise Governance**:
  - **RBAC Matrix**: `ADMIN_ROLE` (Full DDL/DML), `DATA_ENGINEER_ROLE` (ELT & Stage write), `ANALYST_ROLE` (Read-only Marts).
  - **Time Travel & Zero-Copy Clone**: `MARTS_DEV_CLONE` enables safe sandbox testing with 0 additional storage cost.

---

### Slide 5: Hybrid Web Portal & Authentication Architecture

- **Multi-Role RBAC**:
  - **Doctor & Nurse**: Full clinical directory (1,000+ patients), search & pagination, "Inspect 360" deep dive, partial data entry, bulk CSV upload, manual/auto dbt pipeline trigger.
  - **Patient**: HIPAA Row-Level Security (RLS) restricts queries strictly to `WHERE patient_id = :authenticated_user_id`.
- **Partial Data Ingestion (NULL Friendly)**:
  - Clinical staff can register a patient with baseline demographics; pending lab results or unconfirmed diagnoses are safely ingested as `NULL`.
- **Asynchronous dbt Triggering (Zero Cloud Dependency)**:
  - Every upload or patient creation writes to Snowflake RAW and dispatches a background worker executing `dbt build --profiles-dir .` with live log streaming.

---

## 🎬 Live Demonstration Script (Step-by-Step)

Follow this exact sequence during your live demo:

### Step 1: Doctor / Nurse Portal & Patient 360 Inspection
1. Open `http://localhost:3000`. Click the **"👨‍⚕️ Doctor"** preset (`dr.smith` / `Doctor@Health360`) and log in.
2. Show the **Patients Directory**: Highlight the live count badge (`1000 Patients`), search bar, and clean pagination controls (`15/20/50 rows per page`).
3. Click **"Inspect 360"** on any patient (e.g. `PAT_00001`):
   - Point out their **Blood Group** (`A+`), **Primary Diagnosis** (*Essential Hypertension Stage 2*), **Vitals Panel** (BP, Heart Rate, SpO2, BMI), **Diagnostic Lab Reports**, **Active Prescriptions**, and **Visit Encounters**.

### Step 2: Register a Single Patient with Partial Data & Auto-dbt Trigger
1. Click the **"Register Patient"** tab.
2. Enter a new patient (e.g., *Emily Watson, Female, O+*, leave contact/address optional).
3. Check *"Auto-generate login credentials"* and click **"Save Patient & Trigger dbt Build"**.
4. Show the auto-generated credentials on screen and point to the top navbar dbt status badge showing **"Transforming..."** as `dbt build` executes in the background.

### Step 3: Streamlit Clinical Intelligence
1. Click the **"Streamlit Analytics Dashboard"** tab inside the portal.
2. Show the **Executive KPI Overview**: Point out real-time cohort counts, completion rates, and abnormal lab rates.
3. Switch to **"💡 SME Business Use Cases"**: Show the Care Gap Interventions table, Revenue Loss by Department chart, and Geriatric Polypharmacy alerts.

### Step 4: Patient Portal (Row-Level Security Proof)
1. Log out and click the **"👤 Patient"** preset (`pat.john` / `Patient@Health360`).
2. Show that the patient **only** sees their own record (`PAT_00001`), their vitals, lab biomarker interpretations, and medication schedule.
3. Show that their Streamlit view automatically filters to their individual profile.

---

## 👥 Team Work Division & GitHub Collaboration

| Team Member | Engineering Track | Key Deliverables |
| :--- | :--- | :--- |
| **Member 1 (Cloud & Ingestion Lead)** | Data Generation, Ingestion, AWS Lake | `data_generation/*`, `aws_infrastructure/*`, `snowflake_warehouse/02_*.sql`, `03_*.sql`, `04_*.sql`, `08_*.sql` |
| **Member 2 (Warehouse & dbt Lead)** | Snowflake Architecture & dbt Core ELT | `snowflake_warehouse/01_*.sql`, `05_*.sql`, `dbt_health360/models/*`, `snapshots/*`, `macros/*` |
| **Member 3 (Analytics & QA Lead)** | Web Portal, Streamlit UI, Testing, Docs | `web_portal/*`, `streamlit_dashboard/*`, `snowflake_warehouse/06_*.sql`, `07_*.sql`, `dbt_health360/tests/*`, `docs/*` |

---

## 🧠 Anticipated Evaluator Questions & Winning Answers

#### Q1: "Why did you choose an ELT pattern with dbt instead of traditional ETL with Python scripts?"
> *"Traditional ETL transforms data in an external compute engine before loading, creating bottlenecks and vendor lock-in. With ELT using dbt on Snowflake, we land raw data directly into Snowflake's elastic compute layer and leverage dbt for modular, version-controlled, testable SQL transformations. This gives us automatic dependency DAGs, built-in documentation, and zero egress costs."*

#### Q2: "How does the system handle schema changes and historical dimension tracking?"
> *"We implemented dbt Snapshots using Slowly Changing Dimensions (SCD Type 2). When a patient moves to a new city or a doctor changes departments, dbt automatically expires the previous record with `dbt_valid_to` and inserts a new active record (`dbt_valid_to IS NULL`). This guarantees point-in-time accuracy for historical reporting."*

#### Q3: "What prevents a patient from modifying URL parameters to see another patient's data?"
> *"We enforce multi-tier security. At the API level, the FastAPI backend decodes the authenticated JWT token and binds requests to the user's encrypted `patient_id`. At the database level, Snowflake RBAC prevents unauthorized role escalation, and Streamlit query parameters are strictly constrained by session context."*

#### Q4: "How does the pipeline handle partial or missing clinical data during upload?"
> *"In clinical settings, lab results or follow-up dates often arrive days after patient admission. Our Snowflake RAW DDLs and dbt staging layers (`stg_patients`, `stg_lab_results`) are explicitly designed with nullable fields. dbt intermediate models use `COALESCE` and default value fallbacks so data quality assertions never fail on pending data."*
