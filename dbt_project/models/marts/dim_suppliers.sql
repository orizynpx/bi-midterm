select
    {{ dbt_utils.generate_surrogate_key(['s.supplier_id']) }} as supplier_key,
    s.supplier_id,
    s.supplier_name,
    s.supplier_type,
    s.contact,
    s.address,
    s.verification_status,
    s.created_at
from {{ ref('stg_sipgn_produksi__suppliers') }} as s
