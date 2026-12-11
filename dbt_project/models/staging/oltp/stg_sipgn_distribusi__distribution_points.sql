select
    id as distribution_point_id,
    point_code,
    location_name,
    location_type,
    address,
    latitude,
    longitude,
    receiving_open_time,
    receiving_close_time,
    pic_name,
    pic_contact,
    created_at,
    updated_at
from {{ source('raw_sipgn_distribusi', 'distribution_points') }}
