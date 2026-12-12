select
    id as container_return_id,
    delivery_order_id as delivery_order_id,
    distribution_point_id as distribution_point_id,
    picked_up_at as picked_up_at,
    arrived_at_kitchen_at as arrived_at_kitchen_at,
    containers_returned as containers_returned,
    containers_discrepancy as containers_discrepancy,
    kitchen_staff_name as kitchen_staff_name,
    notes as notes
from {{ source('raw_sipgn_distribusi', 'container_returns') }}
