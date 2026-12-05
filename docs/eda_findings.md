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