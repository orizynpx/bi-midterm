with movements as (

    select
        service_unit_key,
        region_key,
        date_key,
        movement_date,
        ingredient_key,
        ingredient_code,
        ingredient_name,
        ingredient_category,
        base_unit,
        sum(case when is_inbound then quantity else 0 end) as inbound_quantity,
        sum(case when is_production_use then quantity else 0 end) as usage_quantity,
        sum(case when is_damaged then quantity else 0 end) as damaged_quantity,
        sum(case when is_inbound then movement_value else 0 end) as inbound_value,
        sum(case when is_production_use then movement_value else 0 end) as usage_value,
        sum(case when is_damaged then movement_value else 0 end) as damaged_value,
        sum(signed_quantity) as net_quantity,
        avg(unit_price) as avg_unit_price
    from {{ ref('fct_inventory_movement') }}
    group by
        service_unit_key,
        region_key,
        date_key,
        movement_date,
        ingredient_key,
        ingredient_code,
        ingredient_name,
        ingredient_category,
        base_unit

)

select
    m.service_unit_key,
    u.sppg_code,
    m.region_key,
    m.date_key,
    m.movement_date,
    m.ingredient_key,
    m.ingredient_code,
    m.ingredient_name,
    m.ingredient_category,
    m.base_unit,
    m.inbound_quantity,
    m.usage_quantity,
    m.damaged_quantity,
    m.inbound_value,
    m.usage_value,
    m.damaged_value,
    m.avg_unit_price,
    sum(m.net_quantity) over (
        partition by m.service_unit_key, m.ingredient_key
        order by m.movement_date
        rows between unbounded preceding and current row
    ) as closing_quantity
from movements as m
left join {{ ref('dim_service_unit') }} as u
    on m.service_unit_key = u.service_unit_key
