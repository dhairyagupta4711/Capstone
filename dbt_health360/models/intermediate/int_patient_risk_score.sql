with patients as (
    select * from {{ ref('stg_patients') }}
),

visit_history as (
    select * from {{ ref('int_patient_visit_history') }}
),

lab_flags as (
    select * from {{ ref('int_lab_flags') }}
),

prescriptions as (
    select * from {{ ref('stg_prescriptions') }}
),

-- 1. Abnormal labs in last 90 days / overall
patient_lab_summary as (
    select
        patient_id,
        count(lab_result_id) as total_labs_count,
        sum(is_abnormal) as total_abnormal_labs,
        sum(case when severity_level = 'CRITICAL' then 1 else 0 end) as critical_labs_count,
        sum(case when is_abnormal = 1 and test_date >= dateadd('day', -90, current_date()) then 1 else 0 end) as recent_abnormal_labs_90d
    from lab_flags
    group by patient_id
),

-- 2. Prescription counts
patient_rx_summary as (
    select
        patient_id,
        count(prescription_id) as total_prescriptions,
        count(distinct medication) as unique_medications_count
    from prescriptions
    group by patient_id
),

-- 3. Calculate Rule-Based Risk Points
scoring as (
    select
        p.patient_id,
        p.patient_name,
        p.age,
        p.age_group,
        p.gender,
        p.city,
        p.insurance_provider,
        
        coalesce(v.total_appointments, 0) as total_appointments,
        coalesce(v.total_completed_visits, 0) as total_completed_visits,
        coalesce(v.total_no_shows, 0) as total_no_shows,
        coalesce(v.days_since_last_visit, 999) as days_since_last_visit,
        
        coalesce(l.total_abnormal_labs, 0) as total_abnormal_labs,
        coalesce(l.critical_labs_count, 0) as critical_labs_count,
        coalesce(l.recent_abnormal_labs_90d, 0) as recent_abnormal_labs_90d,
        
        coalesce(r.unique_medications_count, 0) as unique_medications_count,
        
        -- Points Breakdown
        (case 
            when p.age >= 65 then 2 
            when p.age >= 45 then 1 
            else 0 
         end) as age_risk_points,
         
        (case 
            when coalesce(v.total_no_shows, 0) >= 3 then 2 
            when coalesce(v.total_no_shows, 0) >= 1 then 1 
            else 0 
         end) as no_show_risk_points,
         
        (coalesce(l.recent_abnormal_labs_90d, 0) * 1 + coalesce(l.critical_labs_count, 0) * 2) as lab_risk_points,
        
        (case 
            when coalesce(r.unique_medications_count, 0) >= 4 then 2 
            when coalesce(r.unique_medications_count, 0) >= 2 then 1 
            else 0 
         end) as rx_risk_points
        
    from patients p
    left join visit_history v on p.patient_id = v.patient_id
    left join patient_lab_summary l on p.patient_id = l.patient_id
    left join patient_rx_summary r on p.patient_id = r.patient_id
),

final_score as (
    select
        *,
        (age_risk_points + no_show_risk_points + lab_risk_points + rx_risk_points) as total_risk_score,
        case
            when (age_risk_points + no_show_risk_points + lab_risk_points + rx_risk_points) >= 6 then 'HIGH'
            when (age_risk_points + no_show_risk_points + lab_risk_points + rx_risk_points) between 3 and 5 then 'MEDIUM'
            else 'LOW'
        end as risk_level,
        concat_ws('; ',
            case when age_risk_points > 0 then 'Senior age band' else null end,
            case when no_show_risk_points > 0 then 'Multiple missed appointments' else null end,
            case when lab_risk_points > 0 then 'Abnormal/Critical lab values detected' else null end,
            case when rx_risk_points > 0 then 'Multiple active medications' else null end
        ) as primary_risk_factors
    from scoring
)

select * from final_score
