import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit

from .rules import explain, rule_score, triggers

MODEL = Path(__file__).with_name("model.json")


def predictors(features):
    """Limit model inputs to attendance known at the cutoff."""
    f = features
    return pd.DataFrame({
        "recency": np.log1p(f.recency),
        "relative_gap": np.log1p(f.recency / f.median_gap.fillna(14).clip(lower=1)),
        "recent": np.log1p(f.recent),
        "previous": np.log1p(f.prior),
        "tenure": np.log1p(f.tenure),
        "no_show_rate": f.no_show_rate,
        "streak": f.streak,
        "teacher_share": f.teacher_share,
        "visits": np.log1p(f.total_visits),
    })


def predict(features, model):
    weights = pd.Series(model["weights"])
    return expit(predictors(features)[weights.index].dot(weights) + model["intercept"])


def at_risk(features, pro):
    flags = triggers(features)
    scores = rule_score(flags)
    selected = flags.any(axis=1)
    if pro:
        model = json.loads(MODEL.read_text())
        scores = predict(features, model)
        selected |= scores >= model["threshold"]

    ranked = scores[selected].sort_values(ascending=False, kind="stable")
    if not pro:
        ranked = ranked.head(10)
    rows = []
    for index, row in features.loc[ranked.index].iterrows():
        matches = flags.columns[flags.loc[index]].tolist() or ["Model estimate"]
        details = [explain(row, name) for name in matches]
        record = {"client_id": row.client_id, "Last visit": row.last_visit.date(),
                  "Reason": " ".join(text for text, action in details[:2]),
                  "Suggested action": details[0][1], "Signals": ", ".join(matches)}
        if pro:
            record["Risk (%)"] = round(100 * scores[index], 1)
        rows.append(record)
    return pd.DataFrame(rows), int(selected.sum())
