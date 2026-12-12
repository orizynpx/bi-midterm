select
    id as anthropometric_measurement_id,
    beneficiary_id as beneficiary_id,
    measurement_date as measurement_date,
    weight_kg as weight_kg,
    height_cm as height_cm,
    arm_circumference_cm as arm_circumference_cm,
    nutritional_status as nutritional_status,
    measured_by as measured_by,
    created_at as created_at
from {{ source('raw_sipgn_penerima_manfaat', 'anthropometric_measurements') }}
