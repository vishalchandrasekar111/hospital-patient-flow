"""Retrospective alerts for completed hours, evaluated against simulated events."""

from hashlib import sha256
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import poisson

if __package__:
    from .baseline_hourly import load_hourly_counts
    from .uncertainty_adaptive import FOLDS
else:
    from baseline_hourly import load_hourly_counts
    from uncertainty_adaptive import FOLDS


REPORTS = Path("reports")
SIMULATIONS = Path("data/simulated")
SEEDS = {"development": 1301, "validation": 1302}
RUNS = 20
GAP = 12
ALERT_LIMIT = 0.5
EVENTS = [
    ("spike", 1, 1), ("spike", 3, 1), ("spike", 6, 1), ("spike", 10, 1),
    ("sustained", 1, 3), ("sustained", 2, 6), ("sustained", 3, 4), ("sustained", 5, 8),
    ("gradual", 2, 4), ("gradual", 3, 6), ("gradual", 4, 8), ("gradual", 6, 12),
]
THRESHOLDS = {
    "Poisson bound": [0.90, 0.95, 0.99, 0.998],
    "Poisson tail": [0.05, 0.025, 0.005, 0.001],
    "Residual": [2, 2.5, 3, 4, 5],
    "CUSUM": [3, 4, 5, 6, 8],
}


def expected_counts(train, index):
    means = train.groupby(train.index.hour).mean()
    return pd.Series(index.hour.map(means), index=index)


def development_data(train):
    blocks = []
    for start, end in FOLDS:
        fit = train.loc[train.index < start]
        observed = train.loc[(train.index >= start) & (train.index < end)]
        if fit.index[-1] >= observed.index[0] or observed.index[-1] >= pd.Timestamp("2031-09-01"):
            raise ValueError("Invalid forecast boundary.")
        blocks.append(pd.DataFrame({"original": observed, "expected": expected_counts(fit, observed.index)}))
    development = pd.concat(blocks)
    if not development.index.equals(train.loc["2031-06-01":].index) or len(development) != 2208:
        raise ValueError("Expected June–August development forecasts.")
    return development


def simulate(source, split):
    """Randomize event order and distribute spare hours across the gaps."""
    rng = np.random.default_rng(SEEDS[split])
    records, copies = [], []
    spare = len(source) - sum(duration for _, _, duration in EVENTS) - GAP * (len(EVENTS) + 1)
    for run in range(1, RUNS + 1):
        copy = source.copy()
        copy["split"], copy["run"] = split, run
        copy["event_id"] = ""
        copy["injected"] = 0
        # Random cuts allow a wide range of event times, including night hours.
        cuts = np.sort(rng.integers(0, spare + 1, len(EVENTS)))
        gaps = GAP + np.diff(np.r_[0, cuts, spare])
        pos = gaps[0]
        for number, event in enumerate(rng.permutation(len(EVENTS)), start=1):
            kind, magnitude, duration = EVENTS[event]
            event_id = f"{split}-{run:02d}-{number:02d}"
            times = copy.index[pos:pos + duration]
            additions = np.full(duration, magnitude)
            if kind == "gradual":
                additions = np.ceil(np.arange(1, duration + 1) * magnitude / duration).astype(int)
            copy.loc[times, "event_id"] = event_id
            copy.loc[times, "injected"] = additions
            records.append({
                "split": split, "run": run, "event_id": event_id, "type": kind,
                "magnitude": magnitude, "duration_hours": duration, "start": times[0],
                "end_exclusive": times[-1] + pd.Timedelta(hours=1),
                "original": copy.loc[times, "original"].sum(), "injected": additions.sum(),
                "modified": copy.loc[times, "original"].sum() + additions.sum(),
            })
            pos += duration + gaps[number]
        copy["modified"] = copy["original"] + copy["injected"]
        copy["simulated_label"] = copy["injected"] > 0
        if pos != len(copy) or not copy["simulated_label"].equals(copy["event_id"].ne("")):
            raise ValueError("Invalid simulated event placement.")
        copies.append(copy)
    return copies, pd.DataFrame(records)


def detect(observed, expected, method, threshold):
    """Index denotes hour start. An alert is available one hour later."""
    if method == "Poisson bound":
        return observed > poisson.ppf((1 + threshold) / 2, expected)
    if method == "Poisson tail":
        return poisson.sf(observed - 1, expected) <= threshold
    residual = (observed - expected) / np.sqrt(np.maximum(expected, 0.25))
    if method == "Residual":
        return residual >= threshold
    if method != "CUSUM":
        raise ValueError(method)
    alerts = np.zeros(len(observed), dtype=bool)
    cumulative = 0.0
    for i, value in enumerate(residual):
        cumulative = max(0, cumulative + value - 0.5)
        if cumulative >= threshold:
            alerts[i] = True
            cumulative = 0.0
    return alerts


