with source_doctors as (
    select
        trim(doctor_id) as doctor_id,
        trim(name) as doctor_name,
        initcap(trim(specialty)) as specialty,
        initcap(trim(department)) as department,
        _loaded_at,
        _source_file,
        row_number() over (partition by trim(doctor_id) order by _loaded_at desc) as row_num
    from {{ source('health360_raw', 'RAW_DOCTORS') }}
    where doctor_id is not null and trim(doctor_id) != ''
)

select
    doctor_id,
    doctor_name,
    specialty,
    department,
    _loaded_at,
    _source_file
from source_doctors
where row_num = 1
