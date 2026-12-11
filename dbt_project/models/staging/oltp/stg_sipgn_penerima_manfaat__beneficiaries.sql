select
    id as beneficiary_id,
    recipient_institution_id,
    target_group_id,
    encrypted_nik,
    nisn,
    full_name,
    date_of_birth,
    gender,
    target_category,
    is_active,
    created_at,
    updated_at
from {{ source('raw_sipgn_penerima_manfaat', 'beneficiaries') }}
