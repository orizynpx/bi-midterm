with inspections as (

    select
        service_unit_key,
        date_key,
        production_date as inspection_date,
        count(*) as inspection_count,
        sum(case when quality_pass then 1 else 0 end) as pass_count,
        avg(food_temperature_c) as avg_food_temperature_c,
        sum(waste_quantity) as waste_quantity
    from {{ ref('fct_quality_inspection') }}
    group by service_unit_key, date_key, production_date

),

complaints as (

    select
        service_unit_key,
        date_key,
        count(*) as complaint_count,
        sum(case when is_resolved then 1 else 0 end) as resolved_count,
        avg(resolution_hours) as avg_resolution_hours
    from {{ ref('fct_complaint') }}
    group by service_unit_key, date_key

),

scorecards as (

    select
        service_unit_key,
        evaluation_period,
        overall_grade,
        hygiene_score,
        on_time_delivery_pct,
        nutrition_compliance_pct,
        is_compliant,
        row_number() over (
            partition by service_unit_key
            order by evaluation_period desc
        ) as period_rank
    from {{ ref('fct_partner_scorecard') }}

)

select
    i.service_unit_key,
    u.sppg_code,
    u.region_key,
    i.date_key,
    d.date_day as inspection_date,
    i.inspection_count,
    i.pass_count,
    round(i.pass_count::double / nullif(i.inspection_count, 0), 4) as pass_rate,
    round(i.avg_food_temperature_c, 2) as avg_food_temperature_c,
    i.waste_quantity,
    coalesce(c.complaint_count, 0) as complaint_count,
    coalesce(c.resolved_count, 0) as resolved_complaint_count,
    round(
        coalesce(c.resolved_count, 0)::double / nullif(c.complaint_count, 0),
        4
    ) as complaint_resolution_rate,
    round(c.avg_resolution_hours, 2) as avg_resolution_hours,
    s.overall_grade as latest_scorecard_grade,
    s.hygiene_score as latest_hygiene_score,
    s.is_compliant as latest_scorecard_compliant
from inspections as i
left join {{ ref('dim_service_unit') }} as u
    on i.service_unit_key = u.service_unit_key
left join {{ ref('dim_date') }} as d
    on i.date_key = d.date_key
left join complaints as c
    on i.service_unit_key = c.service_unit_key
    and i.date_key = c.date_key
left join scorecards as s
    on i.service_unit_key = s.service_unit_key
    and s.period_rank = 1
