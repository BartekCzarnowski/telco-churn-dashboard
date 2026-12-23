"""Step 2 - Exploratory data analysis.

Prints summary statistics of the clean data and saves all 7 plots
to the figures/ folder.

Run from the project folder (after data_wrangling.py):
    python eda.py
"""

import os

import matplotlib.pyplot as plt
import pandas as pd

from custom_logic import churn_rate_by
from plots import PLOT_NAMES, draw_plot

CLEAN_PATH = "data/processed/telco_clean.csv"


def summary(df):
    print("=== Shape ===")
    print(df.shape)

    print("\n=== Missing values per column ===")
    print(df.isna().sum().sum(), "missing values in total")

    print("\n=== Numeric summary ===")
    print(df[["tenure", "MonthlyCharges", "TotalCharges", "NumServices", "RiskScore"]]
          .describe().round(2))

    print("\n=== Churn (target) ===")
    print(df["Churn"].value_counts())
    print(f"Churn rate: {df['ChurnFlag'].mean() * 100:.1f}%")

    for col in ["Contract", "InternetService", "PaymentMethod", "TenureGroup", "RiskLabel"]:
        print(f"\n=== Churn rate by {col} ===")
        print(churn_rate_by(df, col).to_string(index=False))


def save_plots(df):
    os.makedirs("figures", exist_ok=True)
    number = 1
    for name in PLOT_NAMES:
        fig = draw_plot(name, df)
        file_name = f"figures/{number:02d}_{name.lower().replace(' ', '_')}.png"
        fig.savefig(file_name, dpi=120, facecolor="white")
        plt.close(fig)
        print(f"Saved {file_name}")
        number = number + 1


def main():
    df = pd.read_csv(CLEAN_PATH)
    summary(df)
    print()
    save_plots(df)


if __name__ == "__main__":
    main()
