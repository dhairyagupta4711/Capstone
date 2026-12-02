with doctors as (
    select * from {{ ref('stg_doctors') }}
),

appointments as (
    select * from {{ ref('stg_appointments') }}
),

doctor_monthly_stats as (
    select
        d.doctor_id,
        d.doctor_name,
        d.specialty,
        d.department,
        a.appointment_month,
        count(a.appointment_id) as total_appointments,
        sum(a.is_completed) as completed_appointments,
        sum(a.is_no_show) as no_show_appointments,
        sum(a.is_cancelled) as cancelled_appointments,
        count(distinct a.patient_id) as unique_patients_served
    from doctors d
    left join appointments a on d.doctor_id = a.doctor_id
    group by d.doctor_id, d.doctor_name, d.specialty, d.department, a.appointment_month
),

doctor_overall_summary as (
    select
        d.doctor_id,
        d.doctor_name,
        d.specialty,
        d.department,
        count(a.appointment_id) as lifetime_appointments,
        sum(a.is_completed) as lifetime_completed_appointments,
        sum(a.is_no_show) as lifetime_no_show_appointments,
        sum(a.is_cancelled) as lifetime_cancelled_appointments,
        count(distinct a.patient_id) as lifetime_unique_patients,
        round(sum(a.is_completed) * 100.0 / nullif(count(a.appointment_id), 0), 2) as completion_rate_pct,
        round(sum(a.is_no_show) * 100.0 / nullif(count(a.appointment_id), 0), 2) as no_show_rate_pct,
        round(sum(a.is_cancelled) * 100.0 / nullif(count(a.appointment_id), 0), 2) as cancellation_rate_pct
    from doctors d
    left join appointments a on d.doctor_id = a.doctor_id
    group by d.doctor_id, d.doctor_name, d.specialty, d.department
)

select * from doctor_overall_summary
