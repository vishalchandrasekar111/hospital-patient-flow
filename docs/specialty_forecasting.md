# Specialty-level inpatient arrival forecasting

The target is the number of arrivals in each specialty during the next day or hour. Daily forecasts are made at midnight for that day. Hourly forecasts are made at the start of each hour. Both assume completed periods are available immediately. The data are synthetic and the dates are fictional. Arrival counts alone cannot establish bed occupancy or shortage risk.

## Data and sparsity

The [script](../scripts/forecast_specialty.py) identifies the categories from training data and assigns missing labels to `unknown`. It checks for unseen labels before aggregation. A new label would require an explicit handling decision. All 226 missing labels are retained, including 128 in training and 26 in validation.

| Split | Months in 2031 | Days | Hours |
| --- | --- | ---: | ---: |
| Training | March–August | 184 | 4,416 |
| Validation | September | 30 | 720 |
| Test | October–December | 92 | 2,208 |

Every specialty has a count for every hour, including zeros. The script sums those hours into days and checks both timelines against total arrivals at every timestamp. The 7,344 hours and 306 days each account for 12,636 arrivals. Test data were used only for aggregation checks.

| Specialty | Training arrivals | Zero days | Zero hours |
| --- | ---: | ---: | ---: |
| medical | 4,034 | 0.00% | 44.95% |
| surgical | 2,143 | 0.00% | 64.43% |
| haem/onc | 780 | 0.54% | 84.08% |
| paediatric | 644 | 1.63% | 87.07% |
| unknown | 128 | 50.00% | 97.12% |

Sparse counts contain many zeros. Paediatric was the least frequent named specialty, followed by haem/onc. The rarest category was unknown. Even a small hourly error can be large relative to the few arrivals in these groups.

## Forecasting methods

**Bottom-up** forecasts start with individual specialties and add them to obtain a total. The simplest methods average training counts by specialty, either over all days, all hours or the same clock hour across training days.

**Top-down** forecasts start with an overall estimate and divide it using each specialty's share of the 7,729 training arrivals. The daily reference is the training mean of 42.0054 arrivals. Multiplying it by each training share gives exactly the same forecasts as the daily specialty means. A second daily method uses the total over the previous seven completed days divided by seven. It shifts the history by one day before averaging.

The hourly reference uses the selected hour-of-day approach fitted on all 4,416 training hours. This matches the original hourly baseline. The 4,248-hour comparison in Phase 10B controlled for a week of missing lag features. The specialty methods require no lag history for hourly fitting.

**Poisson regression** estimates expected counts from calendar inputs. Each group has positive training volume, so all five were included. The daily model uses a weekend indicator. The hourly model adds sine and cosine of the hour to represent the daily cycle. Each fit uses an intercept, L2 penalty 0.1 and at most 1,000 iterations. The small set of inputs limits complexity for sparse categories.

## September results

The primary selection metric is pooled specialty MAE, which averages absolute errors over all specialty-period pairs. Total MAE first adds the forecasts and then measures the error, so errors in different specialties can cancel. RMSE gives larger errors more weight. WAPE divides summed absolute error by actual arrivals and is reported only for positive totals. All five validation groups had positive volume. The CSV stores WAPE as a fraction.

