with meals as (

    select
        service_unit_key,
        date_key,
        institution_key,
        distribution_point_key,
        count(*) as eligible_sampled_beneficiaries,
        sum(case when is_received then 1 else 0 end) as meals_served,
        sum(case when is_absent then 1 else 0 end) as absent_count,
        sum(case when is_rejected then 1 else 0 end) as rejected_count,
        sum(case when is_allergy_special_portion then 1 else 0 end) as allergy_special_count,
        avg(case when is_received then coverage_weight end) as avg_coverage_weight,
        avg(case when is_received then menu_calories_kcal end) as avg_calories_kcal,
        avg(case when is_received then menu_protein_g end) as avg_protein_g
    from {{ ref('fct_meal_service') }}
    group by
        service_unit_key,
        date_key,
        institution_key,
        distribution_point_key

)

select
    m.service_unit_key,
    u.sppg_code,
    u.region_key,
    m.date_key,
    d.date_day as distribution_date,
    m.institution_key,
    i.institution_code,
    i.institution_name,
    i.institution_type,
    m.distribution_point_key,
    m.eligible_sampled_beneficiaries,
    m.meals_served,
    m.absent_count,
    m.rejected_count,
    m.allergy_special_count,
    round(
        m.meals_served::double / nullif(m.eligible_sampled_beneficiaries, 0),
        4
    ) as coverage_rate,
    round(
        m.absent_count::double / nullif(m.eligible_sampled_beneficiaries, 0),
        4
    ) as absence_rate,
    round(
        m.rejected_count::double / nullif(m.eligible_sampled_beneficiaries, 0),
        4
    ) as rejection_rate,
    round(m.avg_coverage_weight, 2) as avg_portions_per_sampled_beneficiary,
    round(m.avg_calories_kcal, 2) as avg_calories_kcal,
    round(m.avg_protein_g, 2) as avg_protein_g
from meals as m
left join {{ ref('dim_service_unit') }} as u
    on m.service_unit_key = u.service_unit_key
left join {{ ref('dim_institution') }} as i
    on m.institution_key = i.institution_key
left join {{ ref('dim_date') }} as d
    on m.date_key = d.date_key
