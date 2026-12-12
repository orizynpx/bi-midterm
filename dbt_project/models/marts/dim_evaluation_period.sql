with periods as (

    select distinct evaluation_period
    from {{ ref('stg_files__sppg_scorecard') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['evaluation_period']) }} as evaluation_period_key,
    evaluation_period,
    cast(split_part(evaluation_period, '-', 1) as integer) as evaluation_year,
    split_part(evaluation_period, '-', 2) as evaluation_semester
from periods
