"""
model.py
========
Stage 3: train the churn / engagement-risk model and score every member.

Reuses the proven approach: XGBoost on the tabular features, imbalance-aware
training, and SHAP per-member explanations turned into plain-language reasons.
Returns the enriched table with three added columns: churn_risk, risk_band,
top_reasons.
"""

import numpy as np
import shap
import xgboost as xgb
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

REASON_PHRASES = {
    "visits_last_30d": "low recent visit frequency",
    "visits_prev_30d": "low prior-month visits",
    "days_since_last_visit": "long gap since last visit",
    "tenure_months": "short membership tenure",
    "contract_annual": "month-to-month (no annual lock-in)",
    "payment_failures_90d": "recent failed payments",
    "classes_booked_last_30d": "few classes booked",
    "app_logins_last_30d": "low app engagement",
    "monthly_fee": "fee tier",
    "age": "age profile",
    "distance_km": "lives far from the club",
    "wearable_active": "not engaged via wearable",
    "income_low": "income segment",
    "income_mid": "income segment",
    "income_high": "income segment",
}
TOP_N_REASONS = 3


def _band(risk: float) -> str:
    if risk >= 0.66:
        return "High"
    if risk >= 0.33:
        return "Medium"
    return "Low"


def _reasons(shap_row, feature_names, band):
    if band == "Low":
        return []
    contribs = [(f, v) for f, v in zip(feature_names, shap_row) if v > 0]
    contribs.sort(key=lambda t: t[1], reverse=True)
    seen, out = set(), []
    for f, _ in contribs:
        phrase = REASON_PHRASES.get(f, f)
        if phrase not in seen:           # de-dup (income bands share a phrase)
            seen.add(phrase)
            out.append(phrase)
        if len(out) == TOP_N_REASONS:
            break
    return out


def train_and_score(enriched, feature_columns):
    """Train on labelled members, score the whole population, attach reasons.
    Returns (scored_df, metrics_dict)."""
    X = enriched[feature_columns]
    y = enriched["churned"]

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )
    pos_weight = (y_tr == 0).sum() / max((y_tr == 1).sum(), 1)

    model = xgb.XGBClassifier(
        n_estimators=300, max_depth=4, learning_rate=0.05,
        subsample=0.9, colsample_bytree=0.9,
        scale_pos_weight=pos_weight, eval_metric="logloss", random_state=42,
    )
    model.fit(X_tr, y_tr)
    auc = float(roc_auc_score(y_te, model.predict_proba(X_te)[:, 1]))

    # Score every member.
    scored = enriched.copy()
    scored["churn_risk"] = model.predict_proba(X)[:, 1]
    scored["risk_band"] = scored["churn_risk"].apply(_band)

    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X)
    scored["top_reasons"] = [
        _reasons(shap_values[i], feature_columns, scored["risk_band"].iloc[i])
        for i in range(len(scored))
    ]
    scored["churn_risk"] = scored["churn_risk"].round(3)

    mean_abs = np.abs(shap_values).mean(axis=0)
    importance = sorted(
        zip(feature_columns, [float(v) for v in mean_abs]),
        key=lambda t: t[1], reverse=True,
    )
    metrics = {
        "roc_auc": round(auc, 3),
        "n_features": len(feature_columns),
        "feature_importance": importance,
    }
    return scored, metrics
