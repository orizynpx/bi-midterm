select
    id as production_plan_id,
    service_unit_id,
    menu_id,
    production_date,
    target_portions,
    approved_by,
    status,
    created_at,
    updated_at
from {{ source('raw_sipgn_produksi', 'production_plans') }}
