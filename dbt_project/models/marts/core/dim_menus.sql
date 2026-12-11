select
    {{ dbt_utils.generate_surrogate_key(['m.menu_id']) }} as menu_key,
    m.menu_id,
    m.menu_code,
    m.menu_name,
    m.target_category,
    m.target_calories,
    m.target_protein_g,
    n.ingredient_count,
    n.total_quantity_g,
    n.calories_kcal,
    n.protein_g,
    n.carbs_g,
    n.fat_g,
    m.is_active
from {{ ref('stg_sipgn_produksi__menus') }} as m
left join {{ ref('int_menu_nutrition') }} as n
    on m.menu_id = n.menu_id
