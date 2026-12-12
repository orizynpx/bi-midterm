select
    id as production_waste_id,
    service_unit_id as service_unit_id,
    production_realization_id as production_realization_id,
    raw_ingredient_id as raw_ingredient_id,
    quantity as quantity,
    unit as unit,
    disposal_reason as disposal_reason,
    recorded_at as recorded_at
from {{ source('raw_sipgn_produksi', 'production_waste') }}
