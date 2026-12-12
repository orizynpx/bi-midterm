select
    {{ dbt_utils.generate_surrogate_key(['p.distribution_point_id']) }} as distribution_point_key,
    p.distribution_point_id,
    p.point_code,
    p.location_name,
    p.location_type,
    p.address,
    p.latitude,
    p.longitude,
    p.receiving_open_time,
    p.receiving_close_time,
    p.pic_name,
    p.pic_contact,
    p.recipient_institution_id,
    p.institution_code,
    p.institution_name,
    p.institution_type,
    p.region_code,
    r.region_key,
    r.regency_name,
    r.province_name,
    p.service_unit_id,
    p.sppg_code
from {{ ref('int_point_directory') }} as p
left join {{ ref('dim_regions') }} as r
    on p.region_code = r.region_code
