with handovers as (

    select * from {{ ref('int_shipment_handovers') }}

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

points as (

    select
        distribution_point_key,
        distribution_point_id,
        receiving_close_time
    from {{ ref('dim_distribution_point') }}

),

institutions as (

    select institution_key, recipient_institution_id
    from {{ ref('dim_institution') }}

),

weather as (

    select * from {{ ref('int_distribution_weather') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['h.shipment_load_id']) }} as distribution_load_key,
    h.shipment_load_id,
    h.handover_id,
    h.shipment_receipt_id,
    h.delivery_order_id,
    h.delivery_order_number,
    d.date_key,
    s.service_unit_key,
    s.sppg_code,
    s.region_key,
    m.menu_key,
    p.distribution_point_key,
    i.institution_key,
    h.delivery_date,
    h.production_batch_code,
    h.point_code,
    h.location_name,
    h.location_type,
    h.portions_loaded,
    h.portions_received,
    h.sampled_beneficiaries,
    h.sampled_received,
    h.sampled_absent,
    h.sampled_rejected,
    h.sampled_received_ratio,
    h.acceptance_status,
    h.acceptance_status = 'matched' as is_fully_accepted,
    h.temperature_at_loading_c,
    h.temperature_at_receipt_c,
    h.arrived_at,
    h.handed_over_at,
    h.minutes_loaded_to_handover,
    strftime(h.handed_over_at AT TIME ZONE 'UTC', '%H:%M:%S')
        <= cast(p.receiving_close_time as varchar) as is_on_time,
    h.had_spoilage_incident,
    h.loaded_at,
    w.avg_temperature_c as avg_weather_temperature_c,
    w.avg_humidity_pct as avg_weather_humidity_pct,
    w.max_wind_speed_kmh,
    w.dominant_weather_desc
from handovers as h
left join dates as d
    on h.delivery_date = d.date_day
left join service_units as s
    on h.service_unit_id = s.service_unit_id
left join menus as m
    on h.menu_id = m.menu_id
left join points as p
    on h.distribution_point_id = p.distribution_point_id
left join institutions as i
    on h.recipient_institution_id = i.recipient_institution_id
left join weather as w
    on h.service_unit_id = w.service_unit_id
    and h.delivery_date = w.delivery_date
