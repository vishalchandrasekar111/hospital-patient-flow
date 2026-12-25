# Hospital Patient-Flow Forecasting

Continue the existing project. Preserve its objectives and roadmap. Complete one phase at a time and wait for approval before advancing. Never commit or push without explicit user approval.

## Objectives and roadmap

Forecast daily and hourly inpatient arrivals and demand by medical specialty. Quantify uncertainty with prediction intervals, detect unexpected surges and present results in an interactive Streamlit dashboard.

1. Preserve the existing data inspection, preprocessing, exploratory analysis, chronological splits and daily baselines.
2. Verify and document daily Poisson prediction intervals (Phase 7).
3. Establish hourly baselines.
4. Engineer features using information available at forecast time.
5. Compare Poisson regression, linear regression, random forest and XGBoost or LightGBM against appropriate baselines.
6. Forecast demand by specialty.
7. Develop adaptive prediction intervals.
8. Simulate surges and evaluate detection.
9. Build the Streamlit dashboard.
10. Complete final testing and documentation.

## Forecasting and evaluation

- Use chronological training, validation and test splits from the dataset labels. Define the forecast horizon and the information available at each prediction time.
- For rolling one-day-ahead forecasts, use observations through the previous day. Shift lagged and rolling features before computing predictions.
- Prevent direct and indirect leakage. Fit preprocessing and models on training data. Base feature discovery on training data and keep full-dataset descriptions separate from model decisions.
- Use validation data for model selection and interval tuning. The existing test set has already been examined for daily baseline and interval evaluation. Disclose this history and reserve further test evaluation for finalized methods.
- Compare advanced models with appropriate simple baselines using the same horizon, dates and metrics. The seven-day moving average leads daily validation MAE. The training mean is the simple reference and Poisson baseline.
- Treat missing specialties consistently as `unknown` and include them in totals.

## Implementation and reporting

- Write simple, readable, modular Python. Reuse existing code and avoid unnecessary complexity and dependencies.
- Explain each development step, its purpose, new ML and statistical concepts and expected outputs in beginner-friendly language.
- Never fabricate results. Report measured outcomes, including unsuccessful comparisons, and label simulated surges explicitly.
- Disclose that UCL PatientFlow data are synthetic, dates are fictional and the observation period is short. Avoid claims of clinical reliability or bed-shortage prediction. Arrival counts lack capacity and occupancy information.
