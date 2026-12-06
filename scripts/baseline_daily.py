import pandas as pd
import numpy as np

arrivals = pd.read_csv("data/raw/inpatient_arrivals.csv", parse_dates=["arrival_datetime"])
arrivals["date"] = arrivals["arrival_datetime"].dt.normalize()

daily = arrivals.groupby("date").size()
all_days = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
daily = daily.reindex(all_days, fill_value=0)

labels_per_day = arrivals.groupby("date")["training_validation_test"].nunique()
print("Days with more than one split label:", (labels_per_day > 1).sum())

split = arrivals.groupby("date")["training_validation_test"].first().reindex(all_days)
print(split.value_counts())

train_mean = daily[split == "train"].mean()

predictions = pd.DataFrame({
    "actual": daily,
    "train_mean": train_mean,
    "yesterday": daily.shift(1),
    "same_weekday_last_week": daily.shift(7),
    "moving_avg_7": daily.shift(1).rolling(7).mean(),
})

def score(actual, predicted):
    error = actual - predicted
    return pd.Series({
        "MAE": error.abs().mean(),
        "RMSE": np.sqrt((error ** 2).mean()),
        "WAPE": error.abs().sum() / actual.sum(),
    })

rows = []
for name in ["train_mean", "yesterday", "same_weekday_last_week", "moving_avg_7"]:
    for part in ["valid", "test"]:
        mask = split == part
        result = score(predictions.loc[mask, "actual"], predictions.loc[mask, name])
        result["model"] = name
        result["split"] = part
        rows.append(result)

results = pd.DataFrame(rows).set_index(["model", "split"]).round(3)
print(results)
results.to_csv("reports/baseline_daily_results.csv")