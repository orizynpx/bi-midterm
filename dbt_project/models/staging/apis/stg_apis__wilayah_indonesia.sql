select
    cast(region_code as varchar) as region_code,
    cast(regency_code as varchar) as regency_code,
    regency_name,
    cast(province_code as varchar) as province_code,
    province_name
from {{ source('raw_apis', 'wilayah_indonesia') }}
