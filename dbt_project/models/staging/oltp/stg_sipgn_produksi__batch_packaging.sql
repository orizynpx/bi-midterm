select
    id as batch_packaging_id,
    production_realization_id as production_realization_id,
    container_code as container_code,
    portions_per_container as portions_per_container,
    packaged_at as packaged_at,
    handover_status as handover_status
from {{ source('raw_sipgn_produksi', 'batch_packaging') }}
