{% macro classify_lab_severity(result_val, min_norm, max_norm) %}
    CASE
        WHEN {{ result_val }} IS NULL OR {{ min_norm }} IS NULL OR {{ max_norm }} IS NULL THEN 'UNKNOWN'
        WHEN {{ result_val }} >= {{ min_norm }} AND {{ result_val }} <= {{ max_norm }} THEN 'NORMAL'
        -- Extreme outlier check (> 1.5x upper limit or < 0.6x lower limit)
        WHEN {{ result_val }} > ({{ max_norm }} * 1.5) OR {{ result_val }} < ({{ min_norm }} * 0.6) THEN 'CRITICAL'
        -- Moderate outlier check (> 1.2x upper limit or < 0.8x lower limit)
        WHEN {{ result_val }} > ({{ max_norm }} * 1.2) OR {{ result_val }} < ({{ min_norm }} * 0.8) THEN 'MODERATE'
        ELSE 'MILD'
    END
{% endmacro %}
