select
    {{ dbt_utils.generate_surrogate_key(['v.fleet_vehicle_id']) }} as vehicle_key,
    v.fleet_vehicle_id,
    v.service_unit_id,
    u.sppg_code,
    v.license_plate,
    v.vehicle_type,
    v.container_capacity,
    v.has_temperature_control,
    v.operational_status
from {{ ref('stg_sipgn_distribusi__fleet_vehicles') }} as v
left join {{ ref('stg_sipgn_produksi__service_units') }} as u
    on v.service_unit_id = u.service_unit_id
