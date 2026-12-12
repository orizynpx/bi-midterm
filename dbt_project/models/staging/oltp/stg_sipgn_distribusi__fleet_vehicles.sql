select
    id as fleet_vehicle_id,
    service_unit_id as service_unit_id,
    license_plate as license_plate,
    vehicle_type as vehicle_type,
    container_capacity as container_capacity,
    has_temperature_control as has_temperature_control,
    operational_status as operational_status,
    created_at as created_at,
    updated_at as updated_at
from {{ source('raw_sipgn_distribusi', 'fleet_vehicles') }}
