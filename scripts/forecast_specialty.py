"""Rolling one-day and one-hour-ahead forecasts for synthetic inpatient arrivals."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor

if __package__:
    from .baseline_hourly import load_hourly_counts
else:
    from baseline_hourly import load_hourly_counts


REPORTS = Path("reports")


def load_counts():
    totals = load_hourly_counts()
    arrivals = pd.read_csv("data/raw/inpatient_arrivals.csv", parse_dates=["arrival_datetime"])
    specialty = arrivals["specialty"].fillna("unknown")
    training = arrivals["training_validation_test"] == "train"
    categories = specialty[training].value_counts().index
    if not specialty.isin(categories).all():
        raise ValueError("A new specialty requires an explicit handling policy.")
    if specialty.eq("unknown").sum() != arrivals["specialty"].isna().sum():
        raise ValueError("Unknown counts must match missing specialty labels.")

    hours = arrivals["arrival_datetime"].dt.floor("h")
    hourly = pd.crosstab(hours, specialty).reindex(
        index=totals.index, columns=categories, fill_value=0
    )
    daily = hourly.resample("D").sum()
    pd.testing.assert_series_equal(hourly.sum(axis=1), totals["actual"], check_names=False)
    pd.testing.assert_series_equal(
        daily.sum(axis=1), totals["actual"].resample("D").sum(), check_names=False
    )
    if totals["split"].resample("D").nunique().ne(1).any():
        raise ValueError("A day spans multiple splits.")
    labels = totals["split"].resample("D").first()
    if labels.value_counts().to_dict() != {"train": 184, "valid": 30, "test": 92}:
        raise ValueError("Unexpected daily split lengths.")
    return {"daily": (daily, labels), "hourly": (hourly, totals["split"])}


def calendar(index, hourly):
    features = pd.DataFrame({"weekend": (index.dayofweek >= 5).astype(int)}, index=index)
    if hourly:
        angle = 2 * np.pi * index.hour / 24
        features["hour_sin"] = np.sin(angle)
        features["hour_cos"] = np.cos(angle)
    return features


def forecast(train, index, hourly):
    """Fit on training counts and forecast from timestamps alone."""
    proportions = train.sum() / train.to_numpy().sum()
    means = pd.DataFrame([train.mean()] * len(index), index=index)
    forecasts = {"training_mean": means}
    total = pd.Series(train.sum(axis=1).mean(), index=index)
    if hourly:
        by_hour = train.groupby(train.index.hour).mean()
        forecasts["hour_of_day"] = by_hour.loc[index.hour].set_axis(index)
        total_by_hour = train.sum(axis=1).groupby(train.index.hour).mean()
        total = pd.Series(index.hour.map(total_by_hour), index=index)
    forecasts["top_down"] = pd.DataFrame(
        np.outer(total, proportions), index=index, columns=train.columns
    )

    x_train = calendar(train.index, hourly)
    x_valid = calendar(index, hourly)
    poisson = pd.DataFrame(index=index)
    for specialty in train:
        model = PoissonRegressor(alpha=0.1, max_iter=1000)
        poisson[specialty] = model.fit(x_train, train[specialty]).predict(x_valid)
    forecasts["poisson"] = poisson
    # Preserve the independently estimated shares while matching the total.
    forecasts["poisson_reconciled"] = poisson.div(poisson.sum(axis=1), axis=0).mul(total, axis=0)
    for method, values in forecasts.items():
        if not np.isfinite(values).all().all() or (values < 0).any().any():
            raise ValueError(f"Invalid predictions for {method}")
        if method in ("top_down", "poisson_reconciled", "hour_of_day") or (
            not hourly and method == "training_mean"
        ):
            np.testing.assert_allclose(values.sum(axis=1), total, atol=1e-12, rtol=0)
    return forecasts, total


def rolling_daily_total(train, valid):
    history = pd.concat([train, valid]).sum(axis=1)
    return history.shift(1).rolling(7).mean().loc[valid.index]


def score(actual, predicted):
    errors = predicted - actual
    volume = actual.sum()
    return {
        "arrivals": volume,
        "mae": errors.abs().mean(),
        "rmse": np.sqrt(errors.pow(2).mean()),
        "wape": errors.abs().sum() / volume if volume else np.nan,
    }


def evaluate(period, actual, forecasts, references):
    metrics, predictions, gaps = [], [], []
    for method, predicted in forecasts.items():
        total = references[method]
        info = {"period": period, "method": method}
        for name in actual:
            metrics.append({**info, "specialty": name, **score(actual[name], predicted[name])})
        metrics.append({**info, "specialty": "pooled", **score(actual.stack(), predicted.stack())})
        metrics.append({**info, "specialty": "total", **score(actual.sum(axis=1), predicted.sum(axis=1))})
        gap = predicted.sum(axis=1) - total
        if method.startswith("top_down") or method == "poisson_reconciled":
            np.testing.assert_allclose(gap, 0, atol=1e-12)
        gaps.append({**info, "mean_gap": gap.mean(), "mean_abs_gap": gap.abs().mean(),
                     "max_abs_gap": gap.abs().max(), "periods_different": gap.abs().gt(1e-10).sum()})
        for name in actual:
            predictions.append(pd.DataFrame({
                **info, "timestamp": actual.index, "specialty": name, "actual": actual[name],
                "predicted": predicted[name], "total_reference": total,
            }))
    return metrics, predictions, gaps


def plot_reports(training, metrics, gaps):
    figures = REPORTS / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    bars = ax.barh(training.index, training["arrivals"], color="#267d98")
    ax.bar_label(bars, fmt="%d", padding=4)
    ax.invert_yaxis()
    ax.set_xlim(0, training["arrivals"].max() * 1.15)
    ax.set(title="Training demand by specialty | Synthetic inpatient arrivals",
           xlabel="Arrivals, March–August 2031")
    fig.savefig(figures / "specialty_training_demand.png", dpi=150)
    plt.close(fig)

    pooled = metrics.loc[metrics["specialty"] == "pooled"]
    for data, column, title, filename in [
        (pooled, "mae", "Pooled specialty MAE", "specialty_validation_mae.png"),
        (gaps, "mean_abs_gap", "Mean absolute gap from total forecast", "specialty_reconciliation.png"),
    ]:
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
        for ax, period in zip(axes, ["daily", "hourly"]):
            rows = data.loc[data["period"] == period].sort_values(column)
            labels = rows["method"].str.replace("_", " ").str.capitalize()
            bars = ax.barh(labels, rows[column], color="#267d98")
            ax.bar_label(bars, fmt="%.4f", padding=3)
            ax.set_xlim(0, rows[column].max() * 1.3)
            ax.invert_yaxis()
            ax.set(title=period.capitalize(), xlabel=f"Arrivals per {'day' if period == 'daily' else 'hour'}")
        fig.suptitle(f"{title} | September validation")
        fig.savefig(figures / filename, dpi=150)
        plt.close(fig)


def main():
    counts = load_counts()
    metrics, predictions, gaps = [], [], []
    training = pd.DataFrame()
    for period, (values, labels) in counts.items():
        train = values.loc[labels == "train"]
        valid = values.loc[labels == "valid"]
        training["arrivals"] = train.sum()
        training[f"{period}_zero_pct"] = 100 * train.eq(0).mean()
        forecasts, total = forecast(train, valid.index, period == "hourly")
        references = dict.fromkeys(forecasts, total)
        if period == "daily":
            # The existing daily validation winner uses the last seven completed days.
            rolling = rolling_daily_total(train, valid)
            proportions = train.sum() / train.to_numpy().sum()
            forecasts["top_down_7day"] = pd.DataFrame(
                np.outer(rolling, proportions), index=valid.index, columns=train.columns
            )
            references["top_down_7day"] = rolling
        rows, detail, differences = evaluate(period, valid, forecasts, references)
        metrics.extend(rows)
        predictions.extend(detail)
        gaps.extend(differences)
    metrics = pd.DataFrame(metrics)
    gaps = pd.DataFrame(gaps)
    REPORTS.mkdir(exist_ok=True)
    training.to_csv(REPORTS / "specialty_training_summary.csv", index_label="specialty")
    metrics.to_csv(REPORTS / "specialty_metrics.csv", index=False)
    pd.concat(predictions, ignore_index=True).to_csv(REPORTS / "specialty_validation_predictions.csv", index=False)
    gaps.to_csv(REPORTS / "specialty_reconciliation.csv", index=False)
    plot_reports(training, metrics, gaps)
    print(training.round(3))
    print(metrics.loc[metrics["specialty"].isin(["pooled", "total"])].round(6).to_string(index=False))
    print(gaps.round(6).to_string(index=False))


if __name__ == "__main__":
    main()
