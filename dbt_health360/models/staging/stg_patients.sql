with source_patients as (
    select
        trim(patient_id) as patient_id,
        trim(name) as patient_name,
        try_to_date(date_of_birth) as date_of_birth,
        case 
            when lower(trim(gender)) in ('m', 'male') then 'Male'
            when lower(trim(gender)) in ('f', 'female') then 'Female'
            else 'Other'
        end as gender,
        initcap(trim(city)) as city,
        coalesce(nullif(trim(insurance_provider), ''), 'Self-Pay / None') as insurance_provider,
        try_to_date(registration_date) as registration_date,
        _loaded_at,
        _source_file,
        row_number() over (partition by trim(patient_id) order by _loaded_at desc) as row_num
    from {{ source('health360_raw', 'RAW_PATIENTS') }}
    where patient_id is not null and trim(patient_id) != ''
)

select
    patient_id,
    patient_name,
    date_of_birth,
    datediff('year', date_of_birth, current_date()) as age,
    case
        when datediff('year', date_of_birth, current_date()) < 18 then 'Pediatric (<18)'
        when datediff('year', date_of_birth, current_date()) between 18 and 35 then 'Young Adult (18-35)'
        when datediff('year', date_of_birth, current_date()) between 36 and 60 then 'Middle Aged (36-60)'
        else 'Senior (61+)'
    end as age_group,
    gender,
    city,
    insurance_provider,
    registration_date,
    _loaded_at,
    _source_file
from source_patients
where row_num = 1
