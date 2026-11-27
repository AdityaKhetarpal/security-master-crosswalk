-- the SEC writes share classes with a dash (BRK-B); OpenFIGI uses a slash (BRK/B)
select cik, name as sec_name, replace(upper(ticker), '-', '/') as ticker, exchange
from {{ source('raw', 'edgar_tickers') }}
qualify row_number() over (partition by replace(upper(ticker), '-', '/') order by cik) = 1
