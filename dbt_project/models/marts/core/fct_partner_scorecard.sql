with scorecards as (

    select * from {{ ref('int_partner_scorecards') }}

),

service_units as (

    select service_unit_key, service_unit_id, region_key, sppg_code
    from {{ ref('dim_service_unit') }}

),

periods as (

    select evaluation_period_key, evaluation_period
    from {{ ref('dim_evaluation_period') }}

),

grades as (

    select scorecard_grade_key, overall_grade
    from {{ ref('dim_scorecard_grade') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['s.sppg_code', 's.evaluation_period']) }} as partner_scorecard_key,
    s.sppg_code,
    s.evaluation_period,
    u.service_unit_key,
    u.region_key,
    p.evaluation_period_key,
    g.scorecard_grade_key,
    s.partner_name,
    s.hygiene_score,
    s.on_time_delivery_pct,
    s.nutrition_compliance_pct,
    s.complaint_count,
    s.overall_grade,
    s.is_grade_a,
    s.is_compliant,
    s.evaluator_notes
from scorecards as s
left join service_units as u
    on s.sppg_code = u.sppg_code
left join periods as p
    on s.evaluation_period = p.evaluation_period
left join grades as g
    on s.overall_grade = g.overall_grade
