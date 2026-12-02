# Health360 Data Model & Entity Relationship Diagram (ERD)

## 1. Domain Entities & Relationships
The Health360 platform models outpatient clinical encounters across five core operational entities:
- **Patients** (`RAW_PATIENTS` / `DIM_PATIENTS`): Core demographic, insurance, and clinical risk attributes.
- **Doctors** (`RAW_DOCTORS` / `DIM_DOCTORS`): Medical providers, specialty, department, and operational KPIs.
- **Appointments** (`RAW_APPOINTMENTS` / `FCT_APPOINTMENTS`): Encounters, visit types, and attendance statuses.
- **Lab Results** (`RAW_LAB_RESULTS` / `FCT_LAB_RESULTS`): Quantitative diagnostic tests, reference ranges, and severity flags.
- **Prescriptions** (`RAW_PRESCRIPTIONS` / `FCT_PRESCRIPTIONS`): Medication orders, dosages, and regimen durations.

---

## 2. Mermaid Entity-Relationship Diagram

```mermaid
erDiagram
    PATIENTS ||--o{ APPOINTMENTS : "schedules / attends"
    DOCTORS ||--o{ APPOINTMENTS : "conducts encounter"
    PATIENTS ||--o{ LAB_RESULTS : "undergoes test"
    APPOINTMENTS ||--o{ LAB_RESULTS : "orders lab panel"
    PATIENTS ||--o{ PRESCRIPTIONS : "receives medication"
    DOCTORS ||--o{ PRESCRIPTIONS : "prescribes"
    APPOINTMENTS ||--o{ PRESCRIPTIONS : "originates order"

    PATIENTS {
        varchar patient_id PK "Unique Patient Identifier"
        varchar patient_name "Full Name"
        date date_of_birth "Date of Birth"
        int age "Calculated Age"
        varchar age_group "Pediatric / Young Adult / Middle / Senior"
        varchar gender "Male / Female / Other"
        varchar city "Residential City"
        varchar insurance_provider "Payer / Health Plan"
        date registration_date "Cohort Registration Date"
        int total_risk_score "Rule-Based Risk Score"
        varchar risk_level "LOW / MEDIUM / HIGH"
        int total_completed_visits "Visit Count"
        int days_since_last_visit "Recency in Days"
    }

    DOCTORS {
        varchar doctor_id PK "Unique Provider Identifier"
        varchar doctor_name "Provider Full Name"
        varchar specialty "Clinical Specialty"
        varchar department "Clinical Department"
        int lifetime_appointments "Total Scheduled"
        int lifetime_completed_appointments "Total Completed"
        float completion_rate_pct "Completion %"
        float no_show_rate_pct "No-Show %"
        float cancellation_rate_pct "Cancellation %"
    }

    APPOINTMENTS {
        varchar appointment_id PK "Unique Appointment Identifier"
        varchar patient_id FK "References PATIENTS"
        varchar doctor_id FK "References DOCTORS"
        timestamp appointment_timestamp "Encounter Datetime"
        date appointment_date "Encounter Date"
        varchar visit_type "Consultation / Follow-up / Routine / Emergency"
        varchar status "Completed / No-show / Cancelled"
        int is_completed "Binary Flag"
        int is_no_show "Binary Flag"
        int is_cancelled "Binary Flag"
    }

    LAB_RESULTS {
        varchar lab_result_id PK "Unique Lab Identifier"
        varchar patient_id FK "References PATIENTS"
        varchar appointment_id FK "References APPOINTMENTS"
        varchar test_type "HbA1c / Glucose / Cholesterol / Creatinine / etc"
        float result_value "Measured Numerical Value"
        varchar unit "% / mg/dL / g/dL / mmHg / U/L"
        float normal_range_min "Lower Normal Threshold"
        float normal_range_max "Upper Normal Threshold"
        timestamp test_timestamp "Diagnostic Datetime"
        varchar normality_flag "NORMAL / LOW / HIGH"
        varchar severity_level "NORMAL / MILD / MODERATE / CRITICAL"
        int is_abnormal "Binary Flag"
    }

    PRESCRIPTIONS {
        varchar prescription_id PK "Unique Prescription Identifier"
        varchar patient_id FK "References PATIENTS"
        varchar doctor_id FK "References DOCTORS"
        varchar appointment_id FK "References APPOINTMENTS"
        varchar medication "Drug Name"
        varchar dosage "Dose Strength"
        int duration_in_days "Regimen Duration (Days)"
        date prescription_date "Date Prescribed"
        date prescription_end_date "Estimated Completion Date"
        int is_currently_active "Active Flag"
    }
```

---

## 3. Data Dictionary & Key Mapping

| Table / Mart | Primary Key | Foreign Keys | Key Attributes & Business Meaning |
| :--- | :--- | :--- | :--- |
| `DIM_PATIENTS` | `patient_id` | N/A | Patient demographics, SCD Type 2 tracking, composite risk score, visit recency, and care gap indicator. |
| `DIM_DOCTORS` | `doctor_id` | N/A | Provider details, department specialty, aggregated appointment completion rates, and no-show attrition KPIs. |
| `FCT_APPOINTMENTS` | `appointment_id` | `patient_id` -> `DIM_PATIENTS`<br>`doctor_id` -> `DIM_DOCTORS` | Individual encounter facts, visit classification, completion flag, and attendance outcomes. |
| `FCT_LAB_RESULTS` | `lab_result_id` | `patient_id` -> `DIM_PATIENTS`<br>`appointment_id` -> `FCT_APPOINTMENTS` | Diagnostic biomarker readings, normal range evaluation (`LOW`/`NORMAL`/`HIGH`), and severity classification (`CRITICAL`/`MODERATE`/`MILD`). |
| `FCT_PRESCRIPTIONS` | `prescription_id` | `patient_id` -> `DIM_PATIENTS`<br>`doctor_id` -> `DIM_DOCTORS`<br>`appointment_id` -> `FCT_APPOINTMENTS` | Medication orders, duration in days, dosage specification, active status calculation, and polypharmacy monitoring. |
| `FCT_PATIENT_360_SUMMARY` | `patient_id` | N/A | Consolidated gold mart combining patient vitals, latest lab readings, active medication lists, and care gap alerts. |
| `FCT_CLINIC_REVENUE_LOSS` | `doctor_id` | N/A | Financial mart modeling revenue leakage from no-shows and calculating optimal slot overbooking percentages. |
