# Telco Customer Churn – Python & SQL Project

**Live app (Streamlit Community Cloud):** https://YOUR-APP-NAME.streamlit.app  ← *replace after deployment*

## Problem formulation

A telecom company loses customers every month (churn). The goal of this project is to answer:

> **Which customers leave, and which current customers are at high risk of leaving?**

The analysis looks at contract type, tenure, payment method, internet service and charges,
and builds a simple rule-based **churn risk score** (custom business logic) that the company
could use to target retention offers.

## Dataset

- **Telco Customer Churn** (IBM sample data), 7,043 customers, 21 columns
- **Kaggle:** https://www.kaggle.com/datasets/blastchar/telco-customer-churn
- After downloading, put the file `WA_Fn-UseC_-Telco-Customer-Churn.csv` into the folder `data/raw/`.
- If the file is not there, `data_wrangling.py` downloads the same dataset automatically from
  IBM's public GitHub repository:
  https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv

## Project files

| File | What it does |
|---|---|
| `data_wrangling.py` | Loads the raw CSV (local Kaggle file, or the online copy if it is missing), strips spaces, converts `TotalCharges` from text to a number, fills 11 missing values (new customers with tenure 0) with 0, removes duplicates, fixes types, adds a 0/1 `ChurnFlag` and the custom features. Saves `data/processed/telco_clean.csv`. |
| `custom_logic.py` | Custom business logic written with if/else and loops: `tenure_group`, `count_services`, `value_segment`, `churn_risk_score` (rule-based score 0–100), `risk_label`, `churn_rate_by` (churn rate per group, computed in a loop) and `filter_customers` (dashboard filters). |
| `eda.py` | Exploratory data analysis: shape, missing values, descriptive statistics, churn balance and churn rates per category; saves the 7 plots to `figures/`. |
| `plots.py` | 7 Seaborn/Matplotlib plots – categorical views (churn by contract, payment method, internet service, risk label), a trend (churn rate over tenure) and distributions (tenure, monthly charges). All plots share one colour theme (grey = stayed, red = left) and one size, and every title states the main finding, calculated from the data shown. `draw_plot()` picks a plot by its name. |
| `database.py` | SQL layer (SQLite, file `users.db`). Class `UserDatabase` with tables `users` and `login_events`: registration, login (every attempt is saved as success/failure) and SQL queries with `JOIN`, `WHERE`, `GROUP BY` and aggregations (`COUNT`, `SUM`, `MAX`) used in the app. |
| `app.py` | Streamlit app. Login / registration page; after logging in the dashboard has four tabs that each fit on one screen: **Overview** (headline, KPI cards and 3 key findings), **Who leaves?** (one chart at a time, chosen with a switch, with a "What it means" box calculated from the data and a suggested action), **At risk now** (check of the rule-based risk score + top 20 current customers with the highest risk, CSV download) and **Admin panel** (users and login attempts from the SQLite database). Sidebar filters (contract, internet service, risk label, tenure, reset button) update every tab. |
| `.streamlit/config.toml` | Streamlit colour theme, matching the plot colours. |
| `requirements.txt` | Required Python packages. |

Note: to keep the project simple, passwords are stored in the database as plain text.
A real application would store only password hashes.

## Recommended execution order

Open a terminal **in the project folder** and run:

```bash
# 0. Install the packages
pip install -r requirements.txt

# 1. Clean the data  -> data/processed/telco_clean.csv
python data_wrangling.py

# 2. EDA: statistics in the terminal + plots in figures/
python eda.py

# 3. Create the database users.db (optional - the app creates it on start)
python database.py

# 4. Run the dashboard
streamlit run app.py
```

Steps 1–3 are optional for running the app: if the clean data does not exist, the app
creates it itself.

Recommended order for reading the code:
`data_wrangling.py` → `custom_logic.py` → `eda.py` → `plots.py` → `database.py` → `app.py`.

## Running the Streamlit app

1. `pip install -r requirements.txt`
2. `streamlit run app.py` (from the project folder)
3. The browser opens at http://localhost:8501
4. Open the **Register** tab and create an account (username: at least 3 letters/digits,
   password: at least 6 characters), then log in.
5. Use the filters in the sidebar and the chart selectors. The **Admin panel** tab shows data
   from the database.

## Deployment (Streamlit Community Cloud)

1. Push the project folder to a public GitHub repository.
2. Go to https://share.streamlit.io, sign in with GitHub and click **Create app**.
3. Choose the repository, branch `main` and main file `app.py`, then **Deploy**.
4. Paste the public link at the top of this README.

On Streamlit Community Cloud the database file is stored on a temporary disk, so registered
users and login history are reset when the app restarts.

## Key findings

- Overall churn rate: **26.5%**.
- Month-to-month contracts churn at **42.7%**, two-year contracts at only 2.8%.
- Customers paying by electronic check churn at **45.3%**; automatic payments: 15–17%.
- Churn is highest in the first months and falls steadily with tenure
  (47.4% in the first year vs 9.5% after 4 years).
- Fiber optic customers churn more (41.9%) than DSL customers (19.0%).
- The rule-based risk label separates customers well: **High 49.1%**, Medium 17.1%, Low 4.6% churn.
