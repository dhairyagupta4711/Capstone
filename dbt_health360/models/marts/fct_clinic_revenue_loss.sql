with doctor_metrics as (
    select * from {{ ref('dim_doctors') }}
)

select
    doctor_id,
    doctor_name,
    specialty,
    department,
    lifetime_appointments,
    lifetime_completed_appointments,
    lifetime_no_show_appointments,
    lifetime_cancelled_appointments,
    completion_rate_pct,
    no_show_rate_pct,
    cancellation_rate_pct,
    case
        when department in ('Cardiology', 'Neurology', 'Oncology', 'Orthopedics') then 250.0
        else 150.0
    end as baseline_consultation_fee,
    round(lifetime_no_show_appointments * (case when department in ('Cardiology', 'Neurology', 'Oncology', 'Orthopedics') then 250.0 else 150.0 end), 2) as estimated_no_show_revenue_loss_usd,
    round(lifetime_cancelled_appointments * ((case when department in ('Cardiology', 'Neurology', 'Oncology', 'Orthopedics') then 250.0 else 150.0 end) * 0.5), 2) as estimated_cancellation_loss_usd,
    round(
        (lifetime_no_show_appointments * (case when department in ('Cardiology', 'Neurology', 'Oncology', 'Orthopedics') then 250.0 else 150.0 end)) +
        (lifetime_cancelled_appointments * ((case when department in ('Cardiology', 'Neurology', 'Oncology', 'Orthopedics') then 250.0 else 150.0 end) * 0.5)),
        2
    ) as total_estimated_revenue_leakage_usd,
    case
        when (no_show_rate_pct + cancellation_rate_pct) >= 25.0 then 'High Attrition: 15% Overbooking Buffer Recommended'
        when (no_show_rate_pct + cancellation_rate_pct) >= 15.0 then 'Moderate Attrition: 10% Overbooking Buffer Recommended'
        else 'Low Attrition: 5% Standard Scheduling Buffer'
    end as capacity_optimization_guidance,
    current_timestamp() as dbt_updated_at
from doctor_metrics
