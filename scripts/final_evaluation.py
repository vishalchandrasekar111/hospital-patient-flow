"""Run from the repository root with python -m scripts.final_evaluation."""

from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import poisson

from scripts import surge_detection as surge
from scripts.forecast_specialty import load_counts, score
from scripts.train_hourly_models import GROUPS, build_features
from scripts.tune_hourly_models import BASELINE, configurations, fit_predict
from scripts.uncertainty_adaptive import LEVELS, evaluate, point_forecasts, verify_bounds, with_total


REPORTS = Path("reports")
RAW = Path("data/raw/inpatient_arrivals.csv")
CHALLENGER = "LightGBM A d4 leaves10"
TEST_SEED = 1503
PERIODS = ("overall", "October", "November", "December")


def forecasts(counts, labels, period):
    train = counts.loc[labels == "train"]
    test = counts.loc[labels == "test"]
    history = counts.loc[labels == "valid"]
    if not test.index.equals(pd.date_range("2031-10-01", periods=92 if period == "daily" else 2208,
                                           freq="D" if period == "daily" else "h")):
        raise ValueError("Unexpected final timeline")
    # September supplies the first rolling window, never fitted parameters.
    points = point_forecasts(train, pd.concat([history, test]), period).loc[test.index]
    actual = with_total(test)
    methods = {}
    if period == "daily":
        methods["moving_avg_7"] = points[["total"]]
        methods["train_mean"] = pd.DataFrame({"total": train.sum(axis=1).mean()}, index=test.index)
        methods["specialty_mean"] = points[test.columns]
        shares = train.sum() / train.to_numpy().sum()
        methods["top_down_7day"] = pd.DataFrame(np.outer(points.total, shares),
                                                index=test.index, columns=test.columns)
        np.testing.assert_allclose(methods["top_down_7day"].sum(axis=1), points.total)
    else:
        methods["hour_of_day"] = points[["total"]]
        methods["top_down"] = points[test.columns]
        np.testing.assert_allclose(methods["top_down"].sum(axis=1), points.total)
        eligible = train.sum(axis=1).iloc[168:]
        if len(eligible) != 4248:
            raise ValueError("Unexpected matched training sample")
        fit = build_features(train.sum(axis=1)).loc[eligible.index, GROUPS["A"]].copy()
        fit["target"] = eligible
        # Calendar inputs need only the future timestamps.
        future = build_features(pd.Series(0, index=test.index))[GROUPS["A"]]
        configs = configurations()
        for method, name in [("hour_of_day_matched", BASELINE), ("lightgbm", CHALLENGER)]:
            _, predicted = fit_predict(configs[name], fit, future)
            methods[method] = pd.DataFrame({"total": predicted}, index=test.index)
    return actual, methods


def forecast_results(period, actual, methods):
    rows, predictions = [], []
    for method, values in methods.items():
        if not np.isfinite(values).all().all() or (values < 0).any().any():
            raise ValueError("Invalid point forecast")
        for series in values:
            predictions.append(pd.DataFrame({
                "period": period, "method": method, "timestamp": values.index,
                "series": series, "actual": actual[series], "point": values[series],
            }))
        for month in PERIODS:
            subset = values if month == "overall" else values.loc[values.index.month_name() == month]
            observed = actual.loc[subset.index, subset.columns]
            for series in subset:
                rows.append({"period": period, "month": month, "method": method, "series": series,
                             "n": len(subset), **score(observed[series], subset[series])})
            if "total" not in subset:
                rows.append({"period": period, "month": month, "method": method,
                             "series": "specialties_pooled", "n": subset.size,
                             **score(observed.stack(), subset.stack())})
    return pd.DataFrame(rows), pd.concat(predictions, ignore_index=True)


