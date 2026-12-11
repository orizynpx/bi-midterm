select
    id as shipment_receipt_id,
    recipient_institution_id,
    distribution_handover_id,
    production_batch_code,
    received_date,
    received_at,
    portions_received,
    received_by,
    physical_condition
from {{ source('raw_sipgn_penerima_manfaat', 'shipment_receipts') }}
