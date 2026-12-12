select
    {{ dbt_utils.generate_surrogate_key(['r.route_id']) }} as route_key,
    r.route_id,
    r.service_unit_id,
    u.sppg_code,
    r.route_code,
    r.route_name,
    r.estimated_duration_minutes,
    r.is_active
from {{ ref('stg_sipgn_distribusi__routes') }} as r
left join {{ ref('stg_sipgn_produksi__service_units') }} as u
    on r.service_unit_id = u.service_unit_id
