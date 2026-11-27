-- The five locked rules (input/ideas/smc-plan.md), checked in order. The first rule a security fails is its review reason.
with base as (
    select u.*, f.* exclude (security_id), i.* exclude (security_id, reported_lei, reported_lei_check_ok),
        jaro_winkler_similarity(u.issuer_name_clean, f.figi_name_clean) as name_similarity
    from {{ ref('stg_universe') }} u
    left join {{ ref('int_figi_candidates') }} f using (security_id)
    left join {{ ref('int_issuer') }} i using (security_id)
),
flags as (
    select *,
        coalesce(n_results, 0) > 0 as has_figi,
        (n_share_class = 1) or (n_share_class = 0 and n_figi = 1) as one_figi,
        coalesce(isin_check_ok, true) and coalesce(cusip_check_ok, true) as check_digits_ok,
        reported_lei is null
            or (reported_lei_check_ok and reported_lei_in_gleif and reported_lei_status in ('ISSUED', 'LAPSED')) as reported_lei_ok,
        coalesce(leis_agree, true) as lei_sources_agree,
        issuer_name_clean <> '' and figi_name_clean <> '' and (
            name_similarity >= 0.80
            or contains(issuer_name_clean, figi_name_clean) or contains(figi_name_clean, issuer_name_clean)) as names_agree
    from base
)
select *,
    case
        when not has_figi then 'no_figi'
        when not one_figi then 'ambiguous_figi'
        when not check_digits_ok then 'invalid_check_digit'
        when reported_lei is not null and not reported_lei_check_ok then 'reported_lei_bad_checksum'
        when reported_lei is not null and not reported_lei_in_gleif then 'reported_lei_not_in_gleif'
        when not reported_lei_ok then 'reported_lei_inactive'
        when not lei_sources_agree then 'lei_disagreement'
        when not names_agree then 'name_mismatch'
    end as review_reason
from flags
