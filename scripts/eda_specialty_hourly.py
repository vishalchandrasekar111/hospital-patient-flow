from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

arrivals = pd.read_csv("data/raw/inpatient_arrivals.csv", parse_dates=["arrival_datetime"])
arrivals["specialty"] = arrivals["specialty"].fillna("unknown")
arrivals["date"] = arrivals["arrival_datetime"].dt.normalize()

all_days = pd.date_range(arrivals["date"].min(), arrivals["date"].max(), freq="D")
by_specialty = (
    arrivals.groupby(["date", "specialty"])
    .size()
    .unstack(fill_value=0)
    .reindex(all_days, fill_value=0)
)

summary = pd.DataFrame({"mean": by_specialty.mean(), "variance": by_specialty.var()})
summary["variance_to_mean"] = summary["variance"] / summary["mean"]
print(summary.round(2))

total = by_specialty.sum(axis=1)
print("\nLag-1 autocorrelation:", round(total.autocorr(lag=1), 3))
print("Lag-7 autocorrelation:", round(total.autocorr(lag=7), 3))

hourly = arrivals.groupby(arrivals["arrival_datetime"].dt.hour).size()
print("\nArrivals by hour:")
print(hourly)

unknown = arrivals[arrivals["specialty"] == "unknown"]
print("\nMissing specialty by month:")
print(unknown.groupby(unknown["arrival_datetime"].dt.month).size())

figure_dir = Path("reports/figures")
plt.figure(figsize=(8, 4))
hourly.plot(kind="bar")
plt.xlabel("Hour of day")
plt.ylabel("Arrivals")
plt.title("Inpatient arrivals by hour")
plt.tight_layout()
plt.savefig(figure_dir / "arrivals_by_hour.png", dpi=150)
plt.show()