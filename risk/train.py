"""Rebuild the synthetic evaluation and the portable calibrated logistic model."""
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from analytics.run import query, warehouse
from ingest.demo import DEMO
from .model import MODEL, predict, predictors
from .rules import rule_score, triggers


def snapshots():
    with ZipFile(DEMO) as archive:
        visits = pd.read_csv(archive.open("visits.csv"))
        labels = pd.read_csv(archive.open("labels.csv"), parse_dates=["observation_date"])
    visits["visit_datetime"] = pd.to_datetime(visits.visit_datetime, utc=True).dt.tz_convert("America/Chicago")
    # The generator records the latest membership, which can reveal future renewals.
    clients = visits[["client_id"]].drop_duplicates().assign(
        membership_type="", membership_start=pd.NaT, membership_end=pd.NaT, expected_visits=np.nan
    )
    frames = []
    for cutoff, targets in labels.groupby("observation_date"):
        with warehouse(visits, clients, cutoff) as conn:
            f = query(conn, "features")
        frame = f.merge(targets, on="client_id", validate="one_to_one")
        assert len(frame) == len(targets)
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def evaluate(test, y, scores):
    """Rank independently each month so a large month cannot take the entire budget."""
    table = test[["cutoff", "client_id"]].assign(target=y, score=scores)
    table = table.sort_values(["score", "client_id"], ascending=[False, True])
    groups = table.groupby("cutoff")
    top = table[groups.cumcount() < np.ceil(groups.score.transform("size") / 10)]
    return top.target.mean(), top.target.sum() / table.target.sum(), roc_auc_score(y, scores)


def train():
    f = snapshots()
    fit = f.cutoff <= "2025-07-31"
    calibration = f.cutoff.between("2025-10-01", "2025-11-30")
    test = f.cutoff >= "2026-02-01"
    scaler = StandardScaler().fit(predictors(f[fit]))
    x = scaler.transform(predictors(f))
    report = [
        "# Synthetic holdout evaluation", "",
        f"Fit on {fit.sum():,} January–July 2025 client-months. Calibrate on {calibration.sum():,} "
        f"October–November 2025 observations. Test once on {test.sum():,} February–April 2026 observations. "
        "Each split leaves at least 60 days for the previous labels to mature.", "",
        "Each month, rank clients with an attended visit on or before that cutoff. Select the highest "
        "10% rounded up and pool the resulting counts. Rules rank by signal count then priority. "
        "Ties use synthetic ID. The recent subset includes clients seen within 45 days. "
        "AUC uses all rows in each indicated population.", "",
        "| Window | Method | Population | Precision at 10% | Recall at 10% | ROC AUC |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for days in (30, 45, 60):
        y = f[f"churned_next_{days}d"]
        scores = {"Rules": rule_score(triggers(f[test])).to_numpy()}
        for name, estimator in [
            ("Logistic", LogisticRegression(max_iter=1000)),
            ("Boosting", HistGradientBoostingClassifier(max_iter=80, random_state=42)),
        ]:
            estimator.fit(x[fit], y[fit])
            logits = estimator.decision_function(x).reshape(-1, 1)
            sigmoid = LogisticRegression(C=1e4).fit(logits[calibration], y[calibration])
            scores[name] = sigmoid.predict_proba(logits[test])[:, 1]
            if days == 45 and name == "Logistic":
                # Fold standardization and Platt calibration into one portable equation.
                slope = sigmoid.coef_[0, 0]
                weights = slope * estimator.coef_[0] / scaler.scale_
                intercept = slope * estimator.intercept_[0] + sigmoid.intercept_[0] - weights @ scaler.mean_
                model = {"threshold": 0.5, "intercept": intercept,
                         "weights": dict(zip(scaler.feature_names_in_, weights))}
                np.testing.assert_allclose(predict(f[test], model), scores[name])
                MODEL.write_text(json.dumps(model, indent=2) + "\n")
        for method, values in scores.items():
            for group, mask in [("All", test), ("Recent", test & (f.recency <= 45))]:
                precision, recall, auc = evaluate(f[mask], y[mask], values[mask[test]])
                report.append(f"| {days} | {method} | {group} | {precision:.2%} | {recall:.2%} | {auc:.3f} |")
    report += ["", "The dashboard uses calibrated 45-day logistic regression for portable, transparent "
               "inference. The other fits serve as benchmarks. The synthetic snapshot has no historical "
               "plan ledger, so plan signals are excluded from all benchmark methods. Long-absent clients "
               "make the full cohort easier to rank. Repeated clients across months measure future behavior "
               "within the same studios. Real studio performance remains unknown."]
    path = Path(__file__).resolve().parents[1] / "docs/evaluation_report.md"
    path.write_text("\n".join(report) + "\n")
    print(path.read_text())


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        train()
