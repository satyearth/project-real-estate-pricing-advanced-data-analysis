-- 01_data_quality_checks.sql
-- Reproducible data-quality audit queries across cleaned Kraków tables.

-- query: table_row_counts
SELECT 'sale_panel' AS table_name, COUNT(*) AS row_count, COUNT(DISTINCT listing_id) AS unique_listing_ids
FROM sale_panel
UNION ALL
SELECT 'sale_unique', COUNT(*), COUNT(DISTINCT listing_id)
FROM sale_unique
UNION ALL
SELECT 'rent_panel', COUNT(*), COUNT(DISTINCT listing_id)
FROM rent_panel
UNION ALL
SELECT 'rent_unique', COUNT(*), COUNT(DISTINCT listing_id)
FROM rent_unique;

-- query: missingness_audit_sale_unique
SELECT
    COUNT(*) AS total_rows,
    SUM(CASE WHEN building_type = 'unknown' THEN 1 ELSE 0 END) AS unknown_building_type,
    ROUND(100.0 * SUM(CASE WHEN building_type = 'unknown' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_unknown_building_type,
    SUM(CASE WHEN floor IS NULL THEN 1 ELSE 0 END) AS missing_floor,
    ROUND(100.0 * SUM(CASE WHEN floor IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_missing_floor,
    SUM(CASE WHEN floor_count IS NULL THEN 1 ELSE 0 END) AS missing_floor_count,
    SUM(CASE WHEN build_year IS NULL THEN 1 ELSE 0 END) AS missing_build_year,
    ROUND(100.0 * SUM(CASE WHEN build_year IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_missing_build_year,
    SUM(CASE WHEN building_material = 'unknown' THEN 1 ELSE 0 END) AS unknown_material,
    ROUND(100.0 * SUM(CASE WHEN building_material = 'unknown' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_unknown_material,
    SUM(CASE WHEN condition = 'not_specified' THEN 1 ELSE 0 END) AS unspecified_condition,
    ROUND(100.0 * SUM(CASE WHEN condition = 'not_specified' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_unspecified_condition,
    SUM(CASE WHEN has_elevator IS NULL THEN 1 ELSE 0 END) AS missing_elevator,
    SUM(CASE WHEN is_physical_relist THEN 1 ELSE 0 END) AS flagged_physical_relists,
    SUM(CASE WHEN is_iqr_outlier_price_sqm THEN 1 ELSE 0 END) AS flagged_psqm_outliers
FROM sale_unique;

-- query: constraint_violations
SELECT
    SUM(CASE WHEN price_pln <= 0 THEN 1 ELSE 0 END) AS non_positive_price,
    SUM(CASE WHEN square_meters <= 0 THEN 1 ELSE 0 END) AS non_positive_area,
    SUM(CASE WHEN rooms < 1 THEN 1 ELSE 0 END) AS invalid_rooms,
    SUM(CASE WHEN floor IS NOT NULL AND floor_count IS NOT NULL AND floor > floor_count THEN 1 ELSE 0 END) AS floor_above_building,
    SUM(CASE WHEN district IS NULL THEN 1 ELSE 0 END) AS missing_district,
    COUNT(*) - COUNT(DISTINCT listing_id) AS duplicate_listing_ids
FROM sale_unique;

-- query: spatial_match_summary
SELECT
    market,
    district_match_method,
    COUNT(*) AS listing_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY market), 2) AS pct_of_market
FROM (
    SELECT 'sale' AS market, district_match_method FROM sale_panel
    UNION ALL
    SELECT 'rent' AS market, district_match_method FROM rent_panel
) t
GROUP BY market, district_match_method
ORDER BY market, listing_count DESC;
