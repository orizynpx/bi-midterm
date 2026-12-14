select
    adm4,
    province,
    regency,
    district,
    village,
    try_cast(local_datetime as timestamp) as local_datetime,
    try_cast(utc_datetime as timestamp) as utc_datetime,
    try_cast(temperature_c as double) as temperature_c,
    try_cast(humidity_pct as double) as humidity_pct,
    weather_desc,
    try_cast(wind_speed_kmh as double) as wind_speed_kmh,
    wind_direction
from {{ source('raw_apis', 'bmkg_weather') }}
