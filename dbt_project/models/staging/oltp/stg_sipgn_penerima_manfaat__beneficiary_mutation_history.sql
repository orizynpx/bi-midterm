select
    id as beneficiary_mutation_id,
    beneficiary_id as beneficiary_id,
    previous_group_id as previous_group_id,
    new_group_id as new_group_id,
    previous_category as previous_category,
    new_category as new_category,
    effective_date as effective_date,
    mutation_reason as mutation_reason,
    created_at as created_at
from {{ source('raw_sipgn_penerima_manfaat', 'beneficiary_mutation_history') }}
