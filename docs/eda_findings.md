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

## Rolling one-hour-ahead forecasting

At the start of each hour, predict arrivals during that hour using counts through the last completed hour. For example, at 13:00 the forecast covers 13:00 through 13:59. The count for that hour becomes available for the 14:00 forecast. This assumes completed counts are available immediately.

The script groups arrivals by the start of each hour and applies each day's dataset label to all 24 hours. The complete timeline contains 7,344 hours and 12,636 arrivals. The 1,965 hours with zero arrivals carry information about quiet periods. Dropping them would inflate the average and turn a 24-row lag into an unpredictable span of time.

| Split | First hour | Last hour | Hours |
| --- | --- | --- | ---: |
| Training | 2031-03-01 00:00 | 2031-08-31 23:00 | 4,416 |
| Validation | 2031-09-01 00:00 | 2031-09-30 23:00 | 720 |
| Test | 2031-10-01 00:00 | 2031-12-31 23:00 | 2,208 |

### Training pattern

The training mean was 1.750 arrivals per hour. The hour starting at 05:00 averaged 0.457 arrivals, while 13:00 averaged 3.158. Daily totals hide this variation. Hourly forecasts can use the known time of day to distinguish busy and quiet periods. Daily and hourly MAE measure errors over different lengths of time, so their magnitudes alone cannot establish which horizon is more predictable.

### Validation comparison

Every model forecast the same 720 hours, including the first hour of September. The lagged models used August history at the boundary and then incorporated completed September hours. A lag of 24 means looking back exactly 24 hours. The moving average shifts the counts back one hour before averaging to exclude the target. Test hours were used only for aggregation and split checks.

| Baseline | Forecast rule | MAE | RMSE | WAPE |
| --- | --- | ---: | ---: | ---: |
| Hour-of-day mean | Average the matching clock hour across training days | **0.996** | **1.313** | **57.74%** |
| Global training mean | Average all training hours | 1.283 | 1.604 | 74.40% |
| 24-hour moving average | Average the previous 24 completed hours | 1.291 | 1.634 | 74.84% |
| Same hour last week | Use the count 168 hours earlier | 1.301 | 1.788 | 75.44% |
| Same hour yesterday | Use the count 24 hours earlier | 1.379 | 1.915 | 79.95% |
| Previous hour | Use the last completed hour's count | 1.411 | 1.905 | 81.80% |

MAE measures the average absolute error in arrivals per hour. Root mean squared error (RMSE) gives greater weight to large errors by squaring them before averaging. Weighted absolute percentage error (WAPE) divides the sum of absolute errors by the 1,242 actual validation arrivals. This keeps zero-count hours in the evaluation without dividing by individual hourly counts.

The hour-of-day mean reduced validation MAE by 22.4% relative to the global mean. Its average error was about one arrival per hour. Averaging across training days smooths out fluctuations in individual hours. Future hourly models should compete against this baseline using the same rolling horizon and validation hours. The ranking reflects one synthetic month.

[Hourly metrics](../reports/baseline_hourly_results.csv) · [Training pattern](../reports/figures/hourly_training_pattern.png) · [Validation MAE](../reports/figures/hourly_validation_mae.png)
