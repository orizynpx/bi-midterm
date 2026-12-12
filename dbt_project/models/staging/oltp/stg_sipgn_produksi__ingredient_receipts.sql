select
    id as ingredient_receipt_id,
    service_unit_id as service_unit_id,
    supplier_id as supplier_id,
    invoice_number as invoice_number,
    received_at as received_at,
    received_by as received_by,
    condition_notes as condition_notes,
    created_at as created_at
from {{ source('raw_sipgn_produksi', 'ingredient_receipts') }}
