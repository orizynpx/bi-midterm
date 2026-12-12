with plans as (

    select * from {{ ref('stg_sipgn_produksi__production_plans') }}

),

realizations as (

    select * from {{ ref('stg_sipgn_produksi__production_realizations') }}

),

quality as (

    select * from {{ ref('stg_sipgn_produksi__quality_inspections') }}

),

waste as (

    select
        production_realization_id,
        sum(quantity) as waste_quantity
    from {{ ref('stg_sipgn_produksi__production_waste') }}
    group by production_realization_id

),

usages as (

    select * from {{ ref('stg_sipgn_produksi__production_ingredient_usages') }}

),

receipt_details as (

    select * from {{ ref('stg_sipgn_produksi__ingredient_receipt_details') }}

),

usage_cost as (

    select
        u.production_realization_id,
        sum(u.quantity_used * d.unit_price) as ingredient_cost,
        count(*) as ingredient_line_count
    from usages as u
    inner join receipt_details as d
        on u.ingredient_receipt_detail_id = d.ingredient_receipt_detail_id
    group by u.production_realization_id

)

select
    r.production_realization_id,
    r.production_batch_code,
    r.production_plan_id,
    p.production_date,
    p.service_unit_id,
    p.menu_id,
    p.target_portions,
    r.portions_produced,
    p.target_portions - r.portions_produced as portions_variance,
    round(
        cast(r.portions_produced as double) / nullif(p.target_portions, 0),
        4
    ) as yield_ratio,
    r.cooking_started_at,
    r.cooking_finished_at,
    date_diff('minute', r.cooking_started_at, r.cooking_finished_at) as cooking_minutes,
    r.person_in_charge_id,
    r.status,
    q.quality_inspection_id,
    q.inspected_at,
    q.food_temperature_c,
    q.organoleptic_result,
    q.organoleptic_result = 'pass' as quality_pass,
    coalesce(w.waste_quantity, 0) as waste_quantity,
    coalesce(c.ingredient_cost, 0) as ingredient_cost,
    round(
        coalesce(c.ingredient_cost, 0) / nullif(r.portions_produced, 0),
        2
    ) as cost_per_portion,
    coalesce(c.ingredient_line_count, 0) as ingredient_line_count
from realizations as r
inner join plans as p
    on r.production_plan_id = p.production_plan_id
left join quality as q
    on r.production_realization_id = q.production_realization_id
left join waste as w
    on r.production_realization_id = w.production_realization_id
left join usage_cost as c
    on r.production_realization_id = c.production_realization_id
