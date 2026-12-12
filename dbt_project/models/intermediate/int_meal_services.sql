with distributions as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__daily_distributions') }}

),

beneficiaries as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__beneficiaries') }}

),

shipments as (

    select * from {{ ref('int_shipment_handovers') }}

),

nutrition as (

    select * from {{ ref('int_menu_nutrition') }}

)

select
    d.daily_distribution_id,
    d.distribution_date,
    d.shipment_receipt_id,
    s.handover_id,
    s.delivery_order_id,
    s.service_unit_id,
    s.menu_id,
    s.distribution_point_id,
    s.recipient_institution_id,
    s.point_code,
    s.location_name,
    s.location_type,
    s.region_code,
    d.beneficiary_id,
    b.target_group_id,
    d.receipt_status,
    d.receipt_status = 'received' as is_received,
    d.receipt_status = 'absent' as is_absent,
    d.receipt_status = 'rejected_by_recipient' as is_rejected,
    d.is_allergy_special_portion,
    s.acceptance_status,
    coalesce(s.portions_received, 0) as portions_received,
    coalesce(s.sampled_beneficiaries, 0) as sampled_beneficiaries,
    round(
        cast(coalesce(s.portions_received, 0) as double)
        / nullif(s.sampled_beneficiaries, 0),
        4
    ) as coverage_weight,
    coalesce(n.calories_kcal, 0) as menu_calories_kcal,
    coalesce(n.protein_g, 0) as menu_protein_g,
    d.created_at
from distributions as d
inner join beneficiaries as b
    on d.beneficiary_id = b.beneficiary_id
inner join shipments as s
    on d.shipment_receipt_id = s.shipment_receipt_id
left join nutrition as n
    on s.menu_id = n.menu_id
