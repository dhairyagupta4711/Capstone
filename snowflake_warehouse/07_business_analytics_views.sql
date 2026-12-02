-- ============================================================================
-- Health360 Snowflake Architecture: Script 07 - SME Business Analytics Views
-- ============================================================================

USE ROLE ROLE_HEALTH360_ANALYST;
USE WAREHOUSE WH_HEALTH360_XS;
USE DATABASE HEALTH360;
USE SCHEMA MARTS;

-- ----------------------------------------------------------------------------
-- USE CASE 1: CHRONIC CARE GAP & PROACTIVE CLINICAL INTERVENTION ENGINE
-- ----------------------------------------------------------------------------
-- Business Problem: Patients with chronic conditions (Diabetes, Hypertension, Renal)
-- who miss routine monitoring (last visit > 90 days ago) suffer severe avoidable 
-- emergency readmissions, costing hospitals millions in uncompensated care.
CREATE OR REPLACE VIEW VW_CHRONIC_CARE_GAP_ALERTS AS
WITH latest_labs AS (
    SELECT 
        patient_id,
        test_type,
        result_value,
        severity_level,
        test_date,
        ROW_NUMBER() OVER (PARTITION BY patient_id, test_type ORDER BY test_date DESC) AS rn
    FROM MARTS.FCT_LAB_RESULTS
)
SELECT 
    p.patient_id,
    p.patient_name,
    p.age,
    p.gender,
    p.city,
    p.insurance_provider,
    p.risk_level,
    p.risk_score,
    p.days_since_last_visit,
    p.total_completed_visits,
    hba1c.result_value AS latest_hba1c,
    hba1c.severity_level AS hba1c_severity,
    fbg.result_value AS latest_glucose,
    bp.result_value AS latest_systolic_bp,
    CASE 
        WHEN p.days_since_last_visit > 90 AND (hba1c.result_value >= 8.0 OR fbg.result_value >= 180.0) 
            THEN 'CRITICAL_DIABETES_CARE_GAP'
        WHEN p.days_since_last_visit > 90 AND bp.result_value >= 140.0 
            THEN 'HYPERTENSION_UNCONTROLLED_GAP'
        WHEN p.days_since_last_visit > 120 AND p.risk_level = 'HIGH' 
            THEN 'HIGH_RISK_OVERDUE_FOLLOWUP'
        ELSE 'ROUTINE_MONITORING'
    END AS care_gap_category,
    CASE 
        WHEN p.days_since_last_visit > 90 AND (hba1c.result_value >= 8.0 OR bp.result_value >= 140.0) 
            THEN 'Outreach Coordinator: Schedule Immediate Physician Telehealth / Lab Panel'
        WHEN p.days_since_last_visit > 120 
            THEN 'Automated Care Portal Reminder & SMS Outreach'
        ELSE 'Maintain Standard Care Plan'
    END AS clinical_recommended_action
FROM MARTS.DIM_PATIENTS p
LEFT JOIN (SELECT * FROM latest_labs WHERE test_type = 'HbA1c' AND rn = 1) hba1c 
    ON p.patient_id = hba1c.patient_id
LEFT JOIN (SELECT * FROM latest_labs WHERE test_type = 'Fasting Blood Glucose' AND rn = 1) fbg 
    ON p.patient_id = fbg.patient_id
LEFT JOIN (SELECT * FROM latest_labs WHERE test_type = 'Blood Pressure Systolic' AND rn = 1) bp 
    ON p.patient_id = bp.patient_id
WHERE p.days_since_last_visit > 60 OR p.risk_level = 'HIGH';


