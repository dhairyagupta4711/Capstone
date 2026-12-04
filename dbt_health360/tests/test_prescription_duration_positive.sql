select
    prescription_id,
    patient_id,
    medication,
    duration_in_days
from {{ ref('stg_prescriptions') }}
where duration_in_days <= 0