def poisson_results(predictions):
    selected = predictions.loc[predictions.method.isin(
        ["moving_avg_7", "train_mean", "hour_of_day", "specialty_mean", "top_down"]
    )].copy()
    selected["method"] = np.where(selected.method == "train_mean", "fixed_poisson", "adaptive_poisson")
    frames = []
    for level in LEVELS:
        lower, upper = poisson.interval(level / 100, selected.point)
        frames.append(selected.assign(level_pct=level, lower=lower.astype(int), upper=upper.astype(int)))
    bounds = pd.concat(frames, ignore_index=True)
    verify_bounds(bounds)
    return evaluate(bounds), bounds


def surge_results(hourly):
    source = hourly.set_index("timestamp")[["actual", "point"]].rename(
        columns={"actual": "original", "point": "expected"}
    )
    frozen = pd.read_csv(REPORTS / "surge_calibration.csv").query("selected")
    settings = list(zip(frozen.method, frozen.threshold))
    if dict(settings) != {"Poisson bound": .95, "Poisson tail": .025, "Residual": 2.5, "CUSUM": 3}:
        raise ValueError("Unexpected detector settings")
    surge.SEEDS["test"] = TEST_SEED
    copies, events = surge.simulate(source, "test")
    results, decisions = surge.evaluate(copies, events, settings)
    columns = ["precision", "recall", "f1", "fpr", "false_alerts_per_day", "event_rate", "delay_hours"]
    summary = results.groupby(["method", "threshold"])[columns].agg(["mean", "std"])
    summary.columns = ["_".join(col) for col in summary.columns]
    summary = summary.reset_index()
    natural = []
    for method, threshold in settings:
        flags = surge.detect(source.original.to_numpy(), source.expected.to_numpy(), method, threshold)
        natural.append({"method": method, "alerts": flags.sum(), "alerts_per_day": flags.sum() / 92})
    return {"surge_runs": results, "surge_summary": summary, "surge_unmodified": pd.DataFrame(natural),
            "surge_events": events, "surge_decisions": decisions}, copies


def main():
    original_hash = sha256(RAW.read_bytes()).hexdigest()
    if original_hash != "31858d1e82fedcd9486b0a67a4251abf7707136e4b0f8e565f6c2f696a868521":
        raise ValueError("Raw file differs from the frozen dataset. Check docs/evaluation_protocol.md.")
    results, predictions = [], []
    data = load_counts()
    for period, (counts, labels) in data.items():
        actual, methods = forecasts(counts, labels, period)
        scores, detail = forecast_results(period, actual, methods)
        results.append(scores)
        predictions.append(detail)
    points = pd.concat(predictions, ignore_index=True)
    metrics = pd.concat(results, ignore_index=True)
    uncertainty, bounds = poisson_results(points)
    simulations, copies = surge_results(points.loc[points.method == "hour_of_day"])
    outputs = {"forecast_metrics": metrics, "interval_metrics": uncertainty, **simulations}
    # The public-facing overview needs only aggregate training counts.
    counts, labels = data["hourly"]
    train = counts.loc[labels == "train"].sum(axis=1)
    profile = train.groupby(train.index.hour).sum().rename("arrivals").rename_axis("hour")
    outputs["training_profile"] = profile.reset_index().assign(days=184)
    for name, frame in outputs.items():
        frame.to_csv(REPORTS / f"final_{name}.csv", index=False)
    # Keep detailed hourly observations and simulated copies local.
    local = Path("data/final")
    local.mkdir(parents=True, exist_ok=True)
    points.to_csv(local / "predictions.csv", index=False)
    bounds.to_csv(local / "intervals.csv", index=False)
    pd.concat(copies).to_csv(local / "simulations.csv", index_label="timestamp")
    if sha256(RAW.read_bytes()).hexdigest() != original_hash:
        raise ValueError("Raw file changed")
    print(metrics.query("month == 'overall'").round(5).to_string(index=False))
    print(uncertainty.query("series in ['total', 'specialties_pooled']").round(4).to_string(index=False))
    print(simulations["surge_summary"].round(4).to_string(index=False))
    print(simulations["surge_unmodified"].to_string(index=False))


if __name__ == "__main__":
    main()
