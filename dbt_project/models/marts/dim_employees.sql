with staff as (

    select
        u.user_id as employee_id,
        'sppg_staff' as employee_type,
        u.full_name,
        u.role,
        u.service_unit_id,
        cast(null as varchar) as recipient_institution_id,
        u.is_active
    from {{ ref('stg_sipgn_produksi__users') }} as u

),

officers as (

    select
        o.field_officer_id as employee_id,
        'field_officer' as employee_type,
        o.full_name,
        o.role,
        p.service_unit_id,
        o.recipient_institution_id,
        o.is_active
    from {{ ref('stg_sipgn_penerima_manfaat__field_officers') }} as o
    left join {{ ref('int_point_directory') }} as p
        on o.recipient_institution_id = p.recipient_institution_id

),

combined as (

    select * from staff
    union all
    select * from officers

)

select
    {{ dbt_utils.generate_surrogate_key(['c.employee_id']) }} as employee_key,
    c.employee_id,
    c.employee_type,
    c.full_name,
    c.role,
    c.service_unit_id,
    u.sppg_code,
    c.recipient_institution_id,
    c.is_active
from combined as c
left join {{ ref('stg_sipgn_produksi__service_units') }} as u
    on c.service_unit_id = u.service_unit_id
