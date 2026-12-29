-- 05_amenities_and_condition.sql
-- Unadjusted amenity, condition, and amenity-count comparisons (associations, not causal premiums).

-- query: amenity_price_differences
SELECT 'has_parking_space' AS amenity,
       CASE WHEN has_parking_space THEN 'Yes' ELSE 'No' END AS status,
       COUNT(*) AS listings,
       ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
       ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
       ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
       ROUND(MEDIAN(square_meters), 1) AS median_area_sqm,
       ROUND(MEDIAN(build_year), 0) AS median_build_year
FROM sale_unique WHERE NOT is_physical_relist AND has_parking_space IS NOT NULL
GROUP BY status
UNION ALL
SELECT 'has_balcony',
       CASE WHEN has_balcony THEN 'Yes' ELSE 'No' END,
       COUNT(*), ROUND(MEDIAN(price_pln), 0), ROUND(MEDIAN(price_per_sqm), 0),
       ROUND(AVG(price_per_sqm), 0), ROUND(MEDIAN(square_meters), 1), ROUND(MEDIAN(build_year), 0)
FROM sale_unique WHERE NOT is_physical_relist AND has_balcony IS NOT NULL
GROUP BY 2
UNION ALL
SELECT 'has_elevator',
       CASE WHEN has_elevator THEN 'Yes' ELSE 'No' END,
       COUNT(*), ROUND(MEDIAN(price_pln), 0), ROUND(MEDIAN(price_per_sqm), 0),
       ROUND(AVG(price_per_sqm), 0), ROUND(MEDIAN(square_meters), 1), ROUND(MEDIAN(build_year), 0)
FROM sale_unique WHERE NOT is_physical_relist AND has_elevator IS NOT NULL
GROUP BY 2
UNION ALL
SELECT 'has_security',
       CASE WHEN has_security THEN 'Yes' ELSE 'No' END,
       COUNT(*), ROUND(MEDIAN(price_pln), 0), ROUND(MEDIAN(price_per_sqm), 0),
       ROUND(AVG(price_per_sqm), 0), ROUND(MEDIAN(square_meters), 1), ROUND(MEDIAN(build_year), 0)
FROM sale_unique WHERE NOT is_physical_relist AND has_security IS NOT NULL
GROUP BY 2
UNION ALL
SELECT 'has_storage_room',
       CASE WHEN has_storage_room THEN 'Yes' ELSE 'No' END,
       COUNT(*), ROUND(MEDIAN(price_pln), 0), ROUND(MEDIAN(price_per_sqm), 0),
       ROUND(AVG(price_per_sqm), 0), ROUND(MEDIAN(square_meters), 1), ROUND(MEDIAN(build_year), 0)
FROM sale_unique WHERE NOT is_physical_relist AND has_storage_room IS NOT NULL
GROUP BY 2
ORDER BY amenity, status DESC;

-- query: amenity_count_gradient
SELECT
    amenity_count_known,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
    ROUND(MEDIAN(build_year), 0) AS median_build_year
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY amenity_count_known
ORDER BY amenity_count_known;

-- query: condition_comparison
SELECT
    condition,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
    ROUND(MEDIAN(build_year), 0) AS median_build_year,
    ROUND(AVG(centre_distance_km), 2) AS avg_dist_km
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY condition
ORDER BY median_psqm DESC;
