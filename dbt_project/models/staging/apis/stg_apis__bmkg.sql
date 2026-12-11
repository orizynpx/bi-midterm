select
    adm4,
    province,
    regency,
    district,
    village,
    cast(local_datetime as timestamp) as local_datetime,
    cast(utc_datetime as timestamp) as utc_datetime,
    cast(temperature_c as double) as temperature_c,
    cast(humidity_pct as double) as humidity_pct,
    weather_desc,
    cast(wind_speed_kmh as double) as wind_speed_kmh,
    wind_direction
from {{ source('raw_apis', 'bmkg_weather') }}