| Period | Method | Pooled MAE | Pooled RMSE | Pooled WAPE | Total MAE | Total RMSE | Total WAPE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily | Training mean | 2.242826 | 3.098409 | 27.09% | 4.734058 | 5.739328 | 11.43% |
| Daily | Top-down mean | 2.242826 | 3.098409 | 27.09% | 4.734058 | 5.739328 | 11.43% |
| Daily | Top-down seven-day | 2.255995 | 3.037252 | 27.25% | 4.585714 | 5.791913 | 11.08% |
| Daily | Poisson | 2.256410 | 3.122498 | 27.25% | 4.731896 | 5.731837 | 11.43% |
| Daily | Reconciled Poisson | 2.257185 | 3.123223 | 27.26% | 4.734058 | 5.739328 | 11.43% |
| Hourly | Training mean | 0.403290 | 0.630678 | 116.90% | 1.283348 | 1.603818 | 74.40% |
| Hourly | Hour of day | 0.370610 | 0.584154 | 107.42% | 0.995939 | 1.313174 | 57.74% |
| Hourly | Top-down | 0.370433 | 0.583217 | 107.37% | 0.995939 | 1.313174 | 57.74% |
| Hourly | Poisson | 0.380955 | 0.588376 | 110.42% | 1.022937 | 1.351056 | 59.30% |
| Hourly | Reconciled Poisson | 0.370698 | 0.584906 | 107.45% | 0.995939 | 1.313174 | 57.74% |

**Daily selection.** Use the specialty training means. The seven-day total reduced total MAE and pooled RMSE but increased pooled MAE. If the priority is consistency with the seven-day daily total, use its top-down allocation and accept that trade-off.

**Hourly selection.** Allocate the hour-of-day forecast using training shares. Its pooled MAE was only 0.000177 lower than separate hourly clock means. This small difference on one synthetic month provides limited evidence of a lasting advantage. The fixed shares also avoid estimating a separate rate for each sparse specialty and hour.

### Selected forecasts by specialty

| Specialty | September arrivals | Daily MAE | Daily RMSE | Daily WAPE | Hourly MAE | Hourly RMSE | Hourly WAPE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| medical | 631 | 4.023 | 4.929 | 19.13% | 0.716 | 0.894 | 81.70% |
| surgical | 356 | 3.443 | 4.004 | 29.02% | 0.551 | 0.726 | 111.38% |
| haem/onc | 133 | 1.767 | 2.164 | 39.85% | 0.291 | 0.460 | 157.74% |
| paediatric | 96 | 1.300 | 1.544 | 40.63% | 0.232 | 0.356 | 173.85% |
| unknown | 26 | 0.681 | 0.782 | 78.60% | 0.062 | 0.192 | 172.45% |

Hourly WAPE can exceed 100% when absolute errors across quiet and busy hours add up to more than the observed volume. For example, the unknown category averaged only 0.062 absolute error per hour, but had just 26 arrivals in September.

## Reconciliation

Reconciliation makes the specialty forecasts add up to a chosen total. The gap is the sum of specialty predictions minus the corresponding total forecast. The daily training means and hourly clock means already sum to their respective references. The constant hourly means differ from the clock-specific total by 0.908288 arrivals per hour on average in absolute terms.

Independent Poisson estimates differed from the reference on all 30 days and all 720 hours. The mean absolute gap was 0.037118 per day and 0.334609 per hour, with maxima of 0.064955 and 0.653306. Dividing each predicted count by the sum of the Poisson predictions and multiplying by the reference total preserves the predicted shares and keeps forecasts non-negative. This reduced both gaps to zero within numerical precision. It improved hourly pooled MAE but slightly worsened daily pooled MAE.

Top-down forecasts match their own total at every timestamp. Daily and hourly models are separate, so the 24 hourly forecasts can sum to a different daily specialty count. September has already been examined and the chosen methods still need final evaluation.

## Reproduction and checks

Run `python scripts/forecast_specialty.py` from the project root. Independent checks matched every timestamp, specialty and split to the raw records, recomputed 70 metric rows and checked all 10 reconciliation summaries. Changing current and future counts at each September day left the seven-day forecast through that day unchanged. Two runs produced identical files.

[Training summary](../reports/specialty_training_summary.csv) · [All metrics](../reports/specialty_metrics.csv) · [Validation predictions](../reports/specialty_validation_predictions.csv) · [Reconciliation gaps](../reports/specialty_reconciliation.csv)

[Training demand](../reports/figures/specialty_training_demand.png) · [Model comparison](../reports/figures/specialty_validation_mae.png) · [Reconciliation chart](../reports/figures/specialty_reconciliation.png)