def score(copy, events, method, threshold):
    alerts = detect(copy["modified"].to_numpy(), copy["expected"].to_numpy(), method, threshold)
    labels = copy["simulated_label"].to_numpy()
    tp = int((alerts & labels).sum())
    fp = int((alerts & ~labels).sum())
    fn = int((~alerts & labels).sum())
    tn = int((~alerts & ~labels).sum())
    hits = copy.loc[alerts & labels, "event_id"]
    first = hits.index.to_series().groupby(hits).min() + pd.Timedelta(hours=1)
    details = events.copy()
    details["method"] = method
    details["first_alert"] = details["event_id"].map(first)
    details["delay_hours"] = (details["first_alert"] - details["start"]) / pd.Timedelta(hours=1)
    details["detected"] = details["first_alert"].notna()
    result = {
        "split": copy["split"].iat[0], "run": copy["run"].iat[0], "method": method,
        "threshold": threshold, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": tp / (tp + fp) if tp + fp else 0, "recall": tp / (tp + fn),
        "f1": 2 * tp / (2 * tp + fp + fn), "fpr": fp / (fp + tn),
        "false_alerts_per_day": fp / (len(copy) / 24),
        "event_rate": details["detected"].mean(), "delay_hours": details["delay_hours"].mean(),
    }
    return result, details, alerts


def evaluate(copies, events, settings):
    rows, details = [], []
    for copy in copies:
        current = events.loc[events["run"] == copy["run"].iat[0]]
        for method, threshold in settings:
            result, detail, alerts = score(copy, current, method, threshold)
            rows.append(result)
            details.append(detail)
            copy[method] = alerts
    return pd.DataFrame(rows), pd.concat(details, ignore_index=True)


def calibrate(source, copies, events):
    candidates = []
    for method, thresholds in THRESHOLDS.items():
        for threshold in thresholds:
            rows, _ = evaluate(copies, events, [(method, threshold)])
            original = detect(source["original"].to_numpy(), source["expected"].to_numpy(), method, threshold)
            candidates.append({
                "method": method, "threshold": threshold, "original_alerts_per_day": original.mean() * 24,
                **rows[["precision", "recall", "f1", "fpr", "false_alerts_per_day", "event_rate",
                        "delay_hours"]].mean().to_dict(),
            })
    results = pd.DataFrame(candidates)
    eligible = results.loc[results[["original_alerts_per_day", "false_alerts_per_day"]].max(axis=1) <= ALERT_LIMIT]
    winners = eligible.sort_values(["event_rate", "f1", "false_alerts_per_day"],
                                   ascending=[False, False, True]).drop_duplicates("method")
    if len(winners) != len(THRESHOLDS):
        raise ValueError("No eligible threshold for a detector.")
    results["selected"] = results.index.isin(winners.index)
    results.to_csv(REPORTS / "surge_calibration.csv", index=False)
    return list(zip(winners["method"], winners["threshold"]))


def summarize(results, details):
    columns = ["precision", "recall", "f1", "fpr", "false_alerts_per_day", "event_rate", "delay_hours"]
    summary = results.groupby(["split", "method", "threshold"])[columns].agg(["mean", "std"])
    summary.columns = ["_".join(col) for col in summary.columns]
    summary.to_csv(REPORTS / "surge_summary.csv")
    breakdown = details.groupby(["split", "method", "type", "magnitude", "duration_hours"]).agg(
        events=("detected", "size"), detected=("detected", "sum"),
        event_rate=("detected", "mean"), delay_hours=("delay_hours", "mean"),
    )
    breakdown.to_csv(REPORTS / "surge_by_event.csv")
    print(summary.round(4).to_string())
    return summary.loc["validation"].reset_index()


