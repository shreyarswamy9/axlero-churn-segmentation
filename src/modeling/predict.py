"""Score every current customer with the trained churn model.

Uses all data up to the last date as "today" and predicts who will not buy in the next 90 days.
Output: data/processed/churn_predictions.csv
        reports/revenue_at_risk.csv
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.features import load_valid_sales
from src.modeling.train import MODEL_PATH, build_training_table

PRED_CSV = Path("data/processed/churn_predictions.csv")
SEGMENTS_CSV = Path("data/processed/customer_segments.csv")
RISK_CSV = Path("reports/revenue_at_risk.csv")


def main():
    bundle = joblib.load(MODEL_PATH)
    df = load_valid_sales()
    today = df["invoice_date"].max() + pd.Timedelta(days=1)
    table = build_training_table(df, today)  # future window is empty here, so the label is ignored

    x = np.log1p(table[bundle["features"]].clip(lower=0))
    table["churn_probability"] = bundle["model"].predict_proba(x)[:, 1].round(4)
    table["risk_level"] = pd.cut(table["churn_probability"], bins=[0, 0.35, 0.65, 1.0], labels=["Low", "Medium", "High"], include_lowest=True)

    PRED_CSV.parent.mkdir(parents=True, exist_ok=True)
    table[["customer_id", "churn_probability", "risk_level"]].to_csv(PRED_CSV, index=False)

    seg = pd.read_csv(SEGMENTS_CSV).merge(table[["customer_id", "churn_probability", "risk_level"]], on="customer_id")
    risk = seg.groupby(["segment", "risk_level"], observed=True).agg(customers=("customer_id", "count"), past_revenue_gbp=("monetary", "sum")).round(0).reset_index()
    risk.to_csv(RISK_CSV, index=False)

    print(f"Model: {bundle['name']}")
    print(table["risk_level"].value_counts().to_string())
    print(risk.to_string(index=False))


if __name__ == "__main__":
    main()
