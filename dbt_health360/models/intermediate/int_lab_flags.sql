with labs as (
    select * from {{ ref('stg_lab_results') }}
)

select
    lab_result_id,
    patient_id,
    appointment_id,
    test_type,
    result_value,
    unit,
    normal_range_min,
    normal_range_max,
    test_timestamp,
    test_date,
    case
        when result_value is null or normal_range_min is null or normal_range_max is null then 'UNKNOWN'
        when result_value < normal_range_min then 'LOW'
        when result_value > normal_range_max then 'HIGH'
        else 'NORMAL'
    end as normality_flag,
    case
        when result_value is null or normal_range_min is null or normal_range_max is null then 'UNKNOWN'
        when result_value >= normal_range_min and result_value <= normal_range_max then 'NORMAL'
        when result_value > (normal_range_max * 1.5) or result_value < (normal_range_min * 0.6) then 'CRITICAL'
        when result_value > (normal_range_max * 1.2) or result_value < (normal_range_min * 0.8) then 'MODERATE'
        else 'MILD'
    end as severity_level,
    case
        when result_value < normal_range_min or result_value > normal_range_max then 1
        else 0
    end as is_abnormal,
    _loaded_at,
    _source_file
from labs
