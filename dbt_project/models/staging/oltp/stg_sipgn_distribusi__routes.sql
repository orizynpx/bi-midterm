select
    id as route_id,
    service_unit_id as service_unit_id,
    route_code as route_code,
    route_name as route_name,
    estimated_duration_minutes as estimated_duration_minutes,
    is_active as is_active,
    created_at as created_at,
    updated_at as updated_at
from {{ source('raw_sipgn_distribusi', 'routes') }}
