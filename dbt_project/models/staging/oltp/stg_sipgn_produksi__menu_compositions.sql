select
    id as menu_composition_id,
    menu_id,
    raw_ingredient_id,
    quantity_per_portion,
    unit
from {{ source('raw_sipgn_produksi', 'menu_compositions') }}
