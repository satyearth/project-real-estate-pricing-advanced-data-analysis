"""Leakage-free feature engineering, preprocessing, modeling, and evaluation utilities."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import (
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
    VotingRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Lasso, LinearRegression, Ridge
from sklearn.metrics import (
    mean_absolute_error,
    mean_absolute_percentage_error,
    median_absolute_error,
    r2_score,
    root_mean_squared_error,
)
from sklearn.model_selection import KFold, RandomizedSearchCV, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

from src.config import RANDOM_STATE, TEMPORAL_CUTOFF_MONTH

# Explicit predictor allow-list (excludes listing_id, price_pln, price_per_sqm,
# price_segment, IQR flags, snapshot_month, and ALL market-history fields to guarantee zero leakage)
RAW_NUMERIC_FEATURES = [
    "square_meters",
    "rooms",
    "floor",
    "floor_count",
    "build_year",
    "latitude",
    "longitude",
    "centre_distance_km",
    "poi_count_500m",
    "school_distance_km",
    "clinic_distance_km",
    "post_office_distance_km",
    "kindergarten_distance_km",
    "restaurant_distance_km",
    "college_distance_km",
    "pharmacy_distance_km",
]

RAW_CATEGORICAL_FEATURES = [
    "district",
    "building_type",
    "ownership",
    "building_material",
    "condition",
]

RAW_BINARY_FEATURES = [
    "has_parking_space",
    "has_balcony",
    "has_elevator",
    "has_security",
    "has_storage_room",
]

# Engineered numeric features produced deterministically row-by-row (no target or cross-row stats)
ENGINEERED_NUMERIC_FEATURES = [
    "log_square_meters",
    "area_per_room",
    "building_age_ref2024",
    "relative_floor",
    "is_ground_floor_num",
    "is_top_floor_num",
    "log_poi_count",
    "min_poi_distance_km",
    "mean_poi_distance_km",
    "amenity_count_feat",
    "has_parking_num",
    "has_balcony_num",
    "has_elevator_num",
    "has_security_num",
    "has_storage_num",
]

ALL_NUMERIC_MODEL_FEATURES = RAW_NUMERIC_FEATURES + ENGINEERED_NUMERIC_FEATURES
ALL_CATEGORICAL_MODEL_FEATURES = RAW_CATEGORICAL_FEATURES

POI_DISTANCE_COLS = [
    "school_distance_km",
    "clinic_distance_km",
    "post_office_distance_km",
    "kindergarten_distance_km",
    "restaurant_distance_km",
    "college_distance_km",
    "pharmacy_distance_km",
]


class KrakowFeatureEngineer(BaseEstimator, TransformerMixin):
    """Stateless row-wise feature engineering applied identically at fit and predict time.

    Avoids train/inference skew (a bug present in the original `get_pred` function)
    and uses zero target information or cross-row statistics.
    """

    def fit(self, X: pd.DataFrame, y: pd.Series | None = None) -> "KrakowFeatureEngineer":
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = X.copy()

        # Numeric coercions for safety
        for col in RAW_NUMERIC_FEATURES:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # Binary flags mapped cleanly to {0.0, 1.0, NaN}
        bool_map = {True: 1.0, False: 0.0, "True": 1.0, "False": 0.0, "yes": 1.0, "no": 0.0}
        def _to_num_flag(series: pd.Series) -> pd.Series:
            out = pd.Series(np.nan, index=series.index, dtype="float64")
            for idx_val, raw in bool_map.items():
                out = out.where(series != idx_val, raw)
            # Numeric 0/1 passthrough
            numeric = pd.to_numeric(series, errors="coerce")
            return out.fillna(numeric)

        df["has_parking_num"] = _to_num_flag(df["has_parking_space"])
        df["has_balcony_num"] = _to_num_flag(df["has_balcony"])
        df["has_elevator_num"] = _to_num_flag(df["has_elevator"])
        df["has_security_num"] = _to_num_flag(df["has_security"])
        df["has_storage_num"] = _to_num_flag(df["has_storage_room"])

        # True amenity count only (explicitly excluding building type/condition)
        amenity_num_cols = [
            "has_parking_num",
            "has_balcony_num",
            "has_elevator_num",
            "has_security_num",
            "has_storage_num",
        ]
        df["amenity_count_feat"] = df[amenity_num_cols].fillna(0.0).sum(axis=1)

        # Log area & room density (guard against non-positive values)
        sqm_pos = df["square_meters"].where(df["square_meters"] > 0, np.nan)
        rooms_pos = df["rooms"].where(df["rooms"] > 0, np.nan)
        df["log_square_meters"] = np.log(sqm_pos)
        df["area_per_room"] = sqm_pos / rooms_pos

        # Building age relative to fixed dataset reference year 2024
        df["building_age_ref2024"] = (2024.0 - df["build_year"]).clip(lower=0.0)

        # Floor geometry
        fc_pos = df["floor_count"].where(df["floor_count"] > 0, np.nan)
        df["relative_floor"] = df["floor"] / fc_pos
        df["is_ground_floor_num"] = np.where(df["floor"].notna(), (df["floor"] == 1).astype(float), np.nan)
        df["is_top_floor_num"] = np.where(
            df["floor"].notna() & fc_pos.notna(), (df["floor"] == fc_pos).astype(float), np.nan
        )

        # Urban accessibility summary from OpenStreetMap POIs
        df["log_poi_count"] = np.log1p(df["poi_count_500m"].clip(lower=0.0))
        poi_mat = df[POI_DISTANCE_COLS].to_numpy(dtype=float)
        with np.errstate(all="ignore"):
            df["min_poi_distance_km"] = np.nanmin(poi_mat, axis=1)
            df["mean_poi_distance_km"] = np.nanmean(poi_mat, axis=1)
        df.loc[np.isinf(df["min_poi_distance_km"]), "min_poi_distance_km"] = np.nan

        # Normalize categorical strings so missing values map cleanly
        for col in ALL_CATEGORICAL_MODEL_FEATURES:
            df[col] = df[col].astype("string").fillna("unknown").astype(str)

        return df[ALL_NUMERIC_MODEL_FEATURES + ALL_CATEGORICAL_MODEL_FEATURES]


def build_feature_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Select only approved leak-free raw predictor columns."""
    cols = RAW_NUMERIC_FEATURES + RAW_CATEGORICAL_FEATURES + RAW_BINARY_FEATURES
    return df[cols].copy()


