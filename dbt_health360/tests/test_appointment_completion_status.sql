-- Test: Ensures that completed appointments have valid non-null patient and doctor linkages
-- and appointment_date is not in the distant future.

select
    appointment_id,
    patient_id,
    doctor_id,
    appointment_date,
    status
from {{ ref('stg_appointments') }}
where (status = 'Completed' and (patient_id is null or doctor_id is null))
   or appointment_date > dateadd('year', 1, current_date())
