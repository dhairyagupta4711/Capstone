{% snapshot snap_doctors %}

{{
    config(
        target_database='HEALTH360',
        target_schema='MARTS',
        unique_key='doctor_id',
        strategy='check',
        check_cols=['department', 'specialty'],
        invalidate_hard_deletes=True
    )
}}

select
    doctor_id,
    doctor_name,
    specialty,
    department
from {{ ref('stg_doctors') }}

{% endsnapshot %}
