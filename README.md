# Hospital Patient-Flow Forecasting

Machine Learning project on hospital patient-flow forecasting, unexpected surge investigation and uncertainty-aware predictions.

## Status
Phase 7 is complete. The project includes data inspection, exploratory analysis, four daily baselines and verified Poisson prediction intervals. Hourly baselines are the next phase.

Daily forecasts use a rolling one-day-ahead horizon. Each prediction uses information available through the previous day. The seven-day moving average achieved the lowest validation mean absolute error (4.586 arrivals per day). The training mean of 42.01 arrivals per day serves as the simple reference and Poisson baseline.

[Findings and interpretation](docs/eda_findings.md) · [Daily baseline results](reports/baseline_daily_results.csv) · [Prediction interval results](reports/uncertainty_daily_results.csv) · [Chart](reports/figures/daily_prediction_intervals.png)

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
- The test set has already been examined for daily baselines and prediction intervals. Future model selection and interval tuning use validation data.
- Surge detection will use explicitly labelled simulations. Clinical reliability and real-world operational performance remain unvalidated.
- UCL PatientFlow already provides probabilistic bed-demand forecasting, so no novelty is claimed.

## Setup (Windows CMD)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

## Reproduce the daily reports

Run these commands from the project root with the virtual environment active.

    python scripts/baseline_daily.py
    python scripts/uncertainty_daily.py

The uncertainty script prints coverage and writes a CSV and a PNG under `reports/`. It estimates the Poisson rate on training days and evaluates the same intervals on validation and test days.
