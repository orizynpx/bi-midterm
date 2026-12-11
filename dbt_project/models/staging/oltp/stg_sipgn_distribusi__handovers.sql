select
    id as handover_id,
    delivery_order_id,
    distribution_point_id,
    arrived_at,
    handed_over_at,
    portions_received,
    temperature_at_receipt_c,
    recipient_name,
    photo_proof_url,
    signature_url,
    acceptance_status
from {{ source('raw_sipgn_distribusi', 'handovers') }}
