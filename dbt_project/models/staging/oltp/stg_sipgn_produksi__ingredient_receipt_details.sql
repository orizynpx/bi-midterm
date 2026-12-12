select
    id as ingredient_receipt_detail_id,
    ingredient_receipt_id as ingredient_receipt_id,
    raw_ingredient_id as raw_ingredient_id,
    supplier_batch_code as supplier_batch_code,
    quantity_received as quantity_received,
    expiry_date as expiry_date,
    unit_price as unit_price
from {{ source('raw_sipgn_produksi', 'ingredient_receipt_details') }}
