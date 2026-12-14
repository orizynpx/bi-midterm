select
    cast(code as varchar) as product_code,
    product_name,
    brands,
    nutriscore_grade,
    try_cast(energy_kcal_100g as double) as energy_kcal_100g,
    try_cast(proteins_100g as double) as proteins_100g,
    try_cast(carbohydrates_100g as double) as carbohydrates_100g,
    try_cast(fat_100g as double) as fat_100g
from {{ source('raw_apis', 'openfoodfacts_nutrition') }}
