# Audit of the Original Cracow Real Estate Pricing Project

This document summarizes a cell-by-cell audit of the three notebooks and README in [`shsarv/Data-Analytics-Projects-in-python/cracow-real-estate-pricing`](https://github.com/shsarv/Data-Analytics-Projects-in-python/tree/main/cracow-real-estate-pricing) (MIT License, Copyright (c) 2020 Sarvesh Kumar Sharma) and explains how each issue is addressed in this repository.

## 1. Dataset Availability & Reproducibility

| Issue | Original Location | Finding | Resolution in This Project |
|---|---|---|---|
| Missing dataset | `00_Data_Wrangling.ipynb` (cell 10), `01_Exploratory_Analysis.ipynb` (cell 6), `02_Model.ipynb` (cell 6) | Reads `../flats-data/raw_data.csv` and `../flats-data/cleaned_data.csv`; saves models to `../flats-model/`. None of those directories or files exist in the repository, and no dataset source or license is documented. | Adopted public Apache 2.0 Kraków dataset (*Apartment Prices in Poland*, Aug 2023–Jun 2024) + OSM ODbL district polygons; stored verbatim in `data/raw/` with documented provenance in [DATA_LICENSE.md](../DATA_LICENSE.md). |
| Schema differences | Original `raw_data.csv` (24 cols) | Original included `Seller`, `Garden`, `Terrace`, `Townhouse`, `Apartment`, `Land`, `Studio`, `Bathrooms`, `Title`, `Description`, `Link`. | These fields do not exist in the adopted dataset and are not fabricated. Instead, this project analyzes `building_type`, `ownership`, `building_material`, `condition`, `build_year`, `floor`/`floor_count`, `has_parking_space`, `has_balcony`, `has_elevator`, `has_security`, `has_storage_room`, 7 POI distances, `centre_distance_km`, `snapshot_month`, and Kraków rent listings. |
| Hardcoded paths & parallelism | `02_Model.ipynb` (cells 32, 33, 44, 79) | Hardcoded `n_jobs=8`, external relative paths (`../flats-model/`), and unused local portfolio copy path (`/home/dev/Github/...`). | Centralized paths in `src/config.py`; reproducible execution from repo root with `n_jobs=-1` or controlled worker count. |

## 2. Data Cleaning & Leakage Bugs

| Bug / Issue | Original Location | Impact | Resolution |
|---|---|---|---|
| Overwriting `Description` | `00_Data_Wrangling.ipynb` cell 40 | `data.loc[mask, ['Parking', 'Description']] = data.loc[mask, 'Description'].apply(extract_parking)` wrote the parking string into both columns, destroying `Description`. Also `extract_parking` did not lowercase input text and mapped unmentioned parking to `'no parking'`. | Preserved raw data unchanged; parsed boolean flags cleanly while keeping missing `has_elevator` explicitly `NA` rather than silently coercing to `False`. |
| Target & train/test leakage in `KNNImputer` | `00_Data_Wrangling.ipynb` cell 52 | Fit `KNNImputer(n_neighbors=5)` on the full dataset before splitting, with the target `Amount` included among the numeric columns and no feature scaling (so Euclidean distance was dominated by PLN price, ~10⁵, over rooms, 1–6). Also computed `mask` with invalid operator precedence (`== True | ...`) and never used it. | Zero global target-based imputation. Missing values are preserved in `data/processed/` and imputed strictly inside each model's `Pipeline` / `ColumnTransformer` (fit on training fold only), while `HistGradientBoostingRegressor` handles missing values natively. |
| Incomplete deduplication | `00_Data_Wrangling.ipynb` cell 16 & `02_Model.ipynb` cell 15 | Deduplicating only on `Title` missed identical flats re-listed under the same stats: rows 0 and 3 in `00_Data_Wrangling.ipynb` cell 60 are exact duplicates. `02_Model.ipynb` later dropped 594 duplicates (4,592 → 3,998, 12.9%), meaning `01_Exploratory_Analysis.ipynb` ran on duplicated listings. | Deduplicated exact `(listing_id, snapshot_month)` and same-month physical duplicates before EDA/SQL; flagged cross-month physical relists (`is_physical_relist`) and collapsed `listing_id` across 11 months into `krakow_sale_unique.csv` so train and test share zero listing IDs. |
| Sequential quantile trimming | `00_Data_Wrangling.ipynb` cell 46 | Filtered `Amount` to [2.5%, 97.5%], then computed `Area` [1%, 99%] quantiles on the already-trimmed frame without logging row counts lost at each step. | Avoided arbitrary silent trimming; applied explicit domain validity checks and flagged Tukey 1.5×IQR outliers (`is_iqr_outlier_price_sqm`, `is_iqr_outlier_price`) for sensitivity analysis, recording every step in `data/processed/data_quality_log.csv`. |

## 3. EDA, Feature Engineering, and Modeling Bugs

| Bug / Issue | Original Location | Impact | Resolution |
|---|---|---|---|
| Misleading markdown vs chart | `01_Exploratory_Analysis.ipynb` cells 11–12 | Text says "histograms for each of the numeric columns", code draws scatter plots. Uses unused `KNNImputer` import and reports means only (no medians, counts, price/m², or IQR). | Built focused distributions, box/violin plots, district rankings, price/m², amenity comparisons, and spatial maps with medians, counts, and dispersion. |
| Copy-paste ratio bug | `02_Model.ipynb` cell 12 | `data['Area to Bathrooms'] = round(data['Area'] / data['Rooms'], 2)` divides by `Rooms` instead of `Bathrooms`. | Centralized, unit-tested feature engineering in `src/modeling.py`. |
| Conflated `Bool Sum` | `02_Model.ipynb` cell 12 | Summed property-type/status flags (`New`, `Floor`, `Estate`, `Townhouse`, `Apartment`, `Land`, `Studio`) with amenities (`Garden`, `Balcony`, `Terrace`). | `amenity_count_known` counts strictly the 5 real amenity flags (`parking`, `balcony`, `elevator`, `security`, `storage_room`). |
| Train/inference feature skew | `02_Model.ipynb` cell 70 (`get_pred`) | Computed `area_to_rooms = area / total_rooms` at inference while training computed `Area / Rooms`; skipped rounding `log_area`. | Single shared transformer function used identically in CV, test evaluation, and prediction checks. |
| Buggy evaluation helper | `02_Model.ipynb` cells 47 & 61 | `get_scores(..., y_true, ...)` ignores `y_true` and references global `y_test`. Cell 61 assigns full `y` instead of `y_test`. | Pure metric function computing RMSE, MAE, R², MedAE, MAPE, and Log-RMSE strictly on passed arrays. |
| Nonsensical synthetic plots | `02_Model.ipynb` cells 74 & 76 | Held `townhouse=True` and `studio=True` simultaneously for 1–4 rooms and 30–115 m². | Replaced with actual-vs-predicted, residual diagnostics, permutation importance, and SHAP analysis on real held-out listings. |
| Placeholder README metrics | Original `README.md` | Model evaluation table printed `—` instead of the notebook's actual results (DMR RMSE 222,475.70; MLP 120,493.86; GBR 119,237.05; Voting 116,478.02). Also mislabeled `Bool Sum` as "data leakage" while overlooking the `KNNImputer` target leakage. | All reported numbers are exported directly to `reports/*.csv` from executed notebooks and verified. |

## 4. Deprecated / Removed APIs Replaced

- `from distutils.dir_util import copy_tree` — removed in Python 3.12 (dropped).
- `mean_squared_error(..., squared=False)` — removed in scikit-learn 1.6 (replaced with `root_mean_squared_error`).
- `GradientBoostingRegressor(max_features='auto')` — removed in scikit-learn 1.3 (replaced with valid `'sqrt'`, `0.5–1.0`, or `None`).
- `float(vote.predict(x))` on 1-element NumPy array — raises `TypeError` in NumPy 2.x (use `.item()` or index `[0]`).
- `VotingRegressor(estimators=[['mlp', ...]])` — replaced lists with tuples.
- `df.select_dtypes('object')` — updated to handle pandas 3.x string dtypes safely via explicit column lists.

## 5. Preserved Useful Ideas

- Multi-model benchmarking against a `DummyRegressor` baseline with `ColumnTransformer` + `OneHotEncoder(handle_unknown='ignore')` + `TransformedTargetRegressor`.
- Domain-motivated feature engineering (log area, area-per-room, amenity count).
- Kraków district-level pricing comparison contrasting central core districts (*Stare Miasto*, *Zwierzyniec*, *Grzegórzki*) with outer residential districts (*Nowa Huta*, *Bieżanów-Prokocim*, *Wzgórza Krzesławickie*, *Łagiewniki-Borek Fałęcki*).
- Reporting RMSE and MAE in native PLN units alongside log-scale error (`Log-RMSE`).
