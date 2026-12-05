from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

data_path = Path("data/raw/inpatient_arrivals.csv")
figure_dir = Path("reports/figures")
figure_dir.mkdir(parents=True, exist_ok=True)

arrivals = pd.read_csv(data_path, parse_dates=["arrival_datetime"])
daily = arrivals.groupby(arrivals["arrival_datetime"].dt.date).size()
daily.index = pd.to_datetime(daily.index)

mean = daily.mean()
variance = daily.var()
print("Mean daily arrivals:", round(mean, 2))
print("Variance:", round(variance, 2))
print("Variance / mean:", round(variance / mean, 2))

day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
weekday_mean = daily.groupby(daily.index.day_name()).mean().reindex(day_order).round(2)
print("\nAverage arrivals by weekday:")
print(weekday_mean)

monthly_mean = daily.groupby(daily.index.month).mean().round(2)
print("\nAverage arrivals by month:")
print(monthly_mean)

z_scores = (daily - mean) / daily.std()
print("\nDays above +2 std:", (z_scores > 2).sum())
print("Days above +3 std:", (z_scores > 3).sum())
print(daily[z_scores > 2])

plt.figure(figsize=(12, 4))
plt.plot(daily.index, daily.values, label="Daily arrivals")
plt.plot(daily.index, daily.rolling(7).mean(), label="7-day average")
plt.axhline(mean + 2 * daily.std(), color="red", linestyle="--", label="Mean + 2 std")
plt.legend()
plt.title("Daily inpatient arrivals")
plt.tight_layout()
plt.savefig(figure_dir / "daily_arrivals.png", dpi=150)
plt.show()