select
    id as distribution_incident_id,
    delivery_order_id as delivery_order_id,
    distribution_point_id as distribution_point_id,
    incident_type as incident_type,
    occurred_at as occurred_at,
    affected_portions as affected_portions,
    description as description,
    photo_proof_url as photo_proof_url,
    resolution_status as resolution_status
from {{ source('raw_sipgn_distribusi', 'distribution_incidents') }}
