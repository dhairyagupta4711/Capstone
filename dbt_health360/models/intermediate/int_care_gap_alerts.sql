with patients as (
    select * from {{ ref('stg_patients') }}
),

risk_scores as (
    select * from {{ ref('int_patient_risk_score') }}
),

lab_flags as (
    select * from {{ ref('int_lab_flags') }}
),

latest_labs as (
    select
        patient_id,
        test_type,
        result_value,
        severity_level,
        test_date,
        row_number() over (partition by patient_id, test_type order by test_date desc) as rn
    from lab_flags
)

select
    p.patient_id,
    p.patient_name,
    p.age,
    p.age_group,
    p.gender,
    p.city,
    p.insurance_provider,
    r.total_risk_score as risk_score,
    r.risk_level,
    r.days_since_last_visit,
    r.total_completed_visits,
    hba1c.result_value as latest_hba1c,
    hba1c.severity_level as hba1c_severity,
    fbg.result_value as latest_glucose,
    bp.result_value as latest_systolic_bp,
    case
        when r.days_since_last_visit > 90 and (hba1c.result_value >= 8.0 or fbg.result_value >= 180.0) then 'CRITICAL_DIABETES_CARE_GAP'
        when r.days_since_last_visit > 90 and bp.result_value >= 140.0 then 'HYPERTENSION_UNCONTROLLED_GAP'
        when r.days_since_last_visit > 120 and r.risk_level = 'HIGH' then 'HIGH_RISK_OVERDUE_FOLLOWUP'
        else 'ROUTINE_MONITORING'
    end as care_gap_status,
    case
        when r.days_since_last_visit > 90 and (hba1c.result_value >= 8.0 or bp.result_value >= 140.0) 
            then 'Care Team: Urgent Outreach for Lab & Clinical Re-evaluation'
        when r.days_since_last_visit > 120 
            then 'Automated Care Portal Reminder & SMS Scheduling'
        else 'Standard Maintenance Protocol'
    end as recommended_care_action
from patients p
inner join risk_scores r on p.patient_id = r.patient_id
left join (select * from latest_labs where test_type = 'HbA1c' and rn = 1) hba1c on p.patient_id = hba1c.patient_id
left join (select * from latest_labs where test_type = 'Fasting Blood Glucose' and rn = 1) fbg on p.patient_id = fbg.patient_id
left join (select * from latest_labs where test_type = 'Blood Pressure Systolic' and rn = 1) bp on p.patient_id = bp.patient_id
