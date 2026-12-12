with complaints as (

    select * from {{ ref('int_complaints') }}

),

dates as (

    select date_key, date_day from {{ ref('dim_date') }}

),

service_units as (

    select service_unit_key, service_unit_id, region_key, sppg_code
    from {{ ref('dim_service_unit') }}

),

categories as (

    select complaint_category_key, category, severity, channel
    from {{ ref('dim_complaint_category') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['c.ticket_id']) }} as complaint_key,
    c.ticket_id,
    d.date_key,
    s.service_unit_key,
    s.sppg_code,
    s.region_key,
    cat.complaint_category_key,
    c.created_at,
    c.created_date,
    c.channel,
    c.category,
    c.severity,
    c.status,
    c.is_resolved,
    c.resolution_hours,
    c.description
from complaints as c
left join dates as d
    on c.created_date = d.date_day
left join service_units as s
    on c.sppg_code = s.sppg_code
left join categories as cat
    on c.category = cat.category
    and c.severity = cat.severity
    and c.channel = cat.channel
