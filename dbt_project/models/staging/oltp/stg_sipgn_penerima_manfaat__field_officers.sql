select
    id as field_officer_id,
    recipient_institution_id,
    full_name,
    role,
    contact,
    is_active,
    created_at,
    updated_at
from {{ source('raw_sipgn_penerima_manfaat', 'field_officers') }}