-- ----------------------------------------------------------------------------
-- USE CASE 2: CLINIC REVENUE LEAKAGE & OPTIMAL OVERBOOKING PREDICTOR
-- ----------------------------------------------------------------------------
-- Business Problem: Patient no-shows and late cancellations result in idle doctor hours,
-- wasted clinic capacity, and direct top-line revenue leakage.
CREATE OR REPLACE VIEW VW_CLINIC_REVENUE_LEAKAGE AS
WITH dept_stats AS (
    SELECT 
        d.department,
        d.specialty,
        d.doctor_id,
        d.doctor_name,
        COUNT(a.appointment_id) AS total_scheduled_appointments,
        SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed_appointments,
        SUM(CASE WHEN a.status = 'No-show' THEN 1 ELSE 0 END) AS no_show_appointments,
        SUM(CASE WHEN a.status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_appointments,
        -- Standard clinic average fee per visit ($150 general, $250 specialty)
        CASE 
            WHEN d.department IN ('Cardiology', 'Neurology', 'Oncology', 'Orthopedics') THEN 250.0
            ELSE 150.0 
        END AS avg_consultation_rate
    FROM MARTS.DIM_DOCTORS d
    LEFT JOIN MARTS.FCT_APPOINTMENTS a ON d.doctor_id = a.doctor_id
    GROUP BY d.department, d.specialty, d.doctor_id, d.doctor_name
)
SELECT 
    department,
    specialty,
    doctor_id,
    doctor_name,
    total_scheduled_appointments,
    completed_appointments,
    no_show_appointments,
    cancelled_appointments,
    ROUND((no_show_appointments * 100.0) / NULLIF(total_scheduled_appointments, 0), 2) AS no_show_rate_pct,
    ROUND((cancelled_appointments * 100.0) / NULLIF(total_scheduled_appointments, 0), 2) AS cancellation_rate_pct,
    ROUND((completed_appointments * 100.0) / NULLIF(total_scheduled_appointments, 0), 2) AS completion_rate_pct,
    ROUND(no_show_appointments * avg_consultation_rate, 2) AS estimated_no_show_revenue_loss_usd,
    ROUND(cancelled_appointments * (avg_consultation_rate * 0.5), 2) AS estimated_cancellation_loss_usd,
    ROUND((no_show_appointments * avg_consultation_rate) + (cancelled_appointments * (avg_consultation_rate * 0.5)), 2) AS total_estimated_revenue_leakage_usd,
    -- Recommended overbooking buffer percentage based on historical attrition
    CASE 
        WHEN ((no_show_appointments + cancelled_appointments) * 100.0 / NULLIF(total_scheduled_appointments, 0)) >= 25.0 THEN '15% Slot Overbooking Recommended'
        WHEN ((no_show_appointments + cancelled_appointments) * 100.0 / NULLIF(total_scheduled_appointments, 0)) >= 15.0 THEN '10% Slot Overbooking Recommended'
        ELSE 'Standard Scheduling Buffer (5%)'
    END AS capacity_optimization_strategy
FROM dept_stats;


-- ----------------------------------------------------------------------------
-- USE CASE 3: GERIATRIC POLYPHARMACY & ADVERSE DRUG EVENT RISK MONITOR
-- ----------------------------------------------------------------------------
-- Business Problem: Elderly patients (65+) on 4+ concurrent medications face high 
-- risks of drug-drug interactions, accidental falls, and organ toxicity.
CREATE OR REPLACE VIEW VW_GERIATRIC_POLYPHARMACY_RISK AS
WITH active_patient_meds AS (
    SELECT 
        p.patient_id,
        p.patient_name,
        p.age,
        p.gender,
        p.city,
        p.insurance_provider,
        p.risk_level,
        COUNT(DISTINCT rx.medication) AS active_medication_count,
        LISTAGG(DISTINCT rx.medication, ', ') WITHIN GROUP (ORDER BY rx.medication) AS medication_list
    FROM MARTS.DIM_PATIENTS p
    INNER JOIN MARTS.FCT_PRESCRIPTIONS rx ON p.patient_id = rx.patient_id
    WHERE p.age >= 60
    GROUP BY p.patient_id, p.patient_name, p.age, p.gender, p.city, p.insurance_provider, p.risk_level
)
SELECT 
    patient_id,
    patient_name,
    age,
    gender,
    city,
    insurance_provider,
    risk_level,
    active_medication_count,
    medication_list,
    CASE 
        WHEN active_medication_count >= 5 THEN 'HIGH_POLYPHARMACY_ALERT (5+ Meds)'
        WHEN active_medication_count >= 3 THEN 'MODERATE_POLYPHARMACY_RISK (3-4 Meds)'
        ELSE 'LOW_MEDICATION_BURDEN'
    END AS polypharmacy_classification,
    CASE 
        WHEN active_medication_count >= 5 THEN 'Mandatory Clinical Pharmacist Comprehensive Medication Review (CMR)'
        WHEN active_medication_count >= 3 THEN 'Prescription De-prescribing Review at Next Outpatient Visit'
        ELSE 'Standard Medication Reconciliation'
    END AS pharmacy_action_protocol
FROM active_patient_meds
WHERE active_medication_count >= 3;
