"""Read-only access to the training and validation data used by the dashboard."""

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from scripts.surge_detection import detect


ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data/raw/inpatient_arrivals.csv"
REPORTS = ROOT / "reports"


@st.cache_data(show_spinner=False)
def read_csv(path, modified_ns):
    # The modification time invalidates cached data after report regeneration.
    frame = pd.read_csv(path, float_precision="round_trip")
    if frame.empty:
        raise ValueError(f"Empty file {path.name}")
    if "timestamp" in frame:
        frame["timestamp"] = pd.to_datetime(frame["timestamp"])
        if not frame["timestamp"].between("2031-09-01", "2031-09-30 23:00").all():
            raise ValueError(f"Expected September validation timestamps in {path.name}")
    return frame


def report(name):
    path = REPORTS / f"{name}.csv"
    return read_csv(path, path.stat().st_mtime_ns)


@st.cache_data(show_spinner=False)
def historical_counts(path, modified_ns):
    raw = pd.read_csv(path, usecols=["arrival_datetime", "training_validation_test", "specialty"])
    data = raw.loc[raw.training_validation_test.isin(["train", "valid"])].copy()
    data["arrival_datetime"] = pd.to_datetime(data["arrival_datetime"])
    data["specialty"] = data["specialty"].fillna("unknown")
    train = data.loc[data.training_validation_test == "train"]
    valid = data.loc[data.training_validation_test == "valid"]
    if not train.arrival_datetime.between("2031-03-01", "2031-08-31 23:59:59").all():
        raise ValueError("Unexpected training dates")
    if not valid.arrival_datetime.between("2031-09-01", "2031-09-30 23:59:59").all():
        raise ValueError("Unexpected validation dates")
    index = pd.date_range("2031-03-01", periods=4416, freq="h")
    hourly = train.arrival_datetime.dt.floor("h").value_counts().reindex(index, fill_value=0)
    return hourly.groupby(hourly.index.hour).mean(), train.specialty.value_counts(), len(valid)


def history():
    if not RAW.exists() and st.checkbox("Use saved training aggregates instead of the local dataset"):
        profile = report("final_training_profile").set_index("hour")
        specialties = report("specialty_training_summary").set_index("specialty").arrivals
        if len(profile) != 24 or profile.arrivals.sum() != specialties.sum():
            raise ValueError("Inconsistent training aggregates.")
        validation = intervals("daily", "total", 90)
        return profile.arrivals / profile.days, specialties, validation.actual.sum()
    return historical_counts(RAW, RAW.stat().st_mtime_ns)


def intervals(period, series, level, method="adaptive_poisson"):
    frame = report("adaptive_validation_intervals")
    result = frame.loc[(frame.period == period) & (frame.series == series)
                       & (frame.level_pct == level) & (frame.method == method)]
    result = result.set_index("timestamp").sort_index()
    if len(result) != (30 if period == "daily" else 720) or not result.index.is_unique:
        raise ValueError("Incomplete validation intervals. Regenerate the adaptive uncertainty report.")
    return result


def simulate_event(frame, start, kind, magnitude, duration, method, threshold):
    """Return a fresh simulation. Timestamps indicate the beginning of each hour."""
    if kind not in ("Sudden", "Sustained", "Gradual") or magnitude < 1 or duration < 1:
        raise ValueError("Choose a valid event type, positive magnitude and duration.")
    if kind == "Sudden":
        duration = 1
    if start not in frame.index or frame.index.get_loc(start) + duration > len(frame):
        raise ValueError("The whole event must fit in September. Choose an earlier start or shorter duration.")
    result = frame[["actual", "point", "upper"]].copy()
    result["injected"] = 0
    hours = pd.date_range(start, periods=duration, freq="h")
    additions = np.full(duration, magnitude)
    if kind == "Gradual":
        additions = np.ceil(np.arange(1, duration + 1) * magnitude / duration).astype(int)
    result.loc[hours, "injected"] = additions
    result["modified"] = result.actual + result.injected
    result["alert"] = detect(result.modified.to_numpy(), result.point.to_numpy(), method, threshold)
    result["original_alert"] = detect(result.actual.to_numpy(), result.point.to_numpy(), method, threshold)
    return result
