with production as (

    select
        service_unit_key,
        date_key,
        sum(target_portions) as target_portions,
        sum(portions_produced) as portions_produced,
        sum(portions_produced)::double / nullif(sum(target_portions), 0) as yield_ratio,
        sum(waste_quantity) as waste_quantity,
        sum(ingredient_cost) as ingredient_cost,
        sum(case when quality_pass then 1 else 0 end) as quality_passes,
        count(*) as production_batches
    from {{ ref('fct_production_batch') }}
    group by service_unit_key, date_key

),

delivery as (

    select
        service_unit_key,
        date_key,
        count(*) as trips,
        sum(case when on_time_trip then 1 else 0 end) as on_time_trips,
        sum(portions_loaded) as portions_loaded,
        sum(portions_received) as portions_received,
        sum(rejected_handovers) as rejected_handovers,
        sum(incident_count) as delivery_incidents
    from {{ ref('fct_delivery_trip') }}
    group by service_unit_key, date_key

),

distribution as (

    select
        service_unit_key,
        date_key,
        count(*) as distribution_loads,
        sum(portions_loaded) as points_loaded_portions,
        sum(portions_received) as points_received_portions,
        sum(case when is_on_time then 1 else 0 end) as on_time_handovers,
        sum(case when acceptance_status = 'rejected' then 1 else 0 end) as rejected_loads
    from {{ ref('fct_distribution_load') }}
    group by service_unit_key, date_key

),

meals as (

    select
        service_unit_key,
        date_key,
        count(*) as sampled_eligible,
        sum(case when is_received then 1 else 0 end) as sampled_meals_served
    from {{ ref('fct_meal_service') }}
    group by service_unit_key, date_key

),

complaints as (

    select
        service_unit_key,
        date_key,
        count(*) as complaint_count
    from {{ ref('fct_complaint') }}
    group by service_unit_key, date_key

)

select
    p.service_unit_key,
    u.sppg_code,
    u.region_key,
    p.date_key,
    d.date_day as production_date,
    p.target_portions,
    p.portions_produced,
    p.yield_ratio,
    coalesce(dl.portions_loaded, 0) as portions_loaded,
    coalesce(dl.portions_received, 0) as portions_received,
    coalesce(m.sampled_meals_served, 0) as sampled_meals_served,
    coalesce(m.sampled_eligible, 0) as sampled_eligible,
    coalesce(dl.trips, 0) as trips,
    coalesce(dl.on_time_trips, 0) as on_time_trips,
    round(
        coalesce(dl.on_time_trips, 0)::double / nullif(dl.trips, 0),
        4
    ) as on_time_rate,
    coalesce(dx.distribution_loads, 0) as distribution_loads,
    coalesce(dx.rejected_loads, 0) as rejected_loads,
    round(
        coalesce(dx.rejected_loads, 0)::double / nullif(dx.distribution_loads, 0),
        4
    ) as rejection_rate,
    round(
        p.quality_passes::double / nullif(p.production_batches, 0),
        4
    ) as quality_pass_rate,
    p.waste_quantity,
    p.ingredient_cost,
    round(p.ingredient_cost / nullif(p.portions_produced, 0), 2) as cost_per_portion,
    coalesce(c.complaint_count, 0) as complaint_count
from production as p
left join {{ ref('dim_service_unit') }} as u
    on p.service_unit_key = u.service_unit_key
left join {{ ref('dim_date') }} as d
    on p.date_key = d.date_key
left join delivery as dl
    on p.service_unit_key = dl.service_unit_key
    and p.date_key = dl.date_key
left join distribution as dx
    on p.service_unit_key = dx.service_unit_key
    and p.date_key = dx.date_key
left join meals as m
    on p.service_unit_key = m.service_unit_key
    and p.date_key = m.date_key
left join complaints as c
    on p.service_unit_key = c.service_unit_key
    and p.date_key = c.date_key
