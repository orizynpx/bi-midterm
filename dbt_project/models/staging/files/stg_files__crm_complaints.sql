select
    ticket_id,
    cast(created_at as timestamptz) as created_at,
    sppg_code,
    cast(region_code as varchar) as region_code,
    channel,
    category,
    severity,
    status,
    nullif(resolved_at, '')::timestamptz as resolved_at,
    description
from {{ source('raw_files', 'crm_complaints') }}
