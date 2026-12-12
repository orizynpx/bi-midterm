with grades as (

    select distinct overall_grade
    from {{ ref('stg_files__sppg_scorecard') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['overall_grade']) }} as scorecard_grade_key,
    overall_grade,
    overall_grade in ('A', 'B') as is_strong_grade
from grades
