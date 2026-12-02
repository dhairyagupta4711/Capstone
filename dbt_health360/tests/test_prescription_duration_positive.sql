-- Test: Ensures that prescription durations are strictly positive (> 0 days).
-- Returns any anomalous records with negative or zero duration.

select
    prescription_id,
    patient_id,
    medication,
    duration_in_days
from {{ ref('stg_prescriptions') }}
where duration_in_days <= 0
