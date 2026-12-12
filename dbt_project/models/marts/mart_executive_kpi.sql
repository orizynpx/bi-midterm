with production as (

    select
        date_key,
        count(distinct service_unit_key) as active_units,
        sum(target_portions) as target_portions,
        sum(portions_produced) as portions_produced,
        sum(ingredient_cost) as ingredient_cost,
        sum(case when quality_pass then 1 else 0 end) as quality_passes,
        count(*) as production_batches
    from {{ ref('fct_production_batch') }}
    group by date_key

),

delivery as (

    select
        date_key,
        sum(portions_loaded) as portions_loaded,
        sum(portions_received) as portions_received,
        sum(case when on_time_trip then 1 else 0 end) as on_time_trips,
        count(*) as trips
    from {{ ref('fct_delivery_trip') }}
    group by date_key

),

meals as (

    select
        date_key,
        count(*) as sampled_eligible,
        sum(case when is_received then 1 else 0 end) as sampled_meals_served
    from {{ ref('fct_meal_service') }}
    group by date_key

),

complaints as (

    select
        date_key,
        count(*) as complaint_count,
        sum(case when is_resolved then 1 else 0 end) as resolved_count
    from {{ ref('fct_complaint') }}
    group by date_key

)

select
    p.date_key,
    d.date_day as kpi_date,
    p.active_units,
    p.target_portions,
    p.portions_produced,
    coalesce(dl.portions_loaded, 0) as portions_loaded,
    coalesce(dl.portions_received, 0) as portions_received,
    coalesce(m.sampled_meals_served, 0) as sampled_meals_served,
    coalesce(m.sampled_eligible, 0) as sampled_eligible,
    round(
        coalesce(m.sampled_meals_served, 0)::double / nullif(m.sampled_eligible, 0),
        4
    ) as beneficiary_coverage_rate,
    round(
        coalesce(dl.on_time_trips, 0)::double / nullif(dl.trips, 0),
        4
    ) as on_time_rate,
    round(
        p.quality_passes::double / nullif(p.production_batches, 0),
        4
    ) as quality_pass_rate,
    coalesce(c.complaint_count, 0) as complaint_count,
    round(
        coalesce(c.resolved_count, 0)::double / nullif(c.complaint_count, 0),
        4
    ) as complaint_resolution_rate,
    round(p.ingredient_cost / nullif(p.portions_produced, 0), 2) as avg_cost_per_portion,
    round(
        coalesce(dl.portions_received, 0)
        * ({{ var('national_sppg_count', 27000) }}::double / nullif(p.active_units, 0)),
        0
    ) as national_portion_estimate,
    round(
        {{ var('national_sppg_count', 27000) }}::double / nullif(p.active_units, 0),
        2
    ) as sample_scale_factor
from production as p
left join {{ ref('dim_date') }} as d
    on p.date_key = d.date_key
left join delivery as dl
    on p.date_key = dl.date_key
left join meals as m
    on p.date_key = m.date_key
left join complaints as c
    on p.date_key = c.date_key
