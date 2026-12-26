# Final evaluation

The [frozen protocol](evaluation_protocol.md) preceded the Phase 15 run. The test period contains 3,665 synthetic arrivals in 92 days and 2,208 hours. October contributed 1,251 arrivals, November 1,201 and December 1,213. The earlier daily test results and fixed Poisson coverage were reproduced. Hourly and specialty test scores are new. Prior full-period EDA and repeated September validation limit the independence of this evidence.

## Forecast performance

Each result cell contains **MAE / RMSE / WAPE**. MAE is the average absolute error, RMSE weights larger errors more heavily, and WAPE divides summed absolute error by arrivals. Both error measures use arrivals per forecast period. Pooled rows average errors over all five specialties and all periods. The volume column gives the full test count. The [forecast CSV](../reports/final_forecast_metrics.csv) includes all 92 results with monthly volumes, sample sizes and unrounded values.

| Horizon | Method | Series | Volume | Overall | October | November | December |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| daily | Seven-day mean | Total | 3665 | 5.2562 / 6.6240 / 13.19% | 5.3594 / 6.9175 / 13.28% | 5.0048 / 5.9502 / 12.50% | 5.3963 / 6.9355 / 13.79% |
| daily | Training mean | Total | 3665 | 5.2517 / 6.6014 / 13.18% | 5.1951 / 6.6176 / 12.87% | 5.3018 / 6.1037 / 13.24% | 5.2596 / 7.0344 / 13.44% |
| daily | Specialty means | medical | 1857 | 3.9726 / 4.8186 / 19.68% | 4.3552 / 5.1600 / 22.58% | 4.0051 / 4.7080 / 18.43% | 3.5586 / 4.5641 / 18.17% |
| daily | Specialty means | surgical | 1006 | 2.6994 / 3.4171 / 24.69% | 2.3017 / 2.8713 / 19.13% | 2.7391 / 3.3921 / 25.60% | 3.0587 / 3.9081 / 30.39% |
| daily | Specialty means | haem/onc | 415 | 1.5317 / 1.9665 / 33.95% | 1.4102 / 1.8104 / 31.45% | 1.3783 / 1.6791 / 36.27% | 1.8015 / 2.3390 / 34.47% |
| daily | Specialty means | paediatric | 315 | 1.5109 / 1.8445 / 44.13% | 1.6290 / 1.9323 / 46.33% | 1.4333 / 1.8028 / 45.74% | 1.4677 / 1.7938 / 40.63% |
| daily | Specialty means | unknown | 72 | 0.7524 / 0.9345 / 96.14% | 0.8303 / 1.0546 / 80.43% | 0.7594 / 0.9780 / 113.91% | 0.6676 / 0.7444 / 103.48% |
| daily | Specialty means | Pooled | 3665 | 2.0934 / 2.9339 / 26.27% | 2.1053 / 2.9324 / 26.08% | 2.0630 / 2.8530 / 25.77% | 2.1108 / 3.0116 / 26.97% |
| daily | Seven-day allocation | medical | 1857 | 3.8697 / 4.6342 / 19.17% | 4.0538 / 4.8704 / 21.01% | 4.1246 / 4.7746 / 18.98% | 3.4389 / 4.2372 / 17.56% |
| daily | Seven-day allocation | surgical | 1006 | 2.7225 / 3.4295 / 24.90% | 2.3810 / 3.0788 / 19.79% | 2.7327 / 3.3559 / 25.54% | 3.0543 / 3.8113 / 30.35% |
| daily | Seven-day allocation | haem/onc | 415 | 1.5472 / 2.0475 / 34.30% | 1.4306 / 1.8811 / 31.90% | 1.2961 / 1.6740 / 34.11% | 1.9067 / 2.4882 / 36.49% |
| daily | Seven-day allocation | paediatric | 315 | 1.4598 / 1.8359 / 42.64% | 1.6205 / 1.9659 / 46.09% | 1.3459 / 1.7374 / 42.95% | 1.4093 / 1.7936 / 39.01% |
| daily | Seven-day allocation | unknown | 72 | 0.7546 / 0.9389 / 96.42% | 0.8367 / 1.0626 / 81.06% | 0.7635 / 0.9844 / 114.53% | 0.6638 / 0.7410 / 102.89% |
| daily | Seven-day allocation | Pooled | 3665 | 2.0707 / 2.8873 / 25.99% | 2.0645 / 2.8890 / 25.58% | 2.0526 / 2.8583 / 25.64% | 2.0946 / 2.9133 / 26.77% |
| hourly | Hour of day | Total | 3665 | 1.0215 / 1.3117 / 61.54% | 1.0193 / 1.3244 / 60.62% | 1.0480 / 1.3289 / 62.83% | 0.9980 / 1.2819 / 61.21% |
| hourly | Hourly allocation | medical | 1857 | 0.7397 / 0.9267 / 87.95% | 0.7022 / 0.8728 / 87.37% | 0.7606 / 0.9402 / 83.99% | 0.7569 / 0.9651 / 92.78% |
| hourly | Hourly allocation | surgical | 1006 | 0.5271 / 0.6907 / 115.70% | 0.5491 / 0.7322 / 109.52% | 0.5352 / 0.6960 / 120.04% | 0.4975 / 0.6411 / 118.63% |
| hourly | Hourly allocation | haem/onc | 415 | 0.2866 / 0.4231 / 152.48% | 0.2848 / 0.4200 / 152.45% | 0.2676 / 0.3879 / 169.00% | 0.3067 / 0.4576 / 140.87% |
| hourly | Hourly allocation | paediatric | 315 | 0.2396 / 0.3773 / 167.93% | 0.2429 / 0.3728 / 165.79% | 0.2323 / 0.3736 / 177.94% | 0.2433 / 0.3851 / 161.62% |
| hourly | Hourly allocation | unknown | 72 | 0.0592 / 0.1769 / 181.46% | 0.0687 / 0.2019 / 159.65% | 0.0549 / 0.1643 / 197.59% | 0.0538 / 0.1610 / 200.24% |
| hourly | Hourly allocation | Pooled | 3665 | 0.3704 / 0.5811 / 111.59% | 0.3695 / 0.5751 / 109.89% | 0.3701 / 0.5806 / 110.94% | 0.3717 / 0.5876 / 113.98% |
| hourly | Matched mean | Total | 3665 | 1.0231 / 1.3129 / 61.64% | 1.0212 / 1.3253 / 60.73% | 1.0498 / 1.3308 / 62.94% | 0.9992 / 1.2827 / 61.29% |
| hourly | LightGBM | Total | 3665 | 1.0253 / 1.3106 / 61.77% | 1.0240 / 1.3256 / 60.90% | 1.0476 / 1.3225 / 62.80% | 1.0050 / 1.2837 / 61.64% |

