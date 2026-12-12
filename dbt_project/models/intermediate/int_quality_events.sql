with inspections as (

    select * from {{ ref('stg_sipgn_produksi__quality_inspections') }}

),

batches as (

    select * from {{ ref('int_production_batches') }}

),

waste as (

    select
        production_realization_id,
        sum(quantity) as waste_quantity,
        count(*) as waste_record_count,
        max(disposal_reason) as last_disposal_reason
    from {{ ref('stg_sipgn_produksi__production_waste') }}
    group by production_realization_id

)

select
    q.quality_inspection_id,
    q.production_realization_id,
    b.production_batch_code,
    b.production_date,
    b.service_unit_id,
    b.menu_id,
    q.inspected_by,
    q.inspected_at,
    q.food_temperature_c,
    q.organoleptic_result,
    q.organoleptic_result = 'pass' as quality_pass,
    q.sample_retained,
    q.notes,
    b.portions_produced,
    coalesce(w.waste_quantity, 0) as waste_quantity,
    coalesce(w.waste_record_count, 0) as waste_record_count,
    w.last_disposal_reason
from inspections as q
inner join batches as b
    on q.production_realization_id = b.production_realization_id
left join waste as w
    on q.production_realization_id = w.production_realization_id
