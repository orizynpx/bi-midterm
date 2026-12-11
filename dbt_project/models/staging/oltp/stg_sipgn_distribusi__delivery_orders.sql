select
    id as delivery_order_id,
    delivery_order_number,
    service_unit_id,
    route_id,
    fleet_vehicle_id,
    courier_id,
    delivery_date,
    departed_at,
    returned_at,
    status,
    created_at,
    updated_at
from {{ source('raw_sipgn_distribusi', 'delivery_orders') }}
