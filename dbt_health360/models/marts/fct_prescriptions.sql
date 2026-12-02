with prescriptions as (
    select * from {{ ref('stg_prescriptions') }}
),

patients as (
    select patient_id, age, age_group, gender, city, insurance_provider from {{ ref('stg_patients') }}
),

doctors as (
    select doctor_id, doctor_name, department, specialty from {{ ref('stg_doctors') }}
)

select
    rx.prescription_id,
    rx.patient_id,
    rx.doctor_id,
    rx.appointment_id,
    rx.medication,
    rx.dosage,
    rx.duration_in_days,
    rx.prescription_date,
    rx.prescription_end_date,
    case
        when rx.prescription_end_date >= current_date() then 1
        else 0
    end as is_currently_active,
    p.age as patient_age,
    p.age_group as patient_age_group,
    p.gender as patient_gender,
    p.city as patient_city,
    p.insurance_provider,
    d.doctor_name,
    d.department as prescribing_department,
    d.specialty as prescribing_specialty,
    rx._loaded_at,
    current_timestamp() as dbt_updated_at
from prescriptions rx
left join patients p on rx.patient_id = p.patient_id
left join doctors d on rx.doctor_id = d.doctor_id