def plot_reports(copies, summary):
    figures = REPORTS / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 5), layout="constrained")
    example = copies[0].loc[copies[0]["event_id"] == "validation-01-01"]
    window = copies[0].loc[example.index[0] - pd.Timedelta(hours=12):
                           example.index[-1] + pd.Timedelta(hours=12)]
    ax.axvspan(example.index[0], example.index[-1] + pd.Timedelta(hours=1), color="#f8e1b2",
               label="Simulated event")
    ax.plot(window.index, window["original"], color="#7f8790", label="Original counts")
    ax.plot(window.index, window["modified"], color="#154878", label="Simulated counts")
    ax.plot(window.index, window["expected"], color="#07827d", label="Expected")
    ax.step(window.index, poisson.ppf(0.975, window["expected"]), where="post",
            color="#bc502a", linestyle="--", label="95% upper bound")
    methods = summary["method"].tolist()
    for i, method in enumerate(methods):
        times = window.index[window[method]] + pd.Timedelta(hours=1)
        ax.scatter(times, np.full(len(times), -1 - i), label=method, marker="D", s=32)
    ax.set(title="First simulated September event · Alerts shown at hour close",
           ylabel="Arrivals per hour")
    counts = list(range(0, int(window["modified"].max()) + 2, 2))
    ax.set_yticks(list(range(-len(methods), 0)) + counts, list(reversed(methods)) + counts)
    ax.axhline(-0.5, color="#999999", linewidth=0.8)
    ax.legend(handles=ax.get_legend_handles_labels()[0][:5], loc="upper center",
              bbox_to_anchor=(0.5, -0.15), frameon=False, ncol=5)
    fig.savefig(figures / "surge_example.png", dpi=150)
    plt.close(fig)

    for fields, labels, title, filename in [
        (["precision", "recall", "f1", "event_rate"], ["Precision", "Recall", "F1", "Events detected"],
         "Simulated September detection · Mean ± one scenario SD", "surge_comparison"),
        (["false_alerts_per_day", "delay_hours"], ["Alerts outside events per day", "Delay on detected events (h)"],
         "Simulated September alert burden and delay · Mean ± one scenario SD", "surge_delay_alerts"),
    ]:
        fig, axes = plt.subplots(1, len(fields), figsize=(3.5 * len(fields), 4), layout="constrained")
        for ax, key, label in zip(axes, fields, labels):
            ax.barh(summary["method"], summary[key + "_mean"], xerr=summary[key + "_std"],
                    color="#267d98", capsize=3)
            ax.invert_yaxis()
            ax.set_title(label)
            if key in ("precision", "recall", "f1", "event_rate"):
                ax.set_xlim(0, 1)
        fig.suptitle(title)
        fig.savefig(figures / f"{filename}.png", dpi=150)
        plt.close(fig)


def main():
    REPORTS.mkdir(exist_ok=True)
    SIMULATIONS.mkdir(parents=True, exist_ok=True)
    sources = [Path("data/raw/inpatient_arrivals.csv")]
    processed = Path("data/processed/hourly_features.csv")
    if processed.exists():
        sources.append(processed)
    hashes = [sha256(path.read_bytes()).hexdigest() for path in sources]
    hourly = load_hourly_counts()
    train = hourly.loc[hourly["split"] == "train", "actual"]
    development = development_data(train)
    dev_copies, dev_events = simulate(development, "development")
    settings = calibrate(development, dev_copies, dev_events)
    print("Frozen settings:", settings)

    valid = hourly.loc[hourly["split"] == "valid", "actual"]
    validation = pd.DataFrame({"original": valid, "expected": expected_counts(train, valid.index)})
    if len(valid) != 720 or valid.index[0] != pd.Timestamp("2031-09-01"):
        raise ValueError("Expected September validation only.")
    val_copies, val_events = simulate(validation, "validation")
    events = pd.concat([dev_events, val_events], ignore_index=True)
    events.to_csv(REPORTS / "surge_events.csv", index=False)
    config = pd.DataFrame(EVENTS, columns=["type", "magnitude", "duration_hours"])
    config["development_seed"] = SEEDS["development"]
    config["validation_seed"] = SEEDS["validation"]
    config["runs_per_split"] = RUNS
    config["minimum_gap_hours"] = GAP
    config["alert_limit_per_day"] = ALERT_LIMIT
    config.to_csv(REPORTS / "surge_simulation_config.csv", index=False)
    results, details = [], []
    for split, copies, records in [("development", dev_copies, dev_events),
                                  ("validation", val_copies, val_events)]:
        rows, hits = evaluate(copies, records, settings)
        results.append(rows)
        details.append(hits)
        pd.concat(copies).to_csv(SIMULATIONS / f"surge_{split}.csv", index_label="timestamp")
    results = pd.concat(results, ignore_index=True)
    details = pd.concat(details, ignore_index=True)
    results.to_csv(REPORTS / "surge_detector_results.csv", index=False)
    details[["event_id", "method", "detected", "first_alert", "delay_hours"]].to_csv(
        REPORTS / "surge_event_detections.csv", index=False
    )
    summary = summarize(results, details)
    natural = []
    for method, threshold in settings:
        alerts = detect(valid.to_numpy(), validation["expected"].to_numpy(), method, threshold)
        natural.append({"method": method, "threshold": threshold, "alerts": alerts.sum(),
                        "alerts_per_day": alerts.sum() / 30})
    natural = pd.DataFrame(natural)
    natural.to_csv(REPORTS / "surge_unmodified_september.csv", index=False)
    print(natural.to_string(index=False))
    plot_reports(val_copies, summary)
    if hashes != [sha256(path.read_bytes()).hexdigest() for path in sources]:
        raise ValueError("An input dataset changed during the run.")


if __name__ == "__main__":
    main()
