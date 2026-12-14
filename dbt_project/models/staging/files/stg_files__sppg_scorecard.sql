select
    sppg_code,
    partner_name,
    cast(region_code as varchar) as region_code,
    evaluation_period,
    try_cast(hygiene_score as double) as hygiene_score,
    try_cast(on_time_delivery_pct as double) as on_time_delivery_pct,
    try_cast(nutrition_compliance_pct as double) as nutrition_compliance_pct,
    try_cast(complaint_count as integer) as complaint_count,
    overall_grade,
    evaluator_notes
from {{ source('raw_files', 'sppg_partner_scorecard') }}