The seven-day mean won September MAE but the fixed training mean had a small test advantage of 0.00456 arrivals per day. November favored the rolling forecast. The full hour-of-day mean had the lowest overall hourly MAE. On matched rows, LightGBM had 0.00219 higher MAE and 0.00231 lower RMSE. Its November MAE was better than the matched mean. The chosen model remains the clock-hour mean.

The seven-day allocation had lower pooled daily specialty MAE in all three months. Its overall gain came from medical and paediatric estimates. Surgical, haem/onc and unknown had slightly worse MAE. The frozen specialty means remain the selected daily approach. The alternative also reconciles with the rolling daily total. The hourly allocation sums to the full hour-of-day forecast. Daily and hourly forecasts are separately fitted.

## Prediction intervals

The table reports observed coverage, its difference from nominal coverage in percentage points, average width, misses below and above the bounds, and mean interval score. All rows use adaptive Poisson except the fixed daily total. The [interval CSV](../reports/final_interval_metrics.csv) contains all 45 rows. The interval score penalizes wide ranges and misses, with larger penalties at higher nominal levels. Compare scores at the same horizon, series and level.

| Horizon | Series | Level | Coverage | Gap (pp) | Width | Below | Above | Score |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| daily | Total | 80% | 83.70% | 3.70 | 16.217 | 9 | 6 | 22.848 |
| daily | Fixed total | 80% | 83.70% | 3.70 | 16.000 | 12 | 3 | 23.283 |
| daily | medical | 80% | 78.26% | -1.74 | 12.000 | 16 | 4 | 16.457 |
| daily | surgical | 80% | 84.78% | 4.78 | 9.000 | 9 | 5 | 12.478 |
| daily | haem/onc | 80% | 88.04% | 8.04 | 5.000 | 4 | 7 | 6.739 |
| daily | paediatric | 80% | 93.48% | 13.48 | 5.000 | 1 | 5 | 6.087 |
| daily | unknown | 80% | 93.48% | 13.48 | 2.000 | 0 | 6 | 2.761 |
| hourly | Total | 80% | 90.81% | 10.81 | 3.000 | 92 | 111 | 4.114 |
| hourly | medical | 80% | 95.97% | 15.97 | 2.125 | 0 | 89 | 2.628 |
| hourly | surgical | 80% | 96.88% | 16.88 | 1.500 | 0 | 69 | 1.876 |
| hourly | haem/onc | 80% | 95.61% | 15.61 | 0.625 | 0 | 97 | 1.078 |
| hourly | paediatric | 80% | 96.69% | 16.69 | 0.583 | 0 | 73 | 0.918 |
| hourly | unknown | 80% | 96.74% | 16.74 | 0.000 | 0 | 72 | 0.326 |
| daily | Total | 90% | 90.22% | 0.22 | 20.837 | 6 | 3 | 28.228 |
| daily | Fixed total | 90% | 91.30% | 1.30 | 21.000 | 7 | 1 | 29.261 |
| daily | medical | 90% | 92.39% | 2.39 | 15.000 | 7 | 0 | 19.130 |
| daily | surgical | 90% | 88.04% | -1.96 | 12.000 | 8 | 3 | 15.043 |
| daily | haem/onc | 90% | 96.74% | 6.74 | 7.000 | 0 | 3 | 8.087 |
| daily | paediatric | 90% | 95.65% | 5.65 | 6.000 | 1 | 3 | 7.087 |
| daily | unknown | 90% | 93.48% | 3.48 | 2.000 | 0 | 6 | 3.522 |
| hourly | Total | 90% | 96.51% | 6.51 | 3.833 | 12 | 65 | 4.703 |
| hourly | medical | 90% | 97.74% | 7.74 | 2.583 | 0 | 50 | 3.136 |
| hourly | surgical | 90% | 97.92% | 7.92 | 1.708 | 0 | 46 | 2.197 |
| hourly | haem/onc | 90% | 98.05% | 8.05 | 0.958 | 0 | 43 | 1.357 |
| hourly | paediatric | 90% | 98.05% | 8.05 | 0.875 | 0 | 43 | 1.264 |
| hourly | unknown | 90% | 97.15% | 7.15 | 0.042 | 0 | 63 | 0.612 |
| daily | Total | 95% | 94.57% | -0.43 | 24.772 | 3 | 2 | 33.033 |
| daily | Fixed total | 95% | 92.39% | -2.61 | 25.000 | 6 | 1 | 35.000 |
| daily | medical | 95% | 96.74% | 1.74 | 19.000 | 3 | 0 | 22.043 |
| daily | surgical | 95% | 96.74% | 1.74 | 14.000 | 3 | 0 | 15.304 |
| daily | haem/onc | 95% | 98.91% | 3.91 | 8.000 | 0 | 1 | 8.870 |
| daily | paediatric | 95% | 98.91% | 3.91 | 8.000 | 0 | 1 | 8.435 |
| daily | unknown | 95% | 98.91% | 3.91 | 3.000 | 0 | 1 | 3.435 |
| hourly | Total | 95% | 98.69% | 3.69 | 4.625 | 0 | 29 | 5.241 |
| hourly | medical | 95% | 99.00% | 4.00 | 3.083 | 0 | 22 | 3.518 |
| hourly | surgical | 95% | 98.96% | 3.96 | 2.125 | 0 | 23 | 2.578 |
| hourly | haem/onc | 95% | 99.46% | 4.46 | 1.375 | 0 | 12 | 1.592 |
| hourly | paediatric | 95% | 99.23% | 4.23 | 1.125 | 0 | 17 | 1.433 |
| hourly | unknown | 95% | 99.05% | 4.05 | 0.500 | 0 | 21 | 0.880 |
| daily | Pooled | 80% | 87.61% | 7.61 | 6.600 | 30 | 27 | 8.904 |
| hourly | Pooled | 80% | 96.38% | 16.38 | 0.967 | 0 | 400 | 1.365 |
| daily | Pooled | 90% | 93.26% | 3.26 | 8.400 | 16 | 15 | 10.574 |
| hourly | Pooled | 90% | 97.78% | 7.78 | 1.233 | 0 | 245 | 1.713 |
| daily | Pooled | 95% | 98.04% | 3.04 | 10.400 | 6 | 3 | 11.617 |
| hourly | Pooled | 95% | 99.14% | 4.14 | 1.642 | 0 | 95 | 2.000 |

