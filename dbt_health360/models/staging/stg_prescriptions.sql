with source_prescriptions as (
    select
        trim(prescription_id) as prescription_id,
        trim(patient_id) as patient_id,
        trim(doctor_id) as doctor_id,
        trim(appointment_id) as appointment_id,
        trim(medication) as medication,
        trim(dosage) as dosage,
        try_to_number(duration_in_days) as duration_in_days,
        try_to_date(prescription_date) as prescription_date,
        _loaded_at,
        _source_file,
        row_number() over (partition by trim(prescription_id) order by _loaded_at desc) as row_num
    from {{ source('health360_raw', 'RAW_PRESCRIPTIONS') }}
    where prescription_id is not null and trim(prescription_id) != ''
)

select
    prescription_id,
    patient_id,
    doctor_id,
    appointment_id,
    medication,
    dosage,
    coalesce(duration_in_days, 30) as duration_in_days,
    prescription_date,
    dateadd('day', coalesce(duration_in_days, 30), prescription_date) as prescription_end_date,
    _loaded_at,
    _source_file
from source_prescriptions
where row_num = 1
