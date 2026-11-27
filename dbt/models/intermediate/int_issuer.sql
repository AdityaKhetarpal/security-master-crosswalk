-- Issuer evidence per security: the LEI the funds reported, the LEI(s) GLEIF maps the ISIN to, and both GLEIF records
with mapped as (
    select isin, count(distinct lei) as n_mapped_leis, min(lei) as mapped_lei, list(distinct lei) as mapped_leis
    from {{ ref('stg_gleif_isin_lei') }} group by isin
)
select
    u.security_id,
    u.reported_lei,
    u.reported_lei_check_ok,
    rep.lei is not null as reported_lei_in_gleif,
    rep.registration_status as reported_lei_status,
    rep.legal_name as reported_lei_name,
    m.mapped_lei,
    coalesce(m.n_mapped_leis, 0) as n_mapped_leis,
    m.mapped_leis,
    map.legal_name as mapped_lei_name,
    map.registration_status as mapped_lei_status,
    case when u.reported_lei is null or m.mapped_lei is null then null
         else list_contains(m.mapped_leis, u.reported_lei) end as leis_agree
from {{ ref('stg_universe') }} u
left join mapped m on m.isin = u.isin
left join {{ ref('stg_gleif_lei') }} rep on rep.lei = u.reported_lei
left join {{ ref('stg_gleif_lei') }} map on map.lei = m.mapped_lei
