-- What a person would check, largest first, with the reason and the evidence side by side
select security_id, review_reason, value_rank, value_usd, universe_group, isin, cusip, nport_issuer_name, nport_title,
       figi_name, n_share_class, n_figi, reported_lei, mapped_lei, reported_lei_status, name_similarity
from {{ ref('crosswalk') }}
where status = 'review'
order by value_usd desc
