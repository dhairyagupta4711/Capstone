with lab_flags as (
    select * from {{ ref('int_lab_flags') }}
),

patients as (
    select patient_id, gender, age, age_group, insurance_provider from {{ ref('stg_patients') }}
)

select
    l.lab_result_id,
    l.patient_id,
    l.appointment_id,
    l.test_type,
    l.result_value,
    l.unit,
    l.normal_range_min,
    l.normal_range_max,
    l.test_timestamp,
    l.test_date,
    l.normality_flag,
    l.severity_level,
    l.is_abnormal,
    p.gender as patient_gender,
    p.age as patient_age,
    p.age_group as patient_age_group,
    p.insurance_provider,
    l._loaded_at,
    current_timestamp() as dbt_updated_at
from lab_flags l
left join patients p on l.patient_id = p.patient_id
