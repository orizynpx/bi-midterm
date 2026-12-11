with shipment_loads as (

    select
        l.shipment_load_id,
        l.delivery_order_id,
        l.distribution_point_id,
        l.production_batch_code,
        l.portion_count,
        l.temperature_at_loading_c,
        l.loaded_at,
        o.delivery_order_number,
        o.service_unit_id,
        o.delivery_date,
        o.departed_at,
        p.point_code,
        p.location_name,
        p.location_type
    from {{ ref('stg_sipgn_distribusi__shipment_loads') }} as l
    inner join {{ ref('stg_sipgn_distribusi__delivery_orders') }} as o
        on l.delivery_order_id = o.delivery_order_id
    inner join {{ ref('stg_sipgn_distribusi__distribution_points') }} as p
        on l.distribution_point_id = p.distribution_point_id

),

handovers as (

    select * from {{ ref('stg_sipgn_distribusi__handovers') }}

),

shipment_receipts as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__shipment_receipts') }}

),

distributed_portions as (

    select
        shipment_receipt_id,
        count(*) as portions_distributed
    from {{ ref('stg_sipgn_penerima_manfaat__daily_distributions') }}
    where receipt_status = 'received'
    group by shipment_receipt_id

),

production as (

    select
        r.production_batch_code,
        r.production_realization_id,
        p.menu_id
    from {{ ref('stg_sipgn_produksi__production_realizations') }} as r
    inner join {{ ref('stg_sipgn_produksi__production_plans') }} as p
        on r.production_plan_id = p.production_plan_id

),

service_units as (

    select
        service_unit_id,
        sppg_code,
        region_code
    from {{ ref('stg_sipgn_produksi__service_units') }}

),

regions as (

    select
        region_key,
        region_code
    from {{ ref('dim_regions') }}

),

menus as (

    select
        menu_key,
        menu_id
    from {{ ref('dim_menus') }}

),

weather as (

    select * from {{ ref('int_distribution_weather') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['l.shipment_load_id']) }} as distribution_key,
    l.shipment_load_id,
    l.delivery_order_id,
    l.delivery_order_number,
    l.production_batch_code,
    h.handover_id,
    r.shipment_receipt_id,
    m.menu_key,
    rg.region_key,
    l.service_unit_id,
    u.sppg_code,
    l.distribution_point_id,
    l.point_code,
    l.location_name,
    l.location_type,
    l.delivery_date,
    l.portion_count as portions_loaded,
    h.portions_received,
    coalesce(d.portions_distributed, 0) as portions_distributed,
    round(
        coalesce(d.portions_distributed, 0)::double / nullif(l.portion_count, 0),
        4
    ) as distributed_ratio,
    l.temperature_at_loading_c,
    h.temperature_at_receipt_c,
    h.acceptance_status,
    w.avg_temperature_c as avg_weather_temperature_c,
    w.avg_humidity_pct as avg_weather_humidity_pct,
    w.max_wind_speed_kmh,
    w.dominant_weather_desc,
    date_diff('minute', l.departed_at, h.handed_over_at) as minutes_from_departure_to_handover,
    l.loaded_at
from shipment_loads as l
left join handovers as h
    on l.delivery_order_id = h.delivery_order_id
    and l.distribution_point_id = h.distribution_point_id
left join shipment_receipts as r
    on h.handover_id = r.distribution_handover_id
left join distributed_portions as d
    on r.shipment_receipt_id = d.shipment_receipt_id
inner join production as pr
    on l.production_batch_code = pr.production_batch_code
inner join menus as m
    on pr.menu_id = m.menu_id
inner join service_units as u
    on l.service_unit_id = u.service_unit_id
inner join regions as rg
    on u.region_code = rg.region_code
left join weather as w
    on l.service_unit_id = w.service_unit_id
    and l.delivery_date = w.delivery_date
