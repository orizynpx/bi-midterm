select
    id as courier_id,
    service_unit_id as service_unit_id,
    full_name as full_name,
    phone_number as phone_number,
    driver_license_number as driver_license_number,
    is_active as is_active,
    created_at as created_at,
    updated_at as updated_at
from {{ source('raw_sipgn_distribusi', 'couriers') }}
