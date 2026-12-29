-- 03_district_rankings_and_premiums.sql
-- District-level rankings, premiums vs citywide median, dispersion, and zone aggregates.

-- query: district_rankings
WITH city_bench AS (
    SELECT
        MEDIAN(price_pln) AS city_median_price,
        MEDIAN(price_per_sqm) AS city_median_psqm,
        AVG(price_per_sqm) AS city_avg_psqm
    FROM sale_unique
    WHERE NOT is_physical_relist
),
dist_stats AS (
    SELECT
        district_number,
        district_roman,
        district,
        district_zone,
        COUNT(*) AS listings,
        ROUND(AVG(price_pln), 0) AS avg_price_pln,
        ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
        ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
        ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
        ROUND(QUANTILE_CONT(price_per_sqm, 0.75) - QUANTILE_CONT(price_per_sqm, 0.25), 0) AS iqr_psqm,
        ROUND(STDDEV_SAMP(price_per_sqm), 0) AS sd_psqm,
        ROUND(100.0 * STDDEV_SAMP(price_per_sqm) / AVG(price_per_sqm), 2) AS cv_psqm_pct,
        ROUND(MEDIAN(square_meters), 1) AS median_area_sqm,
        ROUND(AVG(centre_distance_km), 2) AS avg_dist_km,
        ROUND(AVG(poi_count_500m), 1) AS avg_poi_500m,
        ROUND(100.0 * SUM(CASE WHEN is_iqr_outlier_price_sqm THEN 1 ELSE 0 END) / COUNT(*), 2) AS outlier_share_pct
    FROM sale_unique
    WHERE NOT is_physical_relist
    GROUP BY district_number, district_roman, district, district_zone
)
SELECT
    ROW_NUMBER() OVER (ORDER BY d.median_psqm DESC) AS rank_by_median_psqm,
    d.*,
    ROUND(100.0 * d.listings / SUM(d.listings) OVER (), 2) AS listing_share_pct,
    ROUND(100.0 * (d.median_psqm - c.city_median_psqm) / c.city_median_psqm, 2) AS psqm_premium_vs_city_pct,
    ROUND(100.0 * (d.median_price_pln - c.city_median_price) / c.city_median_price, 2) AS price_premium_vs_city_pct,
    ROUND(d.median_psqm - c.city_median_psqm, 0) AS psqm_diff_vs_city_pln
FROM dist_stats d
CROSS JOIN city_bench c
ORDER BY rank_by_median_psqm;

-- query: zone_summary
SELECT
    district_zone,
    COUNT(DISTINCT district) AS n_districts,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS listing_share_pct,
    ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
    ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
    ROUND(AVG(centre_distance_km), 2) AS avg_dist_km
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY district_zone
ORDER BY median_psqm DESC;
