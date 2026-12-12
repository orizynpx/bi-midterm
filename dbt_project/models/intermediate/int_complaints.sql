with complaints as (

    select * from {{ ref('stg_files__crm_complaints') }}

),

service_units as (

    select
        sppg_code,
        service_unit_id,
        region_code
    from {{ ref('stg_sipgn_produksi__service_units') }}

)

select
    c.ticket_id,
    c.created_at,
    cast(c.created_at as date) as created_date,
    c.sppg_code,
    u.service_unit_id,
    u.region_code,
    c.channel,
    c.category,
    c.severity,
    c.status,
    c.resolved_at,
    c.status = 'resolved' as is_resolved,
    case
        when c.resolved_at is not null then
            round(
                cast(date_diff('minute', c.created_at, c.resolved_at) as double) / 60.0,
                2
            )
        else null
    end as resolution_hours,
    c.description
from complaints as c
left join service_units as u
    on c.sppg_code = u.sppg_code
