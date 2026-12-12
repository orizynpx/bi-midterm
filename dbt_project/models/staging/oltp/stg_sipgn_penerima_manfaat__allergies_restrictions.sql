select
    id as allergy_id,
    beneficiary_id as beneficiary_id,
    allergen_type as allergen_type,
    severity_level as severity_level,
    medical_notes as medical_notes,
    created_at as created_at
from {{ source('raw_sipgn_penerima_manfaat', 'allergies_restrictions') }}
