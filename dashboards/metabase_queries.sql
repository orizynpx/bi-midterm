-- Metabase questions for the MBG warehouse.
-- Data source: DuckDB file /data/warehouse.duckdb (driver Read Only = ON).
-- All queries target the analytics_marts schema and run in milliseconds.

-- ===========================================================================
-- Dashboard 1: Executive KPI
-- ===========================================================================

-- Daily national production, delivery and coverage trend
SELECT
    kpi_date,
    active_units,
    portions_produced,
    portions_received,
    sampled_meals_served,
    sampled_eligible,
    beneficiary_coverage_rate,
    on_time_rate,
    quality_pass_rate,
    complaint_count,
    avg_cost_per_portion
FROM analytics_marts.mart_executive_kpi
ORDER BY kpi_date;

-- National portion estimate and sample scaling
SELECT
    kpi_date,
    national_portion_estimate,
    sample_scale_factor
FROM analytics_marts.mart_executive_kpi
ORDER BY kpi_date;

-- Headline cards
SELECT
    round(avg(beneficiary_coverage_rate), 4) AS avg_coverage_rate,
    round(avg(on_time_rate), 4) AS avg_on_time_rate,
    round(avg(quality_pass_rate), 4) AS avg_quality_pass_rate,
    sum(complaint_count) AS total_complaints,
    round(avg(avg_cost_per_portion), 0) AS avg_cost_per_portion
FROM analytics_marts.mart_executive_kpi;

-- ===========================================================================
-- Dashboard 2: SPPG Operations
-- ===========================================================================

-- SPPG ranking by received portions and yield
SELECT
    sppg_code,
    sum(target_portions) AS target_portions,
    sum(portions_produced) AS portions_produced,
    round(avg(yield_ratio), 4) AS avg_yield_ratio,
    sum(portions_received) AS portions_received,
    round(avg(on_time_rate), 4) AS on_time_rate,
    round(avg(rejection_rate), 4) AS rejection_rate,
    round(avg(cost_per_portion), 0) AS cost_per_portion
FROM analytics_marts.mart_sppg_daily_performance
GROUP BY sppg_code
ORDER BY portions_received DESC;

-- Daily delivery timeliness and rejection trend
SELECT
    production_date,
    sum(trips) AS trips,
    sum(on_time_trips) AS on_time_trips,
    round(sum(on_time_trips)::double / nullif(sum(trips), 0), 4) AS on_time_rate,
    round(sum(rejected_loads)::double / nullif(sum(distribution_loads), 0), 4) AS rejection_rate
FROM analytics_marts.mart_sppg_daily_performance
GROUP BY production_date
ORDER BY production_date;

-- ===========================================================================
-- Dashboard 3: Logistics and Inventory
-- ===========================================================================

-- Ingredient usage vs inbound value
SELECT
    ingredient_code,
    ingredient_name,
    ingredient_category,
    round(sum(inbound_quantity), 1) AS inbound_quantity,
    round(sum(usage_quantity), 1) AS usage_quantity,
    round(sum(damaged_quantity), 1) AS damaged_quantity,
    round(sum(usage_value), 0) AS usage_value
FROM analytics_marts.mart_inventory_daily
GROUP BY ingredient_code, ingredient_name, ingredient_category
ORDER BY usage_value DESC;

-- Daily closing stock for a selected ingredient (Metabase filter)
SELECT
    movement_date,
    sppg_code,
    closing_quantity,
    usage_quantity,
    inbound_quantity
FROM analytics_marts.mart_inventory_daily
WHERE ingredient_code = 'ING-001'
ORDER BY movement_date, sppg_code;

-- ===========================================================================
-- Dashboard 4: Beneficiary Coverage
-- ===========================================================================

-- Coverage by institution
SELECT
    institution_code,
    institution_name,
    institution_type,
    sum(eligible_sampled_beneficiaries) AS eligible_sampled_beneficiaries,
    sum(meals_served) AS meals_served,
    sum(absent_count) AS absent_count,
    sum(rejected_count) AS rejected_count,
    round(sum(meals_served)::double / nullif(sum(eligible_sampled_beneficiaries), 0), 4) AS coverage_rate,
    round(avg(avg_calories_kcal), 1) AS avg_calories_kcal,
    round(avg(avg_protein_g), 1) AS avg_protein_g
FROM analytics_marts.mart_beneficiary_coverage
GROUP BY institution_code, institution_name, institution_type
ORDER BY coverage_rate;

-- Daily coverage trend
SELECT
    distribution_date,
    sum(meals_served) AS meals_served,
    sum(eligible_sampled_beneficiaries) AS eligible,
    round(sum(meals_served)::double / nullif(sum(eligible_sampled_beneficiaries), 0), 4) AS coverage_rate,
    sum(allergy_special_count) AS allergy_special_count
FROM analytics_marts.mart_beneficiary_coverage
GROUP BY distribution_date
ORDER BY distribution_date;

-- ===========================================================================
-- Dashboard 5: Quality and Compliance
-- ===========================================================================

-- Daily inspection pass rate, waste and complaints
SELECT
    inspection_date,
    sum(inspection_count) AS inspections,
    sum(pass_count) AS passes,
    round(sum(pass_count)::double / nullif(sum(inspection_count), 0), 4) AS pass_rate,
    round(avg(avg_food_temperature_c), 1) AS avg_food_temperature_c,
    round(sum(waste_quantity), 1) AS waste_quantity,
    sum(complaint_count) AS complaints,
    round(avg(complaint_resolution_rate), 4) AS complaint_resolution_rate
FROM analytics_marts.mart_quality_compliance
GROUP BY inspection_date
ORDER BY inspection_date;

-- Complaint mix by severity and category
SELECT
    severity,
    category,
    count(*) AS tickets,
    round(avg(resolution_hours), 1) AS avg_resolution_hours,
    round(avg(case when is_resolved then 1 else 0 end), 4) AS resolved_rate
FROM analytics_marts.fct_complaint
GROUP BY severity, category
ORDER BY tickets DESC;

-- Partner scorecard grades
SELECT
    evaluation_period,
    overall_grade,
    count(*) AS sppg_count,
    round(avg(hygiene_score), 1) AS avg_hygiene_score,
    round(avg(on_time_delivery_pct), 1) AS avg_on_time_pct,
    round(avg(nutrition_compliance_pct), 1) AS avg_nutrition_pct
FROM analytics_marts.fct_partner_scorecard
GROUP BY evaluation_period, overall_grade
ORDER BY evaluation_period, overall_grade;
