"""Reproducible data cleaning, spatial enrichment, and validation pipeline.

Reads immutable raw datasets in `data/raw/`, assigns each listing to one of
Kraków's 18 official administrative districts (OSM admin_level=9 polygons),
validates data quality without target-leaking imputation, and writes clean
panel and unique-listing tables to `data/processed/`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from shapely.geometry import Point, shape
from shapely.prepared import prep
from shapely.validation import make_valid

from src.config import (
    DATA_QUALITY_LOG_CSV,
    DISTRICTS_GEOJSON,
    DISTRICT_ZONES,
    PROCESSED_DIR,
    RAW_RENT_CSV,
    RAW_SALE_CSV,
    RENT_PANEL_CSV,
    RENT_UNIQUE_CSV,
    SALE_PANEL_CSV,
    SALE_UNIQUE_CSV,
)

# Canonical snake_case rename map for raw Kaggle dataset columns
COLUMN_MAP = {
    "snapshot_month": "snapshot_month",
    "source_file": "source_file",
    "id": "listing_id",
    "city": "city",
    "type": "building_type",
    "squareMeters": "square_meters",
    "rooms": "rooms",
    "floor": "floor",
    "floorCount": "floor_count",
    "buildYear": "build_year",
    "latitude": "latitude",
    "longitude": "longitude",
    "centreDistance": "centre_distance_km",
    "poiCount": "poi_count_500m",
    "schoolDistance": "school_distance_km",
    "clinicDistance": "clinic_distance_km",
    "postOfficeDistance": "post_office_distance_km",
    "kindergartenDistance": "kindergarten_distance_km",
    "restaurantDistance": "restaurant_distance_km",
    "collegeDistance": "college_distance_km",
    "pharmacyDistance": "pharmacy_distance_km",
    "ownership": "ownership",
    "buildingMaterial": "building_material",
    "condition": "condition",
    "hasParkingSpace": "has_parking_space",
    "hasBalcony": "has_balcony",
    "hasElevator": "has_elevator",
    "hasSecurity": "has_security",
    "hasStorageRoom": "has_storage_room",
    "price": "price_pln",
}

AMENITY_COLS = [
    "has_parking_space",
    "has_balcony",
    "has_elevator",
    "has_security",
    "has_storage_room",
]

CORE_PHYSICAL_COLS = [
    "square_meters",
    "rooms",
    "floor",
    "floor_count",
    "build_year",
    "latitude",
    "longitude",
    "price_pln",
]

# Plausible Kraków geographic bounding box (with small tolerance)
KRAKOW_LAT_RANGE = (49.95, 50.16)
KRAKOW_LON_RANGE = (19.75, 20.25)

ASCII_MAP = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def normalize_district_ascii(name: str) -> str:
    """Return an ASCII-safe district label for environments or slugs."""
    return name.translate(ASCII_MAP) if isinstance(name, str) else name


def load_district_polygons(geojson_path: Path = DISTRICTS_GEOJSON) -> list[dict[str, Any]]:
    """Load and validate Kraków administrative district polygons."""
    raw = json.loads(geojson_path.read_text(encoding="utf-8"))
    polygons: list[dict[str, Any]] = []
    for feat in raw["features"]:
        geom = shape(feat["geometry"])
        if not geom.is_valid:
            geom = make_valid(geom)
        props = feat["properties"]
        polygons.append({
            "district_number": int(props["district_number"]),
            "district_roman": props["district_roman"],
            "district": props["district"],
            "district_ascii": props["district_ascii"],
            "geom": geom,
            "prepared": prep(geom),
        })
    return polygons


def assign_districts(df: pd.DataFrame, polygons: list[dict[str, Any]]) -> pd.DataFrame:
    """Assign each row to its official Kraków district via point-in-polygon.

    Points slightly outside all polygons (e.g., geocoding jitter on the city
    border) are marked with `district_match_method = 'nearest_border'` only if
    within ~0.005 deg (~500 m); otherwise `'outside_krakow'`.
    """
    lons = df["longitude"].to_numpy()
    lats = df["latitude"].to_numpy()
    n = len(df)

    d_num = np.full(n, np.nan)
    d_rom = [None] * n
    d_name = [None] * n
    d_ascii = [None] * n
    d_zone = [None] * n
    d_method = ["outside_krakow"] * n

    for i in range(n):
        lon, lat = lons[i], lats[i]
        if np.isnan(lon) or np.isnan(lat):
            d_method[i] = "missing_coords"
            continue
        pt = Point(float(lon), float(lat))
        matched = False
        for poly in polygons:
            if poly["prepared"].covers(pt):
                d_num[i] = poly["district_number"]
                d_rom[i] = poly["district_roman"]
                d_name[i] = poly["district"]
                d_ascii[i] = poly["district_ascii"]
                d_zone[i] = DISTRICT_ZONES.get(poly["district"], "Other")
                d_method[i] = "within_polygon"
                matched = True
                break
        if not matched:
            best_poly = min(polygons, key=lambda p: p["geom"].distance(pt))
            dist_deg = best_poly["geom"].distance(pt)
            if dist_deg <= 0.005:
                d_num[i] = best_poly["district_number"]
                d_rom[i] = best_poly["district_roman"]
                d_name[i] = best_poly["district"]
                d_ascii[i] = best_poly["district_ascii"]
                d_zone[i] = DISTRICT_ZONES.get(best_poly["district"], "Other")
                d_method[i] = "nearest_border"

    out = df.copy()
    out["district_number"] = pd.Series(d_num, index=out.index).astype("Int64")
    out["district_roman"] = d_rom
    out["district"] = d_name
    out["district_ascii"] = d_ascii
    out["district_zone"] = d_zone
    out["district_match_method"] = d_method
    return out


def _map_yes_no_bool(series: pd.Series) -> pd.Series:
    """Convert 'yes'/'no' strings to pandas nullable boolean without coercing NaN."""
    cleaned = series.astype("string").str.strip().str.lower()
    mapping = {"yes": True, "no": False, "true": True, "false": False}
    return cleaned.map(mapping).astype("boolean")


def _normalize_building_type(val: Any) -> str:
    if pd.isna(val):
        return "unknown"
    s = str(val).strip()
    mapping = {
        "blockOfFlats": "block_of_flats",
        "apartmentBuilding": "apartment_building",
        "tenement": "tenement",
    }
    return mapping.get(s, re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_"))


def _normalize_building_material(val: Any) -> str:
    if pd.isna(val):
        return "unknown"
    s = str(val).strip()
    mapping = {
        "brick": "brick",
        "concreteSlab": "concrete_slab",
    }
    return mapping.get(s, re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_"))


def _normalize_ownership(val: Any) -> str:
    if pd.isna(val):
        return "unknown"
    s = str(val).strip().lower()
    mapping = {
        "condominium": "condominium",
        "cooperative": "cooperative",
        "udział": "share_ownership",
        "udzial": "share_ownership",
    }
    return mapping.get(s, s)


def _normalize_condition(val: Any) -> str:
    if pd.isna(val):
        return "not_specified"
    s = str(val).strip().lower()
    if s in {"premium", "low"}:
        return s
    return "not_specified"


def _assign_build_era(year: pd.Series) -> pd.Series:
    bins = [-np.inf, 1944, 1970, 1990, 2005, 2015, 2030]
    labels = [
        "Pre-1945",
        "1945-1970",
        "1971-1990",
        "1991-2005",
        "2006-2015",
        "2016-2024",
    ]
    era = pd.cut(year, bins=bins, labels=labels).astype("string")
    return era.fillna("Unknown")


def _assign_size_segment(sqm: pd.Series) -> pd.Series:
    bins = [-np.inf, 40, 60, 85, np.inf]
    labels = ["Compact (<40 m²)", "Standard (40-59 m²)", "Large (60-84 m²)", "XL (85+ m²)"]
    return pd.cut(sqm, bins=bins, labels=labels, right=False).astype("string")


def _iqr_flags(series: pd.Series, factor: float = 1.5) -> tuple[pd.Series, float, float]:
    q1 = float(series.quantile(0.25))
    q3 = float(series.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - factor * iqr
    upper = q3 + factor * iqr
    return (series < lower) | (series > upper), lower, upper


def clean_dataset(
    raw_path: Path,
    market: str,
    polygons: list[dict[str, Any]],
) -> tuple[pd.DataFrame, pd.DataFrame, list[dict[str, Any]]]:
    """Clean one raw Kraków dataset (sale or rent) and return (panel, unique, logs)."""
    logs: list[dict[str, Any]] = []

    def record(step: str, rows_before: int, rows_after: int, rationale: str) -> None:
        logs.append({
            "market": market,
            "step": step,
            "rows_before": int(rows_before),
            "rows_after": int(rows_after),
            "rows_removed": int(rows_before - rows_after),
            "rationale": rationale,
        })

    df = pd.read_csv(raw_path, encoding="utf-8")
    n0 = len(df)
    record("01_load_raw", n0, n0, f"Loaded immutable raw file {raw_path.name}")

    # Rename columns cleanly
    df = df.rename(columns=COLUMN_MAP)
    df["market"] = market
    df["currency"] = "PLN"
    df["city"] = df["city"].astype("string").str.strip().str.lower()

    # Keep Kraków rows explicitly
    before = len(df)
    df = df[df["city"] == "krakow"].copy()
    record("02_city_filter", before, len(df), "Retain Kraków residential listings only")

    # Convert snapshot_month to sortable datetime helper & numeric year
    df["snapshot_date"] = pd.to_datetime(df["snapshot_month"] + "-01", format="%Y-%m-%d")
    df["snapshot_year"] = df["snapshot_date"].dt.year.astype("int64")

    # Enforce numeric types cleanly
    num_cols = [
        "square_meters", "rooms", "floor", "floor_count", "build_year",
        "latitude", "longitude", "centre_distance_km", "poi_count_500m",
        "school_distance_km", "clinic_distance_km", "post_office_distance_km",
        "kindergarten_distance_km", "restaurant_distance_km",
        "college_distance_km", "pharmacy_distance_km", "price_pln",
    ]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Normalize categoricals explicitly (preserving unknown as explicit label, no silent drop)
    df["building_type"] = df["building_type"].apply(_normalize_building_type).astype("string")
    df["building_material"] = df["building_material"].apply(_normalize_building_material).astype("string")
    df["ownership"] = df["ownership"].apply(_normalize_ownership).astype("string")
    df["condition"] = df["condition"].apply(_normalize_condition).astype("string")

    # Normalize yes/no flags to nullable boolean (preserving has_elevator NaN truthfully)
    for col in AMENITY_COLS:
        df[col] = _map_yes_no_bool(df[col])

    # Remove invalid domain records
    before = len(df)
    valid_mask = (
        df["price_pln"].notna() & (df["price_pln"] > 0)
        & df["square_meters"].notna() & (df["square_meters"] > 0)
        & df["rooms"].notna() & (df["rooms"] >= 1)
        & df["latitude"].between(*KRAKOW_LAT_RANGE)
        & df["longitude"].between(*KRAKOW_LON_RANGE)
        & (df["floor"].isna() | df["floor_count"].isna() | (df["floor"] <= df["floor_count"]))
        & (df["floor"].isna() | (df["floor"] >= 0))
        & (df["build_year"].isna() | df["build_year"].between(1800, 2026))
    )
    df = df[valid_mask].copy()
    record(
        "03_validity_rules",
        before,
        len(df),
        "Require positive price/area, rooms >= 1, Kraków bbox coords, floor <= floor_count, build_year in [1800, 2026]",
    )

    # Deduplicate same (listing_id, snapshot_month) if any
    before = len(df)
    df = df.sort_values(["snapshot_date", "listing_id"]).drop_duplicates(
        subset=["listing_id", "snapshot_month"], keep="last"
    )
    record(
        "04_dedup_id_month",
        before,
        len(df),
        "Ensure at most one row per (listing_id, snapshot_month)",
    )

    # Detect & remove exact physical re-listings within the same snapshot month
    # (same physical attributes, location, price, and month under different listing IDs)
    before = len(df)
    dup_phys_cols = ["snapshot_month"] + CORE_PHYSICAL_COLS
    df = df.sort_values(["snapshot_date", "listing_id"]).drop_duplicates(
        subset=dup_phys_cols, keep="first"
    )
    record(
        "05_dedup_same_month_physical",
        before,
        len(df),
        "Drop duplicate agency reposts sharing exact core attributes, coords, price, and snapshot month",
    )

    # Spatial join to Kraków's 18 official administrative districts
    before = len(df)
    df = assign_districts(df, polygons)
    outside_n = int((df["district_match_method"] == "outside_krakow").sum())
    border_n = int((df["district_match_method"] == "nearest_border").sum())
    df = df[df["district"].notna()].copy()
    record(
        "06_spatial_district_join",
        before,
        len(df),
        f"Point-in-polygon assignment to 18 OSM Kraków districts (nearest_border={border_n}, removed_outside={outside_n})",
    )

    # Derived analytical columns (safe, zero target leakage when features are selected carefully)
    df["price_per_sqm"] = (df["price_pln"] / df["square_meters"]).round(2)
    df["area_per_room"] = (df["square_meters"] / df["rooms"]).round(2)
    df["building_age"] = (df["snapshot_year"] - df["build_year"]).clip(lower=0)
    df["build_era"] = _assign_build_era(df["build_year"])
    df["size_segment"] = _assign_size_segment(df["square_meters"])

    # Floor ratios (guard against missing / zero floor_count)
    valid_fc = df["floor_count"].notna() & (df["floor_count"] > 0) & df["floor"].notna()
    df["relative_floor"] = np.where(valid_fc, (df["floor"] / df["floor_count"]).round(3), np.nan)
    df["is_ground_floor"] = (df["floor"] == 1).where(df["floor"].notna(), pd.NA).astype("boolean")
    df["is_top_floor"] = (df["floor"] == df["floor_count"]).where(valid_fc, pd.NA).astype("boolean")

    # Count only true amenities (exclude unknown elevator from being coerced to False silently)
    df["amenity_count_known"] = df[AMENITY_COLS].fillna(False).sum(axis=1).astype("int64")
    df["amenity_fields_reported"] = df[AMENITY_COLS].notna().sum(axis=1).astype("int64")

    # Flag IQR outliers on price_per_sqm and price_pln WITHOUT deleting valid luxury/compact homes
    iqr_psqm, low_psqm, high_psqm = _iqr_flags(df["price_per_sqm"], factor=1.5)
    iqr_price, low_price, high_price = _iqr_flags(df["price_pln"], factor=1.5)
    df["is_iqr_outlier_price_sqm"] = iqr_psqm
    df["is_iqr_outlier_price"] = iqr_price
    record(
        "07_flag_iqr_outliers",
        len(df),
        len(df),
        f"Flagged (kept) Tukey 1.5xIQR outliers: price/sqm [{low_psqm:,.0f}, {high_psqm:,.0f}] n={int(iqr_psqm.sum())}; "
        f"price [{low_price:,.0f}, {high_price:,.0f}] n={int(iqr_price.sum())}",
    )

    # Drop redundant internal helper column before saving
    panel_df = df.drop(columns=["snapshot_date"]).sort_values(
        ["snapshot_month", "listing_id"]
    ).reset_index(drop=True)

    # Build listing-level unique table (latest snapshot per listing_id + market history stats)
    # Important: history stats are descriptive/SQL columns and EXCLUDED from ML predictors!
    before_u = len(panel_df)
    hist = (
        panel_df.sort_values(["listing_id", "snapshot_month"])
        .groupby("listing_id", as_index=False)
        .agg(
            first_seen_month=("snapshot_month", "first"),
            last_seen_month=("snapshot_month", "last"),
            months_observed=("snapshot_month", "nunique"),
            first_price_pln=("price_pln", "first"),
            latest_price_pln=("price_pln", "last"),
            n_distinct_prices=("price_pln", "nunique"),
        )
    )
    hist["price_change_pln"] = (hist["latest_price_pln"] - hist["first_price_pln"]).round(2)
    hist["price_change_pct"] = (
        (hist["price_change_pln"] / hist["first_price_pln"]) * 100.0
    ).round(2)
    hist["had_price_drop"] = hist["price_change_pln"] < 0
    hist["had_price_increase"] = hist["price_change_pln"] > 0

    latest = (
        panel_df.sort_values(["listing_id", "snapshot_month"])
        .drop_duplicates(subset=["listing_id"], keep="last")
        .copy()
    )
    unique_df = latest.merge(hist, on="listing_id", how="left")

    # Cross-listing physical dedup flag (same physical flat re-listed with a NEW listing_id across months)
    phys_key_cols = ["square_meters", "rooms", "floor", "floor_count", "build_year", "latitude", "longitude"]
    unique_df = unique_df.sort_values(["first_seen_month", "listing_id"]).reset_index(drop=True)
    unique_df["is_physical_relist"] = unique_df.duplicated(subset=phys_key_cols, keep="first")

    # Descriptive affordability / price-tier segments based on price_per_sqm quartiles (NOT an ML feature)
    q25, q75 = unique_df["price_per_sqm"].quantile([0.25, 0.75])
    unique_df["price_segment"] = np.where(
        unique_df["price_per_sqm"] <= q25,
        "Affordable (<=P25)",
        np.where(unique_df["price_per_sqm"] >= q75, "Premium (>=P75)", "Mid-Market (P25-P75)"),
    )

    record(
        "08_build_unique_listings",
        before_u,
        len(unique_df),
        f"Collapsed panel to latest snapshot per listing_id; physical_relists_flagged={int(unique_df['is_physical_relist'].sum())}",
    )

    return panel_df, unique_df, logs


def run_pipeline(save: bool = True) -> dict[str, pd.DataFrame]:
    """Execute the full Kraków data preparation pipeline."""
    polygons = load_district_polygons(DISTRICTS_GEOJSON)
    sale_panel, sale_unique, sale_logs = clean_dataset(RAW_SALE_CSV, "sale", polygons)
    rent_panel, rent_unique, rent_logs = clean_dataset(RAW_RENT_CSV, "rent", polygons)
    quality_log = pd.DataFrame(sale_logs + rent_logs)

    if save:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        sale_panel.to_csv(SALE_PANEL_CSV, index=False, encoding="utf-8")
        sale_unique.to_csv(SALE_UNIQUE_CSV, index=False, encoding="utf-8")
        rent_panel.to_csv(RENT_PANEL_CSV, index=False, encoding="utf-8")
        rent_unique.to_csv(RENT_UNIQUE_CSV, index=False, encoding="utf-8")
        quality_log.to_csv(DATA_QUALITY_LOG_CSV, index=False, encoding="utf-8")

    return {
        "sale_panel": sale_panel,
        "sale_unique": sale_unique,
        "rent_panel": rent_panel,
        "rent_unique": rent_unique,
        "quality_log": quality_log,
    }


if __name__ == "__main__":
    outputs = run_pipeline(save=True)
    print("=== Data Quality Log ===")
    print(outputs["quality_log"].to_string(index=False))
    print("\n=== Sale Unique Districts ===")
    su = outputs["sale_unique"]
    print(
        su.groupby(["district_number", "district"])
        .agg(listings=("listing_id", "count"), median_price=("price_pln", "median"), median_psqm=("price_per_sqm", "median"))
        .round(0)
        .to_string()
    )
    print("\n=== Rent Unique Districts ===")
    ru = outputs["rent_unique"]
    print(
        ru.groupby(["district_number", "district"])
        .agg(listings=("listing_id", "count"), median_rent=("price_pln", "median"), median_rpsqm=("price_per_sqm", "median"))
        .round(1)
        .to_string()
    )
    print("\n=== First-seen month counts (sale_unique, excl physical relists) ===")
    print(su[~su["is_physical_relist"]]["first_seen_month"].value_counts().sort_index().to_string())
