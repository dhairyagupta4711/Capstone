{% snapshot snap_patients %}

{{
    config(
        target_database='HEALTH360',
        target_schema='MARTS',
        unique_key='patient_id',
        strategy='check',
        check_cols=['insurance_provider', 'city'],
        invalidate_hard_deletes=True
    )
}}

select
    patient_id,
    patient_name,
    date_of_birth,
    gender,
    city,
    insurance_provider,
    registration_date
from {{ ref('stg_patients') }}

{% endsnapshot %}
