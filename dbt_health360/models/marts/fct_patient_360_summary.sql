with patients as (
    select * from {{ ref('dim_patients') }}
),

care_gaps as (
    select * from {{ ref('int_care_gap_alerts') }}
),

active_meds as (
    select
        patient_id,
        count(distinct medication) as total_prescribed_medications,
        listagg(distinct medication, ', ') within group (order by medication) as current_medication_list
    from {{ ref('fct_prescriptions') }}
    group by patient_id
)

select
    p.patient_id,
    p.patient_name,
    p.age,
    p.age_group,
    p.gender,
    p.city,
    p.insurance_provider,
    p.registration_date,
    p.risk_score,
    p.risk_level,
    p.primary_risk_factors,
    p.total_appointments,
    p.total_completed_visits,
    p.total_no_shows,
    p.days_since_last_visit,
    p.total_30_day_revisits,
    p.total_abnormal_labs,
    p.critical_labs_count,
    coalesce(m.total_prescribed_medications, 0) as total_prescribed_medications,
    m.current_medication_list,
    cg.latest_hba1c,
    cg.latest_glucose,
    cg.latest_systolic_bp,
    cg.care_gap_status,
    cg.recommended_care_action,
    current_timestamp() as dbt_updated_at
from patients p
left join care_gaps cg on p.patient_id = cg.patient_id
left join active_meds m on p.patient_id = m.patient_id
