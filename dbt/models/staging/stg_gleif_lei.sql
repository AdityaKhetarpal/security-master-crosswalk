select lei, legal_name, other_names, country, jurisdiction, category, entity_status, registration_status,
       {{ clean_name('legal_name') }} as legal_name_clean
from {{ source('raw', 'gleif_lei') }}
