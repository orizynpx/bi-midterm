with loads as (

    select * from {{ ref('stg_sipgn_distribusi__shipment_loads') }}

),

orders as (

    select * from {{ ref('stg_sipgn_distribusi__delivery_orders') }}

),

handovers as (

    select * from {{ ref('stg_sipgn_distribusi__handovers') }}

),

receipts as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__shipment_receipts') }}

),

distributions as (

    select
        shipment_receipt_id,
        count(*) as sampled_beneficiaries,
        sum(case when receipt_status = 'received' then 1 else 0 end) as sampled_received,
        sum(case when receipt_status = 'absent' then 1 else 0 end) as sampled_absent,
        sum(case when receipt_status = 'rejected_by_recipient' then 1 else 0 end) as sampled_rejected
    from {{ ref('stg_sipgn_penerima_manfaat__daily_distributions') }}
    group by shipment_receipt_id

),

points as (

    select * from {{ ref('int_point_directory') }}

),

batches as (

    select
        b.production_batch_code,
        p.production_date,
        p.service_unit_id,
        p.menu_id
    from {{ ref('stg_sipgn_produksi__production_realizations') }} as b
    inner join {{ ref('stg_sipgn_produksi__production_plans') }} as p
        on b.production_plan_id = p.production_plan_id

),

incidents as (

    select
        delivery_order_id,
        distribution_point_id,
        sum(case when incident_type = 'food_spoilage' then 1 else 0 end) as spoilage_incidents
    from {{ ref('stg_sipgn_distribusi__distribution_incidents') }}
    group by delivery_order_id, distribution_point_id

)

select
    l.shipment_load_id,
    l.delivery_order_id,
    l.production_batch_code,
    h.handover_id,
    r.shipment_receipt_id,
    o.delivery_order_number,
    o.delivery_date,
    o.service_unit_id,
    b.menu_id,
    p.distribution_point_id,
    p.recipient_institution_id,
    p.point_code,
    p.location_name,
    p.location_type,
    p.region_code,
    l.portion_count as portions_loaded,
    h.portions_received,
    coalesce(d.sampled_beneficiaries, 0) as sampled_beneficiaries,
    coalesce(d.sampled_received, 0) as sampled_received,
    coalesce(d.sampled_absent, 0) as sampled_absent,
    coalesce(d.sampled_rejected, 0) as sampled_rejected,
    round(
        coalesce(d.sampled_received, 0)::double / nullif(h.portions_received, 0),
        6
    ) as sampled_received_ratio,
    l.temperature_at_loading_c,
    h.temperature_at_receipt_c,
    h.acceptance_status,
    h.arrived_at,
    h.handed_over_at,
    h.recipient_name,
    coalesce(i.spoilage_incidents, 0) > 0 as had_spoilage_incident,
    l.loaded_at,
    date_diff('minute', l.loaded_at, h.handed_over_at) as minutes_loaded_to_handover
from loads as l
inner join orders as o
    on l.delivery_order_id = o.delivery_order_id
left join handovers as h
    on l.delivery_order_id = h.delivery_order_id
    and l.distribution_point_id = h.distribution_point_id
left join receipts as r
    on h.handover_id = r.distribution_handover_id
left join distributions as d
    on r.shipment_receipt_id = d.shipment_receipt_id
inner join batches as b
    on l.production_batch_code = b.production_batch_code
inner join points as p
    on l.distribution_point_id = p.distribution_point_id
left join incidents as i
    on l.delivery_order_id = i.delivery_order_id
    and l.distribution_point_id = i.distribution_point_id
