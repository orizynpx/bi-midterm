with categories as (

    select distinct
        category,
        severity,
        channel
    from {{ ref('stg_files__crm_complaints') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['category', 'severity', 'channel']) }} as complaint_category_key,
    category,
    severity,
    channel,
    case
        when category in ('food_quality', 'allergy_incident', 'packaging_hygiene')
            then 'food_safety'
        when category in ('delivery_delay', 'portion_shortage')
            then 'service_delivery'
        else 'menu_quality'
    end as category_group
from categories
