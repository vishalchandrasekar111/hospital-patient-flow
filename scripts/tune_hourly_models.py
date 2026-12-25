"""Expanding-window selection followed by a single September comparison."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

if __package__:
    from .train_hourly_models import GROUPS, SEED, build_features, metrics, models
else:
    from train_hourly_models import GROUPS, SEED, build_features, metrics, models


REPORTS = Path("reports")
SOURCE = Path("data/processed/hourly_features.csv")
BASELINE = "Hour of day"
FOLDS = {"June": ("2031-06-01", "2031-07-01"),
         "July": ("2031-07-01", "2031-08-01"),
         "August": ("2031-08-01", "2031-09-01")}


def configurations():
    """Keep the original 12 fits and add ten targeted alternatives."""
    configs = {BASELINE: ("hour_of_day", None)}
    for group in GROUPS:
        for name, model in models().items():
            configs[f"{name} {group}"] = (group, model)
    for group in ("B", "C"):
        for alpha in (1, 100):
            configs[f"Ridge {group} alpha={alpha}"] = (
                group, make_pipeline(StandardScaler(), Ridge(alpha=alpha))
            )
    for alpha in (0.01, 1.0):
        model = models()["Poisson"].set_params(poissonregressor__alpha=alpha)
        configs[f"Poisson B alpha={alpha}"] = ("B", model)
    for depth, leaf in [(4, 30), (6, 50)]:
        model = models()["Random forest"].set_params(max_depth=depth, min_samples_leaf=leaf)
        configs[f"Forest A d{depth} leaf{leaf}"] = ("A", model)
    for depth, leaves, child, penalty in [(3, 7, 60, 1), (4, 10, 100, 5)]:
        model = models()["LightGBM"].set_params(
            max_depth=depth, num_leaves=leaves, min_child_samples=child, reg_lambda=penalty
        )
        configs[f"LightGBM A d{depth} leaves{leaves}"] = ("A", model)
    return configs


def load_period(start, hours, split):
    # Read September separately, only after the CV ranking is fixed.
    data = pd.read_csv(
        SOURCE, skiprows=range(1, start + 1), nrows=hours,
        parse_dates=["timestamp"], index_col="timestamp", float_precision="round_trip",
    )
    expected = pd.date_range(pd.Timestamp("2031-03-01") + pd.Timedelta(hours=start),
                             periods=hours, freq="h")
    if not data.index.equals(expected) or not data["split"].eq(split).all():
        raise ValueError("Unexpected timestamps or split labels.")
    if data["target"].isna().any() or set(data.columns) != set(GROUPS["C"]) | {"split", "target"}:
        raise ValueError("Unexpected feature schema or missing targets.")
    return data


def check_features(data):
    pd.testing.assert_frame_equal(
        data[GROUPS["C"]], build_features(data["target"]), check_dtype=False
    )


def fit_predict(config, train, valid):
    group, estimator = config
    if estimator is None:
        means = train.groupby("hour_of_day")["target"].mean()
        fitted = train["hour_of_day"].map(means).to_numpy()
        predicted = valid["hour_of_day"].map(means).to_numpy()
    else:
        columns = GROUPS[group]
        model = clone(estimator)
        model.fit(train[columns], train["target"])
        fitted = model.predict(train[columns])
        predicted = model.predict(valid[columns])
    if not np.isfinite(fitted).all() or not np.isfinite(predicted).all():
        raise ValueError("Non-finite predictions.")
    return np.maximum(fitted, 0), np.maximum(predicted, 0)


def cross_validate(train, configs):
    rows = []
    for month, (start, end) in FOLDS.items():
        fit = train.loc[train.index < start]
        valid = train.loc[(train.index >= start) & (train.index < end)]
        if fit.index[-1] + pd.Timedelta(hours=1) != valid.index[0]:
            raise ValueError("Nonconsecutive fold boundary.")
        for name, config in configs.items():
            fitted, predicted = fit_predict(config, fit, valid)
            row = {"candidate": name, "fold": month, "train_hours": len(fit),
                   "valid_hours": len(valid), "train_end": fit.index[-1],
                   "valid_start": valid.index[0], "valid_end": valid.index[-1],
                   "train_mae": metrics(fit["target"], fitted)["mae"]}
            row.update(metrics(valid["target"], predicted))
            rows.append(row)
        print(f"{month}: {len(fit)} training hours, {len(valid)} validation hours", flush=True)
    folds = pd.DataFrame(rows)
    summary = folds.groupby("candidate").agg(
        mean_mae=("mae", "mean"), sd_mae=("mae", "std"), mean_rmse=("rmse", "mean"),
        mean_wape=("wape", "mean"), mean_train_mae=("train_mae", "mean"),
    ).sort_values(["mean_mae", "mean_rmse"])
    summary.insert(0, "rank", range(1, len(summary) + 1))
    return folds, summary


def save_configs(configs):
    rows = []
    for name, (group, estimator) in configs.items():
        if estimator is None:
            settings = "Mean target by clock hour"
        else:
            settings = str(estimator.get_params(deep=False))
            if hasattr(estimator, "steps"):
                settings = "StandardScaler; " + str(estimator.steps[-1][1].get_params())
        rows.append({"candidate": name, "group": group, "settings": settings})
    pd.DataFrame(rows).to_csv(REPORTS / "hourly_cv_configs.csv", index=False)


def compare_september(train, valid, configs, selected):
    actual = valid["target"]
    _, baseline = fit_predict(configs[BASELINE], train, valid)
    _, prediction = fit_predict(configs[selected], train, valid)
    # Negative differences favor the selected ML candidate.
    differences = np.abs(actual - prediction) - np.abs(actual - baseline)
    daily = differences.groupby(differences.index.normalize()).mean()
    if len(daily) != 30 or len(actual) != 720:
        raise ValueError("Expected 30 complete September days.")
    rng = np.random.default_rng(SEED)
    resampled = rng.choice(daily.to_numpy(), size=(10000, len(daily)), replace=True)
    lower, upper = np.percentile(resampled.mean(axis=1), [2.5, 97.5])
    rows = []
    for name, forecast in [(BASELINE, baseline), (selected, prediction)]:
        rows.append({"candidate": name, "train_hours": len(train), "valid_hours": len(valid),
                     **metrics(actual, forecast)})
    comparison = pd.DataFrame(rows)
    comparison.loc[1, "mae_difference_vs_baseline"] = differences.mean()
    comparison.loc[1, "bootstrap_lower_95"] = lower
    comparison.loc[1, "bootstrap_upper_95"] = upper
    comparison.loc[1, "hours_better"] = int((differences < 0).sum())
    comparison.loc[1, "hours_worse"] = int((differences > 0).sum())
    comparison.loc[1, "hours_tied"] = int((differences == 0).sum())
    comparison.loc[1, "days_better"] = int((daily < 0).sum())
    return comparison


def plot_results(folds, summary, selected):
    figures = REPORTS / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 8), layout="constrained")
    ax.scatter(summary["mean_mae"], summary.index, color="#17647c", zorder=3)
    ax.grid(axis="x", alpha=0.25)
    ax.axvline(summary.loc[BASELINE, "mean_mae"], color="#ad461a", linestyle="--",
               label="Hour-of-day reference")
    ax.invert_yaxis()
    ax.set(title="Expanding-window cross-validation | June–August 2031",
           xlabel="Mean MAE (arrivals per hour) · Lower is better")
    ax.legend(frameon=False)
    fig.savefig(figures / "hourly_cv_ranking.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    by_month = folds.pivot(index="fold", columns="candidate", values="mae").loc[list(FOLDS)]
    ax.axhline(0, color="#333333", linestyle="--", label="Hour of day")
    for name in dict.fromkeys([selected, "Linear C", "Random forest C", "LightGBM C"]):
        ax.plot(by_month.index, by_month[name] - by_month[BASELINE], marker="o", label=name)
    ax.set(title="Validation error across months | Synthetic inpatient arrivals",
           ylabel="MAE minus hour-of-day MAE (arrivals per hour)")
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1, 1))
    fig.savefig(figures / "hourly_cv_stability.png", dpi=150)
    plt.close(fig)


def main():
    REPORTS.mkdir(exist_ok=True)
    configs = configurations()
    save_configs(configs)
    original = load_period(0, 4416, "train")
    check_features(original)
    train = original.dropna(subset=GROUPS["C"])
    if len(train) != 4248 or not train.index.equals(original.index[168:]):
        raise ValueError("Unexpected eligible training hours.")
    folds, summary = cross_validate(train, configs)
    selected = summary.drop(index=BASELINE).index[0]
    folds.to_csv(REPORTS / "hourly_cv_folds.csv", index=False)
    summary.to_csv(REPORTS / "hourly_cv_summary.csv")
    print(summary.round(6).to_string(), flush=True)
    print(f"Selected ML candidate before September: {selected}", flush=True)
    plot_results(folds, summary, selected)
    valid = load_period(4416, 720, "valid")
    check_features(pd.concat([original, valid]))
    comparison = compare_september(train, valid, configs, selected)
    comparison.to_csv(REPORTS / "hourly_selected_validation.csv", index=False)
    print(comparison.to_string(index=False))


if __name__ == "__main__":
    main()
