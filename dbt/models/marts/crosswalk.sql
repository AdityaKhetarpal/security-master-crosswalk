-- Every universe security once, with its status, its identifiers and why it needs a person if it does
select
    r.security_id,
    case when r.review_reason is null then 'resolved' else 'review' end as status,
    r.review_reason,
    r.universe_group, r.value_rank, r.value_usd, r.n_funds, r.n_holdings,
    r.isin, r.cusip, r.ticker as nport_ticker,
    coalesce(r.share_class_figi, r.single_figi) as figi,
    r.share_class_figi, r.composite_figi, r.figi_ticker, r.figi_name, r.security_type2, r.market_sector, r.n_share_class, r.n_figi,
    coalesce(r.reported_lei, case when r.n_mapped_leis = 1 then r.mapped_lei end) as issuer_lei,
    coalesce(r.reported_lei_name, r.mapped_lei_name) as issuer_legal_name,
    r.reported_lei, r.mapped_lei, r.n_mapped_leis, r.reported_lei_status, r.leis_agree,
    case when r.market_sector = 'Equity' then t.cik end as cik,
    r.issuer_name as nport_issuer_name, r.issuer_title as nport_title, r.asset_cat, r.issuer_type, r.country, r.currency,
    round(r.name_similarity, 3) as name_similarity, r.figi_id_type
from {{ ref('int_rules') }} r
left join {{ ref('stg_edgar_tickers') }} t on t.ticker = r.figi_ticker and r.market_sector = 'Equity'
