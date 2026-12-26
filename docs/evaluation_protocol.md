# Phase 15 evaluation protocol

Frozen before the Phase 15 test run, following dashboard commit `40c1787`. The original daily test scores and fixed intervals were already examined. Full-period exploratory analysis included October–December, and September was reused for development. This is a final chronological evaluation with those limitations.

## Data and forecasts

Use UCL PatientFlow synthetic inpatient arrivals, SHA-256 `31858d1e82fedcd9486b0a67a4251abf7707136e4b0f8e565f6c2f696a868521`. Preserve the supplied labels and complete timelines, including zeros. Fit on March 1–August 31, 2031 (184 days, 4,416 hours). September (30 days, 720 hours) is validation only. Score October 1–December 31 (92 days, 2,208 hours), overall and by month. No refitting, threshold selection or recalibration on test outcomes.

- Forecast each day at midnight using the preceding seven completed daily totals, including September history at the boundary. The fixed reference is 7,729 / 184. The rolling rule can use earlier test days only after they close.
- Forecast the next hour at its start using the mean for that clock hour. Training counts for hours 00–23 are `136, 130, 125, 95, 137, 84, 112, 205, 272, 408, 490, 497, 555, 581, 565, 500, 478, 478, 430, 458, 430, 243, 180, 140`. Divide each by 184.
- For the controlled comparison, use March 8–August 31 (4,248 complete hours) for both the matched clock-hour mean and the frozen LightGBM challenger. Refit the Phase 10B configuration once with the same training rows. Group A uses hour, weekday, weekend indicator and sine/cosine pairs for hour and weekday. No lag or rolling predictors. Use Poisson objective, 100 trees, learning rate 0.05, depth 4, 10 leaves, minimum 100 child samples, L2 penalty 5, seed 42, one worker. Clip negative forecasts to zero. Retain continuous values.
- Training specialty counts in order medical, surgical, haem/onc, paediatric and unknown are 4,034, 2,143, 780, 644 and 128. Missing labels become unknown. Daily means divide each count by 184. Hourly top-down forecasts multiply the full clock-hour mean by each count divided by 7,729. The daily reconciliation alternative uses those shares with the rolling seven-day total.
- Report MAE, RMSE and WAPE (sum of absolute errors divided by observed volume, undefined for zero volume). Pool specialties across all specialty-period pairs. Score total forecasts separately.

## Uncertainty

Use equal-tail Poisson count quantiles at 80%, 90% and 95% with each selected forecast as the rate. The fixed daily reference uses 7,729 / 184. No residual calibration is required for Poisson. The earlier empirical and conformal-style comparisons used June–August out-of-sample errors and remain validation-only. Check integer, non-negative, nested endpoints. Score each specialty separately and pool observations without adding bounds. Use inclusive coverage, observed minus nominal percentage points, width, lower and upper misses and mean interval score. The score is width plus twice the distance outside the interval divided by the nominal miss probability.

## Surge experiments

Use the Phase 13 simulator unchanged with new seed **1503** for 20 October–December scenarios. Retain all 12 designs per scenario, 55 injected hours, 167 added arrivals and at least 12 clear hours between events and at both ends. Use the full hour-of-day forecast. Thresholds were selected using June–August out-of-sample development forecasts and simulated events.

- Alert above the adaptive 95% Poisson upper bound or equivalently at a one-sided tail probability of at most 0.025. Compare standardized residual threshold 2.5 and CUSUM threshold 3 with allowance 0.5 and reset on alert. Both residual methods use a minimum standard deviation of 0.5.
- An alert is available at hour close. Count injected hours as positives and other hours as negatives only for the simulation. Report precision, recall, F1, false positive rate, outside-event alerts per calendar day, event detection and delay from event start to first qualifying hour close. Exclude misses from mean delay. Summarize the mean and sample standard deviation across scenarios. Report unmodified alert counts separately, without assigning clinical labels.
