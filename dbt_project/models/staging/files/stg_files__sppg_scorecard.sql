select
    sppg_code,
    partner_name,
    cast(region_code as varchar) as region_code,
    evaluation_period,
    cast(hygiene_score as double) as hygiene_score,
    cast(on_time_delivery_pct as double) as on_time_delivery_pct,
    cast(nutrition_compliance_pct as double) as nutrition_compliance_pct,
    cast(complaint_count as integer) as complaint_count,
    overall_grade,
    evaluator_notes
from {{ source('raw_files', 'sppg_partner_scorecard') }}
