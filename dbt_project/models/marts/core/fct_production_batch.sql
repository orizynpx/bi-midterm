with batches as (

    select * from {{ ref('int_production_batches') }}

),

dates as (

    select date_key, date_day from {{ ref('dim_date') }}

),

service_units as (

    select service_unit_key, service_unit_id, region_key, sppg_code
    from {{ ref('dim_service_unit') }}

),

menus as (

    select menu_key, menu_id from {{ ref('dim_menus') }}

),

employees as (

    select employee_key, employee_id from {{ ref('dim_employees') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['b.production_realization_id']) }} as production_batch_key,
    b.production_realization_id,
    b.production_batch_code,
    b.production_plan_id,
    d.date_key,
    s.service_unit_key,
    s.sppg_code,
    s.region_key,
    m.menu_key,
    e.employee_key as chef_key,
    b.production_date,
    b.target_portions,
    b.portions_produced,
    b.portions_variance,
    b.yield_ratio,
    b.cooking_started_at,
    b.cooking_finished_at,
    b.cooking_minutes,
    b.quality_pass,
    b.food_temperature_c,
    b.organoleptic_result,
    b.waste_quantity,
    b.ingredient_cost,
    b.cost_per_portion,
    b.ingredient_line_count,
    b.status
from batches as b
left join dates as d
    on b.production_date = d.date_day
left join service_units as s
    on b.service_unit_id = s.service_unit_id
left join menus as m
    on b.menu_id = m.menu_id
left join employees as e
    on b.person_in_charge_id = e.employee_id
