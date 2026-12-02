with patients as (
    select * from {{ ref('stg_patients') }}
),

risk_scores as (
    select * from {{ ref('int_patient_risk_score') }}
),

visit_history as (
    select * from {{ ref('int_patient_visit_history') }}
)

select
    p.patient_id,
    p.patient_name,
    p.date_of_birth,
    p.age,
    p.age_group,
    p.gender,
    p.city,
    p.insurance_provider,
    p.registration_date,
    
    coalesce(r.total_risk_score, 0) as risk_score,
    coalesce(r.risk_level, 'LOW') as risk_level,
    r.primary_risk_factors,
    
    coalesce(v.total_appointments, 0) as total_appointments,
    coalesce(v.total_completed_visits, 0) as total_completed_visits,
    coalesce(v.total_no_shows, 0) as total_no_shows,
    coalesce(v.total_cancellations, 0) as total_cancellations,
    v.first_visit_date,
    v.last_completed_visit_date,
    v.days_since_last_visit,
    coalesce(v.total_30_day_revisits, 0) as total_30_day_revisits,
    
    coalesce(r.total_abnormal_labs, 0) as total_abnormal_labs,
    coalesce(r.critical_labs_count, 0) as critical_labs_count,
    coalesce(r.unique_medications_count, 0) as unique_medications_count,
    
    p._loaded_at,
    current_timestamp() as dbt_updated_at
from patients p
left join risk_scores r on p.patient_id = r.patient_id
left join visit_history v on p.patient_id = v.patient_id
