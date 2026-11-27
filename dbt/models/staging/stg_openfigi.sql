select
    security_id, figi, name as figi_name, ticker as figi_ticker, exch_code, composite_figi, share_class_figi,
    security_type, security_type2, market_sector, description
from {{ source('raw', 'openfigi') }}
