-- 02_market_summary_and_kpis.sql
-- Citywide residential pricing KPIs for unique Kraków sale listings (excluding physical relists).

-- query: citywide_sale_kpis
SELECT
    COUNT(*) AS unique_properties,
    COUNT(DISTINCT district) AS districts_covered,
    ROUND(AVG(price_pln), 0) AS avg_price_pln,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(STDDEV_SAMP(price_pln), 0) AS sd_price_pln,
    ROUND(QUANTILE_CONT(price_pln, 0.25), 0) AS p25_price_pln,
    ROUND(QUANTILE_CONT(price_pln, 0.75), 0) AS p75_price_pln,
    ROUND(QUANTILE_CONT(price_pln, 0.90), 0) AS p90_price_pln,
    ROUND(AVG(price_per_sqm), 0) AS avg_price_per_sqm,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_price_per_sqm,
    ROUND(SUM(price_pln) / SUM(square_meters), 0) AS weighted_avg_price_per_sqm,
    ROUND(AVG(square_meters), 2) AS avg_area_sqm,
    ROUND(MEDIAN(square_meters), 2) AS median_area_sqm,
    ROUND(AVG(rooms), 2) AS avg_rooms,
    ROUND(AVG(centre_distance_km), 2) AS avg_centre_distance_km
FROM sale_unique
WHERE NOT is_physical_relist;

-- query: price_distribution_by_area_band
SELECT
    size_segment,
    COUNT(*) AS listing_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS listing_share_pct,
    ROUND(AVG(square_meters), 1) AS avg_area_sqm,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(AVG(price_pln), 0) AS avg_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_price_per_sqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_price_per_sqm,
    ROUND(STDDEV_SAMP(price_per_sqm), 0) AS sd_price_per_sqm
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY size_segment
ORDER BY avg_area_sqm;

-- query: outlier_sensitivity_comparison
SELECT
    'All unique properties' AS cohort,
    COUNT(*) AS n_listings,
    ROUND(AVG(price_pln), 0) AS mean_price_pln,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(AVG(price_per_sqm), 0) AS mean_psqm,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(STDDEV_SAMP(price_per_sqm), 0) AS sd_psqm
FROM sale_unique
WHERE NOT is_physical_relist
UNION ALL
SELECT
    'Excluding price/m² IQR outliers' AS cohort,
    COUNT(*) AS n_listings,
    ROUND(AVG(price_pln), 0),
    ROUND(MEDIAN(price_pln), 0),
    ROUND(AVG(price_per_sqm), 0),
    ROUND(MEDIAN(price_per_sqm), 0),
    ROUND(STDDEV_SAMP(price_per_sqm), 0)
FROM sale_unique
WHERE NOT is_physical_relist AND NOT is_iqr_outlier_price_sqm;
