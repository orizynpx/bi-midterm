with mutations as (

    select * from {{ ref('stg_sipgn_produksi__stock_mutations') }}

),

ingredients as (

    select * from {{ ref('stg_sipgn_produksi__raw_ingredients') }}

),

receipt_details as (

    select * from {{ ref('stg_sipgn_produksi__ingredient_receipt_details') }}

),

receipts as (

    select * from {{ ref('stg_sipgn_produksi__ingredient_receipts') }}

),

usages as (

    select * from {{ ref('stg_sipgn_produksi__production_ingredient_usages') }}

),

inbound_detail as (

    select
        m.stock_mutation_id,
        d.ingredient_receipt_id,
        d.unit_price
    from mutations as m
    left join receipt_details as d
        on m.mutation_type in ('inbound', 'damaged')
        and m.reference_id = d.ingredient_receipt_detail_id

),

usage_detail as (

    select
        m.stock_mutation_id,
        d.ingredient_receipt_id,
        d.unit_price
    from mutations as m
    inner join usages as u
        on m.mutation_type = 'production_use'
        and m.reference_id = u.production_realization_id
        and m.raw_ingredient_id = u.raw_ingredient_id
    inner join receipt_details as d
        on u.ingredient_receipt_detail_id = d.ingredient_receipt_detail_id

),

priced as (

    select
        m.stock_mutation_id,
        coalesce(i.ingredient_receipt_id, u.ingredient_receipt_id) as ingredient_receipt_id,
        coalesce(i.unit_price, u.unit_price) as unit_price
    from mutations as m
    left join inbound_detail as i
        on m.stock_mutation_id = i.stock_mutation_id
    left join usage_detail as u
        on m.stock_mutation_id = u.stock_mutation_id

)

select
    m.stock_mutation_id,
    m.service_unit_id,
    m.raw_ingredient_id,
    i.ingredient_code,
    i.ingredient_name,
    i.category as ingredient_category,
    i.base_unit,
    m.mutation_type,
    m.mutation_type = 'inbound' as is_inbound,
    m.mutation_type = 'production_use' as is_production_use,
    m.mutation_type = 'damaged' as is_damaged,
    m.quantity,
    case
        when m.mutation_type = 'inbound' then m.quantity
        else -m.quantity
    end as signed_quantity,
    m.reference_id,
    m.mutated_at,
    cast(m.mutated_at as date) as movement_date,
    r.supplier_id,
    p.unit_price,
    round(coalesce(m.quantity, 0) * coalesce(p.unit_price, 0), 2) as movement_value
from mutations as m
inner join ingredients as i
    on m.raw_ingredient_id = i.raw_ingredient_id
left join priced as p
    on m.stock_mutation_id = p.stock_mutation_id
left join receipts as r
    on p.ingredient_receipt_id = r.ingredient_receipt_id
