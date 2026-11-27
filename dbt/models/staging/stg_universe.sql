-- One row per security from N-PORT, with a cleaned issuer name for comparisons
select
    security_id, isin, cusip, ticker, issuer_name, issuer_title, reported_lei, n_reported_leis,
    asset_cat, issuer_type, country, currency, n_holdings, n_funds, value_usd, value_rank, "group" as universe_group,
    isin_check_ok, cusip_check_ok, reported_lei_check_ok,
    {{ clean_name('issuer_name') }} as issuer_name_clean
from {{ source('raw', 'universe') }}
