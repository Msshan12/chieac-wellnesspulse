# Synthetic holdout evaluation

Fit on 11,598 January–July 2025 client-months. Calibrate on 4,788 October–November 2025 observations. Test once on 8,650 February–April 2026 observations. Each split leaves at least 60 days for the previous labels to mature.

Each month, rank clients with an attended visit on or before that cutoff. Select the highest 10% rounded up and pool the resulting counts. Rules rank by signal count then priority. Ties use synthetic ID. The recent subset includes clients seen within 45 days. AUC uses all rows in each indicated population.

| Window | Method | Population | Precision at 10% | Recall at 10% | ROC AUC |
| --- | --- | --- | --- | --- | --- |
| 30 | Rules | All | 65.82% | 18.33% | 0.905 |
| 30 | Rules | Recent | 44.01% | 46.94% | 0.739 |
| 30 | Logistic | All | 100.00% | 27.85% | 0.970 |
| 30 | Logistic | Recent | 44.99% | 47.99% | 0.843 |
| 30 | Boosting | All | 100.00% | 27.85% | 0.969 |
| 30 | Boosting | Recent | 48.44% | 51.66% | 0.838 |
| 45 | Rules | All | 64.09% | 18.42% | 0.914 |
| 45 | Rules | Recent | 41.38% | 52.94% | 0.768 |
| 45 | Logistic | All | 100.00% | 28.74% | 0.977 |
| 45 | Logistic | Recent | 41.87% | 53.57% | 0.858 |
| 45 | Boosting | All | 100.00% | 28.74% | 0.973 |
| 45 | Boosting | Recent | 45.48% | 58.19% | 0.835 |
| 60 | Rules | All | 63.39% | 18.44% | 0.918 |
| 60 | Rules | Recent | 40.56% | 56.01% | 0.785 |
| 60 | Logistic | All | 100.00% | 29.09% | 0.980 |
| 60 | Logistic | Recent | 41.87% | 57.82% | 0.871 |
| 60 | Boosting | All | 100.00% | 29.09% | 0.978 |
| 60 | Boosting | Recent | 45.65% | 63.04% | 0.854 |

The dashboard uses calibrated 45-day logistic regression for portable, transparent inference. The other fits serve as benchmarks. The synthetic snapshot has no historical plan ledger, so plan signals are excluded from all benchmark methods. Long-absent clients make the full cohort easier to rank. Repeated clients across months measure future behavior within the same studios. Real studio performance remains unknown.
