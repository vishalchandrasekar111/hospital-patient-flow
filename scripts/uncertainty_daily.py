from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import poisson


def load_daily_counts():
    arrivals = pd.read_csv(
        "data/raw/inpatient_arrivals.csv", parse_dates=["arrival_datetime"]
    )
    arrivals["date"] = arrivals["arrival_datetime"].dt.normalize()
    by_day = arrivals.groupby("date")
    daily = by_day.size().rename("actual").to_frame()
    daily["split"] = by_day["training_validation_test"].first()

    # A missing day has no split label, so assigning it to a split would be a guess.
    calendar = pd.date_range(daily.index.min(), daily.index.max())
    if not daily.index.equals(calendar):
        raise ValueError("Missing calendar days in the arrivals data.")
    if by_day["training_validation_test"].nunique(dropna=False).ne(1).any():
        raise ValueError("Each day must have exactly one split label.")
    order = daily["split"].map({"train": 0, "valid": 1, "test": 2})
    if order.isna().any() or not order.is_monotonic_increasing or order.nunique() != 3:
        raise ValueError("Expected chronological train, valid and test splits.")
    return daily


def interval_metrics(daily, mean):
    rows = []
    for level in [0.80, 0.90, 0.95]:
        lower, upper = map(int, poisson.interval(level, mean))
        for split in ["valid", "test"]:
            actual = daily.loc[daily["split"] == split, "actual"]
            covered = actual.between(lower, upper)
            rows.append({
                "level_pct": int(level * 100),
                "split": split,
                "predicted_arrivals": round(mean, 2),
                "lower": lower,
                "upper": upper,
                "width": upper - lower,
                "days_covered": covered.sum(),
                "days": len(actual),
                "coverage_pct": round(100 * covered.mean(), 2),
            })
    return pd.DataFrame(rows)


def plot_intervals(daily, mean, results, path):
    evaluation = daily.loc[daily["split"] != "train"]
    fig, ax = plt.subplots(figsize=(12, 5), layout="constrained")
    # Draw the widest band first so all three intervals remain visible.
    bands = results.loc[results["split"] == "valid"].sort_values("level_pct", ascending=False)
    for band, color in zip(bands.itertuples(), ["#dceef8", "#a5d5ed", "#65b6df"]):
        ax.fill_between(
            evaluation.index, band.lower, band.upper, color=color,
            label=f"{band.level_pct}% ({band.lower}–{band.upper})",
        )
    ax.axhline(mean, color="#16466b", linestyle="--", label=f"Training mean ({mean:.2f})")
    ax.scatter(evaluation.index, evaluation["actual"], s=18, color="#192c3e",
               label="Observed arrivals", zorder=3)
    boundary = evaluation.index[evaluation["split"] == "test"][0] - pd.Timedelta(hours=12)
    ax.axvline(boundary, color="#687580", linewidth=1)
    for split, label in [("valid", "Validation"), ("test", "Test")]:
        dates = evaluation.index[evaluation["split"] == split]
        midpoint = dates[0] + (dates[-1] - dates[0]) / 2
        ax.text(midpoint, 0.96, label, transform=ax.get_xaxis_transform(), ha="center")
    half_day = pd.Timedelta(hours=12)
    ax.set_xlim(evaluation.index[0] - half_day, evaluation.index[-1] + half_day)
    ax.set_ylim(top=max(evaluation["actual"].max(), bands["upper"].max()) + 7)
    ax.set_title("Daily inpatient arrivals and Poisson prediction intervals | Synthetic data")
    ax.set_ylabel("Inpatient arrivals per day")
    ax.set_xlabel(f"Date in {evaluation.index[0].year}")
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=5, frameon=False)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main():
    daily = load_daily_counts()
    mean = daily.loc[daily["split"] == "train", "actual"].mean()
    results = interval_metrics(daily, mean)
    reports = Path("reports")
    (reports / "figures").mkdir(parents=True, exist_ok=True)
    results.to_csv(reports / "uncertainty_daily_results.csv", index=False)
    plot_intervals(daily, mean, results, reports / "figures/daily_prediction_intervals.png")
    print(results.to_string(index=False))


if __name__ == "__main__":
    main()
