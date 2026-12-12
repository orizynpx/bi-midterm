with candidate_dates as (

    select cast(production_date as date) as activity_date
    from {{ ref('stg_sipgn_produksi__production_plans') }}

    union all

    select cast(mutated_at as date) as activity_date
    from {{ ref('stg_sipgn_produksi__stock_mutations') }}

),

bounds as (

    select
        min(activity_date) as start_date,
        max(activity_date) as end_date
    from candidate_dates

),

days as (

    select
        unnest(generate_series(start_date, end_date, interval 1 day)) as date_day
    from bounds

)

select
    cast(strftime(date_day, '%Y%m%d') as integer) as date_key,
    cast(date_day as date) as date_day,
    extract(year from date_day) as year,
    extract(quarter from date_day) as quarter,
    extract(month from date_day) as month,
    strftime(date_day, '%B') as month_name,
    extract(week from date_day) as week_of_year,
    extract(day from date_day) as day_of_month,
    strftime(date_day, '%A') as day_name,
    extract(dayofweek from date_day) in (0, 6) as is_weekend
from days
