with beneficiaries as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__beneficiaries') }}

),

groups as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__target_groups') }}

),

points as (

    select * from {{ ref('int_point_directory') }}

),

regions as (

    select * from {{ ref('dim_regions') }}

),

profiles as (

    select
        b.beneficiary_id,
        b.full_name,
        b.date_of_birth,
        date_diff('year', b.date_of_birth, current_date) as age_years,
        b.gender,
        b.target_category,
        b.is_active,
        p.recipient_institution_id,
        p.institution_code,
        p.institution_name,
        p.institution_type,
        p.distribution_point_id,
        p.service_unit_id,
        p.sppg_code,
        p.region_code,
        r.region_key,
        r.regency_name,
        r.province_name,
        g.target_group_id,
        g.group_name,
        g.academic_period
    from beneficiaries as b
    inner join points as p
        on b.recipient_institution_id = p.recipient_institution_id
    inner join groups as g
        on b.target_group_id = g.target_group_id
    left join regions as r
        on p.region_code = r.region_code

)

select
    beneficiary_id,
    full_name,
    date_of_birth,
    age_years,
    case
        when age_years < 6 then 'under_6'
        when age_years <= 12 then '6_to_12'
        when age_years <= 15 then '13_to_15'
        when age_years <= 18 then '16_to_18'
        else 'adult'
    end as age_band,
    gender,
    target_category,
    is_active,
    recipient_institution_id,
    institution_code,
    institution_name,
    institution_type,
    distribution_point_id,
    service_unit_id,
    sppg_code,
    region_code,
    region_key,
    regency_name,
    province_name,
    target_group_id,
    group_name,
    academic_period
from profiles
