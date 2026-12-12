with trips as (

    select * from {{ ref('int_delivery_trips') }}

),

dates as (

    select date_key, date_day from {{ ref('dim_date') }}

),

service_units as (

    select service_unit_key, service_unit_id, region_key, sppg_code
    from {{ ref('dim_service_unit') }}

),

vehicles as (

    select vehicle_key, fleet_vehicle_id from {{ ref('dim_vehicles') }}

),

couriers as (

    select courier_key, courier_id from {{ ref('dim_couriers') }}

),

routes as (

    select route_key, route_id from {{ ref('dim_routes') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['t.delivery_order_id']) }} as delivery_trip_key,
    t.delivery_order_id,
    t.delivery_order_number,
    d.date_key,
    s.service_unit_key,
    s.sppg_code,
    s.region_key,
    v.vehicle_key,
    c.courier_key,
    r.route_key,
    t.delivery_date,
    t.departed_at,
    t.returned_at,
    t.trip_minutes,
    t.points_served,
    t.portions_loaded,
    t.portions_received,
    t.received_ratio,
    t.matched_handovers,
    t.short_handovers,
    t.rejected_handovers,
    t.incident_count,
    t.delay_incidents,
    t.affected_portions,
    t.tracking_point_count,
    t.avg_cargo_temperature_c,
    t.max_speed_kmh,
    t.avg_speed_kmh,
    t.on_time_trip,
    t.status
from trips as t
left join dates as d
    on t.delivery_date = d.date_day
left join service_units as s
    on t.service_unit_id = s.service_unit_id
left join vehicles as v
    on t.fleet_vehicle_id = v.fleet_vehicle_id
left join couriers as c
    on t.courier_id = c.courier_id
left join routes as r
    on t.route_id = r.route_id
