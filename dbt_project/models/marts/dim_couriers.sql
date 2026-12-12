select
    {{ dbt_utils.generate_surrogate_key(['c.courier_id']) }} as courier_key,
    c.courier_id,
    c.service_unit_id,
    u.sppg_code,
    c.full_name,
    c.phone_number,
    c.driver_license_number,
    c.is_active
from {{ ref('stg_sipgn_distribusi__couriers') }} as c
left join {{ ref('stg_sipgn_produksi__service_units') }} as u
    on c.service_unit_id = u.service_unit_id
