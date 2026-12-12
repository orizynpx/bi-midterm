select
    {{ dbt_utils.generate_surrogate_key(['g.target_group_id']) }} as target_group_key,
    g.target_group_id,
    g.group_name,
    g.academic_period,
    g.group_supervisor,
    g.is_active,
    g.recipient_institution_id,
    p.institution_code,
    p.institution_name,
    p.institution_type,
    p.region_code,
    r.region_key,
    r.regency_name,
    r.province_name,
    p.service_unit_id,
    p.sppg_code
from {{ ref('stg_sipgn_penerima_manfaat__target_groups') }} as g
left join {{ ref('int_point_directory') }} as p
    on g.recipient_institution_id = p.recipient_institution_id
left join {{ ref('dim_regions') }} as r
    on p.region_code = r.region_code
