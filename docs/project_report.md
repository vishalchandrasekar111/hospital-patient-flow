# Hospital patient-flow forecasting and demand monitoring

## Abstract

This study uses 12,636 synthetic inpatient arrivals to compare daily and hourly forecasts, estimate uncertainty and detect unusually high completed-hour counts. An hour-of-day mean achieved a test MAE of 1.0215 arrivals per hour. LightGBM slightly improved RMSE in the matched comparison, while the matched mean had lower MAE. The 95% adaptive Poisson interval covered 94.57% of days and 98.69% of hours. A Poisson upper-bound rule detected 158 of 240 simulated events. These results describe a short synthetic series.

## Problem and objectives

Daily totals can hide busy hours, and a single expected count gives little information about variation. The project asks how much demand can be anticipated from the calendar and past arrivals, how to allocate it by specialty, and how to flag unusually high observations. It compares statistical and ML forecasts, evaluates prediction intervals and exposes the results in an interactive research dashboard.

## Dataset and preprocessing

The source is the [UCL-CORU PatientFlow synthetic dataset](https://github.com/UCL-CORU/patientflow). The inpatient file contains timestamps, split labels, sex, specialty and a child indicator. The forecasting target counts arrivals. The separate emergency department snapshot file was outside the modelling scope. Dates in 2031 are fictional.

| Split | Months | Days | Hours | Arrivals |
| --- | --- | ---: | ---: | ---: |
| Training | March–August | 184 | 4,416 | 7,729 |
| Validation | September | 30 | 720 | 1,242 |
| Test | October–December | 92 | 2,208 | 3,665 |

The loader normalizes timestamps to hours, fills empty periods with zero and checks that the sum matches the raw count. There are 1,965 empty hours. Dropping them would distort means and lag distances. Missing specialty labels become unknown, preserving all 226 affected rows. Every day's specialty counts and every hour's specialty counts sum to the respective totals.

## Architecture

```mermaid
flowchart TD
    A[Local synthetic CSV] --> B[Hourly and daily aggregation]
    B --> C[Training and chronological splits]
    C --> D[Baselines and specialty forecasts]
    C --> E[Calendar and historical features]
    E --> F[ML experiments and expanding folds]
    D --> G[Prediction intervals]
    G --> H[Simulated surge detection]
    D --> I[Final evaluation]
    F --> I
    G --> I
    H --> I
    I --> J[CSV reports]
    J --> K[Streamlit dashboard]
    I --> L[Local detailed results]
```

The scripts generate the reports. The dashboard reads cached results and calls the detector for custom simulations. Model training occurs separately. The local data directory holds the raw file, processed features and large simulation copies.

## Exploratory analysis

The [full-period analysis](eda_findings.md) found a daily mean of 41.29, variance of 40.55 and lag-one and lag-seven correlations of −0.051 and 0.029. The weak linear relationships help explain why recent daily counts added limited value. In training, the 05:00 hour averaged 0.46 arrivals and 13:00 averaged 3.16. This clock-hour pattern motivated the hourly mean. Full-period exploratory observations included the eventual test months.

## Forecasting and feature engineering

Daily forecasts use the last seven completed days. The training mean is a fixed reference. Hourly forecasts use the training average for the same clock hour. Both horizons assume immediate access to completed counts.

The [feature pipeline](hourly_features.md) creates three calendar variables and four cyclical coordinates. Sine and cosine place midnight close to 23:00. Six lag counts and seven rolling statistics describe recent arrivals. Shifting before rolling excludes the target. The first 168 hours lack a complete week of history, leaving 4,248 eligible training hours. All 720 validation hours remain available.

## Machine learning and selection

The [initial comparison](hourly_ml.md) tested linear regression, Poisson regression, random forest and LightGBM with three feature groups. Linear models combine weighted inputs, while Poisson regression uses a positive count expectation. Random forests average trees and LightGBM adds trees sequentially. Group A contains seven calendar features, B adds lags and C adds rolling statistics.

Linear C led September with MAE 0.993091, only 0.286% better than the original hourly mean. Random forest training error decreased as inputs were added while validation error rose. This suggests overfitting. The [expanding-window ranking](../reports/hourly_cv_summary.csv) compared 23 configurations, including Ridge and regularized variants, across June, July and August folds. The strongest challenger was LightGBM A. Its mean MAE of 1.036746 narrowly beat 1.037607 for the clock-hour mean. The matched mean won September MAE and RMSE. The paired daily bootstrap interval for the MAE difference included zero. A table of 24 rates was therefore easier to justify and maintain.

## Specialty forecasting

The [specialty analysis](specialty_forecasting.md) covers medical, surgical, haem/onc, paediatric and unknown. Bottom-up forecasts estimate each specialty directly. Top-down forecasts divide the total by training shares. Daily specialty means and hourly top-down forecasts led pooled September MAE. The seven-day allocation provides a daily alternative that sums to the rolling total. Reconciliation aligns point estimates within a horizon. It does not make specialty prediction intervals additive.

## Uncertainty estimation

The [interval study](adaptive_uncertainty.md) compared Poisson quantiles with signed errors and conformal-style absolute-error ranks from expanding training folds. Adaptive Poisson uses each forecast as its rate. Its September scores supported the hourly and specialty choices. The fixed daily reference remained competitive. Time dependence and changing fitted models limit formal coverage claims for residual methods.

## Simulated surge detection

The [simulation study](surge_detection.md) injected spikes, sustained increases and gradual increases. The Poisson rule flags observed counts above the 95% upper endpoint. A standardized residual scales the error by expected variation. CUSUM accumulates modest increases. Each alert follows hour close. Development thresholds were frozen before September simulations. The final scenarios used an independent placement seed.

## Final results

The [evaluation protocol](evaluation_protocol.md) froze methods before the final run. The [complete evaluation](final_evaluation.md) includes monthly and specialty results, interval gaps, misses, scores, event-level decisions and reproduction instructions.

| Measure | Final result |
| --- | --- |
| Daily seven-day mean / fixed reference MAE | 5.2562 / 5.2517 |
| Hourly full mean / matched mean / LightGBM MAE | 1.0215 / 1.0231 / 1.0253 |
| Daily specialty means / seven-day allocation pooled MAE | 2.0934 / 2.0707 |
| Hourly top-down pooled MAE | 0.3704 |
| Adaptive 95% daily / hourly coverage | 94.57% / 98.69% |
| Simulated Poisson / CUSUM event detection | 65.83% / 74.58% |

The rolling daily method and selected daily specialty means lost to their alternatives on test MAE. The matched LightGBM challenger achieved slightly better RMSE than the matched baseline. CUSUM caught more events but produced more alerts outside simulated events. The Poisson rule had the best precision and F1. The selected methods remain frozen.

## Dashboard

The [dashboard guide](dashboard.md) explains each view and provides launch instructions. The screenshots below show the local application.

![Overview of synthetic arrival totals and forecasts](screenshots/overview.jpg)

![September daily forecasts with interval bands](screenshots/forecast.jpg)

![Final hourly performance comparison](screenshots/final-test.jpg)

## Limitations and future work

Ten months provide limited information about trends and annual seasonality. September was reused for selection, the daily test had already been evaluated and exploratory work included all months. Counts are synthetic. Simulated positives reflect chosen magnitudes and placements. Alert rates depend on event frequency. Sparse categories can show high coverage while missing positive counts. Forecasts assume timely reporting. There is no live integration or clinical validation. Arrival data alone cannot determine occupancy or shortages.

Future work could use a new chronological sample for prospective evaluation, examine reporting delays and changing demand, and compare alternative count distributions. Joint uncertainty across specialties would require a model of their dependence. Real surge evaluation would require independently verified labels.

## Conclusion

Clock-hour averages captured the most useful recurring pattern in this dataset. More complex models produced small and inconsistent gains. The final results support a transparent forecasting reference, explicit uncertainty reporting and a separate experimental alert system.

## References and attribution

- [UCL-CORU PatientFlow](https://github.com/UCL-CORU/patientflow) supplied `data-synthetic/inpatient_arrivals.csv`. The reference checkout identifies Zella King in its [MIT license](https://github.com/UCL-CORU/patientflow/blob/main/LICENSE.md). See the [deployment notes](deployment.md) for redistribution considerations.
- [SciPy Poisson distribution](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.poisson.html) and [scikit-learn](https://scikit-learn.org/) provide the count distribution and regression estimators. [LightGBM](https://lightgbm.readthedocs.io/) supplies the boosted tree challenger.
- [Streamlit](https://streamlit.io/) and [Plotly](https://plotly.com/python/) provide the interactive research interface.
