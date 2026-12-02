with source_appointments as (
    select
        trim(appointment_id) as appointment_id,
        trim(patient_id) as patient_id,
        trim(doctor_id) as doctor_id,
        try_to_timestamp(appointment_date) as appointment_timestamp,
        try_to_date(appointment_date) as appointment_date,
        initcap(trim(visit_type)) as visit_type,
        case
            when lower(trim(status)) in ('completed', 'complete') then 'Completed'
            when lower(trim(status)) in ('no-show', 'noshow', 'no show') then 'No-show'
            when lower(trim(status)) in ('cancelled', 'canceled', 'cancel') then 'Cancelled'
            else 'Unknown'
        end as status,
        _loaded_at,
        _source_file,
        row_number() over (partition by trim(appointment_id) order by _loaded_at desc) as row_num
    from {{ source('health360_raw', 'RAW_APPOINTMENTS') }}
    where appointment_id is not null and trim(appointment_id) != ''
)

select
    appointment_id,
    patient_id,
    doctor_id,
    appointment_timestamp,
    appointment_date,
    date_trunc('month', appointment_date) as appointment_month,
    visit_type,
    status,
    case when status = 'Completed' then 1 else 0 end as is_completed,
    case when status = 'No-show' then 1 else 0 end as is_no_show,
    case when status = 'Cancelled' then 1 else 0 end as is_cancelled,
    _loaded_at,
    _source_file
from source_appointments
where row_num = 1
