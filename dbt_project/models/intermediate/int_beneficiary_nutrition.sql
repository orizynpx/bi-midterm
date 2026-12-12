with measurements as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__anthropometric_measurements') }}

),

beneficiaries as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__beneficiaries') }}

),

points as (

    select * from {{ ref('int_point_directory') }}

)

select
    m.anthropometric_measurement_id,
    m.beneficiary_id,
    b.target_category,
    b.gender,
    p.recipient_institution_id,
    p.institution_code,
    p.institution_name,
    p.distribution_point_id,
    p.service_unit_id,
    p.region_code,
    m.measurement_date,
    m.weight_kg,
    m.height_cm,
    m.arm_circumference_cm,
    round(
        cast(m.weight_kg as double)
        / nullif(power(cast(m.height_cm as double) / 100.0, 2), 0),
        2
    ) as bmi,
    m.nutritional_status,
    m.nutritional_status in ('severely_underweight', 'underweight') as is_underweight,
    m.measured_by,
    m.created_at
from measurements as m
inner join beneficiaries as b
    on m.beneficiary_id = b.beneficiary_id
left join points as p
    on b.recipient_institution_id = p.recipient_institution_id
