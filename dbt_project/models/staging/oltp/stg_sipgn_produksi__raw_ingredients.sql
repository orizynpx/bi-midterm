select
    id as raw_ingredient_id,
    ingredient_code,
    ingredient_name,
    category,
    base_unit,
    shelf_life_days,
    created_at,
    updated_at
from {{ source('raw_sipgn_produksi', 'raw_ingredients') }}
