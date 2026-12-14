select
    id as service_unit_id,
    sppg_code,
    unit_name,
    address,
    cast(region_code as varchar) as region_code,
    daily_portion_capacity,
    is_active,
    created_at,
    updated_at
from {{ source('raw_sipgn_produksi', 'service_units') }}
