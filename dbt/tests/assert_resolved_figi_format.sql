-- A FIGI is 12 characters: BBG plus nine letters or digits
select security_id, figi from {{ ref('security_master') }} where not regexp_full_match(figi, 'BBG[0-9A-Z]{9}')
