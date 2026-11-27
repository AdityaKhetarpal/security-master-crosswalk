-- Places where two sources (or two funds) disagree about the same security. One security can have several.
with c as (
    select security_id, 'funds report different issuer LEIs' as conflict, value_usd from {{ ref('stg_universe') }} where n_reported_leis > 1
    union all
    select security_id, 'N-PORT LEI differs from GLEIF ISIN map', value_usd from {{ ref('crosswalk') }} where leis_agree = false
    union all
    select security_id, 'ISIN maps to several share-class FIGIs', value_usd from {{ ref('crosswalk') }} where n_share_class > 1
    union all
    select security_id, 'reported LEI not found in GLEIF', value_usd from {{ ref('int_rules') }} where reported_lei is not null and reported_lei_check_ok and not reported_lei_in_gleif
    union all
    select security_id, 'reported LEI retired, merged or annulled', value_usd from {{ ref('int_rules') }}
        where reported_lei_in_gleif and reported_lei_status not in ('ISSUED', 'LAPSED')
    union all
    select security_id, 'identifier fails its check digit', value_usd from {{ ref('int_rules') }} where not check_digits_ok
)
select * from c
