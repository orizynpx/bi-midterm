select
    {{ dbt_utils.generate_surrogate_key(['region_code']) }} as region_key,
    region_code,
    regency_code,
    regency_name,
    province_code,
    province_name
from {{ ref('stg_apis__wilayah_indonesia') }}
