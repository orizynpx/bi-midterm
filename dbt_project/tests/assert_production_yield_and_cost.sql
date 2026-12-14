-- yield_ratio = portions_produced / target_portions (4 decimals);
-- cost_per_portion = ingredient_cost / portions_produced (2 decimals).
select
    production_batch_code,
    target_portions,
    portions_produced,
    yield_ratio,
    ingredient_cost,
    cost_per_portion
from {{ ref('int_production_batches') }}
where
    (
        target_portions is not null
        and target_portions <> 0
        and (
            yield_ratio is null
            or abs(
                yield_ratio
                - round(
                    cast(portions_produced as double) / target_portions, 4
                )
            ) > 0.00011
        )
    )
    or (
        portions_produced is not null
        and portions_produced <> 0
        and (
            cost_per_portion is null
            or abs(
                cost_per_portion
                - round(ingredient_cost / portions_produced, 2)
            ) > 0.011
        )
    )
