select
    cast(code as varchar) as product_code,
    product_name,
    brands,
    nutriscore_grade,
    lang,
    try_cast(last_indexed_datetime as timestamptz) as last_indexed_at
from {{ source('raw_apis', 'searchalicious') }}
