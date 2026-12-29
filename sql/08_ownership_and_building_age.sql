-- 08_ownership_and_building_age.sql
-- Ownership type, building material, and construction-era comparisons.
-- Note: Original project's Seller (realtor/owner) column is absent in the adopted Apache 2.0 dataset;
-- ownership structure (condominium / cooperative / share_ownership) is analyzed instead.

-- query: ownership_comparison
SELECT
    ownership,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
    ROUND(MEDIAN(square_meters), 1) AS median_area_sqm,
    ROUND(MEDIAN(build_year), 0) AS median_build_year,
    ROUND(AVG(centre_distance_km), 2) AS avg_dist_km
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY ownership
ORDER BY listings DESC;

-- query: building_material_comparison
SELECT
    building_material,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
    ROUND(MEDIAN(build_year), 0) AS median_build_year
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY building_material
ORDER BY median_psqm DESC;

-- query: build_era_analysis
SELECT
    build_era,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
    ROUND(MEDIAN(square_meters), 1) AS median_area_sqm,
    ROUND(AVG(centre_distance_km), 2) AS avg_dist_km,
    ROUND(100.0 * SUM(CASE WHEN has_elevator THEN 1 ELSE 0 END) / NULLIF(COUNT(has_elevator), 0), 1) AS pct_elevator,
    ROUND(100.0 * SUM(CASE WHEN has_parking_space THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_parking
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY build_era
ORDER BY
    CASE build_era
        WHEN 'Pre-1945' THEN 1
        WHEN '1945-1970' THEN 2
        WHEN '1971-1990' THEN 3
        WHEN '1991-2005' THEN 4
        WHEN '2006-2015' THEN 5
        WHEN '2016-2024' THEN 6
        ELSE 7
    END;
