"""Train and compare churn models.

Churn definition: a customer who bought before the cutoff date and makes NO purchase
in the 90 days after it. Features use only transactions before the cutoff, so the
model never sees the future (no data leakage).

Output: models/churn_model.joblib
        reports/churn_metrics.json
        reports/figures/churn_roc_curves.svg
        reports/figures/churn_feature_importance.svg
"""

import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score, roc_curve
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.features import build_rfm, load_valid_sales

CHURN_WINDOW_DAYS = 90
RANDOM_STATE = 42
MODEL_PATH = Path("models/churn_model.joblib")
METRICS_PATH = Path("reports/churn_metrics.json")
FIG_DIR = Path("reports/figures")
FEATURES = ["recency", "frequency", "monetary", "unique_products", "tenure_days", "avg_order_value", "orders_last_90d", "spend_last_90d"]


def build_training_table(df: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    """Features from before the cutoff, label from the 90 days after it."""
    past = df[df["invoice_date"] < cutoff]
    future = df[(df["invoice_date"] >= cutoff) & (df["invoice_date"] < cutoff + pd.Timedelta(days=CHURN_WINDOW_DAYS))]

    table = build_rfm(past, snapshot=cutoff).set_index("customer_id")
    recent = past[past["invoice_date"] >= cutoff - pd.Timedelta(days=90)]
    table["orders_last_90d"] = recent.groupby("customer_id")["invoice"].nunique()
    table["spend_last_90d"] = recent.groupby("customer_id")["line_total"].sum()
    table[["orders_last_90d", "spend_last_90d"]] = table[["orders_last_90d", "spend_last_90d"]].fillna(0)

    buyers_after = set(future["customer_id"].unique())
    table["churned"] = (~table.index.isin(buyers_after)).astype(int)
    return table.reset_index()


def candidate_models() -> dict:
    return {
        "Logistic Regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced")),
        "Random Forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight="balanced", random_state=RANDOM_STATE, n_jobs=-1),
        "Gradient Boosting": GradientBoostingClassifier(random_state=RANDOM_STATE),
    }


def main():
    df = load_valid_sales()
    cutoff = df["invoice_date"].max() - pd.Timedelta(days=CHURN_WINDOW_DAYS)
    table = build_training_table(df, cutoff)

    x = np.log1p(table[FEATURES].clip(lower=0))
    y = table["churned"]
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.25, stratify=y, random_state=RANDOM_STATE)

    results, fitted = {}, {}
    fig, ax = plt.subplots(figsize=(6, 5))
    for name, model in candidate_models().items():
        model.fit(x_train, y_train)
        prob = model.predict_proba(x_test)[:, 1]
        auc = roc_auc_score(y_test, prob)
        results[name] = round(auc, 4)
        fitted[name] = model
        fpr, tpr, _ = roc_curve(y_test, prob)
        ax.plot(fpr, tpr, label=f"{name} (AUC {auc:.3f})")
    ax.plot([0, 1], [0, 1], ":", color="grey")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_title("Churn models on the test set")
    ax.legend(loc="lower right")
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "churn_roc_curves.svg")
    plt.close(fig)

    best_name = max(results, key=results.get)
    best = fitted[best_name]
    report = classification_report(y_test, best.predict(x_test), output_dict=True)

    if best_name == "Logistic Regression":
        importance = pd.Series(np.abs(best[-1].coef_[0]), index=FEATURES)
    else:
        importance = pd.Series(best.feature_importances_, index=FEATURES)
    importance = importance.sort_values()
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.barh(importance.index, importance.values, color="#3b6ea8")
    ax.set_title(f"What drives churn ({best_name})")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "churn_feature_importance.svg")
    plt.close(fig)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": best, "features": FEATURES, "name": best_name}, MODEL_PATH)
    metrics = {
        "cutoff_date": str(cutoff.date()),
        "churn_window_days": CHURN_WINDOW_DAYS,
        "customers_in_training_table": int(len(table)),
        "churn_rate": round(float(y.mean()), 4),
        "test_roc_auc": results,
        "best_model": best_name,
        "best_model_churn_class": {k: round(v, 3) for k, v in report["1"].items() if k != "support"},
        "top_features": importance.sort_values(ascending=False).round(4).to_dict(),
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
