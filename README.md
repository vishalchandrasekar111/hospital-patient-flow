# Hospital Patient-Flow Forecasting

This project forecasts synthetic inpatient arrivals by day, hour and specialty. It estimates prediction intervals and detects unusually high counts after an hour closes. The six-page Streamlit dashboard supports local research and simulated surge experiments.

## Final evaluation

The October–December 2031 evaluation covered **3,665 arrivals across 92 days and 2,208 hours**. The selected hour-of-day mean had lower MAE than the matched LightGBM challenger, which had slightly lower RMSE. The daily training mean narrowly beat the seven-day moving average on test MAE. The daily top-down alternative improved pooled specialty MAE over the selected specialty means. The protocol preserved all selections.

| Total forecast | MAE | RMSE | WAPE |
| --- | ---: | ---: | ---: |
| Daily seven-day mean | 5.2562 | 6.6240 | 13.19% |
| Daily training mean | 5.2517 | 6.6014 | 13.18% |
| Hourly clock-hour mean | 1.0215 | 1.3117 | 61.54% |
| Hourly matched mean | 1.0231 | 1.3129 | 61.64% |
| Hourly LightGBM | 1.0253 | 1.3106 | 61.77% |

The adaptive 95% intervals covered 94.57% of days and 98.69% of hours. The Poisson detector caught 158 of 240 simulated events. The 29 alerts on unmodified test hours have no verified clinical labels.

[Project report](docs/project_report.md) · [Frozen protocol](docs/evaluation_protocol.md) · [Final evaluation](docs/final_evaluation.md) · [Deployment preparation](docs/deployment.md)

![Final hourly comparison in the Streamlit dashboard](docs/screenshots/final-test.jpg)

[Overview](docs/screenshots/overview.jpg) · [Forecast intervals](docs/screenshots/forecast.jpg)

## Launch the dashboard (Windows CMD)

Use Python 3.10 and place the UCL synthetic inpatient file at `data\raw\inpatient_arrivals.csv`. The dashboard reads the existing reports in `reports\`. For the current project environment, run the following commands.

```bat
cd /d C:\Projects\hospital-patient-flow
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

