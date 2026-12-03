"""Build customer-level RFM features and group customers with K-Means.

Input:  data/interim/online_retail_clean.csv (from src.cleaning)
Output: data/processed/customer_segments.csv
        reports/segment_summary.csv
        reports/figures/kmeans_elbow_silhouette.svg
        reports/figures/segment_rfm_profile.svg
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.fonttype"] = "none"
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

CLEAN_CSV = Path("data/interim/online_retail_clean.csv")
SEGMENTS_CSV = Path("data/processed/customer_segments.csv")
SUMMARY_CSV = Path("reports/segment_summary.csv")
FIG_DIR = Path("reports/figures")
RANDOM_STATE = 42
K_RANGE = range(2, 9)


def load_valid_sales() -> pd.DataFrame:
    """Keep only real sales that belong to a known customer."""
    df = pd.read_csv(CLEAN_CSV, parse_dates=["invoice_date"], dtype={"invoice": str, "stock_code": str})
    df = df[df["is_valid_sale"] & df["has_customer_id"]].copy()
    df["customer_id"] = df["customer_id"].astype(int)
    return df


def build_rfm(df: pd.DataFrame, snapshot: pd.Timestamp | None = None) -> pd.DataFrame:
    """One row per customer: recency (days), frequency (orders), monetary (GBP)."""
    if snapshot is None:
        snapshot = df["invoice_date"].max() + pd.Timedelta(days=1)
    rfm = df.groupby("customer_id").agg(
        country=("country", lambda s: s.mode().iat[0]),
        last_purchase=("invoice_date", "max"),
        first_purchase=("invoice_date", "min"),
        frequency=("invoice", "nunique"),
        monetary=("line_total", "sum"),
        unique_products=("stock_code", "nunique"),
    )
    rfm["recency"] = (snapshot - rfm["last_purchase"]).dt.days
    rfm["tenure_days"] = (snapshot - rfm["first_purchase"]).dt.days
    rfm["avg_order_value"] = rfm["monetary"] / rfm["frequency"]
    return rfm.reset_index()


def scale_rfm(rfm: pd.DataFrame) -> np.ndarray:
    """Log-transform (RFM is very skewed) and standardise before K-Means."""
    x = np.log1p(rfm[["recency", "frequency", "monetary"]].clip(lower=0))
    return StandardScaler().fit_transform(x)


def choose_k(x: np.ndarray) -> tuple[int, pd.DataFrame]:
    """Try k = 2..8, record inertia (elbow) and silhouette, and pick the best k between 4 and 6."""
    rows = []
    for k in K_RANGE:
        km = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit(x)
        rows.append({"k": k, "inertia": km.inertia_, "silhouette": silhouette_score(x, km.labels_, sample_size=4000, random_state=RANDOM_STATE)})
    scores = pd.DataFrame(rows)
    # k=2 usually wins on silhouette but is too coarse for marketing, so pick the best k in 4..6
    best = scores[scores["k"].between(4, 6)].sort_values("silhouette", ascending=False).iloc[0]
    return int(best["k"]), scores


def name_segments(rfm: pd.DataFrame) -> pd.DataFrame:
    """Give each cluster a business name by ranking its median R, F and M."""
    prof = rfm.groupby("cluster")[["recency", "frequency", "monetary"]].median()
    # higher score = better customer (recent, frequent, high spend)
    score = (-prof["recency"].rank()) + prof["frequency"].rank() + prof["monetary"].rank()
    order = score.sort_values(ascending=False).index.tolist()
    mapping = {order[0]: "Champions", order[-1]: "Lost / Hibernating"}
    middle = order[1:-1]
    # Middle clusters: recent buyers (bought in the last 90 days) are "Promising";
    # customers who used to buy but have gone quiet are "At Risk".
    for c in middle:
        if prof.loc[c, "recency"] <= 90:
            mapping[c] = "Promising" if "Promising" not in mapping.values() else "Promising (low spend)"
        else:
            mapping[c] = "At Risk" if "At Risk" not in mapping.values() else "At Risk (low spend)"
    rfm["segment"] = rfm["cluster"].map(mapping)
    return rfm


def plot_k_selection(scores: pd.DataFrame, k: int) -> None:
    fig, ax1 = plt.subplots(figsize=(7, 4))
    ax1.plot(scores["k"], scores["inertia"], "o-", color="#3b6ea8", label="Inertia (elbow)")
    ax1.set_xlabel("Number of clusters (k)")
    ax1.set_ylabel("Inertia", color="#3b6ea8")
    ax2 = ax1.twinx()
    ax2.plot(scores["k"], scores["silhouette"], "s--", color="#c0504d", label="Silhouette")
    ax2.set_ylabel("Silhouette score", color="#c0504d")
    ax1.axvline(k, color="grey", linestyle=":")
    ax1.set_title(f"Choosing k: elbow and silhouette (chosen k = {k})")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "kmeans_elbow_silhouette.svg")
    plt.close(fig)


def plot_segment_profile(summary: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(11, 4))
    cols = [("median_recency_days", "Median recency (days)"), ("median_orders", "Median orders"), ("median_spend_gbp", "Median spend (GBP)")]
    for ax, (col, title) in zip(axes, cols):
        s = summary.sort_values("revenue_share_pct")
        ax.barh(s["segment"], s[col], color="#3b6ea8")
        ax.set_title(title)
    fig.suptitle("What each customer segment looks like")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "segment_rfm_profile.svg")
    plt.close(fig)


def main():
    df = load_valid_sales()
    rfm = build_rfm(df)
    x = scale_rfm(rfm)
    k, scores = choose_k(x)
    rfm["cluster"] = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE).fit_predict(x)
    rfm = name_segments(rfm)

    summary = rfm.groupby("segment").agg(
        customers=("customer_id", "count"),
        median_recency_days=("recency", "median"),
        median_orders=("frequency", "median"),
        median_spend_gbp=("monetary", "median"),
        total_revenue_gbp=("monetary", "sum"),
    )
    summary["customer_share_pct"] = (100 * summary["customers"] / summary["customers"].sum()).round(1)
    summary["revenue_share_pct"] = (100 * summary["total_revenue_gbp"] / summary["total_revenue_gbp"].sum()).round(1)
    summary = summary.round(1).sort_values("revenue_share_pct", ascending=False).reset_index()

    for p in (SEGMENTS_CSV, SUMMARY_CSV):
        p.parent.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    rfm[["customer_id", "country", "recency", "frequency", "monetary", "cluster", "segment"]].to_csv(SEGMENTS_CSV, index=False)
    summary.to_csv(SUMMARY_CSV, index=False)
    scores.round(4).to_csv(FIG_DIR.parent / "kmeans_k_scores.csv", index=False)
    plot_k_selection(scores, k)
    plot_segment_profile(summary)

    print(f"{len(rfm):,} customers, k = {k}")
    print(scores.round(3).to_string(index=False))
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
