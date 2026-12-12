select
    id as kitchen_equipment_id,
    service_unit_id as service_unit_id,
    equipment_name as equipment_name,
    capacity as capacity,
    condition as condition,
    created_at as created_at,
    updated_at as updated_at
from {{ source('raw_sipgn_produksi', 'kitchen_equipment') }}
