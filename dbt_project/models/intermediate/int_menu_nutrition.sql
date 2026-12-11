with compositions as (

    select
        c.menu_id,
        c.raw_ingredient_id,
        c.quantity_per_portion,
        i.ingredient_code
    from {{ ref('stg_sipgn_produksi__menu_compositions') }} as c
    inner join {{ ref('stg_sipgn_produksi__raw_ingredients') }} as i
        on c.raw_ingredient_id = i.raw_ingredient_id

),

nutrients as (

    select
        c.menu_id,
        c.quantity_per_portion,
        c.quantity_per_portion * n.calories_kcal_per_100g / 100.0 as calories_kcal,
        c.quantity_per_portion * n.protein_g_per_100g / 100.0 as protein_g,
        c.quantity_per_portion * n.carbs_g_per_100g / 100.0 as carbs_g,
        c.quantity_per_portion * n.fat_g_per_100g / 100.0 as fat_g
    from compositions as c
    inner join {{ ref('ingredient_nutrition') }} as n
        on c.ingredient_code = n.ingredient_code

),

aggregated as (

    select
        menu_id,
        count(*) as ingredient_count,
        sum(quantity_per_portion) as total_quantity_g,
        sum(calories_kcal) as calories_kcal,
        sum(protein_g) as protein_g,
        sum(carbs_g) as carbs_g,
        sum(fat_g) as fat_g
    from nutrients
    group by menu_id

)

select
    menu_id,
    ingredient_count,
    round(total_quantity_g, 1) as total_quantity_g,
    round(calories_kcal, 1) as calories_kcal,
    round(protein_g, 1) as protein_g,
    round(carbs_g, 1) as carbs_g,
    round(fat_g, 1) as fat_g
from aggregated
