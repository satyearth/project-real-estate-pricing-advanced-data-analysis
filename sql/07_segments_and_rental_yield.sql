-- 07_segments_and_rental_yield.sql
-- Affordable vs premium market segments and district gross rental yield benchmarks.

-- query: price_segment_profile
SELECT
    price_segment,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(MIN(price_per_sqm), 0) AS min_psqm,
    ROUND(MAX(price_per_sqm), 0) AS max_psqm,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(MEDIAN(square_meters), 1) AS median_area_sqm,
    ROUND(AVG(centre_distance_km), 2) AS avg_dist_km,
    ROUND(AVG(poi_count_500m), 1) AS avg_poi_500m,
    ROUND(MEDIAN(build_year), 0) AS median_build_year,
    ROUND(100.0 * SUM(CASE WHEN has_parking_space THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_parking,
    ROUND(100.0 * SUM(CASE WHEN has_elevator THEN 1 ELSE 0 END) / NULLIF(COUNT(has_elevator), 0), 1) AS pct_elevator
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY price_segment
ORDER BY min_psqm;

-- query: district_segment_mix
SELECT
    district,
    COUNT(*) AS listings,
    ROUND(100.0 * SUM(CASE WHEN price_segment LIKE 'Affordable%' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_affordable,
    ROUND(100.0 * SUM(CASE WHEN price_segment LIKE 'Mid-Market%' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_mid_market,
    ROUND(100.0 * SUM(CASE WHEN price_segment LIKE 'Premium%' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_premium
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY district
ORDER BY pct_premium DESC, pct_affordable ASC;

-- query: district_rental_yield_estimate
-- Uses overlapping snapshot window (2023-11 to 2024-06) for fair sale vs rent comparison.
WITH sale_w AS (
    SELECT
        district_number,
        district,
        COUNT(*) AS sale_listings,
        MEDIAN(price_per_sqm) AS median_sale_psqm,
        MEDIAN(price_pln) AS median_sale_price
    FROM sale_unique
    WHERE NOT is_physical_relist
      AND last_seen_month >= '2023-11'
    GROUP BY district_number, district
),
rent_w AS (
    SELECT
        district,
        COUNT(*) AS rent_listings,
        MEDIAN(price_per_sqm) AS median_rent_psqm_mo,
        MEDIAN(price_pln) AS median_rent_mo
    FROM rent_unique
    WHERE NOT is_physical_relist
      AND last_seen_month >= '2023-11'
    GROUP BY district
)
SELECT
    s.district_number,
    s.district,
    s.sale_listings,
    r.rent_listings,
    ROUND(s.median_sale_psqm, 0) AS median_sale_psqm,
    ROUND(r.median_rent_psqm_mo, 2) AS median_rent_psqm_mo,
    ROUND(s.median_sale_psqm / (r.median_rent_psqm_mo * 12.0), 1) AS price_to_annual_rent_years,
    ROUND(100.0 * (r.median_rent_psqm_mo * 12.0) / s.median_sale_psqm, 2) AS est_gross_rental_yield_pct
FROM sale_w s
JOIN rent_w r ON s.district = r.district
ORDER BY est_gross_rental_yield_pct DESC;
