select
    {{ dbt_utils.generate_surrogate_key(['i.raw_ingredient_id']) }} as ingredient_key,
    i.raw_ingredient_id,
    i.ingredient_code,
    i.ingredient_name,
    i.category,
    i.base_unit,
    i.shelf_life_days,
    n.calories_kcal_per_100g,
    n.protein_g_per_100g,
    n.carbs_g_per_100g,
    n.fat_g_per_100g
from {{ ref('stg_sipgn_produksi__raw_ingredients') }} as i
left join {{ ref('ingredient_nutrition') }} as n
    on i.ingredient_code = n.ingredient_code
