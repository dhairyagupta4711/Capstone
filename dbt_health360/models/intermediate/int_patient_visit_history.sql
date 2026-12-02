with appts as (
    select * from {{ ref('stg_appointments') }}
),

visit_ordered as (
    select
        appointment_id,
        patient_id,
        doctor_id,
        appointment_date,
        visit_type,
        status,
        is_completed,
        is_no_show,
        is_cancelled,
        lag(appointment_date) over (partition by patient_id order by appointment_date, appointment_id) as previous_appointment_date
    from appts
),

visit_enriched as (
    select
        appointment_id,
        patient_id,
        doctor_id,
        appointment_date,
        visit_type,
        status,
        is_completed,
        is_no_show,
        is_cancelled,
        previous_appointment_date,
        case 
            when previous_appointment_date is not null 
                 and datediff('day', previous_appointment_date, appointment_date) <= 30
            then 1 
            else 0 
        end as is_30_day_revisit,
        datediff('day', previous_appointment_date, appointment_date) as days_since_previous_visit
    from visit_ordered
),

patient_aggregates as (
    select
        patient_id,
        count(appointment_id) as total_appointments,
        sum(is_completed) as total_completed_visits,
        sum(is_no_show) as total_no_shows,
        sum(is_cancelled) as total_cancellations,
        min(appointment_date) as first_visit_date,
        max(case when is_completed = 1 then appointment_date else null end) as last_completed_visit_date,
        max(appointment_date) as latest_appointment_date,
        datediff('day', max(case when is_completed = 1 then appointment_date else null end), current_date()) as days_since_last_visit,
        sum(is_30_day_revisit) as total_30_day_revisits
    from visit_enriched
    group by patient_id
)

select * from patient_aggregates
