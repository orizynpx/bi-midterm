select
    id as shipment_load_id,
    delivery_order_id,
    distribution_point_id,
    container_asset_id,
    production_batch_code,
    portion_count,
    loaded_at,
    temperature_at_loading_c
from {{ source('raw_sipgn_distribusi', 'shipment_loads') }}
