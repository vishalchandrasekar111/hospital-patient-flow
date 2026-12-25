# EDA Findings: UCL PatientFlow synthetic inpatient arrivals

The 12,636 synthetic inpatient arrivals span 306 fictional days from March through December 2031. The descriptive summaries below use all 306 days, including the test period. Future feature discovery should use training data.

## Daily arrivals
- Mean 41.29 per day, variance 40.55, variance/mean 0.98 (Poisson-like).
- Seven days exceeded the mean by more than two standard deviations and none exceeded it by more than three. These thresholds describe unusually high counts. Identifying surges requires a separate evaluation.

## Weekday and month
- Weekday means range from 39.55 (Sunday) to 43.41 (Monday).
- Monthly means were 42.3 in March and 39.1 in December. Ten months provide limited evidence about longer-term trends.

## Specialty
- Variance/mean between 0.97 and 1.02 for every specialty (Poisson-like).
- 226 rows (about 1.8%) have missing specialty. The analysis groups these arrivals under `unknown` to retain them in totals.

## Autocorrelation (daily total)
- Correlations with counts one day and seven days earlier were −0.051 and 0.029. Both indicate weak linear relationships.

## Hour of day
- Strong daily cycle. Peak at 13:00 (951), lowest at 05:00 (129).

## Implications
- Daily counts show weak correlations at the two lags examined. Validation can help assess whether additional features improve forecasts.
- The distribution across hours motivates testing hour of day as a forecasting feature.
- Surge detection must be tested with simulated surges, clearly labelled as simulated.
- Ward-shortage prediction is out of scope: no capacity or occupancy data.

## Rolling one-day-ahead forecasting

Each forecast predicts the next day's total using observations available through the previous day. As each day ends, its actual count becomes available for the next forecast. The seven-day moving average uses the last seven completed days. The training mean stays fixed.

The dataset labels assign March–August to training (184 days), September to validation (30 days) and October–December to testing (92 days). The existing test set has already been examined for baseline and interval performance. Use validation for model selection and reserve further test evaluations for finalized methods.

Mean absolute error (MAE) measures the average size of the daily forecast error in arrivals. Lower values indicate smaller errors.

| Daily baseline | Validation MAE | Test MAE |
| --- | ---: | ---: |
| Training mean | 4.734 | 5.252 |
| Previous day | 6.767 | 7.543 |
| Same weekday last week | 5.167 | 6.348 |
| Seven-day moving average | **4.586** | 5.256 |

The seven-day moving average has the lowest validation MAE. The training mean remains the simple reference and Poisson baseline. Its test MAE was lower by 0.004 arrivals per day. The 30-day validation period limits confidence in how stable the ranking will be.

## Daily Poisson prediction intervals

A Poisson distribution models counts over a fixed period. Here it assumes a constant expected daily count and equal mean and variance. The training average of 42.0054 arrivals per day sets the rate. The calculation uses the full precision of the mean and displays 42.01.

Each interval gives a range for the next day's count. The bounds come from the lower and upper tails of the Poisson distribution. Whole-number counts can make the probability inside the bounds slightly higher than the requested level. Width is the upper bound minus the lower bound. Coverage is the share of days whose actual count fell within the bounds, including both endpoints.

| Level | Range | Width | Validation coverage | Test coverage |
| --- | --- | ---: | ---: | ---: |
| 80% | 34–50 | 16 | 25/30 (83.33%) | 77/92 (83.70%) |
| 90% | 32–53 | 21 | 29/30 (96.67%) | 84/92 (91.30%) |
| 95% | 30–55 | 25 | 30/30 (100.00%) | 85/92 (92.39%) |

Wider intervals covered more days in both periods. The 95% interval covered 92.39% of test days. Six days fell below 30 arrivals and one exceeded 55. With 92 test days, each day changes coverage by about 1.09 percentage points. The bounds were set using training data alone.

[Baseline metrics](../reports/baseline_daily_results.csv) · [Interval metrics](../reports/uncertainty_daily_results.csv) · [Prediction interval chart](../reports/figures/daily_prediction_intervals.png)
