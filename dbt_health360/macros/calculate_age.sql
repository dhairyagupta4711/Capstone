{% macro calculate_age(dob_column) %}
    DATEDIFF('year', TRY_TO_DATE({{ dob_column }}), CURRENT_DATE())
{% endmacro %}
