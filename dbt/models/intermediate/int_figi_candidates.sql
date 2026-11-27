-- Collapse OpenFIGI's many listings into one summary per security.
-- Rule 1 passes when the results name exactly one share-class FIGI, or (no share classes, as for most bonds) one FIGI.
with r as (select * from {{ ref('stg_openfigi') }})
select
    s.security_id,
    s.id_type as figi_id_type,
    s.n_results,
    count(distinct r.share_class_figi) as n_share_class,
    count(distinct r.figi) as n_figi,
    count(distinct r.composite_figi) as n_composite,
    min(r.share_class_figi) as share_class_figi,
    coalesce(min(r.composite_figi) filter (where r.exch_code = 'US'), mode(r.composite_figi)) as composite_figi,
    case when count(distinct r.figi) = 1 then min(r.figi) end as single_figi,
    mode(r.figi_name) as figi_name,
    coalesce(min(r.figi_ticker) filter (where r.exch_code = 'US'), mode(r.figi_ticker)) as figi_ticker,
    mode(r.security_type2) as security_type2,
    mode(r.market_sector) as market_sector,
    {{ clean_name('mode(r.figi_name)') }} as figi_name_clean
from {{ ref('stg_openfigi_status') }} s
left join r using (security_id)
group by all
