select
    id as tracking_log_id,
    delivery_order_id as delivery_order_id,
    recorded_at as recorded_at,
    latitude as latitude,
    longitude as longitude,
    cargo_temperature_c as cargo_temperature_c,
    speed_kmh as speed_kmh
from {{ source('raw_sipgn_distribusi', 'tracking_logs') }}
