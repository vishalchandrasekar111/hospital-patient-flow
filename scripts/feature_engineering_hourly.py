"""Build candidate features for rolling one-hour-ahead inpatient forecasts."""

from pathlib import Path

import numpy as np
import pandas as pd

if __package__:
    from .baseline_hourly import load_hourly_counts
else:
    from baseline_hourly import load_hourly_counts


LAGS = (1, 2, 3, 24, 48, 168)
MEAN_WINDOWS = (3, 6, 12, 24, 168)
STD_WINDOWS = (24, 168)
LOOKBACK = max(LAGS + MEAN_WINDOWS + STD_WINDOWS)


def build_features(actual):
    """Use the forecast hour's calendar and counts through the previous hour."""
    features = pd.DataFrame(index=actual.index)
    features["hour_of_day"] = actual.index.hour
    features["day_of_week"] = actual.index.dayofweek
    features["is_weekend"] = (actual.index.dayofweek >= 5).astype(int)
    for name, period in [("hour_of_day", 24), ("day_of_week", 7)]:
        angle = 2 * np.pi * features[name] / period
        features[f"{name}_sin"] = np.sin(angle)
        features[f"{name}_cos"] = np.cos(angle)

    for lag in LAGS:
        features[f"lag_{lag}"] = actual.shift(lag)

    # Shift first so each window ends at the last completed hour.
    completed = actual.shift(1)
    for window in MEAN_WINDOWS:
        features[f"rolling_mean_{window}"] = completed.rolling(window).mean()
    for window in STD_WINDOWS:
        features[f"rolling_std_{window}"] = completed.rolling(window).std(ddof=1)
    return features


def feature_summary(features, hourly):
    definitions = {
        "hour_of_day": "Forecast hour (0–23)",
        "day_of_week": "Forecast weekday (Monday=0, Sunday=6)",
        "is_weekend": "1 for Saturday or Sunday, 0 otherwise",
    }
    for name, period in [("hour_of_day", 24), ("day_of_week", 7)]:
        for function in ["sin", "cos"]:
            definitions[f"{name}_{function}"] = f"{function}(2π × {name} / {period})"
    calendar = list(definitions)
    for lag in LAGS:
        definitions[f"lag_{lag}"] = f"Arrivals {lag} hours before the forecast hour"
    for window in MEAN_WINDOWS:
        definitions[f"rolling_mean_{window}"] = f"Mean arrivals over the previous {window} completed hours"
    for window in STD_WINDOWS:
        definitions[f"rolling_std_{window}"] = f"Sample standard deviation over the previous {window} completed hours"

    train = hourly["split"] == "train"
    training_features = features.loc[train]
    summary = pd.DataFrame(index=features.columns)
    summary.index.name = "feature"
    summary["definition"] = pd.Series(definitions)
    summary["dtype"] = features.dtypes.astype(str)
    summary["available_at_forecast"] = "After required hours have completed"
    summary.loc[calendar, "available_at_forecast"] = "Known from calendar"
    summary["missing_total"] = features.isna().sum()
    for split in ["train", "valid", "test"]:
        summary[f"missing_{split}"] = features.loc[hourly["split"] == split].isna().sum()
    # Each statistic uses the available training rows for that feature only.
    stats = training_features.describe().T.drop(columns="count")
    summary = summary.join(stats.add_prefix("train_"))
    summary["train_target_correlation"] = training_features.corrwith(hourly.loc[train, "actual"])
    return summary


def verify_features(hourly, features):
    actual = hourly["actual"]
    expected_index = pd.date_range(actual.index[0], periods=len(actual), freq="h")
    if not features.index.equals(expected_index) or not features.index.is_unique:
        raise ValueError("Expected unique, consecutive hourly timestamps.")
    missing = features.isna().any(axis=1)
    if missing.sum() != LOOKBACK or not missing.iloc[:LOOKBACK].all():
        raise ValueError("Unexpected gaps outside the initial lookback period.")
    if missing[hourly["split"] != "train"].any():
        raise ValueError("Missing history in validation or test.")

    # Check the first and last hour of every split and the end of the warm-up.
    boundaries = np.flatnonzero(hourly["split"].ne(hourly["split"].shift()))
    positions = [*boundaries, *(boundaries[1:] - 1), LOOKBACK - 1, LOOKBACK, len(actual) - 1]
    for position in positions:
        changed = actual.copy()
        changed.iloc[position:] += 100
        rebuilt = build_features(changed)
        pd.testing.assert_frame_equal(features.iloc[:position + 1], rebuilt.iloc[:position + 1])
    print(f"Passed {len(positions)} current and future count perturbation checks.")


def main():
    hourly = load_hourly_counts()
    features = build_features(hourly["actual"])
    verify_features(hourly, features)
    dataset = hourly.rename(columns={"actual": "target"}).join(features)
    dataset.index.name = "timestamp"
    pd.testing.assert_series_equal(dataset["target"], hourly["actual"], check_names=False)
    summary = feature_summary(features, hourly)

    output = Path("data/processed")
    output.mkdir(parents=True, exist_ok=True)
    reports = Path("reports")
    reports.mkdir(exist_ok=True)
    dataset.to_csv(output / "hourly_features.csv")
    summary.round(6).to_csv(reports / "hourly_feature_summary.csv")

    print(f"{len(dataset):,} hours, {len(features.columns)} features, {len(dataset.columns) + 1} CSV columns")
    print(f"Arrivals: {dataset['target'].sum():,} | Zero hours: {dataset['target'].eq(0).sum():,}")
    complete = features.notna().all(axis=1)
    print(pd.crosstab(hourly["split"], complete, colnames=["complete"]))
    print(summary[["missing_total", "train_mean", "train_target_correlation"]].round(4))


if __name__ == "__main__":
    main()
