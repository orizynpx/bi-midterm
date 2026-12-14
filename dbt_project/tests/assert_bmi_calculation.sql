-- BMI must equal weight_kg / (height_cm/100)^2, rounded to 2 decimals.
select
    anthropometric_measurement_id,
    weight_kg,
    height_cm,
    bmi
from {{ ref('int_beneficiary_nutrition') }}
where
    weight_kg is not null
    and height_cm is not null
    and height_cm <> 0
    and (
        bmi is null
        or abs(
            bmi
            - round(
                cast(weight_kg as double)
                / power(cast(height_cm as double) / 100.0, 2),
                2
            )
        ) > 0.011
    )
