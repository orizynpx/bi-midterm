select
    id as quality_inspection_id,
    production_realization_id as production_realization_id,
    inspected_by as inspected_by,
    inspected_at as inspected_at,
    food_temperature_c as food_temperature_c,
    organoleptic_result as organoleptic_result,
    sample_retained as sample_retained,
    notes as notes
from {{ source('raw_sipgn_produksi', 'quality_inspections') }}
