select
    id as route_stop_id,
    route_id as route_id,
    distribution_point_id as distribution_point_id,
    stop_sequence as stop_sequence,
    estimated_distance_km as estimated_distance_km
from {{ source('raw_sipgn_distribusi', 'route_stops') }}
