-- 06_temporal_trends_and_price_changes.sql
-- Monthly market evolution (Aug 2023 - Jun 2024) and listing-level price revisions.

-- query: monthly_sale_trends
WITH monthly AS (
    SELECT
        snapshot_month,
        COUNT(*) AS active_listings,
        ROUND(MEDIAN(price_pln), 0) AS median_price_pln,
        ROUND(AVG(price_pln), 0) AS avg_price_pln,
        ROUND(MEDIAN(price_per_sqm), 0) AS median_psqm,
        ROUND(AVG(price_per_sqm), 0) AS avg_psqm,
        ROUND(MEDIAN(square_meters), 1) AS median_area_sqm
    FROM sale_panel
    GROUP BY snapshot_month
)
SELECT
    snapshot_month,
    active_listings,
    median_price_pln,
    avg_price_pln,
    median_psqm,
    avg_psqm,
    median_area_sqm,
    ROUND(100.0 * (median_psqm - LAG(median_psqm) OVER (ORDER BY snapshot_month))
          / NULLIF(LAG(median_psqm) OVER (ORDER BY snapshot_month), 0), 2) AS mom_median_psqm_pct,
    ROUND(100.0 * (median_psqm - FIRST_VALUE(median_psqm) OVER (ORDER BY snapshot_month))
          / FIRST_VALUE(median_psqm) OVER (ORDER BY snapshot_month), 2) AS cumulative_change_pct
FROM monthly
ORDER BY snapshot_month;

-- query: monthly_rent_trends
WITH monthly_r AS (
    SELECT
        snapshot_month,
        COUNT(*) AS active_rent_listings,
        ROUND(MEDIAN(price_pln), 0) AS median_rent_pln,
        ROUND(MEDIAN(price_per_sqm), 2) AS median_rent_psqm,
        ROUND(MEDIAN(square_meters), 1) AS median_area_sqm
    FROM rent_panel
    GROUP BY snapshot_month
)
SELECT
    snapshot_month,
    active_rent_listings,
    median_rent_pln,
    median_rent_psqm,
    median_area_sqm,
    ROUND(100.0 * (median_rent_psqm - LAG(median_rent_psqm) OVER (ORDER BY snapshot_month))
          / NULLIF(LAG(median_rent_psqm) OVER (ORDER BY snapshot_month), 0), 2) AS mom_rent_psqm_pct
FROM monthly_r
ORDER BY snapshot_month;

-- query: listing_price_revision_summary
SELECT
    CASE
        WHEN months_observed = 1 THEN 'Single month (1)'
        WHEN months_observed BETWEEN 2 AND 3 THEN 'Short stay (2-3 mo)'
        WHEN months_observed BETWEEN 4 AND 6 THEN 'Medium stay (4-6 mo)'
        ELSE 'Long stay (7+ mo)'
    END AS persistence_band,
    COUNT(*) AS listings,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
    ROUND(100.0 * SUM(CASE WHEN had_price_drop THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_price_drop,
    ROUND(100.0 * SUM(CASE WHEN had_price_increase THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_price_increase,
    ROUND(AVG(price_change_pct), 2) AS avg_price_change_pct,
    ROUND(MEDIAN(price_per_sqm), 0) AS median_final_psqm
FROM sale_unique
WHERE NOT is_physical_relist
GROUP BY persistence_band
ORDER BY MIN(months_observed);
