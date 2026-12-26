"""Run from the project root with python -m unittest discover -s tests."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from scipy.stats import poisson
from streamlit.testing.v1 import AppTest

import dashboard_data as data
from scripts.surge_detection import detect


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(data.ROOT / "app.py"), default_timeout=90).run()

    def check(self):
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertFalse(self.app.error)

    def page(self, name):
        self.app.sidebar.radio[0].set_value(name)
        self.check()

    def choose(self, label, value):
        widget = next(w for w in self.app.selectbox if w.label == label)
        widget.set_value(value)
        self.check()

    def test_overview_and_forecasts(self):
        training = data.report("specialty_training_summary")
        self.assertEqual(self.app.metric[0].value, f"{training.arrivals.sum():,}")
        self.choose("September date", pd.Timestamp("2031-09-30"))
        self.choose("Hour starting", 23)
        self.page("Patient Arrival Forecasting")
        for period in ["Daily", "Hourly"]:
            self.app.radio[0].set_value(period)
            self.check()
            self.choose("September date", pd.Timestamp("2031-09-30"))
            if period == "Hourly":
                self.choose("Hour starting", 23)
            for level in (80, 90, 95):
                self.app.select_slider[0].set_value(level)
                self.check()
                rows = data.intervals(period.lower(), "total", level)
                lo, hi = poisson.interval(level / 100, rows.point)
                np.testing.assert_array_equal(rows.lower, lo)
                np.testing.assert_array_equal(rows.upper, hi)
                last = rows.iloc[-1]
                self.assertEqual(self.app.metric[0].value, f"{last.point:.2f}")
                self.assertEqual(self.app.metric[2].value, f"{last.lower}–{last.upper}")

    def test_specialty_filters_and_reconciliation(self):
        self.page("Specialty Forecasting")
        predictions = data.report("specialty_validation_predictions")
        for period in ["Daily", "Hourly"]:
            self.app.radio[0].set_value(period)
            self.check()
            for method in predictions.loc[predictions.period == period.lower(), "method"].unique():
                self.choose("Forecast method", method)
                if method.startswith("top_down") or method == "poisson_reconciled":
                    subset = predictions.query("period == @period.lower() and method == @method")
                    groups = subset.groupby("timestamp")
                    np.testing.assert_allclose(groups.predicted.sum(), groups.total_reference.first())
                    self.assertEqual(self.app.metric[3].value, "0.000")
            self.app.multiselect[0].set_value(["unknown"])
            self.check()
            self.app.multiselect[0].set_value([])
            self.check()
            self.assertTrue(self.app.info)
            self.app.multiselect[0].set_value(self.app.multiselect[0].options)
            self.check()

    def test_uncertainty(self):
        self.page("Uncertainty Analysis")
        self.choose("Interval method", "fixed_poisson")
        self.assertEqual(self.app.metric[1].value, "21.00")
        for period in ["Daily", "Hourly"]:
            self.app.radio[0].set_value(period)
            self.check()
            for name in ["medical", "surgical", "haem/onc", "paediatric", "unknown", "total"]:
                self.choose("Series", name)
            for method in ["empirical", "conformal_style", "adaptive_poisson"]:
                self.choose("Interval method", method)
            for level in [80, 90, 95]:
                self.app.select_slider[0].set_value(level)
                self.check()
                frame = data.intervals(period.lower(), "total", level)
                coverage = frame.actual.between(frame.lower, frame.upper).mean()
                self.assertEqual(self.app.metric[0].value, f"{coverage:.2%}")

    def test_simulation_and_hour_close(self):
        self.page("Patient Surge Detection")
        frame = data.intervals("hourly", "total", 95)
        original = frame.copy()
        start = pd.Timestamp("2031-09-03 12:00")
        for method, threshold in [("Poisson bound", .95), ("CUSUM", 3), ("Residual", 2.5)]:
            self.choose("Detector", method)
            for kind in ["Sudden", "Sustained", "Gradual"]:
                self.choose("Simulated event type", kind)
                self.app.slider[0].set_value(8)
                duration = 1
                if kind != "Sudden":
                    duration = 4
                    self.app.slider[1].set_value(duration)
                self.check()
                copy = data.simulate_event(frame, start, kind, 8, duration, method, threshold)
                expected = detect(copy.modified.to_numpy(), frame.point.to_numpy(), method, threshold)
                np.testing.assert_array_equal(copy.alert, expected)
                self.assertEqual(self.app.metric[0].value, str(copy.injected.sum()))
                event_alerts = copy.loc[copy.alert & copy.injected.gt(0)]
                if not event_alerts.empty:
                    first = event_alerts.index[0] + pd.Timedelta(hours=1)
                    self.assertEqual(self.app.metric[2].value, first.strftime("%d %b %H:%M"))
        pd.testing.assert_frame_equal(frame, original)
        self.choose("September date", pd.Timestamp("2031-09-30"))
        self.choose("Hour starting", 23)
        self.assertTrue(self.app.warning)
        self.choose("Simulated event type", "Sudden")
        self.assertFalse(self.app.warning)
        with self.assertRaises(ValueError):
            data.simulate_event(frame, start, "Gradual", 0, 4, "CUSUM", 3)

    def test_performance(self):
        self.page("Model Performance")
        self.assertEqual(len(self.app.dataframe[0].value), 12)
        for metric in ["RMSE", "WAPE", "MAE"]:
            self.choose("Validation metric", metric)
        for view in ["Cross-validation", "Specialties", "Surge detection"]:
            self.app.radio[0].set_value(view)
            self.check()
            if view == "Cross-validation":
                self.assertEqual(len(self.app.dataframe[1].value), 23)
                self.app.multiselect[0].set_value([])
                self.check()
                self.assertTrue(self.app.info)
            elif view == "Specialties":
                self.app.radio[1].set_value("Hourly")
                self.check()
                self.choose("Series", "unknown")
            else:
                for event in ["sustained", "gradual", "spike"]:
                    self.choose("Simulated event type", event)

    def test_missing_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch.object(data, "RAW", Path(folder) / "missing.csv"):
                self.app.run()
                self.assertIn("missing.csv", self.app.error[0].value)
            with patch.object(data, "REPORTS", Path(folder)):
                self.app.sidebar.radio[0].set_value("Patient Arrival Forecasting").run()
                self.assertIn("adaptive_validation_intervals.csv", self.app.error[0].value)
