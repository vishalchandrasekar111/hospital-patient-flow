"""Evaluate count intervals on September using only March–August for calibration."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import poisson

if __package__:
    from .forecast_specialty import load_counts, rolling_daily_total
else:
    from forecast_specialty import load_counts, rolling_daily_total


REPORTS = Path("reports")
LEVELS = (80, 90, 95)
METHODS = ("adaptive_poisson", "empirical", "conformal_style")
FOLDS = [("2031-06-01", "2031-07-01"), ("2031-07-01", "2031-08-01"),
         ("2031-08-01", "2031-09-01")]
LABELS = {"adaptive_poisson": "Adaptive Poisson", "empirical": "Empirical",
          "conformal_style": "Conformal-style", "fixed_poisson": "Fixed Poisson"}


def point_forecasts(train, observed, period):
    """Only the daily total needs previous observations from the forecast period."""
    if period == "daily":
        predictions = pd.DataFrame([train.mean()] * len(observed), index=observed.index)
        predictions["total"] = rolling_daily_total(train, observed)
    else:
        totals = train.sum(axis=1)
        by_hour = totals.groupby(train.index.hour).mean()
        point = pd.Series(observed.index.hour.map(by_hour), index=observed.index)
        shares = train.sum() / totals.sum()
        predictions = pd.DataFrame(np.outer(point, shares), index=observed.index, columns=train.columns)
        predictions["total"] = point
    return predictions


def with_total(counts):
    return counts.assign(total=counts.sum(axis=1))


def calibration_errors(train, period):
    errors = []
    for start, end in FOLDS:
        fit = train.loc[train.index < start]
        held_out = train.loc[(train.index >= start) & (train.index < end)]
        if fit.index[-1] >= held_out.index[0] or held_out.index[-1] >= pd.Timestamp("2031-09-01"):
            raise ValueError("Invalid calibration boundary.")
        predicted = point_forecasts(fit, held_out, period)
        errors.append(with_total(held_out) - predicted)
    residuals = pd.concat(errors)
    if not residuals.index.equals(train.loc["2031-06-01":].index):
        raise ValueError("Calibration must cover June through August exactly once.")
    return residuals


def calibrate(errors, level):
    """Signed empirical tails and a finite-sample absolute-error order statistic."""
    alpha = (100 - level) / 100
    lo, hi = np.quantile(errors, [alpha / 2, 1 - alpha / 2])
    rank = int(np.ceil((len(errors) + 1) * level / 100))
    if rank > len(errors):
        raise ValueError("Too few calibration observations for this level.")
    radius = np.sort(np.abs(errors))[rank - 1]
    return lo, hi, rank, radius


def count_bounds(point, lo, hi):
    # A narrow interval around a small fractional rate may contain no integer.
    # Round both endpoints monotonically to the nearest feasible count.
    lower = np.maximum(0, np.rint(point + lo)).astype(int)
    upper = np.maximum(0, np.rint(point + hi)).astype(int)
    return lower, upper


def build_intervals(train, valid, period):
    errors = calibration_errors(train, period)
    points = point_forecasts(train, valid, period)
    calibration, intervals = [], []
    for series in points:
        point = points[series].to_numpy()
        for level in LEVELS:
            lo, hi, rank, radius = calibrate(errors[series], level)
            calibration.append({
                "period": period, "series": series, "level_pct": level,
                "start": errors.index.min(), "end": errors.index.max(), "n": len(errors),
                "mean_error": errors[series].mean(), "empirical_lo": lo, "empirical_hi": hi,
                "conformal_rank": rank, "conformal_radius": radius,
            })
            bounds = {
                "adaptive_poisson": poisson.interval(level / 100, point),
                "empirical": count_bounds(point, lo, hi),
                "conformal_style": count_bounds(point, -radius, radius),
            }
            if period == "daily" and series == "total":
                fixed = np.full(len(point), train.sum(axis=1).mean())
                bounds["fixed_poisson"] = poisson.interval(level / 100, fixed)
            for method, (lower, upper) in bounds.items():
                intervals.append(pd.DataFrame({
                    "period": period, "series": series, "timestamp": valid.index,
                    "method": method, "level_pct": level,
                    "point": fixed if method == "fixed_poisson" else point,
                    "lower": lower.astype(int), "upper": upper.astype(int),
                }))
    return pd.DataFrame(calibration), pd.concat(intervals, ignore_index=True)


def verify_bounds(intervals):
    if (intervals["lower"] < 0).any() or (intervals["upper"] < intervals["lower"]).any():
        raise ValueError("Invalid count interval.")
    keys = ["period", "series", "timestamp", "method"]
    for column, direction in [("lower", -1), ("upper", 1)]:
        levels = intervals.pivot(index=keys, columns="level_pct", values=column)
        if levels.isna().any().any() or (levels.diff(axis=1) * direction < 0).any().any():
            raise ValueError("Intervals must be complete and nested.")


def evaluate(intervals):
    rows = []
    # Pool specialty observations, without adding bounds across specialties.
    pooled = intervals.loc[intervals["series"] != "total"].assign(series="specialties_pooled")
    data = pd.concat([intervals, pooled], ignore_index=True)
    for (period, series, method, level), group in data.groupby(
        ["period", "series", "method", "level_pct"], sort=False
    ):
        below = (group["lower"] - group["actual"]).clip(lower=0)
        above = (group["actual"] - group["upper"]).clip(lower=0)
        width = group["upper"] - group["lower"]
        coverage = 100 * ((below == 0) & (above == 0)).mean()
        score = width + 2 * (below + above) / ((100 - level) / 100)
        rows.append({
            "period": period, "series": series, "method": method, "level_pct": level,
            "n": len(group), "coverage_pct": coverage, "gap_pp": coverage - level,
            "mean_width": width.mean(), "lower_misses": (below > 0).sum(),
            "upper_misses": (above > 0).sum(), "mean_interval_score": score.mean(),
        })
    return pd.DataFrame(rows)


def plot_forecasts(intervals, figures):
    fig, axes = plt.subplots(2, 2, figsize=(13, 7), layout="constrained")
    for ax, (period, series) in zip(axes.flat, [
        ("daily", "total"), ("hourly", "total"), ("daily", "medical"), ("hourly", "paediatric")
    ]):
        data = intervals.loc[(intervals["period"] == period) & (intervals["series"] == series)
                             & (intervals["method"] == "adaptive_poisson") & (intervals["level_pct"] == 90)]
        if period == "hourly":
            data = data.iloc[:72]
        ax.fill_between(data["timestamp"], data["lower"], data["upper"], color="#b8dfea",
                        label="90% Poisson interval")
        ax.plot(data["timestamp"], data["point"], color="#007482", label="Expected arrivals")
        ax.scatter(data["timestamp"], data["actual"], color="#253245", s=14, label="Observed", zorder=3)
        ax.set_title(f"{period.capitalize()} · {series} · September {'1–3' if period == 'hourly' else '1–30'}")
        ax.set_ylabel("Arrivals")
        ax.tick_params(axis="x", labelrotation=20)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False)
    fig.savefig(figures / "adaptive_interval_forecasts.png", dpi=150)
    plt.close(fig)


def plot_comparisons(metrics, figures):
    for column, title, name in [
        ("coverage_pct", "Observed coverage (%)", "coverage"),
        ("mean_width", "Average width (arrivals)", "width"),
        ("mean_interval_score", "Mean interval score · Lower is better", "score"),
    ]:
        fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
        for ax, (period, series) in zip(axes.flat, [
            ("daily", "total"), ("hourly", "total"),
            ("daily", "specialties_pooled"), ("hourly", "specialties_pooled")
        ]):
            data = metrics.loc[(metrics["period"] == period) & (metrics["series"] == series)]
            if column == "coverage_pct":
                ax.plot(LEVELS, LEVELS, color="gray", linestyle=":", label="Nominal")
            for method, group in data.groupby("method", sort=False):
                ax.plot(group["level_pct"], group[column], marker="o", label=LABELS[method])
            ax.set(title=f"{period.capitalize()} · {series.replace('_', ' ')}",
                   xlabel="Nominal coverage (%)", xticks=LEVELS)
            ax.grid(alpha=0.2)
        fig.suptitle(f"{title} | September validation")
        handles, labels = axes[0, 0].get_legend_handles_labels()
        fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False)
        fig.savefig(figures / f"adaptive_interval_{name}.png", dpi=150)
        plt.close(fig)


def main():
    calibrations, forecasts = [], []
    for period, (counts, splits) in load_counts().items():
        train = counts.loc[splits == "train"]
        valid = counts.loc[splits == "valid"]
        if train.index[-1] >= pd.Timestamp("2031-09-01") or valid.index[0] != pd.Timestamp("2031-09-01"):
            raise ValueError("Unexpected split boundary.")
        calibration, intervals = build_intervals(train, valid, period)
        verify_bounds(intervals)
        actual = with_total(valid).rename_axis("timestamp").rename_axis("series", axis=1).stack()
        intervals = intervals.join(actual.rename("actual"), on=["timestamp", "series"])
        calibrations.append(calibration)
        forecasts.append(intervals)
    predictions = pd.concat(forecasts, ignore_index=True)
    metrics = evaluate(predictions)
    figures = REPORTS / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    pd.concat(calibrations).to_csv(REPORTS / "adaptive_calibration.csv", index=False)
    predictions.to_csv(REPORTS / "adaptive_validation_intervals.csv", index=False)
    metrics.to_csv(REPORTS / "adaptive_interval_metrics.csv", index=False)
    plot_forecasts(predictions, figures)
    plot_comparisons(metrics, figures)
    print(metrics.loc[metrics["series"].isin(["total", "specialties_pooled"])].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
