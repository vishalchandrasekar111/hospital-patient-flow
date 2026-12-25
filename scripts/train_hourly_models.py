"""Compare hourly candidates on September validation data only."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, PoissonRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

if __package__:
    from .feature_engineering_hourly import LAGS, MEAN_WINDOWS, STD_WINDOWS, build_features
else:
    from feature_engineering_hourly import LAGS, MEAN_WINDOWS, STD_WINDOWS, build_features


SEED = 42
REPORTS = Path("reports")
CALENDAR = [
    "hour_of_day", "day_of_week", "is_weekend", "hour_of_day_sin",
    "hour_of_day_cos", "day_of_week_sin", "day_of_week_cos",
]
GROUPS = {
    "A": CALENDAR,
    "B": CALENDAR + [f"lag_{lag}" for lag in LAGS],
}
GROUPS["C"] = GROUPS["B"] + [
    *[f"rolling_mean_{window}" for window in MEAN_WINDOWS],
    *[f"rolling_std_{window}" for window in STD_WINDOWS],
]


def load_data():
    # Stop at the end of validation. The test outcomes never enter this script.
    data = pd.read_csv(
        "data/processed/hourly_features.csv", nrows=4416 + 720,
        parse_dates=["timestamp"], index_col="timestamp", float_precision="round_trip",
    )
    expected = pd.date_range("2031-03-01", periods=5136, freq="h")
    if not data.index.equals(expected) or data["split"].tolist() != ["train"] * 4416 + ["valid"] * 720:
        raise ValueError("Unexpected training or validation timeline.")
    if [len(columns) for columns in GROUPS.values()] != [7, 13, 20]:
        raise ValueError("Unexpected feature group sizes.")
    if set(GROUPS["C"]) != set(data.columns) - {"split", "target"}:
        raise ValueError("Unexpected input columns.")
    # Rebuild the features from the observed counts to check alignment and timing.
    pd.testing.assert_frame_equal(data[GROUPS["C"]], build_features(data["target"]), check_dtype=False)
    full_train = data.loc[data["split"] == "train"]
    train = full_train.dropna(subset=GROUPS["C"])
    valid = data.loc[data["split"] == "valid"]
    if len(train) != 4248 or valid.isna().any().any() or data["target"].isna().any():
        raise ValueError("Expected 4,248 complete training and 720 validation hours.")
    return full_train, train, valid


def models():
    return {
        "Linear": LinearRegression(),
        "Poisson": make_pipeline(StandardScaler(), PoissonRegressor(alpha=0.1, max_iter=1000)),
        "Random forest": RandomForestRegressor(
            n_estimators=100, max_depth=8, min_samples_leaf=10, random_state=SEED, n_jobs=1,
        ),
        "LightGBM": LGBMRegressor(
            objective="poisson", n_estimators=100, learning_rate=0.05, num_leaves=15,
            min_child_samples=30, random_state=SEED, n_jobs=1, verbosity=-1,
        ),
    }


def metrics(actual, predicted):
    errors = actual.to_numpy() - predicted
    return {
        "mae": np.abs(errors).mean(),
        "rmse": np.sqrt(np.mean(errors**2)),
        "wape": np.abs(errors).sum() / actual.sum(),
    }


def evaluate(name, group, n_features, train, valid, train_pred, valid_pred):
    row = {"model": name, "group": group, "features": n_features}
    for split, data, predicted in [("train", train, train_pred), ("valid", valid, valid_pred)]:
        if len(predicted) != len(data) or not np.isfinite(predicted).all():
            raise ValueError("Invalid prediction vector.")
        row[f"{split}_hours"] = len(data)
        row[f"{split}_negative_raw"] = int((predicted < 0).sum())
        if name == "Linear":
            predicted = np.maximum(predicted, 0)
        elif row[f"{split}_negative_raw"]:
            raise ValueError(f"Negative counts from {name}")
        for metric, value in metrics(data["target"], predicted).items():
            row[f"{split}_{metric}"] = value
    return row, predicted


def compare(full_train, train, valid):
    rows = []
    predictions = valid[["target"]].copy()
    for name, fit_data in [("Hour of day (full)", full_train), ("Hour of day (matched)", train)]:
        means = fit_data.groupby("hour_of_day")["target"].mean()
        fitted = fit_data["hour_of_day"].map(means).to_numpy()
        forecast = valid["hour_of_day"].map(means).to_numpy()
        row, predictions[name] = evaluate(name, "reference", 1, fit_data, valid, fitted, forecast)
        rows.append(row)

    for group, columns in GROUPS.items():
        for name, model in models().items():
            model.fit(train[columns], train["target"])
            row, predictions[f"{name} {group}"] = evaluate(
                name, group, len(columns), train, valid,
                model.predict(train[columns]), model.predict(valid[columns]),
            )
            rows.append(row)

    results = pd.DataFrame(rows)
    for label, reference in [("full", rows[0]), ("matched", rows[1])]:
        base = reference["valid_mae"]
        results[f"mae_improvement_vs_{label}_pct"] = 100 * (base - results["valid_mae"]) / base
    results = results.sort_values("valid_mae", ignore_index=True)
    results.insert(0, "rank", results.index + 1)
    return results, predictions


def plot_results(results, predictions):
    figures = REPORTS / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    candidates = results.loc[results["group"] != "reference"]
    labels = candidates["model"] + " " + candidates["group"]
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    ax.scatter(candidates["train_mae"], labels, label="Training", color="#71849a")
    ax.scatter(candidates["valid_mae"], labels, label="Validation", color="#007b83")
    for name, style in [("Hour of day (full)", "-"), ("Hour of day (matched)", "--")]:
        baseline = results.loc[results["model"] == name, "valid_mae"].item()
        ax.axvline(baseline, color="#b14c24", linestyle=style, label=name)
    ax.invert_yaxis()
    ax.set(title="Hourly model comparison | Synthetic inpatient arrivals",
           xlabel="MAE (arrivals per hour) · Lower is better")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
    fig.savefig(figures / "hourly_ml_comparison.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.8), layout="constrained")
    for name, scores in candidates.groupby("model"):
        ax.plot(["A · Calendar", "B · Add lags", "C · Add rolling statistics"],
                scores.sort_values("group")["valid_mae"], marker="o", label=name)
    ax.set(title="Feature ablation | September validation", ylabel="MAE (arrivals per hour)")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1, 1))
    fig.savefig(figures / "hourly_feature_ablation.png", dpi=150)
    plt.close(fig)

    leader = candidates.iloc[0]
    label = f"{leader['model']} {leader['group']}"
    # Show the first week so individual hourly counts remain legible.
    week = predictions.iloc[:168]
    fig, ax = plt.subplots(figsize=(12, 4.5), layout="constrained")
    ax.scatter(week.index, week["target"], s=14, color="#263746", label="Actual", zorder=3)
    ax.plot(week.index, week["Hour of day (full)"], color="#b14c24", label="Hour of day (full)")
    ax.plot(week.index, week[label], color="#007b83", linestyle="--", label=label)
    ax.set(title="One-hour-ahead forecasts | First validation week, 1–7 September 2031",
           ylabel="Inpatient arrivals per hour")
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.savefig(figures / "hourly_validation_forecasts.png", dpi=150)
    plt.close(fig)


def main():
    results, predictions = compare(*load_data())
    REPORTS.mkdir(exist_ok=True)
    results.to_csv(REPORTS / "hourly_ml_results.csv", index=False)
    predictions.to_csv(REPORTS / "hourly_validation_predictions.csv")
    plot_results(results, predictions)
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
