with source_labs as (
    select
        trim(lab_result_id) as lab_result_id,
        trim(patient_id) as patient_id,
        trim(appointment_id) as appointment_id,
        trim(test_type) as test_type,
        try_to_double(result_value) as result_value,
        trim(unit) as unit,
        try_to_double(normal_range_min) as normal_range_min,
        try_to_double(normal_range_max) as normal_range_max,
        try_to_timestamp(test_date) as test_timestamp,
        try_to_date(test_date) as test_date,
        _loaded_at,
        _source_file,
        row_number() over (partition by trim(lab_result_id) order by _loaded_at desc) as row_num
    from {{ source('health360_raw', 'RAW_LAB_RESULTS') }}
    where lab_result_id is not null and trim(lab_result_id) != ''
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
    _loaded_at,
    _source_file
from source_labs
where row_num = 1
