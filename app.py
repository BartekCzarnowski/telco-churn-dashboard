"""Streamlit presentation layer: login / registration + churn dashboard.

The dashboard tells one story in tabs that each fit on one screen:
    Overview      - how many customers leave + 3 key findings
    Who leaves?   - one chart at a time, with a short explanation
    At risk now   - rule-based risk score + customers to contact first
    Admin panel   - login data from the SQLite database

Run from the project folder:
    streamlit run app.py
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from custom_logic import churn_rate_by, filter_customers
from data_wrangling import CLEAN_PATH, clean_data, load_raw
from database import UserDatabase
from plots import both_groups, draw_plot

st.set_page_config(page_title="Telco Churn Dashboard", layout="wide")
db = UserDatabase()

# Charts available in the "Who leaves?" tab
WHO_LEAVES_CHARTS = [
    "Churn rate by contract",
    "Churn rate by payment method",
    "Churn trend over tenure",
    "Internet service vs churn",
    "Tenure distribution",
    "Monthly charges distribution",
]


@st.cache_data
def load_data():
    """Read the clean data; if it does not exist yet, create it from the raw data."""
    if os.path.exists(CLEAN_PATH):
        return pd.read_csv(CLEAN_PATH)
    else:
        df = clean_data(load_raw())
        os.makedirs("data/processed", exist_ok=True)
        df.to_csv(CLEAN_PATH, index=False)
        return df


# ---------------------------------------------------------------- helpers
def show_plot(name, df):
    fig = draw_plot(name, df)
    st.pyplot(fig)
    plt.close(fig)


def compare_groups(df, column, what):
    """Sentence comparing the group with the highest and the lowest churn rate."""
    rates = churn_rate_by(df, column).sort_values("ChurnRate", ascending=False)
    if len(rates) < 2:
        return f"The selection contains only one {what}, so there is nothing to compare."
    top = rates.iloc[0]
    low = rates.iloc[-1]
    if top["ChurnRate"] == 0:
        return "Nobody in this selection left the company, so there is nothing to compare."
    if low["ChurnRate"] == 100:
        return "Everyone in this selection left the company, so there is nothing to compare."
    text = (f"**{top[column]}** has the highest churn: **{top['ChurnRate']}%** "
            f"of customers left, compared with {low['ChurnRate']}% for {low[column]}.")
    if low["ChurnRate"] > 0:
        times = top["ChurnRate"] / low["ChurnRate"]
        text = text + f" That is **{times:.1f}×** more."
    return text


def with_action(text, action):
    """Add the suggested action only if there was something to compare."""
    if "nothing to compare" in text:
        return text
    return text + "\n\n**Action:** " + action


def median_of(df, column, churn):
    return df[df["Churn"] == churn][column].median()


def insight_text(name, df):
    """Short explanation of a chart, calculated from the data shown."""
    if name == "Churn rate by contract":
        return with_action(compare_groups(df, "Contract", "contract type"),
                           "offer discounts for moving to longer contracts.")
    elif name == "Churn rate by payment method":
        return with_action(compare_groups(df, "PaymentMethod", "payment method"),
                           "encourage customers to switch to automatic payments.")
    elif name == "Churn trend over tenure":
        new = df[(df["tenure"] > 0) & (df["tenure"] <= 12)]
        old = df[df["tenure"] > 48]
        if len(new) == 0 or len(old) == 0:
            return "Choose a wider range of months to compare new and long-time customers."
        first = new["ChurnFlag"].mean() * 100
        later = old["ChurnFlag"].mean() * 100
        text = (f"In the first year **{first:.0f}%** of customers leave; "
                f"after 4 years **{later:.0f}%**.")
        if first > later:
            text = text + (" The longer someone stays, the more loyal they are."
                           "\n\n**Action:** focus retention on new customers.")
        return text
    elif name == "Internet service vs churn":
        return with_action(compare_groups(df, "InternetService", "internet service"),
                           "check the price and quality of this service.")
    elif name in ["Tenure distribution", "Monthly charges distribution"] and not both_groups(df):
        return ("This selection has only customers who left or only customers who stayed, "
                "so the two groups cannot be compared.")
    elif name == "Tenure distribution":
        left = median_of(df, "tenure", "Yes")
        stayed = median_of(df, "tenure", "No")
        text = (f"Customers who left stayed **{left:.0f} months** (median), those who stayed "
                f"have been customers for **{stayed:.0f} months**.")
        if left < stayed:
            text = text + " Most customers are lost early."
        return text
    elif name == "Monthly charges distribution":
        left = median_of(df, "MonthlyCharges", "Yes")
        stayed = median_of(df, "MonthlyCharges", "No")
        text = (f"Customers who left paid **\\${left:.0f}** a month (median), "
                f"those who stayed **\\${stayed:.0f}**.")
        if left > stayed:
            text = text + " Customers with higher bills leave more often."
        elif left < stayed:
            text = text + (" In this selection the customers who left paid less, "
                           "so the price is not the main reason here.")
        return text
    else:
        return compare_groups(df, "RiskLabel", "risk label")


def chart_with_insight(name, df):
    """Chart on the left (2/3), explanation on the right (1/3).

    The two columns together are at most 1100 px wide, so the chart is not huge on wide screens.
    """
    left, right = st.columns([2, 1], width=1100)
    with left:
        show_plot(name, df)
    with right:
        with st.container(border=True):
            st.write("**What it means**")
            st.markdown(insight_text(name, df))


# ---------------------------------------------------------------- login page
def login_page():
    left, middle, right = st.columns([1, 2, 1])
    with middle:
        st.title("Telco Customer Churn")
        st.write("Which customers leave the company, and who is at risk of leaving next? "
                 "Log in or create an account to see the dashboard.")

        login_tab, register_tab = st.tabs(["Log in", "Register"])

        with login_tab:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Log in", type="primary")
            if submitted:
                if db.login(username.strip(), password):
                    st.session_state["user"] = username.strip()
                    st.rerun()
                else:
                    st.error("Wrong username or password.")

        with register_tab:
            with st.form("register_form"):
                new_user = st.text_input("Choose a username")
                new_pass = st.text_input("Choose a password", type="password")
                new_pass2 = st.text_input("Repeat password", type="password")
                submitted = st.form_submit_button("Create account", type="primary")
            if submitted:
                error = db.check_registration_data(new_user.strip(), new_pass, new_pass2)
                if error is not None:
                    st.error(error)
                else:
                    ok, message = db.register(new_user.strip(), new_pass)
                    if ok:
                        st.success(message)
                    else:
                        st.error(message)


# ---------------------------------------------------------------- sidebar
def reset_filters(max_tenure):
    st.session_state["f_contract"] = []
    st.session_state["f_internet"] = []
    st.session_state["f_risk"] = []
    st.session_state["f_tenure"] = (0, max_tenure)


def sidebar_filters(df):
    st.sidebar.write(f"Logged in as **{st.session_state['user']}**")
    if st.sidebar.button("Log out"):
        del st.session_state["user"]
        st.rerun()

    max_tenure = int(df["tenure"].max())
    st.sidebar.header("Filters")
    st.sidebar.caption("Choose a customer group. An empty filter means all values.")
    contracts = st.sidebar.multiselect("Contract", sorted(df["Contract"].unique()),
                                       key="f_contract")
    internet = st.sidebar.multiselect("Internet service", sorted(df["InternetService"].unique()),
                                      key="f_internet")
    risk = st.sidebar.multiselect("Risk label", ["Low", "Medium", "High"], key="f_risk")
    tenure = st.sidebar.slider("Months as a customer", 0, max_tenure, (0, max_tenure),
                               key="f_tenure")
    st.sidebar.button("Reset filters", on_click=reset_filters, args=(max_tenure,))
    return filter_customers(df, contracts, internet, tenure, risk)


# ---------------------------------------------------------------- tabs
def overview_tab(filtered, full):
    left = int(filtered["ChurnFlag"].sum())
    st.info(f"**{left:,} of {len(filtered):,} customers ({left / len(filtered):.1%}) "
            "left the company.**")

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        churn = filtered["ChurnFlag"].mean() * 100
        base = full["ChurnFlag"].mean() * 100
        c1.metric("Customers in selection", f"{len(filtered):,}")
        if len(filtered) < len(full):
            c2.metric("Churn rate", f"{churn:.1f}%", f"{churn - base:+.1f} pp vs all customers",
                      delta_color="inverse")
        else:
            c2.metric("Churn rate", f"{churn:.1f}%")
        c3.metric("Average monthly bill", f"${filtered['MonthlyCharges'].mean():.0f}")
        active = filtered[filtered["Churn"] == "No"]
        c4.metric("Current customers at high risk", f"{(active['RiskLabel'] == 'High').sum():,}")

    st.subheader("Key findings")
    c1, c2, c3 = st.columns(3)
    with c1:
        with st.container(border=True):
            st.write("**📄 Contract**")
            st.markdown(compare_groups(filtered, "Contract", "contract type"))
    with c2:
        with st.container(border=True):
            st.write("**💳 Payment**")
            st.markdown(compare_groups(filtered, "PaymentMethod", "payment method"))
    with c3:
        with st.container(border=True):
            st.write("**⏳ Time with the company**")
            st.markdown(insight_text("Churn trend over tenure", filtered).split("\n\n")[0])
    st.caption("See the details in the tabs **Who leaves?** and **At risk now**.")


def who_leaves_tab(filtered):
    st.write("Choose what to compare. Every chart uses the customers selected in the sidebar.")
    name = st.radio("Chart", WHO_LEAVES_CHARTS, horizontal=True, label_visibility="collapsed")
    chart_with_insight(name, filtered)


def at_risk_tab(filtered):
    st.write("Each customer gets a **risk score (0-100)** from simple business rules "
             "(contract, tenure, payment, services). The chart checks the rules on past data.")
    chart_with_insight("Churn rate by risk label", filtered)

    active = filtered[filtered["Churn"] == "No"].sort_values("RiskScore", ascending=False)
    st.subheader("Top 20 current customers with the highest risk")
    if len(active) == 0:
        st.info("All customers in this selection have already left – there is no one to contact.")
        return
    st.caption("Customers who have not left yet – contact them first.")
    cols = ["customerID", "RiskScore", "RiskLabel", "Contract", "tenure", "PaymentMethod",
            "MonthlyCharges"]
    st.dataframe(active[cols].head(20), hide_index=True, width="stretch",
                 column_config={"RiskScore": "Risk score", "RiskLabel": "Risk",
                                "tenure": "Months", "PaymentMethod": "Payment",
                                "MonthlyCharges": "Monthly bill ($)"})
    st.download_button(f"Download all {len(active):,} current customers (CSV)",
                       active.to_csv(index=False), "customers_at_risk.csv", "text/csv")


def admin_tab():
    st.write("Users and login attempts saved in the SQLite database "
             "(tables `users` and `login_events`).")
    users, attempts, successful = db.get_totals()
    with st.container(border=True):
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Registered users", int(users))
        c2.metric("Login attempts", int(attempts))
        c3.metric("Successful logins", int(successful))
        c4.metric("Failed logins", int(attempts - successful))

    st.write("**Logins per user**")
    st.dataframe(db.get_logins_per_user(), hide_index=True, width="stretch")
    st.write("**My last logins**")
    st.dataframe(db.get_user_history(st.session_state["user"]), hide_index=True,
                 width="stretch")


def dashboard_page():
    df = load_data()
    filtered = sidebar_filters(df)

    st.title("Telco Customer Churn")
    st.write("Which customers leave the company, and who is at risk of leaving next?")

    # Warnings above the tabs, so they are visible in every tab
    if len(filtered) == 0:
        st.warning("**No customers match the selected filters.** Some combinations do not exist "
                   "in the data – e.g. two-year contracts never get a High risk score. "
                   "Change the filters or use **Reset filters**.")
    elif len(filtered) < 30:
        st.warning(f"Only **{len(filtered)} customers** in this selection – "
                   "the percentages may be unreliable.")

    tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Who leaves?", "At risk now", "Admin panel"])
    if len(filtered) == 0:
        for tab in [tab1, tab2, tab3]:
            with tab:
                st.info("Nothing to show for this selection.")
    else:
        with tab1:
            overview_tab(filtered, df)
        with tab2:
            who_leaves_tab(filtered)
        with tab3:
            at_risk_tab(filtered)
    with tab4:
        admin_tab()


if "user" in st.session_state:
    dashboard_page()
else:
    login_page()
