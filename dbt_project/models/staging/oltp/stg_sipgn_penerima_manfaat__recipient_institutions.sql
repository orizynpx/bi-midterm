select
    id as recipient_institution_id,
    distribution_point_id,
    institution_code,
    institution_name,
    institution_type,
    address,
    cast(region_code as varchar) as region_code,
    is_active,
    created_at,
    updated_at
from {{ source('raw_sipgn_penerima_manfaat', 'recipient_institutions') }}
