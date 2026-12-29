"""Essential data-validation tests for raw and processed Kraków datasets."""

import json
import pandas as pd

from src.config import (
    DATA_QUALITY_LOG_CSV,
    DISTRICTS_GEOJSON,
    RAW_RENT_CSV,
    RAW_SALE_CSV,
    RENT_PANEL_CSV,
    RENT_UNIQUE_CSV,
    SALE_PANEL_CSV,
    SALE_UNIQUE_CSV,
)


def test_raw_files_exist_and_unmodified_schema():
    assert RAW_SALE_CSV.exists()
    assert RAW_RENT_CSV.exists()
    assert DISTRICTS_GEOJSON.exists()

    sale_raw = pd.read_csv(RAW_SALE_CSV, nrows=50)
    assert {"snapshot_month", "source_file", "id", "city", "price", "squareMeters", "latitude", "longitude"}.issubset(
        sale_raw.columns
    )
    geo = json.loads(DISTRICTS_GEOJSON.read_text(encoding="utf-8"))
    assert len(geo["features"]) == 18


def test_processed_sale_integrity():
    panel = pd.read_csv(SALE_PANEL_CSV)
    unique = pd.read_csv(SALE_UNIQUE_CSV)

    assert len(panel) > 20000
    assert len(unique) == panel["listing_id"].nunique()
    assert unique["listing_id"].is_unique
    assert not panel.duplicated(subset=["listing_id", "snapshot_month"]).any()

    # Domain bounds
    assert (unique["price_pln"] > 0).all()
    assert (unique["square_meters"] > 0).all()
    assert (unique["rooms"] >= 1).all()
    assert (unique["price_per_sqm"] > 0).all()
    assert unique["district"].notna().all()
    assert unique["district"].nunique() == 18

    valid_floor = unique["floor"].notna() & unique["floor_count"].notna()
    assert (unique.loc[valid_floor, "floor"] <= unique.loc[valid_floor, "floor_count"]).all()

    # Exact formula check for price_per_sqm
    diff = (unique["price_per_sqm"] - (unique["price_pln"] / unique["square_meters"])).abs()
    assert (diff <= 0.05).all()

    # True amenity count must stay within [0, 5]
    assert unique["amenity_count_known"].between(0, 5).all()


def test_processed_rent_integrity_and_quality_log():
    rent_panel = pd.read_csv(RENT_PANEL_CSV)
    rent_unique = pd.read_csv(RENT_UNIQUE_CSV)
    qlog = pd.read_csv(DATA_QUALITY_LOG_CSV)

    assert len(rent_panel) > 10000
    assert len(rent_unique) == rent_panel["listing_id"].nunique()
    assert rent_unique["district"].nunique() == 18
    assert (rent_unique["price_pln"] > 0).all()
    assert set(qlog["market"].unique()) == {"sale", "rent"}
    assert (qlog["rows_after"] <= qlog["rows_before"]).all()
