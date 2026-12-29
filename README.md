# Real Estate Pricing — Advanced Data Analysis (Kraków, Poland)

End-to-end residential real estate analytics project examining apartment sale prices, price per square meter, district-level premiums, affordability, rental yields, statistical group differences, and temporally validated price prediction across Kraków's 18 administrative districts (August 2023 – June 2024).

Transformed and independently rebuilt from the MIT-licensed [cracow-real-estate-pricing](https://github.com/shsarv/Data-Analytics-Projects-in-python/tree/main/cracow-real-estate-pricing) reference project. Every data-cleaning issue, leakage bug, and deprecated API found in the original notebooks is documented in [docs/original_project_audit.md](docs/original_project_audit.md).

## Business Objective

Answer practical questions for buyers, investors, sellers, and valuation teams:
- Which Kraków districts carry the highest price premiums and which remain relatively affordable?
- How do unit prices vary with apartment size, room count, building type, construction era, and amenities?
- Which districts balance entry price and gross rental yield most attractively?
- How accurately can apartment asking prices be predicted out of time, and how badly does multi-month listing leakage distort validation?

## Dataset

The original reference repository does not include `../flats-data/raw_data.csv` or document its license. This project therefore uses a verified, openly licensed public Kraków dataset rather than fabricating or silently substituting data:

- **Sale & rent listings:** Kraków extract (`city == 'krakow'`) from [Apartment Prices in Poland (Kaggle, Version 9)](https://www.kaggle.com/datasets/krzysztofjamroz/apartment-prices-in-poland) by Krzysztof Jamroz — **Apache License 2.0**.
  - Sale panel: **29,026** raw listing-month rows across **11 snapshots** (`2023-08` to `2024-06`).
  - Rent panel: **12,661** raw listing-month rows across **8 snapshots** (`2023-11` to `2024-06`).
  - After deduplicating same-month physical reposts (547 sale, 127 rent), removing 6 out-of-bounds sale rows, and flagging 1,615 cross-month physical relists, cross-sectional analysis and modeling use **12,348 distinct physical sale properties** and **6,751 distinct physical rent offers**.
- **District boundaries:** Official 18 Kraków administrative districts (*dzielnice*, `admin_level=9`) retrieved from OpenStreetMap via Overpass API — **ODbL 1.0** (`© OpenStreetMap contributors`).

Original columns absent from the adopted source (`Seller`, `Garden`, `Terrace`, `Bathrooms`) are explicitly noted and not fabricated. See [DATA_LICENSE.md](DATA_LICENSE.md) for full attribution, SHA-256 checksums, and upstream caveats.

## Tools & Technologies

- **Data & SQL:** Python 3.12, Pandas 3.1, NumPy 2.6, DuckDB 2.0, Shapely 2.2
- **Statistics:** SciPy 1.18, Statsmodels 0.15 (Welch tests, Kruskal-Wallis, Tukey HSD, bootstrap CIs, HC3 OLS, VIF)
- **Visualization:** Matplotlib 3.11, Seaborn 0.13, Plotly 7.3 (interactive choropleth + Kaleido PNG export)
- **Modeling & Explainability:** Scikit-learn 1.10 (`Pipeline`, `ColumnTransformer`, `TransformedTargetRegressor`, `RandomizedSearchCV`), SHAP 0.54 (`TreeExplainer` with verified additivity)
- **Testing & Reproducibility:** Pytest 9.2, Jupyter / `nbconvert`

## Analysis

Six sequential, self-contained notebooks cover the full workflow:

1. [`01_data_quality_and_cleaning.ipynb`](notebooks/01_data_quality_and_cleaning.ipynb) — Raw schema audit, missingness profiling, repost/relist detection, domain validity rules, OSM point-in-polygon district assignment (99.98% sale, 100% rent), and Tukey IQR outlier flagging.
2. [`02_exploratory_data_analysis.ipynb`](notebooks/02_exploratory_data_analysis.ipynb) — Price and unit-price distributions, size/room curves, district rankings and dispersion, interactive choropleth map, building type/era/ownership, amenity comparisons, monthly trends, Spearman correlation, and VIF multicollinearity.
3. [`03_statistical_analysis.ipynb`](notebooks/03_statistical_analysis.ipynb) — Sample vs population stats (`ddof=1`), covariance, Pearson/Spearman 95% CIs, Q-Q & normality checks, 2,000-resample bootstrap district median CIs, Welch/Mann-Whitney tests with Holm correction and effect sizes (Cohen's *d*, Cliff's *δ*), Welch ANOVA / Kruskal-Wallis / Tukey HSD, and HC3 OLS confounding check.
4. [`04_sql_analytics.ipynb`](notebooks/04_sql_analytics.ipynb) — Runs 8 DuckDB SQL scripts (24 named queries) covering data quality, KPIs, district premiums, building typology, amenities, monthly dynamics, price revisions, affordability segments, rental yields, and construction era.
5. [`05_feature_engineering_and_modeling.ipynb`](notebooks/05_feature_engineering_and_modeling.ipynb) — Leak-free feature engineering and `ColumnTransformer` pipelines, strict temporal split (`2023-08`–`2024-03` train, `n = 9,156`; `2024-04`–`2024-06` test, `n = 3,192`), 5-fold CV benchmarking across 9 base models + tuned Ridge/Lasso/HistGBR + Voting Ensemble, leakage experiment, residual diagnostics, permutation importance, and verified SHAP analysis.
6. [`06_business_insights.ipynb`](notebooks/06_business_insights.ipynb) — Executive scorecard, district price-vs-yield positioning quadrant, evidence-backed recommendations, and limitations.

## Key Findings

### Market Snapshot & District Differences
- **Citywide asking prices** (12,348 unique physical sale units): median **744,000 PLN** (mean **838,137 PLN**), median **14,998 PLN/m²** (area-weighted mean **15,400 PLN/m²**, simple mean **15,615 PLN/m²**), median area **50.0 m²**.
- **Top price/m² districts:** Stare Miasto (**18,941 PLN/m²**, +26.3% vs city median), Grzegórzki (**18,750**, +25.0%), and Zwierzyniec (**17,247**, +15.0%; highest total median price at **1,100,000 PLN** due to larger units).
- **Most affordable districts:** Nowa Huta (**12,930 PLN/m²**, −13.8%), Wzgórza Krzesławickie (**13,091**, −12.7%), and Bieżanów-Prokocim (**13,279**, −11.5%).
- **Highest within-district dispersion (CV%):** Stare Miasto (**23.9%**), Grzegórzki (**23.4%**), and Podgórze (**23.1%**); lowest in Bieńczyce (**16.6%**) and Podgórze Duchackie (**16.8%**).

### Temporal Surge, Price Revisions & Rental Yield
- **10-month surge:** Median sale asking price/m² jumped **+25.55%** (`13,004 → 16,326 PLN/m²`, Aug 2023 – Jun 2024), accelerating in late 2023 before plateauing in Apr–Jun 2024. Median rent rose **+4.39%** (`62.86 → 65.62 PLN/m²/mo`, Nov 2023 – Jun 2024).
- **Asking-price revisions:** Units active **4–6 months** cut asking prices **25.9%** of the time (vs 16.9% for 2–3 months), whereas the small tail of higher-priced units lingering **7+ months** (3.5% of inventory) raised asking prices **31.7%** of the time during the rising market.
- **Estimated gross rental yield** (Nov 2023 – Jun 2024 overlap): highest in Bieńczyce (**5.14%**), Podgórze (**5.13%**), and Łagiewniki-Borek Fałęcki (**5.11%**); compressed in Stare Miasto (**4.13%**), Zwierzyniec (**4.17%**), and Wzgórza Krzesławickie (**4.22%**).

### Statistical & Confounding Insights
- Central Core vs East & Nowa Huta unit prices differ by **+5,280 PLN/m²** (Cliff's δ = **0.68**, large effect, Holm *p* < 0.001). Construction era (`2016–2024` vs `1971–1990`: **+3,180 PLN/m²**, δ = **0.57**, large) and building type (*apartment building* 17,782 vs *tenement* 17,000 vs *block of flats* 14,187 PLN/m²) show strong differences.
- **Unadjusted vs HC3-controlled OLS** reveals major confounding:
  - *Balcony* flips from **−1.1%** unadjusted to **+4.0%** controlled (95% CI `[+3.2%, +4.8%]`, *p* < 0.001).
  - *Elevator* shrinks from **+13.5%** unadjusted to **+4.3%** controlled.
  - *Storage room* narrows from **−11.1%** unadjusted to **−2.0%** controlled.
  - *Security* drops from **+3.5%** to **+0.3%** (*p* = 0.67, not significant).
  - *Parking* moves from **+1.0%** to **−1.0%** controlled (parking spaces are often priced separately in new developments).
- Compact flats (`<40 m²`) carry a median **16,633 PLN/m²** vs **13,989 PLN/m²** for `60–84 m²` units.

### Predictive Modeling (Strict Temporal Holdout: Apr–Jun 2024)

| Model | 5-Fold CV RMSE (PLN) | Test RMSE (PLN) | MAE (PLN) | MedAE (PLN) | R² | MAPE (%) | Mean Bias (PLN) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **HistGBR (tuned, raw)** | 137,846 | **170,050** | **112,136** | **74,478** | **0.810** | 11.68% | −87,110 |
| HistGradientBoosting (default, raw) | 141,131 | 170,445 | 113,270 | 77,330 | 0.809 | 11.77% | −91,337 |
| Voting Ensemble (HGB+RF+GBR)* | **136,267** | 173,202 | 112,816 | 74,525 | 0.803 | **11.66%** | −92,802 |
| Gradient Boosting | 147,572 | 176,053 | 116,334 | 77,731 | 0.796 | 11.96% | −94,519 |
| HistGBR (tuned, log-target) | 138,518 | 180,235 | 117,859 | 77,196 | 0.787 | 12.25% | −97,538 |
| Random Forest | 146,566 | 180,466 | 116,148 | 75,182 | 0.786 | 11.86% | −89,841 |
| Ridge (tuned, log-target) | 170,125 | 202,032 | 133,636 | 91,088 | 0.732 | 13.50% | −113,452 |
| Lasso (tuned, log-target) | 170,459 | 202,235 | 133,463 | 90,133 | 0.731 | 13.46% | −113,518 |
| Dummy (Median baseline) | 376,826 | 416,420 | 250,330 | 142,000 | −0.139 | 24.03% | −145,400 |

*\*Selected as best by training-window 5-fold CV RMSE. Full 14-model comparison is in [reports/model_comparison.csv](reports/model_comparison.csv).*

**Why split design matters** (same untuned `HistGradientBoosting` log-target pipeline):

| Split Strategy | ID Overlap | RMSE (PLN) | R² | MAPE (%) | Mean Bias (PLN) |
|---|---:|---:|---:|---:|---:|
| Naive panel random (**leakage**) | 3,440 | 114,626 | 0.919 | 8.45% | −10,820 |
| Unique 2024 Q1/Q2 random (stable regime) | 0 | 117,881 | 0.896 | 8.36% | −2,981 |
| Unique physical random (mixed months) | 0 | 144,394 | 0.833 | 11.18% | −6,402 |
| Strict temporal (`2023-08..03 → 2024-04..06`) | 0 | 179,502 | 0.788 | 12.30% | −101,004 |

- **Primary drivers:** Permutation importance on held-out listings is led by `square_meters` (+244k PLN RMSE), `district` (+28k), `centre_distance_km` (+28k), and `build_year` (+21k). Verified exact SHAP `TreeExplainer` on `GradientBoostingRegressor` (additivity error `3.73e-09 PLN`) confirms floor area, rooms, centre distance, building age, and coordinates dominate predictions.
- **Note on SHAP:** `shap 0.54.1` `TreeExplainer` mis-indexed native categorical splits on `HistGradientBoostingRegressor` (additivity error >1.6M PLN), so SHAP is computed and asserted on `GradientBoostingRegressor` with one-hot encoding instead.
- **Limitations:** Online asking prices differ from closed deed prices; interior finish condition is missing for ~70% of listings; unobserved HOA fees and micro-location drive residual error; the +25% surge introduces downward bias on forward-shifted holdouts unless recalibrated with a live market index; all associations are observational, not causal.

## Visualizations

![Kraków District Choropleth](visuals/02_krakow_district_choropleth.png)

![District Price per m² Ranking](visuals/02_district_psqm_ranking.png)

![Monthly Sale and Rent Price Trends](visuals/02_monthly_price_trends.png)

![District Price Premium vs Gross Rental Yield](visuals/04_district_premium_and_yield.png)

![SHAP Feature Contributions](visuals/05_shap_summary.png)

![District Price vs Yield Quadrant](visuals/06_district_price_yield_quadrant.png)

Additional figures — including an interactive Plotly map ([`visuals/02_krakow_district_map.html`](visuals/02_krakow_district_map.html)), missing-value audit, spatial join verification, correlation/scatter plots, normality Q-Q plots, bootstrap district CIs, model comparison, residuals, and permutation importance — live under [`visuals/`](visuals/).

## Project Structure

```text
project-real-estate-pricing-advanced-data-analysis/
├── data/
│   ├── raw/                 # Immutable Kraków sale/rent extracts & OSM 18-district GeoJSON
│   └── processed/           # Cleaned panel/unique CSVs and data quality audit log
├── notebooks/               # 6 executed end-to-end analytical notebooks
├── sql/                     # 8 DuckDB SQL scripts (24 named queries)
├── src/                     # Config, data pipeline, SQL runner, modeling, plotting helpers
├── reports/                 # Exported CSV summaries + sql_outputs/
├── visuals/                 # Publication-ready PNG figures & interactive HTML map
├── docs/                    # Original audit, methodology, data dictionary, KPI/DAX reference
├── tests/                   # Essential pytest data, SQL, and leakage checks
├── requirements.txt
├── DATA_LICENSE.md
├── LICENSE
└── README.md
```

## Getting Started

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 1. Regenerate processed datasets from immutable data/raw/
python -m src.data_pipeline

# 2. Execute all DuckDB SQL scripts and export reports/sql_outputs/
python -m src.sql_runner

# 3. Run validation tests
python -m pytest -v

# 4. Execute all notebooks end-to-end (optional — outputs are already saved)
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```

## Documentation

- [DATA_LICENSE.md](DATA_LICENSE.md) — Dataset sources, Apache 2.0 / ODbL 1.0 licensing, checksums, and attribution
- [docs/original_project_audit.md](docs/original_project_audit.md) — Cell-by-cell audit of the original reference notebooks and fixes applied
- [docs/methodology.md](docs/methodology.md) — Cleaning rules, spatial join, statistical assumptions, and temporal ML validation
- [docs/data_dictionary.md](docs/data_dictionary.md) — Raw and derived column definitions with units
- [docs/kpi_and_dax_reference.md](docs/kpi_and_dax_reference.md) — Real estate KPI formulas and concise Power BI DAX reference measures

Original code, SQL scripts, notebooks, tests, and documentation are licensed under the [MIT License](LICENSE). Third-party datasets in `data/raw/` and OSM-derived district fields in `data/processed/` remain governed by Apache 2.0 and ODbL 1.0 (see [DATA_LICENSE.md](DATA_LICENSE.md)).
