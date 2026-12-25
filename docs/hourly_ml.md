# Initial hourly model comparison

## Forecast and data

At the start of each hour, predict the expected number of inpatient arrivals during that hour. The [feature pipeline](hourly_features.md) uses the calendar and completed hours only. A September forecast can use earlier September observations as they become available. Model parameters remain fixed throughout validation.

The [training script](../scripts/train_hourly_models.py) reads the first 5,136 hours of the processed CSV, ending on September 30, 2031 at 23:00. It checks the timeline, split labels and reconstructed features. The first 168 hours lack a full week of history. Every candidate uses the same 4,248 complete hours from March 8 through August 31 and all 720 September hours. The timestamp indexes rows, the split assigns periods and the target supplies the observed count. These three fields are excluded from model inputs.

## Feature ablation

Feature ablation compares the same algorithm with different inputs. Here each group adds a block of features while keeping the training rows and model settings fixed.

| Group | Inputs | Count |
| --- | --- | ---: |
| A | Hour, weekday, weekend flag and sine/cosine pairs for hour and weekday | 7 |
| B | A plus counts from 1, 2, 3, 24, 48 and 168 hours earlier | 13 |
| C | B plus rolling means over 3, 6, 12, 24 and 168 hours and sample standard deviations over 24 and 168 hours | 20 |

## Model configurations

Each algorithm learns from the training inputs and their observed counts. The tree models use seed 42 and one worker. The initial settings were fixed before scoring.

| Model | How it learns | Settings |
| --- | --- | --- |
| Linear regression | Adds weighted inputs and an intercept to minimize squared errors | Ordinary least squares with intercept |
| Poisson regression | Models the logarithm of the expected count as a weighted sum. Exponentiating gives a positive prediction. | Training-only StandardScaler, L2 penalty alpha 0.1, maximum 1,000 iterations |
| Random forest | Averages trees fitted to different samples of the training rows | 100 trees, depth at most 8, at least 10 samples per leaf |
| LightGBM | Adds trees sequentially to reduce errors under a Poisson count objective | 100 trees, learning rate 0.05, at most 15 leaves per tree, at least 30 samples per leaf |

StandardScaler uses training means and standard deviations to put inputs on comparable scales before the Poisson penalty is applied. The other models use the original feature values. Linear regression predictions below zero are clipped to zero before scoring. All three linear experiments had zero negative predictions in training and validation. Metrics use continuous expected counts.

## Evaluation

The original hour-of-day reference averages each clock hour over all 4,416 training hours. The matched reference uses the same 4,248 rows as the candidates. Both forecast the same 720 validation hours. The results CSV ranks all 14 rows by unrounded validation MAE.

- MAE averages absolute errors in arrivals per hour. RMSE gives larger errors more weight by squaring them before averaging.
- WAPE divides total absolute error by total observed arrivals. The CSV stores this as a fraction. Validation contained 1,242 arrivals.
- Percentage improvement is 100 × (reference MAE − candidate MAE) / reference MAE. Positive values mean lower error.

| Reference | Validation MAE | Validation RMSE | Validation WAPE |
| --- | ---: | ---: | ---: |
| Full | 0.9959390096618358 | 1.3131737363705953 | 0.5773559476300497 |
| Matched | 0.9979598242310107 | 1.313719792559223 | 0.5785274343368177 |

## Findings

Linear regression with group C led validation MAE at 0.993091. It improved on the full reference by 0.286% and the matched reference by 0.488%. Against the full reference, that amounts to about 2.05 fewer units of absolute error summed across 720 hours. Its RMSE was higher at 1.320283. The full reference performed better on the metric that gives larger errors more weight.

Adding lags improved linear and Poisson regression MAE. Adding rolling statistics improved linear regression by another 0.001196 arrivals per hour. Both tree models had their lowest validation MAE with calendar inputs alone.

Overfitting occurs when a model learns details of the training sample that transfer poorly to new observations. Random forest training MAE fell from 1.021293 with A to 0.947855 with C, while validation MAE rose from 1.002700 to 1.022934. This pattern suggests overfitting. The months also differ in their observed counts, so a training–validation gap alone is insufficient to diagnose it.

Limited tuning is justified for testing whether shallower trees or larger leaves reduce that gap. First check whether the small linear gains persist across chronological windows within training. Repeatedly choosing settings on one synthetic September risks fitting that month. The hourly test period remains reserved for final evaluation. No final model has been selected.

## Reproduction and checks

Run `python scripts/feature_engineering_hourly.py` followed by `python scripts/train_hourly_models.py` from the project root. The environment used Python 3.10.11, scikit-learn 1.7.2, LightGBM 4.6.0, joblib 1.5.2 and threadpoolctl 3.8.0.

Independent checks matched targets to the source records, reproduced the original baseline at full precision and recalculated all 84 training and validation metrics. Repeated fits reproduced the saved predictions. A second run produced byte-identical CSVs and figures.

[Training and validation metrics](../reports/hourly_ml_results.csv) · [All 720 validation forecasts](../reports/hourly_validation_predictions.csv) · [Model comparison](../reports/figures/hourly_ml_comparison.png) · [Feature ablation](../reports/figures/hourly_feature_ablation.png) · [First validation week](../reports/figures/hourly_validation_forecasts.png)
