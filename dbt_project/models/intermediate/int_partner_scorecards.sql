with scorecards as (

    select * from {{ ref('stg_files__sppg_scorecard') }}

),

service_units as (

    select
        sppg_code,
        service_unit_id,
        region_code
    from {{ ref('stg_sipgn_produksi__service_units') }}

)

select
    s.sppg_code,
    s.partner_name,
    u.service_unit_id,
    u.region_code,
    s.evaluation_period,
    s.hygiene_score,
    s.on_time_delivery_pct,
    s.nutrition_compliance_pct,
    s.complaint_count,
    s.overall_grade,
    s.evaluator_notes,
    s.overall_grade = 'A' as is_grade_a,
    s.hygiene_score >= 90
        and s.on_time_delivery_pct >= 90
        and s.nutrition_compliance_pct >= 90 as is_compliant
from scorecards as s
left join service_units as u
    on s.sppg_code = u.sppg_code
