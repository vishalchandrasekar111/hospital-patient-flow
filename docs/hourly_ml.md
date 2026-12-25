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

## Phase 10B expanding-window selection

**Recommendation — retain the hour-of-day mean.** The strongest ML challenger improved mean cross-validation MAE by 0.083%, but the matched baseline had lower September MAE and RMSE. A table of 24 hourly averages is easy to maintain and interpret.

### How the folds work

Cross-validation repeats a forecast on several later periods. Each fold expands the training window by one month and evaluates the next month. The first 168 hours supply history, so every model and the hour-of-day reference start fitting on March 8. The rolling one-hour-ahead definition stays the same. Earlier completed counts can supply later features within a validation month. Model parameters and any scaling stay fixed during that month.

| Training months | Validation | Training hours | Validation hours |
| --- | --- | ---: | ---: |
| March–May | June | 2,040 | 720 |
| March–June | July | 2,760 | 744 |
| March–July | August | 3,504 | 744 |

The script checks timestamps and rebuilds the features from the observed counts. Each fit uses a fresh model and fits any scaler only on the fold's training rows. It ranks candidates by the arithmetic mean of the three monthly MAEs, with mean RMSE as a tiebreaker. Each month has equal weight. The sample standard deviation of monthly MAE describes how much the error varies across folds.

### Limited search

Hyperparameters are settings chosen before fitting. Regularization limits how strongly a model can respond to the training sample. Ridge and Poisson regression penalize large coefficients, with larger alpha giving a stronger penalty. Shallower trees and larger minimum leaf sizes limit how finely a tree can divide the data.

The search kept all 12 original configurations from the initial comparison and added ten variants. The previously examined September results informed which feature groups to explore. Ranking used March–August only.

| Family | Additional settings | Fits per fold |
| --- | --- | ---: |
| Ridge | B and C, each with alpha 1 and 100, training-only StandardScaler | 4 |
| Poisson | B with alpha 0.01 and 1.0 alongside the original 0.1 | 2 |
| Random forest | A with (maximum depth, minimum leaf samples) of (4, 30) and (6, 50) | 2 |
| LightGBM | A with (maximum depth, leaves, minimum child samples, L2 penalty) of (3, 7, 60, 1) and (4, 10, 100, 5) | 2 |

Tree models retained seed 42, one worker and 100 trees. LightGBM retained its Poisson objective and learning rate of 0.05. The script clips predictions below zero before scoring. The [configuration report](../reports/hourly_cv_configs.csv) records all settings.

### Internal results

The selected challenger was LightGBM A with depth 4, 10 leaves, 100 minimum child samples and L2 penalty 5. The script fixed this choice before reading September. The fold results below use WAPE as a percentage.

| Month | Model | MAE | RMSE | WAPE |
| --- | --- | ---: | ---: | ---: |
| June | Hour of day | 1.075556 | 1.355672 | 60.50% |
| June | Selected LightGBM | 1.074852 | 1.352778 | 60.46% |
| July | Hour of day | 1.021412 | 1.290971 | 58.86% |
| July | Selected LightGBM | 1.020667 | 1.290732 | 58.82% |
| August | Hour of day | 1.015853 | 1.318749 | 60.17% |
| August | Selected LightGBM | 1.014720 | 1.318067 | 60.11% |

LightGBM had slightly lower MAE in all three months. Its mean MAE was 1.036746 with a standard deviation of 0.033134. The reference averaged 1.037607 with a standard deviation of 0.032982. Their mean RMSEs were 1.320526 and 1.321797 respectively. The gain was small and monthly variability was similar.

Linear C, the initial September leader, ranked 14th of 23 with mean MAE 1.043095. Random forest C averaged 0.934245 training MAE and 1.045994 validation MAE, consistent with overfitting. The selected LightGBM averaged 1.045314 training MAE. Its training error was close to its validation error.

### September comparison and uncertainty

Both models were refitted on the same 4,248 eligible training hours. September had already been used for the initial model comparison, so it is a reused validation period. October–December hourly outcomes remain reserved for final evaluation.

| Model | MAE | RMSE | WAPE |
| --- | ---: | ---: | ---: |
| Hour of day | 0.997960 | 1.313720 | 57.85% |
| Selected LightGBM | 0.999818 | 1.315466 | 57.96% |

For every hour, subtract the baseline's absolute error from LightGBM's absolute error. The mean difference was +0.001858 arrivals per hour, favoring the baseline. LightGBM had lower error in 356 hours and higher error in 364. Its daily MAE was lower on 13 of 30 days.

The day-block bootstrap draws 30 whole days with replacement from September, keeping the two forecasts paired and each day's 24 hours together. Across 10,000 draws with seed 42, the middle 95% of mean differences ranged from −0.004655 to +0.008449. The interval includes zero. This estimate assumes days are exchangeable and overlooks dependence between days. It covers only the observed synthetic month and fixed fitted models. It cannot account for model selection or establish performance on new months.

Run `python scripts/tune_hourly_models.py` after feature engineering. The script writes its own reports alongside the initial experiments.

[All 69 fold results](../reports/hourly_cv_folds.csv) · [All 23 rankings](../reports/hourly_cv_summary.csv) · [September comparison](../reports/hourly_selected_validation.csv) · [Ranking chart](../reports/figures/hourly_cv_ranking.png) · [Stability chart](../reports/figures/hourly_cv_stability.png)
