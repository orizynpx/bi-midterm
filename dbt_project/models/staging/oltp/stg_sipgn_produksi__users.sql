select
    id as user_id,
    service_unit_id,
    full_name,
    role,
    email,
    is_active,
    created_at,
    updated_at
from {{ source('raw_sipgn_produksi', 'users') }}
