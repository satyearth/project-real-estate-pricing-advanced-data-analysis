# Data Sources, Licensing, and Attribution

## 1. Status of the Original Reference Dataset

The original reference project ([shsarv/Data-Analytics-Projects-in-python/cracow-real-estate-pricing](https://github.com/shsarv/Data-Analytics-Projects-in-python/tree/main/cracow-real-estate-pricing), MIT License, Copyright (c) 2020 Sarvesh Kumar Sharma) loads `../flats-data/raw_data.csv` and `../flats-data/cleaned_data.csv`. Neither file is included in that repository, and the original source website, collection dates, and redistribution license are not documented.

Accordingly, this project adopts a publicly available, openly licensed Kraków residential real estate dataset rather than fabricating or silently substituting data. Schema differences relative to the original project are documented in [original_project_audit.md](docs/original_project_audit.md).

## 2. Adopted Datasets Included in This Repository

### A. Apartment Prices in Poland — Kraków Extract (Sale & Rent)

- **Source:** [Kaggle — Apartment Prices in Poland](https://www.kaggle.com/datasets/krzysztofjamroz/apartment-prices-in-poland)
- **Author:** Krzysztof Jamroz
- **Version / Updated:** Version 9 (2024-06-06)
- **Listed License (verified via Kaggle API metadata):** Apache License 2.0
- **Redistribution:** Permitted under Apache License 2.0 with attribution and license notice.
- **Files included in `data/raw/`:**
  - `krakow_apartments_sale_raw.csv`: 29,026 Kraków sale listing-month records (`city == 'krakow'`), extracted verbatim from `apartments_pl_2023_08.csv` through `apartments_pl_2024_06.csv` (11 monthly snapshots) with two provenance columns (`snapshot_month`, `source_file`) prepended.
  - `krakow_apartments_rent_raw.csv`: 12,661 Kraków rent listing-month records (`city == 'krakow'`), extracted verbatim from `apartments_rent_pl_2023_11.csv` through `apartments_rent_pl_2024_06.csv` (8 monthly snapshots) with `snapshot_month` and `source_file` prepended.
- **Source ZIP SHA-256 (prefix):** `dedfabaa99c45469`
- **Extracted CSV SHA-256 (prefixes):**
  - `krakow_apartments_sale_raw.csv`: `81ea2bded75cea0f`
  - `krakow_apartments_rent_raw.csv`: `3f10d34cc019731d`
- **Upstream notes and limitations:** The dataset creator states that offers were gathered monthly from local Polish real estate websites and enriched with OpenStreetMap (OSM) point-of-interest distances. No personal names, phone numbers, emails, listing URLs, or free-text descriptions are included. Any downstream commercial reuse should independently review upstream portal terms and OSM ODbL obligations.

### B. Kraków Administrative District Boundaries (18 *Dzielnice*)

- **Source:** OpenStreetMap `admin_level=9` boundary relations for Kraków, Poland, fetched via Overpass API (`https://overpass.private.coffee/api/interpreter`).
- **Attribution:** © OpenStreetMap contributors
- **License:** Open Data Commons Open Database License (ODbL) 1.0 ([https://opendatacommons.org/licenses/odbl/](https://opendatacommons.org/licenses/odbl/))
- **File included in `data/raw/`:** `krakow_districts.geojson` (18 polygons: Dzielnica I Stare Miasto through Dzielnica XVIII Nowa Huta, with OSM relation IDs and Wikidata IDs preserved).
- **Derivative data (`data/processed/`):** Processed CSV files enriched with district assignments represent a derived database under ODbL 1.0 for the OSM-derived boundary fields (`district`, `district_number`, `district_roman`, `district_ascii`, `district_zone`).

## 3. Repository Code License

Original Python code, SQL scripts, notebooks, tests, and documentation in this repository are released under the [MIT License](LICENSE). That license does not override the Apache 2.0 or ODbL 1.0 terms governing the datasets above.
