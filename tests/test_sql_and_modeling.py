"""Verification tests for DuckDB SQL scripts and leak-free modeling utilities."""

import numpy as np
import pandas as pd

from src.config import SALE_UNIQUE_CSV
from src.modeling import (
    KrakowFeatureEngineer,
    build_feature_matrix,
    evaluate_predictions,
    temporal_train_test_split,
)
from src.sql_runner import run_all_sql


def test_all_sql_scripts_execute_non_empty():
    results = run_all_sql(export_csv=False)
    assert len(results) >= 18
    for name, df in results.items():
        assert not df.empty, f"SQL query {name} returned empty DataFrame"


def test_temporal_split_zero_leakage():
    su = pd.read_csv(SALE_UNIQUE_CSV)
    train_df, test_df = temporal_train_test_split(su, cutoff_month="2024-04", drop_physical_relists=True)

    assert len(train_df) > 0 and len(test_df) > 0
    assert set(train_df["listing_id"]).isdisjoint(set(test_df["listing_id"]))
    assert train_df["first_seen_month"].max() < "2024-04"
    assert test_df["first_seen_month"].min() >= "2024-04"

    X_train = build_feature_matrix(train_df)
    forbidden = {
        "price_pln", "price_per_sqm", "listing_id", "price_segment",
        "is_iqr_outlier_price_sqm", "is_iqr_outlier_price",
        "first_price_pln", "latest_price_pln", "price_change_pln",
        "price_change_pct", "months_observed", "had_price_drop",
    }
    assert forbidden.isdisjoint(set(X_train.columns))


def test_feature_engineer_and_metrics_consistency():
    su = pd.read_csv(SALE_UNIQUE_CSV).head(20)
    X = build_feature_matrix(su)
    fe = KrakowFeatureEngineer()
    Xt_batch = fe.fit_transform(X)
    Xt_single = fe.transform(X.iloc[[0]])

    # Single-row inference must match batch transformation identically (fixes original get_pred bug)
    pd.testing.assert_series_equal(Xt_batch.iloc[0], Xt_single.iloc[0], check_names=False)
    assert np.isclose(Xt_batch.loc[0, "area_per_room"], su.loc[0, "square_meters"] / su.loc[0, "rooms"])
    assert Xt_batch["amenity_count_feat"].between(0, 5).all()

    y_true = np.array([500_000.0, 800_000.0, 1_000_000.0])
    y_pred = np.array([520_000.0, 780_000.0, 1_000_000.0])
    m = evaluate_predictions(y_true, y_pred)
    assert np.isclose(m["RMSE"], np.sqrt((20_000**2 + 20_000**2) / 3))
    assert np.isclose(m["MAE"], 40_000 / 3)
    assert 0.99 < m["R2"] < 1.0
