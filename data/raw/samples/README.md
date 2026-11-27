# Probe results

Saved by `scripts/probe.py` in GitHub Actions.

## SEC N-PORT data sets
- page status 403
- 0 zip links; last five: []
- pdf links: []

## OpenFIGI v3 mapping
- status 200; rate headers: {'ratelimit-policy': '25;w=60', 'ratelimit-limit': '25', 'ratelimit-remaining': '24', 'ratelimit-reset': '60'}

## GLEIF
- gleif_record: status 200; rate headers: {}
- gleif_batch: status 200; rate headers: {}
- gleif_isin: status 200; rate headers: {}
- https://mapping.gleif.org/api/v2/isin-lei/latest: status 200, type application/vnd.api+json
- https://mapping.gleif.org/api/v2/isin-lei: status 200, type application/vnd.api+json
- https://www.gleif.org/en/lei-data/lei-mapping/download-isin-to-lei-relationship-files: status 200, type text/html; charset=UTF-8
  links: ['https://www.gleif.org/en/lei-data/lei-mapping/download-isin-to-lei-relationship-files/']

## SEC EDGAR tickers
- https://www.sec.gov/files/company_tickers.json: status 403, 0.0 MB
- https://www.sec.gov/files/company_tickers_exchange.json: status 403, 0.0 MB
