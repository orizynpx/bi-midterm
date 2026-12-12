with orders as (

    select * from {{ ref('stg_sipgn_distribusi__delivery_orders') }}

),

loads as (

    select * from {{ ref('stg_sipgn_distribusi__shipment_loads') }}

),

handovers as (

    select * from {{ ref('stg_sipgn_distribusi__handovers') }}

),

incidents as (

    select * from {{ ref('stg_sipgn_distribusi__distribution_incidents') }}

),

tracking as (

    select * from {{ ref('stg_sipgn_distribusi__tracking_logs') }}

),

load_rollup as (

    select
        delivery_order_id,
        count(*) as points_served,
        sum(portion_count) as portions_loaded,
        sum(temperature_at_loading_c) / nullif(count(*), 0) as avg_loading_temperature_c
    from loads
    group by delivery_order_id

),

handover_rollup as (

    select
        delivery_order_id,
        count(*) as handover_count,
        sum(portions_received) as portions_received,
        sum(
            case when acceptance_status = 'matched' then 1 else 0 end
        ) as matched_handovers,
        sum(
            case when acceptance_status = 'short' then 1 else 0 end
        ) as short_handovers,
        sum(
            case when acceptance_status = 'rejected' then 1 else 0 end
        ) as rejected_handovers,
        avg(temperature_at_receipt_c) as avg_receipt_temperature_c
    from handovers
    group by delivery_order_id

),

incident_rollup as (

    select
        delivery_order_id,
        count(*) as incident_count,
        sum(affected_portions) as affected_portions,
        sum(
            case when incident_type = 'delay' then 1 else 0 end
        ) as delay_incidents
    from incidents
    group by delivery_order_id

),

tracking_rollup as (

    select
        delivery_order_id,
        count(*) as tracking_point_count,
        avg(cargo_temperature_c) as avg_cargo_temperature_c,
        max(speed_kmh) as max_speed_kmh,
        avg(speed_kmh) as avg_speed_kmh
    from tracking
    group by delivery_order_id

)

select
    o.delivery_order_id,
    o.delivery_order_number,
    o.service_unit_id,
    o.route_id,
    o.fleet_vehicle_id,
    o.courier_id,
    o.delivery_date,
    o.departed_at,
    o.returned_at,
    o.status,
    date_diff('minute', o.departed_at, o.returned_at) as trip_minutes,
    coalesce(l.points_served, 0) as points_served,
    coalesce(l.portions_loaded, 0) as portions_loaded,
    coalesce(l.avg_loading_temperature_c, 0) as avg_loading_temperature_c,
    coalesce(h.handover_count, 0) as handover_count,
    coalesce(h.portions_received, 0) as portions_received,
    coalesce(h.matched_handovers, 0) as matched_handovers,
    coalesce(h.short_handovers, 0) as short_handovers,
    coalesce(h.rejected_handovers, 0) as rejected_handovers,
    coalesce(h.avg_receipt_temperature_c, 0) as avg_receipt_temperature_c,
    coalesce(i.incident_count, 0) as incident_count,
    coalesce(i.affected_portions, 0) as affected_portions,
    coalesce(i.delay_incidents, 0) as delay_incidents,
    coalesce(t.tracking_point_count, 0) as tracking_point_count,
    coalesce(t.avg_cargo_temperature_c, 0) as avg_cargo_temperature_c,
    coalesce(t.max_speed_kmh, 0) as max_speed_kmh,
    coalesce(t.avg_speed_kmh, 0) as avg_speed_kmh,
    round(
        coalesce(h.portions_received, 0)::double / nullif(l.portions_loaded, 0),
        4
    ) as received_ratio,
    coalesce(i.delay_incidents, 0) = 0 as on_time_trip
from orders as o
left join load_rollup as l
    on o.delivery_order_id = l.delivery_order_id
left join handover_rollup as h
    on o.delivery_order_id = h.delivery_order_id
left join incident_rollup as i
    on o.delivery_order_id = i.delivery_order_id
left join tracking_rollup as t
    on o.delivery_order_id = t.delivery_order_id
