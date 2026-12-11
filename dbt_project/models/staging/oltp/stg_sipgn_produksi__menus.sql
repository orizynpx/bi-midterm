select
    id as menu_id,
    menu_code,
    menu_name,
    target_category,
    target_calories,
    target_protein_g,
    is_active,
    created_at,
    updated_at
from {{ source('raw_sipgn_produksi', 'menus') }}
