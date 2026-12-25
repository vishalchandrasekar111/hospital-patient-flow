# Adaptive prediction intervals for inpatient arrivals

A point forecast estimates the expected count. A prediction interval gives a range of possible counts for the next day or hour. An 80% interval aims to cover about 80 out of 100 comparable observations over time. Actual coverage depends on the data and the method.

## Forecasts and calibration

The [script](../scripts/uncertainty_adaptive.py) reuses the complete specialty counts, including zeros and unknown labels. It preserves the selected forecasting approaches.

| Series | Point forecast |
| --- | --- |
| Daily total | Mean of the previous seven completed days |
| Hourly total | Mean for the forecast clock hour across training days |
| Daily specialty | Training daily mean for each specialty |
| Hourly specialty | Hour-of-day total multiplied by each specialty's training share |

The fixed daily reference retains the original training mean of 42.0054 and intervals of 34–50, 32–53 and 30–55. The LightGBM challenger remains available for final evaluation with its existing settings.

Residuals are actual counts minus forecasts. To estimate forecast errors on unseen observations, the script uses expanding windows within March–August. Each month is predicted using the preceding months for fitting.

| Fit period | Calibration month | Days | Hours |
| --- | --- | ---: | ---: |
| March–May | June | 30 | 720 |
| March–June | July | 31 | 744 |
| March–July | August | 31 | 744 |

Each series therefore has 92 daily or 2,208 hourly calibration errors. The rolling daily mean can use earlier completed days within each month. The current count enters only after its forecast. For September, the script fits the point forecasts on March–August and freezes the calibration values. Earlier September days may update the rolling point forecast. September outcomes never update the calibration or enter their own intervals.

September has already been examined in previous phases. These comparisons use 30 days and 720 hours of synthetic validation data. October–December is excluded from interval evaluation.

## Three interval methods

- **Adaptive Poisson** uses each period's expected count as the Poisson rate, or lambda. The lower and upper endpoints are equal-tail count quantiles. The range changes with the forecast rate. Daily specialty rates stay constant because their point forecasts are constant. The Poisson assumption ties variance to the mean.
- **Empirical residuals** add the lower and upper signed error quantiles to the forecast. At 90% these are the 5th and 95th percentiles. This allows the range to extend farther on one side.
- **Conformal-style calibration** sorts absolute errors and uses the error at rank ⌈(n + 1) × nominal probability⌉ as a radius on either side of the forecast. For 90% daily intervals, this is the 84th of 92 errors.

The residual methods round endpoints to the nearest integer and clip at zero. This avoids empty ranges when an interval falls between counts. Rounding can change coverage. The script checks that every interval is valid and that each higher level contains the lower levels.

Classical conformal coverage arguments rely on exchangeable scores, meaning their joint distribution is unchanged by reordering. Adjacent time periods can be dependent, and the expanding folds use different fitted forecasts. The rank adjustment here is a calibration rule without a coverage guarantee.

## Evaluation

Coverage is the percentage of actual counts inside the inclusive bounds. The coverage gap is observed minus nominal coverage in percentage points. Width is upper minus lower. Narrower intervals are sharper, but a narrow interval can miss many observations.

The interval score adds a penalty for misses to the width. For a nominal probability of 1 − α, the penalty is 2/α times the distance outside the interval. At 90%, a miss by one arrival adds 20 points. Lower mean scores indicate a better balance of width and misses at the same nominal level.

The following tables show **coverage (%) / mean width / mean interval score**. The [full metrics](../reports/adaptive_interval_metrics.csv) include lower and upper misses and coverage gaps for every series.

### Total arrivals

| Horizon and method | 80% | 90% | 95% |
| --- | --- | --- | --- |
| Daily fixed Poisson | 83.33 / 16.00 / 19.67 | 96.67 / 21.00 / 21.67 | 100 / 25.00 / 25.00 |
| Daily adaptive Poisson | 80.00 / 16.40 / 19.73 | 96.67 / 21.23 / 21.90 | 100 / 25.20 / 25.20 |
| Daily empirical | 70.00 / 14.57 / 19.90 | 96.67 / 23.57 / 24.23 | 100 / 27.57 / 27.57 |
| Daily conformal-style | 80.00 / 16.23 / 19.23 | 100 / 25.77 / 25.77 | 100 / 29.40 / 29.40 |
| Hourly adaptive Poisson | 91.39 / 3.00 / 4.11 | 96.81 / 3.83 / 4.75 | 99.03 / 4.63 / 5.29 |
| Hourly empirical | 88.33 / 2.75 / 4.24 | 97.36 / 3.88 / 4.76 | 98.47 / 4.58 / 5.58 |
| Hourly conformal-style | 88.33 / 2.75 / 4.24 | 97.22 / 3.96 / 4.88 | 97.92 / 4.25 / 5.53 |

