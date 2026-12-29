# Data Dictionary

## 1. Raw Datasets (`data/raw/`)

Immutable extracts from [Kaggle — Apartment Prices in Poland (Version 9)](https://www.kaggle.com/datasets/krzysztofjamroz/apartment-prices-in-poland) (Apache 2.0, `city == 'krakow'` rows verbatim) plus OpenStreetMap district polygons (ODbL 1.0).

| Raw Column | Type | Unit / Values | Description |
|---|---|---|---|
| `snapshot_month` | string | `YYYY-MM` | Provenance column added during Kraków extraction (sale: `2023-08` to `2024-06`; rent: `2023-11` to `2024-06`) |
| `source_file` | string | filename | Original monthly CSV filename |
| `id` | string | hex hash | Listing identifier from source dataset |
| `city` | string | `krakow` | City name |
| `type` | string | `blockOfFlats`, `apartmentBuilding`, `tenement`, `NaN` | Building typology |
| `squareMeters` | float | m² | Usable floor area |
| `rooms` | float | count | Number of rooms |
| `floor` | float | level | Floor of the apartment (1-indexed in source) |
| `floorCount` | float | count | Total floors in building |
| `buildYear` | float | year | Year building was constructed |
| `latitude`, `longitude` | float | WGS84 degrees | Geographic coordinates |
| `centreDistance` | float | km | Distance to Kraków city centre |
| `poiCount` | float | count | Points of interest within 500 m (OSM) |
| `schoolDistance` .. `pharmacyDistance` | float | km | Distance to nearest school, clinic, post office, kindergarten, restaurant, college, pharmacy |
| `ownership` | string | `condominium`, `cooperative`, `udział` | Legal ownership form |
| `buildingMaterial` | string | `brick`, `concreteSlab`, `NaN` | Structural material |
| `condition` | string | `premium`, `low`, `NaN` | Listed finish/condition tier |
| `hasParkingSpace` .. `hasStorageRoom` | string | `yes`, `no`, `NaN` | Binary property/building amenity flags |
| `price` | float | PLN | Asking sale price (`sale`) or monthly asking rent (`rent`) |

## 2. Processed Tables (`data/processed/`)

- `krakow_sale_panel.csv` — Cleaned monthly sale listing observations (1 row per unique physical offer per month).
- `krakow_sale_unique.csv` — Listing-level table (1 row per `listing_id`, latest snapshot + listing market history + `is_physical_relist` flag).
- `krakow_rent_panel.csv` — Cleaned monthly rent listing observations.
- `krakow_rent_unique.csv` — Listing-level unique rent offers.
- `data_quality_log.csv` — Audit log of rows before/after every cleaning step.

### Key Derived & Enriched Columns

| Column | Table(s) | Formula / Source | Role |
|---|---|---|---|
| `listing_id` | all | Renamed from `id` | Unique listing identifier |
| `currency` | all | Constant `PLN` | Explicit currency unit |
| `district_number` | all | OSM polygon spatial join (`1`–`18`) | Official Kraków district index |
| `district_roman` | all | `I`–`XVIII` | Official Roman numeral district code |
| `district` | all | OSM `admin_level=9` | Official Polish district name |
| `district_ascii` | all | Transliterated `district` | ASCII-safe label |
| `district_zone` | all | Grouped mapping in `src/config.py` | 6 macro zones (`Central Core`, `Inner West`, `South & Vistula`, `North`, `Outer South`, `East & Nowa Huta`) |
| `district_match_method` | all | `within_polygon` / `nearest_border` | Spatial join quality indicator |
| `price_per_sqm` | all | `price_pln / square_meters` | Unit price (PLN/m² or PLN/m²/month for rent) — **excluded from ML predictors** |
| `area_per_room` | all | `square_meters / rooms` | Average floor space per room (m²) |
| `building_age` | all | `max(0, snapshot_year - build_year)` | Age of building at listing snapshot (years) |
| `build_era` | all | Binned `build_year` | `Pre-1945`, `1945-1970`, `1971-1990`, `1991-2005`, `2006-2015`, `2016-2024`, `Unknown` |
| `size_segment` | all | Binned `square_meters` | `Compact (<40 m²)`, `Standard (40-59 m²)`, `Large (60-84 m²)`, `XL (85+ m²)` |
| `relative_floor` | all | `floor / floor_count` | Vertical position within building `[0, 1]` |
| `is_ground_floor`, `is_top_floor` | all | `floor == 1`, `floor == floor_count` | Nullable booleans |
| `amenity_count_known` | all | Sum of 5 true amenity flags | Count in `[0, 5]` (missing `has_elevator` not coerced in raw flag column) |
| `is_iqr_outlier_price_sqm`, `is_iqr_outlier_price` | all | Tukey `1.5×IQR` fences on panel | Flagged and **retained** for sensitivity analysis |
| `first_seen_month`, `last_seen_month`, `months_observed` | unique | Aggregated from panel by `listing_id` | Listing persistence across monthly snapshots — **excluded from ML predictors** |
| `first_price_pln`, `latest_price_pln`, `price_change_pln`, `price_change_pct`, `had_price_drop`, `had_price_increase`, `n_distinct_prices` | unique | Aggregated from panel by `listing_id` | Asking-price revision tracking — **excluded from ML predictors** |
| `is_physical_relist` | unique | Duplicates on `(square_meters, rooms, floor, floor_count, build_year, latitude, longitude)` keeping earliest `first_seen_month` | Flags identical physical units re-posted under a new `listing_id` |
| `price_segment` | unique | `price_per_sqm` quartiles (`<=P25`, `P25–P75`, `>=P75`) | Descriptive affordability tier — **excluded from ML predictors** |
