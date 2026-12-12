select
    id as production_ingredient_usage_id,
    production_realization_id as production_realization_id,
    raw_ingredient_id as raw_ingredient_id,
    ingredient_receipt_detail_id as ingredient_receipt_detail_id,
    quantity_used as quantity_used
from {{ source('raw_sipgn_produksi', 'production_ingredient_usages') }}
