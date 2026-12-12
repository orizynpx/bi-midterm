select
    id as supplier_id,
    supplier_name as supplier_name,
    supplier_type as supplier_type,
    contact as contact,
    address as address,
    verification_status as verification_status,
    created_at as created_at,
    updated_at as updated_at
from {{ source('raw_sipgn_produksi', 'suppliers') }}
