with measurements as (

    select * from {{ ref('int_beneficiary_nutrition') }}

),

dates as (

    select date_key, date_day from {{ ref('dim_date') }}

),

beneficiaries as (

    select beneficiary_key, beneficiary_id from {{ ref('dim_beneficiaries') }}

),

institutions as (

    select institution_key, recipient_institution_id from {{ ref('dim_institution') }}

),

service_units as (

    select service_unit_key, service_unit_id, region_key, sppg_code
    from {{ ref('dim_service_unit') }}

),

points as (

    select distribution_point_key, distribution_point_id
    from {{ ref('dim_distribution_point') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['m.anthropometric_measurement_id']) }} as beneficiary_measurement_key,
    m.anthropometric_measurement_id,
    d.date_key,
    b.beneficiary_key,
    i.institution_key,
    p.distribution_point_key,
    s.service_unit_key,
    s.sppg_code,
    s.region_key,
    m.measurement_date,
    m.target_category,
    m.gender,
    m.weight_kg,
    m.height_cm,
    m.arm_circumference_cm,
    m.bmi,
    m.nutritional_status,
    m.is_underweight
from measurements as m
left join dates as d
    on m.measurement_date = d.date_day
left join beneficiaries as b
    on m.beneficiary_id = b.beneficiary_id
left join institutions as i
    on m.recipient_institution_id = i.recipient_institution_id
left join service_units as s
    on m.service_unit_id = s.service_unit_id
left join points as p
    on m.distribution_point_id = p.distribution_point_id
