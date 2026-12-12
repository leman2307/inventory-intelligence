
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path


# Load dataset
df = pd.read_csv(
    "data/synthetic_consumption.csv",
    parse_dates=["date"]
)

df = df.sort_values("date").reset_index(drop=True)

# Create output directory
output_dir = Path("reports/figures")
output_dir.mkdir(parents=True, exist_ok=True)

# Additional columns for analysis
df["day_of_week"] = df["date"].dt.day_name()
df["month"] = df["date"].dt.month
df["rolling_mean_7"] = df["consumption"].rolling(7).mean()

sns.set_theme(style="whitegrid")


# 1. Daily consumption and rolling average
plt.figure(figsize=(14, 5))

plt.plot(
    df["date"],
    df["consumption"],
    alpha=0.5,
    label="Daily consumption"
)

plt.plot(
    df["date"],
    df["rolling_mean_7"],
    color="red",
    linewidth=2,
    label="7-day rolling average"
)

plt.title("Synthetic Daily Milk Consumption")
plt.xlabel("Date")
plt.ylabel("Consumption (ml)")
plt.legend()
plt.tight_layout()

plt.savefig(
    output_dir / "daily_consumption.png",
    dpi=150
)
plt.close()


# 2. Average consumption by weekday
weekday_order = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

weekday_avg = (
    df.groupby("day_of_week")["consumption"]
    .mean()
    .reindex(weekday_order)
)

plt.figure(figsize=(10, 5))

weekday_avg.plot(kind="bar", color="steelblue")

plt.title("Average Consumption by Day of Week")
plt.xlabel("Day")
plt.ylabel("Average consumption (ml)")
plt.xticks(rotation=30)
plt.tight_layout()

plt.savefig(
    output_dir / "weekly_seasonality.png",
    dpi=150
)
plt.close()


# 3. Monthly average consumption
monthly_avg = df.groupby("month")["consumption"].mean()

plt.figure(figsize=(10, 5))

monthly_avg.plot(
    kind="line",
    marker="o"
)

plt.title("Monthly Average Milk Consumption")
plt.xlabel("Month")
plt.ylabel("Average consumption (ml)")
plt.xticks(range(1, 13))
plt.tight_layout()

plt.savefig(
    output_dir / "monthly_trend.png",
    dpi=150
)
plt.close()


# 4. Consumption distribution
plt.figure(figsize=(10, 5))

sns.histplot(
    data=df,
    x="consumption",
    bins=30,
    kde=True
)

plt.title("Milk Consumption Distribution")
plt.xlabel("Consumption (ml)")
plt.ylabel("Frequency")
plt.tight_layout()

plt.savefig(
    output_dir / "consumption_distribution.png",
    dpi=150
)
plt.close()


# 5. Simulated demand spikes
spikes = df[df["is_simulated_spike"] == 1]

plt.figure(figsize=(14, 5))

plt.plot(
    df["date"],
    df["consumption"],
    alpha=0.5,
    label="Daily consumption"
)

plt.scatter(
    spikes["date"],
    spikes["consumption"],
    color="red",
    label="Simulated demand spikes",
    zorder=5
)

plt.title("Simulated Unusual Demand Events")
plt.xlabel("Date")
plt.ylabel("Consumption (ml)")
plt.legend()
plt.tight_layout()

plt.savefig(
    output_dir / "demand_spikes.png",
    dpi=150
)
plt.close()


# Print analytical results
print("\n--- Dataset Information ---")
print("Rows:", len(df))
print("Duplicate dates:", df["date"].duplicated().sum())
print("Missing values:", df.isnull().sum().sum())

print("\n--- Average Consumption by Weekday ---")
print(weekday_avg.round(2))

print("\n--- Monthly Average Consumption ---")
print(monthly_avg.round(2))

print("\n--- Simulated Demand Spikes ---")
print(
    spikes[["date", "consumption"]]
    .to_string(index=False)
)

print("\n--- EDA Completed ---")
print("Figures saved to:", output_dir)
