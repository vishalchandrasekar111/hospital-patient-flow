"""Rolling one-hour-ahead forecasts for synthetic inpatient arrivals."""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def load_hourly_counts():
    arrivals = pd.read_csv(
        "data/raw/inpatient_arrivals.csv", parse_dates=["arrival_datetime"]
    )
    timestamps = arrivals["arrival_datetime"]
    labels = arrivals["training_validation_test"]
    if timestamps.isna().any() or labels.isna().any():
        raise ValueError("Every arrival needs a timestamp and a split label.")

    # Each calendar day supplies the label for all 24 hours, including empty ones.
    by_day = labels.groupby(timestamps.dt.normalize())
    if by_day.nunique().ne(1).any():
        raise ValueError("Each day must belong to a single split.")
    daily_labels = by_day.first()
    start = daily_labels.index.min()
    end = daily_labels.index.max() + pd.Timedelta(days=1)
    hours = pd.date_range(start, end, freq="h", inclusive="left")
    hourly = pd.DataFrame(index=hours)
    hourly["split"] = daily_labels.reindex(hours.normalize()).to_numpy()
    counts = timestamps.dt.floor("h").value_counts()
    hourly["actual"] = counts.reindex(hours, fill_value=0)

    if hourly["split"].isna().any() or len(hourly) != 7344:
        raise ValueError("Expected 7,344 labelled hours across 306 consecutive days.")
    if len(arrivals) != 12636 or hourly["actual"].sum() != len(arrivals):
        raise ValueError("Expected 12,636 arrivals after aggregation.")
    expected = {"train": 4416, "valid": 720, "test": 2208}
    if hourly["split"].value_counts().to_dict() != expected:
        raise ValueError("Unexpected hourly split sizes.")
    order = hourly["split"].map({"train": 0, "valid": 1, "test": 2})
    if not order.is_monotonic_increasing:
        raise ValueError("Expected chronological training, validation and test periods.")
    return hourly


def forecast_validation(train, valid):
    # The hour on the clock is known before the forecast hour starts.
    hour_means = train.groupby(train.index.hour).mean()
    history = pd.concat([train, valid])
    forecasts = pd.DataFrame(index=valid.index)
    forecasts["train_mean"] = train.mean()
    forecasts["hour_of_day_mean"] = valid.index.hour.map(hour_means)
    forecasts["previous_hour"] = history.shift(1)
    forecasts["same_hour_yesterday"] = history.shift(24)
    forecasts["same_hour_last_week"] = history.shift(168)
    # Shift first so the target hour never enters its own moving average.
    forecasts["moving_avg_24"] = history.shift(1).rolling(24).mean()
    if forecasts.isna().any().any():
        raise ValueError("Every model must forecast all validation hours.")
    return forecasts


def score_validation(actual, forecasts):
    errors = forecasts.sub(actual, axis="index")
    absolute_errors = errors.abs()
    results = pd.DataFrame({
        "MAE": absolute_errors.mean(),
        "RMSE": errors.pow(2).mean().pow(0.5),
        "WAPE": absolute_errors.sum() / actual.sum(),
    })
    results.index.name = "model"
    results.insert(0, "split", "valid")
    results.insert(1, "hours", len(actual))
    return results.sort_values("MAE")


def plot_training_pattern(train, path):
    means = train.groupby(train.index.hour).mean()
    fig, ax = plt.subplots(figsize=(10, 4.5), layout="constrained")
    ax.bar(means.index, means, color="#267d98", label="Mean for each hour")
    ax.axhline(train.mean(), color="#a04415", linestyle="--",
               label=f"Overall training mean ({train.mean():.2f})")
    ax.set(title="Inpatient arrivals by hour | Synthetic training data",
           xlabel="Hour starting at (24-hour clock)", ylabel="Mean arrivals per hour")
    ax.set_xticks(range(24))
    ax.legend(frameon=False)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_validation_scores(results, path):
    fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
    labels = results.index.str.replace("_", " ").str.capitalize()
    bars = ax.barh(labels, results["MAE"], color="#267d98")
    ax.bar_label(bars, fmt="%.3f", padding=4)
    ax.invert_yaxis()
    ax.set_xlim(0, results["MAE"].max() * 1.15)
    ax.set(title="One-hour-ahead forecasts | Synthetic validation data",
           xlabel="Mean absolute error (arrivals per hour) · Lower is better")
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    hourly = load_hourly_counts()
    print(f"Hours: {len(hourly):,} | Arrivals: {hourly['actual'].sum():,}")
    print(f"Zero-arrival hours: {hourly['actual'].eq(0).sum():,}")
    for split, period in hourly.groupby("split", sort=False):
        print(split, len(period), period.index.min(), period.index.max())

    train = hourly.loc[hourly["split"] == "train", "actual"]
    valid = hourly.loc[hourly["split"] == "valid", "actual"]
    means = train.groupby(train.index.hour).mean()
    print(f"Training mean: {train.mean():.4f}")
    print(f"Peak hour: {means.idxmax():02d}:00 ({means.max():.4f})")
    print(f"Lowest hour: {means.idxmin():02d}:00 ({means.min():.4f})")
    print(f"Validation arrivals: {valid.sum():,}")
    results = score_validation(valid, forecast_validation(train, valid))
    print(results.round(4))

    reports = Path("reports")
    figures = reports / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    results.round(6).to_csv(reports / "baseline_hourly_results.csv")
    plot_training_pattern(train, figures / "hourly_training_pattern.png")
    plot_validation_scores(results, figures / "hourly_validation_mae.png")


if __name__ == "__main__":
    main()
