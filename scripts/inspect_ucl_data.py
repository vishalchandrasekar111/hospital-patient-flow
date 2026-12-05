# scripts/inspect_ucl_data.py
# Purpose: verify what is really inside the UCL PatientFlow synthetic data.
# Data stays in the reference folder. We do NOT copy it into our repo.

from pathlib import Path
import pandas as pd

DATA_DIR = Path(r"C:\Projects\reference\patientflow\data-synthetic")

# ---------- 1. ED visit snapshots ----------
ed = pd.read_csv(DATA_DIR / "ed_visits.csv")

print("=== ed_visits.csv ===")
print("Rows:", len(ed))
print("Columns:", ed.shape[1])
print("Unique visit_number:", ed["visit_number"].nunique())
print("Snapshots per visit (mean):", round(len(ed) / ed["visit_number"].nunique(), 2))
print("snapshot_date range:", ed["snapshot_date"].min(), "to", ed["snapshot_date"].max())
print("Unique snapshot dates:", ed["snapshot_date"].nunique())
print("prediction_time values:\n", ed["prediction_time"].value_counts())
print("is_admitted counts (snapshots):\n", ed["is_admitted"].value_counts())
print("Unique admitted visits:", ed.loc[ed["is_admitted"], "visit_number"].nunique())
print("specialty counts (snapshots):\n", ed["specialty"].value_counts(dropna=False))

print("\nTop 10 columns by missing values (%):")
missing_pct = (ed.isna().mean() * 100).round(1).sort_values(ascending=False)
print(missing_pct.head(10))

# ---------- 2. Inpatient arrivals ----------
inp = pd.read_csv(DATA_DIR / "inpatient_arrivals.csv")

print("\n=== inpatient_arrivals.csv ===")
print("Rows:", len(inp))
print("Columns:", list(inp.columns))
print("Missing values per column:\n", inp.isna().sum())
print("Duplicate rows:", inp.duplicated().sum())
print("Split counts:\n", inp["training_validation_test"].value_counts())
print("Specialty counts:\n", inp["specialty"].value_counts())

inp["arrival_datetime"] = pd.to_datetime(inp["arrival_datetime"])
print("arrival_datetime dtype:", inp["arrival_datetime"].dtype)
print("Arrival range:", inp["arrival_datetime"].min(), "to", inp["arrival_datetime"].max())

# Daily arrival counts
daily = inp.groupby(inp["arrival_datetime"].dt.date).size()
print("\nDays with at least one arrival:", len(daily))
print("Daily arrivals summary:")
print(daily.describe().round(2))
print("Busiest 5 days:\n", daily.sort_values(ascending=False).head(5))

# Split date boundaries (important for time-based splitting later)
print("\nDate range of each split:")
print(inp.groupby("training_validation_test")["arrival_datetime"].agg(["min", "max"]))