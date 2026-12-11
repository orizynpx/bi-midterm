with weather as (

    select
        adm4,
        cast(local_datetime as date) as weather_date,
        avg(temperature_c) as avg_temperature_c,
        avg(humidity_pct) as avg_humidity_pct,
        max(wind_speed_kmh) as max_wind_speed_kmh,
        mode(weather_desc) as dominant_weather_desc
    from {{ ref('stg_apis__bmkg') }}
    group by adm4, weather_date

),

delivery_dates as (

    select
        o.service_unit_id,
        u.sppg_code,
        u.region_code,
        o.delivery_date
    from {{ ref('stg_sipgn_distribusi__delivery_orders') }} as o
    inner join {{ ref('stg_sipgn_produksi__service_units') }} as u
        on o.service_unit_id = u.service_unit_id
    group by o.service_unit_id, u.sppg_code, u.region_code, o.delivery_date

),

stations as (

    select * from {{ ref('weather_stations') }}

)

select
    d.service_unit_id,
    d.sppg_code,
    d.region_code,
    d.delivery_date,
    s.adm4,
    w.avg_temperature_c,
    w.avg_humidity_pct,
    w.max_wind_speed_kmh,
    w.dominant_weather_desc
from delivery_dates as d
inner join stations as s
    on d.region_code = s.region_code
left join weather as w
    on s.adm4 = w.adm4
    and d.delivery_date = w.weather_date
