"""Central paths, constants, and styling configuration."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

RAW_SALE_CSV = RAW_DIR / "krakow_apartments_sale_raw.csv"
RAW_RENT_CSV = RAW_DIR / "krakow_apartments_rent_raw.csv"
DISTRICTS_GEOJSON = RAW_DIR / "krakow_districts.geojson"

SALE_PANEL_CSV = PROCESSED_DIR / "krakow_sale_panel.csv"
SALE_UNIQUE_CSV = PROCESSED_DIR / "krakow_sale_unique.csv"
RENT_PANEL_CSV = PROCESSED_DIR / "krakow_rent_panel.csv"
RENT_UNIQUE_CSV = PROCESSED_DIR / "krakow_rent_unique.csv"
DATA_QUALITY_LOG_CSV = PROCESSED_DIR / "data_quality_log.csv"

SQL_DIR = PROJECT_ROOT / "sql"
REPORTS_DIR = PROJECT_ROOT / "reports"
SQL_OUTPUTS_DIR = REPORTS_DIR / "sql_outputs"
VISUALS_DIR = PROJECT_ROOT / "visuals"
DOCS_DIR = PROJECT_ROOT / "docs"

RANDOM_STATE = 42

# Consistent, colorblind-friendly palette
PALETTE = {
    "navy": "#1B365D",
    "teal": "#008080",
    "slate": "#5B7083",
    "amber": "#D97706",
    "coral": "#C2410C",
    "sage": "#2E7D32",
    "light_gray": "#E5E7EB",
    "mid_gray": "#9CA3AF",
    "bg": "#FFFFFF",
    "grid": "#ECEFF1",
}

DISTRICT_ZONES = {
    "Stare Miasto": "Central Core",
    "Grzegórzki": "Central Core",
    "Zwierzyniec": "Inner West",
    "Krowodrza": "Inner West",
    "Bronowice": "Inner West",
    "Dębniki": "South & Vistula",
    "Podgórze": "South & Vistula",
    "Łagiewniki-Borek Fałęcki": "South & Vistula",
    "Podgórze Duchackie": "Outer South",
    "Swoszowice": "Outer South",
    "Bieżanów-Prokocim": "Outer South",
    "Prądnik Biały": "North",
    "Prądnik Czerwony": "North",
    "Czyżyny": "East & Nowa Huta",
    "Mistrzejowice": "East & Nowa Huta",
    "Bieńczyce": "East & Nowa Huta",
    "Wzgórza Krzesławickie": "East & Nowa Huta",
    "Nowa Huta": "East & Nowa Huta",
}

# Temporal split boundary for ML (train on earlier listings, evaluate on later unseen listings)
TEMPORAL_CUTOFF_MONTH = "2024-04"
