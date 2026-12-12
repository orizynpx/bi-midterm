select
    id as health_incident_id,
    shipment_receipt_id as shipment_receipt_id,
    beneficiary_id as beneficiary_id,
    production_batch_code as production_batch_code,
    symptom_onset_at as symptom_onset_at,
    symptom_type as symptom_type,
    initial_action as initial_action,
    handling_status as handling_status,
    reported_by as reported_by,
    created_at as created_at,
    updated_at as updated_at
from {{ source('raw_sipgn_penerima_manfaat', 'health_incident_reports') }}
