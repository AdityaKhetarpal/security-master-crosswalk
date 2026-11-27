{# Lower-case a company name and drop punctuation and legal-form words, so "Apple Inc." and "APPLE INC" compare equal.
   The same cleaning is applied to both sides of every name comparison. #}
{% macro clean_name(col) -%}
trim(regexp_replace(
    regexp_replace(
        regexp_replace(lower(coalesce({{ col }}, '')), '[^a-z0-9 ]', ' ', 'g'),
        '\b(the|inc|incorporated|corp|corporation|co|company|cos|ltd|limited|plc|llc|lp|sa|ag|nv|se|spa|asa|ab|oyj|bhd|tbk|pcl|holdings?|group|grp|cl|class|com|common|shs|new|adr|ads|sponsored|reg|ord)\b',
        ' ', 'g'),
    '\s+', ' ', 'g'))
{%- endmacro %}
