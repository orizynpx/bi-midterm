select
    id as daily_distribution_id,
    shipment_receipt_id,
    beneficiary_id,
    distribution_date,
    receipt_status,
    is_allergy_special_portion,
    recorded_by,
    created_at
from {{ source('raw_sipgn_penerima_manfaat', 'daily_distributions') }}
