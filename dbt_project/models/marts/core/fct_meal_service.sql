with meals as (

    select * from {{ ref('int_meal_services') }}

),

dates as (

    select date_key, date_day from {{ ref('dim_date') }}

),

service_units as (

    select service_unit_key, service_unit_id, region_key, sppg_code
    from {{ ref('dim_service_unit') }}

),

beneficiaries as (

    select beneficiary_key, beneficiary_id from {{ ref('dim_beneficiaries') }}

),

institutions as (

    select institution_key, recipient_institution_id from {{ ref('dim_institution') }}

),

target_groups as (

    select target_group_key, target_group_id from {{ ref('dim_target_group') }}

),

points as (

    select distribution_point_key, distribution_point_id
    from {{ ref('dim_distribution_point') }}

),

menus as (

    select menu_key, menu_id from {{ ref('dim_menus') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['m.daily_distribution_id']) }} as meal_service_key,
    m.daily_distribution_id,
    m.shipment_receipt_id,
    m.handover_id,
    m.delivery_order_id,
    d.date_key,
    b.beneficiary_key,
    i.institution_key,
    tg.target_group_key,
    p.distribution_point_key,
    s.service_unit_key,
    s.sppg_code,
    s.region_key,
    mn.menu_key,
    m.distribution_date,
    m.receipt_status,
    m.is_received,
    m.is_absent,
    m.is_rejected,
    m.is_allergy_special_portion,
    m.acceptance_status,
    m.portions_received,
    m.sampled_beneficiaries,
    m.coverage_weight,
    m.menu_calories_kcal,
    m.menu_protein_g,
    m.created_at
from meals as m
left join dates as d
    on m.distribution_date = d.date_day
left join service_units as s
    on m.service_unit_id = s.service_unit_id
left join beneficiaries as b
    on m.beneficiary_id = b.beneficiary_id
left join institutions as i
    on m.recipient_institution_id = i.recipient_institution_id
left join target_groups as tg
    on m.target_group_id = tg.target_group_id
left join points as p
    on m.distribution_point_id = p.distribution_point_id
left join menus as mn
    on m.menu_id = mn.menu_id
