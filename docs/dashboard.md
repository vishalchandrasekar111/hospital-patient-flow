# Patient Flow research dashboard

The local Streamlit application presents synthetic inpatient counts for training in March–August 2031 and validation in September. Dates are fictional. September has already been examined during development. Model Performance includes a separate final test view for October–December. The application reads saved scores without running the evaluation.

## Installation and launch

Use Python 3.10.11 or a compatible Python 3.10 installation. Copy `data-synthetic\inpatient_arrivals.csv` from [UCL PatientFlow](https://github.com/UCL-CORU/patientflow) into `data\raw\inpatient_arrivals.csv`. The dataset is Git-ignored. Keep the generated reports in the project's `reports` directory.

For a fresh checkout, create the virtual environment once.

```bat
cd /d C:\Projects\hospital-patient-flow
py -3.10 -m venv .venv
```

For the existing environment, use Windows CMD.

```bat
cd /d C:\Projects\hospital-patient-flow
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

Open [http://127.0.0.1:8502](http://127.0.0.1:8502). The configuration binds to local loopback, disables usage statistics and starts without automatically opening a browser. If the port is busy, use another free port in both the command and URL. Press Ctrl+C in the server terminal to stop it.

## Pages

| View | How to use it |
| --- | --- |
| Overview | Compare historical training and validation counts. Select a September day and hour to read the expected counts. Training charts show clock-hour means and specialty volumes. |
| Patient Arrival Forecasting | Switch between daily and hourly forecasts. Select a date, hour and nominal interval. Daily forecasts use the seven completed days before the selected date. Hourly forecasts use the training mean for that clock hour. The hourly chart shows the selected day. |
| Specialty Forecasting | Select specialties, including unknown, and compare allocations. The gap uses all five categories even when the display is filtered. Daily top-down seven-day allocation matches the rolling daily total. |
| Uncertainty Analysis | Select the horizon, series, nominal level and method. The chart displays the selected forecast period and the comparison table covers the whole month. The fixed Poisson reference is available for daily totals. |
| Patient Surge Detection | Select a detector, event type, extra arrivals and start hour. Sustained and gradual events also have a duration. Shading indicates the injected period. Alert markers are located at the end of the observed hour. |
| Model Performance | Compare the 12 initial experiments, 23 cross-validation configurations, specialty results and simulated detection performance. Select MAE, RMSE or WAPE for feature ablation. |

Hover over chart marks for values. Use the legend to hide or show series. The dashboard separates observed counts, expected counts and simulated additions. Changing the controls reruns the selected page with cached data.

Choose **Model Performance → Final test** to filter forecasts by month, horizon and series, inspect interval coverage and scores, or compare simulated detectors. Unmodified alert frequencies have a separate table. The other pages retain their validation scope.

![Final hourly forecast comparison](screenshots/final-test.jpg)

## Architecture and sources

- `app.py` handles navigation, the research notice, styling and user-facing errors. `.streamlit/config.toml` defines the navy and teal theme and local server settings.
- `dashboard.py` contains the six views, reusable chart helpers and summary cards. `dashboard_data.py` loads CSVs relative to the repository root. Streamlit caches them using the file path and modification time. The historical loader filters to training and validation labels before calculating summaries.
- `adaptive_validation_intervals.csv` supplies point forecasts, observations and bounds. `adaptive_interval_metrics.csv` contains coverage, width, misses and interval scores. Individual specialty intervals are never added to create a total interval.
- The specialty pages use `specialty_validation_predictions.csv`, `specialty_reconciliation.csv`, `specialty_metrics.csv` and `specialty_training_summary.csv`. Daily and hourly estimates are fitted separately, so hourly forecasts need not sum to a daily forecast.
- The hourly forecast chart uses all 4,416 training hours. The challenger comparison uses the saved `hourly_selected_validation.csv` with 4,248 matched training hours. The original ML experiments and expanding folds use `hourly_ml_results.csv` and `hourly_cv_*.csv`. The app displays the frozen comparison without fitting models.
- The simulator reads the selected settings from `surge_calibration.csv` and calls `scripts.surge_detection.detect` on a fresh in-memory September copy. Sudden events last one hour. Sustained events add a constant count and gradual events rise to the chosen peak. CUSUM uses the whole preceding sequence, even when the chart shows only the event window. The experiment summary comes from `surge_summary.csv` and `surge_by_event.csv`.

## Tests and recovery

Run the automated checks from the project root with the environment active.

```bat
python -m unittest discover -s tests -v
git diff --check
```

The tests exercise all six pages, navigation, forecast horizons, interval levels, specialty filters, detector and event combinations, empty selections, missing files and the September boundary. They compare dashboard values with CSV reports, recompute Poisson bounds and check specialty sums and detector timing.

If a file is missing, the page identifies its path. Restore the original synthetic dataset or the named report from the approved project revision, then refresh the page. When the raw dataset is absent, select **Use saved training aggregates instead of the local dataset** on Overview. This uses the 24 training totals in `final_training_profile.csv`, the specialty summary and validation counts. The app requires no model artifacts or saved simulation copies. No external service is needed.

## Interpretation limits

This is a local research tool with synthetic observations. An alert describes the hour that just closed, with immediate count availability assumed. Simulated event labels provide no clinical ground truth. Coverage and detection rates describe the examined samples. Arrival counts alone cannot establish occupancy or shortages.
