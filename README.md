# Customer Segmentation and Churn Prediction

Axlero Solutions Data Analytics Internship, Project 1 (Retail & E-commerce).

Online retailers spend heavily to win customers but often can't tell which ones are valuable or which are about to leave. This project analyses about one million transactions from the UCI Online Retail II dataset, groups customers into segments using RFM (Recency, Frequency, Monetary) and K-Means clustering, predicts which customers are likely to churn in the next 90 days, and presents the results in an interactive Tableau dashboard with marketing recommendations for each segment.

## Team

| Member | Role | Main files |
| --- | --- | --- |
| Shreya R Swamy | Team lead, repo setup, README and final report | `README.md`, `reports/sections/` |
| Navodita Singh | Data loading, SQL, Tableau dashboard | `src/dataset.py`, `sql/`, `src/prepare_dashboard_data.py` |
| Diptesh Patil | Data cleaning and EDA | `src/cleaning.py`, `notebooks/1.0-eda.ipynb` |
| Owais | RFM features and K-Means segmentation | `src/features.py` |
| Kavitha Yadav | Churn labelling and modelling | `src/modeling/` |

## Setup

1. Install Python 3.10+ and Git.
2. Clone the repo and install the packages:

```
git clone https://github.com/shreyarswamy9/axlero-churn-segmentation.git
cd axlero-churn-segmentation
python -m venv venv
venv\Scripts\activate        (Windows)
source venv/bin/activate     (Mac/Linux)
pip install -r requirements.txt
```

3. Download the [UCI Online Retail II dataset](https://archive.ics.uci.edu/dataset/502/online+retail+ii) and put `online_retail_II.xlsx` in `data/raw/`.
4. Optional, for the SQL step: install PostgreSQL, create a database called `axlero`, and add a `.env` file with `DATABASE_URL=postgresql://postgres:<password>@localhost:5432/axlero`.

## How to run

Run these from the project root, in order:

```
python -m src.dataset                # optional: loads raw data into PostgreSQL
python -m src.cleaning               # data/interim/online_retail_clean.csv
python -m src.features               # data/processed/customer_segments.csv + reports/segment_summary.csv
python -m src.modeling.train         # models/churn_model.joblib + reports/churn_metrics.json
python -m src.modeling.predict       # data/processed/churn_predictions.csv + reports/revenue_at_risk.csv
python -m src.prepare_dashboard_data # data/processed/dashboard_customers.csv (for Tableau)
```

## Project structure

```
data/raw/          original Excel file (not committed)
data/interim/      cleaned transactions (not committed)
data/processed/    files for Tableau
notebooks/         SQL extraction and EDA notebooks
sql/               data quality, customer-level, monthly and country queries
src/               dataset loading, cleaning, features, modelling, dashboard prep
reports/           results tables, figures and report sections
models/            trained churn model (created when you run training)
```

## Results

**Data.** 1,067,371 rows from Dec 2009 to Dec 2011. After removing 34,335 duplicates (3.2%) and flagging cancellations, guest orders and non-product rows, 1,003,443 valid sales remain, worth about £19.0 million. Of these, 776,596 come from 5,852 identified customers (£16.4 million) and feed the segmentation and churn model.

**Segments (K-Means, k = 4, chosen with elbow and silhouette).**

| Segment | Customers | Median days since last order | Median orders | Median spend (£) | Share of revenue |
| --- | --- | --- | --- | --- | --- |
| Champions | 1,188 | 17 | 13 | 4,879 | 73.7% |
| At Risk | 1,454 | 185 | 4 | 1,442 | 16.2% |
| Promising | 1,247 | 24 | 3 | 721 | 6.3% |
| Lost / Hibernating | 1,963 | 401 | 1 | 273 | 3.8% |

**Churn model.** Churn = no purchase in the 90 days after 10 Sep 2011; features use only data before that date. Test ROC-AUC: Logistic Regression 0.80, Gradient Boosting 0.80, Random Forest 0.78 (target 0.75). Full metrics in `reports/churn_metrics.json`.

**Key insight.** At Risk customers spent £2.66 million in the past but have not ordered for about 6 months; they are the biggest win-back opportunity. Full write-up: `reports/sections/executive_summary.md`.

## Dashboard

<<<<<<< HEAD
_To be completed._

## Live Interactive Dashboard
- **Tableau Public:** [Axlero Retail Customer Segmentation & Churn Dashboard](https://public.tableau.com/app/profile/navodita.singh/viz/page1_overview_png/1_ExecutiveOverview)

=======
A 3-page Tableau Public dashboard (overview, segments, churn action list) is in progress. Layout: `reports/figures/dashboard_sketch.png`; notes: `reports/dashboard_notes.md`.
>>>>>>> origin/main
