# Analytical Methodology

## 1. Data Cleaning & Spatial Enrichment (`src/data_pipeline.py`)

1. **Immutable raw data:** `data/raw/` CSVs and GeoJSON are never modified in place.
2. **Schema standardization & explicit units:** Columns mapped to `snake_case`, currency explicitly tagged as `PLN`, area in `m²`, distances in `km`.
3. **Domain validity checks:** Require `price_pln > 0`, `square_meters > 0`, `rooms >= 1`, `floor <= floor_count` (when both present), `build_year ∈ [1800, 2026]`, and coordinates within Kraków bounding box (`lat ∈ [49.95, 50.16]`, `lon ∈ [19.75, 20.25]`).
4. **Multi-level deduplication:**
   - Remove duplicate `(listing_id, snapshot_month)` rows (if present).
   - Remove same-month physical agency reposts sharing exact `(snapshot_month, square_meters, rooms, floor, floor_count, build_year, latitude, longitude, price_pln)`.
   - Collapse monthly snapshots into `krakow_sale_unique.csv` (1 row per `listing_id`, retaining latest observed snapshot and summarizing price revisions).
   - Flag cross-month physical relists (`is_physical_relist`) where identical coordinates and unit attributes reappear under a new `listing_id`. Primary cross-sectional EDA, SQL, statistics, and ML exclude flagged physical relists to prevent double-counting.
5. **Spatial district assignment:** Point-in-polygon lookup against OpenStreetMap's 18 official Kraków `admin_level=9` district polygons (`shapely.prepared.prep`). Points within ~500 m (0.005°) of a boundary are assigned via nearest polygon (`district_match_method = 'nearest_border'`); points further outside Kraków are excluded and logged.
6. **Missing values without leakage:** Missing `building_type`, `building_material`, and `condition` receive explicit `'unknown'` / `'not_specified'` labels. Nullable `has_elevator` preserves `NA`. Numeric imputation happens **only** inside scikit-learn CV pipelines fit on training data.
7. **Outlier treatment:** Tukey `1.5 × IQR` fences flag extreme `price_per_sqm` and `price_pln` observations without silently deleting genuine luxury apartments or compact studios. Sensitivity checks compare statistics with and without flagged outliers.

## 2. Statistical Analysis (`notebooks/03_statistical_analysis.ipynb`)

- **Sample vs population:** Online listings are treated as a non-random **sample** of Kraków asking offers (`ddof=1` for sample variance/SD), not a census of all residential property or closed deed prices.
- **Distribution diagnostics:** Skewness, kurtosis, Shapiro-Wilk / D'Agostino-Pearson tests, Q-Q plots, and Levene's test for equal variance inform test selection. Because real estate prices are right-skewed and heteroscedastic, non-parametric tests (Mann-Whitney U, Kruskal-Wallis H, Spearman ρ) and Welch's unequal-variance tests (Welch t-test, Welch ANOVA) are prioritized alongside classical parametric references.
- **Confidence intervals:** 95% percentile bootstrap intervals (2,000 resamples) for medians; normal/t intervals for means.
- **Effect sizes & practical significance:** Cohen's *d* (group means), Cliff's *delta* (rank dominance), and `η²` / `ε²` (multi-group variance/rank share) accompany every p-value, distinguishing tiny-effect statistical significance at large `n` from economically meaningful differences.
- **Observational caveat:** Unadjusted comparisons and controlled OLS regressions (HC3 robust standard errors) describe statistical associations, **not** causal price premiums.

## 3. SQL Analytics (`sql/`, `src/sql_runner.py`)

DuckDB executes 8 modular SQL scripts (24 named queries) directly over processed CSVs in memory, exporting reproducible CSV tables to `reports/sql_outputs/`.

## 4. Predictive Modeling & Validation (`src/modeling.py`)

- **Target:** Asking total sale price (`price_pln`). Log-transformed target modeling (`log1p` / `expm1` via `TransformedTargetRegressor`) is tested directly against raw-target modeling.
- **Strict temporal holdout:** Unique non-relisted listings are split by `first_seen_month` at `2024-04`:
  - **Train:** Aug 2023 – Mar 2024 (`first_seen_month < '2024-04'`).
  - **Test:** Apr 2024 – Jun 2024 (`first_seen_month >= '2024-04'`).
  - Zero `listing_id` overlap and zero physical-property relist overlap between train and test.
- **Cross-validation & tuning:** 5-fold shuffled `KFold` strictly inside the training window for benchmarking and `RandomizedSearchCV` hyperparameter tuning.
- **Leakage prevention:** Predictor allow-list explicitly excludes `price_pln`, `price_per_sqm`, `price_segment`, IQR flags, `listing_id`, `snapshot_month`, and all listing-history fields (`first_price_pln`, `price_change_*`, `months_observed`, etc.).
- **Leakage demonstration:** A separate diagnostic compares naive panel random split vs unique-listing random split vs strict temporal split to quantify how reposting across months inflates apparent accuracy.
- **Explainability:** Held-out permutation importance (in PLN RMSE) and SHAP values (`TreeExplainer`) interpret feature associations; error breakdowns evaluate reliability across districts, area bands, building types, and price tiers.