The daily adaptive forecast improved interval scores at all levels relative to the fixed reference. At 95% it missed three days below and two above. Hourly coverage exceeded nominal levels, with 29 upper misses at 95%. The 80% unknown hourly interval was always [0, 0]. It covered 96.74% of hours while missing all 72 positive hours. Pooled coverage can hide undercoverage, including daily medical at 80% and surgical at 90%. Specialty intervals describe individual counts. The total interval is calculated directly from total demand.

## Simulated surge detection

The new seed 1503 placed 240 events across 20 copies of the same test period. Every scenario contained 12 events spanning 55 injected hours. The rates below are averages across scenarios. A true positive is an alert on an injected hour. Event detection requires at least one alert during the event. Delay is measured to hour close and excludes missed events.

| Detector | Precision | Recall | F1 | False positive rate | Events detected | Delay (h) | Outside alerts/day |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Poisson bound | 0.4432 | 0.4091 | 0.4252 | 1.30% | 158/240 (65.83%) | 2.562 | 0.305 |
| Poisson tail | 0.4432 | 0.4091 | 0.4252 | 1.30% | 158/240 (65.83%) | 2.562 | 0.305 |
| Residual | 0.3506 | 0.4591 | 0.3974 | 2.16% | 169/240 (70.42%) | 2.363 | 0.505 |
| CUSUM | 0.4027 | 0.4218 | 0.4118 | 1.59% | 179/240 (74.58%) | 2.655 | 0.372 |

