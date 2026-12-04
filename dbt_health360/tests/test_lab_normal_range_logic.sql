select
    lab_result_id,
    test_type,
    normal_range_min,
    normal_range_max
from {{ ref('stg_lab_results') }}
where normal_range_min > normal_range_max
