# EDA Findings: UCL PatientFlow synthetic inpatient arrivals

Data: inpatient_arrivals.csv, 12,636 rows, 2031-03-01 to 2031-12-31, SYNTHETIC.

## Daily arrivals
- Mean 41.29 per day, variance 40.55, variance/mean 0.98 (Poisson-like).
- 7 days above +2 std (about 7 expected by chance), 0 days above +3 std.
- No evidence of unexpected surges in this dataset.

## Weekday and month
- Weekday means range from 39.55 (Sunday) to 43.41 (Monday).
- Monthly means drift from 42.3 (March) to 39.1 (December). Weak, not conclusive.

## Specialty
- Variance/mean between 0.97 and 1.02 for every specialty (Poisson-like).
- 226 rows (about 1.8%) have missing specialty, spread evenly across months.

## Autocorrelation (daily total)
- Lag-1: -0.051, lag-7: 0.029. Both within noise (about +/-0.11).

## Hour of day
- Strong daily cycle. Peak at 13:00 (951), lowest at 05:00 (129).

## Implications
- Daily forecasts cannot honestly beat a simple average on this data.
- Hourly forecasting has real structure and is worth modelling.
- Surge detection must be tested with simulated surges, clearly labelled as simulated.
- Ward-shortage prediction is out of scope: no capacity or occupancy data.

## Daily baselines (time-based split)
- Split: train 2031-03-01 to 08-31 (184 days), valid September (30 days), test October to December (92 days).
- Test results: train_mean MAE 5.25, RMSE 6.60, WAPE 13.2%.
- yesterday: MAE 7.54. same_weekday_last_week: MAE 6.35. moving_avg_7: MAE 5.26.
- train_mean is the baseline to beat. Nothing beat it on test.
- Noise floor for daily totals is about MAE 5.1, so large gains would indicate leakage.
- Validation has only 30 days, so differences there are not reliable.