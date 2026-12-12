select
    {{ dbt_utils.generate_surrogate_key(['p.recipient_institution_id']) }} as institution_key,
    p.recipient_institution_id,
    p.institution_code,
    p.institution_name,
    p.institution_type,
    p.address,
    p.region_code,
    r.region_key,
    r.regency_name,
    r.province_name,
    p.distribution_point_id,
    p.service_unit_id,
    p.sppg_code
from {{ ref('int_point_directory') }} as p
left join {{ ref('dim_regions') }} as r
    on p.region_code = r.region_code
