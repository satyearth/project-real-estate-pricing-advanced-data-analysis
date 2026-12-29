-- 04_property_type_and_rooms.sql
-- Pricing differences by building type, room count, and floor characteristics.

-- query: building_type_comparison
WITH city AS (
    SELECT MEDIAN(price_per_sqm) AS city_median_psqm
    FROM sale_unique
    WHERE NOT is_physical_relist
)
SELECT
    building_type,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(AVG(price_pln), 0) AS avg_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
    ROUND(100.0 * (MEDIAN(price_per_sqm) - c.city_median_psqm) / c.city_median_psqm, 2) AS psqm_premium_vs_city_pct,
    ROUND(MEDIAN(square_meters), 1) AS median_area_sqm,
    ROUND(MEDIAN(build_year), 0) AS median_build_year,
    ROUND(AVG(centre_distance_km), 2) AS avg_dist_km
FROM sale_unique
CROSS JOIN city c
WHERE NOT is_physical_relist
GROUP BY building_type, c.city_median_psqm
ORDER BY median_psqm DESC;

-- query: room_count_analysis
SELECT
    CAST(rooms AS INTEGER) AS rooms,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(MEDIAN(square_meters), 1) AS median_area_sqm,
    ROUND(MEDIAN(area_per_room), 1) AS median_area_per_room,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(AVG(price_pln), 0) AS avg_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(STDDEV_SAMP(price_per_sqm), 0) AS sd_psqm
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY CAST(rooms AS INTEGER)
ORDER BY rooms;

-- query: floor_position_analysis
SELECT
    CASE
        WHEN floor IS NULL THEN 'Not reported'
        WHEN floor = 1 THEN 'Ground / Level 1'
        WHEN floor_count IS NOT NULL AND floor = floor_count THEN 'Top floor'
        WHEN floor BETWEEN 2 AND 4 THEN 'Low-mid (2-4)'
        ELSE 'High (5+)'
    END AS floor_band,
    COUNT(*) AS listings,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
    ROUND(100.0 * SUM(CASE WHEN has_elevator THEN 1 ELSE 0 END) / NULLIF(COUNT(has_elevator), 0), 1) AS pct_with_elevator
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY floor_band
ORDER BY median_psqm DESC;
