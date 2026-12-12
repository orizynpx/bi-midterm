select
    {{ dbt_utils.generate_surrogate_key(['u.service_unit_id']) }} as service_unit_key,
    u.service_unit_id,
    u.sppg_code,
    u.unit_name,
    u.address,
    u.region_code,
    r.region_key,
    r.regency_name,
    r.province_name,
    u.daily_portion_capacity,
    u.is_active,
    cast(u.created_at as date) as onboarded_date
from {{ ref('stg_sipgn_produksi__service_units') }} as u
left join {{ ref('dim_regions') }} as r
    on u.region_code = r.region_code
