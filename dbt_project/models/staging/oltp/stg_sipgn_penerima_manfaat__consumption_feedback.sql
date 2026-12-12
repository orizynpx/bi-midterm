select
    id as consumption_feedback_id,
    shipment_receipt_id as shipment_receipt_id,
    target_group_id as target_group_id,
    average_completion_pct as average_completion_pct,
    taste_rating as taste_rating,
    menu_notes as menu_notes,
    recorded_by as recorded_by,
    created_at as created_at
from {{ source('raw_sipgn_penerima_manfaat', 'consumption_feedback') }}