Open [the local dashboard](http://127.0.0.1:8502) in a browser. Stop the server with Ctrl+C. For a fresh checkout, create the environment first with `py -3.10 -m venv .venv`. See the [dashboard guide](docs/dashboard.md) for page details, testing and recovery instructions.

Daily forecasts use a rolling one-day-ahead horizon. Each prediction uses information available through the previous day. The seven-day moving average achieved the lowest validation mean absolute error (4.586 arrivals per day). The training mean of 42.01 arrivals per day serves as the simple reference and Poisson baseline.

[Findings and interpretation](docs/eda_findings.md) · [Daily baseline results](reports/baseline_daily_results.csv) · [Prediction interval results](reports/uncertainty_daily_results.csv) · [Chart](reports/figures/daily_prediction_intervals.png)

Hourly forecasts use a rolling one-hour-ahead horizon. The training hour-of-day mean had the lowest validation MAE (0.996 arrivals per hour) over all 720 September hours. It is the benchmark for future hourly models.

[Hourly baseline results](reports/baseline_hourly_results.csv) · [Training pattern](reports/figures/hourly_training_pattern.png) · [Validation MAE](reports/figures/hourly_validation_mae.png)

The hourly feature dataset preserves all 7,344 hours. The first 168 training hours lack a full week of history, leaving 4,248 complete training rows, 720 validation rows and 2,208 test rows. The feature summary uses training data for distributions and correlations.

[Hourly feature guide](docs/hourly_features.md) · [Feature summary](reports/hourly_feature_summary.csv)

Linear regression with all 20 features led the initial comparison with validation MAE of 0.993091, a 0.286% improvement over the original hour-of-day baseline. The baseline had lower RMSE.

[Experiment guide](docs/hourly_ml.md) · [Results](reports/hourly_ml_results.csv) · [Validation predictions](reports/hourly_validation_predictions.csv) · [Comparison](reports/figures/hourly_ml_comparison.png) · [Feature ablation](reports/figures/hourly_feature_ablation.png) · [Forecasts](reports/figures/hourly_validation_forecasts.png)

**Selected hourly model — hour-of-day mean.** LightGBM led three internal folds by 0.083% in mean MAE. On September's previously examined validation data, the matched hour-of-day mean had lower MAE (0.997960 versus 0.999818) and lower RMSE. The small difference and comparable stability favored a simple table of 24 averages.

[Selection rationale](docs/hourly_ml.md#phase-10b-expanding-window-selection) · [Configurations](reports/hourly_cv_configs.csv) · [Fold results](reports/hourly_cv_folds.csv) · [Ranking](reports/hourly_cv_summary.csv) · [September comparison](reports/hourly_selected_validation.csv) · [Stability chart](reports/figures/hourly_cv_stability.png)

**Specialty forecasts.** The daily training mean per specialty and the hourly allocation of the hour-of-day total by training shares led pooled September MAE at 2.242826 and 0.370433 arrivals per specialty per period, respectively. Both retain the `unknown` category.

[Specialty methods and findings](docs/specialty_forecasting.md) · [Metrics](reports/specialty_metrics.csv) · [September predictions](reports/specialty_validation_predictions.csv) · [Reconciliation](reports/specialty_reconciliation.csv)

**Uncertainty.** Adaptive Poisson intervals achieved the lowest September mean interval scores for hourly totals and pooled specialties at all three levels. The fixed daily Poisson reference remains competitive. High coverage in sparse groups often reflects frequent zero counts.

[Methods and results](docs/adaptive_uncertainty.md) · [Calibration](reports/adaptive_calibration.csv) · [Validation intervals](reports/adaptive_validation_intervals.csv) · [Metrics](reports/adaptive_interval_metrics.csv) · [Forecast chart](reports/figures/adaptive_interval_forecasts.png)

**Simulated surge detection.** After an hour closes, the recommended experimental rule flags counts above the adaptive 95% Poisson upper bound. It detected 159 of 240 injected September events and averaged 0.217 alerts per day outside injected events. CUSUM detected 176 events with 0.382 such alerts per day. These results describe simulations on synthetic data. There are no verified real-world surge labels.

[Simulation design and findings](docs/surge_detection.md) · [Detector results](reports/surge_summary.csv) · [Event breakdown](reports/surge_by_event.csv) · [Example](reports/figures/surge_example.png)

## Data
- Source: UCL PatientFlow synthetic dataset (https://github.com/UCL-CORU/patientflow)
- The data is SYNTHETIC. All results in this project describe synthetic data, not real hospital data.
- Dates are fictional (year 2031).
- Data files are excluded from Git. Copy `data-synthetic/inpatient_arrivals.csv` from the source above to `data/raw/inpatient_arrivals.csv`.
- The dataset labels define 184 training days, 30 validation days and 92 test days in chronological order. Missing specialties are grouped as `unknown`.

## Research focus
1. Daily, hourly and specialty-level inpatient arrival forecasting (baselines first, then ML models)
2. Investigating unexpected demand surges
3. Uncertainty-aware prediction intervals
4. Interactive Streamlit dashboard

## Known limitations
- No ward capacity or occupancy data, so ward-level shortage prediction is out of scope.
- The 306 days cover less than a year. The short validation period limits confidence in model rankings.
- Daily test baselines and fixed intervals were examined before Phase 15. Full-period EDA included test months, and September was used repeatedly. The final evaluation used frozen choices.
- Surge detection will use explicitly labelled simulations. Clinical reliability and real-world operational performance remain unvalidated.
- UCL PatientFlow already provides probabilistic bed-demand forecasting, so no novelty is claimed.

## Setup (Windows CMD)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

## Reproduce the reports and hourly features

Run these commands from the project root with the virtual environment active.

    python scripts/baseline_daily.py
    python scripts/uncertainty_daily.py
    python scripts/baseline_hourly.py
    python scripts/feature_engineering_hourly.py
    python scripts/train_hourly_models.py
    python scripts/tune_hourly_models.py
    python scripts/forecast_specialty.py
    python scripts/uncertainty_adaptive.py
    python scripts/surge_detection.py
    python -m scripts.final_evaluation
    python -m unittest discover -s tests -v

The uncertainty script prints coverage and writes a CSV and a PNG under `reports/`. It estimates the Poisson rate on training days and evaluates the same intervals on validation and test days.

The hourly script checks the complete 7,344-hour timeline and 12,636 arrivals, then writes validation scores and two charts. It uses the existing dependencies.

The feature script reuses the hourly loader, checks for leakage and writes `data/processed/hourly_features.csv` locally. Git ignores the entire `data/` directory. The shareable summary in `reports/hourly_feature_summary.csv` includes definitions, data types, availability and missing counts.

Run the training script after feature engineering. It reads the first 5,136 hours of the processed file, fits the 12 candidates and two references and writes two CSVs and three figures. The pinned environment was verified with Python 3.10.11.

The tuning script uses only March–August for ranking. It then reads September to compare the selected ML candidate against the matched baseline. It writes four CSVs and two charts separately from the initial experiments.

The specialty script reads the raw inpatient arrivals and reuses the hourly timeline. It checks the daily and hourly totals and writes four CSVs and three charts. The forecasts use training data and completed observations available at each forecast time.

The adaptive uncertainty script reuses specialty aggregation, calibrates on June–August forecasts and evaluates September only. It writes three CSVs and four charts separately from the original daily uncertainty report.

The surge script creates separate simulated copies in Git-ignored `data/simulated/`, writes eight CSV reports and generates three charts. It calibrates thresholds on June–August forecasts before evaluating September. Alerts describe completed hours.

The final run writes eight CSV reports and three local files under `data/final/`. In the dashboard choose **Model Performance → Final test** to compare forecasts, intervals and simulated detection. See the [reproduction instructions](docs/final_evaluation.md#reproduction) for the exact source revision and checksum.
