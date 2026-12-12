select
    id as stock_mutation_id,
    service_unit_id as service_unit_id,
    raw_ingredient_id as raw_ingredient_id,
    mutation_type as mutation_type,
    quantity as quantity,
    reference_id as reference_id,
    mutated_at as mutated_at
from {{ source('raw_sipgn_produksi', 'stock_mutations') }}