The Poisson rules matched exactly and showed the highest precision and F1. CUSUM caught 21 additional events, with about six more outside-event alerts per 92-day scenario. Residual alerts exceeded the development budget of 0.5 per day. The Poisson event detection rate varied by 11.11 percentage points across placements, compared with 9.55 for CUSUM and 11.30 for residuals. The test scenarios have fewer injected hours per day than September, which affects precision. All scenarios share one underlying series.

On unmodified observations, the Poisson rules each flagged 29 hours (0.315/day), residuals flagged 48 (0.522/day) and CUSUM flagged 35 (0.380/day). These counts have no verified surge labels.

[Scenario averages and standard deviations](../reports/final_surge_summary.csv) · [Run metrics](../reports/final_surge_runs.csv) · [Event log](../reports/final_surge_events.csv) · [Event decisions](../reports/final_surge_decisions.csv) · [Unmodified alerts](../reports/final_surge_unmodified.csv)

## Reproduction

The source is [UCL-CORU PatientFlow](https://github.com/UCL-CORU/patientflow), reference checkout `dd94fe7fba8696844875d1b85861183f9a7e3bd7`. From the project root in Windows CMD, obtain the original file in a separate checkout. Use a fresh destination for the clone. The original file and the local copy had identical SHA-256 hashes.

```bat
cd /d C:\Projects\hospital-patient-flow
git clone https://github.com/UCL-CORU/patientflow.git ..\patientflow-source
git -C ..\patientflow-source checkout dd94fe7fba8696844875d1b85861183f9a7e3bd7
if not exist data\raw mkdir data\raw
copy ..\patientflow-source\data-synthetic\inpatient_arrivals.csv data\raw\inpatient_arrivals.csv
certutil -hashfile data\raw\inpatient_arrivals.csv SHA256
git check-ignore data/raw/inpatient_arrivals.csv
```

Check the digest against the protocol. With Python 3.10.11 and the [pinned requirements](../requirements.txt), run the [README sequence](../README.md#reproduce-the-reports-and-hourly-features) to regenerate all phases. For the final evaluation alone, keep the existing calibration report and run the following.

```bat
call .venv\Scripts\activate.bat
python -m scripts.final_evaluation
python -m unittest discover -s tests -v
python -m pip check
git diff --check
```

The [evaluation script](../scripts/final_evaluation.py) writes eight summary and event CSVs under reports, including the [training profile](../reports/final_training_profile.csv). Detailed point forecasts, intervals and simulations remain in Git-ignored `data/final/`. No model files are required.

## Verification

The original environment and a fresh Windows Python 3.10 environment passed all 11 tests and dependency checks. The fresh run reproduced all 11 output files byte for byte. The checks recalculated 92 point metric rows, 45 interval rows and 80 simulated detector runs. They checked 41,676 interval records, chronological boundaries, changes to future observations, specialty sums, missing inputs and dashboard controls. The raw data hash remained unchanged. The original validation reports were preserved.
