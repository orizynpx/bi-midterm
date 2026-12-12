select
    id as container_asset_id,
    service_unit_id as service_unit_id,
    container_code as container_code,
    container_type as container_type,
    portion_capacity as portion_capacity,
    condition as condition,
    created_at as created_at,
    updated_at as updated_at
from {{ source('raw_sipgn_distribusi', 'container_assets') }}
