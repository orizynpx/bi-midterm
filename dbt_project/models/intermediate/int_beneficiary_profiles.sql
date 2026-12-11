with beneficiaries as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__beneficiaries') }}

),

institutions as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__recipient_institutions') }}

),

groups as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__target_groups') }}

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
        i.recipient_institution_id,
        i.institution_code,
        i.institution_name,
        i.institution_type,
        i.region_code,
        r.region_key,
        r.regency_name,
        r.province_name,
        g.target_group_id,
        g.group_name,
        g.academic_period
    from beneficiaries as b
    inner join institutions as i
        on b.recipient_institution_id = i.recipient_institution_id
    inner join groups as g
        on b.target_group_id = g.target_group_id
    left join regions as r
        on i.region_code = r.region_code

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
    region_code,
    region_key,
    regency_name,
    province_name,
    target_group_id,
    group_name,
    academic_period
from profiles
