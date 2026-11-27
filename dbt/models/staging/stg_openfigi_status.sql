select security_id, id_type, id_value, n_results, message from {{ source('raw', 'openfigi_status') }}