**Daily recommendation.** Use adaptive Poisson with the rolling daily forecast to keep the interval tied to the current expectation. Keep the fixed reference for comparison. It scored slightly better at 90% and 95%, while the conformal-style method led at 80%. The fixed reference uses a different point forecast, so this comparison combines changes in the point and interval methods. One daily miss changes coverage by 3.33 percentage points.

**Hourly recommendation.** Use adaptive Poisson. It had the lowest score at all levels, although observed coverage exceeded each target. Discrete counts make it difficult to achieve an exact nominal percentage.

### Specialty arrivals

Pooled results combine 150 daily or 3,600 hourly specialty observations. Each specialty-period pair receives equal weight. These are marginal intervals for individual counts.

| Horizon and method | 80% | 90% | 95% |
| --- | --- | --- | --- |
| Daily adaptive Poisson | 86.00 / 6.60 / 9.13 | 95.33 / 8.40 / 9.87 | 98.67 / 10.40 / 10.93 |
| Daily empirical | 84.00 / 6.20 / 9.27 | 92.67 / 8.00 / 10.27 | 96.00 / 9.00 / 11.40 |
| Daily conformal-style | 81.33 / 6.40 / 9.40 | 93.33 / 7.80 / 10.07 | 96.67 / 9.60 / 11.47 |
| Hourly adaptive Poisson | 96.31 / 0.97 / 1.38 | 97.39 / 1.23 / 1.79 | 98.92 / 1.64 / 2.09 |
| Hourly empirical | 97.33 / 1.20 / 1.50 | 97.39 / 1.23 / 1.82 | 98.64 / 1.72 / 2.32 |
| Hourly conformal-style | 94.42 / 0.88 / 1.51 | 97.36 / 1.21 / 1.80 | 97.44 / 1.26 / 2.41 |

Adaptive Poisson had the best pooled scores at both horizons. Individual performance varies. At 80%, daily medical and surgical coverage was only 73.33% each. The following 90% results show why the pooled average needs context.

| Specialty | Daily coverage | Daily width | Hourly coverage | Hourly width | Hourly upper misses |
| --- | ---: | ---: | ---: | ---: | ---: |
| medical | 90.00% | 15 | 98.06% | 2.583 | 14 |
| surgical | 93.33% | 12 | 96.94% | 1.708 | 22 |
| haem/onc | 93.33% | 7 | 96.67% | 0.958 | 24 |
| paediatric | 100.00% | 6 | 98.61% | 0.875 | 10 |
| unknown | 100.00% | 2 | 96.67% | 0.042 | 24 |

The hourly unknown 80% interval was always [0, 0]. It covered 96.53% of hours, yet missed all 25 hours with positive counts. High coverage can reflect frequent zeros. Report upper misses alongside coverage for sparse groups. The results support adaptive Poisson as a common starting method, with individual monitoring.

## Reconciliation and verification

Point reconciliation makes hourly specialty forecasts add to the total. Probabilistic reconciliation would require a joint distribution that accounts for dependence between specialties. Adding individual endpoints does not yield a total interval with the same nominal coverage. Total intervals are calculated directly from total forecasts and total errors.

Run `python scripts/uncertainty_adaptive.py` from the project root. Independent checks recalculated all 129 metric rows, validated 40,590 interval records and confirmed the fixed bounds. Changing current and future counts at selected timestamps preserved all intervals through the affected timestamp and all calibration values. Two runs produced identical outputs.

[Calibration summary](../reports/adaptive_calibration.csv) · [Validation intervals](../reports/adaptive_validation_intervals.csv) · [Evaluation metrics](../reports/adaptive_interval_metrics.csv)

[Forecasts](../reports/figures/adaptive_interval_forecasts.png) · [Coverage](../reports/figures/adaptive_interval_coverage.png) · [Width](../reports/figures/adaptive_interval_width.png) · [Interval scores](../reports/figures/adaptive_interval_score.png)
