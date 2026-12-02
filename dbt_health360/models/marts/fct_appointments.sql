with appointments as (
    select * from {{ ref('stg_appointments') }}
),

patients as (
    select patient_id, city, insurance_provider, age_group from {{ ref('stg_patients') }}
),

doctors as (
    select doctor_id, department, specialty from {{ ref('stg_doctors') }}
)

select
    a.appointment_id,
    a.patient_id,
    a.doctor_id,
    a.appointment_timestamp,
    a.appointment_date,
    a.appointment_month,
    a.visit_type,
    a.status,
    a.is_completed,
    a.is_no_show,
    a.is_cancelled,
    p.city as patient_city,
    p.insurance_provider,
    p.age_group,
    d.department as doctor_department,
    d.specialty as doctor_specialty,
    a._loaded_at,
    current_timestamp() as dbt_updated_at
from appointments a
left join patients p on a.patient_id = p.patient_id
left join doctors d on a.doctor_id = d.doctor_id
