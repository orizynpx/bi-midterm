-- Backwards-compatible view for Metabase questions that predate the expanded
-- star schema. New models should use fct_distribution_load directly.

{{ config(materialized='view') }}

with loads as (

    select * from {{ ref('fct_distribution_load') }}

),

service_units as (

    select service_unit_id, service_unit_key from {{ ref('dim_service_unit') }}

),

points as (

    select distribution_point_id, distribution_point_key
    from {{ ref('dim_distribution_point') }}

)

select
    l.distribution_load_key as distribution_key,
    l.shipment_load_id,
    l.delivery_order_id,
    l.delivery_order_number,
    l.production_batch_code,
    l.handover_id,
    l.shipment_receipt_id,
    l.menu_key,
    l.region_key,
    u.service_unit_id,
    l.sppg_code,
    p.distribution_point_id,
    l.point_code,
    l.location_name,
    l.location_type,
    l.delivery_date,
    l.portions_loaded,
    l.portions_received,
    l.sampled_received as portions_distributed,
    l.sampled_received_ratio as distributed_ratio,
    l.temperature_at_loading_c,
    l.temperature_at_receipt_c,
    l.acceptance_status,
    l.avg_weather_temperature_c,
    l.avg_weather_humidity_pct,
    l.max_wind_speed_kmh,
    l.dominant_weather_desc,
    l.minutes_loaded_to_handover as minutes_from_departure_to_handover,
    l.loaded_at
from loads as l
left join service_units as u
    on l.service_unit_key = u.service_unit_key
left join points as p
    on l.distribution_point_key = p.distribution_point_key
