select
    id as production_realization_id,
    production_plan_id,
    production_batch_code,
    cooking_started_at,
    cooking_finished_at,
    portions_produced,
    person_in_charge_id,
    status,
    created_at,
    updated_at
from {{ source('raw_sipgn_produksi', 'production_realizations') }}
