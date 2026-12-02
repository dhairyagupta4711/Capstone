with doctors as (
    select * from {{ ref('stg_doctors') }}
),

doctor_metrics as (
    select * from {{ ref('int_doctor_metrics') }}
)

select
    d.doctor_id,
    d.doctor_name,
    d.specialty,
    d.department,
    coalesce(m.lifetime_appointments, 0) as lifetime_appointments,
    coalesce(m.lifetime_completed_appointments, 0) as lifetime_completed_appointments,
    coalesce(m.lifetime_no_show_appointments, 0) as lifetime_no_show_appointments,
    coalesce(m.lifetime_cancelled_appointments, 0) as lifetime_cancelled_appointments,
    coalesce(m.lifetime_unique_patients, 0) as lifetime_unique_patients,
    coalesce(m.completion_rate_pct, 0.0) as completion_rate_pct,
    coalesce(m.no_show_rate_pct, 0.0) as no_show_rate_pct,
    coalesce(m.cancellation_rate_pct, 0.0) as cancellation_rate_pct,
    d._loaded_at,
    current_timestamp() as dbt_updated_at
from doctors d
left join doctor_metrics m on d.doctor_id = m.doctor_id
