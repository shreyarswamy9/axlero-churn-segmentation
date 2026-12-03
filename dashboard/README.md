# Dashboard (work in progress, not part of the 3 Dec presentation)

`customer_retention_dashboard.html` is a 3-page interactive dashboard built from the pipeline outputs, following the layout in `reports/dashboard_notes.md`:

1. **Overview:** revenue, orders, customers, monthly revenue trend, top 10 countries.
2. **Customer segments:** share of customers vs share of revenue, segment profiles and recommended actions.
3. **Churn risk and action list:** risk levels by segment and a filterable list of the 150 medium and high risk customers with the highest past spend.

Download the file and open it in any browser; it needs no internet. The Tableau Public version will use `data/processed/dashboard_customers.csv` from `python -m src.prepare_dashboard_data`.
