with inspections as (

    select * from {{ ref('int_quality_events') }}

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
    {{ dbt_utils.generate_surrogate_key(['q.quality_inspection_id']) }} as quality_inspection_key,
    q.quality_inspection_id,
    q.production_realization_id,
    q.production_batch_code,
    d.date_key,
    s.service_unit_key,
    s.sppg_code,
    s.region_key,
    m.menu_key,
    e.employee_key as inspector_key,
    q.production_date,
    q.inspected_at,
    q.food_temperature_c,
    q.organoleptic_result,
    q.quality_pass,
    q.sample_retained,
    q.portions_produced,
    q.waste_quantity,
    q.waste_record_count,
    q.last_disposal_reason,
    q.notes
from inspections as q
left join dates as d
    on q.production_date = d.date_day
left join service_units as s
    on q.service_unit_id = s.service_unit_id
left join menus as m
    on q.menu_id = m.menu_id
left join employees as e
    on q.inspected_by = e.employee_id