def temporal_train_test_split(
    sale_unique: pd.DataFrame,
    cutoff_month: str = TEMPORAL_CUTOFF_MONTH,
    drop_physical_relists: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split unique listings strictly by `first_seen_month` with zero listing overlap.

    Training set: listings first observed before `cutoff_month` (Aug 2023 - Mar 2024).
    Test set: genuinely new listings first observed in `cutoff_month` onward (Apr - Jun 2024).
    When `drop_physical_relists=True`, listings sharing identical physical attributes and
    coordinates with an earlier listing under a new ID are excluded to prevent subtle
    physical-property leakage across the temporal boundary.
    """
    df = sale_unique.copy()
    if drop_physical_relists and "is_physical_relist" in df.columns:
        df = df[~df["is_physical_relist"]].copy()

    train_df = df[df["first_seen_month"] < cutoff_month].reset_index(drop=True)
    test_df = df[df["first_seen_month"] >= cutoff_month].reset_index(drop=True)
    return train_df, test_df


def _make_linear_preprocessor() -> ColumnTransformer:
    num_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
        ("scaler", StandardScaler()),
    ])
    cat_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", num_pipe, ALL_NUMERIC_MODEL_FEATURES),
        ("cat", cat_pipe, ALL_CATEGORICAL_MODEL_FEATURES),
    ], remainder="drop")


def _make_tree_preprocessor() -> ColumnTransformer:
    num_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median", add_indicator=True)),
    ])
    cat_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([
        ("num", num_pipe, ALL_NUMERIC_MODEL_FEATURES),
        ("cat", cat_pipe, ALL_CATEGORICAL_MODEL_FEATURES),
    ], remainder="drop")


def _make_hgb_preprocessor() -> ColumnTransformer:
    """HistGradientBoosting handles native NaNs; encode categoricals cleanly as ordinal ints."""
    cat_pipe = Pipeline([
        ("ordinal", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)),
    ])
    return ColumnTransformer([
        ("num", "passthrough", ALL_NUMERIC_MODEL_FEATURES),
        ("cat", cat_pipe, ALL_CATEGORICAL_MODEL_FEATURES),
    ], remainder="drop")


def _wrap_log_target(estimator: BaseEstimator) -> TransformedTargetRegressor:
    """Wrap regressor in log1p / expm1 target transform for right-skewed property prices."""
    return TransformedTargetRegressor(
        regressor=estimator,
        func=np.log1p,
        inverse_func=np.expm1,
    )


def evaluate_predictions(y_true: np.ndarray | pd.Series, y_pred: np.ndarray | pd.Series) -> dict[str, float]:
    """Compute comprehensive regression metrics using passed arrays only."""
    yt = np.asarray(y_true, dtype=float)
    yp = np.asarray(y_pred, dtype=float)
    yp_clipped = np.clip(yp, 1.0, None)
    yt_clipped = np.clip(yt, 1.0, None)
    return {
        "RMSE": float(root_mean_squared_error(yt, yp)),
        "MAE": float(mean_absolute_error(yt, yp)),
        "MedAE": float(median_absolute_error(yt, yp)),
        "R2": float(r2_score(yt, yp)),
        "MAPE_pct": float(mean_absolute_percentage_error(yt_clipped, yp_clipped) * 100.0),
        "Log_RMSE": float(root_mean_squared_error(np.log1p(yt_clipped), np.log1p(yp_clipped))),
    }


def get_candidate_models(random_state: int = RANDOM_STATE) -> dict[str, Pipeline]:
    """Create leakage-free candidate model pipelines for benchmarking."""
    n_num = len(ALL_NUMERIC_MODEL_FEATURES)
    # After HGB ColumnTransformer: first n_num cols are numeric, remaining are categorical
    hgb_cat_mask = [False] * n_num + [True] * len(ALL_CATEGORICAL_MODEL_FEATURES)

    return {
        "Dummy (Median)": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("reg", DummyRegressor(strategy="median")),
        ]),
        "Linear Regression": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("pre", _make_linear_preprocessor()),
            ("reg", LinearRegression()),
        ]),
        "Linear Regression (log-target)": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("pre", _make_linear_preprocessor()),
            ("reg", _wrap_log_target(LinearRegression())),
        ]),
        "Ridge (log-target)": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("pre", _make_linear_preprocessor()),
            ("reg", _wrap_log_target(Ridge(alpha=10.0, random_state=random_state))),
        ]),
        "Lasso (log-target)": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("pre", _make_linear_preprocessor()),
            ("reg", _wrap_log_target(Lasso(alpha=0.001, max_iter=10000, random_state=random_state))),
        ]),
        "Random Forest": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("pre", _make_tree_preprocessor()),
            ("reg", RandomForestRegressor(
                n_estimators=250,
                max_depth=20,
                min_samples_leaf=2,
                n_jobs=-1,
                random_state=random_state,
            )),
        ]),
        "Gradient Boosting": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("pre", _make_tree_preprocessor()),
            ("reg", GradientBoostingRegressor(
                n_estimators=300,
                learning_rate=0.05,
                max_depth=5,
                min_samples_leaf=5,
                subsample=0.8,
                max_features="sqrt",
                random_state=random_state,
            )),
        ]),
        "HistGradientBoosting": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("pre", _make_hgb_preprocessor()),
            ("reg", HistGradientBoostingRegressor(
                categorical_features=hgb_cat_mask,
                max_iter=400,
                learning_rate=0.05,
                max_leaf_nodes=31,
                min_samples_leaf=20,
                l2_regularization=1.0,
                random_state=random_state,
            )),
        ]),
        "HistGradientBoosting (log-target)": Pipeline([
            ("fe", KrakowFeatureEngineer()),
            ("pre", _make_hgb_preprocessor()),
            ("reg", _wrap_log_target(HistGradientBoostingRegressor(
                categorical_features=hgb_cat_mask,
                max_iter=400,
                learning_rate=0.05,
                max_leaf_nodes=31,
                min_samples_leaf=20,
                l2_regularization=1.0,
                random_state=random_state,
            ))),
        ]),
    }


def benchmark_models(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    cv_splits: int = 5,
    random_state: int = RANDOM_STATE,
) -> tuple[pd.DataFrame, dict[str, Pipeline], dict[str, np.ndarray]]:
    """Run 5-fold CV on train set and evaluate every candidate model on held-out test set."""
    kf = KFold(n_splits=cv_splits, shuffle=True, random_state=random_state)
    models = get_candidate_models(random_state=random_state)

    rows: list[dict[str, float | str]] = []
    fitted: dict[str, Pipeline] = {}
    preds: dict[str, np.ndarray] = {}

    for name, pipe in models.items():
        cv_rmse = -cross_val_score(
            pipe, X_train, y_train, cv=kf, scoring="neg_root_mean_squared_error", n_jobs=1
        )
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        metrics = evaluate_predictions(y_test, y_pred)
        rows.append({
            "Model": name,
            "CV_RMSE_Mean": float(cv_rmse.mean()),
            "CV_RMSE_Std": float(cv_rmse.std()),
            **metrics,
        })
        fitted[name] = pipe
        preds[name] = y_pred

    results = pd.DataFrame(rows).sort_values("RMSE", ascending=True).reset_index(drop=True)
    return results, fitted, preds


def tune_hist_gbr(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    use_log_target: bool = True,
    n_iter: int = 24,
    cv_splits: int = 5,
    random_state: int = RANDOM_STATE,
) -> RandomizedSearchCV:
    """Tune HistGradientBoostingRegressor with RandomizedSearchCV inside training data only."""
    n_num = len(ALL_NUMERIC_MODEL_FEATURES)
    hgb_cat_mask = [False] * n_num + [True] * len(ALL_CATEGORICAL_MODEL_FEATURES)
    base_hgb = HistGradientBoostingRegressor(
        categorical_features=hgb_cat_mask,
        random_state=random_state,
    )
    reg = _wrap_log_target(base_hgb) if use_log_target else base_hgb
    prefix = "reg__regressor__" if use_log_target else "reg__"

    pipe = Pipeline([
        ("fe", KrakowFeatureEngineer()),
        ("pre", _make_hgb_preprocessor()),
        ("reg", reg),
    ])
    param_dist = {
        f"{prefix}max_iter": [250, 400, 600, 800],
        f"{prefix}learning_rate": [0.02, 0.03, 0.05, 0.08],
        f"{prefix}max_leaf_nodes": [15, 31, 63, 95],
        f"{prefix}min_samples_leaf": [10, 20, 35, 50],
        f"{prefix}l2_regularization": [0.0, 0.5, 1.0, 5.0, 10.0],
        f"{prefix}max_features": [0.6, 0.8, 1.0],
    }
    kf = KFold(n_splits=cv_splits, shuffle=True, random_state=random_state)
    search = RandomizedSearchCV(
        estimator=pipe,
        param_distributions=param_dist,
        n_iter=n_iter,
        cv=kf,
        scoring="neg_root_mean_squared_error",
        random_state=random_state,
        n_jobs=-1,
        refit=True,
    )
    search.fit(X_train, y_train)
    return search


def tune_ridge_lasso(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    cv_splits: int = 5,
    random_state: int = RANDOM_STATE,
) -> dict[str, RandomizedSearchCV]:
    """Tune Ridge and Lasso regularization strengths on log-target pipelines."""
    kf = KFold(n_splits=cv_splits, shuffle=True, random_state=random_state)
    ridge_pipe = Pipeline([
        ("fe", KrakowFeatureEngineer()),
        ("pre", _make_linear_preprocessor()),
        ("reg", _wrap_log_target(Ridge(random_state=random_state))),
    ])
    lasso_pipe = Pipeline([
        ("fe", KrakowFeatureEngineer()),
        ("pre", _make_linear_preprocessor()),
        ("reg", _wrap_log_target(Lasso(max_iter=15000, random_state=random_state))),
    ])
    searches = {}
    for key, pipe, grid in [
        ("Ridge", ridge_pipe, {"reg__regressor__alpha": [0.1, 1.0, 5.0, 10.0, 30.0, 100.0, 300.0]}),
        ("Lasso", lasso_pipe, {"reg__regressor__alpha": [1e-4, 3e-4, 1e-3, 3e-3, 1e-2]}),
    ]:
        s = RandomizedSearchCV(
            pipe, grid, n_iter=len(next(iter(grid.values()))),
            cv=kf, scoring="neg_root_mean_squared_error", n_jobs=-1, random_state=random_state,
        )
        s.fit(X_train, y_train)
        searches[key] = s
    return searches


def build_voting_ensemble(
    estimators: list[tuple[str, BaseEstimator]],
    weights: list[float] | None = None,
) -> VotingRegressor:
    """Create a VotingRegressor from named fitted-or-unfitted pipelines using tuple syntax."""
    return VotingRegressor(estimators=estimators, weights=weights, n_jobs=1)


def compute_permutation_importance(
    model: Pipeline,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    n_repeats: int = 10,
    random_state: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Compute held-out permutation importance in RMSE units on raw input columns."""
    res = permutation_importance(
        model,
        X_test,
        y_test,
        scoring="neg_root_mean_squared_error",
        n_repeats=n_repeats,
        random_state=random_state,
        n_jobs=1,
    )
    out = pd.DataFrame({
        "feature": X_test.columns,
        "importance_rmse_mean": res.importances_mean,
        "importance_rmse_std": res.importances_std,
    }).sort_values("importance_rmse_mean", ascending=False).reset_index(drop=True)
    return out
