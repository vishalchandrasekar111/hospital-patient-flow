# Hourly feature engineering

At the start of each hour, the **target** is the number of inpatient arrivals during that hour. A **feature** is an input available when the forecast is made. At 13:00, for example, the calendar already gives the hour and weekday. The latest complete arrival count covers 12:00–12:59.

The [feature script](../scripts/feature_engineering_hourly.py) reuses the hourly baseline loader. It writes a local CSV with 7,344 rows and 23 columns. The columns are `timestamp`, `split`, `target` and 20 candidate features. Use the timestamp for alignment and the split for evaluation. Keep the target separate from the inputs.

## Candidate features

| Group | Count | Meaning |
| --- | ---: | --- |
| Calendar | 3 | Hour of day (0–23), weekday (Monday 0 to Sunday 6) and weekend flag (1 on Saturday or Sunday) |
| Cyclical encoding | 4 | Sine and cosine pairs for the 24-hour and seven-day cycles |
| Lags | 6 | Counts 1, 2, 3, 24, 48 and 168 hours earlier |
| Rolling means | 5 | Average count across the previous 3, 6, 12, 24 and 168 completed hours |
| Rolling standard deviations | 2 | Variation in counts across the previous 24 and 168 completed hours, using sample standard deviation |

**Cyclical encoding** places each hour or weekday on a circle. The sine and cosine give its two coordinates. This keeps 23:00 close to midnight and Sunday close to Monday. The raw numbers alone place these pairs far apart.

**Lags** retrieve a single earlier count. For example, lag 24 is the count for the same hour yesterday. **Rolling statistics** summarize a sequence of earlier counts. The mean describes the typical count and the standard deviation describes how much the counts vary.

## Timing and missing history

The script applies `shift(1)` before each rolling calculation. Without the shift, a three-hour mean at 13:00 would include the 13:00 target. With the shift it uses 10:00, 11:00 and 12:00. Including the target would cause data leakage by giving a model information that becomes available only after the forecast.

All windows use completed hours and require the full history. The script computes features on the continuous timeline, so the first September forecast can use August observations. This assumes counts are available immediately after each hour ends. There is no backward filling, centered window or fitted transformation.

| Split | Hours | Rows missing history | Complete rows |
| --- | ---: | ---: | ---: |
| Training | 4,416 | 168 | 4,248 |
| Validation | 720 | 0 | 720 |
| Test | 2,208 | 0 | 2,208 |

The first seven days contain 651 missing feature values across 168 rows. Each lag or rolling window of length *n* has exactly *n* missing entries at the start. These entries stay blank in the CSV. The 1,965 zero-arrival hours are observed counts and remain in the timeline. For a future comparison using all features, use the 4,248 complete training rows and all 720 validation hours.

## Training-only observations

The [feature summary](../reports/hourly_feature_summary.csv) gives definitions, data types, availability, missing counts, descriptive statistics and Pearson correlations with the target. Each statistic uses the training rows available for that feature. Correlation measures linear association on a scale from −1 to 1.

- The previous hour's count had a median of 1 and a middle 50% range of 0–3 arrivals. The 24-hour mean had a median of 1.75 and a narrower middle range of 1.58–1.92. Averaging smooths short-term changes.
- Hour-of-day cosine had a correlation of −0.464 with arrivals. Its value is highest around midnight and lowest around noon, consistent with the daytime peak in training.
- The three-hour rolling mean correlated at 0.365, while the 24-hour mean correlated at −0.003. The weekend flag correlated at 0.001.

These are candidate inputs. Several describe overlapping patterns, and some may add noise. A weak linear correlation can also hide a nonlinear relationship. Use validation MAE to compare future models with the [hour-of-day baseline](../reports/baseline_hourly_results.csv) of 0.996 arrivals per hour. The synthetic dataset covers only ten months, and the existing daily test results have already been examined.

## Verification

The script changes the current and all future counts at eight checkpoints, including split boundaries and the first complete row. It rebuilds the features and checks that all values through the changed hour stay identical. An independent check matched the target to raw timestamps and recomputed the lag and rolling values. Two runs produced identical CSV files.
