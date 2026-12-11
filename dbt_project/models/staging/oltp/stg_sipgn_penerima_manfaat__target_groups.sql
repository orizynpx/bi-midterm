select
    id as target_group_id,
    recipient_institution_id,
    group_name,
    academic_period,
    group_supervisor,
    is_active,
    created_at,
    updated_at
from {{ source('raw_sipgn_penerima_manfaat', 'target_groups') }}
