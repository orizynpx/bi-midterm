select
    ticket_id,
    try_cast(created_at as timestamptz) as created_at,
    sppg_code,
    cast(region_code as varchar) as region_code,
    channel,
    category,
    severity,
    status,
    try_cast(nullif(resolved_at, '') as timestamptz) as resolved_at,
    description
from {{ source('raw_files', 'crm_complaints') }}
