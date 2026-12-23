"""Seaborn/Matplotlib plots.

Each function takes a DataFrame and returns a Matplotlib figure,
so the same plots are used by eda.py and by the Streamlit app.
Every title states the main finding, calculated from the data shown.
"""

import matplotlib.pyplot as plt
import seaborn as sns

from custom_logic import churn_rate_by

# One colour theme for the whole project (the same colours are set in .streamlit/config.toml)
STAYED_COLOR = "#A7B1BC"   # grey  = customer stayed
CHURN_COLOR = "#D1495B"    # red   = customer left
CHURN_COLORS = {"No": STAYED_COLOR, "Yes": CHURN_COLOR}
FIG_SIZE = (7, 4)          # every plot has the same size

TEXT_COLOR = "#8A93A0"     # mid grey: readable on light and dark Streamlit themes
GRID_COLOR = "#8A93A040"   # the same grey, transparent

# Transparent background, so the plots fit both the light and the dark theme
sns.set_theme(style="whitegrid", font_scale=0.95, rc={
    "figure.facecolor": "none", "axes.facecolor": "none", "savefig.facecolor": "none",
    "text.color": TEXT_COLOR, "axes.labelcolor": TEXT_COLOR, "xtick.color": TEXT_COLOR,
    "ytick.color": TEXT_COLOR, "axes.edgecolor": TEXT_COLOR, "grid.color": GRID_COLOR,
    "legend.frameon": False,
})

PLOT_NAMES = [
    "Churn rate by contract",
    "Churn rate by payment method",
    "Churn trend over tenure",
    "Internet service vs churn",
    "Churn rate by risk label",
    "Tenure distribution",
    "Monthly charges distribution",
]


def finish(fig, ax, title, xlabel, ylabel):
    """Common style for all plots: title, axis labels, no top/right border."""
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    sns.despine(ax=ax)
    fig.tight_layout()
    return fig


def highest(rates, column):
    """Return the group with the highest churn rate and its rate."""
    top = rates.sort_values("ChurnRate", ascending=False).iloc[0]
    return top[column], top["ChurnRate"]


def both_groups(df):
    """True if the data has customers who left AND customers who stayed."""
    left = len(df[df["Churn"] == "Yes"])
    stayed = len(df[df["Churn"] == "No"])
    return left > 0 and stayed > 0


# ---------- Categorical views ----------

def plot_churn_by_contract(df):
    rates = churn_rate_by(df, "Contract")
    name, rate = highest(rates, "Contract")
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    sns.barplot(data=rates, x="Contract", y="ChurnRate", color=CHURN_COLOR, ax=ax)
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.1f%%")
    ax.margins(y=0.15)
    if rate > 0:
        title = f"{name} contracts churn most: {rate}%"
    else:
        title = "Nobody in this selection left"
    return finish(fig, ax, title, "Contract type",
                  "Customers who left (%)")


def plot_churn_by_payment(df):
    rates = churn_rate_by(df, "PaymentMethod").sort_values("ChurnRate")
    name, rate = highest(rates, "PaymentMethod")
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    sns.barplot(data=rates, y="PaymentMethod", x="ChurnRate", color=CHURN_COLOR, ax=ax)
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.1f%%")
    ax.margins(x=0.15)
    if rate > 0:
        title = f"Paying by {name.lower()}: {rate}% churn"
    else:
        title = "Nobody in this selection left"
    return finish(fig, ax, title, "Customers who left (%)",
                  "Payment method")


def plot_internet_service(df):
    rates = churn_rate_by(df, "InternetService")
    name, rate = highest(rates, "InternetService")
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    sns.countplot(data=df, x="InternetService", hue="Churn", hue_order=["No", "Yes"], palette=CHURN_COLORS, ax=ax)
    ax.legend(title="Left the company")
    if rate > 0:
        title = f"{name} internet users churn most: {rate}%"
    else:
        title = "Nobody in this selection left"
    return finish(fig, ax, title, "Internet service",
                  "Number of customers")


def plot_churn_by_risk(df):
    rates = churn_rate_by(df, "RiskLabel")
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    sns.barplot(data=rates, x="RiskLabel", y="ChurnRate", order=["Low", "Medium", "High"], color=CHURN_COLOR, ax=ax)
    for bars in ax.containers:
        ax.bar_label(bars, fmt="%.1f%%")
    ax.margins(y=0.15)
    return finish(fig, ax, "Do high-risk customers really leave more often?",
                  "Risk label (rule-based score)", "Customers who left (%)")


# ---------- Trend ----------

def plot_churn_trend(df):
    """How the churn rate changes with the number of months as a customer."""
    customers = df[df["tenure"] > 0]
    trend = customers.groupby("tenure", as_index=False)["ChurnFlag"].mean()
    trend["ChurnRate"] = trend["ChurnFlag"] * 100
    first_year = customers[customers["tenure"] <= 12]
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    sns.lineplot(data=trend, x="tenure", y="ChurnRate", color=CHURN_COLOR, ax=ax)
    if len(first_year) > 0:
        title = f"Churn in the first year: {first_year['ChurnFlag'].mean() * 100:.0f}%"
    else:
        title = "Churn rate by months as a customer"
    return finish(fig, ax, title, "Months as a customer", "Customers who left (%)")


# ---------- Distributions ----------

def plot_tenure_distribution(df):
    left = df[df["Churn"] == "Yes"]["tenure"].median()
    stayed = df[df["Churn"] == "No"]["tenure"].median()
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    sns.histplot(data=df, x="tenure", hue="Churn", hue_order=["No", "Yes"], bins=30, multiple="stack", alpha=1, palette=CHURN_COLORS, ax=ax)
    ax.get_legend().set_title("Left the company")
    if both_groups(df):
        title = f"Median tenure: {left:.0f} months (left) vs {stayed:.0f} (stayed)"
    else:
        title = "Months as a customer in this selection"
    return finish(fig, ax, title,
                  "Months as a customer", "Number of customers")


def plot_monthly_charges_distribution(df):
    left = df[df["Churn"] == "Yes"]["MonthlyCharges"].median()
    stayed = df[df["Churn"] == "No"]["MonthlyCharges"].median()
    fig, ax = plt.subplots(figsize=FIG_SIZE)
    sns.histplot(data=df, x="MonthlyCharges", hue="Churn", hue_order=["No", "Yes"], bins=30, multiple="stack", alpha=1, palette=CHURN_COLORS, ax=ax)
    ax.get_legend().set_title("Left the company")
    if both_groups(df):
        title = f"Median bill: \\${left:.0f} (left) vs \\${stayed:.0f} (stayed)"
    else:
        title = "Monthly charges in this selection"
    return finish(fig, ax, title,
                  "Monthly charges ($)", "Number of customers")


def draw_plot(name, df):
    """Return the figure for the plot with the given name."""
    if name == "Churn rate by contract":
        return plot_churn_by_contract(df)
    elif name == "Churn rate by payment method":
        return plot_churn_by_payment(df)
    elif name == "Churn trend over tenure":
        return plot_churn_trend(df)
    elif name == "Internet service vs churn":
        return plot_internet_service(df)
    elif name == "Churn rate by risk label":
        return plot_churn_by_risk(df)
    elif name == "Tenure distribution":
        return plot_tenure_distribution(df)
    else:
        return plot_monthly_charges_distribution(df)
