"""Custom business logic for the Telco Customer Churn project.

Plain Python functions with explicit control flow (if/else, loops).
They are used by data_wrangling.py, eda.py, plots.py and app.py.
"""

import pandas as pd


def tenure_group(months):
    """Assign a customer to a tenure bucket based on months with the company."""
    if months <= 12:
        return "0-12 months"
    elif months <= 24:
        return "13-24 months"
    elif months <= 48:
        return "25-48 months"
    else:
        return "49+ months"


def count_services(row):
    """Count how many services a customer has (loop over service columns)."""
    service_columns = [
        "PhoneService", "MultipleLines", "OnlineSecurity", "OnlineBackup",
        "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies",
    ]
    total = 0
    for col in service_columns:
        if row[col] == "Yes":
            total = total + 1
    return total


def value_segment(monthly_charges):
    """Business rule: segment customers by how much they pay per month."""
    if monthly_charges >= 90:
        return "Premium"
    elif monthly_charges >= 60:
        return "Standard"
    elif monthly_charges >= 30:
        return "Basic"
    else:
        return "Low"


def churn_risk_score(row):
    """Rule-based churn risk score (0-100).

    Points are added for features that are typical for customers who leave.
    """
    score = 0

    if row["Contract"] == "Month-to-month":
        score = score + 35
    elif row["Contract"] == "One year":
        score = score + 10

    if row["tenure"] <= 12:
        score = score + 25
    elif row["tenure"] <= 24:
        score = score + 10

    if row["PaymentMethod"] == "Electronic check":
        score = score + 15

    if row["InternetService"] == "Fiber optic":
        score = score + 10

    if row["TechSupport"] == "No" and row["OnlineSecurity"] == "No":
        score = score + 10

    if row["SeniorCitizen"] == 1:
        score = score + 5

    if score > 100:
        score = 100
    return score


def risk_label(score):
    """Turn a numeric risk score into a label."""
    if score >= 60:
        return "High"
    elif score >= 30:
        return "Medium"
    else:
        return "Low"


def add_business_features(df):
    """Add all custom columns to the DataFrame and return it."""
    df = df.copy()
    df["TenureGroup"] = df["tenure"].apply(tenure_group)
    df["NumServices"] = df.apply(count_services, axis=1)
    df["ValueSegment"] = df["MonthlyCharges"].apply(value_segment)
    df["RiskScore"] = df.apply(churn_risk_score, axis=1)
    df["RiskLabel"] = df["RiskScore"].apply(risk_label)
    return df


def churn_rate_by(df, column):
    """Churn rate (%) and number of customers for every value of `column`.

    Written with a loop instead of groupby to show custom logic.
    """
    rows = []
    for value in sorted(df[column].unique()):
        subset = df[df[column] == value]
        customers = len(subset)
        if customers == 0:
            rate = 0.0
        else:
            rate = round(subset["ChurnFlag"].mean() * 100, 1)
        rows.append({column: value, "Customers": customers, "ChurnRate": rate})
    return pd.DataFrame(rows)


def filter_customers(df, contracts, internet, tenure_range, risk_labels):
    """Apply the dashboard filters. An empty list means "all values"."""
    result = df
    if len(contracts) > 0:
        result = result[result["Contract"].isin(contracts)]
    if len(internet) > 0:
        result = result[result["InternetService"].isin(internet)]
    if len(risk_labels) > 0:
        result = result[result["RiskLabel"].isin(risk_labels)]
    low = tenure_range[0]
    high = tenure_range[1]
    result = result[(result["tenure"] >= low) & (result["tenure"] <= high)]
    return result
