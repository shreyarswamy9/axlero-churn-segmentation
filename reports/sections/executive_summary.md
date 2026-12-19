# Executive summary

**The problem.** A UK online gift retailer sells mostly to wholesale buyers. It cannot tell which customers drive revenue or which are about to stop buying, so retention spend is not targeted.

**Data.** 1,067,371 transactions from Dec 2009 to Dec 2011 (UCI Online Retail II). After cleaning, 1,003,443 valid sales worth about £19.0 million; 776,596 of them come from 5,852 identified customers (£16.4 million).

**Segments found.** K-Means on log-scaled RFM gives 4 groups:

| Segment | Customers | Share of revenue | What it means |
| --- | --- | --- | --- |
| Champions | 1,188 (20%) | 73.7% | Buy often and recently; the core of the business |
| At Risk | 1,454 (25%) | 16.2% | Used to buy regularly, quiet for about 6 months |
| Promising | 1,247 (21%) | 6.3% | Bought recently, but only a few small orders so far |
| Lost / Hibernating | 1,963 (34%) | 3.8% | Mostly one-off buyers, gone for over a year |

**Churn model.** Churn = no purchase in the next 90 days. Logistic Regression reaches ROC-AUC 0.80 on held-out customers (target 0.75), with 78% precision and 73% recall for churners. Spend, tenure and order value are the strongest signals.

**Revenue at risk.** At Risk customers spent £2.66 million in the past; 1,165 of them have a medium or high churn score.

**Top 3 recommendations.**

1. **Win back At Risk customers first:** a personal email or call with a reorder discount to the medium and high risk ones, ranked by past spend.
2. **Protect Champions:** early access to new ranges and a loyalty tier, since they bring in three quarters of revenue.
3. **Grow Promising customers:** a second-order offer soon after a purchase to turn them into regulars.
