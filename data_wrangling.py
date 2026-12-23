"""Step 1 - Data wrangling.

Reads the raw Telco Customer Churn CSV, cleans it with Pandas/NumPy
and saves the result to data/processed/telco_clean.csv.


"""

import os
import numpy as np
import pandas as pd

from custom_logic import add_business_features

# File downloaded from Kaggle (put it in the data/raw folder)
RAW_PATH = "data/raw/WA_Fn-UseC_-Telco-Customer-Churn.csv"
# Backup: the same dataset in IBM's public GitHub repository
BACKUP_URL = ("https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/""master/data/Telco-Customer-Churn.csv")
CLEAN_PATH = "data/processed/telco_clean.csv"


def load_raw():
    """Read the local Kaggle file; if it is missing, download the same data online."""
    if os.path.exists(RAW_PATH):
        print(f"Reading local file: {RAW_PATH}")
        return pd.read_csv(RAW_PATH)
    else:
        print(f"{RAW_PATH} not found - downloading the dataset from GitHub (IBM)")
        return pd.read_csv(BACKUP_URL)


def clean_data(df):
    df = df.copy()

    # 1. Strip spaces from text columns
    for col in df.columns:
        if df[col].dtype == "object" or df[col].dtype == "string":
            df[col] = df[col].str.strip()

    # 2. TotalCharges is stored as text and has blank values -> convert to number
    df["TotalCharges"] = df["TotalCharges"].replace("", np.nan)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"])

    # 3. Missing values: the blanks are new customers (tenure = 0),
    #    they have not paid anything yet -> fill with 0
    missing = df["TotalCharges"].isna().sum()
    print(f"Missing TotalCharges: {missing} (filled with 0, all have tenure = 0)")
    df["TotalCharges"] = df["TotalCharges"].fillna(0.0)

    # 4. Remove duplicated customers
    before = len(df)
    df = df.drop_duplicates(subset="customerID")
    print(f"Duplicates removed: {before - len(df)}")

    # 5. Fix types and add a 0/1 target column
    df["SeniorCitizen"] = df["SeniorCitizen"].astype(int)
    df["tenure"] = df["tenure"].astype(int)
    df["ChurnFlag"] = np.where(df["Churn"] == "Yes", 1, 0)

    # 6. Simplify "No internet service" / "No phone service" to "No"
    df = df.replace({"No internet service": "No", "No phone service": "No"})

    # 7. Add custom business features (see custom_logic.py)
    df = add_business_features(df)
    return df


def main():
    raw = load_raw()
    print(f"Raw data: {raw.shape[0]} rows, {raw.shape[1]} columns")
    clean = clean_data(raw)
    os.makedirs("data/processed", exist_ok=True)
    clean.to_csv(CLEAN_PATH, index=False)
    print(f"Clean data: {clean.shape[0]} rows, {clean.shape[1]} columns")
    print(f"Saved to {CLEAN_PATH}")


if __name__ == "__main__":
    main()
