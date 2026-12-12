with movements as (

    select * from {{ ref('int_inventory_movements') }}

),

dates as (

    select date_key, date_day from {{ ref('dim_date') }}

),

service_units as (

    select service_unit_key, service_unit_id, region_key, sppg_code
    from {{ ref('dim_service_unit') }}

),

ingredients as (

    select ingredient_key, raw_ingredient_id from {{ ref('dim_ingredients') }}

),

suppliers as (

    select supplier_key, supplier_id from {{ ref('dim_suppliers') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['m.stock_mutation_id']) }} as inventory_movement_key,
    m.stock_mutation_id,
    d.date_key,
    s.service_unit_key,
    s.sppg_code,
    s.region_key,
    i.ingredient_key,
    sp.supplier_key,
    m.movement_date,
    m.mutated_at,
    m.mutation_type,
    m.is_inbound,
    m.is_production_use,
    m.is_damaged,
    m.quantity,
    m.signed_quantity,
    m.unit_price,
    m.movement_value,
    m.ingredient_code,
    m.ingredient_name,
    m.ingredient_category,
    m.base_unit
from movements as m
left join dates as d
    on m.movement_date = d.date_day
left join service_units as s
    on m.service_unit_id = s.service_unit_id
left join ingredients as i
    on m.raw_ingredient_id = i.raw_ingredient_id
left join suppliers as sp
    on m.supplier_id = sp.supplier_id
