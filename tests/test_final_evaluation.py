"""Independent checks of the frozen results and the final dashboard view."""

import math
import statistics
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.stats import poisson
from streamlit.testing.v1 import AppTest

import dashboard_data as data
from scripts.final_evaluation import forecasts
from scripts.forecast_specialty import load_counts
from scripts.surge_detection import detect


def read(name):
    return pd.read_csv(data.ROOT / "reports" / f"final_{name}.csv", float_precision="round_trip")


class FinalEvaluationTests(unittest.TestCase):
    def test_forecast_metrics(self):
        points = pd.read_csv("data/final/predictions.csv", parse_dates=["timestamp"])
        reports = read("forecast_metrics")
        self.assertEqual(len(reports), 92)
        for row in reports.itertuples():
            rows = points[(points.period == row.period) & (points.method == row.method)]
            if row.month != "overall":
                rows = rows[rows.timestamp.dt.month_name() == row.month]
            if row.series != "specialties_pooled":
                rows = rows[rows.series == row.series]
            errors = [abs(a - p) for a, p in zip(rows.actual, rows.point)]
            self.assertEqual(len(errors), row.n)
            self.assertEqual(sum(rows.actual), row.arrivals)
            self.assertAlmostEqual(statistics.mean(errors), row.mae)
            self.assertAlmostEqual(math.sqrt(statistics.mean(x*x for x in errors)), row.rmse)
            self.assertAlmostEqual(sum(errors)/sum(rows.actual), row.wape)
        for method, total in [("top_down_7day", "moving_avg_7"), ("top_down", "hour_of_day")]:
            allocated = points[points.method == method].groupby("timestamp").point.sum()
            reference = points[points.method == total].set_index("timestamp").point
            np.testing.assert_allclose(allocated, reference)
        previous = pd.read_csv("reports/baseline_daily_results.csv").query("split == 'test'").set_index("model")
        for name in ["train_mean", "moving_avg_7"]:
            result = reports.query("month == 'overall' and method == @name").iloc[0]
            np.testing.assert_allclose(result[["mae", "rmse", "wape"]].astype(float).round(3),
                                       previous.loc[name, ["MAE", "RMSE", "WAPE"]].astype(float))

    def test_chronology_and_leakage(self):
        for period, (counts, labels) in load_counts().items():
            actual, pred = forecasts(counts, labels, period)
            self.assertEqual(len(actual), 92 if period == "daily" else 2208)
            self.assertEqual(actual.index[0], pd.Timestamp("2031-10-01"))
            self.assertEqual(actual.total.sum(), 3665)
            changed = counts.copy()
            cut = actual.index[len(actual)//2]
            changed.loc[cut:] += 100
            _, repeated = forecasts(changed, labels, period)
            for method in pred:
                pd.testing.assert_frame_equal(pred[method].loc[:cut], repeated[method].loc[:cut])
                if period == "hourly":
                    pd.testing.assert_frame_equal(pred[method], repeated[method])
            if period == "daily":
                rolling = pred["moving_avg_7"].total
                for timestamp in actual.index:
                    past = counts.loc[counts.index < timestamp].tail(7).sum(axis=1)
                    self.assertAlmostEqual(rolling.loc[timestamp], statistics.mean(past))

    def test_intervals(self):
        bounds = pd.read_csv("data/final/intervals.csv")
        self.assertEqual(len(bounds), 41676)
        self.assertTrue(bounds.lower.ge(0).all() and bounds.upper.ge(bounds.lower).all())
        self.assertTrue(all(pd.api.types.is_integer_dtype(bounds[col]) for col in ("lower", "upper")))
        alpha = (100 - bounds.level_pct) / 100
        np.testing.assert_array_equal(bounds.lower, poisson.ppf(alpha / 2, bounds.point))
        np.testing.assert_array_equal(bounds.upper, poisson.ppf(1 - alpha / 2, bounds.point))
        for field, direction in [("lower", -1), ("upper", 1)]:
            pivot = bounds.pivot(index=["period", "series", "method", "timestamp"],
                                 columns="level_pct", values=field)
            self.assertTrue((np.diff(pivot, axis=1) * direction >= 0).all())
        metrics = read("interval_metrics")
        self.assertEqual(len(metrics), 45)
        for row in metrics.itertuples():
            group = bounds[(bounds.period == row.period) & (bounds.method == row.method)
                           & (bounds.level_pct == row.level_pct)]
            group = group[group.series != "total"] if row.series == "specialties_pooled" else group[group.series == row.series]
            below = sum(group.actual < group.lower)
            above = sum(group.actual > group.upper)
            self.assertEqual((below, above), (row.lower_misses, row.upper_misses))
            self.assertEqual(len(group), row.n)
            coverage = 100 * (row.n - below - above) / row.n
            self.assertAlmostEqual(coverage, row.coverage_pct)
            self.assertAlmostEqual(coverage - row.level_pct, row.gap_pp)
            self.assertAlmostEqual(statistics.mean(group.upper - group.lower), row.mean_width)
            penalties = [max(l-y, y-u, 0) for l, y, u in zip(group.lower, group.actual, group.upper)]
            self.assertAlmostEqual(row.mean_width + 200 * statistics.mean(penalties) /
                                   (100-row.level_pct), row.mean_interval_score)

    def test_simulations(self):
        copies = pd.read_csv("data/final/simulations.csv", parse_dates=["timestamp"])
        runs = read("surge_runs")
        events = read("surge_events")
        self.assertEqual(len(events), 240)
        self.assertEqual(len(runs), 80)
        for run, frame in copies.groupby("run"):
            self.assertEqual(len(frame), 2208)
            self.assertEqual(frame.injected.sum(), 167)
            self.assertEqual(frame.simulated_label.sum(), 55)
            self.assertTrue((frame.original + frame.injected == frame.modified).all())
            labels = frame.simulated_label
            for row in runs[runs.run == run].itertuples():
                flags = frame[row.method]
                tp, fp, fn = sum(flags & labels), sum(flags & ~labels), sum(~flags & labels)
                self.assertEqual((tp, fp, fn), (row.tp, row.fp, row.fn))
                self.assertAlmostEqual(tp / sum(flags), row.precision)
                self.assertAlmostEqual(tp / sum(labels), row.recall)
                self.assertAlmostEqual(2*tp / (2*tp+fp+fn), row.f1)
                self.assertAlmostEqual(fp / 92, row.false_alerts_per_day)
                self.assertAlmostEqual(fp / sum(~labels), row.fpr)
                first = frame[flags & labels].groupby("event_id").timestamp.min()
                starts = pd.to_datetime(events.set_index("event_id").loc[first.index, "start"])
                self.assertAlmostEqual(len(first)/12, row.event_rate)
                self.assertAlmostEqual(1 + (first-starts).dt.total_seconds().mean()/3600, row.delay_hours)
                changed = frame.modified.to_numpy().copy()
                changed[500:] += 50
                np.testing.assert_array_equal(detect(changed, frame.expected.to_numpy(), row.method,
                                                     row.threshold)[:500], flags.iloc[:500])
        for row in read("surge_summary").itertuples():
            subset = runs[runs.method == row.method]
            for key in ["precision", "recall", "f1", "fpr", "false_alerts_per_day", "event_rate", "delay_hours"]:
                self.assertAlmostEqual(statistics.mean(subset[key]), getattr(row, key + "_mean"))
                self.assertAlmostEqual(statistics.stdev(subset[key]), getattr(row, key + "_std"))

    def test_final_dashboard(self):
        app = AppTest.from_file(str(data.ROOT / "app.py"), default_timeout=90).run()
        app.sidebar.radio[0].set_value("Model Performance").run()
        app.radio[0].set_value("Final test").run()
        self.assertEqual(len(app.dataframe[0].value), 2)
        app.radio[2].set_value("Hourly").run()
        app.selectbox[0].set_value("December").run()
        self.assertEqual(len(app.dataframe[0].value), 3)
        app.selectbox[1].set_value("unknown").run()
        self.assertEqual(len(app.dataframe[0].value), 1)
        app.radio[1].set_value("Intervals").run()
        app.select_slider[0].set_value(95).run()
        self.assertFalse(app.exception)
        app.radio[1].set_value("Simulated surges").run()
        self.assertEqual(len(app.dataframe[1].value), 4)
        self.assertFalse(app.exception or app.error)
        with patch.object(data, "REPORTS", Path("missing_reports")):
            app.run()
            self.assertIn("final_surge_summary.csv", app.error[0].value)
        with patch.object(data, "RAW", Path("missing_raw.csv")):
            app.sidebar.radio[0].set_value("Overview").run()
            app.checkbox[0].check().run()
            self.assertFalse(app.exception or app.error)
            self.assertEqual(app.metric[0].value, "7,729")
