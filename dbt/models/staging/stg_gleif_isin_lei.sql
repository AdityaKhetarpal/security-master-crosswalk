select distinct isin, lei from {{ source('raw', 'gleif_isin_lei') }} where lei is not null and isin is not null
